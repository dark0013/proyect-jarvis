import socket

import requests

from config import MODEL, OLLAMA_BASE_URL, OLLAMA_CHAT_URL


def check_internet(host="1.1.1.1", port=53, timeout=2):
    try:
        socket.setdefaulttimeout(timeout)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((host, port))
        return True
    except OSError:
        return False


def check_ollama(timeout=5):
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=timeout)
        response.raise_for_status()
        models = [item.get("name", "") for item in response.json().get("models", [])]
        model_ready = any(MODEL in name for name in models)
        return {
            "ok": True,
            "models": models,
            "configured_model": MODEL,
            "configured_model_available": model_ready,
        }
    except requests.RequestException as error:
        return {"ok": False, "error": str(error)}


def check_database(memory):
    try:
        facts = memory.get_facts(limit=1)
        reminders = memory.get_pending_reminders()
        return {
            "ok": True,
            "facts_count": len(memory.get_facts(limit=1000)),
            "pending_reminders": len(reminders),
            "sample_fact": facts[0] if facts else None,
        }
    except Exception as error:
        return {"ok": False, "error": str(error)}


def run_health_check(memory):
    return {
        "internet": check_internet(),
        "ollama": check_ollama(),
        "database": check_database(memory),
        "chat_endpoint": OLLAMA_CHAT_URL,
    }


def format_health_report(report):
    lines = ["Estado de sistemas:"]

    internet = "en linea" if report["internet"] else "sin conexion"
    lines.append(f"- Internet: {internet}")

    ollama = report["ollama"]
    if ollama.get("ok"):
        model_status = (
            "disponible"
            if ollama.get("configured_model_available")
            else "no encontrado"
        )
        lines.append(f"- Ollama: en linea ({MODEL} {model_status})")
    else:
        lines.append(f"- Ollama: fuera de linea ({ollama.get('error', 'error')})")

    database = report["database"]
    if database.get("ok"):
        lines.append(
            "- Base de datos: ok "
            f"({database['facts_count']} recuerdos, "
            f"{database['pending_reminders']} recordatorios pendientes)"
        )
    else:
        lines.append(f"- Base de datos: error ({database.get('error', 'error')})")

    return "\n".join(lines)