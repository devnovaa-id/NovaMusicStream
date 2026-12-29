
from pyrogram import filters
from pyrogram.types import Message

from NovaMusic import BOT_USERNAME, LOGGER, app, novadb, pytgcalls
from NovaMusic.Helpers import _clear_, admin_check, buttons, close_key, gen_thumb, get_mention
from NovaMusic.Helpers.active import add_active_chat, remove_active_chat
from NovaMusic.Helpers.playback import start_stream


@app.on_message(filters.command(["skip", "next"]) & (filters.group | filters.channel))
@admin_check
async def skip_str(_, message: Message):
    try:
        await message.delete()
    except:
        pass
    get = novadb.get(message.chat.id)
    if not get:
        try:
            await _clear_(message.chat.id)
            await remove_active_chat(message.chat.id)
            await pytgcalls.leave_call(message.chat.id)
            await message.reply_text(
                text=f"➻ sᴛʀᴇᴀᴍ sᴋɪᴩᴩᴇᴅ 🥺\n│ \n└ʙʏ : {get_mention(message)} 🥀\n\n**» ɴᴏ ᴍᴏʀᴇ ǫᴜᴇᴜᴇᴅ ᴛʀᴀᴄᴋs ɪɴ** {message.chat.title}, **ʟᴇᴀᴠɪɴɢ ᴠɪᴅᴇᴏᴄʜᴀᴛ.**",
                reply_markup=close_key,
            )
        except:
            return
    else:
        track = get.pop(0)
        title = track["title"]
        duration = track["duration"]
        videoid = track["videoid"]
        req_by = track["req"]
        user_id = track["user_id"]

        try:
            await start_stream(message.chat.id, track)
            await add_active_chat(message.chat.id)
        except Exception as e:
            LOGGER.error(f"Skip play error: {e}")
            await _clear_(message.chat.id)
            await remove_active_chat(message.chat.id)
            return await pytgcalls.leave_call(message.chat.id)

        await message.reply_text(
            text=f"➻ sᴛʀᴇᴀᴍ sᴋɪᴩᴩᴇᴅ 🥺\n│ \n└ʙʏ : {get_mention(message)} 🥀",
            reply_markup=close_key,
        )
        img = await gen_thumb(videoid, user_id)
        return await message.reply_photo(
            photo=img,
            caption=f"**➻ sᴛᴀʀᴛᴇᴅ sᴛʀᴇᴀᴍɪɴɢ**\n\n‣ **ᴛɪᴛʟᴇ :** [{title[:27]}](https://t.me/{BOT_USERNAME}?start=info_{videoid})\n‣ **ᴅᴜʀᴀᴛɪᴏɴ :** `{duration}` ᴍɪɴᴜᴛᴇs\n‣ **ʀᴇǫᴜᴇsᴛᴇᴅ ʙʏ :** {req_by}",
            reply_markup=buttons,
        )
