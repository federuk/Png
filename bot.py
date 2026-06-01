import asyncio
import logging
import io
import uuid

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, BufferedInputFile
from aiogram.filters import CommandStart, Command
from aiogram.fsm.storage.memory import MemoryStorage
from PIL import Image

from config import BOT_TOKEN
from image_utils import split_image_to_stickers, calc_grid

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


@dp.message(CommandStart())
async def cmd_start(message: Message):
    await message.answer(
        "👋 Привет! Я превращу твою фотографию в стикер-пак.\n\n"
        "📸 Просто отправь мне фото (как документ для лучшего качества), "
        "и я:\n"
        "1. Разрежу его на квадратики по пропорциям\n"
        "2. Создам из них стикер-пак в Telegram\n\n"
        "⚠️ <b>Важно:</b> перед созданием пака выполни команду /setname для "
        "задания имени пака, иначе будет использовано случайное.\n\n"
        "Команды:\n"
        "/setname — задать имя стикер-пака\n"
        "/help — помощь",
        parse_mode="HTML",
    )


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "ℹ️ <b>Как пользоваться ботом:</b>\n\n"
        "1. Отправь фото (лучше как <b>файл/документ</b>, чтобы не потерять качество)\n"
        "2. Бот нарежет его на квадраты (до 50 штук) пропорционально размерам\n"
        "3. Каждый квадрат станет стикером 512×512 px\n"
        "4. Бот создаст стикер-пак и пришлёт ссылку\n\n"
        "📐 <b>Логика нарезки:</b>\n"
        "• Соотношение сторон → сетка W×H\n"
        "• W×H ≤ 50 квадратиков\n"
        "• Каждый квадрат обрезается точно, без белых полос\n\n"
        "/setname — задать короткое имя пака (латиница, цифры, _)",
        parse_mode="HTML",
    )


# Хранилище имён паков (в памяти; для продакшн замени на БД/Redis)
user_pack_names: dict[int, str] = {}


@dp.message(Command("setname"))
async def cmd_setname(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer(
            "Укажи имя пака после команды, например:\n"
            "<code>/setname my_cool_pack</code>\n\n"
            "Требования: только латиница, цифры и подчёркивание.",
            parse_mode="HTML",
        )
        return

    name = args[1].strip()
    if not name.replace("_", "").isalnum() or not name.isascii():
        await message.answer("❌ Имя должно содержать только латинские буквы, цифры и _")
        return

    user_pack_names[message.from_user.id] = name
    await message.answer(f"✅ Имя пака сохранено: <code>{name}</code>", parse_mode="HTML")


@dp.message(F.photo | (F.document & F.document.mime_type.startswith("image/")))
async def handle_photo(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username

    if not username:
        await message.answer(
            "❌ У тебя нет username в Telegram. "
            "Стикер-паки можно создавать только для пользователей с @username.\n"
            "Задай username в настройках Telegram и попробуй снова."
        )
        return

    await message.answer("⏳ Получаю фото...")

    if message.photo:
        file_id = message.photo[-1].file_id
    else:
        file_id = message.document.file_id

    file = await bot.get_file(file_id)
    file_bytes = await bot.download_file(file.file_path)
    img_data = file_bytes.read()

    try:
        img = Image.open(io.BytesIO(img_data)).convert("RGBA")
    except Exception as e:
        await message.answer(f"❌ Не удалось открыть изображение: {e}")
        return

    w, h = img.size
    cols, rows = calc_grid(w, h)
    total = cols * rows

    await message.answer(
        f"📐 Размер: {w}×{h} px\n"
        f"🔲 Сетка: {cols}×{rows} = {total} стикеров\n"
        f"✂️ Нарезаю..."
    )

    sticker_images = split_image_to_stickers(img, cols, rows)

    base_name = user_pack_names.get(user_id) or f"img_{uuid.uuid4().hex[:6]}"
    bot_info = await bot.get_me()
    pack_name = f"{base_name}_by_{bot_info.username}"
    pack_title = f"Pack by @{username}"

    await message.answer(f"🎨 Создаю стикер-пак <code>{pack_name}</code>...", parse_mode="HTML")

    try:
        await bot.delete_sticker_set(pack_name)
    except Exception:
        pass

    first_buf = io.BytesIO()
    sticker_images[0].save(first_buf, format="PNG")
    first_buf.seek(0)

    try:
        await bot.create_new_sticker_set(
            user_id=user_id,
            name=pack_name,
            title=pack_title,
            stickers=[
                {
                    "sticker": BufferedInputFile(first_buf.read(), filename="sticker_0.png"),
                    "emoji_list": ["🖼️"],
                    "format": "static",
                }
            ],
            sticker_format="static",
        )
    except Exception as e:
        await message.answer(
            f"❌ Ошибка создания стикер-пака: <code>{e}</code>\n\n"
            "Возможные причины:\n"
            "• Пак с таким именем уже существует\n"
            "• Попробуй /setname с другим именем",
            parse_mode="HTML",
        )
        return

    errors = 0
    for i, sticker_img in enumerate(sticker_images[1:], start=1):
        buf = io.BytesIO()
        sticker_img.save(buf, format="PNG")
        buf.seek(0)
        try:
            await bot.add_sticker_to_set(
                user_id=user_id,
                name=pack_name,
                sticker={
                    "sticker": BufferedInputFile(buf.read(), filename=f"sticker_{i}.png"),
                    "emoji_list": ["🖼️"],
                    "format": "static",
                },
            )
        except Exception as e:
            logger.warning(f"Sticker {i} failed: {e}")
            errors += 1

        if i % 5 == 0:
            await asyncio.sleep(0.5)

    success = total - errors
    await message.answer(
        f"✅ Готово! Добавлено {success}/{total} стикеров.\n\n"
        f"🔗 Стикер-пак: https://t.me/addstickers/{pack_name}",
        parse_mode="HTML",
    )


@dp.message()
async def fallback(message: Message):
    await message.answer("📸 Отправь мне фото, и я сделаю из него стикер-пак! Или /help для помощи.")


async def main():
    logger.info("Bot starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
