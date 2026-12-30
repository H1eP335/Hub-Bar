"""Hub-Bar v1.0.0 - config_manager.py
Config stored in %APPDATA%\\HubBar\\config.json
"""
import json
import os
from pathlib import Path


ALL_CARDS = ["weather", "clock", "countdown", "tasks", "cat", "playground"]
CARD_TITLES = {
    "weather": "Погода",
    "clock": "Часы и таймер",
    "countdown": "Обратный отсчёт",
    "tasks": "Быстрые заметки",
    "cat": "Hub Cat",
    "playground": "Playground",
}


class ConfigManager:
    def __init__(self):
        appdata = os.environ.get("APPDATA", str(Path.home()))
        self.config_dir = Path(appdata) / "HubBar"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.config_dir / "config.json"
        self.data = self._defaults()
        self.load()

    def _defaults(self):
        return {
            "theme": "deep_cyber",
            "enabled_cards_full": list(ALL_CARDS),
            "order_full": list(ALL_CARDS),
            "enabled_cards_widgets": list(ALL_CARDS),
            "order_widgets": list(ALL_CARDS),
            "locked_trigger": False,
            "hide_in_fullscreen": True,
            "enable_hub_cat": True,
            "enable_playground": True,
            "cat_color": "cyber_black",
            "cat_accessory": "none",
            "alarms": [
                {"time": "07:00", "label": "Подъём", "enabled": True},
                {"time": "09:00", "label": "Старт работы", "enabled": True},
            ],
            "countdown_events": [
                {"name": "Новый год", "date": "2027-01-01"},
                {"name": "День рождения", "date": "2026-09-15"},
            ],
            "quick_notes": [
                {"text": "Проверить погоду в Нижнекамске", "done": False},
                {"text": "Запустить Hub-Bar из автозагрузки", "done": False},
            ],
            "density": "comfortable",
            "autostart": False,
            "trigger_x": 8,
            "latitude": 55.6366,
            "longitude": 51.8245,
            "city_name": "Нижнекамск",
        }

    def load(self):
        if self.config_path.exists():
            try:
                raw = self.config_path.read_text(encoding="utf-8")
                loaded = json.loads(raw)
                defaults = self._defaults()
                for key in defaults:
                    if key in loaded:
                        defaults[key] = loaded[key]
                self.data = defaults
            except Exception as exc:
                self.data = self._defaults()
                self.save()
        else:
            self.save()

    def save(self):
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            text = json.dumps(self.data, ensure_ascii=False, indent=2)
            self.config_path.write_text(text, encoding="utf-8")
        except Exception as exc:
            print(f"HubBar config save error: {exc}")

    def get(self, key, default=None):
        if key in self.data:
            return self.data[key]
        return default

    def set(self, key, value):
        self.data[key] = value
        self.save()

    def __getattr__(self, name):
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        data = self.__dict__.get("data")
        if isinstance(data, dict) and name in data:
            return data[name]
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

    def reset_to_defaults(self):
        self.data = self._defaults()
        self.save()

    @property
    def theme(self):
        return self.get("theme", "deep_cyber")

    @theme.setter
    def theme(self, value):
        self.set("theme", value)

    @property
    def locked_trigger(self):
        return bool(self.get("locked_trigger", False))

    @locked_trigger.setter
    def locked_trigger(self, value):
        self.set("locked_trigger", bool(value))

    @property
    def hide_in_fullscreen(self):
        return bool(self.get("hide_in_fullscreen", True))

    @hide_in_fullscreen.setter
    def hide_in_fullscreen(self, value):
        self.set("hide_in_fullscreen", bool(value))

    @property
    def enable_hub_cat(self):
        return bool(self.get("enable_hub_cat", True))

    @enable_hub_cat.setter
    def enable_hub_cat(self, value):
        self.set("enable_hub_cat", bool(value))

    @property
    def enable_playground(self):
        return bool(self.get("enable_playground", True))

    @enable_playground.setter
    def enable_playground(self, value):
        self.set("enable_playground", bool(value))

    @property
    def cat_color(self):
        return self.get("cat_color", "cyber_black")

    @cat_color.setter
    def cat_color(self, value):
        self.set("cat_color", str(value))

    @property
    def cat_accessory(self):
        return self.get("cat_accessory", "none")

    @cat_accessory.setter
    def cat_accessory(self, value):
        self.set("cat_accessory", str(value))

    def is_card_enabled(self, card_name, mode="widgets"):
        if mode == "full":
            enabled = self.get("enabled_cards_full", list(ALL_CARDS))
        else:
            enabled = self.get("enabled_cards_widgets", list(ALL_CARDS))
        return card_name in enabled

    def set_card_enabled(self, card_name, enabled, mode="widgets"):
        key = "enabled_cards_full" if mode == "full" else "enabled_cards_widgets"
        current = list(self.get(key, list(ALL_CARDS)))
        if enabled and card_name not in current:
            current.append(card_name)
        if not enabled and card_name in current:
            current.remove(card_name)
        self.set(key, current)

    def card_order(self, mode="widgets"):
        key = "order_full" if mode == "full" else "order_widgets"
        order = list(self.get(key, list(ALL_CARDS)))
        for card_name in ALL_CARDS:
            if card_name not in order:
                order.append(card_name)
        return order

    def set_card_order(self, order, mode="widgets"):
        key = "order_full" if mode == "full" else "order_widgets"
        self.set(key, list(order))

    def get_alarms(self):
        return list(self.get("alarms", []))

    def set_alarms(self, alarms):
        self.set("alarms", list(alarms))

    def get_countdown_events(self):
        return list(self.get("countdown_events", []))

    def set_countdown_events(self, events):
        self.set("countdown_events", list(events))

    def get_quick_notes(self):
        return list(self.get("quick_notes", []))

    def set_quick_notes(self, notes):
        self.set("quick_notes", list(notes))