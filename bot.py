import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, BotCommand, BotCommandScopeDefault, BotCommandScopeAllPrivateChats
from aiogram.filters import Command, CommandStart
from aiogram.enums import ChatAction
from contextlib import suppress
from config import settings
from context_manager import ContextManager
from api_client import LLMClient


def setup_logging():
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        handlers=[
            logging.FileHandler("logs/app.log", encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
    err_logger = logging.getLogger("errors")
    err_handler = logging.FileHandler("logs/errors.log", encoding="utf-8")
    err_logger.addHandler(err_handler)
    return err_logger


setup_logging()
logger = logging.getLogger(__name__)

ctx = ContextManager(max_messages=10)
llm = LLMClient()
bot = Bot(token=settings.bot_token)
dp = Dispatcher()

SYSTEM_PROMPT = "Ты — полезный ассистент. Отвечай на русском языке."
USER_STYLE = {}
STYLES = {
    "brief": "Ты — полезный ассистент. Отвечай кратко и по делу.",
    "balanced": "Ты — полезный ассистент. Будь дружелюбным и содержательным.",
    "creative": "Ты — полезный ассистент. Отвечай креативно, предлагая идеи, но оставайся полезным.",
}

async def on_startup(bot: Bot):
    """Очищает старое меню и добавляет наше (/start, /reset)."""
    logger.info("Настройка меню команд бота…")
    # Очистка команд в стандартной и приватной областях
    try:
        await bot.delete_my_commands(scope=BotCommandScopeDefault())
        await bot.delete_my_commands(scope=BotCommandScopeAllPrivateChats())
    except Exception as e:
        logger.warning(f"Не удалось очистить старые команды: {e}")

    commands = [
        BotCommand(command="start", description="Приветствие бота"),
        BotCommand(command="help", description="Краткая справка"),
        BotCommand(command="reset", description="Очистить контекст"),
        BotCommand(command="reset_last", description="Сбросить последние N сообщений"),
        BotCommand(command="style", description="Сменить стиль ответа"),
    ]

    # Установка команд
    await bot.set_my_commands(commands=commands, scope=BotCommandScopeDefault())
    await bot.set_my_commands(commands=commands, scope=BotCommandScopeAllPrivateChats())
    logger.info("Команды установлены: /start, /help, /reset, /reset_last, /style")


@dp.message(CommandStart())
async def handle_start(message: Message):
    # Подстраховка: если меню не отображается, установим команды ещё раз
    with suppress(Exception):
        commands = [
            BotCommand(command="start", description="Приветствие бота"),
            BotCommand(command="help", description="Краткая справка"),
            BotCommand(command="reset", description="Очистить контекст"),
            BotCommand(command="reset_last", description="Сбросить последние N сообщений"),
            BotCommand(command="style", description="Сменить стиль ответа"),
        ]
        await bot.set_my_commands(commands=commands, scope=BotCommandScopeDefault())
        await bot.set_my_commands(commands=commands, scope=BotCommandScopeAllPrivateChats())
    await message.answer(
        "Привет! Я AI-бот с контекстом. Пиши сообщения, а для очистки используй /reset или команду 'очистить контекст'."
    )


@dp.message(Command("help"))
async def handle_help(message: Message):
    await message.answer(
        "Доступные команды:\n"
        "/start — приветствие\n"
        "/help — краткая справка\n"
        "/reset — очистить контекст\n"
        "/reset_last N — удалить последние N сообщений из истории\n"
        "/style [brief|balanced|creative] — сменить стиль ответа"
    )


@dp.message(Command("reset"))
async def handle_reset_cmd(message: Message):
    ctx.reset(message.from_user.id)
    await message.answer("Контекст очищен.")


@dp.message(F.text.lower().in_(["очистить контекст", "reset"]))
async def handle_reset_text(message: Message):
    ctx.reset(message.from_user.id)
    await message.answer("Контекст очищен.")


@dp.message(F.text)
async def handle_dialog(message: Message):
    user_id = message.from_user.id
    text = message.text.strip()
    try:
        # Запускаем индикатор "печатает" сразу и поддерживаем его, пока формируется ответ
        async def _typing_loop(chat_id: int):
            try:
                while True:
                    await bot.send_chat_action(chat_id, action=ChatAction.TYPING)
                    await asyncio.sleep(3)
            except asyncio.CancelledError:
                return

        # Немедленный тик
        await bot.send_chat_action(message.chat.id, action=ChatAction.TYPING)
        typing_task = asyncio.create_task(_typing_loop(message.chat.id), name=f"typing_loop_{message.chat.id}")

        style_key = USER_STYLE.get(user_id, "balanced")
        system_prompt = STYLES.get(style_key, SYSTEM_PROMPT)
        messages = [{"role": "system", "content": system_prompt}] + ctx.get(user_id) + [
            {"role": "user", "content": text}
        ]

        reply, meta = llm.chat(messages)

        ctx.add_user_message(user_id, text)
        ctx.add_assistant_message(user_id, reply)

        logging.info({
            "user_id": user_id,
            "provider": meta.get("provider"),
            "model": meta.get("model"),
            "temperature": meta.get("temperature"),
            "max_tokens": meta.get("max_tokens"),
            "latency_ms": meta.get("latency_ms"),
            "usage_prompt_tokens": meta.get("usage_prompt_tokens"),
            "usage_completion_tokens": meta.get("usage_completion_tokens"),
            "usage_total_tokens": meta.get("usage_total_tokens"),
            "request_id": meta.get("request_id"),
            "approx_cost_usd": meta.get("approx_cost_usd"),
            "style": style_key,
        })

        await message.answer(reply or "🤖 (пустой ответ модели)")
    except Exception:
        logging.getLogger("errors").exception("dialog_error")
        await message.answer("⚠️ Сейчас сервис недоступен. Попробуйте позже.")
    finally:
        # Останавливаем индикатор "печатает" после ответа или ошибки
        if 'typing_task' in locals() and typing_task:
            typing_task.cancel()
            with suppress(asyncio.CancelledError):
                await typing_task


async def main():
    settings.validate()
    logger.info("Запуск Telegram бота...")
    dp.startup.register(on_startup)
    await dp.start_polling(bot)


@dp.message(Command("style"))
async def handle_style(message: Message):
    user_id = message.from_user.id
    parts = message.text.split()
    if len(parts) == 1:
        await message.answer("Использование: /style [brief|balanced|creative]")
        return
    style = parts[1].strip().lower()
    if style not in STYLES:
        await message.answer("Доступные стили: brief, balanced, creative")
        return
    USER_STYLE[user_id] = style
    await message.answer(f"Стиль ответа установлен: {style}")


@dp.message(Command("reset_last"))
async def handle_reset_last(message: Message):
    user_id = message.from_user.id
    parts = message.text.split()
    n = 1
    if len(parts) > 1:
        try:
            n = max(1, int(parts[1]))
        except Exception:
            await message.answer("Использование: /reset_last N (N — целое число)")
            return
    ctx.reset_last(user_id, n)
    await message.answer(f"Удалено последних сообщений: {n}")


if __name__ == "__main__":
    asyncio.run(main())