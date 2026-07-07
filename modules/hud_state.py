import time
from threading import Lock


class HudState:
    def __init__(self):
        self._lock = Lock()
        self.mode = "idle"
        self.last_user = ""
        self.last_response = ""
        self.transcript = ""
        self.alert = ""
        self.updated_at = time.time()
        self._listeners = []

    def set_mode(self, mode):
        with self._lock:
            self.mode = mode
            self.updated_at = time.time()

    def set_transcript(self, text):
        with self._lock:
            self.transcript = text
            self.updated_at = time.time()

    def set_exchange(self, user_text, response_text):
        with self._lock:
            self.last_user = user_text
            self.last_response = response_text
            self.transcript = ""
            self.mode = "idle"
            self.updated_at = time.time()

    def set_alert(self, message):
        with self._lock:
            self.alert = message
            self.updated_at = time.time()

    def clear_alert(self):
        with self._lock:
            self.alert = ""
            self.updated_at = time.time()

    def snapshot(self):
        with self._lock:
            return {
                "mode": self.mode,
                "last_user": self.last_user,
                "last_response": self.last_response,
                "transcript": self.transcript,
                "alert": self.alert,
                "updated_at": self.updated_at,
            }


hud_state = HudState()