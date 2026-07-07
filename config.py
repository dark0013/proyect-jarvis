OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.1"
DB_PATH = "memory.db"
OLLAMA_TIMEOUT = 30
WAKE_WORD = "jarvis"
SPEECH_LANGUAGE = "es-ES"

# Personalidad Jarvis
USER_TITLE = "señor"

# Voz: auto intenta edge-tts, luego pyttsx3, luego PowerShell
# Opciones: auto | edge | pyttsx3 | powershell
TTS_ENGINE = "auto"
# es-ES-AlvaroNeural: masculina en espanol | en-GB-RyanNeural: britanica en ingles
EDGE_VOICE = "es-ES-AlvaroNeural"

# Voces locales de Windows / pyttsx3 (prioridad de coincidencia)
VOICE_PREFERRED_NAMES = [
    "George",
    "David",
    "Alvaro",
    "Pablo",
    "Jorge",
    "Mark",
    "Richard",
]
VOICE_PREFERRED_LOCALES = ["en-GB", "es-ES", "es-MX"]

VOICE_RATE = 165
VOICE_VOLUME = 1.0
VOICE_POWERSHELL_RATE = -1
VOICE_WAKE_SECONDS = 6
VOICE_COMMAND_SECONDS = 12
VOICE_PYAUDIO_WAKE_LIMIT = 7
VOICE_PYAUDIO_COMMAND_LIMIT = 14
