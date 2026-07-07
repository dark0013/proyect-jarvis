import requests

from config import MODEL, OLLAMA_TIMEOUT, OLLAMA_URL, USER_TITLE
from modules.commands import handle_command
from modules.memory import Memory
from modules.personality import build_system_prompt, with_title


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
            return with_title(
                "No puedo conectar con Ollama. Revisa que este abierto"
            )
        except requests.exceptions.Timeout:
            return with_title("Ollama tardo demasiado en responder")
        except requests.exceptions.HTTPError as error:
            return with_title(
                f"Ollama respondio con error: {error.response.status_code}"
            )
        except requests.exceptions.RequestException:
            return with_title("Hubo un problema al comunicarme con Ollama")
        except ValueError:
            return with_title("Ollama respondio con datos invalidos")

    def build_prompt(self, user_input):
        return build_system_prompt(
            user_input=user_input,
            facts=self.memory.get_facts(),
            recent_interactions=self.memory.get_recent_interactions(),
            user_title=USER_TITLE,
        )

    def process(self, user_input):
        command_result = handle_command(user_input, self.memory)
        if command_result:
            self.memory.save_interaction(user_input, command_result)
            return command_result

        prompt = self.build_prompt(user_input)
        response = self.ask_llm(prompt)
        self.memory.save_interaction(user_input, response)

        return response
