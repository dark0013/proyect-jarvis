import asyncio
import json
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config import DEFAULT_CITY, HUD_HOST, HUD_PORT, USER_TITLE
from modules.health import run_health_check
from modules.hud_history import build_grouped_history
from modules.hud_state import hud_state
from modules.logger import setup_logger
from modules.tools import get_battery_status, get_weather


logger = setup_logger("jarvis.hud")

STATIC_DIR = Path(__file__).resolve().parent.parent / "static" / "hud"
_brain = None
_server_thread = None


class ChatRequest(BaseModel):
    message: str


def set_brain(brain):
    global _brain
    _brain = brain


def create_app():
    app = FastAPI(title="Jarvis HUD", docs_url=None, redoc_url=None)

    app.mount("/assets", StaticFiles(directory=STATIC_DIR), name="assets")

    @app.get("/")
    async def index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/api/status")
    async def status():
        now = datetime.now()
        battery = get_battery_status()
        health = run_health_check(_brain.memory) if _brain else {}

        battery_text = "N/D"
        if battery and battery.get("percent") is not None:
            state = "AC" if battery.get("plugged") else "BAT"
            battery_text = f"{battery['percent']}% ({state})"
        elif battery and battery.get("plugged"):
            battery_text = "Conectado"

        reminders = []
        if _brain:
            reminders = _brain.memory.get_pending_reminders()[:5]

        return {
            "time": now.strftime("%H:%M:%S"),
            "date": now.strftime("%d/%m/%Y"),
            "title": USER_TITLE,
            "weather": get_weather(DEFAULT_CITY),
            "battery": battery_text,
            "ollama_ok": health.get("ollama", {}).get("ok", False),
            "internet_ok": health.get("internet", False),
            "facts_count": health.get("database", {}).get("facts_count", 0),
            "reminders": reminders,
            "hud": hud_state.snapshot(),
        }

    @app.get("/api/history")
    async def history():
        if not _brain:
            return {"sessions": [], "topics": [], "items": []}

        rows = _brain.memory.get_interaction_history(limit=80)
        grouped = build_grouped_history(rows)
        grouped["items"] = [
            {"user": row["user_text"], "jarvis": row["response"]}
            for row in rows
        ]
        return grouped

    @app.post("/api/chat")
    async def chat(payload: ChatRequest):
        if not _brain:
            return {"response": "Cerebro no disponible."}

        message = payload.message.strip()
        if not message:
            return {"response": "Indiqueme como puedo ayudarle."}

        hud_state.set_mode("processing")
        hud_state.set_transcript(message)

        response = _brain.process(message)
        hud_state.set_exchange(message, response)
        return {"response": response, "user": message}

    @app.get("/api/events")
    async def events(request: Request):
        async def stream():
            last_payload = ""
            while True:
                if await request.is_disconnected():
                    break

                payload = json.dumps(hud_state.snapshot(), ensure_ascii=False)
                if payload != last_payload:
                    last_payload = payload
                    yield f"data: {payload}\n\n"

                await asyncio.sleep(0.4)

        return StreamingResponse(stream(), media_type="text/event-stream")

    return app


def start_hud_server(open_browser=True):
    global _server_thread

    if _server_thread and _server_thread.is_alive():
        return f"http://{HUD_HOST}:{HUD_PORT}"

    app = create_app()
    config = uvicorn.Config(
        app,
        host=HUD_HOST,
        port=HUD_PORT,
        log_level="warning",
    )
    server = uvicorn.Server(config)

    def _run():
        logger.info("HUD iniciado en http://%s:%s", HUD_HOST, HUD_PORT)
        server.run()

    _server_thread = threading.Thread(target=_run, daemon=True)
    _server_thread.start()

    url = f"http://{HUD_HOST}:{HUD_PORT}"
    if open_browser and HUD_HOST in {"127.0.0.1", "localhost"}:
        threading.Thread(
            target=lambda: webbrowser.open(url),
            daemon=True,
        ).start()

    return url