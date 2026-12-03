# Apps-Collection

Everyday desktop utilities, including a video downloader and other practical tools.

[https://img.shields.io/badge/Python-3.10%2B%20(tested%20on%203.14]-3776AB?logo=python&logoColor=white)
[https://img.shields.io/badge/UI-PyQt6-41CD52?logo=qt&logoColor=white]
[https://img.shields.io/badge/Engine-yt--dlp-FF0000]
[https://img.shields.io/badge/Media-FFmpeg-007808?logo=ffmpeg&logoColor=white]

## Repository Structure

```text
Apps-Collection/
├── .gitignore
├── README.md
└── video_downloader.py
```

## Apps Included

### `video_downloader.py` — Desktop Video & Audio Downloader

A full-featured desktop application built with **PyQt6**, **yt-dlp**, and **FFmpeg** for downloading, searching, queuing, and converting media with a modern bilingual interface (**English / Spanish**).

#### Key Features

- **Flexible Download Modes:** Download **Video + Audio** (prioritizing H.264 + AAC for maximum compatibility on Windows MP4/MOV players), **Video only**, **Audio only**, or **Subtitles only** (`.srt` / `.txt`).
- **Direct YouTube Search:** Type keywords instead of a URL in the search bar to fetch the top 10 results (`ytsearch10:`) with asynchronous parallel loading for thumbnails and circular channel avatars (cached in memory and on disk).
- **Smart Queue & Parallel Downloads:**
  - Configurable concurrent downloads and parallel fragment downloads (`concurrent_fragment_downloads`) for faster DASH/HLS streams.
  - Real-time per-item progress in the **Queue** tab, one-click retry for failed items, drag-and-drop `.txt` link lists, and automatic cleanup of `.part` / `.ytdl` temp files on cancel.
- **Built-in Converter & Clipping:** Trim by timestamp (`Start` / `End`), pick or split by video chapters, and convert local media files using FFmpeg.
- **Subtitles, Metadata & Title Cleanup:** Embed metadata and thumbnails in compatible containers, choose subtitle languages (`es + en`, `es`, `en`, `all`), enable SponsorBlock, and automatically clean tags like `(Official Video)`, `[4K]`, `(Lyrics)`, or emojis from filenames.
- **History & Export:** Track completed downloads with total count and file size, open files or folders directly from the context menu, and export your history to **CSV** (or export activity logs).
- **Advanced Settings:**
  - Read cookies directly from **Chrome, Edge, Firefox, Brave, or Opera** (or load a `cookies.txt` file).
  - Select preferred video codec (`Auto`, `H.264`, `VP9`, `AV1`) and audio track language (`Original`, `es`, `en`, `ja`, `pt`).
  - Custom `yt-dlp` output templates, speed limit, optional HTTP/SOCKS5 proxy, configurable retries, duplicate skipping (`download_archive.txt`), clipboard auto-paste, system tray integration, and post-download shutdown timer.
- **FFmpeg Status Indicator:** Displays `FFmpeg ✓` / `FFmpeg ✗` in the header with quick setup guidance if missing.

## Requirements

- **Python 3.10+** (tested on **Python 3.14**)
- **PyQt6**
- **yt-dlp**
- **FFmpeg** (required for merging high-resolution streams, audio conversion, thumbnails, and the built-in converter)

## Installation & Usage

1. Clone the repository:

```bash
git clone [https://github.com/Sg-Guillermo/Apps-Collection.git](https://github.com/Sg-Guillermo/Apps-Collection.git)
cd Apps-Collection
```

2. Install Python dependencies:

```bash
pip install PyQt6 yt-dlp
```

On Windows with multiple Python versions (e.g. Python 3.14):

```powershell
py -3.14 -m pip install PyQt6 yt-dlp
```

3. Install FFmpeg (Windows):

```powershell
winget install Gyan.FFmpeg
```

Restart your terminal after installing so `ffmpeg` is available in `PATH`.

4. Run the application:

```bash
python video_downloader.py
```

Or on Windows with Python 3.14:

```powershell
py -3.14 video_downloader.py
```

## Credits

- Created by **[Sg-Guillermo](https://github.com/Sg-Guillermo)**
- `video_downloader.py` developed and optimized in collaboration with **Gemini (Google)**.
