# Jarvis

Asistente local en Python con modo texto, memoria en SQLite, comandos simples, conexion a Ollama, personalidad estilo Jarvis y modo voz con palabra de activacion.

## Requisitos

- Windows.
- Python 3.14 o compatible.
- Ollama instalado y ejecutandose.
- Conexion a internet para:
  - Reconocimiento de voz (`recognize_google`).
  - Sintesis de voz con `edge-tts` (recomendado).
- Modelo de Ollama configurado en `config.py`. Actualmente:

```python
MODEL = "llama3.1"
```

Para verificar Ollama:

```powershell
ollama list
ollama ps
```

Si el modelo no esta descargado:

```powershell
ollama pull llama3.1
```

## Instalacion

### Instalacion completa (recomendada)

Usa esto si instalas Jarvis desde cero o quieres dejar todo listo de una vez:

```powershell
cd ruta\a\jarvis
python -m pip install requests
python -m pip install -r requirements-voice.txt
python -m pip install -r requirements-hud.txt
```

### Dependencias por modo

#### Modo texto (minimo)

```powershell
python -m pip install requests
```

Con eso basta para:

```powershell
python jarvis.py
```

#### Modo voz (completo)

```powershell
python -m pip install -r requirements-voice.txt
```

Ese archivo instala:

| Paquete | Para que sirve |
|---------|----------------|
| `SpeechRecognition` | Escuchar y transcribir voz |
| `PyAudio` | Microfono con `SpeechRecognition` |
| `sounddevice` | Microfono alternativo si `PyAudio` falla |
| `numpy` | Audio para `sounddevice` |
| `pyttsx3` | Voz local de respaldo en Windows |
| `edge-tts` | Voz principal de Jarvis (mas natural, masculina) |

Tambien necesitas la dependencia base del cerebro:

```powershell
python -m pip install requests
```

### Instalaciones individuales

Si solo te falta una pieza, instala el paquete concreto:

```powershell
python -m pip install requests
python -m pip install SpeechRecognition
python -m pip install pyttsx3
python -m pip install edge-tts
python -m pip install sounddevice numpy
python -m pip install PyAudio
```

### Verificar que todo esta instalado

```powershell
python -m pip show requests edge-tts pyttsx3 SpeechRecognition sounddevice numpy PyAudio
```

Si un paquete no aparece, instalalo con los comandos de arriba.

### Notas de instalacion

- En Python 3.14, `PyAudio` puede fallar porque requiere Microsoft C++ Build Tools. El proyecto tambien soporta `sounddevice` + `numpy` como alternativa para capturar el microfono.
- `edge-tts` es la voz recomendada para sonar mas como Jarvis. Si no esta instalado, Jarvis usara `pyttsx3` o PowerShell como respaldo.
- `edge-tts` requiere internet al hablar. El reconocimiento de voz con Google tambien requiere internet.

## Uso

### Modo texto

```powershell
python jarvis.py
```

Escribe tu mensaje y presiona Enter.

Para salir:

```text
salir
```

### Modo voz

```powershell
python jarvis.py --voice
```

Di la palabra de activacion:

```text
jarvis
```

Puedes dar la orden en la misma frase:

```text
Jarvis que hora es
Jarvis abre chrome
Jarvis abre el bloc de notas
```

Tambien puedes decir solo:

```text
Jarvis
```

Luego Jarvis dira `A sus ordenes, senor` y esperara la orden.

Al iniciar deberias ver algo como:

```text
Voz seleccionada: edge-tts (es-ES-AlvaroNeural)
```

Para salir del modo voz:

```text
Jarvis salir
```

### Interfaz HUD futurista (punto 2)

Instala dependencias del HUD:

```powershell
python -m pip install -r requirements-hud.txt
```

Abre la interfaz grafica:

```powershell
python jarvis.py --hud
```

Con voz + HUD sincronizados:

```powershell
python jarvis.py --hud --voice
```

La interfaz se abre en `http://127.0.0.1:8765` e incluye:

- Estetica futurista (azul neon, paneles holograficos, radar, scanlines)
- Reloj, clima, bateria y estado de Ollama en tiempo real
- Conversacion visual sincronizada con voz
- Indicadores: `STANDBY`, `ESCUCHANDO`, `PROCESANDO`, `HABLANDO`
- Recordatorios pendientes
- Campo de texto para enviar ordenes desde el HUD

Configuracion en `config.py`:

```python
HUD_ENABLED = False      # True = abrir HUD siempre
HUD_HOST = "127.0.0.1"
HUD_PORT = 8765
HUD_OPEN_BROWSER = True
```

### Modo conversacion continua

Tras activar a Jarvis, puedes seguir hablando **sin repetir** `jarvis` durante `CONVERSATION_TIMEOUT` segundos (por defecto 45).

Ejemplo:

```text
Jarvis que hora es
(Jarvis responde)
que clima hace en Madrid
(continua la conversacion sin decir jarvis otra vez)
```

### Diagnostico del sistema

```powershell
python jarvis.py --health
```

Comprueba internet, Ollama, base de datos y recordatorios pendientes.

### Modo daemon (proactividad en texto)

```powershell
python jarvis.py --daemon
```

Activa recordatorios, alertas de bateria baja y avisos si Ollama deja de responder.

### Arranque rapido en voz

```powershell
.\scripts\start_jarvis.ps1
```

## Comandos disponibles

### Hora

```text
que hora es
hora
```

### Memoria

Guardar un recuerdo:

```text
recordar que mi nombre es Luis
recuerda que me gusta Python
memoriza que trabajo en la noche
guarda que prefiero respuestas cortas
```

Consultar recuerdos:

```text
que recuerdas
que recuerdas de mi
que conversaciones recuerdas
```

### Abrir aplicaciones

Aplicaciones configuradas actualmente:

```text
bloc de notas
notepad
chrome
google chrome
navegador
edge
calculadora
```

Ejemplos:

```text
abre chrome
abre el bloc de notas
abrir calculadora
```

Si la app no esta en la lista, Jarvis responde con las opciones permitidas.

### Clima

```text
clima en Madrid
tiempo en Barcelona
clima de Valencia
```

### Busqueda web

```text
buscar Python
busca quien invento la bombilla
```

### Volumen

```text
subir volumen
bajar volumen
silenciar
```

### Carpetas

```text
abre carpeta documentos
abre carpeta descargas
abre carpeta escritorio
```

### Recordatorios

```text
recuerdame en 30m llamar a Luis
recuerdame a las 18:00 reunion
recordatorios
```

### Sistema

```text
estado del sistema
salud
diagnostico
```

### Agente con herramientas (IA + acciones)

Si el comando no coincide con una regla local, Jarvis usa Ollama con **function calling** para ejecutar acciones como:

- abrir apps
- consultar clima
- buscar en internet
- controlar volumen
- crear recordatorios
- consultar estado del PC

Ejemplo:

```text
necesito el clima de Sevilla y luego abre chrome
```

## Configuracion

La configuracion principal esta en `config.py`.

```python
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.1"
DB_PATH = "memory.db"
OLLAMA_TIMEOUT = 30
WAKE_WORD = "jarvis"
SPEECH_LANGUAGE = "es-ES"

USER_TITLE = "señor"
TTS_ENGINE = "auto"
EDGE_VOICE = "es-ES-AlvaroNeural"

ENABLE_TOOLS = True
MAX_TOOL_ROUNDS = 5
DEFAULT_CITY = "Madrid"
CONVERSATION_MODE = True
CONVERSATION_TIMEOUT = 45
PROACTIVE_ENABLED = True
PROACTIVE_CHECK_INTERVAL = 30
BATTERY_ALERT_THRESHOLD = 20
LOG_FILE = "logs/jarvis.log"

VOICE_RATE = 165
VOICE_VOLUME = 1.0
VOICE_POWERSHELL_RATE = -1
VOICE_WAKE_SECONDS = 6
VOICE_COMMAND_SECONDS = 12
VOICE_PYAUDIO_WAKE_LIMIT = 7
VOICE_PYAUDIO_COMMAND_LIMIT = 14
```

Campos importantes:

- `MODEL`: modelo usado por Ollama.
- `OLLAMA_TIMEOUT`: tiempo maximo de espera para una respuesta de Ollama.
- `WAKE_WORD`: palabra de activacion del modo voz.
- `SPEECH_LANGUAGE`: idioma del reconocimiento de voz.
- `USER_TITLE`: como Jarvis te llama (por defecto `señor`).
- `TTS_ENGINE`: motor de voz. Opciones: `auto`, `edge`, `pyttsx3`, `powershell`.
- `EDGE_VOICE`: voz usada por `edge-tts`.
  - `es-ES-AlvaroNeural`: masculina en espanol (recomendada).
  - `en-GB-RyanNeural`: acento britanico en ingles.
- `VOICE_RATE`: velocidad de respuesta hablada con `pyttsx3`.
- `VOICE_POWERSHELL_RATE`: velocidad si usa PowerShell (`-10` a `10`).
- `ENABLE_TOOLS`: activa function calling con Ollama.
- `CONVERSATION_MODE` / `CONVERSATION_TIMEOUT`: conversacion continua sin repetir `jarvis`.
- `PROACTIVE_ENABLED`: recordatorios y alertas en segundo plano.
- `DEFAULT_CITY`: ciudad por defecto para clima.
- `LOG_FILE`: archivo de logs rotativos.
- `VOICE_WAKE_SECONDS`: segundos que escucha buscando la palabra `jarvis` cuando usa `sounddevice`.
- `VOICE_COMMAND_SECONDS`: segundos que escucha una orden despues de activarse cuando usa `sounddevice`.

Si las frases se cortan, sube estos valores:

```python
VOICE_WAKE_SECONDS = 8
VOICE_COMMAND_SECONDS = 15
```

## Especificacion tecnica

### Entrada principal

Archivo:

```text
jarvis.py
```

Responsabilidades:

- Leer argumentos de consola.
- Crear una instancia de `Brain`.
- Ejecutar modo texto o modo voz.

Modos:

```powershell
python jarvis.py
python jarvis.py --voice
```

### Personalidad

Archivo:

```text
modules/personality.py
```

Responsabilidades:

- Definir el prompt de personalidad estilo J.A.R.V.I.S.
- Generar frases formales con tratamiento `señor`.
- Centralizar frases del modo voz (`A sus ordenes`, `Hasta luego`, etc.).

### Cerebro

Archivo:

```text
modules/brain.py
```

Responsabilidades:

- Procesar cada entrada del usuario.
- Intentar resolver primero con comandos locales.
- Construir el prompt de personalidad para Ollama si no es un comando local.
- Guardar interacciones en memoria.

Flujo:

```text
entrada del usuario
-> handle_command()
-> si hay comando, responde sin Ollama
-> si no hay comando, construye prompt
-> requests.post() a Ollama
-> guarda interaccion
-> devuelve respuesta
```

### Comandos locales

Archivo:

```text
modules/commands.py
```

Responsabilidades:

- Normalizar texto.
- Resolver hora sin usar IA.
- Guardar recuerdos.
- Consultar recuerdos.
- Abrir apps permitidas.

Los comandos locales son mas rapidos porque no llaman al modelo de Ollama.

### Memoria

Archivo:

```text
modules/memory.py
```

Base de datos:

```text
memory.db
```

Motor:

```text
SQLite
```

Tablas:

- `memory`: historial de interacciones.
- `facts`: recuerdos importantes guardados por el usuario.

### Voz

Archivos:

```text
modules/voice.py
modules/speaker.py
```

Responsabilidades:

- Escuchar por microfono.
- Detectar la palabra de activacion.
- Extraer la orden despues de `jarvis`.
- Enviar la orden al `Brain`.
- Leer la respuesta en voz alta con personalidad Jarvis.

Reconocimiento:

- Usa `SpeechRecognition`.
- Intenta usar `PyAudio` si esta disponible.
- Si `PyAudio` no esta disponible, usa `sounddevice` + `numpy`.
- La transcripcion se hace con `recognize_google`, por lo que requiere internet.

Sintesis de voz (orden de prioridad con `TTS_ENGINE = "auto"`):

1. `edge-tts` con la voz configurada en `EDGE_VOICE`.
2. `pyttsx3` con la mejor voz local disponible.
3. PowerShell con `System.Speech.Synthesis` como respaldo.

Proteccion de orden incompleta:

Si el reconocimiento corta la frase y solo entiende algo como:

```text
abre
abrir
recuerda
recordar
guarda
```

Jarvis no manda eso al modelo. Pide repetir:

```text
No le he entendido del todo, senor. Podria repetir la orden, por favor.
```

## Librerias usadas

### Librerias externas

| Libreria | Instalacion | Uso |
|----------|-------------|-----|
| `requests` | `python -m pip install requests` | Comunicacion HTTP con Ollama |
| `SpeechRecognition` | `requirements-voice.txt` | Reconocimiento de voz |
| `PyAudio` | `requirements-voice.txt` | Microfono para `SpeechRecognition` |
| `sounddevice` | `requirements-voice.txt` | Microfono alternativo |
| `numpy` | `requirements-voice.txt` | Audio para `sounddevice` |
| `pyttsx3` | `requirements-voice.txt` | Voz local de respaldo |
| `edge-tts` | `requirements-voice.txt` | Voz principal de Jarvis |
| `fastapi` | `requirements-hud.txt` | API del HUD |
| `uvicorn` | `requirements-hud.txt` | Servidor web del HUD |

### Librerias estandar de Python

- `argparse`: argumentos de consola.
- `sqlite3`: base de datos local.
- `datetime`: hora actual.
- `os`: abrir apps y variables de entorno.
- `subprocess`: ejecutar procesos externos.
- `asyncio`: reproduccion de voz con `edge-tts`.
- `tempfile`: archivos temporales de audio.
- `unicodedata`: normalizacion de texto.
- `re`: deteccion de palabra de activacion.

### Componentes externos

- Ollama: ejecucion local del modelo LLM.
- Google Speech Recognition: transcripcion de voz por internet.
- Microsoft Edge TTS: voces neuronales por internet (`edge-tts`).
- PowerShell `System.Speech.Synthesis`: respaldo para responder con voz en Windows.

## Problemas comunes

### Ollama tarda mucho

La primera respuesta puede tardar porque Ollama carga el modelo en memoria. Con `llama3.1`, esto puede tomar varios segundos. Las respuestas siguientes suelen ser mas rapidas mientras el modelo sigue cargado.

### No detecta bien la orden por voz

Sube los tiempos en `config.py`:

```python
VOICE_WAKE_SECONDS = 8
VOICE_COMMAND_SECONDS = 15
```

Habla en una sola frase cuando sea posible:

```text
Jarvis abre el bloc de notas
```

### PyAudio no instala

En Python 3.14 puede pedir Microsoft C++ Build Tools. El proyecto puede funcionar con:

```powershell
python -m pip install sounddevice numpy
```

### No responde por voz

Verifica que `edge-tts` este instalado:

```powershell
python -m pip install edge-tts
```

Si `edge-tts` no esta disponible, el proyecto intenta `pyttsx3` y luego PowerShell con `System.Speech.Synthesis`. En Windows pueden aparecer voces como `Microsoft Helena Desktop` o `Microsoft Zira Desktop`.

Para forzar un motor concreto, cambia en `config.py`:

```python
TTS_ENGINE = "edge"        # solo edge-tts
TTS_ENGINE = "pyttsx3"     # solo voz local
TTS_ENGINE = "powershell"  # solo PowerShell
```

### edge-tts no funciona

Instalalo o reinstalalo:

```powershell
python -m pip install --upgrade edge-tts
```

Comprueba que tienes internet. Si falla, Jarvis usara el motor de respaldo automaticamente.

### No conecta con Ollama

Verifica que Ollama este abierto:

```powershell
ollama ps
```

Y que la URL coincida con:

```python
OLLAMA_URL = "http://localhost:11434/api/generate"
```
