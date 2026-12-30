"""Hub-Bar v1.0.0 - taskbar_trigger.py
Compact glass trigger 158x40 in taskbar, hover/click/double-click, Alt-drag.
"""
import ctypes
import math
import time
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QRectF
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPainterPath, QMouseEvent
from PyQt6.QtWidgets import QWidget, QMenu, QApplication
from ui_styles import get_theme


try:
    _user32 = ctypes.windll.user32
    _HWND_TOPMOST = -1
    _SWP_NOMOVE = 0x0002
    _SWP_NOSIZE = 0x0001
    _SWP_SHOWWINDOW = 0x0040
except Exception:
    _user32 = None
    _HWND_TOPMOST = -1
    _SWP_NOMOVE = 0x0002
    _SWP_NOSIZE = 0x0001
    _SWP_SHOWWINDOW = 0x0040


class TaskbarTrigger(QWidget):
    toggle_widgets = pyqtSignal()
    open_widgets_hover = pyqtSignal()
    open_full_mode = pyqtSignal()
    open_settings_requested = pyqtSignal()
    exit_requested = pyqtSignal()
    reset_position_requested = pyqtSignal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(158, 40)
        self.weather = {
            "temperature": 0,
            "description": "Облачно",
            "icon": "cloud",
            "formatted_temp": "0°C",
        }
        self.timer_remaining = None
        self.timer_total = None
        self.is_widgets_open = False
        self.pulse_phase = 0.0
        self._hover_timer = QTimer(self)
        self._hover_timer.setSingleShot(True)
        self._hover_timer.setInterval(200)
        self._hover_timer.timeout.connect(self._on_hover_timeout)
        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(50)
        self._pulse_timer.timeout.connect(self._on_pulse)
        self._pulse_timer.start()
        self._topmost_timer = QTimer(self)
        self._topmost_timer.setInterval(400)
        self._topmost_timer.timeout.connect(self._enforce_topmost)
        self._topmost_timer.start()
        self._dragging = False
        self._drag_offset = 0
        self.position_trigger()
        self.show()

    def position_trigger(self):
        screen = QApplication.primaryScreen()
        if screen is None:
            self.move(8, 900)
            return
        available = screen.availableGeometry()
        full = screen.geometry()
        taskbar_height = full.height() - available.height()
        if taskbar_height <= 0:
            taskbar_height = 48
        y = available.bottom() + (taskbar_height - 40) // 2
        x = int(self.config.get("trigger_x", 8)) if self.config else 8
        if x < 0:
            x = 0
        if x > full.width() - 170:
            x = 8
        self.move(x, y)
        self._enforce_topmost()

    def _enforce_topmost(self):
        if _user32 is None:
            return
        try:
            hwnd = int(self.winId())
            flags = _SWP_NOMOVE | _SWP_NOSIZE | _SWP_SHOWWINDOW
            _user32.SetWindowPos(hwnd, _HWND_TOPMOST, 0, 0, 0, 0, flags)
        except Exception as exc:
            print(f"SetWindowPos error: {exc}")

    def set_weather(self, data):
        if isinstance(data, dict):
            self.weather = data
            self.update()

    def set_timer_state(self, remaining, total):
        self.timer_remaining = remaining
        self.timer_total = total
        self.update()

    def set_widgets_open(self, opened):
        self.is_widgets_open = bool(opened)
        self.update()

    def _on_pulse(self):
        self.pulse_phase += 0.12
        if self.pulse_phase > 6.28:
            self.pulse_phase = 0.0
        self.update()

    def _on_hover_timeout(self):
        if not self.is_widgets_open:
            self.open_widgets_hover.emit()

    def enterEvent(self, event):
        super().enterEvent(event)
        self._hover_timer.start(200)

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self._hover_timer.stop()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            alt_down = event.modifiers() & Qt.KeyboardModifier.AltModifier
            locked = self.config.locked_trigger if self.config else False
            if alt_down and not locked:
                self._dragging = True
                self._drag_offset = event.position().x()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            new_x = self.x() + int(event.position().x() - self._drag_offset)
            if new_x < 0:
                new_x = 0
            screen = QApplication.primaryScreen()
            if screen is not None:
                max_x = screen.geometry().width() - 170
                if new_x > max_x:
                    new_x = max_x
            self.move(new_x, self.y())
            if self.config:
                self.config.set("trigger_x", new_x)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._dragging and event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle_widgets.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_full_mode.emit()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_full = menu.addAction("Открыть Full Mode")
        act_widgets = menu.addAction("Панель виджетов")
        act_settings = menu.addAction("Настройки")
        act_reset = menu.addAction("Сбросить позицию")
        act_exit = menu.addAction("Выход")
        chosen = menu.exec(event.globalPos())
        if chosen == act_full:
            self.open_full_mode.emit()
        elif chosen == act_widgets:
            self.toggle_widgets.emit()
        elif chosen == act_settings:
            self.open_settings_requested.emit()
        elif chosen == act_reset:
            if self.config:
                self.config.set("trigger_x", 8)
            self.position_trigger()
            self.reset_position_requested.emit()
        elif chosen == act_exit:
            self.exit_requested.emit()
        event.accept()

    def _draw_weather_icon(self, painter, cx, cy, icon_type, theme):
        accent = QColor(theme["accent"])
        glow = QColor(theme["glow"])
        painter.save()
        painter.setPen(QPen(glow, 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        if icon_type == "sun":
            painter.setBrush(QBrush(accent))
            painter.drawEllipse(int(cx - 5), int(cy - 5), 10, 10)
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                x1 = cx + math.cos(rad) * 8
                y1 = cy + math.sin(rad) * 8
                x2 = cx + math.cos(rad) * 11
                y2 = cy + math.sin(rad) * 11
                painter.drawLine(int(x1), int(y1), int(x2), int(y2))
        elif icon_type == "cloud_sun":
            painter.setBrush(QBrush(accent))
            painter.drawEllipse(int(cx - 8), int(cy - 8), 8, 8)
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(int(cx - 4), int(cy + 1), 14, 8)
            painter.drawEllipse(int(cx + 1), int(cy - 2), 10, 8)
        elif icon_type == "rain":
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(int(cx - 7), int(cy - 6), 14, 8)
            painter.drawEllipse(int(cx - 3), int(cy - 9), 9, 8)
            painter.setPen(QPen(accent, 1.4))
            for dx in (-5, 0, 5):
                painter.drawLine(int(cx + dx), int(cy + 4), int(cx + dx - 2), int(cy + 9))
        elif icon_type == "snow":
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(int(cx - 7), int(cy - 6), 14, 8)
            painter.drawEllipse(int(cx - 3), int(cy - 9), 9, 8)
            painter.setPen(QPen(QColor("#FFFFFF"), 1.4))
            for dx, dy in ((-4, 6), (0, 8), (4, 6)):
                painter.drawEllipse(int(cx + dx - 1), int(cy + dy - 1), 3, 3)
        elif icon_type == "fog":
            painter.setPen(QPen(glow, 1.6))
            for dy in (-4, 0, 4):
                painter.drawLine(int(cx - 9), int(cy + dy), int(cx + 9), int(cy + dy))
        elif icon_type == "storm":
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(int(cx - 7), int(cy - 6), 14, 8)
            painter.setPen(QPen(QColor("#FDE68A"), 1.6))
            painter.drawLine(int(cx + 1), int(cy + 2), int(cx - 2), int(cy + 8))
            painter.drawLine(int(cx - 2), int(cy + 8), int(cx + 2), int(cy + 8))
            painter.drawLine(int(cx + 2), int(cy + 8), int(cx - 1), int(cy + 12))
        else:
            painter.setBrush(QBrush(glow))
            painter.drawEllipse(int(cx - 7), int(cy - 5), 14, 9)
            painter.drawEllipse(int(cx - 3), int(cy - 8), 9, 8)
        painter.restore()

    def paintEvent(self, event):
        theme_name = self.config.theme if self.config else "deep_cyber"
        theme = get_theme(theme_name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        path = QPainterPath()
        path.addRoundedRect(QRectF(rect), 8, 8)
        painter.setClipPath(path)
        card = QColor(theme["card"])
        card.setAlpha(235)
        painter.setBrush(QBrush(card))
        painter.setPen(QPen(QColor(theme["border"]), 1))
        painter.drawRoundedRect(rect, 8, 8)
        painter.setPen(QPen(QColor(theme["glow"]), 1))
        painter.drawLine(2, 1, rect.width() - 2, 1)
        icon_type = self.weather.get("icon", "cloud") if isinstance(self.weather, dict) else "cloud"
        self._draw_weather_icon(painter, 22, 20, icon_type, theme)
        temp_text = self.weather.get("formatted_temp", "0°C") if isinstance(self.weather, dict) else "0°C"
        if "°" not in str(temp_text):
            try:
                temp_text = f"{float(self.weather.get('temperature', 0)):.0f}°C"
            except Exception:
                temp_text = "0°C"
        desc = self.weather.get("description", "Облачно") if isinstance(self.weather, dict) else "Облачно"
        painter.setPen(QPen(QColor(theme["text"]), 1))
        font_temp = QFont("Segoe UI", 11)
        font_temp.setBold(True)
        painter.setFont(font_temp)
        painter.drawText(40, 19, str(temp_text))
        painter.setPen(QPen(QColor(theme["text2"]), 1))
        font_desc = QFont("Segoe UI", 7)
        painter.setFont(font_desc)
        painter.drawText(40, 32, str(desc)[:14])
        painter.setPen(QPen(QColor(theme["border"]), 1))
        painter.drawLine(112, 8, 112, 32)
        if self.timer_remaining is not None:
            remaining = int(self.timer_remaining)
            minutes = remaining // 60
            seconds = remaining % 60
            timer_text = f"{minutes:02d}:{seconds:02d}"
            painter.setPen(QPen(QColor(theme["accent"]), 1))
            font_timer = QFont("Consolas", 9)
            font_timer.setBold(True)
            painter.setFont(font_timer)
            painter.drawText(118, 24, timer_text)
        else:
            cat_enabled = self.config.enable_hub_cat if self.config else True
            if cat_enabled:
                painter.setPen(QPen(QColor(theme["accent"]), 1.4))
                painter.setBrush(QBrush(QColor(theme["card2"])))
                painter.drawEllipse(126, 12, 16, 14)
                painter.drawPolygon(
                    QColor(theme["card2"]), QColor(theme["card2"]), QColor(theme["card2"])
                ) if False else None
                painter.setBrush(QBrush(QColor(theme["accent"])))
                painter.drawEllipse(131, 17, 2, 2)
                painter.drawEllipse(136, 17, 2, 2)
                painter.setPen(QPen(QColor(theme["glow"]), 1))
                painter.drawLine(134, 21, 135, 21)
            else:
                pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)
                radius = 4 + pulse * 1.5
                dot_color = QColor(theme["accent"])
                dot_color.setAlpha(int(140 + pulse * 115))
                painter.setBrush(QBrush(dot_color))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(int(134 - radius), int(20 - radius), int(radius * 2), int(radius * 2))
        painter.end()