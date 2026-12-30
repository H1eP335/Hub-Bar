"""Hub-Bar v1.0.0 - main.py
Entry point, coordinator, tray, Alt+W hotkey, fullscreen detector.
"""
import ctypes
import sys
from PyQt6.QtCore import QObject, QTimer, Qt, pyqtSignal, QAbstractNativeEventFilter
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap, QBrush, QPen, QAction
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu
from config_manager import ConfigManager
from weather_service import WeatherService
from taskbar_trigger import TaskbarTrigger
from widgets_drawer import WidgetsDrawer
from full_window import FullWindow


try:
    _user32 = ctypes.windll.user32
    _kernel32 = ctypes.windll.kernel32
except Exception:
    _user32 = None
    _kernel32 = None

WM_HOTKEY = 0x0312
HOTKEY_ID = 1
MOD_ALT = 0x0001
VK_W = 0x57


def create_tray_pixmap():
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setBrush(QBrush(QColor("#111B2B")))
    painter.setPen(QPen(QColor("#75C8FF"), 3))
    painter.drawRoundedRect(4, 4, 56, 56, 14, 14)
    painter.setBrush(QBrush(QColor("#48A9FF")))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(18, 22, 28, 28)
    painter.setBrush(QBrush(QColor("#75C8FF")))
    painter.drawEllipse(26, 30, 12, 12)
    painter.setPen(QPen(QColor("#F2F6FC"), 2))
    painter.setFont(QFont("Segoe UI", 10))
    painter.drawText(20, 60, "HB")
    painter.end()
    return pixmap


class _HotkeyEmitter(QObject):
    hotkey_pressed = pyqtSignal()


class _WinMSG(ctypes.Structure):
    _fields_ = [
        ("hwnd", ctypes.c_void_p),
        ("message", ctypes.c_uint),
        ("wParam", ctypes.c_size_t),
        ("lParam", ctypes.c_ssize_t),
        ("time", ctypes.c_uint),
        ("pt_x", ctypes.c_long),
        ("pt_y", ctypes.c_long),
    ]


class HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, parent=None):
        super().__init__()
        self._registered = False
        self._emitter = _HotkeyEmitter(parent)
        self.hotkey_pressed = self._emitter.hotkey_pressed

    def register(self, hwnd=0):
        if _user32 is None:
            return False
        try:
            result = _user32.RegisterHotKey(hwnd, HOTKEY_ID, MOD_ALT, VK_W)
            self._registered = bool(result)
            return self._registered
        except Exception as exc:
            print(f"RegisterHotKey error: {exc}")
            self._registered = False
            return False

    def unregister(self):
        if _user32 is None or not self._registered:
            return
        try:
            _user32.UnregisterHotKey(None, HOTKEY_ID)
        except Exception as exc:
            print(f"UnregisterHotKey error: {exc}")
        self._registered = False

    def nativeEventFilter(self, event_type, message):
        if _user32 is None:
            return False, 0
        try:
            msg = ctypes.cast(int(message), ctypes.POINTER(_WinMSG)).contents
            if msg.message == WM_HOTKEY:
                self.hotkey_pressed.emit()
                return True, 0
        except Exception as exc:
            print(f"nativeEventFilter error: {exc}")
        return False, 0


class HubBarCoordinator(QObject):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.config = ConfigManager()
        self.weather_service = WeatherService(
            latitude=float(self.config.get("latitude", 55.6366)),
            longitude=float(self.config.get("longitude", 51.8245)),
            parent=self,
        )
        self.weather_service.weather_updated.connect(self._on_weather_updated)
        self.weather_service.weather_error.connect(self._on_weather_error)
        self.trigger = TaskbarTrigger(self.config)
        self.drawer = WidgetsDrawer(self.config, self.weather_service)
        self.full_window = FullWindow(self.config, self.weather_service)
        self.trigger.toggle_widgets.connect(self.toggle_widgets)
        self.trigger.open_widgets_hover.connect(self.open_widgets_hover)
        self.trigger.open_full_mode.connect(self.open_full)
        self.trigger.open_settings_requested.connect(self.open_settings)
        self.trigger.exit_requested.connect(self.exit_app)
        self.drawer.open_full_requested.connect(self.open_full)
        self.drawer.settings_requested.connect(self.open_settings)
        self.drawer.timer_changed.connect(self._on_timer_changed)
        self.drawer.timer_finished.connect(self._on_timer_finished)
        self.full_window.exit_requested.connect(self.exit_app)
        self.full_window.minimize_to_tray.connect(self.hide_full_to_tray)
        self.full_window.timer_changed.connect(self._on_timer_changed)
        self.full_window.theme_changed.connect(self._on_theme_changed)
        self._setup_tray()
        self.hotkey_filter = None
        try:
            self.hotkey_filter = HotkeyFilter(self)
            self.hotkey_filter.hotkey_pressed.connect(self.toggle_widgets)
            self.app.installNativeEventFilter(self.hotkey_filter)
            self._register_hotkey()
        except Exception as exc:
            print(f"Hotkey setup error: {exc}")
        self._fullscreen_timer = QTimer(self)
        self._fullscreen_timer.setInterval(500)
        self._fullscreen_timer.timeout.connect(self._check_fullscreen)
        self._fullscreen_timer.start()
        self._was_fullscreen = False
        self.weather_service.start()
        cached = self.weather_service.get_cached()
        if cached is not None:
            self._on_weather_updated(cached)

    def _register_hotkey(self):
        try:
            if self.hotkey_filter is None:
                return False
            hwnd = int(self.app.activeWindow().winId()) if self.app.activeWindow() else 0
            return self.hotkey_filter.register(hwnd)
        except Exception as exc:
            print(f"Hotkey registration error: {exc}")
            return False

    def _setup_tray(self):
        self.tray = QSystemTrayIcon(self)
        self.tray.setIcon(QIcon(create_tray_pixmap()))
        self.tray.setToolTip("Hub-Bar v1.0.0")
        menu = QMenu()
        act_widgets = QAction("Панель виджетов", self)
        act_widgets.triggered.connect(self.toggle_widgets)
        act_full = QAction("Открыть Full Mode", self)
        act_full.triggered.connect(self.open_full)
        act_settings = QAction("Настройки", self)
        act_settings.triggered.connect(self.open_settings)
        act_exit = QAction("Выход", self)
        act_exit.triggered.connect(self.exit_app)
        menu.addAction(act_widgets)
        menu.addAction(act_full)
        menu.addAction(act_settings)
        menu.addSeparator()
        menu.addAction(act_exit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick or reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_full()

    def _on_weather_updated(self, data):
        self.trigger.set_weather(data)
        self.drawer.set_weather(data)
        self.full_window.set_weather(data)

    def _on_weather_error(self, message):
        print(f"Weather error: {message}")
        self.tray.showMessage("Hub-Bar", "Погода временно недоступна, показан кэш", QSystemTrayIcon.MessageIcon.Warning, 3000)

    def _on_timer_changed(self, remaining, total):
        self.trigger.set_timer_state(remaining if remaining >= 0 else None, total)
        self.drawer.set_timer_state(remaining if remaining >= 0 else None, total)
        self.full_window.set_timer_state(remaining if remaining >= 0 else None, total)

    def _on_timer_finished(self):
        self.tray.showMessage("Hub-Bar", "Таймер завершён", QSystemTrayIcon.MessageIcon.Information, 4000)
        self._on_timer_changed(-1, 0)

    def _on_theme_changed(self, theme_name):
        self.drawer.refresh_from_config()
        self.full_window.refresh_from_config()
        self.trigger.update()

    def toggle_widgets(self):
        self.drawer.toggle_drawer(opened_by_hover=False)
        self.trigger.set_widgets_open(self.drawer.is_open())

    def open_widgets_hover(self):
        if not self.drawer.is_open():
            self.drawer.show_drawer(opened_by_hover=True)
            self.trigger.set_widgets_open(True)

    def open_full(self):
        self.drawer.hide_drawer()
        self.trigger.set_widgets_open(False)
        self.full_window.refresh_from_config()
        self.full_window.show()
        self.full_window.raise_()
        self.full_window.activateWindow()

    def open_settings(self):
        self.open_full()
        self.full_window.open_settings_page()

    def hide_full_to_tray(self):
        self.full_window.hide()
        self.tray.showMessage("Hub-Bar", "Hub-Bar свёрнут в трей", QSystemTrayIcon.MessageIcon.Information, 2500)

    def exit_app(self):
        try:
            if self.hotkey_filter is not None:
                self.hotkey_filter.unregister()
                self.app.removeNativeEventFilter(self.hotkey_filter)
        except Exception as exc:
            print(f"Hotkey cleanup error: {exc}")
        self.weather_service.stop()
        self.tray.hide()
        self.app.quit()

    def _check_fullscreen(self):
        if not self.config.hide_in_fullscreen:
            if self._was_fullscreen:
                self.trigger.show()
                self._was_fullscreen = False
            return
        is_fullscreen = False
        if _user32 is not None:
            try:
                hwnd = _user32.GetForegroundWindow()
                if hwnd:
                    rect = (ctypes.c_long * 4)()
                    result = _user32.GetWindowRect(hwnd, rect)
                    if result:
                        left, top, right, bottom = rect[0], rect[1], rect[2], rect[3]
                        screen = QApplication.primaryScreen()
                        if screen is not None:
                            geo = screen.geometry()
                            width = right - left
                            height = bottom - top
                            if width >= geo.width() - 2 and height >= geo.height() - 2:
                                is_fullscreen = True
            except Exception as exc:
                print(f"Fullscreen check error: {exc}")
        if is_fullscreen and not self._was_fullscreen:
            self.trigger.hide()
            if self.drawer.is_open():
                self.drawer.hide_drawer()
                self.trigger.set_widgets_open(False)
            self._was_fullscreen = True
        elif not is_fullscreen and self._was_fullscreen:
            self.trigger.show()
            self.trigger.position_trigger()
            self._was_fullscreen = False


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("HubBar")
    app.setApplicationDisplayName("Hub-Bar v1.0.0")
    app.setOrganizationName("My Windows")
    app.setQuitOnLastWindowClosed(False)
    coordinator = HubBarCoordinator(app)
    coordinator.trigger.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()