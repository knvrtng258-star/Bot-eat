import asyncio
import logging
import random
from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

TOKEN = "9171609967:AAH9uZTZrk86bAB4Z7-AQSK6RbxzZW8I_DE"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()

class Form(StatesGroup):
    goal = State()
    period = State()
    budget = State()
    gender = State()
    age = State()
    height = State()
    weight = State()

meals_db = {
    "набор": {
        "бюджетный": {
            "завтрак": [
                ("Овсянка на молоке с бананом", 420, 45, "https://www.google.com/search?q=рецепт+овсянка+на+молоке+с+бананом"),
                ("Яичница из 3 яиц с хлебом", 380, 40, "https://www.google.com/search?q=рецепт+яичница+3+яйца"),
                ("Гречка с молоком", 390, 35, "https://www.google.com/search?q=рецепт+гречка+с+молоком"),
                ("Творог 5% с бананом", 350, 50, "https://www.google.com/search?q=рецепт+творог+с+бананом"),
                ("Бутерброды с сыром и яйцом", 410, 55, "https://www.google.com/search?q=рецепт+бутерброд+с+сыром+и+яйцом"),
                ("Рисовая каша на молоке", 370, 30, "https://www.google.com/search?q=рецепт+рисовая+каша+на+молоке"),
            ],
            "обед": [
                ("Курица с рисом и овощами", 580, 90, "https://www.google.com/search?q=рецепт+курица+с+рисом+и+овощами"),
                ("Гречка с фаршем", 620, 85, "https://www.google.com/search?q=рецепт+гречка+с+фаршем"),
                ("Макароны с курицей", 610, 80, "https://www.google.com/search?q=рецепт+макароны+с+курицей"),
                ("Картошка с минтаем", 540, 95, "https://www.google.com/search?q=рецепт+картошка+с+минтай"),
                ("Рис с тушёнкой", 590, 75, "https://www.google.com/search?q=рецепт+рис+с+тушенкой"),
                ("Гречка с куриной печенью", 560, 80, "https://www.google.com/search?q=рецепт+гречка+с+куриной+печенью"),
            ],
            "ужин": [
                ("Рис с куриной грудкой", 480, 75, "https://www.google.com/search?q=рецепт+рис+с+куриной+грудкой"),
                ("Гречка с рыбными консервами", 450, 70, "https://www.google.com/search?q=рецепт+гречка+с+рыбными+консервами"),
                ("Омлет с овощами", 320, 45, "https://www.google.com/search?q=рецепт+омлет+с+овощами"),
                ("Творог с огурцом", 280, 50, "https://www.google.com/search?q=рецепт+творог+с+огурцом"),
                ("Картофельное пюре с котлетой", 510, 85, "https://www.google.com/search?q=рецепт+пюре+с+котлетой"),
                ("Макароны с сыром", 460, 60, "https://www.google.com/search?q=рецепт+макароны+с+сыром"),
            ],
            "перекус": [
                ("Банан + кефир", 220, 30, "https://www.google.com/search?q=банан+и+кефир"),
                ("Хлебцы с яйцом", 250, 35, "https://www.google.com/search?q=рецепт+хлебцы+с+яйцом"),
                ("Яблоко + йогурт", 180, 40, "https://www.google.com/search?q=яблоко+с+йогуртом"),
                ("Бутерброд с арахисовой пастой", 290, 45, "https://www.google.com/search?q=бутерброд+с+арахисовой+пастой"),
                ("Творожная запеканка (небольшой кусок)", 240, 40, "https://www.google.com/search?q=рецепт+творожная+запеканка"),
            ]
        },
        "обычный": {
            "завтрак": [
                ("Овсянка с орехами и ягодами", 480, 90, "https://www.google.com/search?q=рецепт+овсянка+с+орехами+и+ягодами"),
                ("Яичница с сыром и тостом", 520, 85, "https://www.google.com/search?q=рецепт+яичница+с+сыром"),
                ("Творог с мёдом и орехами", 450, 95, "https://www.google.com/search?q=творог+с+медом+и+орехами"),
                ("Омлет с лососем", 490, 140, "https://www.google.com/search?q=рецепт+омлет+с+лососем"),
                ("Сырники с сметаной", 510, 100, "https://www.google.com/search?q=рецепт+сырники"),
                ("Авокадо-тост с яйцом", 470, 120, "https://www.google.com/search?q=рецепт+тост+с+авокадо+и+яйцом"),
            ],
            "обед": [
                ("Куриная грудка с булгуром", 650, 130, "https://www.google.com/search?q=рецепт+куриная+грудка+с+булгуром"),
                ("Говядина с рисом", 720, 180, "https://www.google.com/search?q=рецепт+говядина+с+рисом"),
                ("Паста с курицей и сыром", 680, 140, "https://www.google.com/search?q=рецепт+паста+с+курицей+и+сыром"),
                ("Сёмга с картофелем", 690, 220, "https://www.google.com/search?q=рецепт+семга+с+картофелем"),
                ("Индейка с киноа", 630, 160, "https://www.google.com/search?q=рецепт+индейка+с+киноа"),
                ("Стейк из говядины с овощами", 710, 250, "https://www.google.com/search?q=рецепт+стейк+из+говядины"),
            ],
            "ужин": [
                ("Индейка с киноа", 520, 150, "https://www.google.com/search?q=рецепт+индейка+с+киноа"),
                ("Запечённая рыба с овощами", 480, 160, "https://www.google.com/search?q=рецепт+запеченная+рыба+с+овощами"),
                ("Творожная запеканка", 410, 90, "https://www.google.com/search?q=рецепт+творожная+запеканка"),
                ("Курица с авокадо", 550, 170, "https://www.google.com/search?q=рецепт+курица+с+авокадо"),
                ("Лосось с брокколи", 510, 210, "https://www.google.com/search?q=рецепт+лосось+с+брокколи"),
                ("Киноа с овощами и фетой", 490, 140, "https://www.google.com/search?q=рецепт+киноа+с+овощами+и+фетой"),
            ],
            "перекус": [
                ("Протеиновый коктейль", 280, 90, "https://www.google.com/search?q=как+сделать+протеиновый+коктейль"),
                ("Орехи + банан", 320, 70, "https://www.google.com/search?q=орехи+и+банан"),
                ("Греческий йогурт с ягодами", 260, 80, "https://www.google.com/search?q=греческий+йогурт+с+ягодами"),
                ("Творог с орехами", 290, 75, "https://www.google.com/search?q=творог+с+орехами"),
                ("Протеиновый батончик", 250, 85, "https://www.google.com/search?q=протеиновый+батончик"),
            ]
        }
    },
    "похудение": {
        "бюджетный": {
            "завтрак": [
                ("Овсянка на воде с яблоком", 260, 30, "https://www.google.com/search?q=рецепт+овсянка+на+воде+с+яблоком"),
                ("Омлет из 2 яиц с овощами", 240, 35, "https://www.google.com/search?q=рецепт+омлет+с+овощами"),
                ("Творог 0% с зеленью", 170, 40, "https://www.google.com/search?q=творог+с+зеленью"),
                ("Греческий йогурт с огурцом", 160, 45, "https://www.google.com/search?q=греческий+йогурт+с+огурцом"),
                ("Яичный белок с помидорами", 150, 35, "https://www.google.com/search?q=яичный+белок+с+помидорами"),
            ],
            "обед": [
                ("Куриная грудка с гречкой", 410, 80, "https://www.google.com/search?q=рецепт+куриная+грудка+с+гречкой"),
                ("Минтай с овощами", 350, 85, "https://www.google.com/search?q=рецепт+минтай+с+овощами"),
                ("Индейка с салатом", 380, 90, "https://www.google.com/search?q=рецепт+индейка+с+салатом"),
                ("Куриный суп с овощами", 320, 70, "https://www.google.com/search?q=рецепт+куриный+суп+с+овощами"),
                ("Гречка с курицей и овощами", 390, 85, "https://www.google.com/search?q=гречка+с+курицей+и+овощами"),
            ],
            "ужин": [
                ("Творог с огурцом", 190, 40, "https://www.google.com/search?q=творог+с+огурцом"),
                ("Овощной салат с курицей", 270, 70, "https://www.google.com/search?q=овощной+салат+с+курицей"),
                ("Рыба на пару с брокколи", 290, 90, "https://www.google.com/search?q=рыба+на+пару+с+брокколи"),
                ("Запечённые овощи с курицей", 280, 80, "https://www.google.com/search?q=запеченные+овощи+с+курицей"),
                ("Салат из капусты с яйцом", 210, 40, "https://www.google.com/search?q=салат+из+капусты+с+яйцом"),
            ],
            "перекус": [
                ("Яблоко", 80, 15, "https://www.google.com/search?q=яблоко"),
                ("Морковь", 45, 10, "https://www.google.com/search?q=морковь"),
                ("Кефир 1%", 90, 25, "https://www.google.com/search?q=кефир+1%"),
                ("Огурец", 30, 12, "https://www.google.com/search?q=огурец"),
                ("Горсть ягод", 60, 35, "https://www.google.com/search?q=свежие+ягоды"),
            ]
        },
        "обычный": {
            "завтрак": [
                ("Омлет с авокадо", 320, 110, "https://www.google.com/search?q=рецепт+омлет+с+авокадо"),
                ("Творог с ягодами", 240, 80, "https://www.google.com/search?q=творог+с+ягодами"),
                ("Яичный белок с овощами", 210, 60, "https://www.google.com/search?q=яичный+белок+с+овощами"),
                ("Греческий йогурт с чиа и ягодами", 250, 95, "https://www.google.com/search?q=греческий+йогурт+с+чиа"),
                ("Тост с авокадо и яйцом пашот", 340, 120, "https://www.google.com/search?q=тост+с+авокадо+и+яйцом+пашот"),
            ],
            "обед": [
                ("Индейка с киноа и овощами", 420, 150, "https://www.google.com/search?q=индейка+с+киноа+и+овощами"),
                ("Сёмга с салатом", 450, 200, "https://www.google.com/search?q=семга+с+салатом"),
                ("Куриная грудка с булгуром", 400, 120, "https://www.google.com/search?q=куриная+грудка+с+булгуром"),
                ("Тунец с овощным салатом", 380, 140, "https://www.google.com/search?q=тунец+с+овощным+салатом"),
                ("Киноа с курицей и овощами", 410, 130, "https://www.google.com/search?q=киноа+с+курицей"),
            ],
            "ужин": [
                ("Запечённая рыба с овощами", 310, 160, "https://www.google.com/search?q=запеченная+рыба+с+овощами"),
                ("Индейка с салатом", 290, 110, "https://www.google.com/search?q=индейка+с+салатом"),
                ("Тофу с овощами", 260, 90, "https://www.google.com/search?q=тофу+с+овощами"),
                ("Лосось на пару с брокколи", 340, 190, "https://www.google.com/search?q=лосось+на+пару+с+брокколи"),
                ("Куриная грудка с спаржей", 300, 140, "https://www.google.com/search?q=куриная+грудка+с+спаржей"),
            ],
            "перекус": [
                ("Греческий йогурт", 130, 60, "https://www.google.com/search?q=греческий+йогурт"),
                ("Горсть миндаля", 180, 70, "https://www.google.com/search?q=миндаль"),
                ("Протеиновый батончик", 160, 80, "https://www.google.com/search?q=протеиновый+батончик"),
                ("Творог 0% с ягодами", 150, 65, "https://www.google.com/search?q=творог+0+с+ягодами"),
                ("Авокадо", 160, 90, "https://www.google.com/search?q=авокадо"),
            ]
        }
    }
}

def calculate_calories(gender: str, age: int, height: int, weight: int, goal: str) -> int:
    if gender == "Мужской":
        bmr = 10 * weight + 6.25 * height - 5 * age + 5
    else:
        bmr = 10 * weight + 6.25 * height - 5 * age - 161
    tdee = bmr * 1.375
    return int(tdee + 300) if goal == "Набор массы" else int(tdee - 400)

def generate_day_plan(goal: str, budget: str, day_num: int) -> tuple[str, int]:
    goal_key = "набор" if goal == "Набор массы" else "похудение"
    budget_key = "бюджетный" if budget == "Бюджетный" else "обычный"
    data = meals_db[goal_key][budget_key]
    
    text = f"📅 <b>День {day_num}</b>\n\n"
    day_cost = 0
    
    for meal_type in ["завтрак", "обед", "ужин", "перекус"]:
        name, cal, cost, link = random.choice(data[meal_type])
        text += f"<b>{meal_type.capitalize()}:</b> <a href='{link}'>{name}</a> — {cal} ккал\n"
        day_cost += cost
    
    return text, day_cost

goal_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Набор массы")], [KeyboardButton(text="Похудение")]], resize_keyboard=True)
period_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="1 день")], [KeyboardButton(text="3 дня")], [KeyboardButton(text="7 дней")]], resize_keyboard=True)
budget_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Бюджетный")], [KeyboardButton(text="Обычный")]], resize_keyboard=True)
gender_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Мужской")], [KeyboardButton(text="Женский")]], resize_keyboard=True)

@dp.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Привет! Я помогу составить план питания.\n\nВыбери цель:", reply_markup=goal_kb)
    await state.set_state(Form.goal)

@dp.message(Form.goal)
async def process_goal(message: Message, state: FSMContext):
    if message.text not in ["Набор массы", "Похудение"]:
        return await message.answer("Выбери кнопку")
    await state.update_data(goal=message.text)
    await message.answer("На сколько дней нужен план?", reply_markup=period_kb)
    await state.set_state(Form.period)

@dp.message(Form.period)
async def process_period(message: Message, state: FSMContext):
    mapping = {"1 день": 1, "3 дня": 3, "7 дней": 7}
    if message.text not in mapping:
        return await message.answer("Выбери кнопку")
    await state.update_data(days=mapping[message.text])
    await message.answer("Выбери бюджет:", reply_markup=budget_kb)
    await state.set_state(Form.budget)

@dp.message(Form.budget)
async def process_budget(message: Message, state: FSMContext):
    if message.text not in ["Бюджетный", "Обычный"]:
        return await message.answer("Выбери кнопку")
    await state.update_data(budget=message.text)
    await message.answer("Укажи пол:", reply_markup=gender_kb)
    await state.set_state(Form.gender)

@dp.message(Form.gender)
async def process_gender(message: Message, state: FSMContext):
    if message.text not in ["Мужской", "Женский"]:
        return await message.answer("Выбери кнопку")
    await state.update_data(gender=message.text)
    await message.answer("Введи возраст (числом):", reply_markup=ReplyKeyboardRemove())
    await state.set_state(Form.age)

@dp.message(Form.age)
async def process_age(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Введи только число")
    await state.update_data(age=int(message.text))
    await message.answer("Введи рост в см:")
    await state.set_state(Form.height)

@dp.message(Form.height)
async def process_height(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Введи только число")
    await state.update_data(height=int(message.text))
    await message.answer("Введи вес в кг:")
    await state.set_state(Form.weight)

@dp.message(Form.weight)
async def process_weight(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("Введи только число")

    data = await state.get_data()
    weight = int(message.text)
    calories = calculate_calories(data["gender"], data["age"], data["height"], weight, data["goal"])

    await message.answer(
        f"🎯 Цель: <b>{data['goal']}</b>\n"
        f"📅 Период: <b>{data['days']} дн.</b>\n"
        f"💰 Бюджет: <b>{data['budget']}</b>\n"
        f"🔥 Норма калорий: <b>{calories} ккал/день</b>\n\n"
        f"Загружаю план питания...",
        parse_mode="HTML"
    )

    total_cost = 0
    for day in range(1, data["days"] + 1):
        day_text, day_cost = generate_day_plan(data["goal"], data["budget"], day)
        total_cost += day_cost
        await message.answer(day_text, parse_mode="HTML", disable_web_page_preview=True)
        await asyncio.sleep(0.3)

    avg = total_cost // data["days"]
    await message.answer(
        f"💵 Примерная стоимость: <b>~{avg} ₽/день</b>\n"
        f"Всего за период: <b>~{total_cost} ₽</b>\n\n"
        f"Начать заново — /start",
        parse_mode="HTML"
    )
    await state.clear()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
