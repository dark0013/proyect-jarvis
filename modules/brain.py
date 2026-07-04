import requests

from config import MODEL, OLLAMA_TIMEOUT, OLLAMA_URL
from modules.commands import handle_command
from modules.memory import Memory


class Brain:
    def __init__(self):
        self.memory = Memory()

    def ask_llm(self, prompt):
        try:
            response = requests.post(
                OLLAMA_URL,
                json={
                    "model": MODEL,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=OLLAMA_TIMEOUT
            )
            response.raise_for_status()
            return response.json().get("response", "").strip()
        except requests.exceptions.ConnectionError:
            return "No puedo conectar con Ollama. Revisa que este abierto."
        except requests.exceptions.Timeout:
            return "Ollama tardo demasiado en responder."
        except requests.exceptions.HTTPError as error:
            return f"Ollama respondio con error: {error.response.status_code}"
        except requests.exceptions.RequestException:
            return "Hubo un problema al comunicarme con Ollama."
        except ValueError:
            return "Ollama respondio con datos invalidos."

    def build_prompt(self, user_input):
        facts = self.memory.get_facts()
        recent = self.memory.get_recent_interactions()

        facts_text = "\n".join(f"- {fact}" for fact in facts) or "- Sin recuerdos guardados"
        history_text = "\n".join(
            f"Usuario: {row['user_text']}\nJarvis: {row['response']}"
            for row in recent
        ) or "Sin conversacion reciente"

        return f"""
Eres Jarvis, un asistente inteligente.

Reglas:
- Responde corto.
- Responde en espanol.
- Se directo.
- Usa la memoria solo cuando sea util.
- Si el usuario quiere que guardes un recuerdo, dile que escriba: recordar que ...
- No digas que no puedes guardar recuerdos. El sistema tiene memoria.

Recuerdos:
{facts_text}

Conversacion reciente:
{history_text}

Usuario: {user_input}
"""

    def process(self, user_input):
        command_result = handle_command(user_input, self.memory)
        if command_result:
            self.memory.save_interaction(user_input, command_result)
            return command_result

        prompt = self.build_prompt(user_input)
        response = self.ask_llm(prompt)
        self.memory.save_interaction(user_input, response)

        return response
