import requests

from config import OLLAMA_URL, MODEL
from modules.memory import Memory
from modules.commands import handle_command


class Brain:

    def __init__(self):
        self.memory = Memory()

    def ask_llm(self, prompt):

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            }
        )

        if response.status_code == 200:
            return response.json().get("response", "").strip()

        return "❌ Error con Ollama"

    def process(self, user_input):

        # 🧠 1. comandos primero
        command_result = handle_command(user_input)
        if command_result:
            return command_result

        # 🤖 2. IA si no es comando
        prompt = f"""
Eres Jarvis, un asistente inteligente.

Reglas:
- Responde corto
- En español
- Sé directo

Usuario: {user_input}
"""

        response = self.ask_llm(prompt)

        # 💾 memoria
        self.memory.save(user_input, response)

        return response