"""Hub-Bar v1.0.1 - main.py
Entry point, coordinator, tray, Alt+W hotkey (safe polling), fullscreen detector.

Crash-fix относительно v1.0.0:
  1) ПОЛНОСТЬЮ УДАЛЁН QAbstractNativeEventFilter / nativeEventFilter.
     В PyQt6 он возвращает (bool, int) через sip.voidptr — любая ошибка
     в ctypes.cast(message) роняет процесс на уровне C++ без traceback.
     Особенно смертельно в --windowed .exe (трей на 1 сек и тихий выход).
  2) Alt+W теперь опрашивается через GetAsyncKeyState в QTimer (80 мс).
     Это 100% Python-уровень, безопасно для потоков и для --windowed.
  3) ВСЕ WinAPI-вызовы типизированы (argtypes/restype) и обёрнуты в try/except:
     GetAsyncKeyState / GetForegroundWindow / GetWindowRect.
  4) ВСЕ слоты погоды/таймера/темы обёрнуты в try/except — сетевой поток
     WeatherService больше не может уронить GUI.
  5) Установлен sys.excepthook + threading.excepthook -> QMessageBox.critical
     + запись в hubbar_crash.log. Тихих смертей больше нет.
  6) TaskbarTrigger гарантированно показывается в левом нижнем углу (x=8):
     show() -> position_trigger() -> move(8, bottom) + доводка singleShot.
  7) app.setQuitOnLastWindowClosed(False) — приложение живёт в трее.
"""
import ctypes
import os
import sys
import threading
import traceback

from PyQt6.QtCore import QObject, QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap, QBrush, QPen, QAction
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox

from config_manager import ConfigManager
from weather_service import WeatherService
from taskbar_trigger import TaskbarTrigger
from widgets_drawer import WidgetsDrawer
from full_window import FullWindow


# ---------------------------------------------------------------- WinAPI ---
try:
    _user32 = ctypes.windll.user32
except Exception:
    _user32 = None

VK_MENU = 0x12          # Alt (любой)
VK_W = 0x57             # W
TRIGGER_X = 8           # <-- требуемый X левого нижнего угла
TRIGGER_BOTTOM_MARGIN = 10
HOTKEY_POLL_MS = 80
FULLSCREEN_POLL_MS = 500


def _configure_winapi():
    """Задать корректные argtypes/restype — обязательно на 64-бит."""
    if _user32 is None:
        return
    try:
        _user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
        _user32.GetAsyncKeyState.restype = ctypes.c_short
    except Exception as exc:
        print(f"[winapi] GetAsyncKeyState typing error: {exc}")
    try:
        _user32.GetForegroundWindow.argtypes = []
        _user32.GetForegroundWindow.restype = ctypes.c_void_p
    except Exception as exc:
        print(f"[winapi] GetForegroundWindow typing error: {exc}")
    try:
        _user32.GetWindowRect.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_long)]
        _user32.GetWindowRect.restype = ctypes.c_bool
    except Exception as exc:
        print(f"[winapi] GetWindowRect typing error: {exc}")


_configure_winapi()


def _crash_log_path():
    try:
        base = os.path.dirname(os.path.abspath(sys.argv[0]))
        return os.path.join(base, "hubbar_crash.log")
    except Exception:
        return "hubbar_crash.log"


def _write_crash_log(text):
    try:
        with open(_crash_log_path(), "a", encoding="utf-8") as f:
            f.write(text + "\n")
    except Exception:
        pass


def _qt_excepthook(exc_type, exc_value, exc_tb):
    """Глобальный перехват: лог + видимое окно вместо тишины."""
    try:
        tb_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        print(f"[FATAL] Uncaught exception:\n{tb_text}")
        _write_crash_log("=" * 60 + "\n" + tb_text)
    except Exception:
        tb_text = f"{exc_type}: {exc_value}"
    try:
        app = QApplication.instance()
        if app is not None:
            QMessageBox.critical(
                None,
                "Hub-Bar — ошибка",
                "Произошла необработанная ошибка:\n\n"
                f"{exc_value}\n\n"
                "Подробности записаны в hubbar_crash.log.\n"
                "Приложение продолжит работу в трее.",
            )
    except Exception as exc:
        print(f"[FATAL] excepthook dialog error: {exc}")


def _thread_excepthook(args):
    try:
        _qt_excepthook(args.exc_type, args.exc_value, args.exc_traceback)
    except Exception as exc:
        print(f"[FATAL] thread excepthook error: {exc}")


def _alt_w_pressed():
    """Безопасный опрос Alt+W. True только пока обе клавиши зажаты."""
    if _user32 is None:
        return False
    try:
        alt = _user32.GetAsyncKeyState(VK_MENU) & 0x8000
        w = _user32.GetAsyncKeyState(VK_W) & 0x8000
        return bool(alt and w)
    except Exception as exc:
        print(f"[hotkey] GetAsyncKeyState error: {exc}")
        return False


def _foreground_is_fullscreen():
    """Безопасная проверка: foreground-окно перекрывает весь экран?"""
    if _user32 is None:
        return False
    try:
        hwnd = _user32.GetForegroundWindow()
        if not hwnd:
            return False
        rect = (ctypes.c_long * 4)()
        try:
            ok = _user32.GetWindowRect(hwnd, rect)
        except Exception as exc:
            print(f"[fullscreen] GetWindowRect error: {exc}")
            return False
        if not ok:
            return False
        left, top, right, bottom = int(rect[0]), int(rect[1]), int(rect[2]), int(rect[3])
        width = right - left
        height = bottom - top
        try:
            screen = QApplication.primaryScreen()
            if screen is None:
                return False
            geo = screen.geometry()
            return width >= geo.width() - 2 and height >= geo.height() - 2
        except Exception as exc:
            print(f"[fullscreen] geometry error: {exc}")
            return False
    except Exception as exc:
        print(f"[fullscreen] check error: {exc}")
        return False


def create_tray_pixmap():
    """Иконка трея. С fallback, чтобы никогда не уронить старт."""
    try:
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        try:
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
        finally:
            try:
                painter.end()
            except Exception:
                pass
        return pixmap
    except Exception as exc:
        print(f"[tray] create_tray_pixmap error: {exc}")
        try:
            fallback = QPixmap(64, 64)
            fallback.fill(QColor("#111B2B"))
            return fallback
        except Exception:
            return QPixmap()


class AltWHotkeyPoller(QObject):
    """Безопасная замена RegisterHotKey/nativeEventFilter.

    Опрашивает GetAsyncKeyState(VK_MENU)+GetAsyncKeyState(VK_W) в QTimer
    и испускает hotkey_pressed ОДИН раз по фронту нажатия.
    """

    hotkey_pressed = pyqtSignal()

    def __init__(self, parent=None, interval_ms=HOTKEY_POLL_MS):
        super().__init__(parent)
        self._prev_down = False
        self._timer = QTimer(self)
        try:
            self._timer.setInterval(int(interval_ms))
        except Exception:
            self._timer.setInterval(80)
        self._timer.timeout.connect(self._check)

    def start(self):
        try:
            if not self._timer.isActive():
                self._timer.start()
        except Exception as exc:
            print(f"[hotkey] poller start error: {exc}")

    def stop(self):
        try:
            if self._timer.isActive():
                self._timer.stop()
        except Exception as exc:
            print(f"[hotkey] poller stop error: {exc}")

    def _check(self):
        try:
            down = _alt_w_pressed()
        except Exception as exc:
            print(f"[hotkey] poll error: {exc}")
            return
        try:
            if down and not self._prev_down:
                self.hotkey_pressed.emit()
            self._prev_down = bool(down)
        except Exception as exc:
            print(f"[hotkey] emit error: {exc}")


class HubBarCoordinator(QObject):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.config = ConfigManager()
        try:
            self.weather_service = WeatherService(
                latitude=float(self.config.get("latitude", 55.6366)),
                longitude=float(self.config.get("longitude", 51.8245)),
                parent=self,
            )
        except Exception as exc:
            print(f"[coordinator] WeatherService init error: {exc}")
            raise
        try:
            self.weather_service.weather_updated.connect(self._on_weather_updated)
        except Exception as exc:
            print(f"[coordinator] weather_updated connect error: {exc}")
        try:
            self.weather_service.weather_error.connect(self._on_weather_error)
        except Exception as exc:
            print(f"[coordinator] weather_error connect error: {exc}")

        self.trigger = TaskbarTrigger(self.config)
        self.drawer = WidgetsDrawer(self.config, self.weather_service)
        self.full_window = FullWindow(self.config, self.weather_service)

        self._connect_triggers()
        self._setup_tray()
        self._setup_hotkey_poller()
        self._setup_fullscreen_timer()

        try:
            self.weather_service.start()
        except Exception as exc:
            print(f"[coordinator] weather start error: {exc}")
        try:
            cached = self.weather_service.get_cached()
        except Exception as exc:
            print(f"[coordinator] weather cache error: {exc}")
            cached = None
        if cached is not None:
            try:
                self._on_weather_updated(cached)
            except Exception as exc:
                print(f"[coordinator] cached weather apply error: {exc}")

        # Гарантия: триггер виден в левом нижнем углу (x=8).
        try:
            self._ensure_trigger_visible()
        except Exception as exc:
            print(f"[trigger] ensure visible error: {exc}")
        try:
            QTimer.singleShot(350, self._ensure_trigger_visible)
            QTimer.singleShot(1500, self._ensure_trigger_visible)
        except Exception as exc:
            print(f"[trigger] reassert scheduling error: {exc}")

    # ---------------------------------------------------------- wiring ---
    def _connect_triggers(self):
        pairs = [
            (getattr(self.trigger, "toggle_widgets", None), self.toggle_widgets),
            (getattr(self.trigger, "open_widgets_hover", None), self.open_widgets_hover),
            (getattr(self.trigger, "open_full_mode", None), self.open_full),
            (getattr(self.trigger, "open_settings_requested", None), self.open_settings),
            (getattr(self.trigger, "exit_requested", None), self.exit_app),
            (getattr(self.drawer, "open_full_requested", None), self.open_full),
            (getattr(self.drawer, "settings_requested", None), self.open_settings),
            (getattr(self.drawer, "timer_changed", None), self._on_timer_changed),
            (getattr(self.drawer, "timer_finished", None), self._on_timer_finished),
            (getattr(self.full_window, "exit_requested", None), self.exit_app),
            (getattr(self.full_window, "minimize_to_tray", None), self.hide_full_to_tray),
            (getattr(self.full_window, "timer_changed", None), self._on_timer_changed),
            (getattr(self.full_window, "theme_changed", None), self._on_theme_changed),
        ]
        for signal, slot in pairs:
            try:
                if signal is not None:
                    signal.connect(slot)
            except Exception as exc:
                print(f"[coordinator] signal connect error ({slot.__name__}): {exc}")

    def _setup_hotkey_poller(self):
        self.hotkey_poller = None
        try:
            self.hotkey_poller = AltWHotkeyPoller(self, HOTKEY_POLL_MS)
            self.hotkey_poller.hotkey_pressed.connect(self.toggle_widgets)
            self.hotkey_poller.start()
            print("[hotkey] Alt+W polling started (GetAsyncKeyState, 80ms)")
        except Exception as exc:
            print(f"[hotkey] poller setup error: {exc}")
            self.hotkey_poller = None

    def _setup_fullscreen_timer(self):
        self._fullscreen_timer = QTimer(self)
        try:
            self._fullscreen_timer.setInterval(FULLSCREEN_POLL_MS)
        except Exception:
            self._fullscreen_timer.setInterval(500)
        try:
            self._fullscreen_timer.timeout.connect(self._check_fullscreen)
        except Exception as exc:
            print(f"[fullscreen] timer connect error: {exc}")
        try:
            self._fullscreen_timer.start()
        except Exception as exc:
            print(f"[fullscreen] timer start error: {exc}")
        self._was_fullscreen = False

    # ------------------------------------------------------------ tray ---
    def _setup_tray(self):
        try:
            self.tray = QSystemTrayIcon(self)
        except Exception as exc:
            print(f"[tray] QSystemTrayIcon init error: {exc}")
            raise
        try:
            self.tray.setIcon(QIcon(create_tray_pixmap()))
            self.tray.setToolTip("Hub-Bar v1.0.1")
        except Exception as exc:
            print(f"[tray] icon/tooltip error: {exc}")
        try:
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
        except Exception as exc:
            print(f"[tray] menu build error: {exc}")
        try:
            self.tray.activated.connect(self._on_tray_activated)
        except Exception as exc:
            print(f"[tray] activated connect error: {exc}")
        try:
            self.tray.show()
        except Exception as exc:
            print(f"[tray] show error: {exc}")

    def _safe_tray_message(self, title, text, icon=QSystemTrayIcon.MessageIcon.Information, ms=3000):
        try:
            self.tray.showMessage(title, text, icon, ms)
        except Exception as exc:
            print(f"[tray] showMessage error: {exc}")

    def _on_tray_activated(self, reason):
        try:
            if reason in (QSystemTrayIcon.ActivationReason.DoubleClick,
                          QSystemTrayIcon.ActivationReason.Trigger):
                self.open_full()
        except Exception as exc:
            print(f"[tray] activated handler error: {exc}")

    # -------------------------------------------------- weather slots ---
    def _on_weather_updated(self, data):
        try:
            self.trigger.set_weather(data)
        except Exception as exc:
            print(f"[weather] trigger.set_weather error: {exc}")
        try:
            self.drawer.set_weather(data)
        except Exception as exc:
            print(f"[weather] drawer.set_weather error: {exc}")
        try:
            self.full_window.set_weather(data)
        except Exception as exc:
            print(f"[weather] full_window.set_weather error: {exc}")

    def _on_weather_error(self, message):
        try:
            print(f"[weather] error: {message}")
        except Exception:
            pass
        try:
            self._safe_tray_message(
                "Hub-Bar",
                "Погода временно недоступна, показан кэш",
                QSystemTrayIcon.MessageIcon.Warning,
                3000,
            )
        except Exception as exc:
            print(f"[weather] error notify failed: {exc}")

    # ---------------------------------------------------- other slots ---
    def _on_timer_changed(self, remaining, total):
        try:
            value = remaining if remaining >= 0 else None
        except Exception:
            value = None
        for target, name in ((self.trigger, "trigger"), (self.drawer, "drawer"), (self.full_window, "full")):
            try:
                target.set_timer_state(value, total)
            except Exception as exc:
                print(f"[timer] {name}.set_timer_state error: {exc}")

    def _on_timer_finished(self):
        try:
            self._safe_tray_message(
                "Hub-Bar", "Таймер завершён",
                QSystemTrayIcon.MessageIcon.Information, 4000,
            )
        except Exception as exc:
            print(f"[timer] finished notify error: {exc}")
        try:
            self._on_timer_changed(-1, 0)
        except Exception as exc:
            print(f"[timer] finished reset error: {exc}")

    def _on_theme_changed(self, theme_name):
        try:
            self.drawer.refresh_from_config()
        except Exception as exc:
            print(f"[theme] drawer refresh error: {exc}")
        try:
            self.full_window.refresh_from_config()
        except Exception as exc:
            print(f"[theme] full_window refresh error: {exc}")
        try:
            self.trigger.update()
        except Exception as exc:
            print(f"[theme] trigger update error: {exc}")

    # -------------------------------------------------------- actions ---
    def toggle_widgets(self):
        try:
            self.drawer.toggle_drawer(opened_by_hover=False)
        except Exception as exc:
            print(f"[action] toggle_drawer error: {exc}")
            return
        try:
            self.trigger.set_widgets_open(self.drawer.is_open())
        except Exception as exc:
            print(f"[action] set_widgets_open error: {exc}")

    def open_widgets_hover(self):
        try:
            if not self.drawer.is_open():
                self.drawer.show_drawer(opened_by_hover=True)
                self.trigger.set_widgets_open(True)
        except Exception as exc:
            print(f"[action] open_widgets_hover error: {exc}")

    def open_full(self):
        try:
            self.drawer.hide_drawer()
        except Exception as exc:
            print(f"[action] hide_drawer error: {exc}")
        try:
            self.trigger.set_widgets_open(False)
        except Exception as exc:
            print(f"[action] set_widgets_open(False) error: {exc}")
        try:
            self.full_window.refresh_from_config()
        except Exception as exc:
            print(f"[action] full refresh error: {exc}")
        try:
            self.full_window.show()
            self.full_window.raise_()
            self.full_window.activateWindow()
        except Exception as exc:
            print(f"[action] full show error: {exc}")

    def open_settings(self):
        try:
            self.open_full()
        except Exception as exc:
            print(f"[action] open_settings/open_full error: {exc}")
        try:
            self.full_window.open_settings_page()
        except Exception as exc:
            print(f"[action] open_settings_page error: {exc}")

    def hide_full_to_tray(self):
        try:
            self.full_window.hide()
        except Exception as exc:
            print(f"[action] full hide error: {exc}")
        try:
            self._safe_tray_message(
                "Hub-Bar", "Hub-Bar свёрнут в трей",
                QSystemTrayIcon.MessageIcon.Information, 2500,
            )
        except Exception as exc:
            print(f"[action] tray notify error: {exc}")

    def exit_app(self):
        try:
            if getattr(self, "hotkey_poller", None) is not None:
                self.hotkey_poller.stop()
        except Exception as exc:
            print(f"[exit] hotkey poller stop error: {exc}")
        try:
            self.weather_service.stop()
        except Exception as exc:
            print(f"[exit] weather stop error: {exc}")
        try:
            self.tray.hide()
        except Exception as exc:
            print(f"[exit] tray hide error: {exc}")
        try:
            self.app.quit()
        except Exception as exc:
            print(f"[exit] app.quit error: {exc}")

    # ------------------------------------------------- trigger corner ---
    def _ensure_trigger_visible(self):
        """Гарантия: TaskbarTrigger показан в левом нижнем углу, x=8."""
        try:
            self.trigger.show()
        except Exception as exc:
            print(f"[trigger] show error: {exc}")
            return
        try:
            if hasattr(self.trigger, "position_trigger"):
                try:
                    self.trigger.position_trigger()
                except Exception as exc:
                    print(f"[trigger] position_trigger error: {exc}")
        except Exception as exc:
            print(f"[trigger] position check error: {exc}")
        # Жёсткая доводка: x = 8, y = низ доступной геометрии.
        try:
            screen = QApplication.primaryScreen()
            if screen is not None:
                try:
                    avail = screen.availableGeometry()
                except Exception:
                    avail = screen.geometry()
                try:
                    w = self.trigger.width() or 48
                except Exception:
                    w = 48
                try:
                    h = self.trigger.height() or 48
                except Exception:
                    h = 48
                x = TRIGGER_X
                y = avail.bottom() - h - TRIGGER_BOTTOM_MARGIN
                try:
                    cur = self.trigger.pos()
                    if cur.x() != x or abs(cur.y() - y) > 4:
                        self.trigger.move(x, y)
                except Exception:
                    try:
                        self.trigger.move(x, y)
                    except Exception as exc:
                        print(f"[trigger] move error: {exc}")
                try:
                    print(f"[trigger] ensured at x={x}, y={y} (w={w}, h={h})")
                except Exception:
                    pass
            try:
                self.trigger.raise_()
            except Exception:
                pass
        except Exception as exc:
            print(f"[trigger] corner pin error: {exc}")

    # ------------------------------------------------------- fullscreen ---
    def _check_fullscreen(self):
        try:
            hide_in_fs = bool(getattr(self.config, "hide_in_fullscreen", True))
        except Exception as exc:
            print(f"[fullscreen] config read error: {exc}")
            hide_in_fs = True
        if not hide_in_fs:
            try:
                if self._was_fullscreen:
                    self.trigger.show()
                    self._was_fullscreen = False
            except Exception as exc:
                print(f"[fullscreen] restore error: {exc}")
            return
        try:
            is_fullscreen = _foreground_is_fullscreen()
        except Exception as exc:
            print(f"[fullscreen] detect error: {exc}")
            return
        try:
            if is_fullscreen and not self._was_fullscreen:
                try:
                    self.trigger.hide()
                except Exception as exc:
                    print(f"[fullscreen] trigger hide error: {exc}")
                try:
                    if self.drawer.is_open():
                        self.drawer.hide_drawer()
                        self.trigger.set_widgets_open(False)
                except Exception as exc:
                    print(f"[fullscreen] drawer hide error: {exc}")
                self._was_fullscreen = True
            elif not is_fullscreen and self._was_fullscreen:
                try:
                    self._ensure_trigger_visible()
                except Exception as exc:
                    print(f"[fullscreen] trigger restore error: {exc}")
                self._was_fullscreen = False
        except Exception as exc:
            print(f"[fullscreen] state switch error: {exc}")


def main():
    sys.excepthook = _qt_excepthook
    try:
        threading.excepthook = _thread_excepthook
    except Exception as exc:
        print(f"[init] threading.excepthook install error: {exc}")

    app = None
    try:
        app = QApplication(sys.argv)
    except Exception as exc:
        print(f"[init] QApplication error: {exc}")
        try:
            _write_crash_log(f"QApplication fatal: {exc}\n{traceback.format_exc()}")
        except Exception:
            pass
        sys.exit(1)

    try:
        app.setApplicationName("HubBar")
        app.setApplicationDisplayName("Hub-Bar v1.0.1")
        app.setOrganizationName("My Windows")
        # Критично для жизни в трее: иначе закрытие последнего окна = выход.
        app.setQuitOnLastWindowClosed(False)
    except Exception as exc:
        print(f"[init] app meta error: {exc}")

    coordinator = None
    try:
        coordinator = HubBarCoordinator(app)
    except Exception as exc:
        tb = traceback.format_exc()
        print(f"[init] Coordinator fatal:\n{tb}")
        _write_crash_log(tb)
        try:
            QMessageBox.critical(None, "Hub-Bar — ошибка запуска", f"Не удалось запустить Hub-Bar:\n\n{exc}\n\nСм. hubbar_crash.log")
        except Exception:
            pass
        sys.exit(1)

    # Финальная гарантия видимости триггера (x=8, левый низ).
    try:
        coordinator.trigger.show()
    except Exception as exc:
        print(f"[init] trigger show error: {exc}")
    try:
        coordinator._ensure_trigger_visible()
    except Exception as exc:
        print(f"[init] trigger ensure error: {exc}")

    try:
        code = app.exec()
    except Exception as exc:
        tb = traceback.format_exc()
        print(f"[init] app.exec fatal:\n{tb}")
        _write_crash_log(tb)
        try:
            QMessageBox.critical(None, "Hub-Bar — ошибка", f"Цикл событий упал:\n\n{exc}")
        except Exception:
            pass
        sys.exit(1)
    sys.exit(code)


if __name__ == "__main__":
    main()