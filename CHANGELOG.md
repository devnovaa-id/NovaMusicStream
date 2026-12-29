# Changelog

All notable changes to **NovaMusicStream** are recorded here, based on the
repository's Git history from the initial commit to the latest version.

> Dates follow Git commit metadata in the repository.

---

## [Unreleased]

No changes after the latest release.

---

## [0.8.0] — 2026-12-29

### Playback seeking

- Added inline `⏪ 10s` and `10s ⏩` buttons for relative seeking.
- Added `/fwd [seconds]`, `/rew [seconds]`, and `/seek <seconds|mm:ss>`
  commands with admin checks.
- Added a playback state module that tracks the current track, base offset,
  start time, pause time, and duration per chat.
- Routed all playback call sites through a shared `start_stream` helper,
  including queue advance, skip, and callback controls.
- Stored exact `duration_sec` in queued tracks for accurate seek clamping.
- Added a pytgcalls workaround that strips `-ss` from ffprobe arguments while
  keeping it for ffmpeg, allowing offset playback.
- Preserved pause state while seeking and cleared playback state on stop,
  skip, or queue end.
- Updated help text, README command reference, and CHANGELOG.

**Commit:** `6f502f0 feat(playback): add 10-second seek controls and seek commands`

---

## [0.7.0] — 2026-12-25

### YouTube downloads

- Upgraded yt-dlp to `2026.12.6` and enabled the Node.js JavaScript runtime
  for signature and `n` challenge solving.
- Added `yt-dlp-ejs` so the EJS challenge solver works without remote
  component downloads.
- Removed the forced `source_address`, which triggered YouTube bot-checks on
  this host.
- Added cookie sources for yt-dlp: `COOKIES_FROM_BROWSER` (live browser
  profile), `COOKIES_FILE`, project-root `cookies.txt`, and base64 `COOKIES`.
- Added optional proxy configuration through `YT_PROXY` or `PROXY_URL`.
- Removed the hardcoded `cookies_from_browser` Chrome lookup that read an
  unauthenticated profile on headless servers.
- Downloader options are now built per request instead of being cached at
  import, and extraction retries once on transient empty-format responses.
- Playback and song modules reuse the shared yt-dlp options for metadata.
- Stripped PM2's `NODE_CHANNEL_FD` and `NODE_CHANNEL_SERIALIZATION_MODE` from
  the process environment so the Node solver no longer aborts with `SIGABRT`.

### Documentation and maintenance

- Updated `README.md` with cookie options, proxy settings, Node.js/EJS
  requirements, and YouTube troubleshooting steps.
- Updated `LICENSE` attribution and third-party notices.
- Updated `app.json` environment definitions and fixed the `Dockerfile`
  startup command.
- Translated code comments and docstrings to concise English.
- Added `core.*` to `.gitignore`.

**Commits:** `3838c9a`, `94954e5`, `a200f25`, plus this documentation update.

---

## [0.6.0] — 2026-10-13

### Documentation

- Added a new, modern, comprehensive `README.md`.
- Documented features, architecture, installation, configuration, commands,
  deployment, troubleshooting, development, security, and contributing.
- Added `CHANGELOG.md`.

### Repository

- Repository left clean after temporary AI Gen, IPTV, and UNO experiments
  were removed or reset.
- Active features remain focused on the NovaMusicStream voice-chat music
  player.

**Commit:** `25b1188 docs: add comprehensive README and changelog`

---

## [0.5.0] — 2026-09-20

### Broadcast channel streaming

- Added audio streaming to broadcast channels via `/cplay`.
- Added video streaming to broadcast channels via `/cvplay`.
- Added playback handling that distinguishes group voice chats from
  broadcast channels.
- Made playback controls such as pause, resume, skip, stop, and ping
  channel-aware.
- Added helpers to fetch channel information.
- Updated the help menu with the channel streaming commands.
- Fixed the source link on the source button.
- Added admin/channel support required for channel streaming.

### New commands

- `/cplay` — play audio in a broadcast channel.
- `/cvplay` — play video in a broadcast channel.

**Commit:** `24dd3a9 feat: add /cplay & /cvplay channel streaming, channel-aware controls, fix source link`

---

## [0.4.0] — 2026-08-25

### Administration and access

- Added hybrid mode for running with or without specific admin settings.
- Updated admin validation and command permission flow.
- Fixed evaluation and administrative commands.

### Network and performance

- Added automatic network detection.
- Adjusted download configuration and process based on network conditions.
- Improved media extraction and download resilience.

### System statistics

- Enriched `/sysstats` output.
- Added more complete system and network information.
- Updated server status and statistics display.

### Configuration and deployment

- Updated `.env.example`.
- Updated `.gitignore`.
- Adjusted `Dockerfile` for newer runtime requirements.
- Adjusted startup and main configuration.

**Commit:** `2163879 feat: hybrid admin/non-admin mode, network auto-detect, and richer /sysstats`

---

## [0.3.0] — 2026-07-04

### Video streaming

- Added video streaming support through `/vplay`.
- Updated the download pipeline to handle audio and video.
- Updated the queue for video media.
- Updated the watcher to match the video stream lifecycle.
- Improved download and playback reliability.

### New commands

- `/vplay` — play video in a video chat.

**Commit:** `f77babd feat: add video streaming support with /vplay and improve download reliability`

---

## [0.2.0] — 2026-07-04

### Download fixes

- Fixed HTTP 403 errors when fetching media.
- Updated the downloader for better compatibility with media sources.
- Added safer download error handling.

**Commit:** `e606bb0 fix 403`

---

## [0.1.0] — 2026-07-04

### Initial repository

- Created the initial NovaMusicStream baseline.
- Added the Pyrogram-based bot client.
- Added the Telethon-based assistant client.
- Added Py-TgCalls integration for voice chats.
- Added the modular structure under `NovaMusic/Helpers` and `NovaMusic/Modules`.
- Added the core playback modules:
  - `/play`
  - `/pause`
  - `/resume`
  - `/skip`
  - `/end`
- Added song search and download:
  - `/search`
  - `/song`
- Added administration commands and utilities:
  - `/start`
  - `/ping`
  - `/activevc`
  - `/sudolist`
  - `/sysstats`
  - `/speedtest`
  - `/eval`
  - `/broadcast`
  - `/leaveall`
- Added playback queues, thumbnail generation, formatters, downloaders, error
  handling, and Telegram helpers.
- Added environment configuration through `.env.example` and `config.py`.
- Added `requirements.txt`.
- Added `Dockerfile`, `Procfile`, `app.json`, and the `nova` startup script.
- Added the assistant session generator in `gen_telethon.py`.
- Added `LICENSE` and base repository configuration.

**Commit:** `2d2adb7 clean repo`

---

## Reset experiments

The following work happened during development sessions but is not part of
the active feature set in the latest commit.

### UNO — removed

- Integrated from `jh0ker/mau_mau_bot`.
- Added a Pyrogram adapter and game engine under `NovaMusic/Uno/`.
- Added `/uno`, `/new`, `/join`, `/unostart`, `/leave`, and `/kill`.
- Added inline card selection and per-group activation.
- Removed later and restored related files to the pre-experiment version.

### AI Gen and IPTV — removed

- Created an experimental AI Gen module.
- Created experimental IPTV helpers and modules.
- Removed all experimental files to keep the repository clean.

---

## Latest feature summary

- 🎵 Audio streaming in Telegram voice chats.
- 🎬 Video streaming through `/vplay`.
- 📡 Audio channel streaming through `/cplay`.
- 📺 Video channel streaming through `/cvplay`.
- ⏪ Seek forward and backward with inline buttons and commands.
- 🔎 YouTube search and media downloads with cookie and proxy support.
- ⏯️ Pause, resume, skip, and queue management.
- 🛡️ Owner and sudo access control.
- 📊 System and network statistics.
- 🤖 Pyrogram bot plus Telethon assistant.
- ⚡ Py-TgCalls voice/video chat integration.
- 🧩 Modular command loading.
- 🐳 Docker, Procfile, and PM2 deployment support.

## Security notes

Never commit any of the following sensitive values:

- `BOT_TOKEN`
- private `API_ID` or `API_HASH`
- `SESSION`
- the assistant account phone number
- credentials in `cookies.txt` or browser profile data
- private deployment configuration or tokens

Use a local `.env` file and keep secret files ignored by Git.
