import os
import sys
import json
import math
import time
import random
import threading
from pathlib import Path

from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QRectF, QSize, QPointF
from PyQt5.QtGui import (
    QIcon, QPainter, QPainterPath, QColor, QPen, QBrush, QFont,
    QConicalGradient, QRadialGradient, QPixmap, QPolygonF
)
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLineEdit, QListWidget, QListWidgetItem, QLabel,
    QSlider, QMessageBox, QSplitter, QSizePolicy, QInputDialog
)

try:
    import vlc
except ImportError:
    vlc = None

_yt_dlp = None
_yt_dlp_tried = False
_np = None
_pyaudio = None
_audio_libs_tried = False

def load_yt_dlp():
    global _yt_dlp, _yt_dlp_tried
    if not _yt_dlp_tried:
        _yt_dlp_tried = True
        try:
            import yt_dlp
            _yt_dlp = yt_dlp
        except ImportError:
            _yt_dlp = None
    return _yt_dlp

def load_audio_libs():
    global _np, _pyaudio, _audio_libs_tried
    if not _audio_libs_tried:
        _audio_libs_tried = True
        try:
            import numpy
            import pyaudiowpatch
            _np, _pyaudio = numpy, pyaudiowpatch
        except ImportError:
            _np, _pyaudio = None, None
    return _np, _pyaudio

APP_NAME = "LucPlayList"
DATA_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / APP_NAME
LEGACY_DATA_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "Joi Audio"
PLAYLISTS_FILE = DATA_DIR / "playlists.json"
DATA_DIR.mkdir(parents=True, exist_ok=True)
if not PLAYLISTS_FILE.exists() and (LEGACY_DATA_DIR / "playlists.json").exists():
    try:
        PLAYLISTS_FILE.write_bytes(
            (LEGACY_DATA_DIR / "playlists.json").read_bytes())
    except OSError:
        pass

VOICE_FILE_NAME = "aviso_pulando.mp3"
ART_FILE_NAME = "DiscImg.png"
ICON_FILE_NAMES = ("icone.ico", "Playlist.ico")
MAX_FAILS_IN_A_ROW = 50
BARS = 36
DB_RANGE = 60.0
ACCENT = QColor(160, 80, 255)
BG = QColor(18, 16, 28)
PAUSE_TEXT = "❚❚"

def resource_path(name):
    base = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
    return str(Path(base) / name)

def find_asset(name):
    candidates = [Path(resource_path(name))]
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / name)
    candidates.append(Path(__file__).resolve().parent / name)
    candidates.append(DATA_DIR / name)
    candidates.append(LEGACY_DATA_DIR / name)
    for path in candidates:
        if path.exists():
            return path
    return None

_pencil_icon = None

def pencil_icon():
    global _pencil_icon
    if _pencil_icon is not None:
        return _pencil_icon
    color = QColor(232, 230, 240)
    pm = QPixmap(32, 32)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.translate(16, 16)
    p.rotate(45)
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(color))
    p.drawRoundedRect(QRectF(-3.5, -12, 7, 16), 1.5, 1.5)
    p.setBrush(QBrush(ACCENT))
    p.drawRect(QRectF(-3.5, -15, 7, 3.5))
    p.setBrush(QBrush(color))
    p.drawPolygon(QPolygonF([QPointF(-3.5, 4), QPointF(3.5, 4), QPointF(0, 11)]))
    p.end()
    _pencil_icon = QIcon(pm)
    return _pencil_icon

def format_ms(ms):
    if not ms or ms < 0:
        return "0:00"
    total = int(ms) // 1000
    return "%d:%02d" % (total // 60, total % 60)

DARK_STYLE = """
QMainWindow, QWidget {
    background: #12101c; color: #e8e6f0;
    font-family: "Segoe UI", sans-serif; font-size: 10pt;
}
QLineEdit {
    background: #1e1a30; border: 1px solid #352e52; border-radius: 8px;
    padding: 7px 10px; selection-background-color: #a050ff;
}
QLineEdit:focus { border: 1px solid #a050ff; }
QPushButton {
    background: #262040; border: 1px solid #352e52; border-radius: 8px;
    padding: 6px 12px;
}
QPushButton:hover { background: #332a58; border-color: #4b3f7d; }
QPushButton:pressed { background: #a050ff; color: white; }
QPushButton:checked { background: #4b2a80; border-color: #a050ff; color: white; }
QPushButton:disabled { color: #5c5878; background: #1a1729; border-color: #262040; }
QPushButton#play {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 #b570ff, stop:1 #7b2ff7);
    color: white; font-size: 12pt; min-width: 44px; border: none;
    border-radius: 10px;
}
QPushButton#play:hover { background: #c084ff; }
QPushButton#play:pressed { background: #7b2ff7; }
QListWidget {
    background: #181527; border: 1px solid #2a2545; border-radius: 10px;
    padding: 5px; outline: 0;
}
QListWidget::item { padding: 5px 7px; border-radius: 6px; }
QListWidget::item:hover { background: #262040; }
QListWidget::item:selected { background: #4b2a80; color: white; }
QSlider::groove:horizontal { height: 4px; background: #2a2545; border-radius: 2px; }
QSlider::sub-page:horizontal {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #7b2ff7, stop:1 #ff50c8);
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #e8e6f0; width: 12px; height: 12px; margin: -4px 0;
    border-radius: 6px;
}
QSlider::handle:horizontal:hover { background: #ffffff; }
QSlider::groove:horizontal:disabled { background: #211d33; }
QSlider::sub-page:horizontal:disabled { background: #352e52; }
QSlider::handle:horizontal:disabled { background: #4a4560; }
QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background: #a050ff; border-radius: 3px; }
QWidget#saved_row, QLabel#saved_name { background: transparent; }
QPushButton#edit_btn { background: transparent; border: none; padding: 0; }
QPushButton#edit_btn:hover { background: #332a58; border-radius: 4px; }
QLabel#now_playing { font-size: 11pt; font-weight: bold; color: #ffffff; }
QLabel#status { color: #9a95b5; font-size: 9pt; }
QLabel#time { color: #9a95b5; font-size: 9pt; }
QLabel#separator { color: #4b3f7d; font-size: 12pt; }
QScrollBar:vertical { background: transparent; width: 10px; }
QScrollBar::handle:vertical { background: #352e52; border-radius: 5px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: #4b3f7d; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; }
QMessageBox { background: #12101c; }
"""

class AudioMonitor(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self._stop_event = threading.Event()
        self.bands = [0.0] * BARS
        self.ok = False

    @staticmethod
    def _find_loopback(pyaudio, p):
        try:
            wasapi = p.get_host_api_info_by_type(pyaudio.paWASAPI)
        except OSError:
            return None
        default_out = p.get_device_info_by_index(wasapi["defaultOutputDevice"])
        loopbacks = list(p.get_loopback_device_info_generator())
        for lb in loopbacks:
            if default_out["name"] in lb["name"]:
                return lb
        return loopbacks[0] if loopbacks else None

    def run(self):
        np, pyaudio = load_audio_libs()
        if np is None:
            return
        p = None
        try:
            p = pyaudio.PyAudio()
            dev = self._find_loopback(pyaudio, p)
            if dev is None:
                return
            ch = max(1, int(dev["maxInputChannels"]))
            rate = int(dev["defaultSampleRate"])
            n = 2048
            stream = p.open(
                format=pyaudio.paInt16, channels=ch, rate=rate, input=True,
                input_device_index=dev["index"], frames_per_buffer=n,
            )
        except Exception:
            if p:
                p.terminate()
            return

        window = np.hanning(n).astype(np.float32)
        freqs = np.fft.rfftfreq(n, 1.0 / rate)
        edges = np.geomspace(40, min(16000, rate / 2 - 1), BARS + 1)
        starts = np.searchsorted(freqs, edges[:-1])
        ends = np.searchsorted(freqs, edges[1:])
        starts = np.minimum(starts, len(freqs) - 1)
        ends = np.clip(np.maximum(ends, starts + 1), 1, len(freqs))
        counts = (ends - starts).astype(np.float32)

        tilt = np.linspace(0.0, 10.0, BARS, dtype=np.float32)
        smooth = np.zeros(BARS, dtype=np.float32)
        peak_db = 60.0
        self.ok = True
        try:
            while not self._stop_event.is_set():
                data = stream.read(n, exception_on_overflow=False)
                s = np.frombuffer(data, dtype=np.int16)
                if ch > 1:
                    s = s[::ch]
                spec = np.abs(np.fft.rfft(s.astype(np.float32) * window))
                csum = np.concatenate(([0.0], np.cumsum(spec)))
                band_mag = (csum[ends] - csum[starts]) / counts
                db = 20.0 * np.log10(band_mag + 1e-6) + tilt

                peak_db = max(float(db.max()), peak_db - 0.25)
                floor = max(peak_db + 4.0 - DB_RANGE, 30.0)

                vals = np.clip((db - floor) / DB_RANGE, 0.0, 1.0) ** 1.5

                smooth = np.where(vals > smooth,
                                  0.4 * smooth + 0.6 * vals,
                                  smooth * 0.86)
                self.bands = smooth.tolist()
        except Exception:
            pass
        finally:
            self.ok = False
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                pass
            p.terminate()

    def stop(self):
        self._stop_event.set()

def _lerp_color(a, b, t):
    return QColor(
        int(a.red() + (b.red() - a.red()) * t),
        int(a.green() + (b.green() - a.green()) * t),
        int(a.blue() + (b.blue() - a.blue()) * t),
    )

class CdVisualizer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(200, 232)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        self.angle = 0.0
        self.phase = 0.0
        self.level = 0.0
        self.bass = 0.0
        self.bands = [0.0] * BARS
        self.peaks = [0.0] * BARS
        self.playing = False
        self.monitor = None
        self.timer = QTimer(self)
        self.timer.setInterval(42)
        self.timer.timeout.connect(self._tick)

        self._unit = []
        for i in range(BARS):
            ang = -math.pi / 2 + 2 * math.pi * i / BARS
            self._unit.append((math.cos(ang), math.sin(ang)))
        stops = [QColor(124, 47, 247), QColor(255, 80, 200), QColor(80, 200, 255)]
        self._bar_pens = []
        self._peak_pens = []
        for i in range(BARS):
            t = i / (BARS - 1)
            if t < 0.5:
                base = _lerp_color(stops[0], stops[1], t * 2)
            else:
                base = _lerp_color(stops[1], stops[2], (t - 0.5) * 2)
            pens = []
            for level in range(8):
                c = QColor(base)
                c.setAlphaF(0.25 + 0.75 * level / 7)
                pens.append(QPen(c, 3, Qt.SolidLine, Qt.RoundCap))
            self._bar_pens.append(pens)
            peak_c = _lerp_color(base, QColor(255, 255, 255), 0.45)
            self._peak_pens.append(QPen(peak_c, 3, Qt.SolidLine, Qt.RoundCap))

        self._cache_key = None
        self._cd_pixmap = None
        self._label_pixmap = None
        self._glow_pixmap = None

    def set_playing(self, on):
        self.playing = on
        if on:
            if self.monitor is None:
                np, _ = load_audio_libs()
                if np is not None:
                    self.monitor = AudioMonitor()
                    self.monitor.start()
            if not self.timer.isActive():
                self.timer.start()
        elif self.monitor is not None:
            self.monitor.stop()
            self.monitor = None

    def stop_all(self):
        self.playing = False
        if self.monitor is not None:
            self.monitor.stop()
            self.monitor = None

    def _tick(self):
        if self.playing:
            self.angle = (self.angle + 1.7) % 360
            self.phase += 0.42
            if self.monitor is not None and self.monitor.ok:
                self.bands = list(self.monitor.bands)
            else:

                wobble = 0.6 + 0.4 * math.sin(self.phase * 0.37 + 1.3)
                target = (0.45 + 0.55 * abs(math.sin(self.phase))) * wobble
                self.level += (target - self.level) * 0.35
                self.bands = [self.level * (0.5 + 0.5 * math.sin(
                    self.phase * 1.6 + i * 0.55)) for i in range(BARS)]
            bass = sum(self.bands[:6]) / 6.0
            self.bass += (bass - self.bass) * 0.4
        else:
            self.angle = (self.angle + 0.7) % 360
            self.bands = [b * 0.82 for b in self.bands]
            self.level *= 0.82
            self.bass *= 0.82
            if max(self.bands) < 0.02:
                self.bands = [0.0] * BARS
                self.peaks = [0.0] * BARS
                self.level = 0.0
                self.bass = 0.0
                self.timer.stop()
        peaks = self.peaks
        for i, amp in enumerate(self.bands):
            if amp > peaks[i]:
                peaks[i] = amp
            elif peaks[i] > 0:
                peaks[i] = max(0.0, peaks[i] - 0.008)
        self.update()

    def resizeEvent(self, event):
        self._cache_key = None
        super().resizeEvent(event)

    def _build_caches(self, diameter):
        dpr = self.devicePixelRatioF()
        px = max(2, int(diameter * dpr))
        self._cd_pixmap = self._draw_cd(px)
        self._cd_pixmap.setDevicePixelRatio(dpr)
        label_px = max(2, int(diameter * 0.60 * dpr))
        self._label_pixmap = self._draw_label(label_px)
        self._label_pixmap.setDevicePixelRatio(dpr)
        self._glow_pixmap = self._draw_glow(128)
        self._cache_key = (diameter, dpr)

    def _draw_cd(self, px):
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        c = px / 2.0
        r = c - max(1.0, px * 0.008)
        rect = QRectF(c - r, c - r, r * 2, r * 2)

        silver = QRadialGradient(c, c, r)
        silver.setColorAt(0.00, QColor(210, 215, 230))
        silver.setColorAt(0.35, QColor(240, 243, 250))
        silver.setColorAt(0.62, QColor(176, 184, 205))
        silver.setColorAt(0.85, QColor(226, 231, 244))
        silver.setColorAt(1.00, QColor(150, 158, 182))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(silver))
        p.drawEllipse(rect)

        rainbow = QConicalGradient(c, c, 0)
        for pos, col in (
            (0.00, QColor(255, 120, 200, 70)), (0.16, QColor(120, 220, 255, 70)),
            (0.33, QColor(140, 255, 190, 55)), (0.50, QColor(255, 230, 140, 60)),
            (0.66, QColor(255, 140, 140, 60)), (0.83, QColor(170, 140, 255, 70)),
            (1.00, QColor(255, 120, 200, 70)),
        ):
            rainbow.setColorAt(pos, col)
        p.setBrush(QBrush(rainbow))
        p.drawEllipse(rect)

        p.setBrush(Qt.NoBrush)
        for frac, alpha in ((0.97, 90), (0.90, 45), (0.80, 35), (0.70, 35),
                            (0.60, 45), (0.34, 80)):
            rr = r * frac
            p.setPen(QPen(QColor(90, 98, 125, alpha), max(1.0, px * 0.004)))
            p.drawEllipse(QRectF(c - rr, c - rr, rr * 2, rr * 2))

        p.setPen(QPen(QColor(255, 255, 255, 110), px * 0.05,
                      Qt.SolidLine, Qt.RoundCap))
        arc = QRectF(c - r * 0.78, c - r * 0.78, r * 1.56, r * 1.56)
        p.drawArc(arc, 35 * 16, 55 * 16)
        p.setPen(QPen(QColor(255, 255, 255, 60), px * 0.035,
                      Qt.SolidLine, Qt.RoundCap))
        p.drawArc(arc, 215 * 16, 45 * 16)

        font = QFont("Segoe UI", max(6, int(px * 0.045)))
        font.setBold(True)
        font.setLetterSpacing(QFont.AbsoluteSpacing, px * 0.01)
        p.setFont(font)
        p.setPen(QColor(70, 76, 100, 200))
        p.drawText(QRectF(0, c + r * 0.66, px, px * 0.12),
                   Qt.AlignHCenter | Qt.AlignTop, "LUCPLAYLIST")

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(105, 113, 140), max(1.0, px * 0.006)))
        p.drawEllipse(rect)
        p.end()
        return pm

    def _draw_label(self, px):
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        c = px / 2.0
        r = c - max(1.0, px * 0.01)

        path = QPainterPath()
        path.addEllipse(QRectF(c - r, c - r, r * 2, r * 2))
        p.setClipPath(path)

        art_path = find_asset(ART_FILE_NAME)
        art = QPixmap(str(art_path)) if art_path else QPixmap()
        if not art.isNull():

            side = min(art.width(), art.height())
            crop = int(side * 0.92)
            x = (art.width() - crop) // 2
            y = max(0, int(art.height() * 0.04))
            p.drawPixmap(QRectF(0, 0, px, px), art,
                         QRectF(x, y, crop, crop))
        else:
            grad = QRadialGradient(c, c * 0.8, r)
            grad.setColorAt(0.0, QColor(181, 112, 255))
            grad.setColorAt(1.0, QColor(90, 30, 160))
            p.fillRect(QRectF(0, 0, px, px), QBrush(grad))
            p.setPen(QColor(255, 255, 255, 220))
            p.setFont(QFont("Segoe UI", max(10, int(px * 0.34))))
            p.drawText(QRectF(0, 0, px, px), Qt.AlignCenter, "♪")
        p.setClipping(False)

        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(160, 80, 255, 200), max(1.5, px * 0.02)))
        p.drawEllipse(QRectF(c - r, c - r, r * 2, r * 2))
        hub = r * 0.14
        p.setPen(QPen(QColor(190, 197, 218), max(1.0, px * 0.018)))
        p.setBrush(QBrush(BG))
        p.drawEllipse(QRectF(c - hub, c - hub, hub * 2, hub * 2))
        ring = hub * 0.55
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(120, 128, 155), max(1.0, px * 0.012)))
        p.drawEllipse(QRectF(c - ring, c - ring, ring * 2, ring * 2))
        p.end()
        return pm

    @staticmethod
    def _draw_glow(px):
        pm = QPixmap(px, px)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        grad = QRadialGradient(px / 2, px / 2, px / 2)
        grad.setColorAt(0.0, QColor(160, 80, 255, 120))
        grad.setColorAt(0.55, QColor(160, 80, 255, 45))
        grad.setColorAt(1.0, QColor(160, 80, 255, 0))
        p.fillRect(QRectF(0, 0, px, px), QBrush(grad))
        p.end()
        return pm

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        diameter = min(w, h) - 58
        if diameter < 40:
            return
        if self._cache_key != (diameter, self.devicePixelRatioF()):
            self._build_caches(diameter)

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setRenderHint(QPainter.SmoothPixmapTransform, True)
        cx, cy = w / 2.0, h / 2.0
        radius = diameter / 2.0
        pulse = 1.0 + 0.02 * self.bass if self.playing else 1.0

        if self.bass > 0.01:
            glow = diameter * (1.55 + 0.25 * self.bass)
            p.setOpacity(0.25 + 0.6 * self.bass)
            p.drawPixmap(QRectF(cx - glow / 2, cy - glow / 2, glow, glow),
                         self._glow_pixmap, QRectF(0, 0, 128, 128))
            p.setOpacity(1.0)

        inner = radius * pulse + 5
        for i in range(BARS):
            amp = self.bands[i]
            if amp > 1.0:
                amp = 1.0
            elif amp < 0.0:
                amp = 0.0
            ux, uy = self._unit[i]
            length = 3 + 23 * amp
            p.setPen(self._bar_pens[i][int(amp * 7.99)])
            p.drawLine(QPointF(cx + ux * inner, cy + uy * inner),
                       QPointF(cx + ux * (inner + length),
                                cy + uy * (inner + length)))
            peak = self.peaks[i]
            if peak > 0.04:
                pr = inner + 3 + 23 * peak
                p.setPen(self._peak_pens[i])
                p.drawLine(QPointF(cx + ux * pr, cy + uy * pr),
                           QPointF(cx + ux * (pr + 2.5), cy + uy * (pr + 2.5)))

        label = diameter * 0.60
        p.save()
        p.translate(cx, cy)
        p.rotate(self.angle)
        p.scale(pulse, pulse)
        p.drawPixmap(QPointF(-radius, -radius), self._cd_pixmap)
        p.drawPixmap(QPointF(-label / 2, -label / 2), self._label_pixmap)
        p.restore()
        p.end()

class PlaylistWorker(QThread):
    tracks_ready = pyqtSignal(list)
    failed = pyqtSignal(str)

    def __init__(self, url):
        super().__init__()
        self.url = url

    def run(self):
        yt_dlp = load_yt_dlp()
        if yt_dlp is None:
            self.failed.emit("yt-dlp não está instalado. Veja o README.")
            return
        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "skip_download": True,
            "ignoreerrors": True,
            "playlistend": 500,
            "socket_timeout": 20,
        }
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=False)
            if not info:
                self.failed.emit("Não consegui ler essa playlist.")
                return
            entries = info.get("entries") or []
            tracks = []
            for entry in entries:
                if not entry:
                    continue
                video_id = entry.get("id")
                url = entry.get("url") or entry.get("webpage_url")
                if video_id and not (url and str(url).startswith("http")):
                    url = "https://www.youtube.com/watch?v=" + video_id
                if not url:
                    continue
                tracks.append({
                    "title": entry.get("title") or "Faixa sem título",
                    "url": url,
                    "id": video_id or "",
                    "duration": entry.get("duration"),
                })
            self.tracks_ready.emit(tracks)
        except Exception as exc:
            self.failed.emit(str(exc))

class AudioResolver(QThread):
    resolved = pyqtSignal(str, dict)
    failed = pyqtSignal(str)

    def __init__(self, track):
        super().__init__()
        self.track = track

    def run(self):
        yt_dlp = load_yt_dlp()
        if yt_dlp is None:
            self.failed.emit("yt-dlp não está instalado.")
            return
        try:
            opts = {

                "format": "bestaudio[abr<=128]/bestaudio/best",
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
                "skip_download": True,
                "socket_timeout": 20,
            }
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.track["url"], download=False)
            stream_url = info.get("url") if info else None
            if not stream_url:
                self.failed.emit("Não foi possível obter o endereço do áudio.")
                return
            self.resolved.emit(stream_url, info)
        except Exception as exc:
            self.failed.emit(str(exc))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        for icon_name in ICON_FILE_NAMES:
            icon_path = find_asset(icon_name)
            if icon_path:
                self.setWindowIcon(QIcon(str(icon_path)))
                break
        self.resize(850, 540)
        self.setMinimumSize(680, 420)

        self.tracks = []
        self.play_order = []
        self.current_index = -1
        self.worker = None
        self.resolver = None
        self.shuffle_enabled = False
        self.repeat_mode = 0
        self.shuffle_cycle_done = set()
        self.fail_streak = 0
        self.skip_pending = False
        self.skip_started = 0.0
        self._time_text = ""
        self.saved_playlists = self.load_playlists()

        self.instance = vlc.Instance("--no-video", "--quiet") if vlc else None
        self.player = self.instance.media_player_new() if self.instance else None
        self.voice_player = self.instance.media_player_new() if self.instance else None

        self.tick_timer = QTimer(self)
        self.tick_timer.setInterval(300)
        self.tick_timer.timeout.connect(self._on_tick)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(14, 14, 14, 12)
        layout.setSpacing(9)

        header = QHBoxLayout()
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Cole o link da playlist do YouTube...")
        self.load_btn = QPushButton("Carregar")
        self.save_btn = QPushButton("Salvar playlist")
        header.addWidget(self.url_input, 1)
        header.addWidget(self.load_btn)
        header.addWidget(self.save_btn)
        layout.addLayout(header)

        left = QWidget()
        left.setMinimumWidth(215)
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(8)
        self.playlist_list = QListWidget()
        self.disc = CdVisualizer()
        left_layout.addWidget(self.playlist_list, 1)
        left_layout.addWidget(self.disc, 0)

        self.track_list = QListWidget()

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left)
        splitter.addWidget(self.track_list)
        splitter.setStretchFactor(1, 1)
        splitter.setHandleWidth(7)
        splitter.setChildrenCollapsible(False)
        splitter.setSizes([245, 560])
        layout.addWidget(splitter, 1)

        self.now_label = QLabel("Nada tocando")
        self.now_label.setObjectName("now_playing")
        layout.addWidget(self.now_label)
        self.status_label = QLabel("Pronto. Cole uma playlist para começar.")
        self.status_label.setObjectName("status")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        controls = QHBoxLayout()
        controls.setSpacing(6)
        self.prev_btn = QPushButton("◀◀")
        self.prev_btn.setToolTip("Faixa anterior")
        self.play_btn = QPushButton("▶")
        self.play_btn.setObjectName("play")
        self.play_btn.setToolTip("Tocar / pausar")
        self.next_btn = QPushButton("▶▶")
        self.next_btn.setToolTip("Próxima faixa")
        self.stop_btn = QPushButton("■")
        self.stop_btn.setToolTip("Parar")
        self.shuffle_btn = QPushButton("Aleatório")
        self.shuffle_btn.setCheckable(True)
        self.shuffle_btn.setToolTip("Ordem aleatória sem repetir no ciclo")
        self.repeat_btn = QPushButton("Repetir: não")
        self.repeat_btn.setCheckable(True)
        self.repeat_btn.setToolTip("Repetir playlist / repetir faixa")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(65)
        self.volume_slider.setMaximumWidth(120)
        self.volume_slider.setToolTip("Volume")
        controls.addWidget(self.prev_btn)
        controls.addWidget(self.play_btn)
        controls.addWidget(self.next_btn)
        controls.addWidget(self.stop_btn)
        controls.addWidget(self.shuffle_btn)
        controls.addWidget(self.repeat_btn)
        self.progress = QSlider(Qt.Horizontal)
        self.progress.setRange(0, 1000)
        self.progress.setValue(0)
        self.progress.setToolTip("Progresso da música (arraste para pular)")
        self.progress.setEnabled(False)
        controls.addWidget(self.progress, 1)
        self.time_label = QLabel("0:00 / 0:00")
        self.time_label.setObjectName("time")
        controls.addWidget(self.time_label)
        separator = QLabel("|")
        separator.setObjectName("separator")
        controls.addWidget(separator)
        controls.addWidget(QLabel("Vol"))
        controls.addWidget(self.volume_slider)
        layout.addLayout(controls)

        self.setCentralWidget(root)

        self.load_btn.clicked.connect(self.load_playlist)
        self.url_input.returnPressed.connect(self.load_playlist)
        self.save_btn.clicked.connect(self.save_current_playlist)
        self.playlist_list.itemDoubleClicked.connect(self.open_saved_playlist)
        self.track_list.itemDoubleClicked.connect(self.play_selected)
        self.play_btn.clicked.connect(self.toggle_play)
        self.prev_btn.clicked.connect(self.previous_track)
        self.next_btn.clicked.connect(self.next_track)
        self.stop_btn.clicked.connect(self.stop)
        self.shuffle_btn.clicked.connect(self.toggle_shuffle)
        self.repeat_btn.clicked.connect(self.cycle_repeat)
        self.volume_slider.valueChanged.connect(self.set_volume)
        self.progress.sliderReleased.connect(self.seek_to_slider)

        self.refresh_saved_playlists()
        if not vlc:
            QMessageBox.warning(
                self, "VLC ausente",
                "O módulo python-vlc não foi encontrado. Instale python-vlc e "
                "o VLC de 32/64 bits correspondente."
            )

    def load_playlists(self):
        try:
            with open(PLAYLISTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def refresh_saved_playlists(self):
        self.playlist_list.clear()
        for i, p in enumerate(self.saved_playlists):
            item = QListWidgetItem()
            item.setSizeHint(QSize(0, 32))
            self.playlist_list.addItem(item)

            row = QWidget()
            row.setObjectName("saved_row")
            hl = QHBoxLayout(row)
            hl.setContentsMargins(8, 0, 4, 0)
            hl.setSpacing(4)

            name = QLabel(p.get("name") or p.get("url", "Playlist"))
            name.setObjectName("saved_name")
            name.setToolTip(p.get("url", ""))
            name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

            btn = QPushButton()
            btn.setObjectName("edit_btn")
            btn.setIcon(pencil_icon())
            btn.setIconSize(QSize(14, 14))
            btn.setFixedSize(24, 24)
            btn.setToolTip("Renomear")
            btn.clicked.connect(lambda _=False, idx=i: self.rename_saved_playlist(idx))

            hl.addWidget(name, 1)
            hl.addWidget(btn)
            self.playlist_list.setItemWidget(item, row)

    def persist_playlists(self):
        try:
            with open(PLAYLISTS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.saved_playlists, f, ensure_ascii=False, indent=2)
            return True
        except Exception as exc:
            self.status_label.setText("Não consegui salvar: " + str(exc))
            return False

    def rename_saved_playlist(self, index):
        if index < 0 or index >= len(self.saved_playlists):
            return
        entry = self.saved_playlists[index]
        current = entry.get("name") or entry.get("url", "")
        new_name, ok = QInputDialog.getText(
            self, APP_NAME, "Novo nome para esta playlist:", QLineEdit.Normal, current
        )
        new_name = new_name.strip()
        if not ok or not new_name:
            return
        entry["name"] = new_name[:70]
        if self.persist_playlists():
            self.status_label.setText("Playlist renomeada.")
        self.refresh_saved_playlists()

    def load_playlist(self):
        url = self.url_input.text().strip()
        if not url:
            QMessageBox.information(self, APP_NAME, "Cole um link de playlist.")
            return
        self.load_btn.setEnabled(False)
        self.status_label.setText("Lendo playlist...")
        self.worker = PlaylistWorker(url)
        self.worker.tracks_ready.connect(self.on_tracks_ready)
        self.worker.failed.connect(self.on_failed)
        self.worker.finished.connect(lambda: self.load_btn.setEnabled(True))
        self.worker.start()

    def on_tracks_ready(self, tracks):
        self.tracks = tracks
        self.shuffle_cycle_done = set()
        self.current_index = -1
        self.fail_streak = 0
        self.build_play_order()
        self.track_list.clear()
        for i, track in enumerate(tracks):
            text = "%03d  %s" % (i + 1, track["title"])
            if track.get("duration"):
                text += "  ·  " + format_ms(track["duration"] * 1000)
            self.track_list.addItem(text)
        self.status_label.setText("%d faixas carregadas." % len(tracks))

    def on_failed(self, message):
        self.status_label.setText("Erro: " + message)
        QMessageBox.warning(self, APP_NAME, message)

    def save_current_playlist(self):
        url = self.url_input.text().strip()
        if not url:
            self.status_label.setText("Cole o link da playlist antes de salvar.")
            return
        if any(p.get("url") == url for p in self.saved_playlists):
            self.status_label.setText("Esse link já está salvo na lista.")
            return
        default = self.tracks[0]["title"][:70] if self.tracks else "Nova playlist"
        name, ok = QInputDialog.getText(
            self, APP_NAME, "Nome para esta playlist:", QLineEdit.Normal, default
        )
        if not ok:
            return
        name = name.strip() or default
        self.saved_playlists.append({"name": name[:70], "url": url})
        if self.persist_playlists():
            self.status_label.setText("Link da playlist salvo.")
        self.refresh_saved_playlists()

    def open_saved_playlist(self, item):
        index = self.playlist_list.row(item)
        if index < 0 or index >= len(self.saved_playlists):
            return
        self.url_input.setText(self.saved_playlists[index]["url"])
        self.load_playlist()

    def build_play_order(self, keep_current=False):
        count = len(self.tracks)
        if not count:
            self.play_order = []
            return
        if self.shuffle_enabled:
            remaining = [i for i in range(count) if i not in self.shuffle_cycle_done]
            if keep_current and self.current_index >= 0:
                remaining = [i for i in remaining if i != self.current_index]
            random.shuffle(remaining)
            if keep_current and self.current_index >= 0:
                self.play_order = [self.current_index] + remaining
            else:
                self.play_order = remaining
        else:
            self.play_order = list(range(count))

    def toggle_shuffle(self):
        self.shuffle_enabled = not self.shuffle_enabled
        self.shuffle_btn.setChecked(self.shuffle_enabled)
        self.shuffle_cycle_done = set()
        self.build_play_order(keep_current=True)
        self.status_label.setText(
            "Aleatório ligado: ordem sem repetir no ciclo."
            if self.shuffle_enabled else "Aleatório desligado: ordem original."
        )

    def cycle_repeat(self):
        self.repeat_mode = (self.repeat_mode + 1) % 3
        labels = ["Repetir: não", "Repetir: tudo", "Repetir: uma"]
        self.repeat_btn.setText(labels[self.repeat_mode])
        self.repeat_btn.setChecked(self.repeat_mode > 0)

    def play_selected(self, item=None):
        index = self.track_list.currentRow()
        if index < 0:
            return
        self.play_track(index)

    def play_track(self, index):
        if not self.player or index < 0 or index >= len(self.tracks):
            return
        self.cancel_voice()

        self.current_index = index
        if self.shuffle_enabled:
            self.shuffle_cycle_done.add(index)
            self.build_play_order(keep_current=True)
        self.play_btn.setEnabled(False)
        title = self.tracks[index]["title"]
        self.now_label.setText(title)
        self.status_label.setText("Resolvendo áudio...")
        self.resolver = AudioResolver(self.tracks[index])
        self.resolver.resolved.connect(self.on_resolved)
        self.resolver.failed.connect(self.on_track_failed)
        self.resolver.finished.connect(lambda: self.play_btn.setEnabled(True))
        self.resolver.start()

    def on_resolved(self, stream_url, info):
        self.fail_streak = 0
        media = self.instance.media_new(stream_url)
        self.player.set_media(media)
        self.player.audio_set_volume(self.volume_slider.value())
        self.player.play()
        title = info.get("title") or self.tracks[self.current_index]["title"]
        self.now_label.setText(title)
        self.status_label.setText("Tocando.")
        self.track_list.setCurrentRow(self.current_index)
        self.play_btn.setText(PAUSE_TEXT)
        self.disc.set_playing(True)
        self.tick_timer.start()

    def on_track_failed(self, message):
        self.fail_streak += 1
        if self.player:
            self.player.stop()
        self.disc.set_playing(False)
        title = self.tracks[self.current_index]["title"]\
            if 0 <= self.current_index < len(self.tracks) else ""

        if self.fail_streak >= min(MAX_FAILS_IN_A_ROW, max(1, len(self.tracks))):
            self.stop()
            self.status_label.setText("Parei: várias faixas seguidas estão indisponíveis.")
            self.fail_streak = 0
            return

        self.status_label.setText(
            "Link não encontrado para esta música, pulando para a próxima: " + title
        )
        self.play_btn.setText("▶")

        voice = find_asset(VOICE_FILE_NAME)
        if self.voice_player and voice:
            self.voice_player.set_media(self.instance.media_new(str(voice)))
            self.voice_player.audio_set_volume(self.volume_slider.value())
            self.voice_player.play()
            self.skip_pending = True
            self.skip_started = time.monotonic()
            self.tick_timer.start()
        else:
            self.next_track(automatic=False)

    def cancel_voice(self):
        self.skip_pending = False
        if self.voice_player:
            self.voice_player.stop()

    def toggle_play(self):
        if not self.player:
            return
        if self.current_index < 0:
            row = self.track_list.currentRow()
            self.play_track(row if row >= 0 else 0)
            return
        state = self.player.get_state()
        if state == vlc.State.Playing:
            self.player.pause()
            self.play_btn.setText("▶")
            self.disc.set_playing(False)
            self.status_label.setText("Pausado.")
            if not self.skip_pending:
                self.tick_timer.stop()
        elif state == vlc.State.Paused:
            self.player.pause()
            self.play_btn.setText(PAUSE_TEXT)
            self.disc.set_playing(True)
            self.status_label.setText("Tocando.")
            self.tick_timer.start()
        else:
            self.play_track(self.current_index)

    def next_track(self, automatic=False):
        if not self.tracks:
            return
        if self.repeat_mode == 2 and automatic:
            self.play_track(self.current_index)
            return

        if self.shuffle_enabled:
            remaining = [i for i in range(len(self.tracks))
                         if i not in self.shuffle_cycle_done]
            if not remaining:
                if self.repeat_mode == 1:
                    self.shuffle_cycle_done = set()
                    remaining = list(range(len(self.tracks)))
                    random.shuffle(remaining)
                else:
                    self.stop()
                    self.status_label.setText("Fim da playlist.")
                    return
            next_index = random.choice(remaining)
        else:
            next_index = self.current_index + 1
            if next_index >= len(self.tracks):
                if self.repeat_mode == 1:
                    next_index = 0
                else:
                    self.stop()
                    self.status_label.setText("Fim da playlist.")
                    return
        self.play_track(next_index)

    def previous_track(self):
        if not self.tracks:
            return
        if self.shuffle_enabled:
            try:
                pos = self.play_order.index(self.current_index)
                prev_index = self.play_order[pos - 1] if pos > 0 else self.current_index
            except (ValueError, IndexError):
                prev_index = self.current_index
        else:
            prev_index = self.current_index - 1
            if prev_index < 0:
                prev_index = len(self.tracks) - 1 if self.repeat_mode == 1 else 0
        self.play_track(prev_index)

    def stop(self):
        self.cancel_voice()
        if self.player:
            self.player.stop()
        self.tick_timer.stop()
        self.play_btn.setText("▶")
        self.disc.set_playing(False)
        self.progress.setEnabled(False)
        self.progress.setValue(0)
        self._set_time_text("0:00 / 0:00")
        self.now_label.setText("Nada tocando")
        self.status_label.setText("Parado.")

    def _set_time_text(self, text):
        if text != self._time_text:
            self._time_text = text
            self.time_label.setText(text)

    def _on_tick(self):
        if not self.player or self.current_index < 0:
            self.tick_timer.stop()
            return

        if self.skip_pending:
            state = self.voice_player.get_state() if self.voice_player\
                else vlc.State.Ended
            elapsed = time.monotonic() - self.skip_started
            if state in (vlc.State.Ended, vlc.State.Error, vlc.State.Stopped)\
                    or elapsed > 20:
                self.skip_pending = False
                if self.voice_player:
                    self.voice_player.stop()
                self.next_track(automatic=False)
            return

        state = self.player.get_state()
        if state == vlc.State.Ended:
            self.player.stop()
            self.disc.set_playing(False)
            self.next_track(automatic=True)
            return
        if state == vlc.State.Error:
            self.on_track_failed("erro de reprodução")
            return

        active = state in (vlc.State.Playing, vlc.State.Paused)
        if self.progress.isEnabled() != active:
            self.progress.setEnabled(active)
        if not active or self.progress.isSliderDown():
            return
        pos = self.player.get_position()
        if pos >= 0:
            value = int(pos * 1000)
            if value != self.progress.value():
                self.progress.setValue(value)
        self._set_time_text("%s / %s" % (
            format_ms(self.player.get_time()),
            format_ms(self.player.get_length()),
        ))

    def seek_to_slider(self):
        if self.player and self.current_index >= 0:
            self.player.set_position(self.progress.value() / 1000.0)
            length = self.player.get_length()
            if length > 0:
                self._set_time_text("%s / %s" % (
                    format_ms(length * self.progress.value() / 1000.0),
                    format_ms(length),
                ))

    def set_volume(self, value):
        if self.player:
            self.player.audio_set_volume(value)
        if self.voice_player:
            self.voice_player.audio_set_volume(value)

    def closeEvent(self, event):
        self.cancel_voice()
        self.tick_timer.stop()
        if self.player:
            self.player.stop()
        self.disc.stop_all()
        event.accept()

def main():
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
