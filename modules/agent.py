import json

import requests

from config import ENABLE_TOOLS, MAX_TOOL_ROUNDS, MODEL, OLLAMA_CHAT_URL, OLLAMA_TIMEOUT, USER_TITLE
from modules.logger import setup_logger
from modules.personality import build_system_prompt, with_title
from modules.tools import execute_tool, get_tool_definitions


logger = setup_logger("jarvis.agent")


class Agent:
    def __init__(self, memory):
        self.memory = memory

    def _chat(self, messages):
        payload = {
            "model": MODEL,
            "messages": messages,
            "stream": False,
        }
        if ENABLE_TOOLS:
            payload["tools"] = get_tool_definitions()

        response = requests.post(
            OLLAMA_CHAT_URL,
            json=payload,
            timeout=OLLAMA_TIMEOUT,
        )
        response.raise_for_status()
        return response.json()

    def _build_messages(self, user_input):
        facts = self.memory.get_facts()
        recent = self.memory.get_recent_interactions()
        system_prompt = build_system_prompt(
            user_input="",
            facts=facts,
            recent_interactions=recent,
            user_title=USER_TITLE,
        )
        system_prompt += """

Herramientas:
- Tienes herramientas del sistema para ejecutar acciones reales.
- Usa herramientas cuando el usuario pida abrir apps, clima, busquedas, volumen, recordatorios o estado del PC.
- Tras usar herramientas, responde al usuario con naturalidad y estilo Jarvis.
- No inventes resultados: usa las herramientas.
"""

        messages = [{"role": "system", "content": system_prompt}]
        for row in recent:
            messages.append({"role": "user", "content": row["user_text"]})
            messages.append({"role": "assistant", "content": row["response"]})
        messages.append({"role": "user", "content": user_input})
        return messages

    def run(self, user_input):
        messages = self._build_messages(user_input)

        try:
            for round_index in range(MAX_TOOL_ROUNDS):
                data = self._chat(messages)
                message = data.get("message", {})
                content = (message.get("content") or "").strip()
                tool_calls = message.get("tool_calls") or []

                if not tool_calls:
                    return content or with_title("No he podido generar una respuesta.")

                messages.append(message)
                for tool_call in tool_calls:
                    function = tool_call.get("function", {})
                    tool_name = function.get("name", "")
                    raw_args = function.get("arguments", {})
                    if isinstance(raw_args, str):
                        try:
                            raw_args = json.loads(raw_args)
                        except json.JSONDecodeError:
                            raw_args = {}

                    logger.info("Tool call: %s | %s", tool_name, raw_args)
                    result = execute_tool(tool_name, raw_args, self.memory)
                    self.memory.log_action(tool_name, json.dumps(raw_args, ensure_ascii=False))
                    messages.append(
                        {
                            "role": "tool",
                            "content": result,
                        }
                    )

                if round_index == MAX_TOOL_ROUNDS - 1:
                    final = self._chat(messages)
                    return (final.get("message", {}).get("content") or result).strip()

            return with_title("He alcanzado el limite de acciones para esta solicitud.")

        except requests.exceptions.ConnectionError:
            return with_title("No puedo conectar con Ollama. Revisa que este abierto")
        except requests.exceptions.Timeout:
            return with_title("Ollama tardo demasiado en responder")
        except requests.exceptions.HTTPError as error:
            return with_title(f"Ollama respondio con error: {error.response.status_code}")
        except requests.exceptions.RequestException:
            return with_title("Hubo un problema al comunicarme con Ollama")
        except ValueError:
            return with_title("Ollama respondio con datos invalidos")