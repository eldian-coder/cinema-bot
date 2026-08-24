import asyncio
import logging
import os
import sys
from aiogram import Bot, Dispatcher, html
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo

# Django muhitini yuklaymiz (Aiogram ichida Django ORM ishlatish uchun)
import django
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from asgiref.sync import sync_to_async
from users.models import UserProfile

from environs import Env

env = Env()
env.read_env()

TOKEN = env.str("BOT_TOKEN")

dp = Dispatcher()

@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    # Foydalanuvchini bazaga async tarzda saqlaymiz yoki yangilaymiz
    await sync_to_async(UserProfile.objects.update_or_create)(
        telegram_id=message.from_user.id,
        defaults={
            'username': message.from_user.username,
            'first_name': message.from_user.first_name
        }
    )

    # Mini App tugmasi
    web_app_url = "https://your-domain.com"  # Mini app frontend URL
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🎬 Kinolarni ko'rish (Mini App)", 
                    web_app=WebAppInfo(url=web_app_url)
                )
            ]
        ]
    )

    await message.answer(
        f"Hush kelibsiz, {html.bold(message.from_user.full_name)}!\n\n"
        f"Kinolarni ko'rish va xarid qilish uchun pastdagi tugmani bosing:",
        reply_markup=keyboard
    )

async def main() -> None:
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())