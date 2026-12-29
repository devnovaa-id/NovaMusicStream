import asyncio
import logging
import shlex
import time

import pytgcalls.ffmpeg as _pytgcalls_ffmpeg
import pytgcalls.types.stream.media_stream as _pytgcalls_media_stream
from pytgcalls.types import MediaStream

logger = logging.getLogger("Playback")

__all__ = [
    "clear_playback",
    "format_time",
    "get_position",
    "get_state",
    "seek_by",
    "seek_to",
    "start_stream",
]

# shortcut: pytgcalls passes ffmpeg_parameters to ffprobe too. Remove this
# patch once pytgcalls supports seek natively or skips ffmpeg_parameters there.
_states = {}
_locks = {}

# pytgcalls passes ffmpeg_parameters to ffprobe during check_stream, but
# ffprobe does not accept -ss. Strip it for ffprobe and keep it for ffmpeg.
_orig_build_command = _pytgcalls_ffmpeg.build_command


def _strip_seek_args(params):
    if not params:
        return params
    tokens = shlex.split(params)
    cleaned = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token == "-ss":
            index += 2
            continue
        if token.startswith("-ss") and len(token) > 3:
            index += 1
            continue
        cleaned.append(token)
        index += 1
    return shlex.join(cleaned) if cleaned else None


def _patched_build_command(name, ffmpeg_parameters, *args, **kwargs):
    if name == "ffprobe":
        ffmpeg_parameters = _strip_seek_args(ffmpeg_parameters)
    return _orig_build_command(name, ffmpeg_parameters, *args, **kwargs)


if not getattr(_orig_build_command, "_nova_playback_patch", False):
    _patched_build_command._nova_playback_patch = True
    _pytgcalls_ffmpeg.build_command = _patched_build_command
    _pytgcalls_media_stream.build_command = _patched_build_command


def _pytgcalls():
    from NovaMusic import pytgcalls

    return pytgcalls


async def _set_streaming(chat_id, playing):
    from NovaMusic.Helpers.active import stream_off, stream_on

    if playing:
        await stream_on(chat_id)
    else:
        await stream_off(chat_id)


def _lock_for(chat_id):
    lock = _locks.get(chat_id)
    if lock is None:
        lock = asyncio.Lock()
        _locks[chat_id] = lock
    return lock


def format_time(seconds):
    total = int(max(0, seconds))
    return f"{total // 60:02d}:{total % 60:02d}"


def _duration_seconds(track):
    seconds = track.get("duration_sec")
    if seconds:
        try:
            return float(seconds)
        except (TypeError, ValueError):
            pass
    try:
        return float(track.get("duration") or 0) * 60
    except (TypeError, ValueError):
        return 0.0


def get_state(chat_id):
    return _states.get(chat_id)


def get_position(chat_id):
    state = _states.get(chat_id)
    if not state:
        return 0.0
    reference = state["paused_at"]
    if reference is None:
        reference = time.monotonic()
    return max(0.0, state["base_offset"] + max(0.0, reference - state["started_at"]))


def mark_paused(chat_id):
    state = _states.get(chat_id)
    if state and state["paused_at"] is None:
        state["paused_at"] = time.monotonic()


def mark_resumed(chat_id):
    state = _states.get(chat_id)
    if state and state["paused_at"] is not None:
        position = get_position(chat_id)
        state["base_offset"] = position
        state["started_at"] = time.monotonic()
        state["paused_at"] = None


def clear_playback(chat_id):
    _states.pop(chat_id, None)


async def start_stream(chat_id, track, offset=0.0):
    offset = max(0.0, float(offset or 0))
    file_path = track.get("file_path")
    if not file_path:
        raise ValueError("track has no file_path")

    kwargs = {"ffmpeg_parameters": f"-ss {offset:.3f}"} if offset > 0 else {}
    stream = MediaStream(file_path, **kwargs)
    await _pytgcalls().play(chat_id, stream)

    now = time.monotonic()
    _states[chat_id] = {
        "file_path": file_path,
        "is_video": bool(track.get("is_video", False)),
        "duration": _duration_seconds(track),
        "title": track.get("title") or "",
        "videoid": track.get("videoid") or "",
        "base_offset": offset,
        "started_at": now,
        "paused_at": None,
    }
    await _set_streaming(chat_id, True)
    return stream


async def _play_at(chat_id, state, target):
    was_paused = state["paused_at"] is not None
    kwargs = {"ffmpeg_parameters": f"-ss {target:.3f}"} if target > 0 else {}
    client = _pytgcalls()
    await client.play(chat_id, MediaStream(state["file_path"], **kwargs))
    if was_paused:
        try:
            await client.pause(chat_id)
        except Exception as e:
            logger.warning(f"Failed to re-pause after seek in {chat_id}: {e}")

    now = time.monotonic()
    state["base_offset"] = target
    state["started_at"] = now
    state["paused_at"] = now if was_paused else None
    await _set_streaming(chat_id, not was_paused)


async def _seek(chat_id, delta=None, absolute=None):
    async with _lock_for(chat_id):
        state = _states.get(chat_id)
        if state is None:
            return None

        if absolute is not None:
            target = float(absolute)
        else:
            target = get_position(chat_id) + float(delta)
        target = max(0.0, target)

        duration = state["duration"]
        if duration > 0:
            target = min(target, max(0.0, duration - 0.5))

        await _play_at(chat_id, state, target)
        return target


async def seek_by(chat_id, delta):
    return await _seek(chat_id, delta=delta)


async def seek_to(chat_id, seconds):
    return await _seek(chat_id, absolute=seconds)
