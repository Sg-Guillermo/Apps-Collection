import json
import os
import re
import sys
import shutil
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List

from PyQt6.QtCore import (
    Qt,
    QThread,
    pyqtSignal,
    QVariantAnimation,
    QEasingCurve,
    QPointF,
    QRectF,
    QTimer,
)
from PyQt6.QtGui import (
    QPixmap,
    QFont,
    QPainter,
    QPainterPath,
    QColor,
    QLinearGradient,
    QPen,
    QIcon,
    QAction,
    QKeySequence,
    QShortcut,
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
ARCHIVE_FILE = CONFIG_DIR / "download_archive.txt"

THUMBNAIL_EMBED_CONTAINERS = {"mp4", "mkv", "mov", "m4a", "mp3", "opus", "flac", "alac", "auto"}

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
        "no_preview": "Sin vista\nprevia",
        "ready_title": "Listo para analizar o arrastrar enlaces",
        "meta_default": "Canal: --  •  Duración: --:--",
        "mode_lbl": "Modo:",
        "mode_video_audio": "Video + Audio",
        "mode_audio": "Solo Audio",
        "mode_video": "Solo Video (sin audio)",
        "mode_exact": "Formato exacto (yt-dlp)",
        "mode_subs": "Solo Subtítulos (SRT/TXT)",
        "open": "Abrir",
        "clip_lbl": "Clip:",
        "start_ph": "Inicio 00:00",
        "end_ph": "Fin 00:00",
        "cookies": "Cookies",
        "playlist": "Playlist",
        "pick_playlist": "Elegir",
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
        "search_ph": "Buscar en historial...",
        "copy_url": "Copiar URL",
        "clear_history": "Limpiar",
        "conv_file_ph": "Selecciona o arrastra un archivo local...",
        "conv_btn": "Convertir",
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
        "avoid_dups": "Evitar repetidos (archivo)",
        "split_chapters": "Dividir por capítulos",
        "ctx_open_file": "Abrir archivo",
        "ctx_open_folder": "Abrir carpeta",
        "ctx_copy_url": "Copiar URL",
        "ctx_redownload": "Volver a descargar",
        "ctx_remove": "Eliminar del historial",
    },
    "en": {
        "app_title": "Video Downloader",
        "url_ph": "Paste or drop a link or .txt file here...",
        "paste": "Paste",
        "analyze": "Analyze",
        "no_preview": "No\npreview",
        "ready_title": "Ready to analyze or drop links",
        "meta_default": "Channel: --  •  Duration: --:--",
        "mode_lbl": "Mode:",
        "mode_video_audio": "Video + Audio",
        "mode_audio": "Audio Only",
        "mode_video": "Video Only (muted)",
        "mode_exact": "Exact Format (yt-dlp)",
        "mode_subs": "Subtitles Only (SRT/TXT)",
        "open": "Open",
        "clip_lbl": "Clip:",
        "start_ph": "Start 00:00",
        "end_ph": "End 00:00",
        "cookies": "Cookies",
        "playlist": "Playlist",
        "pick_playlist": "Pick",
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
        "search_ph": "Search history...",
        "copy_url": "Copy URL",
        "clear_history": "Clear",
        "conv_file_ph": "Select or drop a local media file...",
        "conv_btn": "Convert",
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
        "avoid_dups": "Skip duplicates (archive)",
        "split_chapters": "Split by chapters",
        "ctx_open_file": "Open file",
        "ctx_open_folder": "Open folder",
        "ctx_copy_url": "Copy URL",
        "ctx_redownload": "Download again",
        "ctx_remove": "Remove from history",
    },
}


class DownloadCancelledError(Exception):
    """Excepción controlada para detener una descarga cancelada por el usuario."""


def _subprocess_kwargs() -> Dict[str, Any]:
    if sys.platform.startswith("win") and hasattr(subprocess, "CREATE_NO_WINDOW"):
        return {"creationflags": subprocess.CREATE_NO_WINDOW}
    return {}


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


def format_duration(seconds: Optional[int]) -> str:
    if not seconds:
        return "--:--"
    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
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
    if any(n < 0 for n in nums):
        return None
    if len(nums) == 1:
        return nums[0]
    if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
    return None


def clean_subtitle_to_txt(sub_path: Path) -> Path:
    """Convierte un archivo .srt o .vtt a texto plano sin marcas de tiempo."""
    raw = sub_path.read_text(encoding="utf-8", errors="ignore")
    lines = []
    seen = set()
    for line in raw.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.isdigit() or "-->" in s or s.startswith(("WEBVTT", "Kind:", "Language:")):
            continue
        clean = re.sub(r"<[^>]+>", "", s).strip()
        if clean and clean not in seen:
            seen.add(clean)
            lines.append(clean)
    txt_path = sub_path.with_suffix(".txt")
    txt_path.write_text("\n".join(lines), encoding="utf-8")
    return txt_path


def open_path_in_os(path: Path):
    if sys.platform.startswith("win"):
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


class AnimatedButton(QPushButton):
    """Botón personalizado con animación de color suave, onda (ripple) al clic y destello (shimmer)."""

    def __init__(
        self,
        text: str = "",
        base_color: str = "#252b38",
        hover_color: str = "#323a4b",
        border_color: str = "#384152",
        enable_shimmer: bool = False,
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

    def set_palette_colors(self, base: str, hover: str, border: str):
        self._base_color = QColor(base)
        self._hover_color = QColor(hover)
        self._border_color = QColor(border)
        self._current_color = QColor(base)
        self.update()

    def _trigger_shimmer(self):
        if self.isEnabled() and self.isVisible() and self._shimmer_anim.state() != QVariantAnimation.State.Running:
            self._shimmer_anim.start()

    def _on_hover_value(self, value: float):
        self._hover_progress = float(value)
        r = int(self._base_color.red() + (self._hover_color.red() - self._base_color.red()) * value)
        g = int(self._base_color.green() + (self._hover_color.green() - self._base_color.green()) * value)
        b = int(self._base_color.blue() + (self._hover_color.blue() - self._base_color.blue()) * value)
        self._current_color = QColor(r, g, b)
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
    """Diálogo compacto para seleccionar videos individuales de una playlist."""

    def __init__(self, entries: List[Dict[str, Any]], lang: str = "es", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Seleccionar videos" if lang == "es" else "Select playlist videos")
        self.resize(380, 420)

        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        for idx, entry in enumerate(entries, start=1):
            if not entry:
                continue
            title = entry.get("title") or f"Video {idx}"
            url = entry.get("webpage_url") or entry.get("url") or ""
            item = QListWidgetItem(f"{idx}. {title}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            item.setData(Qt.ItemDataRole.UserRole, url)
            self.list_widget.addItem(item)

        btn_row = QHBoxLayout()
        all_btn = QPushButton("Todo" if lang == "es" else "All")
        none_btn = QPushButton("Nada" if lang == "es" else "None")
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

    def _set_all(self, state: Qt.CheckState):
        for i in range(self.list_widget.count()):
            self.list_widget.item(i).setCheckState(state)

    def selected_urls(self) -> List[str]:
        urls = []
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                url = item.data(Qt.ItemDataRole.UserRole)
                if url:
                    urls.append(url)
        return urls


class InfoWorker(QThread):
    info_ready = pyqtSignal(dict, bytes)
    error_occurred = pyqtSignal(str)

    def __init__(self, url: str, cookies_path: str = "", browser_cookies: Optional[str] = None, proxy: str = ""):
        super().__init__()
        self.url = url
        self.cookies_path = cookies_path
        self.browser_cookies = browser_cookies
        self.proxy = proxy.strip()

    def run(self):
        ydl_opts: Dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": "in_playlist",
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

            thumb_data = b""
            thumb_url = info.get("thumbnail")
            if not thumb_url and info.get("entries"):
                first_entry = next((e for e in info["entries"] if e), None)
                if first_entry:
                    thumb_url = first_entry.get("thumbnail")

            if thumb_url:
                try:
                    proxies = {"http": self.proxy, "https": self.proxy} if self.proxy else None
                    if requests is not None:
                        resp = requests.get(thumb_url, timeout=10, proxies=proxies)
                        if resp.status_code == 200:
                            thumb_data = resp.content
                    else:
                        req = urllib.request.Request(
                            thumb_url,
                            headers={"User-Agent": "Mozilla/5.0"},
                        )
                        with urllib.request.urlopen(req, timeout=10) as resp:
                            thumb_data = resp.read()
                except Exception:
                    thumb_data = b""

            self.info_ready.emit(info, thumb_data)
        except Exception as exc:
            self.error_occurred.emit(str(exc))


class UpdateYtdlpWorker(QThread):
    finished_update = pyqtSignal(bool, str)

    def run(self):
        try:
            proc = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-U", "yt-dlp"],
                capture_output=True,
                text=True,
                timeout=120,
                **_subprocess_kwargs(),
            )
            if proc.returncode == 0:
                self.finished_update.emit(
                    True,
                    "yt-dlp actualizado. Reinicia la app para aplicar los cambios.",
                )
            else:
                err = (proc.stderr or proc.stdout or "Error desconocido").strip()
                self.finished_update.emit(False, f"No se pudo actualizar yt-dlp: {err}")
        except Exception as exc:
            self.finished_update.emit(False, f"Error al actualizar yt-dlp: {exc}")


class ConvertWorker(QThread):
    """Convierte o comprime archivos multimedia locales usando ffmpeg."""

    finished_convert = pyqtSignal(bool, str, str)

    def __init__(self, input_path: str, preset: str):
        super().__init__()
        self.input_path = Path(input_path)
        self.preset = preset

    def run(self):
        if shutil.which("ffmpeg") is None:
            self.finished_convert.emit(False, "ffmpeg no encontrado en el PATH.", "")
            return

        stem = self.input_path.stem
        parent = self.input_path.parent

        if self.preset == "mp3":
            out = parent / f"{stem}_conv.mp3"
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-vn", "-ab", "192k", str(out)]
        elif self.preset == "mp4_small":
            out = parent / f"{stem}_whatsapp.mp4"
            cmd = [
                "ffmpeg", "-y", "-i", str(self.input_path),
                "-vcodec", "libx264", "-crf", "28", "-preset", "fast",
                "-acodec", "aac", "-b:a", "128k", str(out),
            ]
        elif self.preset == "gif":
            out = parent / f"{stem}.gif"
            cmd = [
                "ffmpeg", "-y", "-i", str(self.input_path),
                "-vf", "fps=12,scale=480:-1:flags=lanczos", str(out),
            ]
        elif self.preset == "wav":
            out = parent / f"{stem}_conv.wav"
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-vn", str(out)]
        else:
            out = parent / f"{stem}_conv.mp4"
            cmd = ["ffmpeg", "-y", "-i", str(self.input_path), "-c:v", "libx264", "-c:a", "aac", str(out)]

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=300,
                **_subprocess_kwargs(),
            )
            if proc.returncode == 0:
                self.finished_convert.emit(True, f"Convertido: {out.name}", str(out))
            else:
                self.finished_convert.emit(False, proc.stderr[-300:], "")
        except Exception as exc:
            self.finished_convert.emit(False, str(exc), "")


class DownloadWorker(QThread):
    progress_updated = pyqtSignal(object, float, str)
    log_message = pyqtSignal(str)
    download_finished = pyqtSignal(object, str, str, str)
    error_occurred = pyqtSignal(object, str)

    def __init__(self, task: Dict[str, Any]):
        super().__init__()
        self.task = task
        self._cancelled = False
        self._last_filename = ""
        self._final_filepath = ""

    def cancel(self):
        self._cancelled = True

    def _progress_hook(self, d: Dict[str, Any]):
        if self._cancelled:
            raise DownloadCancelledError("Descarga cancelada.")

        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            downloaded = d.get("downloaded_bytes", 0)
            percent = (downloaded / total * 100.0) if total > 0 else 0.0
            speed = format_bytes(d.get("speed")) + "/s" if d.get("speed") else "--"
            eta = d.get("eta")
            eta_str = f"{eta}s" if eta is not None else "--"
            detail = (
                f"{percent:.1f}% • {format_bytes(downloaded)}/{format_bytes(total)}"
                f" • {speed} • ETA {eta_str}"
            )
            self.progress_updated.emit(self, percent, detail)
        elif status == "finished":
            filename = d.get("filename", "")
            if filename and not filename.lower().endswith((".srt", ".vtt", ".jpg", ".jpeg", ".png", ".webp")):
                self._last_filename = filename
            self.progress_updated.emit(self, 100.0, "Procesando...")
            if filename:
                self.log_message.emit(f"Descargado: {Path(filename).name}")

    def _postprocessor_hook(self, d: Dict[str, Any]):
        if d.get("status") == "finished":
            info_dict = d.get("info_dict") or {}
            filepath = info_dict.get("filepath") or d.get("filepath")
            if filepath:
                self._final_filepath = filepath

    def _target_output_dir(self) -> Path:
        base_dir = Path(self.task["output_dir"])
        mode = self.task["mode"]
        if self.task.get("organize_subfolders"):
            sub = "Audio" if mode == "audio_only" else ("Subtitles" if mode == "subtitles_only" else "Videos")
            base_dir = base_dir / sub
        base_dir.mkdir(parents=True, exist_ok=True)
        return base_dir

    def _build_ydl_opts(self) -> Dict[str, Any]:
        has_ffmpeg = shutil.which("ffmpeg") is not None
        base_dir = self._target_output_dir()
        mode = self.task["mode"]

        template = self.task.get("filename_template") or "%(title)s.%(ext)s"
        out_template = str(base_dir / template)

        container_or_codec = self.task["container_or_codec"]
        quality_value = self.task["quality_value"]
        embed_metadata = bool(self.task.get("embed_metadata", False))
        sponsorblock = bool(self.task.get("sponsorblock", False))
        subtitle_langs = self.task.get("subtitle_langs") or ["es", "en"]
        video_codec = self.task.get("video_codec") or "auto"
        audio_lang = self.task.get("audio_lang")
        retries = int(self.task.get("retries") or 5)
        proxy = (self.task.get("proxy") or "").strip()

        can_embed_thumb = (
            embed_metadata
            and has_ffmpeg
            and mode in ("video_audio", "audio_only", "exact_format")
            and (mode == "exact_format" or container_or_codec in THUMBNAIL_EMBED_CONTAINERS)
        )

        postprocessors: List[Dict[str, Any]] = []

        opts: Dict[str, Any] = {
            "outtmpl": out_template,
            "noplaylist": not self.task["allow_playlist"],
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
            "quiet": True,
            "no_warnings": True,
            "retries": retries,
            "fragment_retries": retries,
            "writethumbnail": bool(
                mode != "subtitles_only" and (self.task["save_thumbnail"] or can_embed_thumb)
            ),
        }

        if self.task.get("ratelimit"):
            opts["ratelimit"] = self.task["ratelimit"]

        if proxy:
            opts["proxy"] = proxy

        if self.task.get("avoid_duplicates"):
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            opts["download_archive"] = str(ARCHIVE_FILE)

        cookies_path = self.task.get("cookies_path", "")
        browser_cookies = self.task.get("browser_cookies")
        if cookies_path and Path(cookies_path).is_file():
            opts["cookiefile"] = cookies_path
        elif browser_cookies:
            opts["cookiesfrombrowser"] = (browser_cookies,)

        start_sec = self.task.get("start_sec")
        end_sec = self.task.get("end_sec")
        if (start_sec is not None or end_sec is not None) and download_range_func is not None:
            if has_ffmpeg:
                s = start_sec if start_sec is not None else 0.0
                e = end_sec if end_sec is not None else float("inf")
                opts["download_ranges"] = download_range_func(None, [(s, e)])
                opts["force_keyframes_at_cuts"] = True
            else:
                self.log_message.emit("Aviso: se requiere ffmpeg para recortar clips; se descargará completo.")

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
            opts["format"] = quality_value or "bv*+ba/b"

        else:  # video_audio
            container = container_or_codec or "mp4"
            max_height = quality_value
            sort_prefs: List[str] = []

            if has_ffmpeg:
                if audio_lang:
                    sort_prefs.append(f"lang:{audio_lang}")
                if video_codec in vcodec_sort_map:
                    sort_prefs.append(vcodec_sort_map[video_codec])

                ba_lang = f"ba[language^={audio_lang}]" if audio_lang else "ba"

                if container in ("mp4", "mov"):
                    # Prioriza flujos MP4/M4A (H.264 + AAC) para evitar archivos MP4 con audio Opus mudo en Windows
                    if max_height:
                        opts["format"] = (
                            f"bv*[height<={max_height}][ext=mp4]+{ba_lang}[ext=m4a]/"
                            f"bv*[height<={max_height}]+{ba_lang}[acodec^=mp4a]/"
                            f"bv*[height<={max_height}]+{ba_lang}/"
                            f"bv*[height<={max_height}]+ba/"
                            f"b[height<={max_height}]/bv*+ba/b"
                        )
                    else:
                        opts["format"] = (
                            f"bv*[ext=mp4]+{ba_lang}[ext=m4a]/"
                            f"bv*+{ba_lang}[acodec^=mp4a]/"
                            f"bv*+{ba_lang}/"
                            "bv*+ba/b"
                        )
                    sort_prefs.extend(["ext:mp4:m4a", "acodec:aac"])
                    if video_codec == "auto":
                        sort_prefs.append("vcodec:h264")
                    # Garantiza audio AAC si la fuente solo tuviera Opus/Vorbis al mezclar en MP4/MOV
                    opts["postprocessor_args"] = {
                        "merger": ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k"]
                    }
                else:
                    if max_height:
                        opts["format"] = (
                            f"bv*[height<={max_height}]+{ba_lang}/"
                            f"bv*[height<={max_height}]+ba/"
                            f"b[height<={max_height}]/bv*+ba/b"
                        )
                    else:
                        opts["format"] = f"bv*+{ba_lang}/bv*+ba/b"

                if sort_prefs:
                    opts["format_sort"] = sort_prefs

                if container in ("mp4", "mkv", "webm"):
                    opts["merge_output_format"] = container
                elif container in ("mov", "avi", "flv"):
                    opts["merge_output_format"] = "mkv"
                    postprocessors.append({"key": "FFmpegVideoConvertor", "preferedformat": container})
            else:
                self.log_message.emit(
                    "Aviso: ffmpeg no está instalado; usando formato único precombinado (calidad limitada)."
                )
                opts["format"] = f"b[height<={max_height}]/b/best" if max_height else "b/best"

            if self.task["embed_subtitles"]:
                opts["writesubtitles"] = True
                opts["writeautomaticsub"] = True
                opts["subtitleslangs"] = subtitle_langs
                if has_ffmpeg:
                    opts["embedsubtitles"] = True

        if self.task.get("split_chapters") and has_ffmpeg and mode in ("video_audio", "audio_only", "video_only"):
            postprocessors.append({"key": "FFmpegSplitChapters", "force_keyframes": False})

        if sponsorblock and has_ffmpeg:
            postprocessors.append({"key": "SponsorBlock", "categories": ["sponsor"]})
            postprocessors.append({"key": "ModifyChapters", "remove_sponsor_segments": ["sponsor"]})

        if embed_metadata and has_ffmpeg:
            postprocessors.append({"key": "FFmpegMetadata", "add_metadata": True})
            if can_embed_thumb:
                postprocessors.append(
                    {"key": "EmbedThumbnail", "already_have_thumbnail": self.task["save_thumbnail"]}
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
                self.log_message.emit(f"Limpieza: {removed} archivo(s) temporal(es) eliminado(s).")
        except Exception:
            pass

    def run(self):
        base_dir = self._target_output_dir()
        preexisting_temps = self._snapshot_temp_files(base_dir)
        preexisting_subs = set()
        if self.task["mode"] == "subtitles_only" and self.task.get("container_or_codec") == "txt":
            preexisting_subs = set(base_dir.glob("*.srt")) | set(base_dir.glob("*.vtt"))

        try:
            opts = self._build_ydl_opts()
            self.log_message.emit(f"Iniciando: {self.task['url']}")
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.task["url"], download=True) or {}
                title = info.get("title", "Descarga completada")
                final_path = (
                    self._final_filepath
                    or self._extract_final_filepath(info, ydl)
                    or self._last_filename
                )

                if self.task["mode"] == "subtitles_only" and self.task.get("container_or_codec") == "txt":
                    current_subs = set(base_dir.glob("*.srt")) | set(base_dir.glob("*.vtt"))
                    new_subs = sorted(current_subs - preexisting_subs)
                    for sub_file in new_subs:
                        txt_file = clean_subtitle_to_txt(sub_file)
                        final_path = str(txt_file)

            self.download_finished.emit(self, title, final_path, self.task["url"])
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
        self.resize(445, 725)
        self.setMinimumSize(410, 650)
        self.setMaximumSize(540, 840)
        self.setAcceptDrops(True)

        self.info_worker: Optional[InfoWorker] = None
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
        self.analyzed_formats: List[Dict[str, Any]] = []
        self.playlist_entries: List[Dict[str, Any]] = []
        self.download_queue: List[Dict[str, Any]] = []
        self.history_items: List[Dict[str, str]] = []

        self._setup_ui()
        self._setup_shortcuts()
        self._setup_tray()
        self._load_config()
        self._apply_language()
        self._apply_styles()
        self._check_ffmpeg_status()

        QApplication.clipboard().dataChanged.connect(self._on_clipboard_changed)

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(14, 12, 14, 12)

        # Encabezado
        header_layout = QHBoxLayout()
        self.title_label = QLabel("Video Downloader")
        self.title_label.setObjectName("TitleLabel")
        self.title_label.setFont(QFont("Segoe UI", 13, QFont.Weight.Bold))

        self.ffmpeg_badge = AnimatedButton("FFmpeg ?", "#1e293b", "#293548", "#334155")
        self.ffmpeg_badge.setFixedHeight(24)
        self.ffmpeg_badge.clicked.connect(self._on_ffmpeg_badge_clicked)

        self.lang_btn = AnimatedButton("ES", "#1e293b", "#293548", "#334155")
        self.lang_btn.setFixedSize(32, 24)
        self.lang_btn.clicked.connect(self.toggle_language)

        self.theme_btn = AnimatedButton("☀", "#1e293b", "#293548", "#334155")
        self.theme_btn.setFixedSize(28, 24)
        self.theme_btn.clicked.connect(self.toggle_theme)

        self.update_ytdlp_btn = AnimatedButton(
            f"↻ {yt_dlp.version.__version__}",
            "#1e293b",
            "#293548",
            "#334155",
        )
        self.update_ytdlp_btn.setFixedHeight(24)
        self.update_ytdlp_btn.clicked.connect(self.update_ytdlp)

        header_layout.addWidget(self.title_label)
        header_layout.addStretch()
        header_layout.addWidget(self.ffmpeg_badge)
        header_layout.addWidget(self.lang_btn)
        header_layout.addWidget(self.theme_btn)
        header_layout.addWidget(self.update_ytdlp_btn)
        main_layout.addLayout(header_layout)

        # URL
        url_layout = QHBoxLayout()
        url_layout.setSpacing(6)
        self.url_input = QLineEdit()
        self.url_input.setFixedHeight(32)
        self.url_input.returnPressed.connect(self.analyze_url)

        self.paste_btn = AnimatedButton("Pegar", "#232936", "#2f3749", "#353e52")
        self.paste_btn.setFixedSize(56, 32)
        self.paste_btn.clicked.connect(self.paste_from_clipboard)

        self.analyze_btn = AnimatedButton("Analizar", "#0284c7", "#0ea5e9", "#38bdf8")
        self.analyze_btn.setFixedSize(72, 32)
        self.analyze_btn.clicked.connect(self.analyze_url)

        url_layout.addWidget(self.url_input, stretch=1)
        url_layout.addWidget(self.paste_btn)
        url_layout.addWidget(self.analyze_btn)
        main_layout.addLayout(url_layout)

        # Vista previa
        preview_frame = QFrame()
        preview_frame.setObjectName("CardFrame")
        preview_layout = QHBoxLayout(preview_frame)
        preview_layout.setContentsMargins(10, 8, 10, 8)
        preview_layout.setSpacing(10)

        self.thumb_label = QLabel()
        self.thumb_label.setFixedSize(112, 63)
        self.thumb_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb_label.setObjectName("ThumbLabel")

        meta_layout = QVBoxLayout()
        meta_layout.setSpacing(3)
        self.video_title_label = QLabel()
        self.video_title_label.setWordWrap(True)
        self.video_title_label.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))

        self.video_meta_label = QLabel()
        self.video_meta_label.setObjectName("MutedLabel")

        meta_layout.addWidget(self.video_title_label)
        meta_layout.addWidget(self.video_meta_label)
        meta_layout.addStretch()

        preview_layout.addWidget(self.thumb_label)
        preview_layout.addLayout(meta_layout, stretch=1)
        main_layout.addWidget(preview_frame)

        # Opciones principales
        options_frame = QFrame()
        options_frame.setObjectName("CardFrame")
        options_layout = QVBoxLayout(options_frame)
        options_layout.setContentsMargins(10, 9, 10, 9)
        options_layout.setSpacing(6)

        row0 = QHBoxLayout()
        row0.setSpacing(6)
        self.mode_lbl = QLabel()
        self.mode_lbl.setFixedWidth(44)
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

        self.browse_btn = AnimatedButton("...", "#232936", "#2f3749", "#353e52")
        self.browse_btn.setFixedSize(34, 28)
        self.browse_btn.clicked.connect(self.choose_directory)

        self.open_folder_btn = AnimatedButton("Abrir", "#232936", "#2f3749", "#353e52")
        self.open_folder_btn.setFixedSize(54, 28)
        self.open_folder_btn.clicked.connect(self.open_output_folder)

        row2.addWidget(self.path_input, stretch=1)
        row2.addWidget(self.browse_btn)
        row2.addWidget(self.open_folder_btn)
        options_layout.addLayout(row2)

        row_clip = QHBoxLayout()
        row_clip.setSpacing(6)
        self.clip_lbl = QLabel()
        self.clip_lbl.setObjectName("MutedLabel")

        self.start_time_input = QLineEdit()
        self.start_time_input.setFixedHeight(26)

        self.end_time_input = QLineEdit()
        self.end_time_input.setFixedHeight(26)

        self.cookies_btn = AnimatedButton("Cookies", "#232936", "#2f3749", "#353e52")
        self.cookies_btn.setFixedSize(74, 26)
        self.cookies_btn.clicked.connect(self.toggle_cookies_file)

        row_clip.addWidget(self.clip_lbl)
        row_clip.addWidget(self.start_time_input, stretch=1)
        row_clip.addWidget(self.end_time_input, stretch=1)
        row_clip.addWidget(self.cookies_btn)
        options_layout.addLayout(row_clip)

        row3 = QHBoxLayout()
        row3.setSpacing(6)
        self.playlist_chk = QCheckBox()
        self.pick_playlist_btn = AnimatedButton("Elegir", "#232936", "#2f3749", "#353e52")
        self.pick_playlist_btn.setFixedSize(50, 22)
        self.pick_playlist_btn.setEnabled(False)
        self.pick_playlist_btn.clicked.connect(self.open_playlist_picker)

        self.subtitles_chk = QCheckBox()
        self.thumbnail_chk = QCheckBox()
        self.tray_chk = QCheckBox()

        row3.addWidget(self.playlist_chk)
        row3.addWidget(self.pick_playlist_btn)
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
        self.start_queue_btn.clicked.connect(self._process_next_in_queue)
        self.clear_queue_btn = AnimatedButton("Limpiar cola", "#232936", "#2f3749", "#353e52")
        self.clear_queue_btn.setFixedHeight(24)
        self.clear_queue_btn.clicked.connect(self.clear_queue)
        queue_btn_row.addWidget(self.start_queue_btn, stretch=1)
        queue_btn_row.addWidget(self.clear_queue_btn, stretch=1)

        queue_layout.addWidget(self.queue_list)
        queue_layout.addLayout(queue_btn_row)

        # 2. Actividad
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)

        # 3. Completados con buscador + estadísticas + copiar URL + limpiar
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
        self.clear_history_btn = AnimatedButton("Limpiar", "#232936", "#2f3749", "#353e52")
        self.clear_history_btn.setFixedSize(62, 24)
        self.clear_history_btn.clicked.connect(self._clear_history)
        self.stats_label = QLabel("0")
        self.stats_label.setObjectName("MutedLabel")
        hist_top.addWidget(self.history_search, stretch=1)
        hist_top.addWidget(self.copy_url_btn)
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
        self.conv_preset_combo.addItem("MP3 (Audio 192k)", "mp3")
        self.conv_preset_combo.addItem("MP4 (WhatsApp / Comprimido)", "mp4_small")
        self.conv_preset_combo.addItem("MP4 (H.264 Universal)", "mp4")
        self.conv_preset_combo.addItem("GIF Animado", "gif")
        self.conv_preset_combo.addItem("WAV (Sin compresión)", "wav")
        self.conv_btn = AnimatedButton("Convertir", "#0284c7", "#0ea5e9", "#38bdf8")
        self.conv_btn.setFixedSize(88, 28)
        self.conv_btn.clicked.connect(self._start_convert)
        c_row2.addWidget(self.conv_preset_combo, stretch=1)
        c_row2.addWidget(self.conv_btn)
        conv_layout.addLayout(c_row1)
        conv_layout.addLayout(c_row2)
        conv_layout.addStretch()

        # 5. Ajustes (con scroll para mantener el tamaño compacto)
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

        s_row6 = QHBoxLayout()
        self.avoid_dups_chk = QCheckBox()
        self.split_chapters_chk = QCheckBox()
        s_row6.addWidget(self.avoid_dups_chk)
        s_row6.addWidget(self.split_chapters_chk)
        settings_layout.addLayout(s_row6)
        settings_layout.addStretch()

        settings_scroll.setWidget(settings_tab)

        self.tabs.addTab(queue_tab, "Cola (0)")
        self.tabs.addTab(self.log_box, "Actividad")
        self.tabs.addTab(history_tab, "Completados")
        self.tabs.addTab(conv_tab, "Conversor")
        self.tabs.addTab(settings_scroll, "Ajustes")
        main_layout.addWidget(self.tabs, stretch=1)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+Return"), self).activated.connect(self.start_or_enqueue_download)
        QShortcut(QKeySequence("Ctrl+Enter"), self).activated.connect(self.start_or_enqueue_download)
        QShortcut(QKeySequence("Escape"), self).activated.connect(self.cancel_all_downloads)
        QShortcut(QKeySequence("Ctrl+L"), self).activated.connect(self.url_input.setFocus)

    def _setup_tray(self):
        self.tray_icon = QSystemTrayIcon(self.app_icon, self)
        tray_menu = QMenu()
        show_action = QAction("Mostrar", self)
        show_action.triggered.connect(self.show_and_raise)
        quit_action = QAction("Salir", self)
        quit_action.triggered.connect(self._force_quit)
        tray_menu.addAction(show_action)
        tray_menu.addSeparator()
        tray_menu.addAction(quit_action)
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

    def _shutdown_workers(self):
        for worker in list(self.active_workers):
            if worker.isRunning():
                worker.cancel()
                worker.wait(3000)
        for single in (self.info_worker, self.update_worker, self.convert_worker):
            if single is not None and single.isRunning():
                single.wait(2000)

    def _force_quit(self):
        self._save_config()
        self._shutdown_workers()
        QApplication.quit()

    def closeEvent(self, event):
        self._save_config()
        if (
            self.tray_chk.isChecked()
            and QSystemTrayIcon.isSystemTrayAvailable()
            and self.tray_icon.isVisible()
        ):
            event.ignore()
            self.hide()
            self.tray_icon.showMessage(
                "Video Downloader",
                "En segundo plano." if self.lang == "es" else "Running in system tray.",
                QSystemTrayIcon.MessageIcon.Information,
                2000,
            )
        else:
            self._shutdown_workers()
            super().closeEvent(event)

    def toggle_language(self):
        self.lang = "en" if self.lang == "es" else "es"
        self._apply_language()
        self._save_config()

    def _apply_language(self):
        t = TRANSLATIONS[self.lang]
        self.setWindowTitle(t["app_title"])
        self.title_label.setText(t["app_title"])
        self.lang_btn.setText(self.lang.upper())
        self.url_input.setPlaceholderText(t["url_ph"])
        self.paste_btn.setText(t["paste"])
        self.analyze_btn.setText(t["analyze"])
        if self.thumb_label.pixmap() is None or self.thumb_label.pixmap().isNull():
            self.thumb_label.setText(t["no_preview"])
        if not self.analyzed_formats:
            self.video_title_label.setText(t["ready_title"])
            self.video_meta_label.setText(t["meta_default"])

        self.mode_lbl.setText(t["mode_lbl"])
        self.mode_combo.setItemText(0, t["mode_video_audio"])
        self.mode_combo.setItemText(1, t["mode_audio"])
        self.mode_combo.setItemText(2, t["mode_video"])
        self.mode_combo.setItemText(3, t["mode_exact"])
        self.mode_combo.setItemText(4, t["mode_subs"])

        self.open_folder_btn.setText(t["open"])
        self.clip_lbl.setText(t["clip_lbl"])
        self.start_time_input.setPlaceholderText(t["start_ph"])
        self.end_time_input.setPlaceholderText(t["end_ph"])
        self.cookies_btn.setText("Cookies ✓" if self.cookies_path else t["cookies"])
        self.playlist_chk.setText(t["playlist"])
        self.pick_playlist_btn.setText(t["pick_playlist"])
        self.subtitles_chk.setText(t["subtitles"])
        self.thumbnail_chk.setText(t["thumbnail"])
        self.tray_chk.setText(t["tray"])

        self.download_btn.setText(t["download"])
        self.queue_btn.setText(t["add_queue"])
        self.cancel_btn.setText(t["cancel"])
        if not self.active_workers:
            self.status_label.setText(t["ready"])

        total_q = len(self.active_workers) + len(self.download_queue)
        self.tabs.setTabText(0, f"{t['tab_queue']} ({total_q})")
        self.tabs.setTabText(1, t["tab_log"])
        self.tabs.setTabText(2, t["tab_history"])
        self.tabs.setTabText(3, t["tab_converter"])
        self.tabs.setTabText(4, t["tab_settings"])

        self.start_queue_btn.setText(t["start_queue"])
        self.clear_queue_btn.setText(t["clear_queue"])
        self.history_search.setPlaceholderText(t["search_ph"])
        self.copy_url_btn.setText(t["copy_url"])
        self.clear_history_btn.setText(t["clear_history"])
        self.conv_input.setPlaceholderText(t["conv_file_ph"])
        self.conv_btn.setText(t["conv_btn"])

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
        self.avoid_dups_chk.setText(t["avoid_dups"])
        self.split_chapters_chk.setText(t["split_chapters"])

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
                        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                            line = line.strip()
                            if line.startswith(("http://", "https://")):
                                task = self._build_task_for_url(line, show_warning=False)
                                if task:
                                    self.download_queue.append(task)
                                    added += 1
                    elif path.is_file():
                        self.conv_input.setText(str(path))
                        self.tabs.setCurrentIndex(3)
                else:
                    url_str = qurl.toString().strip()
                    if url_str.startswith(("http://", "https://")):
                        if added == 0 and not self.url_input.text().strip():
                            self.url_input.setText(url_str)
                        else:
                            task = self._build_task_for_url(url_str, show_warning=False)
                            if task:
                                self.download_queue.append(task)
                                added += 1
        elif mime.hasText():
            for line in mime.text().splitlines():
                line = line.strip()
                if line.startswith(("http://", "https://")):
                    if added == 0 and not self.url_input.text().strip():
                        self.url_input.setText(line)
                    else:
                        task = self._build_task_for_url(line, show_warning=False)
                        if task:
                            self.download_queue.append(task)
                            added += 1

        if added > 0:
            self._refresh_queue_ui()
            self._append_log(f"Drag & Drop: {added} URL(s) -> queue.")

    def _on_clipboard_changed(self):
        if not self.autoclipboard_chk.isChecked():
            return
        text = (QApplication.clipboard().text() or "").strip()
        if (
            text.startswith(("http://", "https://"))
            and " " not in text
            and text != self._last_clipboard_url
        ):
            self._last_clipboard_url = text
            self.url_input.setText(text)
            self._append_log("URL auto-pegada desde el portapapeles.")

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
            self.cookies_btn,
            self.pick_playlist_btn,
            self.clear_queue_btn,
            self.copy_url_btn,
            self.clear_history_btn,
            self.conv_browse_btn,
            self.lang_btn,
            self.theme_btn,
            self.update_ytdlp_btn,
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
                self.path_input.setText(data.get("output_dir", self.default_dir))
                mode_key = data.get("mode_key", "video_audio")
                fmt_data = data.get("format_data")
                qual_data = data.get("quality_data")
                self.start_time_input.setText(data.get("start_time", ""))
                self.end_time_input.setText(data.get("end_time", ""))
                self.playlist_chk.setChecked(bool(data.get("allow_playlist", False)))
                self.subtitles_chk.setChecked(bool(data.get("embed_subtitles", False)))
                self.thumbnail_chk.setChecked(bool(data.get("save_thumbnail", False)))
                self.tray_chk.setChecked(bool(data.get("minimize_to_tray", False)))
                self.subfolders_chk.setChecked(bool(data.get("organize_subfolders", False)))
                self.metadata_chk.setChecked(bool(data.get("embed_metadata", True)))
                self.sponsorblock_chk.setChecked(bool(data.get("sponsorblock", False)))
                self.autoclipboard_chk.setChecked(bool(data.get("auto_clipboard", False)))
                self.avoid_dups_chk.setChecked(bool(data.get("avoid_duplicates", False)))
                self.split_chapters_chk.setChecked(bool(data.get("split_chapters", False)))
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
                idx_fin = self.finish_action_combo.findData(data.get("on_queue_finish", "none"))
                if idx_fin >= 0:
                    self.finish_action_combo.setCurrentIndex(idx_fin)

                self.cookies_path = data.get("cookies_path", "")
                self.history_items = data.get("history", [])[-50:]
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
        return self.template_combo.currentText().strip() or "%(title)s.%(ext)s"

    def _save_config(self):
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            data = {
                "language": self.lang,
                "dark_mode": self.dark_mode,
                "output_dir": self.path_input.text().strip() or self.default_dir,
                "mode_key": self.mode_combo.currentData(),
                "format_data": self.format_combo.currentData(),
                "quality_data": self.quality_combo.currentData(),
                "start_time": self.start_time_input.text().strip(),
                "end_time": self.end_time_input.text().strip(),
                "allow_playlist": self.playlist_chk.isChecked(),
                "embed_subtitles": self.subtitles_chk.isChecked(),
                "save_thumbnail": self.thumbnail_chk.isChecked(),
                "minimize_to_tray": self.tray_chk.isChecked(),
                "organize_subfolders": self.subfolders_chk.isChecked(),
                "embed_metadata": self.metadata_chk.isChecked(),
                "sponsorblock": self.sponsorblock_chk.isChecked(),
                "auto_clipboard": self.autoclipboard_chk.isChecked(),
                "avoid_duplicates": self.avoid_dups_chk.isChecked(),
                "split_chapters": self.split_chapters_chk.isChecked(),
                "filename_template": self._current_filename_template(),
                "ratelimit": self.ratelimit_combo.currentData(),
                "max_concurrent": self.concurrent_combo.currentData(),
                "video_codec": self.vcodec_combo.currentData(),
                "audio_lang": self.alang_combo.currentData(),
                "subtitle_langs": self.sub_lang_combo.currentData(),
                "browser_cookies": self.browser_combo.currentData(),
                "retries": self.retries_combo.currentData(),
                "proxy": self.proxy_input.text().strip(),
                "on_queue_finish": self.finish_action_combo.currentData(),
                "cookies_path": self.cookies_path,
                "history": self.history_items[-50:],
            }
            CONFIG_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass

    def _check_ffmpeg_status(self):
        if shutil.which("ffmpeg") is None:
            self.ffmpeg_badge.setText("FFmpeg ✗")
            self.ffmpeg_badge.set_palette_colors("#7c2d12", "#9a3412", "#ea580c")
            self._append_log("Aviso: ffmpeg no detectado.")
            return False
        self.ffmpeg_badge.setText("FFmpeg ✓")
        self.ffmpeg_badge.set_palette_colors("#14532d", "#166534", "#22c55e")
        self._append_log("ffmpeg listo.")
        return True

    def _on_ffmpeg_badge_clicked(self):
        if self._check_ffmpeg_status():
            QMessageBox.information(
                self,
                "FFmpeg",
                "FFmpeg está instalado y listo para usar."
                if self.lang == "es"
                else "FFmpeg is installed and ready.",
            )
        else:
            msg_es = (
                "No se detectó ffmpeg en el PATH.\n\n"
                "Sin ffmpeg, YouTube se limita a formatos precombinados de menor calidad y el conversor no funcionará.\n\n"
                "Para instalarlo en Windows, ejecuta en PowerShell:\n"
                "winget install Gyan.FFmpeg\n\n"
                "Luego reinicia la aplicación."
            )
            msg_en = (
                "ffmpeg was not found in PATH.\n\n"
                "Without ffmpeg, high-res video+audio merging and the local converter will not work.\n\n"
                "To install on Windows, run in PowerShell:\n"
                "winget install Gyan.FFmpeg\n\n"
                "Then restart the app."
            )
            QMessageBox.warning(self, "FFmpeg", msg_es if self.lang == "es" else msg_en)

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
        self.quality_combo.clear()
        if not self.analyzed_formats:
            self.quality_combo.addItem("Analiza una URL..." if self.lang == "es" else "Analyze a URL...", None)
            return

        for fmt in self.analyzed_formats:
            fmt_id = fmt.get("format_id", "")
            ext = fmt.get("ext", "?")
            res = fmt.get("resolution") or (f"{fmt.get('height')}p" if fmt.get("height") else "audio")
            fps = f" {fmt['fps']}fps" if fmt.get("fps") else ""
            vcodec = fmt.get("vcodec", "none")
            acodec = fmt.get("acodec", "none")
            if vcodec == "none":
                kind = "audio"
            elif acodec == "none":
                kind = "video (sin audio)" if self.lang == "es" else "video (muted)"
            else:
                kind = "v+a"
            size = fmt.get("filesize") or fmt.get("filesize_approx")
            size_str = f" ({format_bytes(size)})" if size else ""
            self.quality_combo.addItem(f"[{fmt_id}] {ext.upper()} • {res}{fps} • {kind}{size_str}", fmt_id)

    def _append_log(self, text: str):
        self.log_box.append(text)

    def paste_from_clipboard(self):
        clipboard = QApplication.clipboard()
        if clipboard:
            self.url_input.setText(clipboard.text().strip())

    def choose_directory(self):
        selected = QFileDialog.getExistingDirectory(self, "Folder", self.path_input.text())
        if selected:
            self.path_input.setText(selected)
            self._save_config()

    def open_output_folder(self):
        folder = Path(self.path_input.text().strip() or self.default_dir)
        folder.mkdir(parents=True, exist_ok=True)
        open_path_in_os(folder)

    def toggle_cookies_file(self):
        if self.cookies_path:
            self.cookies_path = ""
            self.cookies_btn.setText("Cookies")
            self._append_log("Cookies OFF.")
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "cookies.txt", str(Path.home()), "Text Files (*.txt);;All Files (*)"
        )
        if file_path:
            self.cookies_path = file_path
            self.cookies_btn.setText("Cookies ✓")
            self._append_log(f"Cookies: {Path(file_path).name}")

    def update_ytdlp(self):
        if self.update_worker and self.update_worker.isRunning():
            return
        self.update_ytdlp_btn.setEnabled(False)
        self.update_ytdlp_btn.setText("...")
        self.update_worker = UpdateYtdlpWorker()
        self.update_worker.finished_update.connect(self._on_ytdlp_updated)
        self.update_worker.finished.connect(self.update_worker.deleteLater)
        self.update_worker.start()

    def _on_ytdlp_updated(self, ok: bool, msg: str):
        self.update_ytdlp_btn.setEnabled(True)
        self.update_ytdlp_btn.setText(f"↻ {yt_dlp.version.__version__}")
        self._append_log(msg)
        self.status_label.setText(msg)
        if not ok:
            QMessageBox.warning(self, "yt-dlp", msg)

    def analyze_url(self):
        url = self.url_input.text().strip()
        if not url:
            return
        self.analyze_btn.setEnabled(False)
        self.status_label.setText("Analizando..." if self.lang == "es" else "Analyzing...")
        self.info_worker = InfoWorker(
            url,
            self.cookies_path,
            self.browser_combo.currentData(),
            self.proxy_input.text().strip(),
        )
        self.info_worker.info_ready.connect(self._on_info_ready)
        self.info_worker.error_occurred.connect(self._on_info_error)
        self.info_worker.finished.connect(self.info_worker.deleteLater)
        self.info_worker.start()

    def _on_info_ready(self, info: dict, thumb_data: bytes):
        self.analyze_btn.setEnabled(True)
        title = info.get("title") or "Unknown"
        uploader = info.get("uploader") or info.get("channel") or "--"
        duration = format_duration(info.get("duration"))

        self.analyzed_formats = info.get("formats") or []
        if self.mode_combo.currentData() == "exact_format":
            self._populate_exact_formats()

        entries = list(info["entries"]) if info.get("entries") is not None else []
        self.playlist_entries = entries
        self.pick_playlist_btn.setEnabled(len(entries) > 0)

        if entries:
            self.video_title_label.setText(f"[Playlist: {len(entries)}] {title}")
        else:
            self.video_title_label.setText(title)

        self.video_meta_label.setText(f"{uploader}  •  {duration}  •  {len(self.analyzed_formats)} fmt")

        if thumb_data:
            pixmap = QPixmap()
            pixmap.loadFromData(thumb_data)
            scaled = pixmap.scaled(
                self.thumb_label.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self.thumb_label.setPixmap(scaled)

        self.status_label.setText("OK")
        self._append_log(f"Cargado: {title}")

    def _on_info_error(self, error_msg: str):
        self.analyze_btn.setEnabled(True)
        self.status_label.setText("Error")
        self._append_log(f"Error: {error_msg}")
        QMessageBox.critical(self, "Error", error_msg)

    def open_playlist_picker(self):
        if not self.playlist_entries:
            return
        dlg = PlaylistSelectorDialog(self.playlist_entries, self.lang, self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            urls = dlg.selected_urls()
            for u in urls:
                task = self._build_task_for_url(u, show_warning=False)
                if task:
                    task["allow_playlist"] = False
                    self.download_queue.append(task)
            self._refresh_queue_ui()
            self._append_log(f"Playlist: {len(urls)} videos -> cola.")

    def _build_task_for_url(self, url: str, show_warning: bool = True) -> Optional[Dict[str, Any]]:
        mode = self.mode_combo.currentData()
        if mode == "exact_format" and self.quality_combo.currentData() is None:
            if show_warning:
                QMessageBox.warning(
                    self,
                    "Formato exacto",
                    "Primero analiza una URL para elegir un formato exacto."
                    if self.lang == "es"
                    else "Analyze a URL first to select an exact format.",
                )
            return None

        start_raw = self.start_time_input.text().strip()
        end_raw = self.end_time_input.text().strip()
        start_sec = parse_timestamp(start_raw)
        end_sec = parse_timestamp(end_raw)

        if (start_raw and start_sec is None) or (end_raw and end_sec is None):
            if show_warning:
                QMessageBox.warning(
                    self,
                    "Clip",
                    "Formato de tiempo inválido. Usa SS, MM:SS o HH:MM:SS."
                    if self.lang == "es"
                    else "Invalid clip timestamp. Use SS, MM:SS, or HH:MM:SS.",
                )
            return None

        if start_sec is not None and end_sec is not None and start_sec >= end_sec:
            if show_warning:
                QMessageBox.warning(
                    self,
                    "Clip",
                    "El tiempo de inicio del clip debe ser menor que el de fin."
                    if self.lang == "es"
                    else "Clip start time must be earlier than end time.",
                )
            return None

        output_dir = self.path_input.text().strip() or self.default_dir
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        return {
            "url": url,
            "output_dir": output_dir,
            "mode": mode,
            "container_or_codec": self.format_combo.currentData(),
            "quality_value": self.quality_combo.currentData(),
            "allow_playlist": self.playlist_chk.isChecked(),
            "embed_subtitles": self.subtitles_chk.isChecked(),
            "save_thumbnail": self.thumbnail_chk.isChecked(),
            "cookies_path": self.cookies_path,
            "browser_cookies": self.browser_combo.currentData(),
            "start_sec": start_sec,
            "end_sec": end_sec,
            "filename_template": self._current_filename_template(),
            "organize_subfolders": self.subfolders_chk.isChecked(),
            "embed_metadata": self.metadata_chk.isChecked(),
            "sponsorblock": self.sponsorblock_chk.isChecked(),
            "ratelimit": self.ratelimit_combo.currentData(),
            "subtitle_langs": self.sub_lang_combo.currentData() or ["es", "en"],
            "video_codec": self.vcodec_combo.currentData() or "auto",
            "audio_lang": self.alang_combo.currentData(),
            "retries": self.retries_combo.currentData() or 5,
            "proxy": self.proxy_input.text().strip(),
            "avoid_duplicates": self.avoid_dups_chk.isChecked(),
            "split_chapters": self.split_chapters_chk.isChecked(),
        }

    def _build_task_from_ui(self) -> Optional[Dict[str, Any]]:
        url = self.url_input.text().strip()
        if not url:
            return None
        return self._build_task_for_url(url, show_warning=True)

    def enqueue_only(self):
        task = self._build_task_from_ui()
        if not task:
            return
        self.download_queue.append(task)
        self._refresh_queue_ui()
        self._append_log(f"+ Cola: {task['url']}")

    def start_or_enqueue_download(self):
        url = self.url_input.text().strip()
        if not url:
            if self.download_queue:
                self._save_config()
                self._process_next_in_queue()
            return

        task = self._build_task_for_url(url, show_warning=True)
        if not task:
            return
        self._save_config()

        max_conc = self.concurrent_combo.currentData() or 1
        if len(self.active_workers) >= max_conc:
            self.download_queue.append(task)
            self._refresh_queue_ui()
            return

        self._run_task(task)

    def _run_task(self, task: Dict[str, Any]):
        self.cancel_btn.setEnabled(True)
        if not self.active_workers:
            self.progress_bar.setValue(0)
            self.status_label.setText("...")

        worker = DownloadWorker(task)
        worker.progress_updated.connect(self._on_progress_updated)
        worker.log_message.connect(self._append_log)
        worker.download_finished.connect(self._on_download_finished)
        worker.error_occurred.connect(self._on_download_error)
        worker.finished.connect(worker.deleteLater)
        self.active_workers.append(worker)
        self._worker_progress[worker] = 0.0
        self._worker_status[worker] = "0.0%"
        self._refresh_queue_ui()
        worker.start()

    def _refresh_queue_ui(self):
        self.queue_list.clear()
        self._active_queue_items.clear()

        for worker in self.active_workers:
            status = self._worker_status.get(worker, "...")
            item = QListWidgetItem(f"▶ [{status}] [{worker.task['mode']}] {worker.task['url']}")
            item.setData(Qt.ItemDataRole.UserRole, ("active", worker))
            self.queue_list.addItem(item)
            self._active_queue_items[worker] = item

        for idx, t in enumerate(self.download_queue, start=1):
            label = "En cola" if self.lang == "es" else "Queued"
            item = QListWidgetItem(f"{idx}. [{label}] [{t['mode']}] {t['url']}")
            item.setData(Qt.ItemDataRole.UserRole, ("queued", idx - 1))
            self.queue_list.addItem(item)

        t = TRANSLATIONS[self.lang]
        total_q = len(self.active_workers) + len(self.download_queue)
        self.tabs.setTabText(0, f"{t['tab_queue']} ({total_q})")

    def _show_queue_context_menu(self, pos):
        item = self.queue_list.itemAt(pos)
        if not item:
            return
        meta = item.data(Qt.ItemDataRole.UserRole)
        if not meta or meta[0] != "queued":
            return
        idx = meta[1]
        menu = QMenu(self)
        remove_act = QAction(
            "Quitar de la cola" if self.lang == "es" else "Remove from queue",
            self,
        )
        remove_act.triggered.connect(lambda: self._remove_queued_index(idx))
        menu.addAction(remove_act)
        menu.exec(self.queue_list.mapToGlobal(pos))

    def _remove_queued_index(self, idx: int):
        if 0 <= idx < len(self.download_queue):
            self.download_queue.pop(idx)
            self._refresh_queue_ui()

    def clear_queue(self):
        self.download_queue.clear()
        self._refresh_queue_ui()

    def cancel_all_downloads(self):
        for worker in self.active_workers:
            if worker.isRunning():
                worker.cancel()
        self.cancel_btn.setEnabled(False)

    def _on_progress_updated(self, worker: DownloadWorker, percent: float, detail: str):
        self._worker_progress[worker] = percent
        short_status = detail.split("•")[0].strip() if "•" in detail else detail
        self._worker_status[worker] = short_status
        q_item = self._active_queue_items.get(worker)
        if q_item is not None:
            q_item.setText(f"▶ [{short_status}] [{worker.task['mode']}] {worker.task['url']}")

        if len(self.active_workers) > 1 and self._worker_progress:
            avg_percent = sum(self._worker_progress.values()) / len(self._worker_progress)
            self.progress_bar.setValue(int(avg_percent))
            prefix = f"[{len(self.active_workers)}] "
        else:
            self.progress_bar.setValue(int(percent))
            prefix = ""
        self.status_label.setText(prefix + detail)

    def _on_download_finished(self, worker: DownloadWorker, title: str, filepath: str, url: str):
        if worker in self.active_workers:
            self.active_workers.remove(worker)
        self._worker_progress.pop(worker, None)
        self._worker_status.pop(worker, None)
        self._active_queue_items.pop(worker, None)

        self.progress_bar.setValue(100)
        self.status_label.setText(f"✓ {title}")
        self._append_log(f"✓ {title}")

        self.history_items.append({"title": title, "filepath": filepath, "url": url})
        self._refresh_history_ui()
        self._save_config()

        if QSystemTrayIcon.isSystemTrayAvailable() and self.tray_icon.isVisible():
            self.tray_icon.showMessage("Video Downloader", title, QSystemTrayIcon.MessageIcon.Information, 2500)

        self._refresh_queue_ui()
        self._process_next_in_queue()

    def _on_download_error(self, worker: DownloadWorker, error_msg: str):
        if worker in self.active_workers:
            self.active_workers.remove(worker)
        self._worker_progress.pop(worker, None)
        self._worker_status.pop(worker, None)
        self._active_queue_items.pop(worker, None)

        self.status_label.setText(error_msg)
        self._append_log(error_msg)
        if "cancelada" not in error_msg.lower():
            QMessageBox.critical(self, "Error", error_msg)

        self._refresh_queue_ui()
        self._process_next_in_queue()

    def _process_next_in_queue(self):
        max_conc = self.concurrent_combo.currentData() or 1
        while self.download_queue and len(self.active_workers) < max_conc:
            next_task = self.download_queue.pop(0)
            self._refresh_queue_ui()
            self._run_task(next_task)

        self.cancel_btn.setEnabled(bool(self.active_workers))
        if not self.active_workers and not self.download_queue:
            self._execute_finish_action()

    def _execute_finish_action(self):
        action = self.finish_action_combo.currentData()
        if action == "close":
            self._force_quit()
        elif action == "shutdown":
            self._save_config()
            if sys.platform.startswith("win"):
                subprocess.Popen(["shutdown", "/s", "/t", "10"], **_subprocess_kwargs())
            elif sys.platform == "darwin":
                subprocess.Popen(["osascript", "-e", 'tell app "System Events" to shut down'])
            else:
                subprocess.Popen(["shutdown", "-h", "+1"])

    def _refresh_history_ui(self):
        self._filter_history(self.history_search.text())
        self.stats_label.setText(str(len(self.history_items)))

    def _filter_history(self, query: str):
        q = query.strip().lower()
        self.history_list.clear()
        for item in self.history_items:
            title = item.get("title", "Archivo")
            if q and q not in title.lower():
                continue
            lw_item = QListWidgetItem(f"✓ {title}")
            lw_item.setData(Qt.ItemDataRole.UserRole, item)
            self.history_list.addItem(lw_item)

    def _copy_selected_history_url(self):
        item = self.history_list.currentItem()
        if not item:
            return
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        url = data.get("url", "")
        if url:
            QApplication.clipboard().setText(url)
            self.status_label.setText("URL copiada." if self.lang == "es" else "URL copied.")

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

        menu.addAction(act_open_file)
        menu.addAction(act_open_folder)
        menu.addSeparator()
        menu.addAction(act_copy)
        menu.addAction(act_redownload)
        menu.addSeparator()
        menu.addAction(act_remove)
        menu.exec(self.history_list.mapToGlobal(pos))

    def _open_history_item(self, item: QListWidgetItem):
        data = item.data(Qt.ItemDataRole.UserRole) or {}
        filepath = data.get("filepath", "")
        if filepath and Path(filepath).exists():
            open_path_in_os(Path(filepath))
        else:
            self.open_output_folder()

    def _open_history_folder(self, data: Dict[str, str]):
        filepath = data.get("filepath", "")
        if filepath and Path(filepath).parent.exists():
            open_path_in_os(Path(filepath).parent)
        else:
            self.open_output_folder()

    def _redownload_history_item(self, data: Dict[str, str]):
        url = data.get("url", "")
        if url:
            self.url_input.setText(url)
            self.start_or_enqueue_download()

    def _remove_history_item(self, data: Dict[str, str]):
        if data in self.history_items:
            self.history_items.remove(data)
            self._refresh_history_ui()
            self._save_config()

    def _choose_convert_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Media", str(Path.home()))
        if file_path:
            self.conv_input.setText(file_path)

    def _start_convert(self):
        path = self.conv_input.text().strip()
        if not path or not Path(path).is_file():
            return
        self.conv_btn.setEnabled(False)
        self.status_label.setText("Convirtiendo...")
        self.convert_worker = ConvertWorker(path, self.conv_preset_combo.currentData())
        self.convert_worker.finished_convert.connect(self._on_convert_finished)
        self.convert_worker.finished.connect(self.convert_worker.deleteLater)
        self.convert_worker.start()

    def _on_convert_finished(self, ok: bool, msg: str, out_path: str):
        self.conv_btn.setEnabled(True)
        self.status_label.setText(msg)
        self._append_log(msg)
        if not ok:
            QMessageBox.warning(self, "Conversor", msg)


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(create_app_icon())
    window = VideoDownloaderApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()