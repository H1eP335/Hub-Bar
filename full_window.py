"""Hub-Bar v1.0.0 - full_window.py
Full Mode 1120x740, sidebar, Bento overview, Time Hub, Weather chart,
Playground 220 particles, Hub Cat, Settings.
"""
import math
import random
from datetime import datetime, date, timedelta
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QPoint, QRect
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPainterPath, QMouseEvent
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QStackedWidget, QTabWidget, QListWidget, QListWidgetItem, QLineEdit,
    QTimeEdit, QDateEdit, QProgressBar, QSlider, QComboBox, QCheckBox,
    QScrollArea, QApplication,
)
from ui_styles import get_theme, build_stylesheet, THEMES
from config_manager import ALL_CARDS, CARD_TITLES


try:
    import winsound
    _HAS_WINSOUND = True
except Exception:
    winsound = None
    _HAS_WINSOUND = False


CAT_COLORS = {
    "cyber_black": {"name": "Кибер-чёрный", "body": "#1E293B", "eye": "#48A9FF", "belly": "#334155"},
    "ginger": {"name": "Рыжий", "body": "#F59E0B", "eye": "#FEF3C7", "belly": "#FBBF24"},
    "siamese": {"name": "Сиамский", "body": "#E7E5E4", "eye": "#38BDF8", "belly": "#F5F5F4"},
    "white": {"name": "Белый снежок", "body": "#F8FAFC", "eye": "#0EA5E9", "belly": "#FFFFFF"},
}
CAT_ACCESSORIES = {
    "none": "Без аксессуара",
    "collar": "Неоновый ошейник",
    "glasses": "Очки",
    "headphones": "Наушники",
    "crown": "Корона",
}
WORLD_CITIES = [
    ("Нижнекамск", 3),
    ("Москва", 3),
    ("Лондон", 0),
    ("Берлин", 1),
    ("Нью-Йорк", -5),
    ("Лос-Анджелес", -8),
    ("Токио", 9),
    ("Дубай", 4),
]


class AnalogClockWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(220, 220)
        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self.update)
        self._timer.start()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cx = self.width() // 2
        cy = self.height() // 2
        radius = 100
        painter.setBrush(QBrush(QColor("#0F172A")))
        painter.setPen(QPen(QColor("#48A9FF"), 2))
        painter.drawEllipse(cx - radius, cy - radius, radius * 2, radius * 2)
        for hour in range(12):
            angle = math.radians(hour * 30 - 90)
            x1 = cx + math.cos(angle) * (radius - 12)
            y1 = cy + math.sin(angle) * (radius - 12)
            x2 = cx + math.cos(angle) * (radius - 4)
            y2 = cy + math.sin(angle) * (radius - 4)
            painter.setPen(QPen(QColor("#E2E8F0"), 2))
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))
        now = datetime.now()
        sec_angle = math.radians(now.second * 6 - 90)
        min_angle = math.radians((now.minute + now.second / 60) * 6 - 90)
        hour_angle = math.radians(((now.hour % 12) + now.minute / 60) * 30 - 90)
        painter.setPen(QPen(QColor("#F2F6FC"), 4))
        painter.drawLine(cx, cy, int(cx + math.cos(hour_angle) * 55), int(cy + math.sin(hour_angle) * 55))
        painter.setPen(QPen(QColor("#48A9FF"), 3))
        painter.drawLine(cx, cy, int(cx + math.cos(min_angle) * 80), int(cy + math.sin(min_angle) * 80))
        painter.setPen(QPen(QColor("#F59E0B"), 1.5))
        painter.drawLine(cx, cy, int(cx + math.cos(sec_angle) * 88), int(cy + math.sin(sec_angle) * 88))
        painter.setBrush(QBrush(QColor("#75C8FF")))
        painter.drawEllipse(cx - 5, cy - 5, 10, 10)
        painter.end()


class WeatherChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(220)
        self.hourly = []

    def set_hourly(self, hourly):
        self.hourly = list(hourly)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(QBrush(QColor("#0B1220")))
        painter.setPen(QPen(QColor("#1E3A5F"), 1))
        painter.drawRoundedRect(self.rect(), 12, 12)
        if len(self.hourly) < 2:
            painter.setPen(QPen(QColor("#8496AC"), 1))
            painter.setFont(QFont("Segoe UI", 11))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Нет данных прогноза")
            painter.end()
            return
        temps = [float(item.get("temp", 0)) for item in self.hourly]
        min_temp = min(temps)
        max_temp = max(temps)
        span = max(1.0, max_temp - min_temp)
        width = self.width() - 40
        height = self.height() - 60
        points = []
        for idx, temp in enumerate(temps):
            x = 20 + (width * idx) / max(1, len(temps) - 1)
            y = 20 + height - ((temp - min_temp) / span) * height
            points.append(QPoint(int(x), int(y)))
        painter.setPen(QPen(QColor("#00F0FF"), 2.5))
        for i in range(len(points) - 1):
            painter.drawLine(points[i], points[i + 1])
        for idx, point in enumerate(points):
            painter.setBrush(QBrush(QColor("#75C8FF")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(point.x() - 3, point.y() - 3, 6, 6)
            if idx % 4 == 0:
                painter.setPen(QPen(QColor("#F2F6FC"), 1))
                painter.setFont(QFont("Consolas", 8))
                painter.drawText(point.x() - 12, point.y() - 8, f"{temps[idx]:.0f}°")
                time_text = str(self.hourly[idx].get("time", ""))[11:16]
                painter.setPen(QPen(QColor("#8496AC"), 1))
                painter.drawText(point.x() - 12, self.height() - 8, time_text)
        painter.end()


class PlaygroundWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(380)
        self.mode = "attract"
        self.force = 1.0
        self.color_mode = "neon"
        self.particles = []
        self.ripples = []
        self.mouse_pos = QPoint(200, 200)
        self._init_particles()
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def _init_particles(self):
        self.particles = []
        for _ in range(220):
            self.particles.append({
                "x": random.uniform(20, 600),
                "y": random.uniform(20, 340),
                "vx": random.uniform(-1.2, 1.2),
                "vy": random.uniform(-1.2, 1.2),
                "size": random.uniform(2, 5),
                "hue": random.randint(0, 360),
            })

    def showEvent(self, event):
        super().showEvent(event)
        if not self._timer.isActive():
            self._timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self._timer.stop()

    def set_mode(self, mode):
        self.mode = mode

    def set_force(self, value):
        self.force = float(value) / 10.0

    def set_color_mode(self, mode):
        self.color_mode = mode

    def mouseMoveEvent(self, event):
        self.mouse_pos = event.position().toPoint()
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        self.ripples.append({"x": event.position().x(), "y": event.position().y(), "r": 5, "life": 40})
        super().mousePressEvent(event)

    def _tick(self):
        width = max(100, self.width())
        height = max(100, self.height())
        mx = self.mouse_pos.x()
        my = self.mouse_pos.y()
        for particle in self.particles:
            dx = mx - particle["x"]
            dy = my - particle["y"]
            dist = math.hypot(dx, dy) + 1
            if self.mode == "attract":
                particle["vx"] += (dx / dist) * 0.08 * self.force
                particle["vy"] += (dy / dist) * 0.08 * self.force
            elif self.mode == "black_hole":
                if dist < 180:
                    particle["vx"] += (dx / dist) * 0.25 * self.force
                    particle["vy"] += (dy / dist) * 0.25 * self.force
                if dist < 18:
                    particle["x"] = random.uniform(20, width - 20)
                    particle["y"] = random.uniform(20, height - 20)
                    particle["vx"] = 0
                    particle["vy"] = 0
            elif self.mode == "gravity":
                particle["vy"] += 0.12 * self.force
            elif self.mode == "ripple":
                for ripple in self.ripples:
                    rdx = particle["x"] - ripple["x"]
                    rdy = particle["y"] - ripple["y"]
                    rdist = math.hypot(rdx, rdy) + 1
                    if abs(rdist - ripple["r"]) < 24:
                        particle["vx"] += (rdx / rdist) * 0.6 * self.force
                        particle["vy"] += (rdy / rdist) * 0.6 * self.force
            particle["vx"] *= 0.96
            particle["vy"] *= 0.96
            particle["x"] += particle["vx"]
            particle["y"] += particle["vy"]
            if particle["x"] < 4 or particle["x"] > width - 4:
                particle["vx"] *= -1
                particle["x"] = max(4, min(width - 4, particle["x"]))
            if particle["y"] < 4 or particle["y"] > height - 4:
                particle["vy"] *= -1
                particle["y"] = max(4, min(height - 4, particle["y"]))
        new_ripples = []
        for ripple in self.ripples:
            ripple["r"] += 6
            ripple["life"] -= 1
            if ripple["life"] > 0:
                new_ripples.append(ripple)
        self.ripples = new_ripples
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(QBrush(QColor("#050B14")))
        painter.setPen(QPen(QColor("#122540"), 1))
        painter.drawRoundedRect(self.rect(), 12, 12)
        for ripple in self.ripples:
            painter.setPen(QPen(QColor("#00F0FF"), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(int(ripple["x"] - ripple["r"]), int(ripple["y"] - ripple["r"]), int(ripple["r"] * 2), int(ripple["r"] * 2))
        for particle in self.particles:
            if self.color_mode == "amber":
                color = QColor("#F59E0B")
            elif self.color_mode == "mono":
                color = QColor("#E2E8F0")
            else:
                color = QColor.fromHsv(particle["hue"], 200, 255)
            color.setAlpha(220)
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            size = particle["size"]
            painter.drawEllipse(int(particle["x"] - size), int(particle["y"] - size), int(size * 2), int(size * 2))
        painter.setPen(QPen(QColor("#8496AC"), 1))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(12, 20, f"Режим: {self.mode}  •  Частиц: 220  •  Сила: {self.force:.1f}")
        painter.end()


class CatWidget(QWidget):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setMinimumHeight(380)
        self.eye_dx = 0.0
        self.eye_dy = 0.0
        self.blink_counter = 0
        self.tail_angle = 0.0
        self.hearts = []
        self.ball = None
        self.laser_mode = False
        self.mouse_pos = QPoint(200, 200)
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def throw_ball(self):
        self.ball = {"x": 60.0, "y": 60.0, "vx": 4.0, "vy": 3.0}

    def set_laser_mode(self, enabled):
        self.laser_mode = bool(enabled)

    def _is_sleeping(self):
        hour = datetime.now().hour
        return 1 <= hour < 7

    def _tick(self):
        self.blink_counter += 1
        self.tail_angle += 0.06
        if self.ball is not None:
            width = max(100, self.width())
            height = max(100, self.height())
            self.ball["x"] += self.ball["vx"]
            self.ball["y"] += self.ball["vy"]
            if self.ball["x"] < 16 or self.ball["x"] > width - 16:
                self.ball["vx"] *= -0.85
                self.ball["x"] = max(16, min(width - 16, self.ball["x"]))
            if self.ball["y"] < 16 or self.ball["y"] > height - 16:
                self.ball["vy"] *= -0.85
                self.ball["y"] = max(16, min(height - 16, self.ball["y"]))
            self.ball["vy"] += 0.08
        updated = []
        for heart in self.hearts:
            heart["y"] -= 1.0
            heart["life"] -= 1
            if heart["life"] > 0:
                updated.append(heart)
        self.hearts = updated
        self.update()

    def mouseMoveEvent(self, event):
        self.mouse_pos = event.position().toPoint()
        cx = self.width() // 2
        cy = self.height() // 2
        dx = self.mouse_pos.x() - cx
        dy = self.mouse_pos.y() - cy
        dist = math.hypot(dx, dy) + 1
        self.eye_dx = (dx / dist) * 4
        self.eye_dy = (dy / dist) * 3
        if random.random() < 0.18:
            self.hearts.append({"x": float(event.position().x()), "y": float(event.position().y()), "life": 45, "size": random.randint(6, 11)})
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        for _ in range(6):
            self.hearts.append({"x": float(event.position().x()) + random.randint(-10, 10), "y": float(event.position().y()), "life": 55, "size": random.randint(7, 12)})
        super().mousePressEvent(event)

    def paintEvent(self, event):
        theme_name = self.config.theme if self.config else "deep_cyber"
        theme = get_theme(theme_name)
        color_key = self.config.cat_color if self.config else "cyber_black"
        accessory = self.config.cat_accessory if self.config else "none"
        cat_style = CAT_COLORS.get(color_key, CAT_COLORS["cyber_black"])
        body = QColor(cat_style["body"])
        eye_color = QColor(cat_style["eye"])
        belly = QColor(cat_style["belly"])
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(QBrush(QColor(theme["card2"])))
        painter.setPen(QPen(QColor(theme["border"]), 1))
        painter.drawRoundedRect(self.rect(), 14, 14)
        painter.setBrush(QBrush(QColor(theme["bg"])))
        painter.drawRoundedRect(10, 10, self.width() - 20, self.height() - 20, 10, 10)
        cx = self.width() // 2
        cy = self.height() // 2 + 20
        sleeping = self._is_sleeping()
        if sleeping:
            painter.setBrush(QBrush(body))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(cx - 70, cy - 20, 140, 70)
            painter.drawEllipse(cx - 40, cy - 45, 80, 60)
            painter.setPen(QPen(QColor(theme["glow"]), 1.5))
            painter.setFont(QFont("Segoe UI", 14))
            z_offset = (self.blink_counter % 60) / 60.0
            painter.drawText(cx + 50, cy - 50 - int(z_offset * 10), "z")
            painter.drawText(cx + 62, cy - 62 - int(z_offset * 14), "z")
            painter.drawText(cx + 76, cy - 74 - int(z_offset * 18), "z")
        else:
            tail_x = cx + 70 + int(math.sin(self.tail_angle) * 12)
            tail_y = cy - 10 + int(math.cos(self.tail_angle) * 8)
            painter.setPen(QPen(body, 10))
            painter.drawLine(cx + 55, cy + 10, tail_x, tail_y)
            painter.setBrush(QBrush(body))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(cx - 65, cy - 15, 130, 65)
            painter.setBrush(QBrush(belly))
            painter.drawEllipse(cx - 35, cy + 5, 70, 35)
            painter.setBrush(QBrush(body))
            painter.drawEllipse(cx - 48, cy - 70, 96, 80)
            left_ear = [QPoint(cx - 42, cy - 58), QPoint(cx - 30, cy - 92), QPoint(cx - 14, cy - 66)]
            right_ear = [QPoint(cx + 14, cy - 66), QPoint(cx + 30, cy - 92), QPoint(cx + 42, cy - 58)]
            painter.drawPolygon(left_ear[0], left_ear[1], left_ear[2])
            painter.drawPolygon(right_ear[0], right_ear[1], right_ear[2])
            blinking = (self.blink_counter % 100) < 5
            if blinking:
                painter.setPen(QPen(eye_color, 2))
                painter.drawLine(cx - 28, cy - 35, cx - 14, cy - 35)
                painter.drawLine(cx + 14, cy - 35, cx + 28, cy - 35)
            else:
                painter.setBrush(QBrush(eye_color))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(int(cx - 26 + self.eye_dx), int(cy - 40 + self.eye_dy), 12, 12)
                painter.drawEllipse(int(cx + 14 + self.eye_dx), int(cy - 40 + self.eye_dy), 12, 12)
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.drawEllipse(int(cx - 23 + self.eye_dx), int(cy - 37 + self.eye_dy), 4, 4)
                painter.drawEllipse(int(cx + 17 + self.eye_dx), int(cy - 37 + self.eye_dy), 4, 4)
            painter.setPen(QPen(QColor(theme["glow"]), 1.5))
            painter.drawLine(cx - 3, cy - 22, cx + 3, cy - 22)
            if accessory == "collar":
                painter.setPen(QPen(QColor("#00F0FF"), 4))
                painter.drawArc(cx - 28, cy - 28, 56, 28, 200 * 16, 140 * 16)
            elif accessory == "glasses":
                painter.setPen(QPen(QColor("#111827"), 3))
                painter.setBrush(QBrush(QColor(17, 24, 39, 160)))
                painter.drawRoundedRect(cx - 32, cy - 46, 24, 18, 4, 4)
                painter.drawRoundedRect(cx + 8, cy - 46, 24, 18, 4, 4)
                painter.drawLine(cx - 8, cy - 38, cx + 8, cy - 38)
            elif accessory == "headphones":
                painter.setPen(QPen(QColor("#F59E0B"), 4))
                painter.drawArc(cx - 36, cy - 78, 72, 50, 0 * 16, 180 * 16)
                painter.setBrush(QBrush(QColor("#F59E0B")))
                painter.drawRoundedRect(cx - 42, cy - 52, 14, 28, 6, 6)
                painter.drawRoundedRect(cx + 28, cy - 52, 14, 28, 6, 6)
            elif accessory == "crown":
                painter.setBrush(QBrush(QColor("#FBBF24")))
                painter.setPen(QPen(QColor("#F59E0B"), 1))
                crown_points = [QPoint(cx - 22, cy - 78), QPoint(cx - 22, cy - 94), QPoint(cx - 11, cy - 84), QPoint(cx, cy - 98), QPoint(cx + 11, cy - 84), QPoint(cx + 22, cy - 94), QPoint(cx + 22, cy - 78)]
                painter.drawPolygon(crown_points[0], crown_points[1], crown_points[2])
                painter.drawPolygon(crown_points[3], crown_points[4], crown_points[5])
                painter.drawRect(cx - 22, cy - 80, 44, 6)
        if self.ball is not None:
            painter.setBrush(QBrush(QColor("#F43F5E")))
            painter.setPen(QPen(QColor("#FDA4AF"), 1.5))
            painter.drawEllipse(int(self.ball["x"] - 14), int(self.ball["y"] - 14), 28, 28)
        if self.laser_mode:
            painter.setBrush(QBrush(QColor("#EF4444")))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawEllipse(self.mouse_pos.x() - 5, self.mouse_pos.y() - 5, 10, 10)
            painter.setPen(QPen(QColor("#EF4444"), 1))
            painter.drawEllipse(self.mouse_pos.x() - 10, self.mouse_pos.y() - 10, 20, 20)
        for heart in self.hearts:
            color = QColor(theme["glow"])
            color.setAlpha(min(255, heart["life"] * 5))
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            size = heart["size"]
            painter.drawEllipse(int(heart["x"] - size // 2), int(heart["y"] - size // 2), size, size)
        painter.setPen(QPen(QColor(theme["text2"]), 1))
        painter.setFont(QFont("Segoe UI", 9))
        status = "Спит z-z-z" if sleeping else "Гладь меня, кидай мячик, включи лазер"
        painter.drawText(16, 24, f"Hub Cat: {status}")
        painter.end()


class FullWindow(QWidget):
    exit_requested = pyqtSignal()
    minimize_to_tray = pyqtSignal()
    timer_changed = pyqtSignal(int, int)
    theme_changed = pyqtSignal(str)

    def __init__(self, config, weather_service, parent=None):
        super().__init__(parent)
        self.config = config
        self.weather_service = weather_service
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(1120, 740)
        self._dragging = False
        self._drag_offset = QPoint(0, 0)
        self._weather = None
        self._timer_remaining = None
        self._timer_total = None
        self._timer_end = None
        self._stopwatch_start = None
        self._stopwatch_elapsed = 0
        self._stopwatch_running = False
        self._build_ui()
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(1000)
        self._clock_timer.timeout.connect(self._on_second)
        self._clock_timer.start()
        self._apply_theme()
        self._refresh_overview_cards()
        self._refresh_alarms()
        self._refresh_countdowns()
        self._refresh_world_clocks()
        self._refresh_settings_ui()

    def _apply_theme(self):
        theme_name = self.config.theme if self.config else "deep_cyber"
        self.setStyleSheet(build_stylesheet(theme_name))

    def _make_card(self, title):
        frame = QFrame()
        frame.setObjectName("GlassCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 12, 14, 12)
        label = QLabel(title)
        label.setObjectName("SubtitleLabel")
        label.setStyleSheet("font-weight: 700; font-size: 13px;")
        layout.addWidget(label)
        return frame, layout

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        outer = QFrame()
        outer.setObjectName("GlassCard")
        outer_layout = QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        root.addWidget(outer)
        title_bar = QFrame()
        title_bar.setFixedHeight(46)
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(12, 6, 8, 6)
        self.menu_button = QPushButton("☰")
        self.menu_button.setObjectName("GhostButton")
        self.menu_button.clicked.connect(self._toggle_sidebar)
        title_layout.addWidget(self.menu_button)
        title_label = QLabel("Hub-Bar  •  My Windows Command Center")
        title_label.setStyleSheet("font-weight: 800; font-size: 14px;")
        title_layout.addWidget(title_label)
        title_layout.addStretch()
        self.title_clock_label = QLabel("")
        self.title_clock_label.setObjectName("MonoLabel")
        title_layout.addWidget(self.title_clock_label)
        minimize_btn = QPushButton("—")
        minimize_btn.setObjectName("GhostButton")
        minimize_btn.clicked.connect(self.minimize_to_tray.emit)
        title_layout.addWidget(minimize_btn)
        close_btn = QPushButton("✕")
        close_btn.setObjectName("GhostButton")
        close_btn.clicked.connect(self.minimize_to_tray.emit)
        title_layout.addWidget(close_btn)
        outer_layout.addWidget(title_bar)
        self.title_bar = title_bar
        body = QHBoxLayout()
        body.setContentsMargins(10, 8, 10, 10)
        body.setSpacing(10)
        outer_layout.addLayout(body)
        self.sidebar = QFrame()
        self.sidebar.setObjectName("GlassCard2")
        self.sidebar.setFixedWidth(190)
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(10, 10, 10, 10)
        self.nav_buttons = {}
        nav_items = [
            ("overview", "Overview"),
            ("time", "Time Hub"),
            ("weather", "Weather"),
            ("playground", "Playground"),
            ("cat", "Hub Cat"),
            ("settings", "Settings"),
        ]
        for key, text in nav_items:
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, k=key: self._switch_page(k))
            sidebar_layout.addWidget(btn)
            self.nav_buttons[key] = btn
        sidebar_layout.addStretch()
        version_label = QLabel("Hub-Bar v1.0.0")
        version_label.setObjectName("SubtitleLabel")
        sidebar_layout.addWidget(version_label)
        body.addWidget(self.sidebar)
        self.stack = QStackedWidget()
        body.addWidget(self.stack)
        self._build_overview_page()
        self._build_time_page()
        self._build_weather_page()
        self._build_playground_page()
        self._build_cat_page()
        self._build_settings_page()
        self.nav_buttons["overview"].setChecked(True)
        self.stack.setCurrentIndex(0)

    def _toggle_sidebar(self):
        visible = not self.sidebar.isVisible()
        self.sidebar.setVisible(visible)

    def _switch_page(self, key):
        index_map = {"overview": 0, "time": 1, "weather": 2, "playground": 3, "cat": 4, "settings": 5}
        idx = index_map.get(key, 0)
        self.stack.setCurrentIndex(idx)
        for btn_key, btn in self.nav_buttons.items():
            btn.setChecked(btn_key == key)
        if key == "playground" and self.config and not self.config.enable_playground:
            self.stack.setCurrentIndex(0)
        if key == "cat" and self.config and not self.config.enable_hub_cat:
            self.stack.setCurrentIndex(0)

    def open_settings_page(self):
        self._switch_page("settings")
        self.show()

    def _build_overview_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        header = QHBoxLayout()
        title = QLabel("Overview - Командный экран")
        title.setObjectName("TitleLabel")
        header.addWidget(title)
        header.addStretch()
        self.overview_edit_button = QPushButton("✎ Edit Mode")
        self.overview_edit_button.clicked.connect(self._toggle_overview_edit)
        header.addWidget(self.overview_edit_button)
        layout.addLayout(header)
        self.overview_edit_panel = QFrame()
        self.overview_edit_panel.setObjectName("GlassCard2")
        edit_layout = QVBoxLayout(self.overview_edit_panel)
        edit_layout.addWidget(QLabel("Конструктор Bento: включение модулей и плотность"))
        self.overview_checkboxes = {}
        for card_name in ALL_CARDS:
            check = QCheckBox(CARD_TITLES.get(card_name, card_name))
            check.setChecked(self.config.is_card_enabled(card_name, "full") if self.config else True)
            check.toggled.connect(lambda checked, name=card_name: self._on_overview_card_toggled(name, checked))
            self.overview_checkboxes[card_name] = check
            edit_layout.addWidget(check)
        density_row = QHBoxLayout()
        density_row.addWidget(QLabel("Плотность:"))
        self.density_combo = QComboBox()
        self.density_combo.addItems(["comfortable", "compact", "spacious"])
        self.density_combo.currentTextChanged.connect(self._on_density_changed)
        density_row.addWidget(self.density_combo)
        preset_btn = QPushButton("Пресет: Только время и погода")
        preset_btn.clicked.connect(self._apply_preset_minimal)
        density_row.addWidget(preset_btn)
        edit_layout.addLayout(density_row)
        self.overview_edit_panel.setVisible(False)
        layout.addWidget(self.overview_edit_panel)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        grid = QVBoxLayout(content)
        grid.setSpacing(12)
        self.overview_cards = {}
        for card_name in ALL_CARDS:
            frame, card_layout = self._make_card(CARD_TITLES.get(card_name, card_name))
            label = QLabel("Hub-Bar модуль готов к работе")
            label.setWordWrap(True)
            label.setObjectName("SubtitleLabel")
            card_layout.addWidget(label)
            self.overview_cards[card_name] = frame
            grid.addWidget(frame)
        self.overview_weather_label = QLabel("--°C")
        self.overview_weather_label.setObjectName("TitleLabel")
        if "weather" in self.overview_cards:
            self.overview_cards["weather"].layout().addWidget(self.overview_weather_label)
        self.overview_clock_label = QLabel("--:--:--")
        self.overview_clock_label.setObjectName("BigClock")
        if "clock" in self.overview_cards:
            self.overview_cards["clock"].layout().addWidget(self.overview_clock_label)
        self.stack.addWidget(page)

    def _toggle_overview_edit(self):
        visible = not self.overview_edit_panel.isVisible()
        self.overview_edit_panel.setVisible(visible)

    def _on_overview_card_toggled(self, card_name, checked):
        if self.config:
            self.config.set_card_enabled(card_name, checked, "full")
        self._refresh_overview_cards()

    def _on_density_changed(self, text):
        if self.config:
            self.config.set("density", text)

    def _apply_preset_minimal(self):
        if not self.config:
            return
        for card_name in ALL_CARDS:
            enabled = card_name in ("weather", "clock")
            self.config.set_card_enabled(card_name, enabled, "full")
            if card_name in self.overview_checkboxes:
                self.overview_checkboxes[card_name].setChecked(enabled)
        self._refresh_overview_cards()

    def _refresh_overview_cards(self):
        if not self.config:
            return
        for card_name, widget in self.overview_cards.items():
            enabled = self.config.is_card_enabled(card_name, "full")
            if card_name == "cat" and not self.config.enable_hub_cat:
                enabled = False
            if card_name == "playground" and not self.config.enable_playground:
                enabled = False
            widget.setVisible(enabled)
        density = self.config.get("density", "comfortable")
        if hasattr(self, "density_combo"):
            idx = self.density_combo.findText(str(density))
            if idx >= 0:
                self.density_combo.setCurrentIndex(idx)

    def _build_time_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Time Hub")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)
        tabs = QTabWidget()
        layout.addWidget(tabs)
        clock_page = QWidget()
        clock_layout = QHBoxLayout(clock_page)
        left = QVBoxLayout()
        left.addWidget(AnalogClockWidget())
        self.digital_clock_label = QLabel("--:--:--")
        self.digital_clock_label.setObjectName("BigClock")
        left.addWidget(self.digital_clock_label)
        clock_layout.addLayout(left)
        right = QVBoxLayout()
        right.addWidget(QLabel("Мировое время"))
        self.world_list = QListWidget()
        right.addWidget(self.world_list)
        clock_layout.addLayout(right)
        tabs.addTab(clock_page, "Часы и мир")
        alarm_page = QWidget()
        alarm_layout = QVBoxLayout(alarm_page)
        self.alarm_list = QListWidget()
        alarm_layout.addWidget(self.alarm_list)
        alarm_form = QHBoxLayout()
        self.alarm_time_edit = QTimeEdit()
        self.alarm_time_edit.setTime(datetime.now().time())
        self.alarm_label_edit = QLineEdit()
        self.alarm_label_edit.setPlaceholderText("Название будильника")
        add_alarm_btn = QPushButton("Добавить будильник")
        add_alarm_btn.clicked.connect(self._add_alarm)
        delete_alarm_btn = QPushButton("Удалить выбранный")
        delete_alarm_btn.clicked.connect(self._delete_alarm)
        alarm_form.addWidget(self.alarm_time_edit)
        alarm_form.addWidget(self.alarm_label_edit)
        alarm_form.addWidget(add_alarm_btn)
        alarm_form.addWidget(delete_alarm_btn)
        alarm_layout.addLayout(alarm_form)
        tabs.addTab(alarm_page, "Будильники")
        timer_page = QWidget()
        timer_layout = QVBoxLayout(timer_page)
        self.full_timer_label = QLabel("Таймер не запущен")
        self.full_timer_label.setObjectName("BigClock")
        timer_layout.addWidget(self.full_timer_label)
        self.full_timer_progress = QProgressBar()
        self.full_timer_progress.setRange(0, 100)
        timer_layout.addWidget(self.full_timer_progress)
        timer_row = QHBoxLayout()
        for minutes in (5, 15, 25):
            btn = QPushButton(f"{minutes} мин")
            btn.clicked.connect(lambda checked=False, m=minutes: self.start_timer_minutes(m))
            timer_row.addWidget(btn)
        stop_btn = QPushButton("Стоп таймера")
        stop_btn.clicked.connect(self.stop_timer)
        timer_row.addWidget(stop_btn)
        timer_layout.addLayout(timer_row)
        timer_layout.addWidget(QLabel("Секундомер"))
        self.stopwatch_label = QLabel("00:00:00")
        self.stopwatch_label.setObjectName("TitleLabel")
        timer_layout.addWidget(self.stopwatch_label)
        sw_row = QHBoxLayout()
        sw_start = QPushButton("Старт")
        sw_start.clicked.connect(self._start_stopwatch)
        sw_stop = QPushButton("Стоп")
        sw_stop.clicked.connect(self._stop_stopwatch)
        sw_reset = QPushButton("Сброс")
        sw_reset.clicked.connect(self._reset_stopwatch)
        sw_row.addWidget(sw_start)
        sw_row.addWidget(sw_stop)
        sw_row.addWidget(sw_reset)
        timer_layout.addLayout(sw_row)
        tabs.addTab(timer_page, "Таймер и секундомер")
        countdown_page = QWidget()
        countdown_layout = QVBoxLayout(countdown_page)
        self.countdown_list = QListWidget()
        countdown_layout.addWidget(self.countdown_list)
        cd_form = QHBoxLayout()
        self.cd_name_edit = QLineEdit()
        self.cd_name_edit.setPlaceholderText("Название события")
        self.cd_date_edit = QDateEdit()
        self.cd_date_edit.setDate(date.today() + timedelta(days=30))
        cd_add = QPushButton("Добавить событие")
        cd_add.clicked.connect(self._add_countdown)
        cd_del = QPushButton("Удалить")
        cd_del.clicked.connect(self._delete_countdown)
        cd_form.addWidget(self.cd_name_edit)
        cd_form.addWidget(self.cd_date_edit)
        cd_form.addWidget(cd_add)
        cd_form.addWidget(cd_del)
        countdown_layout.addLayout(cd_form)
        tabs.addTab(countdown_page, "Обратный отсчёт")
        self.stack.addWidget(page)

    def _build_weather_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Weather - Метео-центр")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)
        self.weather_detail_label = QLabel("Загрузка...")
        self.weather_detail_label.setWordWrap(True)
        layout.addWidget(self.weather_detail_label)
        self.weather_chart = WeatherChartWidget()
        layout.addWidget(self.weather_chart)
        self.stack.addWidget(page)

    def _build_playground_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Playground - Физическая песочница")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Режим:"))
        self.pg_mode_combo = QComboBox()
        self.pg_mode_combo.addItems(["attract", "black_hole", "ripple", "gravity"])
        self.pg_mode_combo.currentTextChanged.connect(lambda text: self.playground_widget.set_mode(text))
        controls.addWidget(self.pg_mode_combo)
        controls.addWidget(QLabel("Сила:"))
        self.pg_force_slider = QSlider(Qt.Orientation.Horizontal)
        self.pg_force_slider.setRange(1, 30)
        self.pg_force_slider.setValue(10)
        self.pg_force_slider.valueChanged.connect(lambda value: self.playground_widget.set_force(value))
        controls.addWidget(self.pg_force_slider)
        controls.addWidget(QLabel("Цвет:"))
        self.pg_color_combo = QComboBox()
        self.pg_color_combo.addItems(["neon", "amber", "mono"])
        self.pg_color_combo.currentTextChanged.connect(lambda text: self.playground_widget.set_color_mode(text))
        controls.addWidget(self.pg_color_combo)
        layout.addLayout(controls)
        self.playground_widget = PlaygroundWidget()
        layout.addWidget(self.playground_widget)
        self.stack.addWidget(page)

    def _build_cat_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Hub Cat - Интерактивный компаньон")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)
        self.cat_widget = CatWidget(self.config)
        layout.addWidget(self.cat_widget)
        controls = QHBoxLayout()
        ball_btn = QPushButton("Кинуть мячик")
        ball_btn.clicked.connect(self.cat_widget.throw_ball)
        controls.addWidget(ball_btn)
        self.laser_check = QCheckBox("Лазерная указка")
        self.laser_check.toggled.connect(self.cat_widget.set_laser_mode)
        controls.addWidget(self.laser_check)
        controls.addWidget(QLabel("Окрас:"))
        self.cat_color_combo = QComboBox()
        for key, value in CAT_COLORS.items():
            self.cat_color_combo.addItem(value["name"], key)
        self.cat_color_combo.currentIndexChanged.connect(self._on_cat_color_changed)
        controls.addWidget(self.cat_color_combo)
        controls.addWidget(QLabel("Аксессуар:"))
        self.cat_accessory_combo = QComboBox()
        for key, value in CAT_ACCESSORIES.items():
            self.cat_accessory_combo.addItem(value, key)
        self.cat_accessory_combo.currentIndexChanged.connect(self._on_cat_accessory_changed)
        controls.addWidget(self.cat_accessory_combo)
        layout.addLayout(controls)
        settle_btn = QPushButton("Поселить на панель задач")
        settle_btn.clicked.connect(self._settle_cat_on_taskbar)
        layout.addWidget(settle_btn)
        self.stack.addWidget(page)

    def _on_cat_color_changed(self, index):
        key = self.cat_color_combo.itemData(index)
        if self.config and key:
            self.config.set("cat_color", str(key))
            self.cat_widget.update()

    def _on_cat_accessory_changed(self, index):
        key = self.cat_accessory_combo.itemData(index)
        if self.config and key:
            self.config.set("cat_accessory", str(key))
            self.cat_widget.update()

    def _settle_cat_on_taskbar(self):
        label = QLabel("Мини-кот поселился рядом с триггером Hub-Bar на панели задач")
        label.setObjectName("SubtitleLabel")
        self.cat_widget.update()

    def _build_settings_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Settings & Customization")
        title.setObjectName("TitleLabel")
        layout.addWidget(title)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        layout.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        settings_layout = QVBoxLayout(content)
        settings_layout.addWidget(QLabel("Тема оформления"))
        self.theme_buttons = {}
        theme_row = QHBoxLayout()
        for key, value in THEMES.items():
            btn = QPushButton(value["name"])
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked=False, k=key: self._on_theme_selected(k))
            theme_row.addWidget(btn)
            self.theme_buttons[key] = btn
        settings_layout.addLayout(theme_row)
        settings_layout.addWidget(QLabel("Модули"))
        self.settings_cat_check = QCheckBox("Hub Cat")
        self.settings_cat_check.toggled.connect(self._on_settings_cat_toggled)
        settings_layout.addWidget(self.settings_cat_check)
        self.settings_pg_check = QCheckBox("Playground")
        self.settings_pg_check.toggled.connect(self._on_settings_pg_toggled)
        settings_layout.addWidget(self.settings_pg_check)
        settings_layout.addWidget(QLabel("Поведение"))
        self.settings_fullscreen_check = QCheckBox("Скрывать в полноэкранном режиме (F11 / игры)")
        self.settings_fullscreen_check.toggled.connect(self._on_settings_fullscreen_toggled)
        settings_layout.addWidget(self.settings_fullscreen_check)
        self.settings_locked_check = QCheckBox("Закрепить триггер на панели задач")
        self.settings_locked_check.toggled.connect(self._on_settings_locked_toggled)
        settings_layout.addWidget(self.settings_locked_check)
        self.settings_autostart_check = QCheckBox("Запускать вместе с Windows")
        self.settings_autostart_check.toggled.connect(self._on_settings_autostart_toggled)
        settings_layout.addWidget(self.settings_autostart_check)
        reset_btn = QPushButton("Сбросить все настройки")
        reset_btn.setObjectName("AccentButton")
        reset_btn.clicked.connect(self._reset_all_settings)
        settings_layout.addWidget(reset_btn)
        self.stack.addWidget(page)

    def _on_theme_selected(self, key):
        if self.config:
            self.config.set("theme", key)
        self._apply_theme()
        self.theme_changed.emit(key)
        self._refresh_settings_ui()

    def _on_settings_cat_toggled(self, checked):
        if self.config:
            self.config.set("enable_hub_cat", bool(checked))
        self._refresh_overview_cards()

    def _on_settings_pg_toggled(self, checked):
        if self.config:
            self.config.set("enable_playground", bool(checked))
        self._refresh_overview_cards()

    def _on_settings_fullscreen_toggled(self, checked):
        if self.config:
            self.config.set("hide_in_fullscreen", bool(checked))

    def _on_settings_locked_toggled(self, checked):
        if self.config:
            self.config.set("locked_trigger", bool(checked))

    def _on_settings_autostart_toggled(self, checked):
        if self.config:
            self.config.set("autostart", bool(checked))
        self._apply_autostart(bool(checked))

    def _apply_autostart(self, enabled):
        try:
            import winreg
            run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
                if enabled:
                    import sys
                    exe_path = sys.executable
                    winreg.SetValueEx(key, "HubBar", 0, winreg.REG_SZ, f'"{exe_path}"')
                else:
                    try:
                        winreg.DeleteValue(key, "HubBar")
                    except Exception:
                        print("HubBar autostart delete: value not found")
        except Exception as exc:
            print(f"Autostart registry error: {exc}")

    def _reset_all_settings(self):
        if self.config:
            self.config.reset_to_defaults()
        self._apply_theme()
        self._refresh_settings_ui()
        self._refresh_overview_cards()
        self._refresh_alarms()
        self._refresh_countdowns()
        self.theme_changed.emit(self.config.theme if self.config else "deep_cyber")

    def _refresh_settings_ui(self):
        if not self.config:
            return
        theme_name = self.config.theme
        for key, btn in self.theme_buttons.items():
            btn.setChecked(key == theme_name)
        self.settings_cat_check.setChecked(self.config.enable_hub_cat)
        self.settings_pg_check.setChecked(self.config.enable_playground)
        self.settings_fullscreen_check.setChecked(self.config.hide_in_fullscreen)
        self.settings_locked_check.setChecked(self.config.locked_trigger)
        self.settings_autostart_check.setChecked(bool(self.config.get("autostart", False)))
        color_key = self.config.cat_color
        for idx in range(self.cat_color_combo.count()):
            if self.cat_color_combo.itemData(idx) == color_key:
                self.cat_color_combo.setCurrentIndex(idx)
        accessory_key = self.config.cat_accessory
        for idx in range(self.cat_accessory_combo.count()):
            if self.cat_accessory_combo.itemData(idx) == accessory_key:
                self.cat_accessory_combo.setCurrentIndex(idx)

    def _on_second(self):
        now = datetime.now()
        text = now.strftime("%H:%M:%S")
        self.title_clock_label.setText(text)
        self.digital_clock_label.setText(text)
        self.overview_clock_label.setText(text)
        self._refresh_world_clocks()
        self._check_alarms(now)
        if self._timer_end is not None:
            remaining = int((self._timer_end - now).total_seconds())
            if remaining <= 0:
                self.stop_timer()
                if _HAS_WINSOUND and winsound is not None:
                    try:
                        winsound.Beep(880, 600)
                    except Exception as exc:
                        print(f"winsound error: {exc}")
            else:
                self._timer_remaining = remaining
                if self._timer_total:
                    percent = int(100 * (1 - remaining / self._timer_total))
                    self.full_timer_progress.setValue(percent)
                minutes = remaining // 60
                seconds = remaining % 60
                self.full_timer_label.setText(f"{minutes:02d}:{seconds:02d}")
                self.timer_changed.emit(remaining, self._timer_total or remaining)
        if self._stopwatch_running and self._stopwatch_start is not None:
            elapsed = self._stopwatch_elapsed + (now - self._stopwatch_start).total_seconds()
            hours = int(elapsed // 3600)
            minutes = int((elapsed % 3600) // 60)
            seconds = int(elapsed % 60)
            self.stopwatch_label.setText(f"{hours:02d}:{minutes:02d}:{seconds:02d}")

    def start_timer_minutes(self, minutes):
        total = int(minutes) * 60
        self._timer_total = total
        self._timer_remaining = total
        self._timer_end = datetime.now() + timedelta(seconds=total)
        self.full_timer_progress.setValue(0)
        self.full_timer_label.setText(f"{minutes:02d}:00")
        self.timer_changed.emit(total, total)

    def start_timer_seconds(self, seconds):
        total = int(seconds)
        self._timer_total = total
        self._timer_remaining = total
        self._timer_end = datetime.now() + timedelta(seconds=total)
        self.full_timer_progress.setValue(0)
        self.timer_changed.emit(total, total)

    def stop_timer(self):
        self._timer_end = None
        self._timer_remaining = None
        self._timer_total = None
        self.full_timer_progress.setValue(0)
        self.full_timer_label.setText("Таймер не запущен")
        self.timer_changed.emit(-1, 0)

    def set_timer_state(self, remaining, total):
        if remaining is None or remaining < 0:
            self._timer_end = None
            self._timer_remaining = None
            self.full_timer_progress.setValue(0)
            self.full_timer_label.setText("Таймер не запущен")
            return
        self._timer_total = int(total) if total else int(remaining)
        self._timer_remaining = int(remaining)
        self._timer_end = datetime.now() + timedelta(seconds=int(remaining))

    def _start_stopwatch(self):
        if not self._stopwatch_running:
            self._stopwatch_start = datetime.now()
            self._stopwatch_running = True

    def _stop_stopwatch(self):
        if self._stopwatch_running and self._stopwatch_start is not None:
            self._stopwatch_elapsed += (datetime.now() - self._stopwatch_start).total_seconds()
            self._stopwatch_running = False
            self._stopwatch_start = None

    def _reset_stopwatch(self):
        self._stopwatch_running = False
        self._stopwatch_start = None
        self._stopwatch_elapsed = 0
        self.stopwatch_label.setText("00:00:00")

    def _refresh_world_clocks(self):
        if not hasattr(self, "world_list"):
            return
        self.world_list.clear()
        now_utc = datetime.utcnow()
        for city, offset in WORLD_CITIES:
            city_time = now_utc + timedelta(hours=offset)
            item = QListWidgetItem(f"{city}: {city_time.strftime('%H:%M')}")
            self.world_list.addItem(item)

    def _refresh_alarms(self):
        if not hasattr(self, "alarm_list"):
            return
        self.alarm_list.clear()
        if not self.config:
            return
        for alarm in self.config.get_alarms():
            text = f"{alarm.get('time', '')} - {alarm.get('label', '')} - {'ON' if alarm.get('enabled') else 'OFF'}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, alarm)
            self.alarm_list.addItem(item)

    def _add_alarm(self):
        if not self.config:
            return
        time_text = self.alarm_time_edit.time().toString("HH:mm")
        label = self.alarm_label_edit.text().strip() or "Будильник"
        alarms = self.config.get_alarms()
        alarms.append({"time": time_text, "label": label, "enabled": True})
        self.config.set_alarms(alarms)
        self.alarm_label_edit.clear()
        self._refresh_alarms()

    def _delete_alarm(self):
        if not self.config:
            return
        current = self.alarm_list.currentItem()
        if current is None:
            return
        alarms = self.config.get_alarms()
        target = current.data(Qt.ItemDataRole.UserRole)
        new_alarms = [item for item in alarms if item != target]
        self.config.set_alarms(new_alarms)
        self._refresh_alarms()

    def _check_alarms(self, now):
        if not self.config:
            return
        current_time = now.strftime("%H:%M")
        for alarm in self.config.get_alarms():
            if alarm.get("enabled") and alarm.get("time") == current_time and now.second == 0:
                if _HAS_WINSOUND and winsound is not None:
                    try:
                        winsound.Beep(880, 800)
                        winsound.Beep(1100, 800)
                    except Exception as exc:
                        print(f"Alarm sound error: {exc}")
                self.full_timer_label.setText(f"Будильник: {alarm.get('label', '')}")

    def _refresh_countdowns(self):
        if not hasattr(self, "countdown_list"):
            return
        self.countdown_list.clear()
        if not self.config:
            return
        today = date.today()
        for event in self.config.get_countdown_events():
            try:
                target = date.fromisoformat(str(event.get("date", "")))
                delta = (target - today).days
                text = f"{event.get('name', '')} - {event.get('date', '')} - осталось {delta} дн."
            except Exception:
                text = f"{event.get('name', '')} - {event.get('date', '')}"
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, event)
            self.countdown_list.addItem(item)

    def _add_countdown(self):
        if not self.config:
            return
        name = self.cd_name_edit.text().strip() or "Событие"
        date_text = self.cd_date_edit.date().toString("yyyy-MM-dd")
        events = self.config.get_countdown_events()
        events.append({"name": name, "date": date_text})
        self.config.set_countdown_events(events)
        self.cd_name_edit.clear()
        self._refresh_countdowns()

    def _delete_countdown(self):
        if not self.config:
            return
        current = self.countdown_list.currentItem()
        if current is None:
            return
        target = current.data(Qt.ItemDataRole.UserRole)
        events = [item for item in self.config.get_countdown_events() if item != target]
        self.config.set_countdown_events(events)
        self._refresh_countdowns()

    def set_weather(self, data):
        self._weather = data
        if not isinstance(data, dict):
            return
        temp = data.get("formatted_temp", "--°C")
        self.overview_weather_label.setText(str(temp))
        desc = data.get("description", "")
        wind = data.get("wind_speed", 0)
        humidity = data.get("humidity", 0)
        feels = data.get("feels_like", 0)
        self.weather_detail_label.setText(
            f"Температура: {temp}  •  {desc}\n"
            f"Ощущается как: {feels:.0f}°C  •  Ветер: {wind:.0f} м/с  •  Влажность: {humidity:.0f}%"
        )
        hourly = data.get("hourly_24", [])
        self.weather_chart.set_hourly(hourly)

    def refresh_from_config(self):
        self._apply_theme()
        self._refresh_overview_cards()
        self._refresh_settings_ui()
        self._refresh_alarms()
        self._refresh_countdowns()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            rect = self.title_bar.geometry()
            if rect.contains(event.position().toPoint()):
                self._dragging = True
                self._drag_offset = event.position().toPoint()
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            delta = event.position().toPoint() - self._drag_offset
            self.move(self.x() + delta.x(), self.y() + delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._dragging = False
        super().mouseReleaseEvent(event)