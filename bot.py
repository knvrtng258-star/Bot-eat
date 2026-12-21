import asyncio
import html
import logging
import os
import random
import sqlite3
from pathlib import Path
from urllib.parse import quote_plus

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from meals import MEALS

TOKEN = os.getenv("BOT_TOKEN")
if not TOKEN:
    raise RuntimeError("Не найдена переменная BOT_TOKEN. Добавьте её в Railway → Variables.")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
DB_PATH = Path(os.getenv("DB_PATH", "bot_eat.sqlite3"))
UI_MESSAGES = {}  # chat_id -> message_id of the single bot screen

bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=MemoryStorage())

ACTIVITY = {
    "Сидячая работа": 1.2,
    "Низкая (1–2 тренировки)": 1.375,
    "Средняя (3–5 тренировок)": 1.55,
    "Высокая (6–7 тренировок)": 1.725,
    "Очень высокая": 1.9,
}
GOALS = {"Похудение": -300, "Поддержание": 0, "Набор массы": 250}

class ProfileForm(StatesGroup):
    age = State()
    height = State()
    weight = State()


def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY, gender TEXT NOT NULL, age INTEGER NOT NULL,
            height INTEGER NOT NULL, weight REAL NOT NULL, activity TEXT NOT NULL,
            goal TEXT NOT NULL)""")


def save_profile(user_id: int, data: dict):
    with db() as con:
        con.execute("""INSERT INTO profiles VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET gender=excluded.gender, age=excluded.age,
        height=excluded.height, weight=excluded.weight, activity=excluded.activity,
        goal=excluded.goal""", (user_id, data["gender"], data["age"], data["height"],
                                   data["weight"], data["activity"], data["goal"]))


def get_profile(user_id: int):
    with db() as con:
        row = con.execute("SELECT * FROM profiles WHERE user_id=?", (user_id,)).fetchone()
        return dict(row) if row else None


def calorie_target(p: dict) -> int:
    if p["gender"] == "Мужской":
        bmr = 10 * p["weight"] + 6.25 * p["height"] - 5 * p["age"] + 5
    else:
        bmr = 10 * p["weight"] + 6.25 * p["height"] - 5 * p["age"] - 161
    tdee = bmr * ACTIVITY[p["activity"]]
    return max(1200, round(tdee + GOALS[p["goal"]]))


def main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🍽 Составить меню", callback_data="menu")],
        [InlineKeyboardButton(text="🔥 Моя норма КБЖУ", callback_data="stats"),
         InlineKeyboardButton(text="👤 Мой профиль", callback_data="profile")],
        [InlineKeyboardButton(text="ℹ️ О боте", callback_data="about")],
    ])


def profile_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Мужской", callback_data="gender:Мужской"),
         InlineKeyboardButton(text="Женский", callback_data="gender:Женский")],
        [InlineKeyboardButton(text="↩️ В меню", callback_data="home")],
    ])


def activity_keyboard():
    rows = [[InlineKeyboardButton(text=k, callback_data=f"activity:{k}")] for k in ACTIVITY]
    rows.append([InlineKeyboardButton(text="↩️ В меню", callback_data="home")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def goal_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Похудение", callback_data="goal:Похудение")],
        [InlineKeyboardButton(text="Поддержание", callback_data="goal:Поддержание")],
        [InlineKeyboardButton(text="Набор массы", callback_data="goal:Набор массы")],
    ])


def period_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="1 день", callback_data="days:1"),
         InlineKeyboardButton(text="3 дня", callback_data="days:3"),
         InlineKeyboardButton(text="7 дней", callback_data="days:7")],
        [InlineKeyboardButton(text="↩️ В меню", callback_data="home")],
    ])


async def show(target, text: str, markup=None):
    """Keep one bot message per chat and edit it on every screen change."""
    if isinstance(target, CallbackQuery):
        chat_id = target.message.chat.id
        message_id = target.message.message_id
        UI_MESSAGES[chat_id] = message_id
        try:
            await target.message.edit_text(text, reply_markup=markup, disable_web_page_preview=True)
        except Exception as e:
            if "message is not modified" not in str(e).lower():
                logger.warning("Не удалось обновить сообщение: %s", e)
        await target.answer()
        return

    chat_id = target.chat.id
    message_id = UI_MESSAGES.get(chat_id)
    if message_id:
        try:
            await bot.edit_message_text(text, chat_id=chat_id, message_id=message_id,
                                        reply_markup=markup, disable_web_page_preview=True)
            return
        except Exception as e:
            if "message is not modified" in str(e).lower():
                return
            logger.info("Создаю новый экран после ошибки редактирования: %s", e)
    sent = await target.answer(text, reply_markup=markup, disable_web_page_preview=True)
    UI_MESSAGES[chat_id] = sent.message_id


async def home(target, user_id: int):
    p = get_profile(user_id)
    note = "Профиль заполнен ✅" if p else "Сначала заполни профиль, чтобы получить персональный расчёт."
    await show(target, f"🥗 <b>Bot-eat — персональное питание</b>\n\n{note}\n\nВыбери действие:", main_menu())


@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()
    sent = await message.answer("🥗 <b>Bot-eat — персональное питание</b>\n\nПомогу рассчитать ориентир калорий и составить меню.\n\nНажми кнопку ниже:", reply_markup=main_menu())
    UI_MESSAGES[message.chat.id] = sent.message_id
    # Удаляем команду пользователя, если Telegram разрешает это в данном чате.
    try:
        await message.delete()
    except Exception:
        pass


@dp.message(Command("menu"))
async def menu_command(message: Message):
    await home(message, message.from_user.id)
    try:
        await message.delete()
    except Exception:
        pass


@dp.callback_query(F.data == "home")
async def go_home(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await home(c, c.from_user.id)


@dp.callback_query(F.data == "profile")
async def profile_start(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.update_data(step="gender")
    await show(c, "👤 <b>Настройка профиля</b>\n\nВыбери пол:", profile_keyboard())


@dp.callback_query(F.data.startswith("gender:"))
async def choose_gender(c: CallbackQuery, state: FSMContext):
    gender = c.data.split(":", 1)[1]
    await state.update_data(gender=gender)
    await state.set_state(ProfileForm.age)
    await show(c, "Сколько тебе полных лет? Отправь число сообщением.")


@dp.message(ProfileForm.age)
async def age_input(m: Message, state: FSMContext):
    try:
        age = int(m.text.strip())
        if not 18 <= age <= 100:
            raise ValueError
    except (ValueError, AttributeError):
        await show(m, "Введи возраст числом от 18 до 100.")
        return
    await state.update_data(age=age)
    await state.set_state(ProfileForm.height)
    await show(m, "Укажи рост в сантиметрах, например 175.")
    try: await m.delete()
    except Exception: pass


@dp.message(ProfileForm.height)
async def height_input(m: Message, state: FSMContext):
    try:
        height = int(m.text.strip())
        if not 120 <= height <= 230:
            raise ValueError
    except (ValueError, AttributeError):
        await show(m, "Введи рост числом от 120 до 230 см.")
        return
    await state.update_data(height=height)
    await state.set_state(ProfileForm.weight)
    await show(m, "Укажи вес в килограммах, например 72.5.")
    try: await m.delete()
    except Exception: pass


@dp.message(ProfileForm.weight)
async def weight_input(m: Message, state: FSMContext):
    try:
        weight = float(m.text.replace(",", ".").strip())
        if not 35 <= weight <= 250:
            raise ValueError
    except (ValueError, AttributeError):
        await show(m, "Введи вес числом от 35 до 250 кг.")
        return
    await state.update_data(weight=weight)
    await state.set_state(None)
    await show(m, "Выбери уровень физической активности:", activity_keyboard())
    await state.update_data(weight=weight)
    try: await m.delete()
    except Exception: pass


@dp.callback_query(F.data.startswith("activity:"))
async def choose_activity(c: CallbackQuery, state: FSMContext):
    activity = c.data.split(":", 1)[1]
    data = await state.get_data()
    data["activity"] = activity
    if not all(k in data for k in ("gender", "age", "height", "weight")):
        await show(c, "Не хватает данных профиля. Начни заполнение заново.", main_menu())
        await state.clear()
        return
    data["goal"] = "Поддержание"
    save_profile(c.from_user.id, data)
    await state.clear()
    p = get_profile(c.from_user.id)
    await show(c, profile_text(p), InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎯 Выбрать цель и меню", callback_data="menu")],
        [InlineKeyboardButton(text="↩️ Главное меню", callback_data="home")],
    ]))


def profile_text(p):
    return ("✅ <b>Профиль сохранён</b>\n\n"
            f"Пол: {p['gender']}\nВозраст: {p['age']}\nРост: {p['height']} см\n"
            f"Вес: {p['weight']:g} кг\nАктивность: {p['activity']}\n\n"
            "Теперь можно рассчитать рацион.")


@dp.callback_query(F.data == "stats")
async def stats(c: CallbackQuery):
    p = get_profile(c.from_user.id)
    if not p:
        await show(c, "Сначала заполни профиль.", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Заполнить профиль", callback_data="profile")]]))
        return
    kcal = calorie_target(p)
    # Это ориентир, а не медицинское назначение. Распределение БЖУ — стартовая оценка.
    protein = round(p["weight"] * (1.8 if p["goal"] == "Набор массы" else 1.6))
    fat = round(kcal * 0.27 / 9)
    carbs = max(0, round((kcal - protein * 4 - fat * 9) / 4))
    await show(c, f"🔥 <b>Твой ориентир на день</b>\n\nКалории: <b>{kcal} ккал</b>\nБелки: {protein} г\nЖиры: {fat} г\nУглеводы: {carbs} г\n\n<i>Расчёт ориентировочный по формуле Миффлина — Сан Жеора. При заболеваниях, беременности, возрасте до 18 лет и расстройствах пищевого поведения нужен индивидуальный совет специалиста.</i>", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ В меню", callback_data="home")]]))


@dp.callback_query(F.data == "menu")
async def menu_start(c: CallbackQuery):
    p = get_profile(c.from_user.id)
    if not p:
        await show(c, "Сначала заполни профиль — это нужно для расчёта калорий.", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="👤 Заполнить профиль", callback_data="profile")]]))
        return
    await show(c, "Выбери цель:", goal_keyboard())


@dp.callback_query(F.data.startswith("goal:"))
async def choose_goal(c: CallbackQuery, state: FSMContext):
    goal = c.data.split(":", 1)[1]
    await state.update_data(menu_goal=goal)
    await show(c, "На сколько дней составить меню?", period_keyboard())


@dp.callback_query(F.data.startswith("days:"))
async def choose_days(c: CallbackQuery, state: FSMContext):
    days = int(c.data.split(":", 1)[1])
    data = await state.get_data()
    goal = data.get("menu_goal", "Поддержание")
    p = get_profile(c.from_user.id)
    if not p:
        await show(c, "Профиль не найден. Заполни его заново.", main_menu())
        return
    p["goal"] = goal
    save_profile(c.from_user.id, p)
    plan, total_cost, total_kcal = make_plan(p, days)
    await show(c, plan + f"\n\n<b>Итого за {days} дн.:</b> ~{total_cost} ₽\nСредняя стоимость: ~{round(total_cost/days)} ₽/день\nСредняя калорийность: ~{round(total_kcal/days)} ккал/день\n\n<i>Цены и КБЖУ ориентировочные; фактические значения зависят от бренда, региона и веса продуктов.</i>", InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Составить другое меню", callback_data="menu")],
        [InlineKeyboardButton(text="👤 Изменить профиль", callback_data="profile")],
        [InlineKeyboardButton(text="🏠 Главное меню", callback_data="home")],
    ]))


def make_plan(p: dict, days: int):
    """Собирает пять приёмов пищи и масштабирует порции под суточную цель.

    Важно: значения каталога предварительные. Масштабирование пересчитывает
    КБЖУ и цену пропорционально порции, но не заменяет расчёт по граммовкам
    отдельных ингредиентов.
    """
    target = calorie_target(p)
    goal = p["goal"]

    # Доли суточной энергии: завтрак 25%, обед 30%, ужин 25%,
    # два перекуса по 10%.
    meal_slots = [
        ("Завтрак", 0.25),
        ("Обед", 0.30),
        ("Ужин", 0.25),
        ("Перекус", 0.10),
        ("Перекус", 0.10),
    ]
    by_category = {
        cat: [m for m in MEALS if m["category"] == cat]
        for cat, _ in meal_slots
    }
    if any(not items for items in by_category.values()):
        raise ValueError("В meals.py отсутствуют блюда одной из категорий")

    used = set()
    chunks = [
        f"🍽 <b>Твоё меню на {days} дн. — {html.escape(goal.lower())}</b>",
        f"Целевой ориентир: около {target} ккал/день",
        "<i>КБЖУ и стоимость ориентировочные; размер порций адаптирован под цель.</i>\n",
    ]
    total_cost = 0
    total_kcal = 0

    for day in range(1, days + 1):
        chunks.append(f"\n📅 <b>День {day}</b>")
        selected = []
        for cat, share in meal_slots:
            options = [m for m in by_category[cat] if m["id"] not in used]
            if not options:
                options = by_category[cat]
            # Выбираем блюдо, исходная калорийность которого ближе к
            # целевой доле при разумном размере порции.
            desired = target * share
            meal = min(options, key=lambda m: abs(m["kcal"] - desired))
            selected.append((meal, share))
            used.add(meal["id"])

        day_cost = day_kcal = 0
        day_p = day_f = day_c = 0
        rendered = []
        # Сначала рассчитываем округлённые калории всех приёмов,
        # последний приём компенсирует округление до ровно target.
        scaled = []
        for meal, share in selected:
            factor = (target * share) / max(1, meal["kcal"])
            scaled.append((meal, factor))
        kcal_values = [round(meal["kcal"] * factor) for meal, factor in scaled]
        kcal_values[-1] += target - sum(kcal_values)

        for index, ((meal, factor), kcal_value) in enumerate(zip(scaled, kcal_values)):
            protein = round(meal["protein"] * factor)
            fat = round(meal["fat"] * factor)
            carbs = round(meal["carbs"] * factor)
            portion = round(meal["portion"] * factor)
            cost = round(meal["cost"] * factor)
            servings = max(1, round(factor * 2) / 2)
            title = html.escape(meal["name"])
            url = meal["url"]
            chunks.append(
                f"\n<b>{meal['category']}:</b> <a href=\"{url}\">{title}</a>\n"
                f"{kcal_value} ккал · Б {protein} г · Ж {fat} г · У {carbs} г\n"
                f"Порция: примерно {portion} г · ~{cost} ₽"
            )
            day_kcal += kcal_value
            day_p += protein
            day_f += fat
            day_c += carbs
            day_cost += cost

        chunks.append(
            f"\n<b>Итого за день:</b> {day_kcal} / {target} ккал\n"
            f"Б {day_p} г · Ж {day_f} г · У {day_c} г\n"
            f"💰 Примерная стоимость: ~{day_cost} ₽"
        )
        total_cost += day_cost
        total_kcal += day_kcal

    return "\n".join(chunks), total_cost, total_kcal


@dp.callback_query(F.data == "about")
async def about(c: CallbackQuery):
    await show(c, "🥗 <b>Bot-eat</b>\n\nБот помогает составить примерный рацион, показывает КБЖУ блюд, ориентировочную стоимость и ссылки на рецепты.\n\nДанные питания и цены справочные, не заменяют консультацию врача или диетолога.", InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ В меню", callback_data="home")]]))


@dp.message()
async def cleanup_unexpected(m: Message):
    # Не оставляем в чате случайные сообщения вне анкеты.
    try:
        await m.delete()
    except Exception:
        pass


async def main():
    init_db()
    logger.info("Bot-eat запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
