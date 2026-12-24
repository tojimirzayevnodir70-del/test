import asyncio
import os
import tempfile
from aiohttp import web

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, FSInputFile
from aiogram.filters import CommandStart
from aiogram.enums import ChatAction
# wefwerfewrkljghwelkjghwlekjgh
TOKEN = os.environ.get("BOT_TOKEN", "9132966129:AAHTCmNWLnN9NOEw2Eb9QecynvVewKvTVS0")

bot = Bot(token=TOKEN)
dp = Dispatcher()

# wefwerferfqwefeqrf
@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "👋 Assalomu alaykum!\n\n"
        "🎥 Menga oddiy video yuboring.\n"
        "Men uni dumaloq video xabar qilib qaytaraman! 🔵"
    )


async def get_duration(path):
    process = await asyncio.create_subprocess_exec(
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        path,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    stdout, _ = await process.communicate()
    return float(stdout.decode().strip())


async def convert_video(input_path, output_path):
    duration = await get_duration(input_path)

    if duration > 60:
        raise ValueError("Video 60 sekunddan uzun!")

    command = [
        "ffmpeg",
        "-y",
        "-i", input_path,
        "-map", "0:v:0",
        "-map", "0:a?",
        "-vf",
        "scale=640:640:force_original_aspect_ratio=increase,"
        "crop=640:640,setsar=1",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "23",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "96k",
        "-t", "60",
        "-movflags", "+faststart",
        "-metadata:s:v:0", "rotate=0",
        output_path
    ]

    process = await asyncio.create_subprocess_exec(
        *command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE
    )

    _, stderr = await process.communicate()

    if process.returncode != 0:
        raise RuntimeError(stderr.decode(errors="ignore"))


@dp.message(F.video)
async def video_handler(message: Message):
    status = await message.answer("⏳ Videongiz tayyorlanmoqda...")

    try:
        with tempfile.TemporaryDirectory() as temp_dir:
            input_path = os.path.join(temp_dir, "input.mp4")
            output_path = os.path.join(temp_dir, "output.mp4")

            file = await bot.get_file(message.video.file_id)

            await bot.download_file(
                file.file_path,
                destination=input_path
            )

            await convert_video(input_path, output_path)

            await status.edit_text("✅ Video tayyor! Yuborilmoqda...")

            await bot.send_chat_action(
                chat_id=message.chat.id,
                action=ChatAction.UPLOAD_VIDEO_NOTE
            )

            await message.answer_video_note(
                video=FSInputFile(output_path),
                length=640,
                duration=int(message.video.duration)
            )

            await status.delete()

    except ValueError as e:
        await status.edit_text(f"❌ {e}")

    except Exception as e:
        print("Xatolik:", e)
        await status.edit_text(
            "❌ Videoni qayta ishlashda xatolik yuz berdi."
        )


@dp.message(F.document)
async def document_handler(message: Message):
    await message.answer(
        "📹 Iltimos, videoni fayl sifatida emas, "
        "oddiy video ko‘rinishida yuboring."
    )


async def handle(request):
    return web.Response(text="Bot ishlamoqda!")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 10000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()


async def main():
    await start_web_server()
    print("Bot va veb-server ishga tushdi!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
