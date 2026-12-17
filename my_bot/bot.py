import json
import logging
import os
import random
import urllib.request

from dotenv import load_dotenv
import telebot
from telebot import types

from db import get_leaderboard, init_db, save_result

# Налаштування журналу подій (logging)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("bot.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

# Завантажуємо змінні з файлу .env
load_dotenv()

# Отримуємо токен бота
TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("Токен BOT_TOKEN не знайдено!")

# Створюємо бота та ініціалізуємо базу даних
bot = telebot.TeleBot(TOKEN)
init_db()

# База даних загадок про тварин (для режиму «Відгадай тварину» з підказкою)
animals = [
    {
        "question": "Яка тварина має найдовшу шию?",
        "answer": "жирафа",
        "hint": "Вона живе в Африці та харчується листям дерев.",
        "fact": "Язик жирафи може досягати приблизно 45 см."
    },
    {
        "question": "Яка тварина змінює колір шкіри?",
        "answer": "хамелеон",
        "hint": "Ця тварина має довгий липкий язик.",
        "fact": "Хамелеони можуть рухати очима незалежно одне від одного."
    },
    {
        "question": "Який птах не вміє літати, але чудово плаває?",
        "answer": "пінгвін",
        "hint": "Він живе переважно в Південній півкулі.",
        "fact": "Пінгвіни використовують крила як ласти під водою."
    },
    {
        "question": "Яка тварина має вісім щупалець?",
        "answer": "восьминіг",
        "hint": "Вона мешкає в морях та океанах.",
        "fact": "У восьминога три серця."
    },
    {
        "question": "Яка тварина спить догори ногами?",
        "answer": "кажан",
        "hint": "Це єдиний ссавець, здатний до активного польоту.",
        "fact": "Кажани орієнтуються в просторі за допомогою ехолокації."
    }
]

# Питання для детективної вікторини з інлайн-кнопками (5 рандомних питань + SQLite)
quiz_questions = [
    {
        "q": "Яка тварина має найдовшу шию?",
        "options": ["Слон", "Жирафа", "Страус", "Верблюд"],
        "answer": 1,
        "fact": "Язик жирафи може досягати приблизно 45 см."
    },
    {
        "q": "Яка тварина змінює колір шкіри для маскування?",
        "options": ["Хамелеон", "Гекон", "Ігуана", "Варан"],
        "answer": 0,
        "fact": "Хамелеони можуть рухати очима незалежно одне від одного."
    },
    {
        "q": "Який птах не вміє літати, але чудово плаває?",
        "options": ["Альбатрос", "Пелікан", "Пінгвін", "Фламінго"],
        "answer": 2,
        "fact": "Пінгвіни використовують крила як ласти під водою."
    },
    {
        "q": "Яка тварина має вісім щупалець та три серця?",
        "options": ["Кальмар", "Восьминіг", "Медуза", "Каракатиця"],
        "answer": 1,
        "fact": "У восьминога три серця та блакитна кров."
    },
    {
        "q": "Який єдиний ссавець здатний до активного польоту та спить догори ногами?",
        "options": ["Летюча білка", "Кажан", "Лінивець", "Коала"],
        "answer": 1,
        "fact": "Кажани орієнтуються в просторі за допомогою ехолокації."
    },
    {
        "q": "Який птах може повертати голову приблизно на 270 градусів?",
        "options": ["Сова", "Орел", "Дятел", "Ворон"],
        "answer": 0,
        "fact": "Сови літають майже безшумно завдяки особливій будові пір'я."
    },
    {
        "q": "Хто з цих тварин передає інформацію про їжу за допомогою танцю?",
        "options": ["Мураха", "Бджола", "Метелик", "Світлячок"],
        "answer": 1,
        "fact": "Танець бджіл показує напрямок і відстань до квітів."
    }
]

# Цікаві факти про тварин
facts = [
    "🐘 Слони можуть спілкуватися за допомогою низькочастотних звуків.",
    "🐬 Дельфіни мають власні характерні свисти.",
    "🦉 Сови можуть повертати голову приблизно на 270 градусів.",
    "🐙 У восьминога три серця.",
    "🦒 Жирафи мають унікальний візерунок плям.",
    "🐝 Бджоли передають інформацію про їжу за допомогою танцю."
]

# Зберігаємо активні загадки та сесії вікторини
user_questions = {}
user_quizzes = {}


# Відкриті API (живі дані)
def get_cat_fact() -> str:
    """Отримує живий факт про котів із відкритого API catfact.ninja."""
    url = "https://catfact.ninja/fact"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["fact"]


def get_random_dog_image() -> str:
    """Отримує посилання на випадкове фото собаки з відкритого API dog.ceo."""
    url = "https://dog.ceo/api/breeds/image/random"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data["message"]


# Головне меню
def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)

    markup.add(
        types.KeyboardButton("🔎 Відгадати тварину"),
        types.KeyboardButton("🎯 Вікторина (5 питань)")
    )
    markup.add(
        types.KeyboardButton("🏆 Таблиця лідерів"),
        types.KeyboardButton("🧠 Цікавий факт")
    )
    markup.add(
        types.KeyboardButton("🐕 Фото собаки"),
        types.KeyboardButton("❓ Допомога")
    )

    return markup


# Надсилання чергового питання вікторини з інлайн-кнопками
def send_quiz_question(chat_id: int, user_id: int):
    session = user_quizzes.get(user_id)
    if not session:
        return

    idx = session["index"]
    questions = session["questions"]

    if idx >= len(questions):
        score = session["score"]
        total = len(questions)
        username = session["username"]
        save_result(user_id, username, score, total)
        logger.info("Користувач %s (%s) завершив вікторину: %d/%d", username, user_id, score, total)
        bot.send_message(
            chat_id,
            f"🕵️ Розслідування завершено!\n"
            f"Твій результат: <b>{score} з {total}</b>.\n\n"
            f"Переглянути таблицю лідерів: /top",
            parse_mode="HTML",
            reply_markup=main_menu()
        )
        user_quizzes.pop(user_id, None)
        return

    item = questions[idx]
    markup = types.InlineKeyboardMarkup(row_width=1)
    for opt_idx, option_text in enumerate(item["options"]):
        cb_data = f"quiz:{user_id}:{idx}:{opt_idx}"
        markup.add(types.InlineKeyboardButton(text=option_text, callback_data=cb_data))

    bot.send_message(
        chat_id,
        f"🔍 Питання {idx + 1}/{len(questions)}:\n\n{item['q']}",
        reply_markup=markup
    )


# Команда старт
@bot.message_handler(commands=["start", "menu"])
def start(message):
    logger.info("Команда %s від %s (%s)", message.text, message.from_user.username, message.from_user.id)
    bot.send_message(
        message.chat.id,
        "🕵️ Вітаю у світі детективів тварин!\n\n"
        "Тут ти зможеш розгадувати загадки, проходи
    print("🕵️ Детективний світ тварин запущено!")

    bot.infinity_polling()
