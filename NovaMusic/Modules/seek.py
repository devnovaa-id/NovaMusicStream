from pyrogram import filters
from pyrogram.types import Message

from NovaMusic import LOGGER, app
from NovaMusic.Helpers import admin_check, close_key, get_mention
from NovaMusic.Helpers.playback import format_time, seek_by, seek_to


def _parse_time(value):
    value = value.strip()
    try:
        if ":" in value:
            total = 0
            for part in value.split(":"):
                total = total * 60 + int(part)
            return float(total)
        return float(value)
    except ValueError:
        return None


async def _seek_command(message: Message, seconds=None, absolute=False):
    if seconds is None:
        value = message.text.split(None, 1)[1] if len(message.text.split(None, 1)) > 1 else None
        seconds = _parse_time(value) if value else 10
        if seconds is None:
            return await message.reply_text("» ᴜsᴀɢᴇ : /seek [seconds|mm:ss]")
        if not absolute and seconds <= 0:
            return await message.reply_text("» ᴜsᴀɢᴇ : /fwd [seconds]")
    try:
        target = await (seek_to(message.chat.id, seconds) if absolute else seek_by(message.chat.id, seconds))
    except Exception as e:
        LOGGER.error(f"Seek command error: {e}")
        return await message.reply_text("» ғᴀɪʟᴇᴅ ᴛᴏ sᴇᴇᴋ.")

    if target is None:
        return await message.reply_text("» ɴᴏ ᴀᴄᴛɪᴠᴇ sᴛʀᴇᴀᴍ.")

    if absolute:
        text = f"⏩ sᴇᴇᴋ · `{format_time(target)}`"
    else:
        symbol = "⏩" if seconds > 0 else "⏪"
        text = f"{symbol} {int(seconds):+d}s · `{format_time(target)}`"
    return await message.reply_text(text, reply_markup=close_key)


@app.on_message(
    filters.command(["fwd", "forward"]) & (filters.group | filters.channel)
)
@admin_check
async def fwd_str(_, message: Message):
    try:
        await message.delete()
    except:
        pass
    await _seek_command(message)


@app.on_message(
    filters.command(["rew", "rewind", "back"]) & (filters.group | filters.channel)
)
@admin_check
async def rew_str(_, message: Message):
    try:
        await message.delete()
    except:
        pass
    value = message.text.split(None, 1)
    seconds = 10
    if len(value) > 1:
        seconds = _parse_time(value[1])
        if seconds is None or seconds <= 0:
            return await message.reply_text("» ᴜsᴀɢᴇ : /rew [seconds]")
    await _seek_command(message, seconds=-abs(seconds))


@app.on_message(
    filters.command(["seek"]) & (filters.group | filters.channel)
)
@admin_check
async def seek_str(_, message: Message):
    try:
        await message.delete()
    except:
        pass
    parts = message.text.split(None, 1)
    if len(parts) < 2:
        return await message.reply_text("» ᴜsᴀɢᴇ : /seek [seconds|mm:ss]")
    seconds = _parse_time(parts[1])
    if seconds is None or seconds < 0:
        return await message.reply_text("» ᴜsᴀɢᴇ : /seek [seconds|mm:ss]")
    await _seek_command(message, seconds=seconds, absolute=True)
