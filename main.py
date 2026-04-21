import asyncio
import random
import datetime
import time

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command

from config import TOKEN
from questions import questions
from database import *

bot = Bot(token=TOKEN)
dp = Dispatcher()

quiz_sessions = {}
daily_question = {}
daily_answered = {}

# =======================
# КАТЕГОРИИ
# =======================

categories_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Стандартизация ПО")],
        [KeyboardButton(text="Искусственный интеллект")],
        [KeyboardButton(text="Разработка Web-приложений")]
    ],
    resize_keyboard=True
)

# =======================
# ТАЙМЕР НА ВСЮ ВИКТОРИНУ
# =======================

async def quiz_timer(user_id, message):
    await asyncio.sleep(180)  # 3 минуты

    if user_id in quiz_sessions:
        session = quiz_sessions[user_id]

        score = session["score"]
        total = len(session["questions"])

        await message.answer(
            f"⏱ Время вышло!\n\nВаш результат: {score}/{total}"
        )

        del quiz_sessions[user_id]


# =======================
# ОТПРАВКА ВОПРОСА
# =======================

async def send_question(message: Message):

    user_id = message.from_user.id

    if user_id not in quiz_sessions:
        return

    session = quiz_sessions[user_id]

    # считаем оставшееся время
    elapsed = time.time() - session["start_time"]
    remaining = int(180 - elapsed)

    if remaining <= 0:
        return

    # если закончились вопросы
    if session["current"] >= len(session["questions"]):

        score = session["score"]
        total = len(session["questions"])

        await message.answer(
            f"🏁 Викторина завершена!\n\nРезультат: {score}/{total}"
        )

        del quiz_sessions[user_id]
        return

    q = session["questions"][session["current"]]

    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=i)] for i in q["options"]],
        resize_keyboard=True
    )

    total = len(session["questions"])

    await message.answer(
        f"❓ Вопрос {session['current']+1}/{total}\n\n"
        f"{q['question']}\n\n"
        f"⏳ Осталось: {remaining} сек",
        reply_markup=keyboard
    )


# =======================
# СТАРТ
# =======================

@dp.message(Command("start"))
async def start(message: Message):

    await add_user(message.from_user.id, message.from_user.username)

    await message.answer(
        "🎮 AI Quiz Game\n\n"
        "/quiz — начать викторину\n"
        "/daily — ежедневный вопрос\n"
        "/top — рейтинг"
    )


# =======================
# QUIZ
# =======================

@dp.message(Command("quiz"))
async def quiz(message: Message):

    await message.answer(
        "Выберите категорию",
        reply_markup=categories_keyboard
    )


# =======================
# ВЫБОР КАТЕГОРИИ
# =======================

@dp.message(F.text.in_([
    "Стандартизация ПО",
    "Искусственный интеллект",
    "Разработка Web-приложений"
]))
async def category_selected(message: Message):

    category = message.text

    category_questions = [
        q for q in questions if q["category"] == category
    ]

    random.shuffle(category_questions)

    # берём максимум 10 вопросов
    category_questions = category_questions[:10]

    quiz_sessions[message.from_user.id] = {
        "questions": category_questions,
        "current": 0,
        "score": 0,
        "start_time": time.time()
    }

    await message.answer("⏳ У вас есть 3 минуты на всю викторину!")

    asyncio.create_task(
        quiz_timer(message.from_user.id, message)
    )

    await send_question(message)


# =======================
# DAILY
# =======================

@dp.message(Command("daily"))
async def daily(message: Message):

    user_id = message.from_user.id
    today = datetime.date.today()

    if user_id in daily_answered and daily_answered[user_id] == today:
        await message.answer("📅 Вы уже отвечали сегодня!")
        return

    q = random.choice(questions)
    daily_question[user_id] = q

    keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=i)] for i in q["options"]],
        resize_keyboard=True
    )

    await message.answer(
        f"📅 Ежедневный вопрос\n\n{q['question']}\n\n⭐ +5 очков",
        reply_markup=keyboard
    )


# =======================
# ОТВЕТЫ
# =======================

@dp.message(F.text & ~F.text.startswith("/"))
async def answer(message: Message):

    user_id = message.from_user.id
    text = message.text.strip()

    # ===== DAILY =====
    if user_id in daily_question:

        q = daily_question[user_id]

        if text == q["answer"]:
            for _ in range(5):
                await add_score(user_id)

            await message.answer("🎉 Правильно! +5 очков")

        else:
            await message.answer(
                f"❌ Неправильно!\nПравильный ответ: {q['answer']}"
            )

        daily_answered[user_id] = datetime.date.today()
        del daily_question[user_id]
        return

    # ===== QUIZ =====
    if user_id not in quiz_sessions:
        return

    session = quiz_sessions[user_id]
    q = session["questions"][session["current"]]

    if text == q["answer"]:

        session["score"] += 1

        await add_score(user_id)
        await add_xp(user_id)

        await message.answer("✅ Правильно!")

    else:

        await message.answer(
            f"❌ Неправильно!\nПравильный ответ: {q['answer']}"
        )

    session["current"] += 1

    await send_question(message)


# =======================
# ТОП
# =======================

@dp.message(Command("top"))
async def top(message: Message):

    players = await get_top()

    if not players:
        await message.answer("Рейтинг пуст")
        return

    text = "🏆 Топ игроков\n\n"

    for i, p in enumerate(players, 1):
        text += f"{i}. {p[0]} — {p[1]} очков\n"

    await message.answer(text)


# =======================
# ЗАПУСК
# =======================

async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())