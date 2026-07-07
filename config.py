OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_URL = f"{OLLAMA_BASE_URL}/api/generate"
OLLAMA_CHAT_URL = f"{OLLAMA_BASE_URL}/api/chat"
MODEL = "llama3.1"
DB_PATH = "memory.db"
OLLAMA_TIMEOUT = 45
WAKE_WORD = "jarvis"
SPEECH_LANGUAGE = "es-ES"

# Personalidad Jarvis
USER_TITLE = "señor"

# Agente y herramientas
ENABLE_TOOLS = True
MAX_TOOL_ROUNDS = 5
DEFAULT_CITY = "Madrid"
WEB_SEARCH_TIMEOUT = 10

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

# Conversacion continua (punto 5)
CONVERSATION_MODE = True
CONVERSATION_TIMEOUT = 45

# Proactividad (punto 4)
PROACTIVE_ENABLED = True
PROACTIVE_CHECK_INTERVAL = 30
BATTERY_ALERT_THRESHOLD = 20

# Fiabilidad (punto 7)
LOG_FILE = "logs/jarvis.log"
LOG_LEVEL = "INFO"

# HUD (punto 2)
HUD_ENABLED = False
HUD_HOST = "127.0.0.1"
HUD_PORT = 8765
HUD_OPEN_BROWSER = True
HUD_WITH_VOICE = True