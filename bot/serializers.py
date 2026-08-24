import os
from aiogram import Bot
from aiogram.types import Message
from environs import Env

env = Env()
env.read_env()

BOT_TOKEN = env.str("BOT_TOKEN")

async def deliver_purchased_movie(chat_id: int, telegram_file_id: str, movie_title: str):
    bot = Bot(token=BOT_TOKEN)
    try:
        await bot.send_video(
            chat_id=chat_id,
            video=telegram_file_id,
            caption=f"🎬 <b>{movie_title}</b>\n\nXaridingiz uchun rahmat! Maroqli tomosha tilaymiz.",
            parse_mode="HTML",
            protect_content=True  # Senior feature: Hech kim videoni yuklab yoki tarqatib ololmaydi
        )
    finally:
        await bot.session.close()