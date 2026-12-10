import telebot
from telebot import types

from config import TOKEN
from api_service import get_random_fact, get_fact_by_topic, ApiRequestError
from storage import get_user_settings, update_user_settings

bot = telebot.TeleBot(TOKEN)

def main_keyboard(user_id):
    settings = get_user_settings(user_id)
    fav = settings["fav_topic"]

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.row("Случайный факт", "Найти по теме")
    markup.row(f"Любимая тема: {fav}", "Настройки")
    return markup

def format_fact_message(fact):
    msg = f"*{fact['title']}*\n\n{fact['text']}"
    if fact["url"]:
        msg += f"\n\n[Читать подробнее]({fact['url']})"
    return msg

@bot.message_handler(commands=["start", "help"])
def handle_start(message):
    user_id = message.from_user.id
    get_user_settings(user_id)

    text = (
        "Привет! Я бот с интересными фактами из базы знаний.\n\n"
        "Что я умею:\n"
        "— присылать случайный факт;\n"
        "— искать информацию по любому твоему слову или теме;\n"
        "— запоминать твою любимую тему и формат текста в настройках."
    )
    bot.send_message(
        message.chat.id,
        text,
        reply_markup=main_keyboard(user_id),
    )

@bot.message_handler(func=lambda m: m.text == "Случайный факт")
def handle_random(message):
    user_id = message.from_user.id
    settings = get_user_settings(user_id)

    bot.send_chat_action(message.chat.id, "typing")
    try:
        fact = get_random_fact(short_mode=settings["short_mode"])
        update_user_settings(user_id, facts_count=settings["facts_count"] + 1)
        bot.send_message(
            message.chat.id,
            format_fact_message(fact),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except ApiRequestError as err:
        bot.send_message(message.chat.id, f"Ошибка: {err}")

@bot.message_handler(func=lambda m: m.text == "Найти по теме")
def ask_topic(message):
    msg = bot.send_message(
        message.chat.id,
        "Напиши тему или слово (например: *Байкал*, *лев*, *программирование*):",
        parse_mode="Markdown",
    )
    bot.register_next_step_handler(msg, process_topic_search)

def process_topic_search(message):
    if not message.text:
        bot.send_message(message.chat.id, "Нужно отправить именно текстовый запрос.")
        return

    if message.text in ["Случайный факт", "Настройки"] or message.text.startswith("Любимая тема:"):
        bot.send_message(message.chat.id, "Поиск отменен.", reply_markup=main_keyboard(message.from_user.id))
        return

    user_id = message.from_user.id
    settings = get_user_settings(user_id)

    bot.send_chat_action(message.chat.id, "typing")
    try:
        fact = get_fact_by_topic(message.text, short_mode=settings["short_mode"])
        update_user_settings(user_id, facts_count=settings["facts_count"] + 1)
        bot.send_message(
            message.chat.id,
            format_fact_message(fact),
            parse_mode="Markdown",
            disable_web_page_preview=True,
            reply_markup=main_keyboard(user_id),
        )
    except ApiRequestError as err:
        bot.send_message(
            message.chat.id,
            f"{err}",
            reply_markup=main_keyboard(user_id),
        )

@bot.message_handler(func=lambda m: m.text and m.text.startswith("Любимая тема:"))
def handle_fav_topic(message):
    user_id = message.from_user.id
    settings = get_user_settings(user_id)
    topic = settings["fav_topic"]

    bot.send_chat_action(message.chat.id, "typing")
    try:
        fact = get_fact_by_topic(topic, short_mode=settings["short_mode"])
        update_user_settings(user_id, facts_count=settings["facts_count"] + 1)
        bot.send_message(
            message.chat.id,
            format_fact_message(fact),
            parse_mode="Markdown",
            disable_web_page_preview=True,
        )
    except ApiRequestError as err:
        bot.send_message(message.chat.id, f"{err}")

@bot.message_handler(func=lambda m: m.text == "Настройки")
def handle_settings(message):
    user_id = message.from_user.id
    settings = get_user_settings(user_id)

    mode_str = "Краткий (2 предложения)" if settings["short_mode"] else "Полный текст"
    text = (
        f"*Твои настройки:*\n"
        f"— Режим вывода: {mode_str}\n"
        f"— Любимая тема: {settings['fav_topic']}\n"
        f"— Изучено фактов: {settings['facts_count']}"
    )

    inline = types.InlineKeyboardMarkup()
    inline.add(types.InlineKeyboardButton("Сменить режим (краткий/полный)", callback_data="toggle_mode"))
    inline.add(types.InlineKeyboardButton("Изменить любимую тему", callback_data="change_fav"))

    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=inline)

@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    user_id = call.from_user.id
    settings = get_user_settings(user_id)

    if call.data == "toggle_mode":
        new_mode = not settings["short_mode"]
        update_user_settings(user_id, short_mode=new_mode)
        mode_str = "Краткий (2 предложения)" if new_mode else "Полный текст"
        bot.answer_callback_query(call.id, f"Включен режим: {mode_str}")
        bot.edit_message_text(
            f"Режим вывода изменен на: *{mode_str}*",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
        )

    elif call.data == "change_fav":
        bot.answer_callback_query(call.id)
        msg = bot.send_message(call.message.chat.id, "Введи новую любимую тему (одним словом или фразой):")
        bot.register_next_step_handler(msg, save_new_fav_topic)

def save_new_fav_topic(message):
    if not message.text:
        bot.send_message(message.chat.id, "Нужно ввести текст.")
        return

    user_id = message.from_user.id
    new_topic = message.text.strip()
    update_user_settings(user_id, fav_topic=new_topic)

    bot.send_message(
        message.chat.id,
        f"Любимая тема обновлена на «{new_topic}»!",
        reply_markup=main_keyboard(user_id),
    )

@bot.message_handler(func=lambda m: True)
def handle_unknown(message):
    process_topic_search(message)

if __name__ == "__main__":
    print("Бот запущен...")
    bot.infinity_polling()
