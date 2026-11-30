"""Telegram-бот «Склад-симулятор».
Запуск: python bot.py  (перед этим задайте переменную BOT_TOKEN)
"""
import logging
import os

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

from game import LEVELS, rank

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

WELCOME = (
    "📦 <b>Склад-симулятор</b>\n\n"
    "Вы директор магазина кроссовок. Вам предстоит пройти "
    f"{len(LEVELS)} уровней и узнать, как метод списания запасов "
    "(<b>FIFO</b> или <b>средняя цена</b>) меняет себестоимость и прибыль.\n\n"
    "За каждый верный ответ — 1 балл. В конце получите звание. Готовы?"
)


def level_keyboard(level):
    """Кнопки с вариантами ответа."""
    buttons = [
        [InlineKeyboardButton(text, callback_data=f"a:{i}")]
        for i, text in enumerate(level.options)
    ]
    return InlineKeyboardMarkup(buttons)


def level_text(index):
    level = LEVELS[index]
    return f"<b>{level.title}</b>  ({index + 1}/{len(LEVELS)})\n\n{level.text}"


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("▶️ Начать игру", callback_data="play")]])
    await update.message.reply_text(WELCOME, parse_mode=ParseMode.HTML, reply_markup=keyboard)


async def play(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Нажата кнопка «Начать» — обнуляем игру и показываем уровень 1."""
    query = update.callback_query
    await query.answer()
    context.user_data["level"] = 0
    context.user_data["score"] = 0
    context.user_data["answered"] = False
    await query.message.reply_text(
        level_text(0), parse_mode=ParseMode.HTML, reply_markup=level_keyboard(LEVELS[0])
    )


async def answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Игрок выбрал вариант ответа."""
    query = update.callback_query
    await query.answer()

    if "level" not in context.user_data:
        await query.message.reply_text("Нажмите /start, чтобы начать игру.")
        return
    if context.user_data.get("answered"):
        return  # защита от двойного нажатия

    index = context.user_data["level"]
    level = LEVELS[index]
    chosen = int(query.data.split(":")[1])
    context.user_data["answered"] = True

    if chosen == level.correct:
        context.user_data["score"] += 1
        verdict = "✅ <b>Верно!</b>"
    else:
        verdict = f"❌ <b>Не совсем.</b> Правильный ответ: <b>{level.options[level.correct]}</b>"

    is_last = index == len(LEVELS) - 1
    next_label = "🏁 Узнать результат" if is_last else "➡️ Дальше"
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton(next_label, callback_data="next")]])

    await query.edit_message_text(
        f"<b>{level.title}</b>\n\n{verdict}\n\n{level.explanation}",
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard,
    )


async def next_level(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Кнопка «Дальше»."""
    query = update.callback_query
    await query.answer()

    if "level" not in context.user_data or not context.user_data.get("answered"):
        return

    context.user_data["level"] += 1
    context.user_data["answered"] = False
    index = context.user_data["level"]

    if index >= len(LEVELS):
        score = context.user_data["score"]
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔄 Играть снова", callback_data="play")]])
        await query.message.reply_text(
            f"🏁 <b>Игра окончена!</b>\n\nВаш результат: <b>{score} из {len(LEVELS)}</b>\n"
            f"Ваше звание: <b>{rank(score)}</b>\n\n"
            "Главный вывод: при одних и тех же закупках и продажах метод списания "
            "запасов меняет прибыль. Поэтому компания обязана выбрать метод и "
            "применять его постоянно.",
            parse_mode=ParseMode.HTML,
            reply_markup=keyboard,
        )
        return

    await query.message.reply_text(
        level_text(index), parse_mode=ParseMode.HTML, reply_markup=level_keyboard(LEVELS[index])
    )


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise SystemExit("Не найден BOT_TOKEN. Задайте токен бота в переменной окружения.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(play, pattern="^play$"))
    app.add_handler(CallbackQueryHandler(answer, pattern=r"^a:\d+$"))
    app.add_handler(CallbackQueryHandler(next_level, pattern="^next$"))
    app.run_polling()


if __name__ == "__main__":
    main()
