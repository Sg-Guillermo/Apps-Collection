import csv
import hashlib
import json
import math
import os
import platform
import re
import sys
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, List
from urllib.parse import urlparse

from PyQt6.QtCore import (
    Qt,
    QThread,
    pyqtSignal,
    QVariantAnimation,
    QEasingCurve,
    QPointF,
    QRectF,
    QTimer,
    QSize,
)
from PyQt6.QtGui import (
    QPixmap,
    QFont,
    QPainter,
    QPainterPath,
    QColor,
    QLinearGradient,
    QRadialGradient,
    QPen,
    QIcon,
    QAction,
    QKeySequence,
    QShortcut,
    QFontMetrics,
)
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QComboBox,
    QProgressBar,
    QFileDialog,
    QCheckBox,
    QTextEdit,
    QFrame,
    QMessageBox,
    QListWidget,
    QListWidgetItem,
    QTabWidget,
    QGraphicsDropShadowEffect,
    QSystemTrayIcon,
    QMenu,
    QDialog,
    QDialogButtonBox,
    QScrollArea,
)

try:
    import requests
except ImportError:
    requests = None
    import urllib.request

import yt_dlp

try:
    from yt_dlp.utils import download_range_func
except ImportError:
    download_range_func = None


CONFIG_DIR = Path.home() / ".video_downloader"
CONFIG_FILE = CONFIG_DIR / "config.json"
QUEUE_FILE = CONFIG_DIR / "queue.json"
ARCHIVE_FILE = CONFIG_DIR / "download_archive.txt"
AVATAR_CACHE_DIR = CONFIG_DIR / "avatars"

THUMBNAIL_EMBED_CONTAINERS = {"mp4", "mkv", "mov", "m4a", "mp3", "opus", "flac", "alac"}

AUDIO_CODEC_EXT_MAP = {
    "aac": ".m4a",
    "alac": ".m4a",
    "opus": ".opus",
    "mp3": ".mp3",
    "vorbis": ".ogg",
    "flac": ".flac",
    "pcm_s16le": ".wav",
    "pcm_s24le": ".wav",
}

VIDEO_CONTAINERS = [
    ("MP4 (Universal)", "mp4"),
    ("MKV (Sin pérdida)", "mkv"),
    ("WEBM (VP9/AV1)", "webm"),
    ("MOV (QuickTime)", "mov"),
    ("AVI", "avi"),
    ("FLV", "flv"),
    ("Automático (Nativo)", "auto"),
]

VIDEO_RESOLUTIONS = [
    ("Mejor (4K/8K+)", None),
    ("2160p (4K)", 2160),
    ("1440p (2K)", 1440),
    ("1080p (FHD)", 1080),
    ("720p (HD)", 720),
    ("480p (SD)", 480),
    ("360p", 360),
    ("240p", 240),
    ("144p", 144),
]

VIDEO_CODECS = [
    ("Auto", "auto"),
    ("H.264 (AVC)", "h264"),
    ("VP9", "vp9"),
    ("AV1", "av1"),
]

AUDIO_CODECS = [
    ("MP3", "mp3"),
    ("M4A (AAC)", "m4a"),
    ("OPUS", "opus"),
    ("FLAC", "flac"),
    ("WAV", "wav"),
    ("AAC", "aac"),
    ("OGG (Vorbis)", "vorbis"),
    ("ALAC", "alac"),
    ("Nativo", "best"),
]

AUDIO_QUALITIES = [
    ("Mejor", "0"),
    ("320 kbps", "320"),
    ("256 kbps", "256"),
    ("192 kbps", "192"),
    ("128 kbps", "128"),
    ("96 kbps", "96"),
]

AUDIO_LANGS = [
    ("Original / Auto", None),
    ("Español (es)", "es"),
    ("Inglés (en)", "en"),
    ("Japonés (ja)", "ja"),
    ("Portugués (pt)", "pt"),
]

SUBTITLE_FORMATS = [
    ("TXT (Texto limpio)", "txt"),
    ("SRT (Original)", "srt"),
]

SUBTITLE_LANGS = [
    ("Español + Inglés (es, en)", ["es", "en"]),
    ("Solo Español (es)", ["es"]),
    ("Solo Inglés (en)", ["en"]),
    ("Todos disponibles (all)", ["all"]),
]

BROWSER_COOKIES = [
    ("Ninguno (archivo)", None),
    ("Chrome", "chrome"),
    ("Edge", "edge"),
    ("Firefox", "firefox"),
    ("Brave", "brave"),
    ("Opera", "opera"),
]

FILENAME_TEMPLATES = [
    ("Título", "%(title)s.%(ext)s"),
    ("Canal - Título", "%(uploader)s - %(title)s.%(ext)s"),
    ("Playlist / Índice - Título", "%(playlist_title)s/%(playlist_index)02d - %(title)s.%(ext)s"),
    ("Fecha - Título", "%(upload_date)s - %(title)s.%(ext)s"),
]

SPEED_LIMITS = [
    ("Sin límite", None),
    ("5 MB/s", 5 * 1024 * 1024),
    ("2 MB/s", 2 * 1024 * 1024),
    ("1 MB/s", 1024 * 1024),
    ("500 KB/s", 500 * 1024),
]

RETRIES_OPTIONS = [3, 5, 10, 20]

TRANSLATIONS = {
    "es": {
        "app_title": "Video Downloader",
        "url_ph": "Pega o arrastra aquí un enlace o .txt...",
        "paste": "Pegar",
        "analyze": "Analizar",
        "analyzing": "Analizando...",
        "no_preview": "Sin vista\nprevia",
        "ready_title": "Listo para analizar o arrastrar enlaces",
        "meta_default": "Canal: --  •  Duración: --:--",
        "unknown_title": "Sin título",
        "invalid_url_title": "URL inválida",
        "invalid_url_msg": "Ingresa una URL válida que empiece con http:// o https://.",
        "preset_lbl": "Rápido:",
        "preset_1080": "1080p MP4",
        "preset_mp3": "MP3 320k",
        "preset_best": "4K/Mejor",
        "preset_subs": "Solo Subs",
        "mode_lbl": "Modo:",
        "mode_video_audio": "Video + Audio",
        "mode_audio": "Solo Audio",
        "mode_video": "Solo Video (sin audio)",
        "mode_exact": "Formato exacto (yt-dlp)",
        "mode_subs": "Solo Subtítulos (SRT/TXT)",
        "exact_analyze_first": "Analiza una URL...",
        "exact_warn_title": "Formato exacto",
        "exact_warn_msg": "Primero analiza una URL para elegir un formato exacto.",
        "exact_video_muted": "video (sin audio)",
        "clip_invalid_msg": "Formato de tiempo inválido. Usa SS, MM:SS o HH:MM:SS.",
        "clip_order_msg": "El tiempo de inicio del clip debe ser menor que el de fin.",
        "open": "Abrir",
        "free_space": "{space} libres",
        "clip_lbl": "Clip:",
        "start_ph": "Inicio 00:00",
        "end_ph": "Fin 00:00",
        "clear_clip_tip": "Limpiar tiempos de recorte",
        "cookies": "Cookies",
        "playlist": "Playlist",
        "pick_playlist": "Elegir",
        "pl_dialog_title": "Seleccionar videos",
        "pl_range_ph": "Rango ej: 1-5, 8",
        "pl_apply": "Aplicar",
        "pl_all": "Todo",
        "pl_none": "Nada",
        "pl_search_ph": "Buscar en playlist...",
        "dup_queue_msg": "Ya está en la cola o descargándose.",
        "low_space_title": "Espacio insuficiente",
        "low_space_msg": "El archivo estimado ({needed}) supera el espacio libre ({free}).\n¿Deseas continuar de todos modos?",
        "multi_paste_log": "Portapapeles: +{count} enlaces",
        "chapters": "Capítulos",
        "ch_dialog_title": "Seleccionar capítulo",
        "ch_default": "Capítulo {idx}",
        "subtitles": "Subtítulos",
        "thumbnail": "Miniatura",
        "tray": "Bandeja",
        "download": "Descargar",
        "add_queue": "+ Cola",
        "cancel": "Cancelar",
        "ready": "Listo.",
        "tab_queue": "Cola",
        "tab_log": "Actividad",
        "tab_history": "Completados",
        "tab_converter": "Conversor",
        "tab_settings": "Ajustes",
        "start_queue": "Iniciar cola",
        "clear_queue": "Limpiar cola",
        "clear_log": "Limpiar log",
        "export_log": "Exportar log",
        "search_ph": "Buscar en historial...",
        "copy_url": "Copiar URL",
        "url_copied": "URL copiada.",
        "clear_history": "Limpiar",
        "conv_file_ph": "Selecciona o arrastra un archivo local...",
        "conv_btn": "Convertir",
        "conv_cancel": "Cancelar",
        "conv_open_folder": "Abrir carpeta",
        "conv_open_file": "Abrir archivo",
        "conv_invalid_file": "Selecciona un archivo multimedia válido.",
        "ctx_prune_missing": "Limpiar archivos inexistentes",
        "invalid_dir_title": "Carpeta inválida",
        "invalid_dir_msg": "No se pudo crear o acceder a la carpeta de destino:\n{err}",
        "dl_skipped_archive": "Omitido (ya en archivo): {title}",
        "about_tip": "Acerca de / Créditos",
        "about_title": "Acerca de Video Downloader",
        "about_author": "Autor del código: Gemini (Google)",
        "about_desc": (
            "Aplicación de escritorio para descargar video, audio, subtítulos y clips "
            "con cola concurrente, SponsorBlock, selector de playlists/capítulos y "
            "conversor multimedia local con FFmpeg."
        ),
        "about_stack": "Tecnologías: Python {py} • PyQt6 • yt-dlp {ytdlp} • FFmpeg",
        "about_close": "Cerrar",
        "searching": "Buscando en YouTube...",
        "search_title": "Resultados de búsqueda",
        "search_empty": "No se encontraron resultados.",
        "search_load": "Cargar",
        "search_enqueue": "Añadir marcados a cola",
        "retry_failed": "Reintentar ({n})",
        "export_csv": "CSV",
        "export_csv_title": "Exportar historial a CSV",
        "clean_titles": "Limpiar títulos (quitar tags/emojis)",
        "conv_presets": [
            ("MP3 (Audio 192k)", "mp3"),
            ("MP4 (WhatsApp / Comprimido)", "mp4_small"),
            ("MP4 720p (Reducir resolución)", "mp4_720"),
            ("MP4 (H.264 Universal)", "mp4"),
            ("Solo Audio (Copiar sin recodificar)", "audio_copy"),
            ("Silenciar Video (Sin audio)", "mute"),
            ("GIF Animado (Alta calidad)", "gif"),
            ("WAV (Sin compresión)", "wav"),
        ],
        "lbl_name": "Nombre:",
        "lbl_limit": "Límite:",
        "lbl_parallel": "Paralelo:",
        "lbl_vcodec": "Códec:",
        "lbl_alang": "Audio:",
        "lbl_sub_lang": "Subs:",
        "lbl_browser": "Cookies nav:",
        "lbl_retries": "Reintentos:",
        "lbl_proxy": "Proxy:",
        "proxy_ph": "http://127.0.0.1:8080 o socks5://... (opcional)",
        "lbl_finish": "Al terminar:",
        "finish_none": "Nada",
        "finish_close": "Cerrar aplicación",
        "finish_shutdown": "Apagar PC",
        "subfolders": "Subcarpetas (Videos/Audio)",
        "metadata": "Metadatos + carátula",
        "sponsorblock": "SponsorBlock (saltar promos)",
        "autoclipboard": "Auto-pegar URL copiada",
        "auto_analyze": "Auto-analizar al pegar",
        "avoid_dups": "Evitar repetidos (archivo)",
        "split_chapters": "Dividir por capítulos",
        "ctx_open_file": "Abrir archivo",
        "ctx_open_folder": "Abrir carpeta",
        "ctx_copy_url": "Copiar URL",
        "ctx_redownload": "Volver a descargar",
        "ctx_remove": "Eliminar del historial",
        "tray_show": "Mostrar",
        "tray_quit": "Salir",
        "tray_bg": "Ejecutándose en segundo plano.",
        "q_cancel_one": "Cancelar esta descarga",
        "q_move_up": "Subir en la cola",
        "q_move_down": "Bajar en la cola",
        "q_remove": "Quitar de la cola",
        "q_queued": "En cola",
        "file_missing": "El archivo ya no existe en la ruta guardada:\n{path}",
        "shutdown_title": "Apagar equipo",
        "shutdown_msg": "Todas las descargas han terminado.\nEl equipo se apagará en {sec} segundos.",
        "shutdown_now": "Apagar ahora",
        "shutdown_cancel": "Cancelar apagado",
        "ytdlp_frozen": "La actualización automática requiere ejecutar desde Python (no disponible en binario empaquetado).",
        "ytdlp_ok": "yt-dlp actualizado. Reinicia la app para aplicar los cambios.",
        "ytdlp_err": "No se pudo actualizar yt-dlp: {err}",
        "ffmpeg_ready": "ffmpeg listo.",
        "ffmpeg_not_found": "Aviso: ffmpeg no detectado.",
        "ffmpeg_ok_msg": "FFmpeg está instalado y listo para usar.",
        "ffmpeg_missing_msg": (
            "No se detectó ffmpeg en el PATH.\n\n"
            "Sin ffmpeg, YouTube se limita a formatos precombinados de menor calidad y el conversor no funcionará.\n\n"
            "Para instalarlo en Windows, ejecuta en PowerShell:\n"
            "winget install Gyan.FFmpeg\n\n"
            "Luego reinicia la aplicación."
        ),
        "conv_no_ffmpeg": "ffmpeg no encontrado en el PATH.",
        "conv_converting": "Convirtiendo...",
        "conv_cancelled": "Conversión cancelada.",
        "conv_done": "Convertido: {name}",
        "dl_cancelled": "Descarga cancelada.",
        "dl_processing": "Procesando...",
        "dl_done_title": "Descarga completada",
        "warn_ffmpeg_clip": "Aviso: se requiere ffmpeg para recortar clips; se descargará completo.",
        "warn_ffmpeg_merge": "Aviso: ffmpeg no está instalado; usando formato único precombinado.",
        "cleanup_temps": "Limpieza: {count} archivo(s) temporal(es) eliminado(s).",
    },
    "en": {
        "app_title": "Video Downloader",
        "url_ph": "Paste or drop a link or .txt file here...",
        "paste": "Paste",
        "analyze": "Analyze",
        "analyzing": "Analyzing...",
        "no_preview": "No\npreview",
        "ready_title": "Ready to analyze or drop links",
        "meta_default": "Channel: --  •  Duration: --:--",
        "unknown_title": "Untitled",
        "invalid_url_title": "Invalid URL",
        "invalid_url_msg": "Please enter a valid URL starting with http:// or https://.",
        "preset_lbl": "Quick:",
        "preset_1080": "1080p MP4",
        "preset_mp3": "MP3 320k",
        "preset_best": "4K/Best",
        "preset_subs": "Subs Only",
        "mode_lbl": "Mode:",
        "mode_video_audio": "Video + Audio",
        "mode_audio": "Audio Only",
        "mode_video": "Video Only (muted)",
        "mode_exact": "Exact Format (yt-dlp)",
        "mode_subs": "Subtitles Only (SRT/TXT)",
        "exact_analyze_first": "Analyze a URL...",
        "exact_warn_title": "Exact format",
        "exact_warn_msg": "Analyze a URL first to select an exact format.",
        "exact_video_muted": "video (muted)",
        "clip_invalid_msg": "Invalid clip timestamp. Use SS, MM:SS, or HH:MM:SS.",
        "clip_order_msg": "Clip start time must be earlier than end time.",
        "open": "Open",
        "free_space": "{space} free",
        "clip_lbl": "Clip:",
        "start_ph": "Start 00:00",
        "end_ph": "End 00:00",
        "clear_clip_tip": "Clear clip timestamps",
        "cookies": "Cookies",
        "playlist": "Playlist",
        "pick_playlist": "Pick",
        "pl_dialog_title": "Select playlist videos",
        "pl_range_ph": "Range e.g. 1-5, 8",
        "pl_apply": "Apply",
        "pl_all": "All",
        "pl_none": "None",
        "pl_search_ph": "Search playlist...",
        "dup_queue_msg": "Already queued or downloading.",
        "low_space_title": "Low disk space",
        "low_space_msg": "Estimated size ({needed}) exceeds free disk space ({free}).\nContinue anyway?",
        "multi_paste_log": "Clipboard: +{count} links",
        "chapters": "Chapters",
        "ch_dialog_title": "Select chapter",
        "ch_default": "Chapter {idx}",
        "subtitles": "Subtitles",
        "thumbnail": "Thumbnail",
        "tray": "Tray",
        "download": "Download",
        "add_queue": "+ Queue",
        "cancel": "Cancel",
        "ready": "Ready.",
        "tab_queue": "Queue",
        "tab_log": "Activity",
        "tab_history": "Completed",
        "tab_converter": "Converter",
        "tab_settings": "Settings",
        "start_queue": "Start queue",
        "clear_queue": "Clear queue",
        "clear_log": "Clear log",
        "export_log": "Export log",
        "search_ph": "Search history...",
        "copy_url": "Copy URL",
        "url_copied": "URL copied.",
        "clear_history": "Clear",
        "conv_file_ph": "Select or drop a local media file...",
        "conv_btn": "Convert",
        "conv_cancel": "Cancel",
        "conv_open_folder": "Open folder",
        "conv_open_file": "Open file",
        "conv_invalid_file": "Select a valid media file.",
        "ctx_prune_missing": "Remove missing files",
        "invalid_dir_title": "Invalid folder",
        "invalid_dir_msg": "Could not create or access the output folder:\n{err}",
        "dl_skipped_archive": "Skipped (already in archive): {title}",
        "about_tip": "About / Credits",
        "about_title": "About Video Downloader",
        "about_author": "Code author: Gemini (Google)",
        "about_desc": (
            "Desktop application to download video, audio, subtitles, and clips "
            "with a concurrent queue, SponsorBlock, playlist/chapter picker, and "
            "a local FFmpeg media converter."
        ),
        "about_stack": "Stack: Python {py} • PyQt6 • yt-dlp {ytdlp} • FFmpeg",
        "about_close": "Close",
        "searching": "Searching YouTube...",
        "search_title": "Search results",
        "search_empty": "No results found.",
        "search_load": "Load",
        "search_enqueue": "Add checked to queue",
        "retry_failed": "Retry ({n})",
        "export_csv": "CSV",
        "export_csv_title": "Export history to CSV",
        "clean_titles": "Clean titles (strip tags/emojis)",
        "conv_presets": [
            ("MP3 (Audio 192k)", "mp3"),
            ("MP4 (WhatsApp / Compressed)", "mp4_small"),
            ("MP4 720p (Downscale)", "mp4_720"),
            ("MP4 (Universal H.264)", "mp4"),
            ("Audio Only (Stream Copy)", "audio_copy"),
            ("Mute Video (Remove Audio)", "mute"),
            ("Animated GIF (High Quality)", "gif"),
            ("WAV (Uncompressed)", "wav"),
        ],
        "lbl_name": "Filename:",
        "lbl_limit": "Limit:",
        "lbl_parallel": "Parallel:",
        "lbl_vcodec": "Codec:",
        "lbl_alang": "Audio:",
        "lbl_sub_lang": "Subs:",
        "lbl_browser": "Browser:",
        "lbl_retries": "Retries:",
        "lbl_proxy": "Proxy:",
        "proxy_ph": "http://127.0.0.1:8080 or socks5://... (optional)",
        "lbl_finish": "On finish:",
        "finish_none": "Nothing",
        "finish_close": "Close app",
        "finish_shutdown": "Shutdown PC",
        "subfolders": "Subfolders (Videos/Audio)",
        "metadata": "Embed metadata & cover",
        "sponsorblock": "SponsorBlock (skip promos)",
        "autoclipboard": "Auto-paste copied URL",
        "auto_analyze": "Auto-analyze on paste",
        "avoid_dups": "Skip duplicates (archive)",
        "split_chapters": "Split by chapters",
        "ctx_open_file": "Open file",
        "ctx_open_folder": "Open folder",
        "ctx_copy_url": "Copy URL",
        "ctx_redownload": "Download again",
        "ctx_remove": "Remove from history",
        "tray_show": "Show",
        "tray_quit": "Quit",
        "tray_bg": "Running in system tray.",
        "q_cancel_one": "Cancel this download",
        "q_move_up": "Move up",
        "q_move_down": "Move down",
        "q_remove": "Remove from queue",
        "q_queued": "Queued",
        "file_missing": "The file no longer exists at:\n{path}",
        "shutdown_title": "Shutdown PC",
        "shutdown_msg": "All downloads finished.\nYour PC will shut down in {sec} seconds.",
        "shutdown_now": "Shutdown now",
        "shutdown_cancel": "Cancel shutdown",
        "ytdlp_frozen": "Self-update requires running from Python (unavailable in frozen executable).",
        "ytdlp_ok": "yt-dlp updated. Restart the app to apply changes.",
        "ytdlp_err": "Could not update yt-dlp: {err}",
        "ffmpeg_ready": "ffmpeg ready.",
        "ffmpeg_not_found": "Warning: ffmpeg not found.",
        "ffmpeg_ok_msg": "FFmpeg is installed and ready.",
        "ffmpeg_missing_msg": (
            "ffmpeg was not found in PATH.\n\n"
            "Without ffmpeg, high-res video+audio merging and the local converter will not work.\n\n"
            "To install on Windows, run in PowerShell:\n"
            "winget install Gyan.FFmpeg\n\n"
            "Then restart the app."
        ),
        "conv_no_ffmpeg": "ffmpeg was not found in PATH.",
        "conv_converting": "Converting...",
        "conv_cancelled": "Conversion cancelled.",
        "conv_done": "Converted: {name}",
        "dl_cancelled": "Download cancelled.",
        "dl_processing": "Processing...",
        "dl_done_title": "Download complete",
        "warn_ffmpeg_clip": "Warning: ffmpeg is required for clip trimming; downloading full media.",
        "warn_ffmpeg_merge": "Warning: ffmpeg is not installed; using pre-merged format.",
        "cleanup_temps": "Cleanup: {count} temp file(s) removed.",
    },
}


@dataclass
class DownloadTask:
    url: str
    output_dir: str
    mode: str = "video_audio"
    container_or_codec: Optional[str] = "mp4"
    quality_value: Any = None
    allow_playlist: bool = False
    embed_subtitles: bool = False
    save_thumbnail: bool = False
    cookies_path: str = ""
    browser_cookies: Optional[str] = None
    start_sec: Optional[float] = None
    end_sec: Optional[float] = None
    filename_template: str = "%(title)s.%(ext)s"
    organize_subfolders: bool = False
    embed_metadata: bool = True
    sponsorblock: bool = False
    ratelimit: Optional[int] = None
    subtitle_langs: List[str] = field(default_factory=lambda: ["es", "en"])
    video_codec: str = "auto"
    audio_lang: Optional[str] = None
    retries: int = 5
    proxy: str = ""
    avoid_duplicates: bool = False
    split_chapters: bool = False
    clean_titles: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DownloadTask":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)


class DownloadCancelledError(Exception):
    """Excepción controlada para detener una descarga cancelada por el usuario."""


class _YtdlpLogger:
    """Redirige advertencias y errores de yt-dlp al log de la interfaz."""

    def __init__(self, emit_fn):
        self._emit = emit_fn

    def debug(self, msg: str):
        pass

    def warning(self, msg: str):
        if msg:
            self._emit(f"⚠ {msg}")

    def error(self, msg: str):
        if msg:
            self._emit(f"✖ {msg}")


def _subprocess_kwargs() -> Dict[str, Any]:
    if sys.platform.startswith("win") and hasattr(subprocess, "CREATE_NO_WINDOW"):
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


def is_valid_url(url: str) -> bool:
    cleaned = (url or "").strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return False
    parsed = urlparse(cleaned)
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


_NOISE_TITLE_RE = re.compile(
    r"\s*[\(\[]\s*(?:"
    r"official\s*(?:music\s*)?(?:video|audio|lyric\s*video|visualizer)|"
    r"video\s*oficial|audio\s*oficial|lyric\s*video|lyrics?|letra|"
    r"hd|hq|4k|8k|60fps|mv|m/v|remastered|explicit"
    r")\s*[\)\]]",
    re.IGNORECASE,
)
_EMOJI_RE = re.compile(r"[\U00010000-\U0010ffff\ufe0f]", flags=re.UNICODE)


def clean_title_text(title: str) -> str:
    """Elimina etiquetas promocionales comunes, emojis y espacios sobrantes de un título."""
    original = (title or "").strip()
    if not original:
        return ""
    cleaned = _EMOJI_RE.sub("", original)
    cleaned = _NOISE_TITLE_RE.sub("", cleaned)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -_")
    return cleaned or original


def normalize_proxy(raw: str) -> str:
    cleaned = (raw or "").strip()
    if not cleaned:
        return ""
    if "://" not in cleaned:
        return f"http://{cleaned}"
    return cleaned


def resolve_entry_url(entry: Dict[str, Any], parent_url: str = "") -> str:
    for key in ("webpage_url", "url"):
        candidate = (entry.get(key) or "").strip()
        if is_valid_url(candidate):
            return candidate
    vid = (entry.get("id") or entry.get("url") or "").strip()
    hint = f"{entry.get('ie_key', '')} {entry.get('extractor_key', '')} {parent_url}".lower()
    if vid and ("youtube" in hint or "youtu.be" in hint):
        return f"https://www.youtube.com/watch?v={vid}"
    return ""


def resolve_entry_thumbnail(entry: Dict[str, Any]) -> str:
    thumb = (entry.get("thumbnail") or "").strip()
    if thumb:
        return thumb
    thumbs = entry.get("thumbnails") or []
    if isinstance(thumbs, list) and thumbs:
        for t in thumbs:
            if isinstance(t, dict) and t.get("url") and (t.get("width") or 0) >= 240:
                return str(t["url"]).strip()
        last = thumbs[-1]
        if isinstance(last, dict) and last.get("url"):
            return str(last["url"]).strip()
    vid = (entry.get("id") or "").strip()
    if vid and len(vid) == 11:
        return f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
    return ""


_BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "es-ES,es;q=0.9,en;q=0.8",
}
_AVATAR_CACHE_LOCK = threading.Lock()
_CHANNEL_AVATAR_CACHE: Dict[str, bytes] = {}
_OG_IMAGE_RE = re.compile(
    r'<meta[^>]+(?:property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']'
    r'|content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\'])',
    re.IGNORECASE,
)
_YT_AVATAR_RE = re.compile(
    r'https://yt3\.googleusercontent\.com/[^"\'\\\s<>]+',
    re.IGNORECASE,
)


def _http_get_bytes(
    url: str,
    timeout: int = 5,
    proxy: str = "",
    max_bytes: Optional[int] = None,
) -> bytes:
    try:
        proxies = {"http": proxy, "https": proxy} if proxy else None
        if requests is not None:
            with requests.get(
                url,
                timeout=timeout,
                proxies=proxies,
                headers=_BROWSER_HEADERS,
                cookies={"SOCS": "CAI"},
                stream=max_bytes is not None,
            ) as resp:
                if resp.status_code != 200:
                    return b""
                if max_bytes is None:
                    return resp.content
                chunks = []
                total = 0
                tail = b""
                for chunk in resp.iter_content(chunk_size=16384):
                    if not chunk:
                        continue
                    chunks.append(chunk)
                    total += len(chunk)
                    window = tail + chunk.lower()
                    if total >= max_bytes or b"</head>" in window:
                        break
                    tail = chunk[-16:].lower()
                return b"".join(chunks)[:max_bytes]
        else:
            req = urllib.request.Request(url, headers=_BROWSER_HEADERS)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read(max_bytes) if max_bytes is not None else resp.read()
    except Exception:
        pass
    return b""


def fetch_channel_avatar_bytes(channel_url: str, proxy: str = "", cancel_check=None) -> bytes:
    cleaned = (channel_url or "").strip()
    if not is_valid_url(cleaned):
        return b""
    with _AVATAR_CACHE_LOCK:
        cached = _CHANNEL_AVATAR_CACHE.get(cleaned)
    if cached is not None:
        return cached

    cache_key = hashlib.sha1(cleaned.encode("utf-8")).hexdigest()
    disk_file = AVATAR_CACHE_DIR / f"{cache_key}.img"
    try:
        if disk_file.is_file():
            age_secs = time.time() - disk_file.stat().st_mtime
            if age_secs < 7 * 86400:
                disk_data = disk_file.read_bytes()
                if disk_data:
                    with _AVATAR_CACHE_LOCK:
                        if len(_CHANNEL_AVATAR_CACHE) > 200:
                            _CHANNEL_AVATAR_CACHE.clear()
                        _CHANNEL_AVATAR_CACHE[cleaned] = disk_data
                    return disk_data
    except OSError:
        pass

    if cancel_check and cancel_check():
        return b""
    avatar_url = ""
    html_bytes = _http_get_bytes(cleaned, timeout=6, proxy=proxy, max_bytes=1048576)
    if html_bytes and not (cancel_check and cancel_check()):
        html = html_bytes.decode("utf-8", errors="ignore")
        m = _OG_IMAGE_RE.search(html)
        if m:
            avatar_url = (m.group(1) or m.group(2) or "").strip()
        else:
            m_yt = _YT_AVATAR_RE.search(html)
            if m_yt:
                avatar_url = m_yt.group(0).strip()

    if not is_valid_url(avatar_url) and not (cancel_check and cancel_check()):
        try:
            ydl_opts: Dict[str, Any] = {
                "quiet": True,
                "no_warnings": True,
                "skip_download": True,
                "extract_flat": True,
                "playlist_items": "0",
                "socket_timeout": 8,
            }
            if proxy:
                ydl_opts["proxy"] = proxy
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ch_info = ydl.extract_info(cleaned, download=False) or {}
            thumbs = ch_info.get("thumbnails") or []
            for th in thumbs:
                if isinstance(th, dict) and th.get("url"):
                    if "avatar" in str(th.get("id", "")).lower() or not avatar_url:
                        avatar_url = str(th["url"]).strip()
        except Exception:
            pass

    if not is_valid_url(avatar_url) or (cancel_check and cancel_check()):
        return b""
    data = _http_get_bytes(avatar_url, timeout=5, proxy=proxy)
    if data:
        with _AVATAR_CACHE_LOCK:
            if len(_CHANNEL_AVATAR_CACHE) > 200:
                _CHANNEL_AVATAR_CACHE.clear()
            _CHANNEL_AVATAR_CACHE[cleaned] = data
            try:
                AVATAR_CACHE_DIR.mkdir(parents=True, exist_ok=True)
                tmp_file = AVATAR_CACHE_DIR / f"{cache_key}.tmp"
                tmp_file.write_bytes(data)
                tmp_file.replace(disk_file)
            except OSError:
                pass
    return data


def make_circular_pixmap(pixmap: QPixmap, size: int) -> QPixmap:
    if pixmap.isNull():
        return QPixmap()
    scaled = pixmap.scaled(
        size,
        size,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x_off = max(0, (scaled.width() - size) // 2)
    y_off = max(0, (scaled.height() - size) // 2)
    cropped = scaled.copy(x_off, y_off, size, size)

    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addEllipse(0.0, 0.0, float(size), float(size))
    painter.setClipPath(path)
    painter.drawPixmap(0, 0, cropped)
    painter.end()
    return out


def create_app_icon() -> QIcon:
    size = 128
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    bg_rect = QRectF(6, 6, size - 12, size - 12)
    bg_grad = QLinearGradient(0, 0, size, size)
    bg_grad.setColorAt(0.0, QColor("#0f172a"))
    bg_grad.setColorAt(1.0, QColor("#1e293b"))

    bg_path = QPainterPath()
    bg_path.addRoundedRect(bg_rect, 28, 28)
    painter.fillPath(bg_path, bg_grad)

    painter.setPen(QPen(QColor("#38bdf8"), 2.5))
    painter.drawRoundedRect(bg_rect, 28, 28)

    accent_grad = QLinearGradient(32, 28, 96, 100)
    accent_grad.setColorAt(0.0, QColor("#38bdf8"))
    accent_grad.setColorAt(1.0, QColor("#2563eb"))

    play_path = QPainterPath()
    play_path.moveTo(40, 34)
    play_path.lineTo(92, 64)
    play_path.lineTo(40, 94)
    play_path.closeSubpath()
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(56, 189, 248, 65))
    painter.drawPath(play_path)

    arrow_pen = QPen(
        accent_grad,
        10.0,
        Qt.PenStyle.SolidLine,
        Qt.PenCapStyle.RoundCap,
        Qt.PenJoinStyle.RoundJoin,
    )
    painter.setPen(arrow_pen)
    painter.drawLine(QPointF(64, 34), QPointF(64, 82))
    painter.drawLine(QPointF(46, 66), QPointF(64, 84))
    painter.drawLine(QPointF(82, 66), QPointF(64, 84))

    painter.setPen(QPen(QColor("#7dd3fc"), 6.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    painter.drawLine(QPointF(42, 98), QPointF(86, 98))

    painter.end()
    return QIcon(pixmap)


def create_gemini_pixmap(size: int = 24) -> QPixmap:
    """Dibuja el logotipo vectorial de Gemini de 4 colores (rojo, amarillo, verde y azul)."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    c = size / 2.0
    r = size * 0.44
    ctrl = size * 0.12

    star = QPainterPath()
    star.moveTo(c, c - r)
    star.quadTo(c + ctrl, c - ctrl, c + r, c)
    star.quadTo(c + ctrl, c + ctrl, c, c + r)
    star.quadTo(c - ctrl, c + ctrl, c - r, c)
    star.quadTo(c - ctrl, c - ctrl, c, c - r)
    star.closeSubpath()

    painter.setClipPath(star)
    painter.fillRect(0, 0, size, size, QColor("#1a73e8"))

    for cx, cy, col, rad in (
        (c, c - r, QColor(234, 67, 53, 255), size * 0.56),      # Rojo arriba
        (c - r, c, QColor(251, 188, 5, 255), size * 0.52),      # Amarillo izquierda
        (c, c + r, QColor(52, 168, 83, 255), size * 0.56),      # Verde abajo
        (c + r * 0.75, c, QColor(66, 133, 244, 240), size * 0.50),  # Azul derecha
    ):
        rg = QRadialGradient(QPointF(cx, cy), rad)
        rg.setColorAt(0.0, col)
        rg.setColorAt(0.45, QColor(col.red(), col.green(), col.blue(), 170))
        rg.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        painter.fillRect(0, 0, size, size, rg)

    painter.end()
    return pixmap


def format_duration(seconds: Optional[float]) -> str:
    if seconds is None:
        return "--:--"
    total_secs = int(seconds)
    hours, remainder = divmod(total_secs, 3600)
    minutes, secs = divmod(remainder, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_bytes(num_bytes: Optional[float]) -> str:
    if not num_bytes:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB"):
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} TB"


def parse_timestamp(text: str) -> Optional[float]:
    cleaned = text.strip()
    if not cleaned:
        return None
    parts = cleaned.split(":")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        return None
    if not all(math.isfinite(n) and n >= 0 for n in nums):
        return None
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return None


def parse_range_spec(spec: str, max_count: int) -> set:
    """Convierte rangos como '1-5, 8, 10-12' en índices 1-based válidos."""
    selected = set()
    for token in spec.split(","):
        part = token.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            try:
                start = max(1, int(bounds[0].strip()))
                end = min(max_count, int(bounds[1].strip()))
                if start <= end:
                    selected.update(range(start, end + 1))
            except ValueError:
                continue
        else:
            try:
                val = int(part)
                if 1 <= val <= max_count:
                    selected.add(val)
            except ValueError:
                continue
    return selected


def unique_output_path(path: Path) -> Path:
    """Evita sobrescribir un archivo existente añadiendo un sufijo numérico."""
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def clean_subtitle_to_txt(sub_path: Path, dest_dir: Optional[Path] = None) -> Path:
    """Convierte un archivo .srt o .vtt a texto plano sin marcas de tiempo."""
    raw = sub_path.read_text(encoding="utf-8", errors="ignore")
    lines = []
    prev_line = None
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.isdigit() or "-->" in s or s.startswith(("WEBVTT", "Kind:", "Language:")):
            continue
        clean = re.sub(r"<[^>]+>", "", s).strip()
        if clean and clean != prev_line:
            prev_line = clean
            lines.append(clean)
    target_dir = dest_dir if dest_dir is not None else sub_path.parent
    txt_path = unique_output_path(target_dir / f"{sub_path.stem}.txt")
    txt_path.write_text("\n".join(lines), encoding="utf-8")
    return txt_path


def open_path_in_os(path: Path):
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except OSError:
        pass


class AnimatedButton(QPushButton):
    """Botón personalizado con animación de color suave, onda (ripple) y destello opcional."""

    def __init__(
        self,
        text: str = "",
        base_color: str = "#252b38",
        hover_color: str = "#323a4b",
        border_color: str = "#384152",
        enable_shimmer: bool = False,
        enable_shadow: bool = False,
        parent=None,
    ):
        super().__init__(text, parent)
        self._base_color = QColor(base_color)
        self._hover_color = QColor(hover_color)
        self._border_color = QColor(border_color)
        self._current_color = QColor(base_color)
        self._enable_shimmer = enable_shimmer

        self._hover_progress = 0.0
        self._press_offset = 0.0
        self._ripple_center = QPointF()
        self._ripple_radius = 0.0
        self._ripple_opacity = 0.0
        self._shimmer_pos = -0.5

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

        self._shadow: Optional[QGraphicsDropShadowEffect] = None
        if enable_shadow:
            self._shadow = QGraphicsDropShadowEffect(self)
            self._shadow.setBlurRadius(8)
            self._shadow.setOffset(0, 2)
            self._shadow.setColor(QColor(0, 0, 0, 80))
            self.setGraphicsEffect(self._shadow)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(220)
        self._hover_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._hover_anim.valueChanged.connect(self._on_hover_value)

        self._ripple_anim = QVariantAnimation(self)
        self._ripple_anim.setDuration(420)
        self._ripple_anim.setStartValue(0.0)
        self._ripple_anim.setEndValue(1.0)
        self._ripple_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._ripple_anim.valueChanged.connect(self._on_ripple_value)

        self._shimmer_anim = QVariantAnimation(self)
        self._shimmer_anim.setDuration(900)
        self._shimmer_anim.setStartValue(-0.4)
        self._shimmer_anim.setEndValue(1.4)
        self._shimmer_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)
        self._shimmer_anim.valueChanged.connect(self._on_shimmer_value)

        if self._enable_shimmer:
            self._shimmer_timer = QTimer(self)
            self._shimmer_timer.timeout.connect(self._trigger_shimmer)
            self._shimmer_timer.start(4500)

    def sizeHint(self) -> QSize:
        fm = QFontMetrics(self.font())
        w = max(super().sizeHint().width(), fm.horizontalAdvance(self.text()) + 24)
        h = max(super().sizeHint().height(), fm.height() + 10)
        return QSize(w, h)

    def minimumSizeHint(self) -> QSize:
        return self.sizeHint()

    def set_palette_colors(self, base: str, hover: str, border: str):
        self._base_color = QColor(base)
        self._hover_color = QColor(hover)
        self._border_color = QColor(border)
        self._on_hover_value(self._hover_progress)

    def _trigger_shimmer(self):
        win = self.window()
        if (
            self.isEnabled()
            and self.isVisible()
            and (win is None or not win.isMinimized())
            and self._shimmer_anim.state() != QVariantAnimation.State.Running
        ):
            self._shimmer_anim.start()

    def _on_hover_value(self, value: float):
        self._hover_progress = float(value)
        r = int(self._base_color.red() + (self._hover_color.red() - self._base_color.red()) * value)
        g = int(self._base_color.green() + (self._hover_color.green() - self._base_color.green()) * value)
        b = int(self._base_color.blue() + (self._hover_color.blue() - self._base_color.blue()) * value)
        self._current_color = QColor(r, g, b)
        if self._shadow is not None:
            self._shadow.setBlurRadius(8 + int(10 * value))
            if self._enable_shimmer:
                self._shadow.setColor(QColor(59, 130, 246, int(70 + 90 * value)))
        self.update()

    def _on_ripple_value(self, value: float):
        max_radius = (self.width() ** 2 + self.height() ** 2) ** 0.5
        self._ripple_radius = max_radius * float(value)
        self._ripple_opacity = 0.35 * (1.0 - float(value))
        self.update()

    def _on_shimmer_value(self, value: float):
        self._shimmer_pos = float(value)
        self.update()

    def enterEvent(self, event):
        if self.isEnabled():
            self._hover_anim.stop()
            self._hover_anim.setStartValue(self._hover_progress)
            self._hover_anim.setEndValue(1.0)
            self._hover_anim.start()
            if self._enable_shimmer:
                self._trigger_shimmer()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_progress)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if self.isEnabled() and event.button() == Qt.MouseButton.LeftButton:
            self._press_offset = 1.5
            self._ripple_center = event.position()
            self._ripple_anim.stop()
            self._ripple_anim.start()
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._press_offset = 0.0
        self.update()
        super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRectF(0.5, 0.5 + self._press_offset * 0.5, self.width() - 1.0, self.height() - 1.5)
        radius = 8.0

        clip_path = QPainterPath()
        clip_path.addRoundedRect(rect, radius, radius)
        painter.setClipPath(clip_path)

        if not self.isEnabled():
            bg = QColor("#1b1f29")
            text_color = QColor("#5d6575")
            border = QColor("#262b38")
        else:
            bg = self._current_color
            text_color = QColor("#ffffff")
            border = self._border_color.lighter(115) if self._hover_progress > 0.2 else self._border_color

        painter.fillPath(clip_path, bg)

        if self.isEnabled() and self._enable_shimmer and -0.4 <= self._shimmer_pos <= 1.4:
            x_center = self.width() * self._shimmer_pos
            grad = QLinearGradient(x_center - 45, 0, x_center + 45, self.height())
            grad.setColorAt(0.0, QColor(255, 255, 255, 0))
            grad.setColorAt(0.5, QColor(255, 255, 255, 55))
            grad.setColorAt(1.0, QColor(255, 255, 255, 0))
            painter.fillRect(rect, grad)

        if self._ripple_opacity > 0.01:
            ripple_color = QColor(255, 255, 255, int(255 * self._ripple_opacity))
            painter.setBrush(ripple_color)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(self._ripple_center, self._ripple_radius, self._ripple_radius)

        painter.setClipping(False)
        painter.setPen(QPen(border, 1.0))
        painter.drawRoundedRect(rect, radius, radius)

        painter.setPen(text_color)
        painter.setFont(self.font())
        text_rect = rect.adjusted(6, self._press_offset * 0.5, -6, 0)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self.text())


class PlaylistSelectorDialog(QDialog):
    """Diálogo compacto para seleccionar videos individuales o por rango de una playlist."""

    def __init__(self, entries: List[Dict[str, Any]], lang: str = "es", parent_url: str = "", parent=None):
        super().__init__(parent)
        t = TRANSLATIONS[lang]
        self.setWindowTitle(t["pl_dialog_title"])
        self.resize(440, 480)

        layout = QVBoxLayout(self)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(t["pl_search_ph"])
        self.search_input.textChanged.connect(self._filter_items)
        layout.addWidget(self.search_input)

        range_row = QHBoxLayout()
        self.range_input = QLineEdit()
        self.range_input.setPlaceholderText(t["pl_range_ph"])
        apply_range_btn = QPushButton(t["pl_apply"])
        apply_range_btn.clicked.connect(self._apply_range)
        range_row.addWidget(self.range_input, stretch=1)
        range_row.addWidget(apply_range_btn)
        layout.addLayout(range_row)

        self.list_widget = QListWidget()
        for idx, entry in enumerate(entries, start=1):
            if not entry:
                continue
            display_idx = self.list_widget.count() + 1
            title = entry.get("title") or f"Video {idx}"
            dur = format_duration(entry.get("duration")) if entry.get("duration") else ""
            dur_prefix = f"[{dur}] " if dur else ""
            url = resolve_entry_url(entry, parent_url)
            item = QListWidgetItem(f"{display_idx}. {dur_prefix}{title}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, url)
            item.setData(Qt.ItemDataRole.UserRole + 1, display_idx)
            self.list_widget.addItem(item)

        btn_row = QHBoxLayout()
        all_btn = QPushButton(t["pl_all"])
        none_btn = QPushButton(t["pl_none"])
        all_btn.clicked.connect(lambda: self._set_all(Qt.CheckState.Checked))
        none_btn.clicked.connect(lambda: self._set_all(Qt.CheckState.Unchecked))
        btn_row.addWidget(all_btn)
        btn_row.addWidget(none_btn)
        btn_row.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(self.list_widget)
        layout.addLayout(btn_row)
        layout.addWidget(buttons)

    def _filter_items(self, text: str):
        q = text.strip().lower()
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            item.setHidden(bool(q) and q not in item.text().lower())

    def _set_all(self, state: Qt.CheckState):
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if not item.isHidden():
                item.setCheckState(state)

    def _apply_range(self):
        spec = self.range_input.text().strip()
        if not spec:
            return
        indices = parse_range_spec(spec, self.list_widget.count())
        if not indices:
            return
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            idx = item.data(Qt.ItemDataRole.UserRole + 1)
            item.setCheckState(
                Qt.CheckState.Checked if idx in indices else Qt.CheckState.Unchecked
            )

    def selected_urls(self) -> List[str]:
        urls = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                url = item.data(Qt.ItemDataRole.UserRole)
                if url:
                    urls.append(url)
        return urls


class ChapterSelectorDialog(QDialog):
    """Diálogo para elegir un capítulo del video y rellenar el rango de recorte."""

    def __init__(self, chapters: List[Dict[str, Any]], lang: str = "es", parent=None):
        super().__init__(parent)
        t = TRANSLATIONS[lang]
        self.setWindowTitle(t["ch_dialog_title"])
        self.resize(390, 360)
        self.selected_chapter: Optional[Dict[str, Any]] = None

        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        for idx, ch in enumerate(chapters, start=1):
            start_s = format_duration(ch.get("start_time"))
            end_s = format_duration(ch.get("end_time"))
            title = ch.get("title") or t["ch_default"].format(idx=idx)
            item = QListWidgetItem(f"{idx}. [{start_s} - {end_s}] {title}")
            item.setData(Qt.ItemDataRole.UserRole, ch)
            self.list_widget.addItem(item)

        self.list_widget.itemDoubleClicked.connect(self._on_accept)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(self.list_widget)
        layout.addWidget(buttons)

    def _on_accept(self):
        item = self.list_widget.currentItem()
        if item:
            self.selected_chapter = item.data(Qt.ItemDataRole.UserRole)
            self.accept()


class ShutdownCountdownDialog(QDialog):
    """Confirmación con cuenta regresiva antes de apagar el equipo."""

    def __init__(self, lang: str = "es", seconds: int = 15, parent=None):
        super().__init__(parent)
        self.lang = lang
        self.remaining = seconds
        t = TRANSLATIONS[lang]
        self.setWindowTitle(t["shutdown_title"])
        self.setModal(True)
        self.resize(340, 140)

        layout = QVBoxLayout(self)
        self.msg_label = QLabel()
        self.msg_label.setWordWrap(True)
        layout.addWidget(self.msg_label)

        btn_row = QHBoxLayout()
        now_btn = QPushButton(t["shutdown_now"])
        cancel_btn = QPushButton(t["shutdown_cancel"])
        now_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(now_btn)
        layout.addLayout(btn_row)

        self._update_label()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(1000)

    def _update_label(self):
        self.msg_label.setText(
            TRANSLATIONS[self.lang]["shutdown_msg"].format(sec=self.remaining)
        )

    def _tick(self):
        self.remaining -= 1
        if self.remaining <= 0:
            self._timer.stop()
            self.accept()
        else:
            self._update_label()

    def done(self, result: int):
        self._timer.stop()
        super().done(result)

    def closeEvent(self, event):
        self._timer.stop()
        super().closeEvent(event)


class AboutDialog(QDialog):
    """Diálogo de créditos e información de la aplicación."""

    def __init__(self, app_icon: QIcon, lang: str = "es", parent=None):
        super().__init__(parent)
        t = TRANSLATIONS[lang]
        self.setWindowTitle(t["about_title"])
        self.setModal(True)
        self.resize(400, 260)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 16, 16, 14)

        top_row = QHBoxLayout()
        top_row.setSpacing(12)
        icon_lbl = QLabel()
        icon_lbl.setPixmap(app_icon.pixmap(52, 52))
        icon_lbl.setFixedSize(52, 52)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        app_lbl = QLabel(t["app_title"])
        app_lbl.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))
        author_row = QHBoxLayout()
        author_row.setSpacing(6)
        author_row.setContentsMargins(0, 0, 0, 0)
        gemini_lbl = QLabel()
        gemini_lbl.setPixmap(create_gemini_pixmap(24))
        gemini_lbl.setFixedSize(24, 24)
        author_lbl = QLabel(t["about_author"])
        author_lbl.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
        author_row.addWidget(gemini_lbl)
        author_row.addWidget(author_lbl, stretch=1)

        title_col.addWidget(app_lbl)
        title_col.addLayout(author_row)

        top_row.addWidget(icon_lbl)
        top_row.addLayout(title_col, stretch=1)
        layout.addLayout(top_row)

        desc_lbl = QLabel(t["about_desc"])
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        stack_lbl = QLabel(
            t["about_stack"].format(
                py=platform.python_version(),
                ytdlp=yt_dlp.version.__version__,
            )
        )
        stack_lbl.setObjectName("MutedLabel")
        stack_lbl.setWordWrap(True)
        layout.addWidget(stack_lbl)

        layout.addStretch()

        close_btn = QPushButton(t["about_close"])
        close_btn.clicked.connect(self.accept)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)


_RUNNING_THUMB_WORKERS: set = set()


class ThumbBatchWorker(QThread):
    """Descarga miniaturas y avatares de canal en paralelo sin bloquear el diálogo."""

    thumb_loaded = pyqtSignal(int, bytes)
    avatar_loaded = pyqtSignal(int, bytes)

    def __init__(self, thumb_tasks: List[tuple], avatar_tasks: List[tuple], proxy: str = ""):
        super().__init__()
        self.thumb_tasks = thumb_tasks
        self.avatar_tasks = avatar_tasks
        self.proxy = proxy.strip()
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def _fetch_thumb(self, row: int, url: str) -> tuple:
        if self._cancelled:
            return "thumb", [row], b""
        data = _http_get_bytes(url, timeout=4, proxy=self.proxy)
        return "thumb", [row], data

    def _fetch_avatar(self, rows: List[int], channel_url: str) -> tuple:
        if self._cancelled:
            return "avatar", rows, b""
        data = fetch_channel_avatar_bytes(channel_url, self.proxy, lambda: self._cancelled)
        return "avatar", rows, data

    def run(self):
        if (not self.thumb_tasks and not self.avatar_tasks) or self._cancelled:
            return
        grouped_avatars: Dict[str, List[int]] = {}
        for row, ch_url in self.avatar_tasks:
            grouped_avatars.setdefault(ch_url, []).append(row)

        pool = ThreadPoolExecutor(max_workers=6)
        try:
            futures = [pool.submit(self._fetch_thumb, row, url) for row, url in self.thumb_tasks]
            futures.extend(
                pool.submit(self._fetch_avatar, rows, ch_url)
                for ch_url, rows in grouped_avatars.items()
            )
            for fut in as_completed(futures):
                if self._cancelled:
                    break
                try:
                    kind, rows, data = fut.result()
                    if data and not self._cancelled:
                        sig = self.thumb_loaded if kind == "thumb" else self.avatar_loaded
                        for r in rows:
                            sig.emit(r, data)
                except Exception:
                    pass
        finally:
            pool.shutdown(wait=False, cancel_futures=True)


class SearchResultsDialog(QDialog):
    """Diálogo para elegir resultados de búsqueda directa de yt-dlp con miniaturas asíncronas."""

    def __init__(self, entries: List[Dict[str, Any]], lang: str = "es", proxy: str = "", parent=None):
        super().__init__(parent)
        t = TRANSLATIONS[lang]
        self.setWindowTitle(t["search_title"])
        self.resize(540, 480)
        self.single_url: str = ""
        self.checked_urls: List[str] = []
        self._thumb_worker: Optional[ThumbBatchWorker] = None
        self._row_thumbs: Dict[int, QPixmap] = {}
        self._row_avatars: Dict[int, QPixmap] = {}

        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        self.list_widget.setIconSize(QSize(80, 45))
        self.list_widget.setSpacing(3)
        self.list_widget.setWordWrap(True)

        placeholder = QPixmap(80, 45)
        placeholder.fill(QColor("#1e293b"))
        placeholder_icon = QIcon(placeholder)

        thumb_tasks: List[tuple] = []
        avatar_tasks: List[tuple] = []
        for idx, entry in enumerate(entries, start=1):
            if not entry:
                continue
            url = resolve_entry_url(entry, "youtube")
            if not url:
                continue
            title = entry.get("title") or f"Video {idx}"
            uploader = entry.get("uploader") or entry.get("channel") or "--"
            dur = format_duration(entry.get("duration")) if entry.get("duration") else "--:--"
            row_idx = self.list_widget.count()
            item = QListWidgetItem(placeholder_icon, f"{idx}. [{dur}] {title}\n    {uploader}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, url)
            self.list_widget.addItem(item)

            thumb_url = resolve_entry_thumbnail(entry)
            if thumb_url:
                thumb_tasks.append((row_idx, thumb_url))
            ch_url = (entry.get("channel_url") or entry.get("uploader_url") or "").strip()
            if is_valid_url(ch_url):
                avatar_tasks.append((row_idx, ch_url))

        self.list_widget.itemDoubleClicked.connect(self._on_load_current)
        layout.addWidget(self.list_widget)

        if self.list_widget.count() > 0:
            self.list_widget.setCurrentRow(0)

        btn_row = QHBoxLayout()
        load_btn = QPushButton(t["search_load"])
        load_btn.setEnabled(self.list_widget.count() > 0)
        self.enqueue_btn = QPushButton(t["search_enqueue"])
        self.enqueue_btn.setEnabled(False)
        cancel_btn = QPushButton(t["cancel"])
        load_btn.clicked.connect(self._on_load_current)
        self.enqueue_btn.clicked.connect(self._on_enqueue_checked)
        cancel_btn.clicked.connect(self.reject)
        self.list_widget.itemChanged.connect(self._update_enqueue_btn)
        btn_row.addWidget(load_btn)
        btn_row.addWidget(self.enqueue_btn)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

        if thumb_tasks or avatar_tasks:
            worker = ThumbBatchWorker(thumb_tasks, avatar_tasks, proxy)
            self._thumb_worker = worker
            _RUNNING_THUMB_WORKERS.add(worker)
            worker.thumb_loaded.connect(self._on_thumb_loaded)
            worker.avatar_loaded.connect(self._on_avatar_loaded)
            worker.finished.connect(lambda w=worker: self._on_thumb_worker_finished(w))
            worker.finished.connect(worker.deleteLater)
            worker.start()

    def _update_row_icon(self, row: int):
        item = self.list_widget.item(row)
        if item is None:
            return
        canvas = QPixmap(80, 45)
        canvas.fill(QColor("#1e293b"))
        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        thumb = self._row_thumbs.get(row)
        if thumb is not None and not thumb.isNull():
            x = (80 - thumb.width()) // 2
            y = (45 - thumb.height()) // 2
            painter.drawPixmap(x, y, thumb)

        avatar = self._row_avatars.get(row)
        if avatar is not None and not avatar.isNull():
            ax, ay = 80 - 22 - 2, 45 - 22 - 2
            painter.setPen(QPen(QColor("#0f172a"), 1.5))
            painter.setBrush(QColor("#0f172a"))
            painter.drawEllipse(ax - 1, ay - 1, 24, 24)
            painter.drawPixmap(ax, ay, avatar)

        painter.end()
        item.setIcon(QIcon(canvas))

    def _on_thumb_loaded(self, row: int, data: bytes):
        pixmap = QPixmap()
        if pixmap.loadFromData(data) and not pixmap.isNull():
            self._row_thumbs[row] = pixmap.scaled(
                80,
                45,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._update_row_icon(row)

    def _on_avatar_loaded(self, row: int, data: bytes):
        pixmap = QPixmap()
        if pixmap.loadFromData(data) and not pixmap.isNull():
            self._row_avatars[row] = make_circular_pixmap(pixmap, 22)
            self._update_row_icon(row)

    def _update_enqueue_btn(self):
        has_checked = any(
            self.list_widget.item(i).checkState() == Qt.CheckState.Checked
            for i in range(self.list_widget.count())
        )
        self.enqueue_btn.setEnabled(has_checked)

    def _on_thumb_worker_finished(self, worker: ThumbBatchWorker):
        _RUNNING_THUMB_WORKERS.discard(worker)
        if self._thumb_worker is worker:
            self._thumb_worker = None

    def _stop_thumb_worker(self):
        worker = self._thumb_worker
        self._thumb_worker = None
        if worker is not None:
            try:
                worker.cancel()
                for sig, slot in (
                    (worker.thumb_loaded, self._on_thumb_loaded),
                    (worker.avatar_loaded, self._on_avatar_loaded),
                ):
                    try:
                        sig.disconnect(slot)
                    except (TypeError, RuntimeError):
                        pass
            except RuntimeError:
                pass

    def done(self, result: int):
        self._stop_thumb_worker()
        super().done(result)

    def closeEvent(self, event):
        self._stop_thumb_worker()
        super().closeEvent(event)

    def _on_load_current(self):
        item = self.list_widget.currentItem()
        if item:
            self.single_url = item.data(Qt.ItemDataRole.UserRole) or ""
            if self.single_url:
                self.accept()

    def _on_enqueue_checked(self):
        urls = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                url = item.data(Qt.ItemDataRole.UserRole)
                if url:
                    urls.append(url)
        self.checked_urls = urls
        if urls:
            self.accept()


class SearchWorker(QThread):
    results_ready = pyqtSignal(list)
    error_occurred = pyqtSignal(str)

    def __init__(self, query: str, proxy: str = ""):
        super().__init__()
        self.query = query.strip()
        self.proxy = proxy.strip()
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        ydl_opts: Dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": True,
            "socket_timeout": 15,
        }
        if self.proxy:
            ydl_opts["proxy"] = self.proxy
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(f"ytsearch10:{self.query}", download=False) or {}
            if self._cancelled:
                return
            entries = [e for e in (info.get("entries") or []) if e]
            self.results_ready.emit(entries)
        except Exception as exc:
            if not self._cancelled:
                self.error_occurred.emit(str(exc))


class InfoWorker(QThread):
    info_ready = pyqtSignal(dict, bytes, bytes)
    error_occurred = pyqtSignal(str)

    def __init__(
        self,
        url: str,
        cookies_path: str = "",
        browser_cookies: Optional[str] = None,
        proxy: str = "",
    ):
        super().__init__()
        self.url = url
        self.cookies_path = cookies_path
        self.browser_cookies = browser_cookies
        self.proxy = proxy.strip()
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        ydl_opts: Dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": "in_playlist",
            "socket_timeout": 15,
        }
        if self.cookies_path and Path(self.cookies_path).is_file():
            ydl_opts["cookiefile"] = self.cookies_path
        elif self.browser_cookies:
            ydl_opts["cookiesfrombrowser"] = (self.browser_cookies,)

        if self.proxy:
            ydl_opts["proxy"] = self.proxy

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(self.url, download=False)

            if self._cancelled:
                return

            if info and info.get("entries") is not None:
                info["entries"] = list(info["entries"])

            thumb_url = info.get("thumbnail") if info else None
            if not thumb_url and info and info.get("thumbnails"):
                thumb_url = (info["thumbnails"][-1] or {}).get("url")
            if not thumb_url and info and info.get("entries"):
                first_entry = next((e for e in info["entries"] if e), None)
                if first_entry:
                    thumb_url = first_entry.get("thumbnail") or (
                        (first_entry.get("thumbnails") or [{}])[-1] or {}
                    ).get("url")

            ch_url = ""
            if info is not None:
                ch_url = (info.get("channel_url") or info.get("uploader_url") or "").strip()
                if not ch_url and info.get("entries"):
                    first_e = next((e for e in info["entries"] if e), None)
                    if first_e:
                        ch_url = (first_e.get("channel_url") or first_e.get("uploader_url") or "").strip()

            thumb_data = b""
            avatar_data = b""
            if not self._cancelled and (thumb_url or ch_url):
                pool = ThreadPoolExecutor(max_workers=2)
                try:
                    fut_thumb = (
                        pool.submit(_http_get_bytes, thumb_url, 8, self.proxy)
                        if thumb_url
                        else None
                    )
                    fut_avatar = (
                        pool.submit(
                            fetch_channel_avatar_bytes,
                            ch_url,
                            self.proxy,
                            lambda: self._cancelled,
                        )
                        if ch_url
                        else None
                    )
                    if fut_thumb is not None and not self._cancelled:
                        thumb_data = fut_thumb.result()
                    if fut_avatar is not None and not self._cancelled:
                        avatar_data = fut_avatar.result()
                except Exception:
                    pass
                finally:
                    pool.shutdown(wait=False, cancel_futures=True)

            if not self._cancelled and info is not None:
                self.info_ready.emit(info, thumb_data, avatar_data)
        except Exception as exc:
            if not self._cancelled:
                self.error_occurred.emit(str(exc))


class UpdateYtdlpWorker(QThread):
    finished_update = pyqtSignal(bool, str)

    def __init__(self, lang: str = "es"):
        super().__init__()
        self.lang = lang

    def run(self):
        t = TRANSLATIONS[self.lang]
        if getattr(sys, "frozen", False):
            self.finished_update.emit(False, t["ytdlp_frozen"])
            return
        try:
            cmd = [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"]
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                **_subprocess_kwargs(),
            )
            if proc.returncode != 0 and sys.prefix == sys.base_prefix:
                proc = subprocess.run(
                    [sys.executable, "-m", "pip", "install", "--user", "-U", "yt-dlp"],
                    capture_output=True,
                    text=True,
                    timeout=120,
                    **_subprocess_kwargs(),
                )
            if proc.returncode == 0:
                self.finished_update.emit(True, t["ytdlp_ok"])
            else:
                err = (proc.stderr or proc.stdout or "Error").strip()
                self.finished_update.emit(False, t["ytdlp_err"].format(err=err))
        except Exception as exc:
            self.finished_update.emit(False, t["ytdlp_err"].format(err=exc))


class ConvertWorker(QThread):
    """Convierte o comprime archivos multimedia locales usando ffmpeg con progreso real y cancelación."""

    progress_updated = pyqtSignal(float, str)
    finished_convert = pyqtSignal(bool, str, str)

    def __init__(self, input_path: str, preset: str, lang: str = "es"):
        super().__init__()
        self.input_path = Path(input_path)
        self.preset = preset
        self.lang = lang
        self._cancelled = False
        self._proc: Optional[subprocess.Popen] = None

    def cancel(self):
        self._cancelled = True
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass

    def _probe_duration(self) -> float:
        if shutil.which("ffprobe") is None:
            return 0.0
        try:
            proc = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(self.input_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
                **_subprocess_kwargs(),
            )
            return float((proc.stdout or "0").strip() or 0.0)
        except Exception:
            return 0.0

    def _probe_audio_codec(self) -> str:
        if shutil.which("ffprobe") is None:
            return ""
        try:
            proc = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "a:0",
                    "-show_entries",
                    "stream=codec_name",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(self.input_path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
                **_subprocess_kwargs(),
            )
            return (proc.stdout or "").strip().lower()
        except Exception:
            return ""

    def run(self):
        t = TRANSLATIONS[self.lang]
        if shutil.which("ffmpeg") is None:
            self.finished_convert.emit(False, t["conv_no_ffmpeg"], "")
            return

        stem = self.input_path.stem
        parent = self.input_path.parent

        if self.preset == "mp3":
            out = unique_output_path(parent / f"{stem}_conv.mp3")
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-vn", "-ab", "192k", str(out)]
        elif self.preset == "mp4_small":
            out = unique_output_path(parent / f"{stem}_whatsapp.mp4")
            cmd = [
                "ffmpeg", "-y", "-i", str(self.input_path),
                "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-pix_fmt", "yuv420p",
                "-vcodec", "libx264", "-crf", "28", "-preset", "fast",
                "-acodec", "aac", "-b:a", "128k", str(out),
            ]
        elif self.preset == "mp4_720":
            out = unique_output_path(parent / f"{stem}_720p.mp4")
            cmd = [
                "ffmpeg", "-y", "-i", str(self.input_path),
                "-vf", "scale=-2:720", "-pix_fmt", "yuv420p",
                "-vcodec", "libx264", "-crf", "23", "-preset", "fast",
                "-acodec", "aac", "-b:a", "160k", str(out),
            ]
        elif self.preset == "audio_copy":
            codec_name = self._probe_audio_codec()
            audio_ext = AUDIO_CODEC_EXT_MAP.get(codec_name, ".mka")
            out = unique_output_path(parent / f"{stem}_audio{audio_ext}")
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-vn", "-acodec", "copy", str(out)]
        elif self.preset == "mute":
            ext = self.input_path.suffix or ".mp4"
            out = unique_output_path(parent / f"{stem}_muted{ext}")
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-c:v", "copy", "-an", str(out)]
        elif self.preset == "gif":
            out = unique_output_path(parent / f"{stem}.gif")
            cmd = [
                "ffmpeg", "-y", "-i", str(self.input_path),
                "-vf", "fps=12,scale=480:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse",
                str(out),
            ]
        elif self.preset == "wav":
            out = unique_output_path(parent / f"{stem}_conv.wav")
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-vn", str(out)]
        else:
            out = unique_output_path(parent / f"{stem}_conv.mp4")
            cmd = [
                "ffmpeg", "-y", "-i", str(self.input_path),
                "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-pix_fmt", "yuv420p",
                "-c:v", "libx264", "-c:a", "aac", str(out),
            ]

        duration = self._probe_duration()
        if duration <= 0:
            self.progress_updated.emit(-1.0, t["conv_converting"])
        progress_cmd = [cmd[0], "-progress", "pipe:1", "-nostats"] + cmd[1:]
        progress_keys = {
            "frame", "fps", "bitrate", "total_size", "out_time_us",
            "out_time_ms", "out_time", "dup_frames", "drop_frames",
            "speed", "progress",
        }

        try:
            self._proc = subprocess.Popen(
                progress_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                **_subprocess_kwargs(),
            )
            tail_lines: List[str] = []
            if self._proc.stdout is not None:
                for line in self._proc.stdout:
                    if self._cancelled:
                        self.cancel()
                        break
                    line = line.strip()
                    if line.startswith("out_time_ms=") and duration > 0:
                        try:
                            out_us = int(line.split("=", 1)[1])
                            pct = min(99.0, max(0.0, (out_us / 1_000_000.0) / duration * 100.0))
                            self.progress_updated.emit(pct, f"{t['conv_converting']} {pct:.1f}%")
                        except ValueError:
                            pass
                    elif line:
                        key_part = line.split("=", 1)[0].strip()
                        if key_part not in progress_keys and not key_part.startswith("stream_"):
                            tail_lines.append(line)
                            if len(tail_lines) > 30:
                                tail_lines.pop(0)

            try:
                self._proc.wait(timeout=3 if self._cancelled else None)
            except subprocess.TimeoutExpired:
                try:
                    self._proc.kill()
                    self._proc.wait()
                except Exception:
                    pass
            stderr_text = "\n".join(tail_lines)
            if self._cancelled:
                try:
                    out.unlink(missing_ok=True)
                except Exception:
                    pass
                self.finished_convert.emit(False, t["conv_cancelled"], "")
                return

            if self._proc.returncode == 0:
                self.progress_updated.emit(100.0, t["conv_done"].format(name=out.name))
                self.finished_convert.emit(True, t["conv_done"].format(name=out.name), str(out))
            else:
                self.finished_convert.emit(False, (stderr_text or "Error")[-300:], "")
        except Exception as exc:
            self.finished_convert.emit(False, str(exc), "")


class DownloadWorker(QThread):
    progress_updated = pyqtSignal(object, float, str)
    log_message = pyqtSignal(str)
    download_finished = pyqtSignal(object, str, str, str)
    error_occurred = pyqtSignal(object, str)

    def __init__(self, task: DownloadTask, lang: str = "es"):
        super().__init__()
        self.task = task
        self.lang = lang
        self._cancelled = False
        self._last_filename = ""
        self._last_sub_filename = ""
        self._final_filepath = ""
        self._last_progress_emit = 0.0

    def cancel(self):
        self._cancelled = True

    def _progress_hook(self, d: Dict[str, Any]):
        t = TRANSLATIONS[self.lang]
        if self._cancelled:
            raise DownloadCancelledError(t["dl_cancelled"])

        status = d.get("status")
        if status == "downloading":
            now = time.monotonic()
            if now - self._last_progress_emit < 0.1:
                return
            self._last_progress_emit = now
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes") or 0
            speed = format_bytes(d.get("speed")) + "/s" if d.get("speed") else "--"
            eta = d.get("eta")
            eta_str = f"{eta}s" if eta is not None else "--"
            if total > 0:
                percent = downloaded / total * 100.0
                detail = (
                    f"{percent:.1f}% • {format_bytes(downloaded)}/{format_bytes(total)}"
                    f" • {speed} • ETA {eta_str}"
                )
            else:
                percent = -1.0
                detail = f"{format_bytes(downloaded)} • {speed} • ETA {eta_str}"
            self.progress_updated.emit(self, percent, detail)
        elif status == "finished":
            filename = d.get("filename", "")
            if filename:
                lower_fn = filename.lower()
                if lower_fn.endswith((".srt", ".vtt")):
                    self._last_sub_filename = filename
                elif not lower_fn.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    self._last_filename = filename
            self.progress_updated.emit(self, 100.0, t["dl_processing"])
            if filename:
                self.log_message.emit(f"✓ {Path(filename).name}")

    def _postprocessor_hook(self, d: Dict[str, Any]):
        if d.get("status") == "started" and self._cancelled:
            raise DownloadCancelledError(TRANSLATIONS[self.lang]["dl_cancelled"])
        if d.get("status") == "finished":
            info_dict = d.get("info_dict") or {}
            filepath = info_dict.get("filepath") or d.get("filepath")
            if filepath:
                self._final_filepath = filepath

    def _target_output_dir(self) -> Path:
        base_dir = Path(self.task.output_dir)
        mode = self.task.mode
        if self.task.organize_subfolders:
            sub = "Audio" if mode == "audio_only" else ("Subtitles" if mode == "subtitles_only" else "Videos")
            base_dir = base_dir / sub
        base_dir.mkdir(parents=True, exist_ok=True)
        return base_dir

    def _build_ydl_opts(self, override_dir: Optional[Path] = None) -> Dict[str, Any]:
        t = TRANSLATIONS[self.lang]
        has_ffmpeg = shutil.which("ffmpeg") is not None
        base_dir = override_dir if override_dir is not None else self._target_output_dir()
        mode = self.task.mode

        template = self.task.filename_template or "%(title)s.%(ext)s"
        out_template = str(base_dir / template)

        container_or_codec = self.task.container_or_codec
        quality_value = self.task.quality_value
        embed_metadata = bool(self.task.embed_metadata)
        sponsorblock = bool(self.task.sponsorblock)
        subtitle_langs = self.task.subtitle_langs or ["es", "en"]
        video_codec = self.task.video_codec or "auto"
        audio_lang = self.task.audio_lang
        retries = int(self.task.retries or 5)
        proxy = (self.task.proxy or "").strip()

        can_embed_thumb = (
            embed_metadata
            and has_ffmpeg
            and mode in ("video_audio", "audio_only", "exact_format")
            and (mode == "exact_format" or container_or_codec in THUMBNAIL_EMBED_CONTAINERS)
        )

        postprocessors: List[Dict[str, Any]] = []

        opts: Dict[str, Any] = {
            "outtmpl": out_template,
            "noplaylist": not self.task.allow_playlist,
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
            "logger": _YtdlpLogger(self.log_message.emit),
            "quiet": True,
            "socket_timeout": 15,
            "retries": retries,
            "fragment_retries": retries,
            "concurrent_fragment_downloads": 4,
            "writethumbnail": bool(
                mode != "subtitles_only" and (self.task.save_thumbnail or can_embed_thumb)
            ),
        }

        if self.task.ratelimit:
            opts["ratelimit"] = self.task.ratelimit

        if proxy:
            opts["proxy"] = proxy

        if self.task.avoid_duplicates:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            opts["download_archive"] = str(ARCHIVE_FILE)

        cookies_path = self.task.cookies_path
        browser_cookies = self.task.browser_cookies
        if cookies_path and Path(cookies_path).is_file():
            opts["cookiefile"] = cookies_path
        elif browser_cookies:
            opts["cookiesfrombrowser"] = (browser_cookies,)

        start_sec = self.task.start_sec
        end_sec = self.task.end_sec
        if (start_sec is not None or end_sec is not None) and download_range_func is not None:
            if has_ffmpeg:
                s = start_sec if start_sec is not None else 0.0
                e = end_sec if end_sec is not None else float("inf")
                opts["download_ranges"] = download_range_func(None, [(s, e)])
                opts["force_keyframes_at_cuts"] = True
            else:
                self.log_message.emit(t["warn_ffmpeg_clip"])

        if mode == "subtitles_only":
            opts["skip_download"] = True
            opts["writesubtitles"] = True
            opts["writeautomaticsub"] = True
            opts["subtitleslangs"] = subtitle_langs
            opts["subtitlesformat"] = "srt/best"
            return opts

        vcodec_sort_map = {
            "h264": "vcodec:h264",
            "vp9": "vcodec:vp9",
            "av1": "vcodec:av01",
        }

        if mode == "audio_only":
            codec = container_or_codec or "mp3"
            bitrate = quality_value or "192"
            if audio_lang:
                opts["format"] = f"bestaudio[language^={audio_lang}]/bestaudio/best"
                opts["format_sort"] = [f"lang:{audio_lang}"]
            else:
                opts["format"] = "bestaudio/best"
            if codec != "best" and has_ffmpeg:
                postprocessors.append(
                    {
                        "key": "FFmpegExtractAudio",
                        "preferredcodec": codec,
                        "preferredquality": bitrate,
                    }
                )

        elif mode == "video_only":
            max_height = quality_value
            container = container_or_codec or "auto"
            opts["format"] = f"bestvideo[height<={max_height}]/bestvideo" if max_height else "bestvideo"
            if video_codec in vcodec_sort_map:
                opts["format_sort"] = [vcodec_sort_map[video_codec]]
            if container != "auto" and has_ffmpeg:
                postprocessors.append(
                    {
                        "key": "FFmpegVideoConvertor",
                        "preferedformat": container,
                    }
                )

        elif mode == "exact_format":
            if isinstance(quality_value, dict):
                fmt_id = quality_value.get("id") or "bv*+ba/b"
                if quality_value.get("video_only") and has_ffmpeg:
                    opts["format"] = f"{fmt_id}+ba[ext=m4a]/{fmt_id}+ba/{fmt_id}"
                else:
                    opts["format"] = fmt_id
            else:
                opts["format"] = quality_value or "bv*+ba/b"

        else:  # video_audio
            container = container_or_codec or "mp4"
            max_height = quality_value
            sort_prefs: List[str] = []

            if has_ffmpeg:
                ba_lang = f"ba[language^={audio_lang}]" if audio_lang else "ba"

                if audio_lang:
                    sort_prefs.append(f"lang:{audio_lang}")
                sort_prefs.extend(["res", "fps"])
                if video_codec in vcodec_sort_map:
                    sort_prefs.append(vcodec_sort_map[video_codec])

                if max_height:
                    opts["format"] = (
                        f"bv*[height<={max_height}]+{ba_lang}/"
                        f"bv*[height<={max_height}]+ba/"
                        f"b[height<={max_height}]/bv*+ba/b"
                    )
                else:
                    opts["format"] = f"bv*+{ba_lang}/bv*+ba/b"

                if container in ("mp4", "mov"):
                    sort_prefs.extend(["ext:mp4:m4a", "acodec:aac"])
                    if video_codec == "auto":
                        sort_prefs.append("vcodec:h264")
                    if container == "mov":
                        opts["postprocessor_args"] = {
                            "merger": ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
                        }

                if sort_prefs:
                    opts["format_sort"] = sort_prefs

                if container in ("mp4", "mkv", "webm"):
                    opts["merge_output_format"] = container
                elif container in ("mov", "avi", "flv"):
                    opts["merge_output_format"] = "mkv"
                    postprocessors.append({"key": "FFmpegVideoConvertor", "preferedformat": container})
            else:
                self.log_message.emit(t["warn_ffmpeg_merge"])
                opts["format"] = f"b[height<={max_height}]/b/best" if max_height else "b/best"

            if self.task.embed_subtitles:
                opts["writesubtitles"] = True
                opts["writeautomaticsub"] = True
                opts["subtitleslangs"] = subtitle_langs
                if has_ffmpeg and container not in ("avi", "flv"):
                    opts["embedsubtitles"] = True

        if sponsorblock and has_ffmpeg:
            postprocessors.append({"key": "SponsorBlock", "categories": ["sponsor"]})
            postprocessors.append({"key": "ModifyChapters", "remove_sponsor_segments": ["sponsor"]})

        if self.task.split_chapters and has_ffmpeg and mode in ("video_audio", "audio_only", "video_only"):
            postprocessors.append({"key": "FFmpegSplitChapters", "force_keyframes": False})

        if embed_metadata and has_ffmpeg:
            postprocessors.append({"key": "FFmpegMetadata", "add_metadata": True})
            if can_embed_thumb:
                postprocessors.append(
                    {"key": "EmbedThumbnail", "already_have_thumbnail": self.task.save_thumbnail}
                )

        if postprocessors:
            opts["postprocessors"] = postprocessors

        return opts

    @staticmethod
    def _extract_final_filepath(info: Dict[str, Any], ydl: yt_dlp.YoutubeDL) -> str:
        if not info:
            return ""
        if info.get("entries"):
            first = next((e for e in info["entries"] if e), None)
            if first:
                return DownloadWorker._extract_final_filepath(first, ydl)
            return ""
        req = info.get("requested_downloads") or []
        if req and isinstance(req, list) and req[0].get("filepath"):
            return req[0]["filepath"]
        try:
            return ydl.prepare_filename(info)
        except Exception:
            return ""

    @staticmethod
    def _snapshot_temp_files(base_dir: Path) -> set:
        try:
            return set(base_dir.rglob("*.part")) | set(base_dir.rglob("*.ytdl"))
        except Exception:
            return set()

    def _cleanup_new_temp_files(self, base_dir: Path, preexisting: set):
        t = TRANSLATIONS[self.lang]
        try:
            current = self._snapshot_temp_files(base_dir)
            removed = 0
            for tmp in current - preexisting:
                try:
                    tmp.unlink(missing_ok=True)
                    removed += 1
                except Exception:
                    pass
            if removed:
                self.log_message.emit(t["cleanup_temps"].format(count=removed))
        except Exception:
            pass

    def run(self):
        t = TRANSLATIONS[self.lang]
        base_dir = self._target_output_dir()
        preexisting_temps = self._snapshot_temp_files(base_dir)
        is_txt_subs = (
            self.task.mode == "subtitles_only" and self.task.container_or_codec == "txt"
        )

        try:
            self.log_message.emit(f"▶ {self.task.url}")

            if is_txt_subs:
                with tempfile.TemporaryDirectory(prefix="vd_subs_") as tmp_dir_str:
                    tmp_dir = Path(tmp_dir_str)
                    opts = self._build_ydl_opts(override_dir=tmp_dir)
                    with yt_dlp.YoutubeDL(opts) as ydl:
                        info = ydl.extract_info(self.task.url, download=True) or {}
                        title = info.get("title", t["dl_done_title"])
                    final_path = ""
                    sub_files = sorted(set(tmp_dir.rglob("*.srt")) | set(tmp_dir.rglob("*.vtt")))
                    for sub_file in sub_files:
                        rel_parent = sub_file.parent.relative_to(tmp_dir)
                        dest_dir = base_dir / rel_parent
                        dest_dir.mkdir(parents=True, exist_ok=True)
                        txt_file = clean_subtitle_to_txt(sub_file, dest_dir=dest_dir)
                        final_path = str(txt_file)
            else:
                opts = self._build_ydl_opts()
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(self.task.url, download=True) or {}
                    title = info.get("title", t["dl_done_title"])
                    if self.task.mode == "subtitles_only":
                        final_path = self._last_sub_filename or self._final_filepath
                    else:
                        final_path = (
                            self._final_filepath
                            or self._extract_final_filepath(info, ydl)
                            or self._last_filename
                        )

            if self.task.clean_titles:
                title = clean_title_text(title)
                paths_to_clean = []
                if not is_txt_subs and info.get("entries"):
                    for entry in info["entries"]:
                        if not entry:
                            continue
                        for req in entry.get("requested_downloads") or []:
                            ep = req.get("filepath")
                            if ep:
                                paths_to_clean.append(ep)
                if final_path and final_path not in paths_to_clean:
                    paths_to_clean.append(final_path)

                for raw_p in paths_to_clean:
                    fp = Path(raw_p)
                    if fp.is_file():
                        cleaned_stem = clean_title_text(fp.stem)
                        if cleaned_stem and cleaned_stem != fp.stem:
                            new_fp = unique_output_path(fp.with_name(f"{cleaned_stem}{fp.suffix}"))
                            try:
                                fp.rename(new_fp)
                                if raw_p == final_path:
                                    final_path = str(new_fp)
                            except OSError:
                                pass

            self.download_finished.emit(self, title, final_path, self.task.url)
        except DownloadCancelledError as exc:
            self._cleanup_new_temp_files(base_dir, preexisting_temps)
            self.error_occurred.emit(self, str(exc))
        except Exception as exc:
            self.error_occurred.emit(self, f"Error: {exc}")


class VideoDownloaderApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.app_icon = create_app_icon()
        self.setWindowIcon(self.app_icon)
        self.resize(495, 640)
        self.setMinimumSize(465, 560)
        self.setAcceptDrops(True)

        self.info_worker: Optional[InfoWorker] = None
        self.search_worker: Optional[SearchWorker] = None
        self.update_worker: Optional[UpdateYtdlpWorker] = None
        self.convert_worker: Optional[ConvertWorker] = None
        self.active_workers: List[DownloadWorker] = []
        self._worker_progress: Dict[DownloadWorker, float] = {}
        self._worker_status: Dict[DownloadWorker, str] = {}
        self._active_queue_items: Dict[DownloadWorker, QListWidgetItem] = {}

        self.lang = "es"
        self.dark_mode = True
        self.default_dir = str(Path.home() / "Downloads")
        self.cookies_path = ""
        self._last_clipboard_url = ""
        self._last_converted_path = ""
        self.analyzed_formats: List[Dict[str, Any]] = []
        self.analyzed_estimated_bytes: int = 0
        self._analyzed_url: str = ""
        self._orphaned_workers: List[QThread] = []
        self._queue_paused: bool = False
        self.playlist_entries: List[Dict[str, Any]] = []
        self.video_chapters: List[Dict[str, Any]] = []
        self.download_queue: List[DownloadTask] = []
        self.failed_tasks: List[DownloadTask] = []
        self.history_items: List[Dict[str, Any]] = []

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(300)
        self._save_timer.timeout.connect(self._save_config)

        self._setup_ui()
        self._setup_shortcuts()
        self._setup_tray()
        self._load_config()
        self._connect_settings_autosave()
        self._load_queue()
        self._apply_language()
        self._apply_styles()
        self._check_ffmpeg_status()
        self._update_disk_space_label()

        QApplication.clipboard().dataChanged.connect(self._on_clipboard_changed)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(6)
        main_layout.setContentsMargins(14, 10, 14, 10)

        # Encabezado
        header_layout = QHBoxLayout()
        header_layout.setSpacing(6)
        self.title_label = QLabel("Video Downloader")
        self.title_label.setObjectName("TitleLabel")
        self.title_label.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))

        badge_font = QFont("Segoe UI", 9)
        self.ffmpeg_badge = AnimatedButton("FFmpeg ?", "#1e293b", "#293548", "#334155")
        self.ffmpeg_badge.setFont(badge_font)
        self.ffmpeg_badge.setFixedHeight(26)
        self.ffmpeg_badge.clicked.connect(self._on_ffmpeg_badge_clicked)

        self.lang_btn = AnimatedButton("ES", "#1e293b", "#293548", "#334155")
        self.lang_btn.setFont(badge_font)
        self.lang_btn.setFixedSize(36, 26)
        self.lang_btn.clicked.connect(self.toggle_language)

        self.theme_btn = AnimatedButton("☀", "#1e293b", "#293548", "#334155")
        self.theme_btn.setFont(badge_font)
        self.theme_btn.setFixedSize(32, 26)
        self.theme_btn.clicked.connect(self.toggle_theme)

        self.update_ytdlp_btn = AnimatedButton(
            f"↻ {yt_dlp.version.__version__}",
            "#1e293b",
            "#293548",
            "#334155",
        )
        self.update_ytdlp_btn.setFont(badge_font)
        self.update_ytdlp_btn.setFixedHeight(26)
        self.update_ytdlp_btn.clicked.connect(self.update_ytdlp)

        self.about_btn = AnimatedButton("ℹ", "#1e293b", "#293548", "#334155")
        self.about_btn.setFont(badge_font)
        self.about_btn.setFixedSize(30, 26)
        self.about_btn.clicked.connect(self.show_about_dialog)

        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.ffmpeg_badge)
        header_layout.addWidget(self.lang_btn)
        header_layout.addWidget(self.theme_btn)
        header_layout.addWidget(self.update_ytdlp_btn)
        header_layout.addWidget(self.about_btn)
        main_layout.addLayout(header_layout)

        # URL
        url_layout = QHBoxLayout()
        url_layout.setSpacing(6)
        self.url_input = QLineEdit()
        self.url_input.setFixedHeight(32)
        self.url_input.returnPressed.connect(self.analyze_url)
        self.url_input.textChanged.connect(self._on_url_text_changed)

        self.paste_btn = AnimatedButton("Pegar", "#232936", "#2f3749", "#353e52")
        self.paste_btn.setFixedSize(62, 32)
        self.paste_btn.clicked.connect(self.paste_from_clipboard)

        self.analyze_btn = AnimatedButton(
            "Analizar", "#0284c7", "#0ea5e9", "#38bdf8", enable_shadow=True
        )
        self.analyze_btn.setFixedSize(78, 32)
        self.analyze_btn.clicked.connect(self.analyze_url)

        url_layout.addWidget(self.url_input, stretch=1)
        url_layout.addWidget(self.paste_btn)
        url_layout.addWidget(self.analyze_btn)
        main_layout.addLayout(url_layout)

        # Vista previa
        preview_frame = QFrame()
        preview_frame.setObjectName("CardFrame")
        preview_layout = QHBoxLayout(preview_frame)
        preview_layout.setContentsMargins(10, 6, 10, 6)
        preview_layout.setSpacing(10)

        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(96, 54)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setObjectName("ThumbLabel")

        meta_layout = QVBoxLayout()
        meta_layout.setSpacing(3)
        self.video_title_label = QLabel()
        self.video_title_label.setWordWrap(True)
        self.video_title_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        meta_row = QHBoxLayout()
        meta_row.setSpacing(6)
        meta_row.setContentsMargins(0, 0, 0, 0)
        self.channel_avatar_label = QLabel()
        self.channel_avatar_label.setFixedSize(18, 18)
        self.channel_avatar_label.hide()

        self.video_meta_label = QLabel()
        self.video_meta_label.setObjectName("MutedLabel")

        meta_row.addWidget(self.channel_avatar_label)
        meta_row.addWidget(self.video_meta_label, stretch=1)

        meta_layout.addWidget(self.video_title_label)
        meta_layout.addLayout(meta_row)
        meta_layout.addStretch()

        preview_layout.addWidget(self.thumb_label)
        preview_layout.addLayout(meta_layout, stretch=1)
        main_layout.addWidget(preview_frame)

        # Opciones principales
        options_frame = QFrame()
        options_frame.setObjectName("CardFrame")
        options_layout = QVBoxLayout(options_frame)
        options_layout.setContentsMargins(10, 7, 10, 7)
        options_layout.setSpacing(5)

        # Presets rápidos
        preset_row = QHBoxLayout()
        preset_row.setSpacing(5)
        self.preset_lbl = QLabel()
        self.preset_lbl.setObjectName("MutedLabel")
        self.preset_lbl.setFixedWidth(48)
        self.preset_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preset_1080_btn = AnimatedButton("1080p MP4", "#232936", "#2f3749", "#353e52")
        self.preset_1080_btn.setFixedHeight(22)
        self.preset_1080_btn.clicked.connect(lambda: self._apply_quick_preset("1080p"))
        self.preset_mp3_btn = AnimatedButton("MP3 320k", "#232936", "#2f3749", "#353e52")
        self.preset_mp3_btn.setFixedHeight(22)
        self.preset_mp3_btn.clicked.connect(lambda: self._apply_quick_preset("mp3"))
        self.preset_best_btn = AnimatedButton("4K/Mejor", "#232936", "#2f3749", "#353e52")
        self.preset_best_btn.setFixedHeight(22)
        self.preset_best_btn.clicked.connect(lambda: self._apply_quick_preset("best"))
        self.preset_subs_btn = AnimatedButton("Solo Subs", "#232936", "#2f3749", "#353e52")
        self.preset_subs_btn.setFixedHeight(22)
        self.preset_subs_btn.clicked.connect(lambda: self._apply_quick_preset("subs"))
        preset_row.addWidget(self.preset_lbl)
        preset_row.addWidget(self.preset_1080_btn, stretch=1)
        preset_row.addWidget(self.preset_mp3_btn, stretch=1)
        preset_row.addWidget(self.preset_best_btn, stretch=1)
        preset_row.addWidget(self.preset_subs_btn, stretch=1)
        options_layout.addLayout(preset_row)

        row0 = QHBoxLayout()
        row0.setSpacing(6)
        self.mode_lbl = QLabel()
        self.mode_lbl.setFixedWidth(48)
        self.mode_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mode_combo = QComboBox()
        self.mode_combo.setFixedHeight(28)
        self.mode_combo.addItem("", "video_audio")
        self.mode_combo.addItem("", "audio_only")
        self.mode_combo.addItem("", "video_only")
        self.mode_combo.addItem("", "exact_format")
        self.mode_combo.addItem("", "subtitles_only")
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        row0.addWidget(self.mode_lbl)
        row0.addWidget(self.mode_combo, stretch=1)
        options_layout.addLayout(row0)

        row1 = QHBoxLayout()
        row1.setSpacing(6)
        self.format_combo = QComboBox()
        self.format_combo.setFixedHeight(28)
        self.quality_combo = QComboBox()
        self.quality_combo.setFixedHeight(28)
        row1.addWidget(self.format_combo, stretch=1)
        row1.addWidget(self.quality_combo, stretch=1)
        options_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(6)
        self.path_input = QLineEdit(self.default_dir)
        self.path_input.setFixedHeight(28)
        self.path_input.textChanged.connect(self._update_disk_space_label)

        self.disk_space_label = QLabel()
        self.disk_space_label.setObjectName("MutedLabel")

        self.browse_btn = AnimatedButton("...", "#232936", "#2f3749", "#353e52")
        self.browse_btn.setFixedSize(34, 28)
        self.browse_btn.clicked.connect(self.choose_directory)

        self.open_folder_btn = AnimatedButton("Abrir", "#232936", "#2f3749", "#353e52")
        self.open_folder_btn.setFixedSize(50, 28)
        self.open_folder_btn.clicked.connect(self.open_output_folder)

        row2.addWidget(self.path_input, stretch=1)
        row2.addWidget(self.disk_space_label)
        row2.addWidget(self.browse_btn)
        row2.addWidget(self.open_folder_btn)
        options_layout.addLayout(row2)

        row_clip = QHBoxLayout()
        row_clip.setSpacing(5)
        self.clip_lbl = QLabel()
        self.clip_lbl.setObjectName("MutedLabel")
        self.clip_lbl.setFixedWidth(48)
        self.clip_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.start_time_input = QLineEdit()
        self.start_time_input.setFixedHeight(26)

        self.end_time_input = QLineEdit()
        self.end_time_input.setFixedHeight(26)

        self.clear_clip_btn = AnimatedButton("✕", "#232936", "#2f3749", "#353e52")
        self.clear_clip_btn.setFixedSize(26, 26)
        self.clear_clip_btn.clicked.connect(self._clear_clip_times)

        self.cookies_btn = AnimatedButton("Cookies", "#232936", "#2f3749", "#353e52")
        self.cookies_btn.setFixedSize(72, 26)
        self.cookies_btn.clicked.connect(self.toggle_cookies_file)

        row_clip.addWidget(self.clip_lbl)
        row_clip.addWidget(self.start_time_input, stretch=1)
        row_clip.addWidget(self.end_time_input, stretch=1)
        row_clip.addWidget(self.clear_clip_btn)
        row_clip.addWidget(self.cookies_btn)
        options_layout.addLayout(row_clip)

        row3 = QHBoxLayout()
        row3.setSpacing(5)
        self.playlist_chk = QCheckBox()
        self.pick_playlist_btn = AnimatedButton("Elegir", "#232936", "#2f3749", "#353e52")
        self.pick_playlist_btn.setFixedSize(46, 22)
        self.pick_playlist_btn.setEnabled(False)
        self.pick_playlist_btn.clicked.connect(self.open_playlist_picker)

        self.chapters_btn = AnimatedButton("Capítulos", "#232936", "#2f3749", "#353e52")
        self.chapters_btn.setFixedSize(64, 22)
        self.chapters_btn.setEnabled(False)
        self.chapters_btn.clicked.connect(self.open_chapter_picker)

        self.subtitles_chk = QCheckBox()
        self.thumbnail_chk = QCheckBox()
        self.tray_chk = QCheckBox()

        row3.addWidget(self.playlist_chk)
        row3.addWidget(self.pick_playlist_btn)
        row3.addWidget(self.chapters_btn)
        row3.addWidget(self.subtitles_chk)
        row3.addWidget(self.thumbnail_chk)
        row3.addWidget(self.tray_chk)
        row3.addStretch()
        options_layout.addLayout(row3)

        main_layout.addWidget(options_frame)

        # Botones de acción
        action_layout = QHBoxLayout()
        action_layout.setSpacing(6)
        self.download_btn = AnimatedButton(
            "Descargar",
            base_color="#2563eb",
            hover_color="#3b82f6",
            border_color="#60a5fa",
            enable_shimmer=True,
            enable_shadow=True,
        )
        self.download_btn.setFixedHeight(36)
        self.download_btn.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
        self.download_btn.clicked.connect(self.start_or_enqueue_download)

        self.queue_btn = AnimatedButton("+ Cola", "#1e293b", "#283548", "#3b82f6")
        self.queue_btn.setFixedSize(68, 36)
        self.queue_btn.clicked.connect(self.enqueue_only)

        self.cancel_btn = AnimatedButton(
            "Cancelar",
            base_color="#7f1d1d",
            hover_color="#991b1b",
            border_color="#dc2626",
        )
        self.cancel_btn.setFixedSize(78, 36)
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_all_downloads)

        action_layout.addWidget(self.download_btn, stretch=1)
        action_layout.addWidget(self.queue_btn)
        action_layout.addWidget(self.cancel_btn)
        main_layout.addLayout(action_layout)

        # Progreso
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(15)
        self.progress_bar.setTextVisible(True)
        main_layout.addWidget(self.progress_bar)

        self.status_label = QLabel()
        self.status_label.setObjectName("MutedLabel")
        main_layout.addWidget(self.status_label)

        # Pestañas inferiores
        self.tabs = QTabWidget()

        # 1. Cola
        queue_tab = QWidget()
        queue_layout = QVBoxLayout(queue_tab)
        queue_layout.setContentsMargins(2, 2, 2, 2)
        queue_layout.setSpacing(4)
        self.queue_list = QListWidget()
        self.queue_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.queue_list.customContextMenuRequested.connect(self._show_queue_context_menu)

        queue_btn_row = QHBoxLayout()
        queue_btn_row.setSpacing(6)
        self.start_queue_btn = AnimatedButton("Iniciar cola", "#0284c7", "#0ea5e9", "#38bdf8")
        self.start_queue_btn.setFixedHeight(24)
        self.start_queue_btn.clicked.connect(self._resume_and_process_queue)
        self.retry_failed_btn = AnimatedButton("Reintentar (0)", "#7c2d12", "#9a3412", "#ea580c")
        self.retry_failed_btn.setFixedHeight(24)
        self.retry_failed_btn.setEnabled(False)
        self.retry_failed_btn.clicked.connect(self._retry_failed_tasks)
        self.clear_queue_btn = AnimatedButton("Limpiar cola", "#232936", "#2f3749", "#353e52")
        self.clear_queue_btn.setFixedHeight(24)
        self.clear_queue_btn.clicked.connect(self.clear_queue)
        queue_btn_row.addWidget(self.start_queue_btn, stretch=1)
        queue_btn_row.addWidget(self.retry_failed_btn)
        queue_btn_row.addWidget(self.clear_queue_btn, stretch=1)

        queue_layout.addWidget(self.queue_list)
        queue_layout.addLayout(queue_btn_row)

        # 2. Actividad
        log_tab = QWidget()
        log_layout = QVBoxLayout(log_tab)
        log_layout.setContentsMargins(2, 2, 2, 2)
        log_layout.setSpacing(4)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.document().setMaximumBlockCount(1000)

        log_btn_row = QHBoxLayout()
        log_btn_row.setSpacing(6)
        self.clear_log_btn = AnimatedButton("Limpiar log", "#232936", "#2f3749", "#353e52")
        self.clear_log_btn.setFixedHeight(24)
        self.clear_log_btn.clicked.connect(self.log_box.clear)
        self.export_log_btn = AnimatedButton("Exportar log", "#232936", "#2f3749", "#353e52")
        self.export_log_btn.setFixedHeight(24)
        self.export_log_btn.clicked.connect(self._export_log)
        log_btn_row.addStretch()
        log_btn_row.addWidget(self.clear_log_btn)
        log_btn_row.addWidget(self.export_log_btn)
        log_layout.addWidget(self.log_box)
        log_layout.addLayout(log_btn_row)

        # 3. Completados
        history_tab = QWidget()
        hist_layout = QVBoxLayout(history_tab)
        hist_layout.setContentsMargins(2, 2, 2, 2)
        hist_layout.setSpacing(4)
        hist_top = QHBoxLayout()
        self.history_search = QLineEdit()
        self.history_search.textChanged.connect(self._filter_history)
        self.copy_url_btn = AnimatedButton("Copiar URL", "#232936", "#2f3749", "#353e52")
        self.copy_url_btn.setFixedSize(78, 24)
        self.copy_url_btn.clicked.connect(self._copy_selected_history_url)
        self.export_csv_btn = AnimatedButton("CSV", "#232936", "#2f3749", "#353e52")
        self.export_csv_btn.setFixedSize(46, 24)
        self.export_csv_btn.clicked.connect(self._export_history_csv)
        self.clear_history_btn = AnimatedButton("Limpiar", "#232936", "#2f3749", "#353e52")
        self.clear_history_btn.setFixedSize(62, 24)
        self.clear_history_btn.clicked.connect(self._clear_history)
        self.stats_label = QLabel("0")
        self.stats_label.setObjectName("MutedLabel")
        hist_top.addWidget(self.history_search, stretch=1)
        hist_top.addWidget(self.copy_url_btn)
        hist_top.addWidget(self.export_csv_btn)
        hist_top.addWidget(self.clear_history_btn)
        hist_top.addWidget(self.stats_label)

        self.history_list = QListWidget()
        self.history_list.itemDoubleClicked.connect(self._open_history_item)
        self.history_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.history_list.customContextMenuRequested.connect(self._show_history_context_menu)
        hist_layout.addLayout(hist_top)
        hist_layout.addWidget(self.history_list)

        # 4. Conversor local FFmpeg
        conv_tab = QWidget()
        conv_layout = QVBoxLayout(conv_tab)
        conv_layout.setContentsMargins(6, 6, 6, 6)
        conv_layout.setSpacing(6)
        c_row1 = QHBoxLayout()
        self.conv_input = QLineEdit()
        self.conv_browse_btn = AnimatedButton("...", "#232936", "#2f3749", "#353e52")
        self.conv_browse_btn.setFixedSize(34, 26)
        self.conv_browse_btn.clicked.connect(self._choose_convert_file)
        c_row1.addWidget(self.conv_input, stretch=1)
        c_row1.addWidget(self.conv_browse_btn)

        c_row2 = QHBoxLayout()
        self.conv_preset_combo = QComboBox()
        self.conv_btn = AnimatedButton("Convertir", "#0284c7", "#0ea5e9", "#38bdf8")
        self.conv_btn.setFixedSize(84, 28)
        self.conv_btn.clicked.connect(self._start_convert)
        self.conv_cancel_btn = AnimatedButton("Cancelar", "#7f1d1d", "#991b1b", "#dc2626")
        self.conv_cancel_btn.setFixedSize(74, 28)
        self.conv_cancel_btn.setEnabled(False)
        self.conv_cancel_btn.clicked.connect(self._cancel_convert)
        c_row2.addWidget(self.conv_preset_combo, stretch=1)
        c_row2.addWidget(self.conv_btn)
        c_row2.addWidget(self.conv_cancel_btn)

        c_row3 = QHBoxLayout()
        c_row3.setSpacing(6)
        self.conv_open_file_btn = AnimatedButton("Abrir archivo", "#232936", "#2f3749", "#353e52")
        self.conv_open_file_btn.setFixedHeight(26)
        self.conv_open_file_btn.setEnabled(False)
        self.conv_open_file_btn.clicked.connect(self._open_last_converted_file)
        self.conv_open_folder_btn = AnimatedButton("Abrir carpeta", "#232936", "#2f3749", "#353e52")
        self.conv_open_folder_btn.setFixedHeight(26)
        self.conv_open_folder_btn.setEnabled(False)
        self.conv_open_folder_btn.clicked.connect(self._open_last_converted_folder)
        c_row3.addStretch()
        c_row3.addWidget(self.conv_open_file_btn)
        c_row3.addWidget(self.conv_open_folder_btn)

        conv_layout.addLayout(c_row1)
        conv_layout.addLayout(c_row2)
        conv_layout.addLayout(c_row3)
        conv_layout.addStretch()

        # 5. Ajustes
        settings_scroll = QScrollArea()
        settings_scroll.setWidgetResizable(True)
        settings_scroll.setFrameShape(QFrame.Shape.NoFrame)

        settings_tab = QWidget()
        settings_layout = QVBoxLayout(settings_tab)
        settings_layout.setContentsMargins(6, 6, 6, 6)
        settings_layout.setSpacing(5)

        s_row1 = QHBoxLayout()
        self.lbl_name = QLabel()
        self.template_combo = QComboBox()
        self.template_combo.setEditable(True)
        for label, tmpl in FILENAME_TEMPLATES:
            self.template_combo.addItem(label, tmpl)
        s_row1.addWidget(self.lbl_name)
        s_row1.addWidget(self.template_combo, stretch=1)
        settings_layout.addLayout(s_row1)

        s_row2 = QHBoxLayout()
        self.lbl_limit = QLabel()
        self.ratelimit_combo = QComboBox()
        for label, val in SPEED_LIMITS:
            self.ratelimit_combo.addItem(label, val)
        self.lbl_parallel = QLabel()
        self.concurrent_combo = QComboBox()
        self.concurrent_combo.addItem("1", 1)
        self.concurrent_combo.addItem("2", 2)
        self.concurrent_combo.addItem("3", 3)
        s_row2.addWidget(self.lbl_limit)
        s_row2.addWidget(self.ratelimit_combo, stretch=1)
        s_row2.addWidget(self.lbl_parallel)
        s_row2.addWidget(self.concurrent_combo)
        settings_layout.addLayout(s_row2)

        s_row_codecs = QHBoxLayout()
        self.lbl_vcodec = QLabel()
        self.vcodec_combo = QComboBox()
        for label, val in VIDEO_CODECS:
            self.vcodec_combo.addItem(label, val)
        self.lbl_alang = QLabel()
        self.alang_combo = QComboBox()
        for label, val in AUDIO_LANGS:
            self.alang_combo.addItem(label, val)
        s_row_codecs.addWidget(self.lbl_vcodec)
        s_row_codecs.addWidget(self.vcodec_combo, stretch=1)
        s_row_codecs.addWidget(self.lbl_alang)
        s_row_codecs.addWidget(self.alang_combo, stretch=1)
        settings_layout.addLayout(s_row_codecs)

        s_row3 = QHBoxLayout()
        self.lbl_sub_lang = QLabel()
        self.sub_lang_combo = QComboBox()
        for label, langs in SUBTITLE_LANGS:
            self.sub_lang_combo.addItem(label, langs)
        self.lbl_finish = QLabel()
        self.finish_action_combo = QComboBox()
        self.finish_action_combo.addItem("", "none")
        self.finish_action_combo.addItem("", "close")
        self.finish_action_combo.addItem("", "shutdown")
        s_row3.addWidget(self.lbl_sub_lang)
        s_row3.addWidget(self.sub_lang_combo, stretch=1)
        s_row3.addWidget(self.lbl_finish)
        s_row3.addWidget(self.finish_action_combo, stretch=1)
        settings_layout.addLayout(s_row3)

        s_row_net = QHBoxLayout()
        self.lbl_browser = QLabel()
        self.browser_combo = QComboBox()
        for label, val in BROWSER_COOKIES:
            self.browser_combo.addItem(label, val)
        self.lbl_retries = QLabel()
        self.retries_combo = QComboBox()
        for r in RETRIES_OPTIONS:
            self.retries_combo.addItem(str(r), r)
        s_row_net.addWidget(self.lbl_browser)
        s_row_net.addWidget(self.browser_combo, stretch=1)
        s_row_net.addWidget(self.lbl_retries)
        s_row_net.addWidget(self.retries_combo)
        settings_layout.addLayout(s_row_net)

        s_row_proxy = QHBoxLayout()
        self.lbl_proxy = QLabel()
        self.proxy_input = QLineEdit()
        s_row_proxy.addWidget(self.lbl_proxy)
        s_row_proxy.addWidget(self.proxy_input, stretch=1)
        settings_layout.addLayout(s_row_proxy)

        s_row4 = QHBoxLayout()
        self.subfolders_chk = QCheckBox()
        self.metadata_chk = QCheckBox()
        s_row4.addWidget(self.subfolders_chk)
        s_row4.addWidget(self.metadata_chk)
        settings_layout.addLayout(s_row4)

        s_row5 = QHBoxLayout()
        self.sponsorblock_chk = QCheckBox()
        self.autoclipboard_chk = QCheckBox()
        s_row5.addWidget(self.sponsorblock_chk)
        s_row5.addWidget(self.autoclipboard_chk)
        settings_layout.addLayout(s_row5)

        s_row5b = QHBoxLayout()
        self.auto_analyze_chk = QCheckBox()
        self.clean_titles_chk = QCheckBox()
        s_row5b.addWidget(self.auto_analyze_chk)
        s_row5b.addWidget(self.clean_titles_chk)
        settings_layout.addLayout(s_row5b)

        s_row6 = QHBoxLayout()
        self.avoid_dups_chk = QCheckBox()
        self.split_chapters_chk = QCheckBox()
        s_row6.addWidget(self.avoid_dups_chk)
        s_row6.addWidget(self.split_chapters_chk)
        settings_layout.addLayout(s_row6)
        settings_layout.addStretch()

        settings_scroll.setWidget(settings_tab)

        self.tabs.addTab(queue_tab, "Cola (0)")
        self.tabs.addTab(log_tab, "Actividad")
        self.tabs.addTab(history_tab, "Completados")
        self.tabs.addTab(conv_tab, "Conversor")
        self.tabs.addTab(settings_scroll, "Ajustes")
        main_layout.addWidget(self.tabs, stretch=1)

    def _schedule_save_config(self):
        self._save_timer.start()

    def _connect_settings_autosave(self):
        for combo in (
            self.template_combo,
            self.ratelimit_combo,
            self.concurrent_combo,
            self.vcodec_combo,
            self.alang_combo,
            self.sub_lang_combo,
            self.browser_combo,
            self.retries_combo,
            self.finish_action_combo,
        ):
            combo.currentIndexChanged.connect(self._schedule_save_config)
        self.template_combo.editTextChanged.connect(self._schedule_save_config)
        self.proxy_input.textChanged.connect(self._schedule_save_config)
        for chk in (
            self.subfolders_chk,
            self.metadata_chk,
            self.sponsorblock_chk,
            self.autoclipboard_chk,
            self.auto_analyze_chk,
            self.avoid_dups_chk,
            self.split_chapters_chk,
            self.clean_titles_chk,
        ):
            chk.toggled.connect(self._schedule_save_config)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self.start_or_enqueue_download)
        QShortcut(QKeySequence("Ctrl+Enter"), self).activated.connect(self.start_or_enqueue_download)
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.cancel_all_downloads)
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self.url_input.setFocus)

    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self.app_icon, self)
        tray_menu = QMenu()
        self.tray_show_action = QAction("Mostrar", self)
        self.tray_show_action.triggered.connect(self.show_and_raise)
        self.tray_quit_action = QAction("Salir", self)
        self.tray_quit_action.triggered.connect(self._force_quit)
        tray_menu.addAction(self.tray_show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(self.tray_quit_action)
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._on_tray_activated)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray_icon.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_and_raise()

    def show_and_raise(self):
        self.showNormal()
        self.activateWindow()
        self.raise_()

    def _set_progress_indeterminate(self, active: bool):
        if active:
            self.progress_bar.setRange(0, 0)
        else:
            self.progress_bar.setRange(0, 100)

    def _retire_worker(self, worker: Optional[QThread], timeout_ms: int = 3000):
        if worker is None:
            return
        try:
            if not worker.isRunning():
                return
            if hasattr(worker, "cancel"):
                worker.cancel()
            if not worker.wait(timeout_ms):
                worker.blockSignals(True)
                self._orphaned_workers.append(worker)
        except RuntimeError:
            pass

    def _shutdown_workers(self):
        self._retire_worker(self.info_worker, 2000)
        self._retire_worker(self.search_worker, 2000)
        self._retire_worker(self.update_worker, 2000)
        for worker in list(self.active_workers):
            self._retire_worker(worker, 3000)
        self._retire_worker(self.convert_worker, 3000)
        for tw in list(_RUNNING_THUMB_WORKERS):
            self._retire_worker(tw, 1500)

    def _force_quit(self):
        self._save_config()
        self._save_queue()
        self._shutdown_workers()
        QApplication.quit()

    def closeEvent(self, event):
        self._save_config()
        self._save_queue()
        if (
            self.tray_chk.isChecked()
            and QSystemTrayIcon.isSystemTrayAvailable()
            and self.tray_icon.isVisible()
        ):
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "Video Downloader",
                TRANSLATIONS[self.lang]["tray_bg"],
                QSystemTrayIcon.MessageIcon.Information,
                2000,
            )
        else:
            self._shutdown_workers()
            super().closeEvent(event)

    def show_about_dialog(self):
        dlg = AboutDialog(self.app_icon, self.lang, self)
        dlg.exec()

    def toggle_language(self):
        self.lang = "en" if self.lang == "es" else "es"
        self._apply_language()
        self._save_config()

    def _apply_language(self):
        t = TRANSLATIONS[self.lang]
        self.setWindowTitle(t["app_title"])
        self.title_label.setText(t["app_title"])
        self.lang_btn.setText(self.lang.upper())
        self.about_btn.setToolTip(t["about_tip"])
        self.url_input.setPlaceholderText(t["url_ph"])
        self.paste_btn.setText(t["paste"])
        self.analyze_btn.setText(t["analyze"])
        if self.thumb_label.pixmap() is None or self.thumb_label.pixmap().isNull():
            self.thumb_label.setText(t["no_preview"])
        if not self.analyzed_formats and not self.playlist_entries and not self._analyzed_url:
            self.video_title_label.setText(t["ready_title"])
            self.video_meta_label.setText(t["meta_default"])

        self.preset_lbl.setText(t["preset_lbl"])
        self.preset_1080_btn.setText(t["preset_1080"])
        self.preset_mp3_btn.setText(t["preset_mp3"])
        self.preset_best_btn.setText(t["preset_best"])
        self.preset_subs_btn.setText(t["preset_subs"])

        self.mode_lbl.setText(t["mode_lbl"])
        self.mode_combo.setItemText(0, t["mode_video_audio"])
        self.mode_combo.setItemText(1, t["mode_audio"])
        self.mode_combo.setItemText(2, t["mode_video"])
        self.mode_combo.setItemText(3, t["mode_exact"])
        self.mode_combo.setItemText(4, t["mode_subs"])

        self.open_folder_btn.setText(t["open"])
        self._update_disk_space_label()
        self.clip_lbl.setText(t["clip_lbl"])
        self.start_time_input.setPlaceholderText(t["start_ph"])
        self.end_time_input.setPlaceholderText(t["end_ph"])
        self.clear_clip_btn.setToolTip(t["clear_clip_tip"])
        self.cookies_btn.setText("Cookies ✓" if self.cookies_path else t["cookies"])
        self.playlist_chk.setText(t["playlist"])
        self.pick_playlist_btn.setText(t["pick_playlist"])
        self.chapters_btn.setText(t["chapters"])
        self.subtitles_chk.setText(t["subtitles"])
        self.thumbnail_chk.setText(t["thumbnail"])
        self.tray_chk.setText(t["tray"])

        self.download_btn.setText(t["download"])
        self.queue_btn.setText(t["add_queue"])
        self.cancel_btn.setText(t["cancel"])
        if not self.active_workers and (self.convert_worker is None or not self.convert_worker.isRunning()):
            self.status_label.setText(t["ready"])

        total_q = len(self.active_workers) + len(self.download_queue)
        self.tabs.setTabText(0, f"{t['tab_queue']} ({total_q})")
        self.tabs.setTabText(1, t["tab_log"])
        self.tabs.setTabText(2, t["tab_history"])
        self.tabs.setTabText(3, t["tab_converter"])
        self.tabs.setTabText(4, t["tab_settings"])

        self.start_queue_btn.setText(t["start_queue"])
        self.retry_failed_btn.setText(t["retry_failed"].format(n=len(self.failed_tasks)))
        self.clear_queue_btn.setText(t["clear_queue"])
        self.clear_log_btn.setText(t["clear_log"])
        self.export_log_btn.setText(t["export_log"])
        self.history_search.setPlaceholderText(t["search_ph"])
        self.copy_url_btn.setText(t["copy_url"])
        self.export_csv_btn.setText(t["export_csv"])
        self.clear_history_btn.setText(t["clear_history"])
        self.conv_input.setPlaceholderText(t["conv_file_ph"])
        self.conv_btn.setText(t["conv_btn"])
        self.conv_cancel_btn.setText(t["conv_cancel"])
        self.conv_open_file_btn.setText(t["conv_open_file"])
        self.conv_open_folder_btn.setText(t["conv_open_folder"])

        current_preset = self.conv_preset_combo.currentData()
        self.conv_preset_combo.clear()
        for label, key in t["conv_presets"]:
            self.conv_preset_combo.addItem(label, key)
        if current_preset:
            idx_p = self.conv_preset_combo.findData(current_preset)
            if idx_p >= 0:
                self.conv_preset_combo.setCurrentIndex(idx_p)

        self.lbl_name.setText(t["lbl_name"])
        self.lbl_limit.setText(t["lbl_limit"])
        self.lbl_parallel.setText(t["lbl_parallel"])
        self.lbl_vcodec.setText(t["lbl_vcodec"])
        self.lbl_alang.setText(t["lbl_alang"])
        self.lbl_sub_lang.setText(t["lbl_sub_lang"])
        self.lbl_browser.setText(t["lbl_browser"])
        self.lbl_retries.setText(t["lbl_retries"])
        self.lbl_proxy.setText(t["lbl_proxy"])
        self.proxy_input.setPlaceholderText(t["proxy_ph"])
        self.lbl_finish.setText(t["lbl_finish"])
        self.finish_action_combo.setItemText(0, t["finish_none"])
        self.finish_action_combo.setItemText(1, t["finish_close"])
        self.finish_action_combo.setItemText(2, t["finish_shutdown"])
        self.subfolders_chk.setText(t["subfolders"])
        self.metadata_chk.setText(t["metadata"])
        self.sponsorblock_chk.setText(t["sponsorblock"])
        self.autoclipboard_chk.setText(t["autoclipboard"])
        self.auto_analyze_chk.setText(t["auto_analyze"])
        self.clean_titles_chk.setText(t["clean_titles"])
        self.avoid_dups_chk.setText(t["avoid_dups"])
        self.split_chapters_chk.setText(t["split_chapters"])

        self.tray_show_action.setText(t["tray_show"])
        self.tray_quit_action.setText(t["tray_quit"])
        if self.mode_combo.currentData() == "exact_format":
            selected_fmt = self.quality_combo.currentData()
            self._populate_exact_formats()
            if selected_fmt is not None:
                idx_fmt = self.quality_combo.findData(selected_fmt)
                if idx_fmt >= 0:
                    self.quality_combo.setCurrentIndex(idx_fmt)
        self._refresh_queue_ui()

    def _apply_quick_preset(self, preset: str):
        if preset == "1080p":
            self._set_mode_format_quality("video_audio", "mp4", 1080)
        elif preset == "mp3":
            self._set_mode_format_quality("audio_only", "mp3", "320")
        elif preset == "best":
            self._set_mode_format_quality("video_audio", "mp4", None)
        elif preset == "subs":
            self._set_mode_format_quality("subtitles_only", "txt", None)

    def _set_mode_format_quality(self, mode: str, fmt_data: Any, qual_data: Any):
        idx_mode = self.mode_combo.findData(mode)
        if idx_mode >= 0:
            if self.mode_combo.currentIndex() != idx_mode:
                self.mode_combo.setCurrentIndex(idx_mode)
            else:
                self._on_mode_changed()
        if fmt_data is not None:
            idx_fmt = self.format_combo.findData(fmt_data)
            if idx_fmt >= 0:
                self.format_combo.setCurrentIndex(idx_fmt)
        idx_qual = self.quality_combo.findData(qual_data)
        if idx_qual >= 0:
            self.quality_combo.setCurrentIndex(idx_qual)

    def _clear_clip_times(self):
        self.start_time_input.clear()
        self.end_time_input.clear()

    def _update_disk_space_label(self):
        path_str = self.path_input.text().strip() or self.default_dir
        target = Path(path_str)
        while not target.exists() and target.parent != target:
            target = target.parent
        try:
            usage = shutil.disk_usage(str(target))
            free_str = format_bytes(usage.free)
            self.disk_space_label.setText(
                TRANSLATIONS[self.lang]["free_space"].format(space=free_str)
            )
        except Exception:
            self.disk_space_label.setText("")

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        mime = event.mimeData()
        added = 0
        if mime.hasUrls():
            for qurl in mime.urls():
                if qurl.isLocalFile():
                    path = Path(qurl.toLocalFile())
                    if path.suffix.lower() == ".txt" and path.is_file():
                        try:
                            txt_lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
                        except OSError:
                            txt_lines = []
                        for line in txt_lines:
                            line = line.strip()
                            if is_valid_url(line):
                                task = self._build_task_for_url(line, show_warning=False)
                                if task and not self._is_task_duplicate(task):
                                    self.download_queue.append(task)
                                    added += 1
                    elif path.is_file():
                        self.conv_input.setText(str(path))
                        self.tabs.setCurrentIndex(3)
                else:
                    url_str = qurl.toString().strip()
                    if is_valid_url(url_str):
                        if added == 0 and not self.url_input.text().strip():
                            self.url_input.setText(url_str)
                        else:
                            task = self._build_task_for_url(url_str, show_warning=False)
                            if task and not self._is_task_duplicate(task):
                                self.download_queue.append(task)
                                added += 1
        elif mime.hasText():
            for line in mime.text().splitlines():
                line = line.strip()
                if is_valid_url(line):
                    if added == 0 and not self.url_input.text().strip():
                        self.url_input.setText(line)
                    else:
                        task = self._build_task_for_url(line, show_warning=False)
                        if task and not self._is_task_duplicate(task):
                            self.download_queue.append(task)
                            added += 1

        if added > 0:
            self._refresh_queue_ui()
            self._save_queue()
            self._append_log(f"Drag & Drop: +{added}")

    def _on_clipboard_changed(self):
        if not self.autoclipboard_chk.isChecked():
            return
        text = (QApplication.clipboard().text() or "").strip()
        if is_valid_url(text) and text != self._last_clipboard_url:
            self._last_clipboard_url = text
            if text == self.url_input.text().strip():
                return
            self.url_input.setText(text)
            self._append_log("URL <- Clipboard")
            if self.auto_analyze_chk.isChecked():
                self.analyze_url()

    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_styles()
        self._save_config()

    def _apply_styles(self):
        if self.dark_mode:
            self.theme_btn.setText("☀")
            bg_main, text_main, muted = "#11141b", "#e6e8ec", "#94a3b8"
            card_bg, card_border = "#191e28", "#262d3d"
            input_bg, input_border, input_text = "#0f1218", "#2a3244", "#e2e8f0"
            tab_bg = "#151922"
            btn_base, btn_hover, btn_border = "#232936", "#2f3749", "#353e52"
        else:
            self.theme_btn.setText("🌙")
            bg_main, text_main, muted = "#f3f4f6", "#111827", "#4b5563"
            card_bg, card_border = "#ffffff", "#d1d5db"
            input_bg, input_border, input_text = "#f9fafb", "#cbd5e1", "#111827"
            tab_bg = "#e5e7eb"
            btn_base, btn_hover, btn_border = "#475569", "#334155", "#64748b"

        for b in (
            self.paste_btn,
            self.browse_btn,
            self.open_folder_btn,
            self.clear_clip_btn,
            self.cookies_btn,
            self.pick_playlist_btn,
            self.chapters_btn,
            self.clear_queue_btn,
            self.clear_log_btn,
            self.export_log_btn,
            self.copy_url_btn,
            self.export_csv_btn,
            self.clear_history_btn,
            self.conv_browse_btn,
            self.conv_open_file_btn,
            self.conv_open_folder_btn,
            self.lang_btn,
            self.theme_btn,
            self.update_ytdlp_btn,
            self.about_btn,
            self.preset_1080_btn,
            self.preset_mp3_btn,
            self.preset_best_btn,
            self.preset_subs_btn,
        ):
            b.set_palette_colors(btn_base, btn_hover, btn_border)

        self.setStyleSheet(
            f"""
            QMainWindow, QWidget {{
                background-color: {bg_main};
                color: {text_main};
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 12px;
            }}
            #TitleLabel {{
                color: {text_main};
            }}
            #MutedLabel {{
                color: {muted};
                font-size: 11px;
            }}
            #CardFrame {{
                background-color: {card_bg};
                border: 1px solid {card_border};
                border-radius: 10px;
            }}
            #ThumbLabel {{
                background-color: {input_bg};
                border: 1px solid {card_border};
                border-radius: 6px;
                color: {muted};
                font-size: 11px;
            }}
            QLineEdit, QComboBox, QTextEdit, QListWidget {{
                background-color: {input_bg};
                border: 1px solid {input_border};
                border-radius: 6px;
                padding: 3px 8px;
                color: {input_text};
            }}
            QLineEdit:focus, QComboBox:focus {{
                border: 1px solid #3b82f6;
            }}
            QCheckBox {{
                spacing: 4px;
                color: {text_main};
                font-size: 11px;
            }}
            QProgressBar {{
                background-color: {input_bg};
                border: 1px solid {card_border};
                border-radius: 7px;
                text-align: center;
                font-size: 10px;
                color: {text_main};
            }}
            QProgressBar::chunk {{
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2563eb, stop:1 #0ea5e9
                );
                border-radius: 6px;
            }}
            QTabWidget::pane {{
                border: 1px solid {card_border};
                border-radius: 8px;
                background-color: {card_bg};
                padding: 4px;
            }}
            QTabBar::tab {{
                background-color: {tab_bg};
                color: {muted};
                padding: 4px 8px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                margin-right: 3px;
                font-size: 10.5px;
            }}
            QTabBar::tab:selected {{
                background-color: {card_bg};
                color: {text_main};
                font-weight: 600;
            }}
            """
        )

    def _load_config(self):
        mode_key = "video_audio"
        fmt_data = None
        qual_data = None

        if CONFIG_FILE.is_file():
            try:
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                self.lang = data.get("language", "es")
                self.dark_mode = bool(data.get("dark_mode", True))
                self.path_input.setText(data.get("output_dir") or self.default_dir)
                mode_key = data.get("mode_key", "video_audio")
                fmt_data = data.get("format_data")
                qual_data = data.get("quality_data")
                self.playlist_chk.setChecked(bool(data.get("allow_playlist", False)))
                self.subtitles_chk.setChecked(bool(data.get("embed_subtitles", False)))
                self.thumbnail_chk.setChecked(bool(data.get("save_thumbnail", False)))
                self.tray_chk.setChecked(bool(data.get("minimize_to_tray", False)))
                self.subfolders_chk.setChecked(bool(data.get("organize_subfolders", False)))
                self.metadata_chk.setChecked(bool(data.get("embed_metadata", True)))
                self.sponsorblock_chk.setChecked(bool(data.get("sponsorblock", False)))
                self.autoclipboard_chk.setChecked(bool(data.get("auto_clipboard", False)))
                self.auto_analyze_chk.setChecked(bool(data.get("auto_analyze", False)))
                self.avoid_dups_chk.setChecked(bool(data.get("avoid_duplicates", False)))
                self.split_chapters_chk.setChecked(bool(data.get("split_chapters", False)))
                self.clean_titles_chk.setChecked(bool(data.get("clean_titles", False)))
                self.proxy_input.setText(data.get("proxy", ""))

                saved_tmpl = data.get("filename_template")
                if saved_tmpl:
                    idx_tmpl = self.template_combo.findData(saved_tmpl)
                    if idx_tmpl >= 0:
                        self.template_combo.setCurrentIndex(idx_tmpl)
                    else:
                        self.template_combo.setEditText(saved_tmpl)

                idx_rate = self.ratelimit_combo.findData(data.get("ratelimit"))
                if idx_rate >= 0:
                    self.ratelimit_combo.setCurrentIndex(idx_rate)
                idx_conc = self.concurrent_combo.findData(data.get("max_concurrent", 1))
                if idx_conc >= 0:
                    self.concurrent_combo.setCurrentIndex(idx_conc)
                idx_vc = self.vcodec_combo.findData(data.get("video_codec", "auto"))
                if idx_vc >= 0:
                    self.vcodec_combo.setCurrentIndex(idx_vc)
                idx_al = self.alang_combo.findData(data.get("audio_lang"))
                if idx_al >= 0:
                    self.alang_combo.setCurrentIndex(idx_al)
                idx_sub = self.sub_lang_combo.findData(data.get("subtitle_langs", ["es", "en"]))
                if idx_sub >= 0:
                    self.sub_lang_combo.setCurrentIndex(idx_sub)
                idx_br = self.browser_combo.findData(data.get("browser_cookies"))
                if idx_br >= 0:
                    self.browser_combo.setCurrentIndex(idx_br)
                idx_ret = self.retries_combo.findData(data.get("retries", 5))
                if idx_ret >= 0:
                    self.retries_combo.setCurrentIndex(idx_ret)

                # Por seguridad, no persistir "shutdown" entre sesiones
                saved_finish = data.get("on_queue_finish", "none")
                if saved_finish == "shutdown":
                    saved_finish = "none"
                idx_fin = self.finish_action_combo.findData(saved_finish)
                if idx_fin >= 0:
                    self.finish_action_combo.setCurrentIndex(idx_fin)

                saved_cookies = data.get("cookies_path", "")
                self.cookies_path = saved_cookies if saved_cookies and Path(saved_cookies).is_file() else ""
                raw_hist = data.get("history")
                self.history_items = (
                    [h for h in raw_hist if isinstance(h, dict)][-200:]
                    if isinstance(raw_hist, list)
                    else []
                )
                self._refresh_history_ui()
            except Exception:
                pass

        idx_mode = self.mode_combo.findData(mode_key)
        if idx_mode >= 0:
            self.mode_combo.setCurrentIndex(idx_mode)
        self._on_mode_changed()

        if fmt_data is not None:
            idx_fmt = self.format_combo.findData(fmt_data)
            if idx_fmt >= 0:
                self.format_combo.setCurrentIndex(idx_fmt)
        if qual_data is not None:
            idx_qual = self.quality_combo.findData(qual_data)
            if idx_qual >= 0:
                self.quality_combo.setCurrentIndex(idx_qual)

    def _current_filename_template(self) -> str:
        idx = self.template_combo.currentIndex()
        if idx >= 0 and self.template_combo.currentText() == self.template_combo.itemText(idx):
            data = self.template_combo.itemData(idx)
            if data:
                return data
        custom = self.template_combo.currentText().strip()
        if not custom:
            return "%(title)s.%(ext)s"
        if "%(ext)s" not in custom:
            return f"{custom}.%(ext)s"
        return custom

    def _save_config(self):
        self._save_timer.stop()
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            finish_val = self.finish_action_combo.currentData()
            data = {
                "language": self.lang,
                "dark_mode": self.dark_mode,
                "output_dir": self.path_input.text().strip() or self.default_dir,
                "mode_key": self.mode_combo.currentData(),
                "format_data": self.format_combo.currentData(),
                "quality_data": self.quality_combo.currentData(),
                "allow_playlist": self.playlist_chk.isChecked(),
                "embed_subtitles": self.subtitles_chk.isChecked(),
                "save_thumbnail": self.thumbnail_chk.isChecked(),
                "minimize_to_tray": self.tray_chk.isChecked(),
                "organize_subfolders": self.subfolders_chk.isChecked(),
                "embed_metadata": self.metadata_chk.isChecked(),
                "sponsorblock": self.sponsorblock_chk.isChecked(),
                "auto_clipboard": self.autoclipboard_chk.isChecked(),
                "auto_analyze": self.auto_analyze_chk.isChecked(),
                "avoid_duplicates": self.avoid_dups_chk.isChecked(),
                "split_chapters": self.split_chapters_chk.isChecked(),
                "clean_titles": self.clean_titles_chk.isChecked(),
                "filename_template": self._current_filename_template(),
                "ratelimit": self.ratelimit_combo.currentData(),
                "max_concurrent": self.concurrent_combo.currentData(),
                "video_codec": self.vcodec_combo.currentData(),
                "audio_lang": self.alang_combo.currentData(),
                "subtitle_langs": self.sub_lang_combo.currentData(),
                "browser_cookies": self.browser_combo.currentData(),
                "retries": self.retries_combo.currentData(),
                "proxy": self.proxy_input.text().strip(),
                "on_queue_finish": "none" if finish_val == "shutdown" else finish_val,
                "cookies_path": self.cookies_path,
                "history": self.history_items[-200:],
            }
            CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _save_queue(self):
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            pending = [w.task.to_dict() for w in self.active_workers] + [
                t.to_dict() for t in self.download_queue
            ]
            QUEUE_FILE.write_text(
                json.dumps(pending, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception:
            pass

    def _load_queue(self):
        if QUEUE_FILE.is_file():
            try:
                loaded = json.loads(QUEUE_FILE.read_text(encoding="utf-8"))
                if isinstance(loaded, list):
                    self.download_queue = [
                        DownloadTask.from_dict(t)
                        for t in loaded
                        if isinstance(t, dict) and t.get("url")
                    ]
                    self._refresh_queue_ui()
            except Exception:
                pass

    def _check_ffmpeg_status(self):
        t = TRANSLATIONS[self.lang]
        if shutil.which("ffmpeg") is None:
            self.ffmpeg_badge.setText("FFmpeg ✗")
            self.ffmpeg_badge.set_palette_colors("#7c2d12", "#9a3412", "#ea580c")
            self._append_log(t["ffmpeg_not_found"])
            return False
        self.ffmpeg_badge.setText("FFmpeg ✓")
        self.ffmpeg_badge.set_palette_colors("#14532d", "#166534", "#22c55e")
        self._append_log(t["ffmpeg_ready"])
        return True

    def _on_ffmpeg_badge_clicked(self):
        t = TRANSLATIONS[self.lang]
        if self._check_ffmpeg_status():
            QMessageBox.information(self, "FFmpeg", t["ffmpeg_ok_msg"])
        else:
            QMessageBox.warning(self, "FFmpeg", t["ffmpeg_missing_msg"])

    def _on_mode_changed(self):
        mode = self.mode_combo.currentData()
        self.format_combo.clear()
        self.quality_combo.clear()

        if mode == "audio_only":
            self.format_combo.show()
            self.quality_combo.show()
            for label, val in AUDIO_CODECS:
                self.format_combo.addItem(label, val)
            for label, val in AUDIO_QUALITIES:
                self.quality_combo.addItem(label, val)
            self.subtitles_chk.setEnabled(False)
            self.subtitles_chk.setChecked(False)

        elif mode == "exact_format":
            self.format_combo.hide()
            self.quality_combo.show()
            self._populate_exact_formats()
            self.subtitles_chk.setEnabled(False)
            self.subtitles_chk.setChecked(False)

        elif mode == "subtitles_only":
            self.format_combo.show()
            self.quality_combo.hide()
            for label, val in SUBTITLE_FORMATS:
                self.format_combo.addItem(label, val)
            self.subtitles_chk.setEnabled(False)
            self.subtitles_chk.setChecked(False)

        else:
            self.format_combo.show()
            self.quality_combo.show()
            for label, val in VIDEO_CONTAINERS:
                self.format_combo.addItem(label, val)
            for label, val in VIDEO_RESOLUTIONS:
                self.quality_combo.addItem(label, val)
            self.subtitles_chk.setEnabled(mode == "video_audio")
            if mode != "video_audio":
                self.subtitles_chk.setChecked(False)

    def _populate_exact_formats(self):
        t = TRANSLATIONS[self.lang]
        self.quality_combo.clear()
        if not self.analyzed_formats:
            self.quality_combo.addItem(t["exact_analyze_first"], None)
            return

        for fmt in self.analyzed_formats:
            fmt_id = fmt.get("format_id", "")
            ext = fmt.get("ext", "?")
            res = fmt.get("resolution") or (f"{fmt.get('height')}p" if fmt.get("height") else "audio")
            fps = f" {fmt['fps']}fps" if fmt.get("fps") else ""
            vcodec = fmt.get("vcodec", "none")
            acodec = fmt.get("acodec", "none")
            is_video_only = vcodec != "none" and acodec == "none"
            if vcodec == "none":
                kind = "audio"
            elif is_video_only:
                kind = "v (+audio)" if shutil.which("ffmpeg") else t["exact_video_muted"]
            else:
                kind = "v+a"
            size = fmt.get("filesize") or fmt.get("filesize_approx")
            size_str = f" ({format_bytes(size)})" if size else ""
            self.quality_combo.addItem(
                f"[{fmt_id}] {ext.upper()} • {res}{fps} • {kind}{size_str}",
                {"id": fmt_id, "video_only": is_video_only},
            )

    def _append_log(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log_box.append(f"[{ts}] {text}")

    def _export_log(self):
        content = self.log_box.toPlainText()
        if not content.strip():
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            TRANSLATIONS[self.lang]["export_log"],
            str(Path.home() / "downloader_log.txt"),
            "Text Files (*.txt);;All Files (*)",
        )
        if file_path:
            try:
                Path(file_path).write_text(content, encoding="utf-8")
            except OSError as exc:
                QMessageBox.warning(self, TRANSLATIONS[self.lang]["export_log"], str(exc))

    def paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        if not clipboard:
            return
        raw = clipboard.text().strip()
        if not raw:
            return
        lines = [ln.strip() for ln in raw.splitlines() if is_valid_url(ln.strip())]
        if len(lines) > 1:
            added = 0
            start_idx = 0
            if not self.url_input.text().strip():
                self.url_input.setText(lines[0])
                start_idx = 1
            for url in lines[start_idx:]:
                task = self._build_task_for_url(url, show_warning=False)
                if task and not self._is_task_duplicate(task):
                    self.download_queue.append(task)
                    added += 1
            if added:
                self._refresh_queue_ui()
                self._save_queue()
                self._append_log(TRANSLATIONS[self.lang]["multi_paste_log"].format(count=added))
        else:
            single = lines[0] if len(lines) == 1 else raw
            self.url_input.setText(single)
            if self.auto_analyze_chk.isChecked() and is_valid_url(single):
                self.analyze_url()

    def choose_directory(self):
        selected = QFileDialog.getExistingDirectory(self, "Folder", self.path_input.text())
        if selected:
            self.path_input.setText(selected)
            self._save_config()

    def open_output_folder(self):
        t = TRANSLATIONS[self.lang]
        folder = Path(self.path_input.text().strip() or self.default_dir)
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            QMessageBox.warning(self, t["invalid_dir_title"], t["invalid_dir_msg"].format(err=exc))
            return
        open_path_in_os(folder)

    def toggle_cookies_file(self):
        if self.cookies_path:
            self.cookies_path = ""
            self.cookies_btn.setText("Cookies")
            self._append_log("Cookies OFF.")
            self._save_config()
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "cookies.txt", str(Path.home()), "Text Files (*.txt);;All Files (*)"
        )
        if file_path:
            self.cookies_path = file_path
            self.cookies_btn.setText("Cookies ✓")
            self._append_log(f"Cookies: {Path(file_path).name}")
            self._save_config()

    def _clear_worker_ref(self, attr_name: str, worker: QThread):
        if getattr(self, attr_name, None) is worker:
            setattr(self, attr_name, None)

    def update_ytdlp(self):
        if self.update_worker and self.update_worker.isRunning():
            return
        self.update_ytdlp_btn.setEnabled(False)
        self.update_ytdlp_btn.setText("...")
        worker = UpdateYtdlpWorker(self.lang)
        self.update_worker = worker
        worker.finished_update.connect(self._on_ytdlp_updated)
        worker.finished.connect(lambda w=worker: self._clear_worker_ref("update_worker", w))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_ytdlp_updated(self, ok: bool, msg: str):
        self.update_ytdlp_btn.setEnabled(True)
        self.update_ytdlp_btn.setText(f"↻ {yt_dlp.version.__version__}")
        self._append_log(msg)
        self.status_label.setText(msg)
        if not ok:
            QMessageBox.warning(self, "yt-dlp", msg)

    def _on_url_text_changed(self, text: str):
        if text.strip() != self._analyzed_url:
            t = TRANSLATIONS[self.lang]
            self.analyzed_estimated_bytes = 0
            self.analyzed_formats = []
            self.playlist_entries = []
            self.video_chapters = []
            self.pick_playlist_btn.setEnabled(False)
            self.chapters_btn.setEnabled(False)
            self.channel_avatar_label.clear()
            self.channel_avatar_label.hide()
            self.thumb_label.setPixmap(QPixmap())
            self.thumb_label.setText(t["no_preview"])
            self.video_title_label.setText(t["ready_title"])
            self.video_meta_label.setText(t["meta_default"])
            if self.mode_combo.currentData() == "exact_format":
                self._populate_exact_formats()

    def _start_youtube_search(self, query: str):
        if self.search_worker is not None and self.search_worker.isRunning():
            return
        t = TRANSLATIONS[self.lang]
        self.analyze_btn.setEnabled(False)
        self.status_label.setText(t["searching"])
        if not self.active_workers:
            self._set_progress_indeterminate(True)
        worker = SearchWorker(query, normalize_proxy(self.proxy_input.text()))
        self.search_worker = worker
        worker.results_ready.connect(self._on_search_results)
        worker.error_occurred.connect(self._on_info_error)
        worker.finished.connect(lambda w=worker: self._clear_worker_ref("search_worker", w))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_search_results(self, entries: list):
        t = TRANSLATIONS[self.lang]
        self.analyze_btn.setEnabled(True)
        if not self.active_workers:
            self._set_progress_indeterminate(False)
            self.progress_bar.setValue(0)
        if not entries:
            self.status_label.setText(t["search_empty"])
            QMessageBox.information(self, t["search_title"], t["search_empty"])
            return
        self.status_label.setText(t["ready"])
        valid_entries = [e for e in entries if e and resolve_entry_url(e, "youtube")]
        if not valid_entries:
            self.status_label.setText(t["search_empty"])
            QMessageBox.information(self, t["search_title"], t["search_empty"])
            return
        dlg = SearchResultsDialog(valid_entries, self.lang, normalize_proxy(self.proxy_input.text()), self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            if dlg.single_url:
                self.url_input.setText(dlg.single_url)
                self.analyze_url()
            elif dlg.checked_urls:
                added = 0
                for u in dlg.checked_urls:
                    task = self._build_task_for_url(u, show_warning=False)
                    if task and not self._is_task_duplicate(task):
                        self.download_queue.append(task)
                        added += 1
                if added:
                    self._refresh_queue_ui()
                    self._save_queue()
                    self._append_log(f"Search: +{added}")

    def analyze_url(self):
        t = TRANSLATIONS[self.lang]
        url = self.url_input.text().strip()
        if not url:
            return
        if not is_valid_url(url):
            if "://" in url or any(c in url for c in ("<", ">")):
                QMessageBox.warning(self, t["invalid_url_title"], t["invalid_url_msg"])
                return
            self._start_youtube_search(url)
            return
        if self.info_worker is not None and self.info_worker.isRunning():
            return
        self.analyze_btn.setEnabled(False)
        self.status_label.setText(t["analyzing"])
        if not self.active_workers:
            self._set_progress_indeterminate(True)
        worker = InfoWorker(
            url,
            self.cookies_path,
            self.browser_combo.currentData(),
            normalize_proxy(self.proxy_input.text()),
        )
        self.info_worker = worker
        worker.info_ready.connect(self._on_info_ready)
        worker.error_occurred.connect(self._on_info_error)
        worker.finished.connect(lambda w=worker: self._clear_worker_ref("info_worker", w))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_info_ready(self, info: dict, thumb_data: bytes, avatar_data: bytes):
        t = TRANSLATIONS[self.lang]
        self.analyze_btn.setEnabled(True)
        if not self.active_workers:
            self._set_progress_indeterminate(False)
            self.progress_bar.setValue(0)
        title = info.get("title") or t["unknown_title"]
        uploader = info.get("uploader") or info.get("channel") or "--"
        duration = format_duration(info.get("duration"))

        self.analyzed_formats = info.get("formats") or []
        est = info.get("filesize") or info.get("filesize_approx") or 0
        if not est and self.analyzed_formats:
            sizes = [f.get("filesize") or f.get("filesize_approx") or 0 for f in self.analyzed_formats]
            est = max(sizes) if sizes else 0
        self.analyzed_estimated_bytes = int(est or 0)
        self._analyzed_url = self.url_input.text().strip()
        if self.mode_combo.currentData() == "exact_format":
            self._populate_exact_formats()

        entries = list(info["entries"]) if info.get("entries") is not None else []
        self.playlist_entries = entries
        self.pick_playlist_btn.setEnabled(len(entries) > 0)

        self.video_chapters = info.get("chapters") or []
        self.chapters_btn.setEnabled(len(self.video_chapters) > 0)

        if entries:
            self.video_title_label.setText(f"[Playlist: {len(entries)}] {title}")
        else:
            self.video_title_label.setText(title)

        self.video_meta_label.setText(f"{uploader}  •  {duration}  •  {len(self.analyzed_formats)} fmt")

        pixmap = QPixmap()
        if thumb_data and pixmap.loadFromData(thumb_data) and not pixmap.isNull():
            scaled = pixmap.scaled(
                self.thumb_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.thumb_label.setPixmap(scaled)
        else:
            self.thumb_label.setPixmap(QPixmap())
            self.thumb_label.setText(t["no_preview"])

        avatar_pix = QPixmap()
        if avatar_data and avatar_pix.loadFromData(avatar_data) and not avatar_pix.isNull():
            self.channel_avatar_label.setPixmap(make_circular_pixmap(avatar_pix, 18))
            self.channel_avatar_label.show()
        else:
            self.channel_avatar_label.clear()
            self.channel_avatar_label.hide()

        self.status_label.setText(t["ready"])
        self._append_log(f"Info: {title}")

    def _on_info_error(self, error_msg: str):
        self.analyze_btn.setEnabled(True)
        if not self.active_workers:
            self._set_progress_indeterminate(False)
            self.progress_bar.setValue(0)
        self.status_label.setText("Error")
        self._append_log(f"Error: {error_msg}")
        QMessageBox.critical(self, "Error", error_msg)

    def open_playlist_picker(self):
        if not self.playlist_entries:
            return
        dlg = PlaylistSelectorDialog(self.playlist_entries, self.lang, self.url_input.text().strip(), self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            urls = dlg.selected_urls()
            added = 0
            for u in urls:
                if not is_valid_url(u):
                    continue
                task = self._build_task_for_url(u, show_warning=False)
                if task and not self._is_task_duplicate(task):
                    task.allow_playlist = False
                    self.download_queue.append(task)
                    added += 1
            self._refresh_queue_ui()
            self._save_queue()
            self._append_log(f"Playlist: +{added}")

    def open_chapter_picker(self):
        if not self.video_chapters:
            return
        dlg = ChapterSelectorDialog(self.video_chapters, self.lang, self)
        if dlg.exec() == QDialog.DialogCode.Accepted and dlg.selected_chapter:
            ch = dlg.selected_chapter
            start_val = ch.get("start_time")
            end_val = ch.get("end_time")
            self.start_time_input.setText(format_duration(start_val) if start_val is not None else "")
            self.end_time_input.setText(format_duration(end_val) if end_val is not None else "")

    def _build_task_for_url(self, url: str, show_warning: bool = True) -> Optional[DownloadTask]:
        t = TRANSLATIONS[self.lang]
        if not is_valid_url(url):
            if show_warning:
                QMessageBox.warning(self, t["invalid_url_title"], t["invalid_url_msg"])
            return None

        mode = self.mode_combo.currentData()
        if mode == "exact_format" and self.quality_combo.currentData() is None:
            if show_warning:
                QMessageBox.warning(self, t["exact_warn_title"], t["exact_warn_msg"])
            return None

        start_raw = self.start_time_input.text().strip()
        end_raw = self.end_time_input.text().strip()
        start_sec = parse_timestamp(start_raw)
        end_sec = parse_timestamp(end_raw)

        if (start_raw and start_sec is None) or (end_raw and end_sec is None):
            if show_warning:
                QMessageBox.warning(self, "Clip", t["clip_invalid_msg"])
            return None

        if start_sec is not None and end_sec is not None and start_sec >= end_sec:
            if show_warning:
                QMessageBox.warning(self, "Clip", t["clip_order_msg"])
            return None

        output_dir = self.path_input.text().strip() or self.default_dir
        try:
            Path(output_dir).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            if show_warning:
                QMessageBox.warning(self, t["invalid_dir_title"], t["invalid_dir_msg"].format(err=exc))
            return None

        return DownloadTask(
            url=url,
            output_dir=output_dir,
            mode=mode,
            container_or_codec=self.format_combo.currentData(),
            quality_value=self.quality_combo.currentData(),
            allow_playlist=self.playlist_chk.isChecked(),
            embed_subtitles=self.subtitles_chk.isChecked(),
            save_thumbnail=self.thumbnail_chk.isChecked(),
            cookies_path=self.cookies_path,
            browser_cookies=self.browser_combo.currentData(),
            start_sec=start_sec,
            end_sec=end_sec,
            filename_template=self._current_filename_template(),
            organize_subfolders=self.subfolders_chk.isChecked(),
            embed_metadata=self.metadata_chk.isChecked(),
            sponsorblock=self.sponsorblock_chk.isChecked(),
            ratelimit=self.ratelimit_combo.currentData(),
            subtitle_langs=self.sub_lang_combo.currentData() or ["es", "en"],
            video_codec=self.vcodec_combo.currentData() or "auto",
            audio_lang=self.alang_combo.currentData(),
            retries=self.retries_combo.currentData() or 5,
            proxy=normalize_proxy(self.proxy_input.text()),
            avoid_duplicates=self.avoid_dups_chk.isChecked(),
            split_chapters=self.split_chapters_chk.isChecked(),
            clean_titles=self.clean_titles_chk.isChecked(),
        )

    def _build_task_from_ui(self) -> Optional[DownloadTask]:
        url = self.url_input.text().strip()
        if not url:
            return None
        return self._build_task_for_url(url, show_warning=True)

    def _is_task_duplicate(self, task: DownloadTask) -> bool:
        for w in self.active_workers:
            if w.task.url == task.url and w.task.mode == task.mode:
                return True
        for q_task in self.download_queue:
            if q_task.url == task.url and q_task.mode == task.mode:
                return True
        return False

    def _check_disk_space_before_download(self) -> bool:
        if self.analyzed_estimated_bytes <= 0:
            return True
        path_str = self.path_input.text().strip() or self.default_dir
        target_dir = Path(path_str)
        while not target_dir.exists() and target_dir.parent != target_dir:
            target_dir = target_dir.parent
        try:
            free = shutil.disk_usage(str(target_dir)).free
            if self.analyzed_estimated_bytes > free:
                t = TRANSLATIONS[self.lang]
                ans = QMessageBox.question(
                    self,
                    t["low_space_title"],
                    t["low_space_msg"].format(
                        needed=format_bytes(self.analyzed_estimated_bytes),
                        free=format_bytes(free),
                    ),
                )
                return ans == QMessageBox.StandardButton.Yes
        except Exception:
            pass
        return True

    def enqueue_only(self):
        task = self._build_task_from_ui()
        if not task:
            return
        if self._is_task_duplicate(task):
            self.status_label.setText(TRANSLATIONS[self.lang]["dup_queue_msg"])
            return
        self.download_queue.append(task)
        self._refresh_queue_ui()
        self._save_queue()
        self._append_log(f"+ Cola: {task.url}")

    def start_or_enqueue_download(self):
        self._queue_paused = False
        url = self.url_input.text().strip()
        if not url:
            if self.download_queue:
                self._save_config()
                self._process_next_in_queue()
            return

        task = self._build_task_for_url(url, show_warning=True)
        if not task:
            return
        if self._is_task_duplicate(task):
            self.status_label.setText(TRANSLATIONS[self.lang]["dup_queue_msg"])
            return
        if not self._check_disk_space_before_download():
            return
        self._save_config()

        max_conc = self.concurrent_combo.currentData() or 1
        if len(self.active_workers) >= max_conc:
            self.download_queue.append(task)
            self._refresh_queue_ui()
            self._save_queue()
            return

        self._run_task(task)

    def _run_task(self, task: DownloadTask):
        self.cancel_btn.setEnabled(True)
        if not self.active_workers:
            self._set_progress_indeterminate(False)
            self.progress_bar.setValue(0)
            self.status_label.setText("...")

        worker = DownloadWorker(task, self.lang)
        worker.progress_updated.connect(self._on_progress_updated)
        worker.log_message.connect(self._append_log)
        worker.download_finished.connect(self._on_download_finished)
        worker.error_occurred.connect(self._on_download_error)
        worker.finished.connect(worker.deleteLater)
        self.active_workers.append(worker)
        self._worker_progress[worker] = 0.0
        self._worker_status[worker] = "0.0%"
        self._refresh_queue_ui()
        self._save_queue()
        worker.start()

    def _refresh_queue_ui(self):
        self.queue_list.setUpdatesEnabled(False)
        try:
            self.queue_list.clear()
            self._active_queue_items.clear()

            for worker in self.active_workers:
                status = self._worker_status.get(worker, "...")
                item = QListWidgetItem(f"▶ [{status}] [{worker.task.mode}] {worker.task.url}")
                item.setData(Qt.ItemDataRole.UserRole, ("active", worker))
                self.queue_list.addItem(item)
                self._active_queue_items[worker] = item

            t = TRANSLATIONS[self.lang]
            for idx, task in enumerate(self.download_queue, start=1):
                item = QListWidgetItem(f"{idx}. [{t['q_queued']}] [{task.mode}] {task.url}")
                item.setData(Qt.ItemDataRole.UserRole, ("queued", idx - 1))
                self.queue_list.addItem(item)
        finally:
            self.queue_list.setUpdatesEnabled(True)

        total_q = len(self.active_workers) + len(self.download_queue)
        self.tabs.setTabText(0, f"{t['tab_queue']} ({total_q})")

    def _show_queue_context_menu(self, pos):
        item = self.queue_list.itemAt(pos)
        if not item:
            return
        meta = item.data(Qt.ItemDataRole.UserRole)
        if not meta:
            return
        t = TRANSLATIONS[self.lang]
        menu = QMenu(self)

        if meta[0] == "active":
            worker = meta[1]
            cancel_one = QAction(t["q_cancel_one"], self)
            cancel_one.triggered.connect(worker.cancel)
            menu.addAction(cancel_one)
        elif meta[0] == "queued":
            idx = meta[1]
            up_act = QAction(t["q_move_up"], self)
            up_act.setEnabled(idx > 0)
            up_act.triggered.connect(lambda: self._move_queued_index(idx, -1))

            down_act = QAction(t["q_move_down"], self)
            down_act.setEnabled(idx < len(self.download_queue) - 1)
            down_act.triggered.connect(lambda: self._move_queued_index(idx, 1))

            remove_act = QAction(t["q_remove"], self)
            remove_act.triggered.connect(lambda: self._remove_queued_index(idx))

            menu.addAction(up_act)
            menu.addAction(down_act)
            menu.addSeparator()
            menu.addAction(remove_act)

        menu.exec(self.queue_list.mapToGlobal(pos))

    def _move_queued_index(self, idx: int, delta: int):
        new_idx = idx + delta
        if 0 <= idx < len(self.download_queue) and 0 <= new_idx < len(self.download_queue):
            self.download_queue[idx], self.download_queue[new_idx] = (
                self.download_queue[new_idx],
                self.download_queue[idx],
            )
            self._refresh_queue_ui()
            self._save_queue()

    def _remove_queued_index(self, idx: int):
        if 0 <= idx < len(self.download_queue):
            self.download_queue.pop(idx)
            self._refresh_queue_ui()
            self._save_queue()

    def _update_retry_button(self):
        n = len(self.failed_tasks)
        self.retry_failed_btn.setText(TRANSLATIONS[self.lang]["retry_failed"].format(n=n))
        self.retry_failed_btn.setEnabled(n > 0)

    def _retry_failed_tasks(self):
        if not self.failed_tasks:
            return
        for task in self.failed_tasks:
            if not self._is_task_duplicate(task):
                self.download_queue.append(task)
        self.failed_tasks.clear()
        self._update_retry_button()
        self._queue_paused = False
        self._refresh_queue_ui()
        self._save_queue()
        self._process_next_in_queue()

    def clear_queue(self):
        self.download_queue.clear()
        self._refresh_queue_ui()
        self._save_queue()

    def _resume_and_process_queue(self):
        self._queue_paused = False
        self._process_next_in_queue()

    def cancel_all_downloads(self):
        self._queue_paused = True
        for worker in self.active_workers:
            if worker.isRunning():
                worker.cancel()
        self.cancel_btn.setEnabled(False)

    def _on_progress_updated(self, worker: DownloadWorker, percent: float, detail: str):
        if percent < 0:
            self._worker_progress[worker] = 0.0
            short_status = detail.split("•")[0].strip() if "•" in detail else detail
            self._worker_status[worker] = short_status
            if len(self.active_workers) == 1:
                self._set_progress_indeterminate(True)
        else:
            self._worker_progress[worker] = percent
            short_status = detail.split("•")[0].strip() if "•" in detail else detail
            self._worker_status[worker] = short_status
            self._set_progress_indeterminate(False)
            if len(self.active_workers) > 1 and self._worker_progress:
                avg_percent = sum(self._worker_progress.values()) / len(self._worker_progress)
                self.progress_bar.setValue(int(avg_percent))
            else:
                self.progress_bar.setValue(int(percent))

        q_item = self._active_queue_items.get(worker)
        if q_item is not None:
            q_item.setText(f"▶ [{short_status}] [{worker.task.mode}] {worker.task.url}")

        prefix = f"[{len(self.active_workers)}] " if len(self.active_workers) > 1 else ""
        self.status_label.setText(prefix + detail)

    def _on_download_finished(self, worker: DownloadWorker, title: str, filepath: str, url: str):
        if worker in self.active_workers:
            self.active_workers.remove(worker)
        self._worker_progress.pop(worker, None)
        self._worker_status.pop(worker, None)
        self._active_queue_items.pop(worker, None)

        self._set_progress_indeterminate(False)
        if not self.active_workers:
            self.progress_bar.setValue(100)
        elif self._worker_progress:
            avg = sum(self._worker_progress.values()) / len(self._worker_progress)
            self.progress_bar.setValue(int(avg))
        self.status_label.setText(f"✓ {title}")
        self._append_log(f"✓ {title}")

        file_exists = bool(filepath and Path(filepath).is_file())
        if worker.task.avoid_duplicates and not file_exists:
            skip_msg = TRANSLATIONS[self.lang]["dl_skipped_archive"].format(title=title)
            self.status_label.setText(skip_msg)
            self._append_log(skip_msg)
            self._refresh_queue_ui()
            self._save_queue()
            self._process_next_in_queue(allow_finish_action=True)
            return

        size_bytes = 0
        if file_exists:
            try:
                size_bytes = Path(filepath).stat().st_size
            except Exception:
                size_bytes = 0

        self.history_items.append(
            {
                "title": title,
                "filepath": filepath,
                "url": url,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "size": size_bytes,
            }
        )
        self._refresh_history_ui()
        self._update_disk_space_label()
        self._save_config()
        self._save_queue()

        if QSystemTrayIcon.isSystemTrayAvailable() and self.tray_icon.isVisible():
            self.tray_icon.showMessage("Video Downloader", title, QSystemTrayIcon.MessageIcon.Information, 2500)

        self._refresh_queue_ui()
        self._process_next_in_queue(allow_finish_action=True)

    def _on_download_error(self, worker: DownloadWorker, error_msg: str):
        if worker in self.active_workers:
            self.active_workers.remove(worker)
        self._worker_progress.pop(worker, None)
        self._worker_status.pop(worker, None)
        self._active_queue_items.pop(worker, None)

        self._set_progress_indeterminate(False)
        if self.active_workers and self._worker_progress:
            avg = sum(self._worker_progress.values()) / len(self._worker_progress)
            self.progress_bar.setValue(int(avg))
        elif not self.active_workers:
            self.progress_bar.setValue(0)
        self.status_label.setText(error_msg)
        self._append_log(error_msg)
        cancelled_text = TRANSLATIONS[self.lang]["dl_cancelled"].lower()
        if cancelled_text not in error_msg.lower() and "cancelada" not in error_msg.lower():
            if not any(t.url == worker.task.url and t.mode == worker.task.mode for t in self.failed_tasks):
                self.failed_tasks.append(worker.task)
            self._update_retry_button()
            QMessageBox.critical(self, "Error", error_msg)

        self._refresh_queue_ui()
        self._save_queue()
        self._process_next_in_queue(allow_finish_action=False)

    def _process_next_in_queue(self, allow_finish_action: bool = False):
        max_conc = self.concurrent_combo.currentData() or 1
        while not self._queue_paused and self.download_queue and len(self.active_workers) < max_conc:
            next_task = self.download_queue.pop(0)
            self._refresh_queue_ui()
            self._save_queue()
            self._run_task(next_task)

        self.cancel_btn.setEnabled(bool(self.active_workers))
        if allow_finish_action and not self.active_workers and not self.download_queue:
            self._execute_finish_action()

    def _execute_finish_action(self):
        action = self.finish_action_combo.currentData()
        if action == "close":
            self._force_quit()
        elif action == "shutdown":
            dlg = ShutdownCountdownDialog(self.lang, seconds=15, parent=self)
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self._save_config()
                self._save_queue()
                if sys.platform.startswith("win"):
                    subprocess.Popen(["shutdown", "/s", "/t", "5"], **_subprocess_kwargs())
                elif sys.platform == "darwin":
                    subprocess.Popen(["osascript", "-e", 'tell app "System Events" to shut down'])
                else:
                    if shutil.which("systemctl"):
                        subprocess.Popen(["systemctl", "poweroff"])
                    else:
                        subprocess.Popen(["shutdown", "-h", "now"])

    def _refresh_history_ui(self):
        self._filter_history(self.history_search.text())
        total_bytes = sum(item.get("size") or 0 for item in self.history_items)
        self.stats_label.setText(f"{len(self.history_items)} • {format_bytes(total_bytes)}")

    def _filter_history(self, query: str):
        q = query.strip().lower()
        self.history_list.setUpdatesEnabled(False)
        try:
            self.history_list.clear()
            for item in reversed(self.history_items):
                title = item.get("title") or TRANSLATIONS[self.lang]["unknown_title"]
                if q and q not in title.lower():
                    continue
                size_val = item.get("size") or 0
                size_str = f" • {format_bytes(size_val)}" if size_val else ""
                date_str = f" ({item['date']})" if item.get("date") else ""
                lw_item = QListWidgetItem(f"✓ {title}{size_str}{date_str}")
                lw_item.setData(Qt.ItemDataRole.UserRole, item)
                self.history_list.addItem(lw_item)
        finally:
            self.history_list.setUpdatesEnabled(True)

    def _copy_selected_history_url(self):
        item = self.history_list.currentItem()
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        url = data.get("url", "")
        if url:
            self._last_clipboard_url = url
            QApplication.clipboard().setText(url)
            self.status_label.setText(TRANSLATIONS[self.lang]["url_copied"])

    def _export_history_csv(self):
        if not self.history_items:
            return
        t = TRANSLATIONS[self.lang]
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            t["export_csv_title"],
            str(Path.home() / "download_history.csv"),
            "CSV Files (*.csv);;All Files (*)",
        )
        if not file_path:
            return
        try:
            with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(["Title", "URL", "Filepath", "Date", "SizeBytes"])
                for item in self.history_items:
                    writer.writerow([
                        item.get("title", ""),
                        item.get("url", ""),
                        item.get("filepath", ""),
                        item.get("date", ""),
                        item.get("size", 0),
                    ])
        except OSError as exc:
            QMessageBox.warning(self, t["export_csv_title"], str(exc))

    def _clear_history(self):
        self.history_items.clear()
        self._refresh_history_ui()
        self._save_config()

    def _show_history_context_menu(self, pos):
        item = self.history_list.itemAt(pos)
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        t = TRANSLATIONS[self.lang]
        menu = QMenu(self)

        act_open_file = QAction(t["ctx_open_file"], self)
        act_open_file.triggered.connect(lambda: self._open_history_item(item))

        act_open_folder = QAction(t["ctx_open_folder"], self)
        act_open_folder.triggered.connect(lambda: self._open_history_folder(data))

        act_copy = QAction(t["ctx_copy_url"], self)
        act_copy.triggered.connect(self._copy_selected_history_url)

        act_redownload = QAction(t["ctx_redownload"], self)
        act_redownload.triggered.connect(lambda: self._redownload_history_item(data))

        act_remove = QAction(t["ctx_remove"], self)
        act_remove.triggered.connect(lambda: self._remove_history_item(data))

        act_prune = QAction(t["ctx_prune_missing"], self)
        act_prune.triggered.connect(self._prune_missing_history)

        menu.addAction(act_open_file)
        menu.addAction(act_open_folder)
        menu.addSeparator()
        menu.addAction(act_copy)
        menu.addAction(act_redownload)
        menu.addSeparator()
        menu.addAction(act_remove)
        menu.addAction(act_prune)
        menu.exec(self.history_list.mapToGlobal(pos))

    def _open_history_item(self, item: QListWidgetItem):
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        filepath = data.get("filepath", "")
        if filepath and Path(filepath).exists():
            open_path_in_os(Path(filepath))
        else:
            QMessageBox.information(
                self,
                TRANSLATIONS[self.lang]["tab_history"],
                TRANSLATIONS[self.lang]["file_missing"].format(path=filepath or "--"),
            )

    def _open_history_folder(self, data: Dict[str, Any]):
        filepath = data.get("filepath", "")
        if filepath and Path(filepath).parent.exists():
            open_path_in_os(Path(filepath).parent)
        else:
            self.open_output_folder()

    def _redownload_history_item(self, data: Dict[str, Any]):
        url = data.get("url", "")
        if url:
            self.url_input.setText(url)
            self.start_or_enqueue_download()

    def _remove_history_item(self, data: Dict[str, Any]):
        if data in self.history_items:
            self.history_items.remove(data)
            self._refresh_history_ui()
            self._save_config()

    def _prune_missing_history(self):
        self.history_items = [
            item for item in self.history_items
            if item.get("filepath") and Path(item["filepath"]).exists()
        ]
        self._refresh_history_ui()
        self._save_config()

    def _choose_convert_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Media", str(Path.home()))
        if file_path:
            self.conv_input.setText(file_path)

    def _start_convert(self):
        t = TRANSLATIONS[self.lang]
        if self.convert_worker is not None and self.convert_worker.isRunning():
            return
        path = self.conv_input.text().strip()
        if not path or not Path(path).is_file():
            self.status_label.setText(t["conv_invalid_file"])
            QMessageBox.warning(self, t["tab_converter"], t["conv_invalid_file"])
            return
        self.conv_btn.setEnabled(False)
        self.conv_cancel_btn.setEnabled(True)
        self.conv_open_file_btn.setEnabled(False)
        self.conv_open_folder_btn.setEnabled(False)
        self._set_progress_indeterminate(False)
        self.progress_bar.setValue(0)
        self.status_label.setText(TRANSLATIONS[self.lang]["conv_converting"])
        worker = ConvertWorker(path, self.conv_preset_combo.currentData(), self.lang)
        self.convert_worker = worker
        worker.progress_updated.connect(self._on_convert_progress)
        worker.finished_convert.connect(self._on_convert_finished)
        worker.finished.connect(lambda w=worker: self._clear_worker_ref("convert_worker", w))
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _cancel_convert(self):
        if self.convert_worker is not None and self.convert_worker.isRunning():
            self.convert_worker.cancel()

    def _on_convert_progress(self, pct: float, detail: str):
        if pct < 0:
            self._set_progress_indeterminate(True)
        else:
            self._set_progress_indeterminate(False)
            self.progress_bar.setValue(int(pct))
        self.status_label.setText(detail)

    def _on_convert_finished(self, ok: bool, msg: str, out_path: str):
        self._set_progress_indeterminate(False)
        self.conv_btn.setEnabled(True)
        self.conv_cancel_btn.setEnabled(False)
        if ok:
            self.progress_bar.setValue(100)
            self._last_converted_path = out_path
            self.conv_open_file_btn.setEnabled(bool(out_path))
            self.conv_open_folder_btn.setEnabled(bool(out_path))
        self.status_label.setText(msg)
        self._append_log(msg)
        if not ok and msg != TRANSLATIONS[self.lang]["conv_cancelled"]:
            QMessageBox.warning(self, TRANSLATIONS[self.lang]["tab_converter"], msg)

    def _open_last_converted_file(self):
        if self._last_converted_path and Path(self._last_converted_path).exists():
            open_path_in_os(Path(self._last_converted_path))

    def _open_last_converted_folder(self):
        if self._last_converted_path and Path(self._last_converted_path).parent.exists():
            open_path_in_os(Path(self._last_converted_path).parent)


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(create_app_icon())
    window = VideoDownloaderApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()