import re
import os
import subprocess

import pyttsx3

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
    SPEECH_LANGUAGE,
    VOICE_COMMAND_SECONDS,
    VOICE_PYAUDIO_COMMAND_LIMIT,
    VOICE_PYAUDIO_WAKE_LIMIT,
    VOICE_RATE,
    VOICE_WAKE_SECONDS,
    WAKE_WORD,
)


class PowerShellSpeaker:
    def __init__(self, rate=0):
        self.rate = rate

    def say(self, text):
        env = os.environ.copy()
        env["JARVIS_SPEECH_TEXT"] = text
        env["JARVIS_SPEECH_RATE"] = str(self.rate)
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "Add-Type -AssemblyName System.Speech; "
                    "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                    "$s.Rate = [int]$env:JARVIS_SPEECH_RATE; "
                    "$s.Speak($env:JARVIS_SPEECH_TEXT)"
                ),
            ],
            env=env,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def runAndWait(self):
        return None


class VoiceAssistant:
    def __init__(self, brain):
        self.brain = brain
        self.wake_word = WAKE_WORD.lower()
        self.recognizer = self._build_recognizer()
        self.speaker = self._build_speaker()

    def _build_recognizer(self):
        if sr is None:
            return None

        recognizer = sr.Recognizer()
        recognizer.dynamic_energy_threshold = True
        recognizer.pause_threshold = 0.8
        recognizer.phrase_threshold = 0.25
        return recognizer

    def _build_speaker(self):
        try:
            speaker = pyttsx3.init()
            speaker.setProperty("rate", VOICE_RATE)
            return speaker
        except Exception:
            return PowerShellSpeaker()

    def speak(self, text):
        if not text:
            return

        self.speaker.say(text)
        self.speaker.runAndWait()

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

    def _extract_command(self, text):
        normalized = text.lower().strip()
        pattern = rf"\b{re.escape(self.wake_word)}\b"
        match = re.search(pattern, normalized)
        if not match:
            return None

        return text[match.end():].strip(" ,.:;")

    def _is_incomplete_command(self, command):
        normalized = command.lower().strip()
        return normalized in {"abre", "abrir", "recuerda", "recordar", "guarda"}

    def run(self):
        if sr is None:
            print("Falta instalar SpeechRecognition.")
            return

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

        print(f"Modo voz activo. Di '{WAKE_WORD}' para activarme.")
        print("Di 'salir' despues de activarme para terminar.")
        self.speak("Modo voz activo.")

        with microphone as source:
            print("Calibrando ruido ambiente...")
            self.recognizer.adjust_for_ambient_noise(source, duration=1)

            while True:
                print(f"Escuchando palabra de activacion: {WAKE_WORD}")
                heard = self._listen_once(
                    source,
                    phrase_time_limit=VOICE_PYAUDIO_WAKE_LIMIT,
                )

                if heard == "__speech_service_error__":
                    message = "No puedo conectar con el servicio de reconocimiento de voz."
                    print(message)
                    self.speak(message)
                    continue

                if not heard:
                    continue

                print(f"Oido: {heard}")
                command = self._extract_command(heard)
                if command is None:
                    continue

                if not command:
                    self.speak("Te escucho.")
                    print("Esperando orden...")
                    command = self._listen_once(
                        source,
                        timeout=VOICE_PYAUDIO_WAKE_LIMIT,
                        phrase_time_limit=VOICE_PYAUDIO_COMMAND_LIMIT,
                    )

                if not command or self._is_incomplete_command(command):
                    self.speak("No te entendi completo. Repite la orden.")
                    continue

                print(f"Tu: {command}")
                if command.lower().strip() == "salir":
                    self.speak("Hasta luego.")
                    break

                response = self.brain.process(command)
                print("Jarvis:")
                print(response)
                self.speak(response)

    def _run_sounddevice(self):
        print(f"Modo voz activo. Di '{WAKE_WORD}' para activarme.")
        print("Usando sounddevice porque PyAudio no esta disponible.")
        print("Di 'salir' despues de activarme para terminar.")
        self.speak("Modo voz activo.")

        while True:
            print(f"Escuchando palabra de activacion: {WAKE_WORD}")
            heard = self._listen_with_sounddevice(seconds=VOICE_WAKE_SECONDS)

            if heard == "__speech_service_error__":
                message = "No puedo conectar con el servicio de reconocimiento de voz."
                print(message)
                self.speak(message)
                continue

            if not heard:
                continue

            print(f"Oido: {heard}")
            command = self._extract_command(heard)
            if command is None:
                continue

            if not command:
                self.speak("Te escucho.")
                print("Esperando orden...")
                command = self._listen_with_sounddevice(seconds=VOICE_COMMAND_SECONDS)

            if not command or self._is_incomplete_command(command):
                self.speak("No te entendi completo. Repite la orden.")
                continue

            print(f"Tu: {command}")
            if command.lower().strip() == "salir":
                self.speak("Hasta luego.")
                break

            response = self.brain.process(command)
            print("Jarvis:")
            print(response)
            self.speak(response)
