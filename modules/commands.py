from datetime import datetime
import os
import re
import subprocess
import unicodedata

from config import USER_TITLE
from modules.personality import action_done, clarify, confirm, greeting, opening, with_title


APPS = {
    "bloc de notas": "notepad.exe",
    "notepad": "notepad.exe",
    "chrome": "cmd /c start chrome",
    "google chrome": "cmd /c start chrome",
    "navegador": "cmd /c start microsoft-edge:",
    "edge": "cmd /c start microsoft-edge:",
    "calculadora": "calc.exe",
}


def clean_text(text):
    text = text.lower().strip()
    normalized = unicodedata.normalize("NFD", text)
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def normalize_app_name(text):
    app_name = text.replace("abrir ", "", 1).replace("abre ", "", 1).strip()

    for article in ("el ", "la ", "los ", "las "):
        if app_name.startswith(article):
            return app_name[len(article):].strip()

    return app_name


def build_memory_response(memory):
    facts = memory.get_facts()
    recent = memory.get_recent_interactions(limit=5)
    lines = []

    if facts:
        lines.append("Recuerdos importantes:")
        lines.extend(f"- {fact}" for fact in facts)

    if recent:
        if lines:
            lines.append("")
        lines.append("Conversacion reciente:")
        lines.extend(
            f"- Tu dijiste: {row['user_text']} | Yo respondi: {row['response']}"
            for row in recent
        )

    if not lines:
        return clarify(
            "Aun no tengo recuerdos ni conversaciones guardadas. "
            "Para guardar algo importante, puede decirme: recordar que ..."
        )

    return "\n".join(lines)


def open_app_by_name(app_name):
    normalized = clean_text(app_name)
    normalized = normalize_app_name(f"abrir {normalized}")
    command = APPS.get(normalized)
    if not command:
        options = ", ".join(sorted(APPS))
        return clarify(
            f"No tengo permiso para abrir '{app_name}'. "
            f"Opciones disponibles: {options}"
        )

    try:
        if command.startswith("cmd "):
            subprocess.Popen(command, shell=True)
        else:
            os.startfile(command)
        return opening(f"Abriendo {normalized}.")
    except OSError:
        return with_title(f"No he podido abrir {normalized}")


GREETINGS = {
    "hola",
    "hola jarvis",
    "hey jarvis",
    "buenos dias",
    "buenas tardes",
    "buenas noches",
    "saludos",
}


def handle_command(text: str, memory):
    normalized = clean_text(text)

    if normalized in GREETINGS:
        return greeting()

    if normalized in {"hora", "que hora es", "que hora es?"}:
        return with_title(f"Son las {datetime.now().strftime('%H:%M:%S')}")

    if normalized in {
        "como haces para recordar",
        "como hago para que recuerdes",
        "como hago para que tengas recuerdos",
        "que hago para que recuerdes",
        "que hago para que tengas recuerdo de mi",
        "que hago para que tengas recuerdos de mi",
    }:
        return confirm(
            "Puede decirme: recordar que ... "
            "Por ejemplo: recordar que mi nombre es Luis."
        )

    memory_prefixes = (
        "recordar que ",
        "recuerda que ",
        "memoriza que ",
        "guarda que ",
    )
    matched_prefix = next(
        (prefix for prefix in memory_prefixes if normalized.startswith(prefix)),
        None
    )
    if matched_prefix:
        fact = text.strip()[len(matched_prefix):].strip()
        if memory.remember(fact):
            return action_done(f"Recordare que {fact}")
        return clarify("Indiqueme que desea que recuerde.")

    if normalized in {
        "recuerdas de mi",
        "recuerdas de mi?",
        "que recuerdas de mi",
        "que recuerdas de mi?",
        "que recuerdas",
        "que recuerdas?",
        "que conversaciones recuerdas",
        "que conversaciones recuerdas?",
    }:
        return build_memory_response(memory)

    if normalized.startswith("abrir ") or normalized.startswith("abre "):
        return open_app_by_name(normalize_app_name(normalized))

    if normalized in {"estado", "estado del sistema", "como esta el sistema"}:
        from modules.tools import get_system_status

        return get_system_status()

    if normalized.startswith("clima") or normalized.startswith("tiempo"):
        from modules.tools import get_weather

        city = re.sub(r"^(clima|tiempo)\s+(en|de)?\s*", "", normalized).strip()
        return get_weather(city or None)

    if normalized.startswith("buscar ") or normalized.startswith("busca "):
        from modules.tools import web_search

        query = text.split(" ", 1)[-1].strip()
        return web_search(query)

    if "volumen" in normalized or normalized in {"silenciar", "mute"}:
        from modules.tools import _send_volume_key

        if "subir" in normalized:
            return _send_volume_key("subir")
        if "bajar" in normalized:
            return _send_volume_key("bajar")
        if "silenciar" in normalized or normalized in {"silenciar", "mute"}:
            return _send_volume_key("silenciar")
        return clarify("Puede decir: subir volumen, bajar volumen o silenciar.")

    if normalized.startswith("abre carpeta ") or normalized.startswith("abrir carpeta "):
        from modules.tools import _resolve_folder

        folder = normalized.split("carpeta ", 1)[-1].strip()
        path = _resolve_folder(folder)
        if not path:
            return clarify(f"No reconozco la carpeta '{folder}'.")
        os.startfile(path)
        return opening(f"Abriendo {folder}.")

    if normalized.startswith("recuerdame "):
        from modules.tools import parse_reminder_command

        remind_at, reminder_text = parse_reminder_command(text)
        if remind_at is None:
            return clarify(
                "Ejemplo: recuerdame en 30m llamar a Luis "
                "o recuerdame a las 18:00 reunion."
            )
        memory.add_reminder(reminder_text, remind_at.isoformat(sep=" "))
        return action_done(
            f"Recordatorio para las {remind_at.strftime('%H:%M')}: {reminder_text}"
        )

    if normalized in {"recordatorios", "mis recordatorios", "que recordatorios tengo"}:
        reminders = memory.get_pending_reminders()
        if not reminders:
            return "No hay recordatorios pendientes."
        return "\n".join(
            f"- {row['remind_at']}: {row['text']}" for row in reminders
        )

    if normalized in {"salud", "health", "diagnostico", "diagnostico del sistema"}:
        from modules.health import format_health_report, run_health_check

        return format_health_report(run_health_check(memory))

    return None
