from datetime import datetime
import os
import subprocess
import unicodedata

from config import USER_TITLE
from modules.personality import action_done, clarify, confirm, opening, with_title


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


def handle_command(text: str, memory):
    normalized = clean_text(text)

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
        app_name = normalize_app_name(normalized)
        command = APPS.get(app_name)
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
            return opening(f"Abriendo {app_name}.")
        except OSError:
            return with_title(f"No he podido abrir {app_name}")

    return None
