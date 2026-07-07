import re
import time

try:
    import speech_recognition as sr
except ImportError:
    sr = None

try:
    import numpy as np
    import sounddevice as sd
except ImportError:
    np = None
    sd = None

from config import (
    CONVERSATION_MODE,
    CONVERSATION_TIMEOUT,
    SPEECH_LANGUAGE,
    VOICE_COMMAND_SECONDS,
    VOICE_PYAUDIO_COMMAND_LIMIT,
    VOICE_PYAUDIO_WAKE_LIMIT,
    VOICE_WAKE_SECONDS,
    WAKE_WORD,
)
from modules.hud_state import hud_state
from modules.personality import voice_phrase
from modules.proactive import ProactiveMonitor
from modules.speaker import JarvisSpeaker


class VoiceAssistant:
    def __init__(self, brain):
        self.brain = brain
        self.wake_word = WAKE_WORD.lower()
        self.recognizer = self._build_recognizer()
        self.speaker = JarvisSpeaker()
        self.conversation_deadline = 0
        self.monitor = ProactiveMonitor(
            brain.memory,
            on_alert=self._handle_alert,
        )

    def _build_recognizer(self):
        if sr is None:
            return None

        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 0.8
        recognizer.phrase_threshold = 0.25
        return recognizer

    def speak(self, text):
        if not text:
            return

        hud_state.set_mode("speaking")
        self.speaker.say(text)
        self.speaker.runAndWait()
        hud_state.set_mode("idle")

    def _handle_alert(self, message):
        print(f"\n[ALERTA] {message}\n")
        hud_state.set_alert(message)
        self.speak(message)
        hud_state.clear_alert()

    def _audio_to_text(self, audio):
        try:
            return self.recognizer.recognize_google(
                audio,
                language=SPEECH_LANGUAGE,
            ).strip()
        except sr.UnknownValueError:
            return None
        except sr.RequestError:
            return "__speech_service_error__"

    def _listen_once(self, microphone, timeout=None, phrase_time_limit=8):
        try:
            audio = self.recognizer.listen(
                microphone,
                timeout=timeout,
                phrase_time_limit=phrase_time_limit,
            )
        except sr.WaitTimeoutError:
            return None

        return self._audio_to_text(audio)

    def _listen_with_sounddevice(self, seconds=5, sample_rate=16000):
        if sd is None or np is None:
            return None

        recording = sd.rec(
            int(seconds * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype="int16",
        )
        sd.wait()

        audio_bytes = np.asarray(recording).tobytes()
        audio = sr.AudioData(audio_bytes, sample_rate, 2)
        return self._audio_to_text(audio)

    def _extract_command(self, text, require_wake_word=True):
        normalized = text.lower().strip()
        pattern = rf"\b{re.escape(self.wake_word)}\b"
        match = re.search(pattern, normalized)

        if require_wake_word:
            if not match:
                return None
            return text[match.end():].strip(" ,.:;")

        if match:
            extracted = text[match.end():].strip(" ,.:;")
            return extracted or None
        return text.strip()

    def _is_incomplete_command(self, command):
        normalized = command.lower().strip()
        return normalized in {"abre", "abrir", "recuerda", "recordar", "guarda"}

    def _activate_conversation(self):
        if CONVERSATION_MODE:
            self.conversation_deadline = time.time() + CONVERSATION_TIMEOUT

    def _conversation_active(self):
        return CONVERSATION_MODE and time.time() < self.conversation_deadline

    def _print_startup(self):
        print(f"Modo voz activo. Di '{WAKE_WORD}' para activarme.")
        if CONVERSATION_MODE:
            print(
                f"Tras activarme, puedes seguir hablando sin decir '{WAKE_WORD}' "
                f"durante {CONVERSATION_TIMEOUT} segundos."
            )
        print("Di 'salir' despues de activarme para terminar.")
        print(f"Voz seleccionada: {self.speaker.describe()}")

    def _handle_command(self, command):
        print(f"Tu: {command}")
        if command.lower().strip() == "salir":
            self.speak(voice_phrase("goodbye"))
            return False

        response = self.brain.process(command)
        print("Jarvis:")
        print(response)
        self.speak(response)
        self._activate_conversation()
        return True

    def _process_heard_text(self, heard, require_wake_word):
        if heard == "__speech_service_error__":
            message = voice_phrase("speech_error")
            print(message)
            self.speak(message)
            return "continue"

        if not heard:
            return "continue"

        print(f"Oido: {heard}")
        hud_state.set_mode("listening")
        hud_state.set_transcript(heard)
        command = self._extract_command(heard, require_wake_word=require_wake_word)
        if command is None:
            return "continue"

        if not command:
            hud_state.set_mode("listening")
            self.speak(voice_phrase("listening"))
            return "await_order"

        if self._is_incomplete_command(command):
            self.speak(voice_phrase("misunderstood"))
            return "continue"

        if not self._handle_command(command):
            return "exit"

        return "continue"

    def run(self):
        if sr is None:
            print("Falta instalar SpeechRecognition.")
            return

        self.monitor.start()

        try:
            microphone = sr.Microphone()
        except (AttributeError, OSError) as error:
            if sd is None or np is None:
                print("No puedo usar el microfono.")
                print("Instala PyAudio o sounddevice.")
                print(f"Detalle: {error}")
                return

            self._run_sounddevice()
            return

        self._print_startup()
        self.speak(voice_phrase("voice_ready"))

        with microphone as source:
            print("Calibrando ruido ambiente...")
            self.recognizer.adjust_for_ambient_noise(source, duration=1)

            while True:
                require_wake_word = not self._conversation_active()
                if require_wake_word:
                    print(f"Escuchando palabra de activacion: {WAKE_WORD}")
                    heard = self._listen_once(
                        source,
                        phrase_time_limit=VOICE_PYAUDIO_WAKE_LIMIT,
                    )
                    state = self._process_heard_text(heard, require_wake_word=True)
                    if state == "exit":
                        break
                    if state == "await_order":
                        print("Esperando orden...")
                        heard = self._listen_once(
                            source,
                            timeout=VOICE_PYAUDIO_WAKE_LIMIT,
                            phrase_time_limit=VOICE_PYAUDIO_COMMAND_LIMIT,
                        )
                        command = self._extract_command(heard or "", require_wake_word=False)
                        if not command or self._is_incomplete_command(command):
                            self.speak(voice_phrase("misunderstood"))
                            continue
                        if not self._handle_command(command):
                            break
                    continue

                print("Modo conversacion activo...")
                heard = self._listen_once(
                    source,
                    timeout=CONVERSATION_TIMEOUT,
                    phrase_time_limit=VOICE_PYAUDIO_COMMAND_LIMIT,
                )
                if heard is None:
                    print("Conversacion finalizada por inactividad.")
                    self.conversation_deadline = 0
                    continue

                state = self._process_heard_text(heard, require_wake_word=False)
                if state == "exit":
                    break

        self.monitor.stop()

    def _run_sounddevice(self):
        self._print_startup()
        print("Usando sounddevice porque PyAudio no esta disponible.")
        self.speak(voice_phrase("voice_ready"))
        self.monitor.start()

        try:
            while True:
                require_wake_word = not self._conversation_active()
                if require_wake_word:
                    print(f"Escuchando palabra de activacion: {WAKE_WORD}")
                    heard = self._listen_with_sounddevice(seconds=VOICE_WAKE_SECONDS)
                    state = self._process_heard_text(heard, require_wake_word=True)
                    if state == "exit":
                        break
                    if state == "await_order":
                        print("Esperando orden...")
                        heard = self._listen_with_sounddevice(seconds=VOICE_COMMAND_SECONDS)
                        command = self._extract_command(heard or "", require_wake_word=False)
                        if not command or self._is_incomplete_command(command):
                            self.speak(voice_phrase("misunderstood"))
                            continue
                        if not self._handle_command(command):
                            break
                    continue

                print("Modo conversacion activo...")
                heard = self._listen_with_sounddevice(seconds=VOICE_COMMAND_SECONDS)
                if not heard:
                    print("Conversacion finalizada por inactividad.")
                    self.conversation_deadline = 0
                    continue

                state = self._process_heard_text(heard, require_wake_word=False)
                if state == "exit":
                    break
        finally:
            self.monitor.stop()