import argparse
import json

from config import HUD_ENABLED, HUD_OPEN_BROWSER
from modules.brain import Brain
from modules.health import format_health_report, run_health_check
from modules.hud_server import set_brain, start_hud_server
from modules.logger import setup_logger
from modules.proactive import ProactiveMonitor
from modules.voice import VoiceAssistant


logger = setup_logger("jarvis")


def maybe_start_hud(brain, enabled):
    if not enabled:
        return None

    set_brain(brain)
    url = start_hud_server(open_browser=HUD_OPEN_BROWSER)
    print(f"HUD disponible en {url}")
    return url


def run_text_mode(brain, enable_proactive=False):
    print("Jarvis en linea. A sus ordenes, senor.")
    print("Escribe 'salir' para terminar")

    monitor = None
    if enable_proactive:
        monitor = ProactiveMonitor(brain.memory)
        monitor.start()
        print("Monitor proactivo activo.")

    try:
        while True:
            user = input("\nTu: ")

            if user.lower().strip() == "salir":
                break

            response = brain.process(user)

            print("\nJarvis:")
            print(response)
    finally:
        if monitor:
            monitor.stop()


def main():
    parser = argparse.ArgumentParser(description="Jarvis")
    parser.add_argument(
        "--voice",
        action="store_true",
        help="escuchar por microfono y responder con voz",
    )
    parser.add_argument(
        "--hud",
        action="store_true",
        help="abre la interfaz grafica HUD futurista",
    )
    parser.add_argument(
        "--daemon",
        action="store_true",
        help="activa monitor proactivo en segundo plano",
    )
    parser.add_argument(
        "--health",
        action="store_true",
        help="muestra diagnostico de sistemas y termina",
    )
    args = parser.parse_args()

    brain = Brain()
    logger.info("Jarvis iniciado")

    if args.health:
        report = run_health_check(brain.memory)
        print(format_health_report(report))
        print("\nDetalle JSON:")
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    hud_active = args.hud or HUD_ENABLED
    maybe_start_hud(brain, hud_active)

    if args.voice:
        VoiceAssistant(brain).run()
        return

    run_text_mode(brain, enable_proactive=args.daemon or args.hud)


if __name__ == "__main__":
    main()