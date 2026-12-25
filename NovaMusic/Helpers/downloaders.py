import os
import base64
import logging
import asyncio
import socket
import time
from yt_dlp import YoutubeDL

# PM2 leaks NODE_CHANNEL_FD to child processes; node aborts (SIGABRT) on it.
for _k in ("NODE_CHANNEL_FD", "NODE_CHANNEL_SERIALIZATION_MODE"):
    os.environ.pop(_k, None)

logger = logging.getLogger("Downloader")

BASE_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'en-us,en;q=0.5',
    'Sec-Fetch-Mode': 'navigate',
}

def _cookie_file():
    """Resolve the yt-dlp cookie file path."""
    path = os.getenv("COOKIES_FILE") or ("cookies.txt" if os.path.exists("cookies.txt") else None)
    if path and os.path.exists(path):
        return path

    raw = os.getenv("COOKIES")
    if raw:
        try:
            data = base64.b64decode(raw).decode()
        except Exception:
            data = raw
        path = "/tmp/nova_cookies.txt"
        if not os.path.exists(path):
            with open(path, "w") as f:
                f.write(data)
            os.chmod(path, 0o600)
        return path
    return None


def _browser_cookies():
    """Parse COOKIES_FROM_BROWSER, e.g. chrome:/path/Default."""
    spec = os.getenv("COOKIES_FROM_BROWSER")
    if not spec:
        return None
    browser, _, profile = spec.partition(":")
    return (browser.strip().lower(), profile.strip() or None, None, None)


def ydl_opts_base(**overrides):
    """Base yt-dlp options with cookies and optional proxy."""
    opts = {
        'quiet': True,
        'no_warnings': True,
        'http_headers': BASE_HEADERS,
        'user_agent': BASE_HEADERS['User-Agent'],
        'js_runtimes': {'node': {}},
        'retries': 10,
    }
    browser = _browser_cookies()
    if browser:
        opts['cookiesfrombrowser'] = browser
    else:
        cookies = _cookie_file()
        if cookies:
            opts['cookiefile'] = cookies
    proxy = os.getenv("YT_PROXY") or os.getenv("PROXY_URL")
    if proxy:
        opts['proxy'] = proxy
    opts.update(overrides)
    return opts


def _ip_family_works(family: int) -> bool:
    """Check whether YouTube is reachable over the given IP family."""
    try:
        infos = socket.getaddrinfo("www.youtube.com", 443, family, socket.SOCK_STREAM)
        if not infos:
            return False
        s = socket.socket(family, socket.SOCK_STREAM)
        s.settimeout(2)
        s.connect(infos[0][4])
        s.close()
        return True
    except Exception:
        return False


# Cached after the first check.
_SOURCE_ADDRESS = None
_SOURCE_DETECTED = False


def _get_source_address():
    """Return a usable source address, or None to let the OS choose."""
    global _SOURCE_ADDRESS, _SOURCE_DETECTED
    if not _SOURCE_DETECTED:
        _SOURCE_DETECTED = True
        # Forcing source_address triggers YouTube bot-check on this host.
        _SOURCE_ADDRESS = None
        logger.info("Network: letting OS choose route (source_address not forced)")
    return _SOURCE_ADDRESS

def audio_ydl_opts():
    return ydl_opts_base(
        format='bestaudio/best',
        outtmpl='downloads/%(id)s.%(ext)s',
        geo_bypass=True,
        nocheckcertificate=True,
        prefer_ffmpeg=True,
        postprocessors=[
            {
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '128',
            }
        ],
    )


def _extract_info(url: str, ydl_opts: dict):
    """Extract info with one retry for transient YouTube format errors."""
    for attempt in range(2):
        try:
            with YoutubeDL(ydl_opts) as ydl:
                return ydl.extract_info(url, download=False)
        except Exception as e:
            if attempt == 0 and 'Requested format is not available' in str(e):
                logger.warning(f"Format belum tersedia, ulangi: {url}")
                time.sleep(1)
                continue
            raise


def audio_dl_progress(url: str, progress_callback=None):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

    def build_opts():
        opts = audio_ydl_opts()
        src = _get_source_address()
        if src is not None:
            opts['source_address'] = src
        if progress_callback:
            def hook(d):
                if d['status'] == 'downloading':
                    total = d.get('total_bytes')
                    if total is None:
                        total = d.get('total_bytes_estimate', 0)
                    if total is None:
                        total = 0

                    downloaded = d.get('downloaded_bytes', 0)
                    if downloaded is None:
                        downloaded = 0

                    speed = d.get('speed')
                    percent = (downloaded / total * 100) if total > 0 else 0
                    speed_str = "N/A"
                    if speed is not None and speed > 0:
                        speed_str = f"{speed/1024/1024:.1f} MB/s"

                    if loop and loop.is_running():
                        loop.call_soon_threadsafe(progress_callback, percent, speed_str)

                elif d['status'] == 'finished':
                    if loop and loop.is_running():
                        loop.call_soon_threadsafe(progress_callback, 100, "Selesai")

            opts['progress_hooks'] = [hook]
        return opts

    try:
        for attempt in range(2):
            ydl = YoutubeDL(build_opts())
            try:
                sin = ydl.extract_info(url, download=False)
                if not sin:
                    raise Exception("Failed to extract video info")

                video_id = sin.get('id')
                if not video_id:
                    raise Exception("Video ID not found")

                x_file = os.path.join("downloads", f"{video_id}.mp3")
                if os.path.exists(x_file):
                    logger.info(f"File already exists: {x_file}")
                    if progress_callback and loop and loop.is_running():
                        loop.call_soon_threadsafe(progress_callback, 100, "File sudah ada")
                    return x_file

                logger.info(f"Downloading: {sin.get('title', 'Unknown')}")

                # Prefer the original language for dubbed videos.
                orig_lang = sin.get('language')
                if orig_lang:
                    ydl.params['format'] = f"bestaudio[language={orig_lang}]/bestaudio/best"

                ydl.download([url])

                if os.path.exists(x_file):
                    logger.info(f"Download complete: {x_file}")
                    return x_file
                raise Exception(f"File not found after download: {x_file}")
            except Exception as e:
                if attempt == 0 and 'Requested format is not available' in str(e):
                    logger.warning(f"Format belum tersedia, ulangi: {url}")
                    time.sleep(1)
                    continue
                raise
    except Exception as e:
        logger.error(f"Download error: {e}")
        raise


def audio_dl(url: str) -> str:
    return audio_dl_progress(url, None)


def get_stream_url(url: str, is_video: bool = True):
    """Return one direct stream URL, preferring muxed formats.

    Avoids HLS/DASH manifests and separate audio/video streams.
    """
    ydl_opts = ydl_opts_base(
        extract_flat=False,
        source_address=_get_source_address(),
    )

    try:
        info = _extract_info(url, ydl_opts)
        if not info:
            return None

        if is_video:
            formats = info.get('formats', []) or []

            def _is_direct(f):
                u = f.get('url') or ''
                return bool(u) and 'manifest' not in u.lower()

            # Prefer muxed audio+video.
            muxed = sorted(
                [f for f in formats if _is_direct(f)
                 and f.get('vcodec', 'none') != 'none'
                 and f.get('acodec', 'none') != 'none'],
                key=lambda f: (f.get('width') or 0) * (f.get('height') or 0),
                reverse=True,
            )
            if muxed:
                return muxed[0].get('url')

            # Fallback to best direct format.
            direct = sorted(
                [f for f in formats if _is_direct(f)],
                key=lambda f: (f.get('width') or 0) * (f.get('height') or 0),
                reverse=True,
            )
            return direct[0].get('url') if direct else None
        else:
            for f in info.get('formats', []):
                if f.get('acodec', 'none') != 'none' and f.get('vcodec', 'none') == 'none':
                    return f.get('url')
            return None
    except Exception as e:
        logger.error(f"Get stream URL error: {e}")
        raise


def search_youtube(query: str):
    ydl_opts_search = ydl_opts_base(
        extract_flat=True,
        source_address=_get_source_address(),
    )

    try:
        with YoutubeDL(ydl_opts_search) as ydl_search:
            if query.startswith(('http://', 'https://')):
                info = ydl_search.extract_info(query, download=False)
                if info:
                    return {
                        'title': info.get('title', 'Unknown'),
                        'duration': info.get('duration', 0),
                        'id': info.get('id', ''),
                        'url': query,
                    }
                return None

            search_query = f"ytsearch1:{query}"
            info = ydl_search.extract_info(search_query, download=False)

            if info and 'entries' in info and info['entries']:
                entry = info['entries'][0]
                return {
                    'title': entry.get('title', 'Unknown'),
                    'duration': entry.get('duration', 0),
                    'id': entry.get('id', ''),
                    'url': f"https://youtube.com/watch?v={entry.get('id', '')}",
                }
            return None
    except Exception as e:
        logger.error(f"Search error: {e}")
        return None


def get_playlist_videos(url: str, limit: int = 10):
    ydl_opts = ydl_opts_base(
        extract_flat=True,
        ignoreerrors=True,
        source_address=_get_source_address(),
    )

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                return None

            if 'entries' not in info:
                return None

            videos = []
            count = 0
            for entry in info['entries']:
                if not entry:
                    continue
                if count >= limit:
                    break
                video_id = entry.get('id')
                if not video_id:
                    continue
                videos.append({
                    'title': entry.get('title', f'Video {count+1}'),
                    'duration': entry.get('duration', 0),
                    'id': video_id,
                    'url': f"https://youtube.com/watch?v={video_id}",
                })
                count += 1

            return videos
    except Exception as e:
        logger.error(f"Get playlist error: {e}")
        return None


def is_playlist_url(url: str) -> bool:
    return 'playlist' in url.lower() or 'list=' in url
