
from NovaMusic import novadb
from NovaMusic.Helpers import remove_active_chat
from NovaMusic.Helpers.playback import clear_playback


async def _clear_(chat_id):
    try:
        novadb[chat_id] = []
        await remove_active_chat(chat_id)
        clear_playback(chat_id)
    except:
        return
