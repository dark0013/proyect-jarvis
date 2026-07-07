from datetime import datetime, timedelta

SESSION_GAP_MINUTES = 30

TOPIC_RULES = (
    ("Saludo", ("hola", "buenos", "buenas", "hey", "saludos")),
    ("Clima", ("clima", "tiempo", "temperatura")),
    ("Aplicaciones", ("abre", "abrir", "chrome", "edge", "notepad", "calculadora")),
    ("Memoria", ("recuerda", "recordar", "memoriza", "guarda que")),
    ("Busqueda", ("busca", "buscar")),
    ("Sistema", ("estado", "salud", "diagnostico", "bateria", "hora")),
    ("Volumen", ("volumen", "silenciar", "mute")),
    ("Recordatorios", ("recuerdame", "recordatorio", "recordatorios")),
    ("Carpetas", ("carpeta", "documentos", "descargas", "escritorio")),
)


def parse_created_at(value):
    if not value:
        return datetime.now()

    text = str(value).strip()[:19]
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return datetime.now()


def detect_topic(text):
    normalized = (text or "").lower().strip()
    for topic, hints in TOPIC_RULES:
        if any(hint in normalized for hint in hints):
            return topic
    return "Conversacion"


def format_date_label(dt, today=None):
    today = today or datetime.now().date()
    item_date = dt.date()

    if item_date == today:
        return "Hoy"
    if item_date == today - timedelta(days=1):
        return "Ayer"
    return dt.strftime("%d/%m/%Y")


def build_grouped_history(rows):
    if not rows:
        return {"sessions": [], "topics": []}

    sessions = []
    current_session = None
    topic_counts = {}

    for row in rows:
        created_at = parse_created_at(row.get("created_at"))
        topic = detect_topic(row.get("user_text", ""))
        topic_counts[topic] = topic_counts.get(topic, 0) + 1

        start_new_session = (
            current_session is None
            or created_at - current_session["last_dt"] > timedelta(minutes=SESSION_GAP_MINUTES)
            or format_date_label(created_at) != current_session["date_label"]
        )

        if start_new_session:
            if current_session:
                sessions.append(current_session)

            current_session = {
                "id": len(sessions) + 1,
                "date_label": format_date_label(created_at),
                "start_time": created_at.strftime("%H:%M"),
                "end_time": created_at.strftime("%H:%M"),
                "last_dt": created_at,
                "dominant_topic": topic,
                "topic_counts": {topic: 1},
                "exchanges": [],
            }
        else:
            current_session["end_time"] = created_at.strftime("%H:%M")
            current_session["last_dt"] = created_at
            current_session["topic_counts"][topic] = (
                current_session["topic_counts"].get(topic, 0) + 1
            )
            dominant = max(
                current_session["topic_counts"],
                key=current_session["topic_counts"].get,
            )
            current_session["dominant_topic"] = dominant

        current_session["exchanges"].append(
            {
                "id": row.get("id"),
                "user": row.get("user_text", ""),
                "jarvis": row.get("response", ""),
                "topic": topic,
                "time": created_at.strftime("%H:%M"),
                "date_label": format_date_label(created_at),
                "created_at": created_at.isoformat(sep=" ", timespec="seconds"),
            }
        )

    if current_session:
        sessions.append(current_session)

    topics = [
        {"name": name, "count": count}
        for name, count in sorted(topic_counts.items(), key=lambda item: (-item[1], item[0]))
    ]

    return {"sessions": sessions, "topics": topics}