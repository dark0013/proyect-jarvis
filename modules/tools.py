import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

import requests

from config import DEFAULT_CITY, USER_TITLE, WEB_SEARCH_TIMEOUT
from modules.commands import APPS, clean_text, normalize_app_name, open_app_by_name
from modules.personality import action_done, clarify, opening, with_title


def get_tool_definitions():
    return [
        {
            "type": "function",
            "function": {
                "name": "get_current_time",
                "description": "Obtiene la hora actual del sistema.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "open_application",
                "description": "Abre una aplicacion permitida en Windows.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "app_name": {
                            "type": "string",
                            "description": "Nombre de la app: chrome, edge, bloc de notas, calculadora, etc.",
                        }
                    },
                    "required": ["app_name"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "open_folder",
                "description": "Abre una carpeta del usuario.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "folder": {
                            "type": "string",
                            "description": "Carpeta: escritorio, documentos, descargas, musica, imagenes.",
                        }
                    },
                    "required": ["folder"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "remember_fact",
                "description": "Guarda un hecho importante en memoria persistente.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "fact": {"type": "string", "description": "Hecho a recordar."}
                    },
                    "required": ["fact"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "recall_memory",
                "description": "Consulta recuerdos guardados y conversacion reciente.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Consulta el clima actual de una ciudad.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "Ciudad para consultar el clima.",
                        }
                    },
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "web_search",
                "description": "Busca informacion breve en internet.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string", "description": "Consulta de busqueda."}
                    },
                    "required": ["query"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "control_volume",
                "description": "Controla el volumen del sistema.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "action": {
                            "type": "string",
                            "enum": ["subir", "bajar", "silenciar"],
                            "description": "Accion de volumen.",
                        }
                    },
                    "required": ["action"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "create_reminder",
                "description": "Crea un recordatorio para una hora concreta.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "text": {"type": "string", "description": "Texto del recordatorio."},
                        "when": {
                            "type": "string",
                            "description": "Hora en formato HH:MM o minutos desde ahora (ej: 30m).",
                        },
                    },
                    "required": ["text", "when"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "list_reminders",
                "description": "Lista recordatorios pendientes.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
        {
            "type": "function",
            "function": {
                "name": "get_system_status",
                "description": "Obtiene estado del PC: bateria, hora y servicios.",
                "parameters": {"type": "object", "properties": {}},
            },
        },
    ]


FOLDER_ALIASES = {
    "escritorio": "Desktop",
    "desktop": "Desktop",
    "documentos": "Documents",
    "descargas": "Downloads",
    "downloads": "Downloads",
    "musica": "Music",
    "music": "Music",
    "imagenes": "Pictures",
    "fotos": "Pictures",
    "pictures": "Pictures",
}


def _send_volume_key(key_name):
    mapping = {
        "subir": "{VOLUME_UP}",
        "bajar": "{VOLUME_DOWN}",
        "silenciar": "{VOLUME_MUTE}",
    }
    key = mapping.get(key_name)
    if not key:
        return clarify("Accion de volumen no valida.")

    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            f"(New-Object -ComObject WScript.Shell).SendKeys('{key}')",
        ],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    labels = {
        "subir": "He subido el volumen",
        "bajar": "He bajado el volumen",
        "silenciar": "He silenciado el audio",
    }
    return action_done(labels[key_name])


def _resolve_folder(folder_name):
    normalized = clean_text(folder_name)
    target = FOLDER_ALIASES.get(normalized, folder_name)
    path = Path.home() / target
    if path.exists():
        return path
    return None


def _parse_reminder_time(when_text):
    from datetime import timedelta

    when_text = when_text.strip().lower()
    now = datetime.now()

    minute_match = re.fullmatch(r"(\d+)\s*(m|min|minutos?)", when_text)
    if minute_match:
        minutes = int(minute_match.group(1))
        return now.replace(microsecond=0) + timedelta(minutes=minutes)

    hour_match = re.fullmatch(r"(\d{1,2}):(\d{2})", when_text)
    if hour_match:
        hour = int(hour_match.group(1))
        minute = int(hour_match.group(2))
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        return target

    return None


def parse_reminder_command(text):
    normalized = clean_text(text)
    patterns = [
        (r"recuerdame en (\d+)\s*(m|min|minutos?)\s+(.+)", lambda m: f"{m.group(1)}m", 3),
        (r"recuerdame a las (\d{1,2}:\d{2})\s+(.+)", lambda m: m.group(1), 2),
        (r"recuerdame (\d{1,2}:\d{2})\s+(.+)", lambda m: m.group(1), 2),
    ]

    for pattern, when_builder, text_group in patterns:
        match = re.fullmatch(pattern, normalized)
        if not match:
            continue
        when_text = when_builder(match)
        reminder_text = match.group(text_group).strip()
        remind_at = _parse_reminder_time(when_text)
        if remind_at and reminder_text:
            return remind_at, reminder_text

    return None, None


def get_weather(city=None):
    city = (city or DEFAULT_CITY).strip()
    try:
        response = requests.get(
            f"https://wttr.in/{quote_plus(city)}?format=j1",
            timeout=WEB_SEARCH_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
        current = data["current_condition"][0]
        temp = current.get("temp_C", "?")
        desc = current.get("weatherDesc", [{}])[0].get("value", "sin datos")
        humidity = current.get("humidity", "?")
        return (
            f"Clima en {city}: {desc}, {temp}°C, humedad {humidity}%."
        )
    except requests.RequestException:
        return with_title(f"No he podido consultar el clima de {city}")


def web_search(query):
    query = query.strip()
    if not query:
        return clarify("Indiqueme que desea buscar.")

    try:
        response = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q": query,
                "format": "json",
                "no_html": 1,
                "skip_disambig": 1,
            },
            timeout=WEB_SEARCH_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()
        abstract = (data.get("AbstractText") or "").strip()
        heading = (data.get("Heading") or "").strip()
        related = [
            item.get("Text", "").strip()
            for item in data.get("RelatedTopics", [])[:3]
            if isinstance(item, dict) and item.get("Text")
        ]

        if abstract:
            prefix = f"{heading}: " if heading else ""
            return f"{prefix}{abstract}"

        if related:
            return "Resultados breves: " + " | ".join(related)

        return clarify(f"No encontre resultados claros para '{query}'.")
    except requests.RequestException:
        return with_title("No he podido completar la busqueda en internet")


def get_battery_status():
    try:
        import ctypes

        class SYSTEM_POWER_STATUS(ctypes.Structure):
            _fields_ = [
                ("ACLineStatus", ctypes.c_byte),
                ("BatteryFlag", ctypes.c_byte),
                ("BatteryLifePercent", ctypes.c_byte),
                ("SystemStatusFlag", ctypes.c_byte),
                ("BatteryLifeTime", ctypes.c_ulong),
                ("BatteryFullLifeTime", ctypes.c_ulong),
            ]

        status = SYSTEM_POWER_STATUS()
        if not ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            return None

        percent = status.BatteryLifePercent
        if percent == 255:
            return {"plugged": status.ACLineStatus == 1, "percent": None}

        return {
            "plugged": status.ACLineStatus == 1,
            "percent": int(percent),
        }
    except Exception:
        return None


def get_system_status():
    now = datetime.now().strftime("%H:%M:%S")
    battery = get_battery_status()
    lines = [f"Hora local: {now}"]

    if battery is None:
        lines.append("Bateria: no disponible")
    elif battery["percent"] is None:
        state = "conectado a corriente" if battery["plugged"] else "sin datos de bateria"
        lines.append(f"Bateria: {state}")
    else:
        state = "conectado" if battery["plugged"] else "con bateria"
        lines.append(f"Bateria: {battery['percent']}% ({state})")

    return "\n".join(lines)


def execute_tool(name, arguments, memory):
    args = arguments or {}
    if isinstance(args, str):
        try:
            args = json.loads(args)
        except json.JSONDecodeError:
            args = {}

    if name == "get_current_time":
        return with_title(f"Son las {datetime.now().strftime('%H:%M:%S')}")

    if name == "open_application":
        return open_app_by_name(args.get("app_name", ""))

    if name == "open_folder":
        folder = args.get("folder", "")
        path = _resolve_folder(folder)
        if not path:
            options = ", ".join(sorted(set(FOLDER_ALIASES.keys())))
            return clarify(f"No reconozco la carpeta '{folder}'. Opciones: {options}")
        os.startfile(path)
        return opening(f"Abriendo {folder}.")

    if name == "remember_fact":
        fact = args.get("fact", "").strip()
        if memory.remember(fact):
            memory.log_action("remember_fact", fact)
            return action_done(f"Recordare que {fact}")
        return clarify("Indiqueme que desea que recuerde.")

    if name == "recall_memory":
        facts = memory.get_facts()
        recent = memory.get_recent_interactions(limit=5)
        lines = []
        if facts:
            lines.append("Recuerdos:")
            lines.extend(f"- {fact}" for fact in facts)
        if recent:
            lines.append("Conversacion reciente:")
            lines.extend(
                f"- {row['user_text']} -> {row['response']}" for row in recent
            )
        return "\n".join(lines) if lines else "Sin recuerdos guardados."

    if name == "get_weather":
        return get_weather(args.get("city"))

    if name == "web_search":
        return web_search(args.get("query", ""))

    if name == "control_volume":
        return _send_volume_key(clean_text(args.get("action", "")))

    if name == "create_reminder":
        text = args.get("text", "").strip()
        when = args.get("when", "").strip()
        remind_at = _parse_reminder_time(when)
        if not text or remind_at is None:
            return clarify(
                "Use una hora HH:MM o minutos como 30m. Ejemplo: crear recordatorio en 15m."
            )
        memory.add_reminder(text, remind_at.isoformat(sep=" "))
        memory.log_action("create_reminder", f"{text} @ {remind_at}")
        return action_done(
            f"Recordatorio programado para las {remind_at.strftime('%H:%M')}: {text}"
        )

    if name == "list_reminders":
        reminders = memory.get_pending_reminders()
        if not reminders:
            return "No hay recordatorios pendientes."
        return "\n".join(
            f"- {row['remind_at']}: {row['text']}" for row in reminders
        )

    if name == "get_system_status":
        return get_system_status()

    return clarify(f"No reconozco la herramienta '{name}'.")