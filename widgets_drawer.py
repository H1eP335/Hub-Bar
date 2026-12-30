"""Hub-Bar v1.0.0 - widgets_drawer.py
Slide-in glass drawer 420px, weather, clock/timer, countdown, tasks, mini cat.
"""
import math
import random
from datetime import datetime, date
from PyQt6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, pyqtSignal, QPoint
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QBrush, QPainterPath
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
    QScrollArea, QLineEdit, QListWidget, QListWidgetItem, QProgressBar,
    QApplication, QCheckBox,
)
from ui_styles import get_theme, build_stylesheet, ALL_CARDS if False else get_theme
from config_manager import ALL_CARDS, CARD_TITLES


def greeting_by_time():
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return "Доброе утро"
    if 12 <= hour < 18:
        return "Добрый день"
    if 18 <= hour < 23:
        return "Добрый вечер"
    return "Доброй ночи"


class MiniCatWidget(QWidget):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setFixedHeight(92)
        self.hearts = []
        self.blink = 0
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        self._mouse_inside = False

    def _tick(self):
        self.blink += 1
        updated = []
        for heart in self.hearts:
            heart["y"] -= 1.2
            heart["life"] -= 1
            heart["x"] += math.sin(heart["y"] * 0.1) * 0.6
            if heart["life"] > 0:
                updated.append(heart)
        self.hearts = updated
        self.update()

    def mouseMoveEvent(self, event):
        self._mouse_inside = True
        if random.random() < 0.25:
            self.hearts.append({
                "x": float(event.position().x()),
                "y": float(event.position().y()),
                "life": 40,
                "size": random.randint(6, 11),
            })
        super().mouseMoveEvent(event)

    def mousePressEvent(self, event):
        for _ in range(5):
            self.hearts.append({
                "x": float(event.position().x()) + random.randint(-8, 8),
                "y": float(event.position().y()),
                "life": 50,
                "size": random.randint(7, 12),
            })
        super().mousePressEvent(event)

    def paintEvent(self, event):
        theme_name = self.config.theme if self.config else "deep_cyber"
        theme = get_theme(theme_name)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w = self.width()
        h = self.height()
        painter.setBrush(QBrush(QColor(theme["card2"])))
        painter.setPen(QPen(QColor(theme["border"]), 1))
        painter.drawRoundedRect(4, 4, w - 8, h - 8, 12, 12)
        cx = w // 2
        cy = h // 2 + 6
        body_color = QColor(theme["accent"])
        painter.setBrush(QBrush(body_color))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(cx - 34, cy - 8, 68, 26)
        painter.drawEllipse(cx - 26, cy - 30, 52, 44)
        painter.setBrush(QBrush(body_color))
        left_ear = [QPoint(cx - 24, cy - 24), QPoint(cx - 16, cy - 38), QPoint(cx - 8, cy - 26)]
        right_ear = [QPoint(cx + 8, cy - 26), QPoint(cx + 16, cy - 38), QPoint(cx + 24, cy - 24)]
        painter.drawPolygon(left_ear[0], left_ear[1], left_ear[2])
        painter.drawPolygon(right_ear[0], right_ear[1], right_ear[2])
        painter.setBrush(QBrush(QColor(theme["bg"])))
        blinking = (self.blink % 90) < 4
        if blinking:
            painter.setPen(QPen(QColor(theme["bg"]), 1.6))
            painter.drawLine(cx - 14, cy - 8, cx - 6, cy - 8)
            painter.drawLine(cx + 6, cy - 8, cx + 14, cy - 8)
        else:
            painter.drawEllipse(cx - 14, cy - 12, 8, 8)
            painter.drawEllipse(cx + 6, cy - 12, 8, 8)
            painter.setBrush(QBrush(QColor(theme["glow"])))
            painter.drawEllipse(cx - 12, cy - 10, 3, 3)
            painter.drawEllipse(cx + 8, cy - 10, 3, 3)
        painter.setPen(QPen(QColor(theme["glow"]), 1.2))
        painter.drawLine(cx - 2, cy + 1, cx + 2, cy + 1)
        for heart in self.hearts:
            alpha = min(255, heart["life"] * 5)
            color = QColor(theme["glow"])
            color.setAlpha(alpha)
            painter.setBrush(QBrush(color))
            painter.setPen(Qt.PenStyle.NoPen)
            size = heart["size"]
            painter.drawEllipse(int(heart["x"] - size // 2), int(heart["y"] - size // 2), size, size)
        painter.setPen(QPen(QColor(theme["text2"]), 1))
        painter.setFont(QFont("Segoe UI", 8))
        painter.drawText(10, 16, "Hub Cat - погладь меня")
        painter.end()


class WidgetsDrawer(QWidget):
    open_full_requested = pyqtSignal()
    settings_requested = pyqtSignal()
    timer_changed = pyqtSignal(int, int)
    timer_finished = pyqtSignal()

    def __init__(self, config, weather_service, parent=None):
        super().__init__(parent)
        self.config = config
        self.weather_service = weather_service
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        screen = QApplication.primaryScreen()
        height = 800
        if screen is not None:
            height = screen.availableGeometry().height() - 24
        self.setFixedSize(420, height)
        self.move(-420, 12)
        self._is_open = False
        self._opened_by_hover = False
        self._outside_counter = 0
        self._weather = None
        self._timer_remaining = None
        self._timer_total = None
        self._timer_end = None
        self._edit_mode = False
        self._cards = {}
        self._build_ui()
        self._clock_timer = QTimer(self)
        self._clock_timer.setInterval(1000)
        self._clock_timer.timeout.connect(self._on_second)
        self._clock_timer.start()
        self._close_timer = QTimer(self)
        self._close_timer.setInterval(100)
        self._close_timer.timeout.connect(self._check_smart_close)
        self._close_timer.start()
        self._apply_theme()
        self._refresh_all_cards()

    def _apply_theme(self):
        theme_name = self.config.theme if self.config else "deep_cyber"
        self.setStyleSheet(build_stylesheet(theme_name))

    def _make_card(self, title, card_name):
        frame = QFrame()
        frame.setObjectName("GlassCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        header = QHBoxLayout()
        label = QLabel(title)
        label.setObjectName("SubtitleLabel")
        label.setStyleSheet("font-weight: 700; font-size: 13px;")
        header.addWidget(label)
        header.addStretch()
        layout.addLayout(header)
        self._cards[card_name] = frame
        return frame, layout

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        main_frame = QFrame()
        main_frame.setObjectName("GlassCard")
        main_layout = QVBoxLayout(main_frame)
        main_layout.setContentsMargins(14, 12, 14, 12)
        main_layout.setSpacing(10)
        root.addWidget(main_frame)
        header = QVBoxLayout()
        top_row = QHBoxLayout()
        self.greeting_label = QLabel(greeting_by_time())
        self.greeting_label.setObjectName("TitleLabel")
        top_row.addWidget(self.greeting_label)
        top_row.addStretch()
        self.edit_button = QPushButton("✎ Edit")
        self.edit_button.setObjectName("GhostButton")
        self.edit_button.clicked.connect(self._toggle_edit_mode)
        top_row.addWidget(self.edit_button)
        self.full_button = QPushButton("↗ Full Mode")
        self.full_button.setObjectName("AccentButton")
        self.full_button.clicked.connect(self.open_full_requested.emit)
        top_row.addWidget(self.full_button)
        header.addLayout(top_row)
        self.date_label = QLabel("")
        self.date_label.setObjectName("SubtitleLabel")
        header.addWidget(self.date_label)
        main_layout.addLayout(header)
        self.edit_panel = QFrame()
        self.edit_panel.setObjectName("GlassCard2")
        edit_layout = QVBoxLayout(self.edit_panel)
        edit_layout.addWidget(QLabel("Edit Mode: включите карточки"))
        self.edit_checkboxes = {}
        for card_name in ALL_CARDS:
            check = QCheckBox(CARD_TITLES.get(card_name, card_name))
            check.setChecked(self.config.is_card_enabled(card_name, "widgets") if self.config else True)
            check.toggled.connect(lambda checked, name=card_name: self._on_card_toggled(name, checked))
            self.edit_checkboxes[card_name] = check
            edit_layout.addWidget(check)
        self.edit_panel.setVisible(False)
        main_layout.addWidget(self.edit_panel)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main_layout.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 2, 8, 2)
        content_layout.setSpacing(12)
        weather_card, weather_layout = self._make_card("Погода - Нижнекамск", "weather")
        self.weather_temp_label = QLabel("--°C")
        self.weather_temp_label.setObjectName("TitleLabel")
        self.weather_desc_label = QLabel("Загрузка погоды...")
        self.weather_desc_label.setObjectName("SubtitleLabel")
        self.weather_meta_label = QLabel("")
        self.weather_meta_label.setObjectName("SubtitleLabel")
        weather_layout.addWidget(self.weather_temp_label)
        weather_layout.addWidget(self.weather_desc_label)
        weather_layout.addWidget(self.weather_meta_label)
        self.forecast_label = QLabel("")
        self.forecast_label.setWordWrap(True)
        self.forecast_label.setObjectName("SubtitleLabel")
        weather_layout.addWidget(self.forecast_label)
        content_layout.addWidget(weather_card)
        clock_card, clock_layout = self._make_card("Часы и таймер", "clock")
        self.clock_label = QLabel("--:--:--")
        self.clock_label.setObjectName("BigClock")
        clock_layout.addWidget(self.clock_label)
        timer_row = QHBoxLayout()
        for minutes, text in [(5, "5 мин"), (15, "15 мин"), (25, "25 мин Помодоро")]:
            btn = QPushButton(text)
            btn.clicked.connect(lambda checked=False, m=minutes: self.start_quick_timer(m))
            timer_row.addWidget(btn)
        stop_btn = QPushButton("Стоп")
        stop_btn.clicked.connect(self.stop_timer)
        timer_row.addWidget(stop_btn)
        clock_layout.addLayout(timer_row)
        self.timer_progress = QProgressBar()
        self.timer_progress.setRange(0, 100)
        self.timer_progress.setValue(0)
        self.timer_progress.setFormat("%p%")
        clock_layout.addWidget(self.timer_progress)
        self.timer_label = QLabel("Таймер не запущен")
        self.timer_label.setObjectName("SubtitleLabel")
        clock_layout.addWidget(self.timer_label)
        content_layout.addWidget(clock_card)
        countdown_card, countdown_layout = self._make_card("Обратный отсчёт", "countdown")
        self.countdown_title_label = QLabel("Нет событий")
        self.countdown_title_label.setStyleSheet("font-weight: 700;")
        self.countdown_detail_label = QLabel("")
        self.countdown_detail_label.setObjectName("SubtitleLabel")
        self.countdown_progress = QProgressBar()
        self.countdown_progress.setRange(0, 100)
        countdown_layout.addWidget(self.countdown_title_label)
        countdown_layout.addWidget(self.countdown_detail_label)
        countdown_layout.addWidget(self.countdown_progress)
        content_layout.addWidget(countdown_card)
        tasks_card, tasks_layout = self._make_card("Быстрые заметки / Задачи", "tasks")
        self.tasks_list = QListWidget()
        self.tasks_list.setFixedHeight(130)
        self.tasks_list.itemClicked.connect(self._on_task_clicked)
        tasks_layout.addWidget(self.tasks_list)
        task_input_row = QHBoxLayout()
        self.task_input = QLineEdit()
        self.task_input.setPlaceholderText("Новая задача...")
        self.task_input.returnPressed.connect(self._add_task_from_input)
        add_btn = QPushButton("+")
        add_btn.clicked.connect(self._add_task_from_input)
        task_input_row.addWidget(self.task_input)
        task_input_row.addWidget(add_btn)
        tasks_layout.addLayout(task_input_row)
        content_layout.addWidget(tasks_card)
        cat_card, cat_layout = self._make_card("Hub Cat", "cat")
        self.mini_cat = MiniCatWidget(self.config)
        cat_layout.addWidget(self.mini_cat)
        content_layout.addWidget(cat_card)
        playground_card, playground_layout = self._make_card("Playground", "playground")
        playground_label = QLabel("Откройте Full Mode для физической песочницы на 220 частиц.")
        playground_label.setWordWrap(True)
        playground_label.setObjectName("SubtitleLabel")
        playground_layout.addWidget(playground_label)
        open_pg = QPushButton("Открыть Playground")
        open_pg.clicked.connect(self.open_full_requested.emit)
        playground_layout.addWidget(open_pg)
        content_layout.addWidget(playground_card)
        self.content_layout = content_layout
        self._update_date()

    def _toggle_edit_mode(self):
        self._edit_mode = not self._edit_mode
        self.edit_panel.setVisible(self._edit_mode)
        self.edit_button.setText("✓ Done" if self._edit_mode else "✎ Edit")

    def _on_card_toggled(self, card_name, checked):
        if self.config:
            self.config.set_card_enabled(card_name, checked, "widgets")
        self._refresh_all_cards()

    def _refresh_all_cards(self):
        if not self.config:
            return
        order = self.config.card_order("widgets")
        for card_name in ALL_CARDS:
            widget = self._cards.get(card_name)
            if widget is None:
                continue
            enabled = self.config.is_card_enabled(card_name, "widgets")
            if card_name == "cat" and not self.config.enable_hub_cat:
                enabled = False
            if card_name == "playground" and not self.config.enable_playground:
                enabled = False
            widget.setVisible(enabled)
        for card_name in order:
            widget = self._cards.get(card_name)
            if widget is not None:
                self.content_layout.removeWidget(widget)
        for card_name in order:
            widget = self._cards.get(card_name)
            if widget is not None:
                self.content_layout.addWidget(widget)
        self._refresh_tasks()
        self._refresh_countdown()

    def _update_date(self):
        now = datetime.now()
        self.date_label.setText(now.strftime("%A, %d %B %Y"))
        self.greeting_label.setText(greeting_by_time())

    def _on_second(self):
        now = datetime.now()
        self.clock_label.setText(now.strftime("%H:%M:%S"))
        self._update_date()
        if self._timer_end is not None:
            remaining = int((self._timer_end - now).total_seconds())
            if remaining <= 0:
                self.stop_timer()
                self.timer_finished.emit()
            else:
                self._timer_remaining = remaining
                if self._timer_total:
                    percent = int(100 * (1 - remaining / self._timer_total))
                    self.timer_progress.setValue(percent)
                minutes = remaining // 60
                seconds = remaining % 60
                self.timer_label.setText(f"Осталось: {minutes:02d}:{seconds:02d}")
                self.timer_changed.emit(remaining, self._timer_total or remaining)

    def start_quick_timer(self, minutes):
        total = int(minutes) * 60
        self._timer_total = total
        self._timer_remaining = total
        self._timer_end = datetime.now().timestamp() + total
        from datetime import timedelta
        self._timer_end = datetime.now() + timedelta(seconds=total)
        self.timer_progress.setValue(0)
        self.timer_label.setText(f"Таймер: {minutes} мин")
        self.timer_changed.emit(total, total)

    def start_timer_seconds(self, seconds):
        total = int(seconds)
        from datetime import timedelta
        self._timer_total = total
        self._timer_remaining = total
        self._timer_end = datetime.now() + timedelta(seconds=total)
        self.timer_progress.setValue(0)
        self.timer_changed.emit(total, total)

    def stop_timer(self):
        self._timer_end = None
        self._timer_remaining = None
        self._timer_total = None
        self.timer_progress.setValue(0)
        self.timer_label.setText("Таймер не запущен")
        self.timer_changed.emit(-1, 0)

    def set_timer_state(self, remaining, total):
        if remaining is None or remaining < 0:
            self._timer_end = None
            self._timer_remaining = None
            self.timer_progress.setValue(0)
            self.timer_label.setText("Таймер не запущен")
            return
        from datetime import timedelta
        self._timer_total = int(total) if total else int(remaining)
        self._timer_remaining = int(remaining)
        self._timer_end = datetime.now() + timedelta(seconds=int(remaining))
        if self._timer_total:
            percent = int(100 * (1 - remaining / self._timer_total))
            self.timer_progress.setValue(percent)

    def set_weather(self, data):
        self._weather = data
        if not isinstance(data, dict):
            return
        temp = data.get("formatted_temp", "--°C")
        self.weather_temp_label.setText(str(temp))
        self.weather_desc_label.setText(str(data.get("description", "")))
        wind = data.get("wind_speed", 0)
        humidity = data.get("humidity", 0)
        feels = data.get("feels_like", 0)
        self.weather_meta_label.setText(f"Ощущается как {feels:.0f}°C  •  Ветер {wind:.0f} м/с  •  Влажность {humidity:.0f}%")
        forecast = data.get("forecast_8h", [])
        parts = []
        for item in forecast:
            time_part = str(item.get("time", ""))[11:16]
            parts.append(f"{time_part} {item.get('temp', 0):.0f}°")
        self.forecast_label.setText("  •  ".join(parts))

    def _refresh_countdown(self):
        if not self.config:
            return
        events = self.config.get_countdown_events()
        if not events:
            self.countdown_title_label.setText("Нет событий")
            self.countdown_detail_label.setText("Добавьте событие в Full Mode")
            self.countdown_progress.setValue(0)
            return
        today = date.today()
        best = None
        best_days = None
        for event in events:
            try:
                target = date.fromisoformat(str(event.get("date", "")))
                delta = (target - today).days
                if delta >= 0 and (best_days is None or delta < best_days):
                    best = event
                    best_days = delta
            except Exception:
                continue
        if best is None:
            self.countdown_title_label.setText("Все события прошли")
            self.countdown_detail_label.setText("")
            self.countdown_progress.setValue(100)
            return
        self.countdown_title_label.setText(str(best.get("name", "Событие")))
        self.countdown_detail_label.setText(f"Осталось дней: {best_days}  •  Дата: {best.get('date')}")
        percent = max(0, min(100, 100 - best_days))
        self.countdown_progress.setValue(percent)

    def _refresh_tasks(self):
        self.tasks_list.clear()
        if not self.config:
            return
        notes = self.config.get_quick_notes()
        for idx, note in enumerate(notes):
            text = str(note.get("text", ""))
            done = bool(note.get("done", False))
            item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, idx)
            if done:
                font = QFont()
                font.setStrikeOut(True)
                item.setFont(font)
                item.setText(f"✓ {text}")
            else:
                item.setText(f"○ {text}")
            self.tasks_list.addItem(item)

    def _on_task_clicked(self, item):
        if not self.config:
            return
        idx = item.data(Qt.ItemDataRole.UserRole)
        notes = self.config.get_quick_notes()
        if 0 <= idx < len(notes):
            notes[idx]["done"] = not bool(notes[idx].get("done", False))
            self.config.set_quick_notes(notes)
            self._refresh_tasks()

    def _add_task_from_input(self):
        text = self.task_input.text().strip()
        if not text:
            return
        if self.config:
            notes = self.config.get_quick_notes()
            notes.append({"text": text, "done": False})
            self.config.set_quick_notes(notes)
        self.task_input.clear()
        self._refresh_tasks()

    def show_drawer(self, opened_by_hover=False):
        self._opened_by_hover = bool(opened_by_hover)
        self._outside_counter = 0
        self._apply_theme()
        self._refresh_all_cards()
        self.setWindowOpacity(0.0)
        self.move(-420, 12)
        self.show()
        self._is_open = True
        anim_move = QPropertyAnimation(self, b"pos", self)
        anim_move.setDuration(220)
        anim_move.setStartValue(QPoint(-420, 12))
        anim_move.setEndValue(QPoint(12, 12))
        anim_move.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim_opacity = QPropertyAnimation(self, b"windowOpacity", self)
        anim_opacity.setDuration(220)
        anim_opacity.setStartValue(0.0)
        anim_opacity.setEndValue(1.0)
        anim_opacity.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim_move.start()
        anim_opacity.start()
        self._anim_move = anim_move
        self._anim_opacity = anim_opacity

    def hide_drawer(self):
        if not self._is_open:
            return
        self._is_open = False
        anim_move = QPropertyAnimation(self, b"pos", self)
        anim_move.setDuration(220)
        anim_move.setStartValue(QPoint(12, 12))
        anim_move.setEndValue(QPoint(-420, 12))
        anim_move.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim_opacity = QPropertyAnimation(self, b"windowOpacity", self)
        anim_opacity.setDuration(220)
        anim_opacity.setStartValue(1.0)
        anim_opacity.setEndValue(0.0)
        anim_opacity.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim_move.start()
        anim_opacity.start()
        anim_opacity.finished.connect(self.hide)
        self._anim_move = anim_move
        self._anim_opacity = anim_opacity

    def toggle_drawer(self, opened_by_hover=False):
        if self._is_open:
            self.hide_drawer()
        else:
            self.show_drawer(opened_by_hover=opened_by_hover)

    def is_open(self):
        return self._is_open

    def _check_smart_close(self):
        if not self._is_open:
            return
        if not self._opened_by_hover:
            return
        cursor = self.cursor().pos()
        drawer_rect = self.geometry()
        outside_drawer = not drawer_rect.contains(cursor)
        outside = outside_drawer
        if outside:
            self._outside_counter += 100
            if self._outside_counter >= 450:
                self.hide_drawer()
        else:
            self._outside_counter = 0

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.hide_drawer()
            event.accept()
            return
        super().keyPressEvent(event)

    def refresh_from_config(self):
        self._apply_theme()
        self._refresh_all_cards()