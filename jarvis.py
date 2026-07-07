import argparse

from modules.brain import Brain
from modules.voice import VoiceAssistant


def run_text_mode(brain):
    print("Jarvis en linea. A sus ordenes, senor.")
    print("Escribe 'salir' para terminar")

    while True:
        user = input("\nTu: ")

        if user.lower().strip() == "salir":
            break

        response = brain.process(user)

        print("\nJarvis:")
        print(response)


def main():
    parser = argparse.ArgumentParser(description="Jarvis")
    parser.add_argument(
        "--voice",
        action="store_true",
        help="escuchar por microfono y responder con voz",
    )
    args = parser.parse_args()

    brain = Brain()

    if args.voice:
        VoiceAssistant(brain).run()
    else:
        run_text_mode(brain)


if __name__ == "__main__":
    main()
