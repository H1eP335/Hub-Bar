"""Hub-Bar v1.0.0 - weather_service.py
Open-Meteo without API key, QThread worker, 15 min refresh, WMO mapping.
"""
import time
import requests
from PyQt6.QtCore import QObject, QThread, QTimer, pyqtSignal


OPEN_METEO_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude={lat}&longitude={lon}"
    "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m"
    "&hourly=temperature_2m,weather_code"
    "&forecast_days=2&timezone=auto"
)

WMO_MAP = {
    0: ("Ясно", "sun"),
    1: ("Преимущественно ясно", "sun"),
    2: ("Переменная облачность", "cloud_sun"),
    3: ("Облачно", "cloud"),
    45: ("Туман", "fog"),
    48: ("Туман", "fog"),
    51: ("Морось", "rain"),
    53: ("Морось", "rain"),
    55: ("Морось", "rain"),
    56: ("Морось", "rain"),
    57: ("Морось", "rain"),
    61: ("Небольшой дождь", "rain"),
    63: ("Дождь", "rain"),
    65: ("Сильный дождь", "rain"),
    66: ("Дождь", "rain"),
    67: ("Дождь", "rain"),
    71: ("Небольшой снег", "snow"),
    73: ("Снег", "snow"),
    75: ("Сильный снег", "snow"),
    77: ("Снег", "snow"),
    80: ("Ливень", "rain"),
    81: ("Ливень", "rain"),
    82: ("Сильный ливень", "rain"),
    85: ("Снегопад", "snow"),
    86: ("Снегопад", "snow"),
    95: ("Гроза", "storm"),
    96: ("Гроза", "storm"),
    99: ("Гроза", "storm"),
}


def wmo_info(code):
    try:
        numeric = int(code)
    except Exception:
        numeric = 0
    if numeric in WMO_MAP:
        return WMO_MAP[numeric]
    return ("Облачно", "cloud")


def wmo_to_russian(code):
    return wmo_info(code)[0]


def wmo_to_icon_type(code):
    return wmo_info(code)[1]


def format_temperature(value):
    try:
        number = float(value)
    except Exception:
        return "--°C"
    sign = "+" if number > 0 else ""
    return f"{sign}{number:.0f}°C"


def build_weather_payload(payload, latitude, longitude):
    current = payload.get("current", {})
    hourly = payload.get("hourly", {})
    temp = current.get("temperature_2m", 0)
    feels = current.get("apparent_temperature", temp)
    code = current.get("weather_code", 3)
    wind = current.get("wind_speed_10m", 0)
    humidity = current.get("relative_humidity_2m", 0)
    description, icon_type = wmo_info(code)
    hourly_temps = hourly.get("temperature_2m", [])
    hourly_codes = hourly.get("weather_code", [])
    hourly_times = hourly.get("time", [])
    forecast = []
    now_index = 0
    current_time = current.get("time", "")
    for idx in range(len(hourly_times)):
        if hourly_times[idx] >= current_time:
            now_index = idx
            break
    for offset in range(8):
        pos = now_index + offset
        if pos < len(hourly_temps):
            item_code = hourly_codes[pos] if pos < len(hourly_codes) else code
            item_desc, item_icon = wmo_info(item_code)
            forecast.append({
                "time": hourly_times[pos],
                "temp": hourly_temps[pos],
                "code": item_code,
                "description": item_desc,
                "icon": item_icon,
            })
    hourly_24 = []
    for pos in range(now_index, min(now_index + 24, len(hourly_temps))):
        item_code = hourly_codes[pos] if pos < len(hourly_codes) else code
        hourly_24.append({
            "time": hourly_times[pos],
            "temp": hourly_temps[pos],
            "code": item_code,
        })
    result = {
        "temperature": temp,
        "feels_like": feels,
        "weather_code": code,
        "description": description,
        "icon": icon_type,
        "wind_speed": wind,
        "humidity": humidity,
        "forecast_8h": forecast,
        "hourly_24": hourly_24,
        "latitude": latitude,
        "longitude": longitude,
        "timestamp": time.time(),
        "formatted_temp": format_temperature(temp),
    }
    return result


def fetch_weather_sync(latitude, longitude):
    url = OPEN_METEO_URL.format(lat=latitude, lon=longitude)
    response = requests.get(url, timeout=10)
    response.raise_for_status()
    payload = response.json()
    return build_weather_payload(payload, latitude, longitude)


class WeatherWorker(QThread):
    weather_updated = pyqtSignal(dict)
    weather_error = pyqtSignal(str)

    def __init__(self, latitude=55.6366, longitude=51.8245, parent=None):
        super().__init__(parent)
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self._cached = None

    def set_location(self, latitude, longitude):
        self.latitude = float(latitude)
        self.longitude = float(longitude)

    def run(self):
        try:
            data = fetch_weather_sync(self.latitude, self.longitude)
            self._cached = data
            self.weather_updated.emit(data)
        except Exception as exc:
            message = str(exc)
            if self._cached is not None:
                self.weather_updated.emit(self._cached)
            self.weather_error.emit(message)


class WeatherService(QObject):
    weather_updated = pyqtSignal(dict)
    weather_error = pyqtSignal(str)

    def __init__(self, latitude=55.6366, longitude=51.8245, parent=None):
        super().__init__(parent)
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.last_data = None
        self.worker = None
        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(15 * 60 * 1000)
        self.refresh_timer.timeout.connect(self.refresh)

    def start(self):
        self.refresh()
        self.refresh_timer.start()

    def stop(self):
        self.refresh_timer.stop()
        if self.worker is not None and self.worker.isRunning():
            self.worker.quit()
            self.worker.wait(2000)

    def refresh(self):
        if self.worker is not None and self.worker.isRunning():
            return
        self.worker = WeatherWorker(self.latitude, self.longitude, self)
        self.worker.weather_updated.connect(self._on_weather)
        self.worker.weather_error.connect(self.weather_error.emit)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_worker_finished(self):
        sender = self.sender()
        if sender is not None:
            sender.deleteLater()

    def _on_weather(self, data):
        self.last_data = data
        self.weather_updated.emit(data)

    def set_location(self, latitude, longitude):
        self.latitude = float(latitude)
        self.longitude = float(longitude)
        self.refresh()

    def get_cached(self):
        return self.last_data