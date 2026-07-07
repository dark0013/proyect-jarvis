import threading
import time
from datetime import datetime

from config import (
    BATTERY_ALERT_THRESHOLD,
    PROACTIVE_CHECK_INTERVAL,
    PROACTIVE_ENABLED,
    USER_TITLE,
)
from modules.health import check_ollama
from modules.logger import setup_logger
from modules.personality import with_title
from modules.tools import get_battery_status


logger = setup_logger("jarvis.proactive")


class ProactiveMonitor:
    def __init__(self, memory, on_alert=None):
        self.memory = memory
        self.on_alert = on_alert or self._default_alert
        self._stop_event = threading.Event()
        self._thread = None
        self._battery_alert_sent = False
        self._ollama_alert_sent = False

    def _default_alert(self, message):
        print(f"\n[ALERTA] {message}\n")

    def start(self):
        if not PROACTIVE_ENABLED:
            return

        if self._thread and self._thread.is_alive():
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        logger.info("Monitor proactivo iniciado")

    def stop(self):
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=2)
        logger.info("Monitor proactivo detenido")

    def _loop(self):
        while not self._stop_event.is_set():
            try:
                self._check_reminders()
                self._check_battery()
                self._check_ollama()
            except Exception as error:
                logger.exception("Error en monitor proactivo: %s", error)

            self._stop_event.wait(PROACTIVE_CHECK_INTERVAL)

    def _check_reminders(self):
        now_text = datetime.now().isoformat(sep=" ", timespec="seconds")
        due = self.memory.get_due_reminders(now_text)
        for reminder in due:
            message = with_title(
                f"Recordatorio: {reminder['text']}"
            )
            self.on_alert(message)
            self.memory.mark_reminder_delivered(reminder["id"])
            logger.info("Recordatorio entregado: %s", reminder["text"])

    def _check_battery(self):
        battery = get_battery_status()
        if not battery or battery.get("percent") is None:
            return

        if battery["plugged"]:
            self._battery_alert_sent = False
            return

        if battery["percent"] <= BATTERY_ALERT_THRESHOLD and not self._battery_alert_sent:
            message = with_title(
                f"La bateria esta al {battery['percent']} por ciento"
            )
            self.on_alert(message)
            self._battery_alert_sent = True
            logger.info("Alerta de bateria: %s%%", battery["percent"])

    def _check_ollama(self):
        status = check_ollama()
        if status.get("ok"):
            if self._ollama_alert_sent:
                self.on_alert(with_title("Ollama volvio a estar en linea"))
            self._ollama_alert_sent = False
            return

        if not self._ollama_alert_sent:
            self.on_alert(with_title("Ollama no responde en este momento"))
            self._ollama_alert_sent = True
            logger.warning("Ollama fuera de linea")