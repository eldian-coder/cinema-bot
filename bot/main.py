import asyncio
import logging
import sys
import os
import re
from environs import Env
from aiogram import Bot, Dispatcher, html, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    Message, InlineKeyboardMarkup, InlineKeyboardButton, 
    WebAppInfo, CallbackQuery
)
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# Django muhitini sozlash
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")

try:
    import django
    django.setup()
except Exception as e:
    print(f"Django setup error: {e}")

from asgiref.sync import sync_to_async
from users.models import UserProfile
from cinema.models import Movie, Genre

env = Env()
env.read_env()
TOKEN = env.str("BOT_TOKEN")
ADMIN_ID = env.int("ADMIN_ID", default=0)

dp = Dispatcher(storage=MemoryStorage())


# --- FSM (Holatlar) ---
class AddMovieState(StatesGroup):
    waiting_for_title = State()
    waiting_for_description = State()
    waiting_for_genre = State()
    waiting_for_price = State()
    waiting_for_poster = State()
    waiting_for_video = State()


# --- Admin Tekshiruvi Filter ---
def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


@dp.message(CommandStart())
async def command_start_handler(message: Message) -> None:
    await sync_to_async(UserProfile.objects.update_or_create)(
        telegram_id=message.from_user.id,
        defaults={
            'username': message.from_user.username,
            'first_name': message.from_user.first_name
        }
    )

    web_app_url = env.str("WEB_APP_URL", "https://your-domain.com")
    
    buttons = [
        [InlineKeyboardButton(text="🎬 Cinema Mini App", web_app=WebAppInfo(url=web_app_url))]
    ]
    
    if is_admin(message.from_user.id):
        text_admin = "\n\n🔑 <b>Admin rejimi:</b> Kino qo'shish uchun /add_movie buyrug'ini yuboring."
    else:
        text_admin = ""

    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)

    await message.answer(
        f"Hush kelibsiz, {html.bold(message.from_user.full_name)}!\n\n"
        f"Kinolarni tomosha qilish va yuklab olish uchun quyidagi tugmani bosing:{text_admin}",
        reply_markup=keyboard
    )


# ==========================================
# ADMIN: KINO QO'SHISH FSM HANDLERLARI
# ==========================================

@dp.message(Command("add_movie"))
async def start_add_movie(message: Message, state: FSMContext):
    if not is_admin(message.from_user.id):
        await message.answer("❌ Sizda admin huquqi yo'q!")
        return

    await state.set_state(AddMovieState.waiting_for_title)
    await message.answer("🎬 <b>Yangi kino nomini kiriting:</b>")


@dp.message(AddMovieState.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(AddMovieState.waiting_for_description)
    await message.answer("📝 <b>Kino tavsifini (description) kiriting:</b>")


@dp.message(AddMovieState.waiting_for_description)
async def process_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    
    # Janrlarni bazadan olish
    genres = await sync_to_async(list)(Genre.objects.all())
    
    if not genres:
        default_genre, _ = await sync_to_async(Genre.objects.get_or_create)(
            name="Action", slug="action", theme="action"
        )
        genres = [default_genre]

    buttons = [
        [InlineKeyboardButton(text=g.name, callback_data=f"genre_{g.id}")] for g in genres
    ]
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    
    await state.set_state(AddMovieState.waiting_for_genre)
    await message.answer("🎭 <b>Kino janrini tanlang:</b>", reply_markup=keyboard)


@dp.callback_query(AddMovieState.waiting_for_genre, F.data.startswith("genre_"))
async def process_genre(callback: CallbackQuery, state: FSMContext):
    genre_id = int(callback.data.split("_")[1])
    await state.update_data(genre_id=genre_id)
    await callback.answer()
    
    await state.set_state(AddMovieState.waiting_for_price)
    await callback.message.answer(
        "💰 <b>Kino narxini kiriting (USD, masalan: 4.99):</b>\n\n"
        "<i>Eslatma: Agar kino bepul bo'lsa, /skip deb yuboring.</i>"
    )


@dp.message(AddMovieState.waiting_for_price)
async def process_price(message: Message, state: FSMContext):
    # Agar /skip buyrug'i yuborilsa, bepul deb belgilaymiz
    if message.text and message.text.strip().lower() == "/skip":
        price = 0.0
        is_free = True
    else:
        try:
            price = float(message.text.replace(",", "."))
            is_free = (price == 0)
        except ValueError:
            await message.answer(
                "⚠️ Iltimos, faqat raqam kiriting (masalan: 5 yoki 3.50) yoki bepul kino uchun /skip buyrug'ini bosing:"
            )
            return

    await state.update_data(price=price, is_free=is_free)
    await state.set_state(AddMovieState.waiting_for_poster)
    await message.answer("🖼 <b>Kino posteri (rasmi) uchun URL havolasini yuboring:</b>")


@dp.message(AddMovieState.waiting_for_poster)
async def process_poster(message: Message, state: FSMContext):
    if not message.text or not message.text.startswith("http"):
        await message.answer("⚠️ Iltimos, to'g'ri rasm URL manzilini yuboring (http:// yoki https://):")
        return

    await state.update_data(poster_url=message.text)
    await state.set_state(AddMovieState.waiting_for_video)
    await message.answer("📹 <b>Endi kino videosini botga yuboring (video fayl sifatida):</b>")


@dp.message(AddMovieState.waiting_for_video, F.video)
async def process_video(message: Message, state: FSMContext):
    file_id = message.video.file_id
    data = await state.get_data()

    # Title'dan Slug hosil qilish
    slug = re.sub(r'[^a-zA-Z0-9]+', '-', data['title'].lower()).strip('-')

    def save_movie():
        genre = Genre.objects.get(id=data['genre_id'])
        return Movie.objects.create(
            title=data['title'],
            slug=slug,
            description=data['description'],
            genre=genre,
            price=data['price'],
            poster_url=data['poster_url'],
            telegram_file_id=file_id,
            is_free=data.get('is_free', False)
        )

    try:
        movie = await sync_to_async(save_movie)()
        price_text = "Bepul 🎁" if movie.is_free else f"{movie.price} $"
        await message.answer(
            f"✅ <b>Kino muvaffaqiyatli saqlandi!</b>\n\n"
            f"🎬 <b>Nomi:</b> {movie.title}\n"
            f"💰 <b>Narxi:</b> {price_text}\n"
            f"🆔 <b>File ID:</b> <code>{file_id}</code>"
        )
    except Exception as e:
        await message.answer(f"❌ Saqlashda xatolik yuz berdi: {e}")

    await state.clear()


async def main() -> None:
    bot = Bot(token=TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await dp.start_polling(bot)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    asyncio.run(main())