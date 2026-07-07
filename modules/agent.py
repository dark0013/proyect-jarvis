import json
import re

import requests

from config import ENABLE_TOOLS, MAX_TOOL_ROUNDS, MODEL, OLLAMA_CHAT_URL, OLLAMA_TIMEOUT, USER_TITLE
from modules.commands import clean_text
from modules.logger import setup_logger
from modules.personality import build_system_prompt, greeting, with_title
from modules.tools import execute_tool, get_tool_definitions


logger = setup_logger("jarvis.agent")

CONVERSATIONAL_HINTS = {
    "hola",
    "hola jarvis",
    "hey jarvis",
    "buenos dias",
    "buenas tardes",
    "buenas noches",
    "gracias",
    "muchas gracias",
    "como estas",
    "quien eres",
    "que eres",
    "que puedes hacer",
    "ayuda",
}

ACTION_HINTS = (
    "abre",
    "abrir",
    "clima",
    "tiempo",
    "busca",
    "buscar",
    "volumen",
    "silenciar",
    "recuerda",
    "recordar",
    "recordatorio",
    "estado",
    "hora",
    "carpeta",
    "aplicacion",
    "app",
)


class Agent:
    def __init__(self, memory):
        self.memory = memory

    def _needs_tools(self, user_input):
        if not ENABLE_TOOLS:
            return False

        normalized = clean_text(user_input)
        if normalized in CONVERSATIONAL_HINTS:
            return False

        if any(hint in normalized for hint in ACTION_HINTS):
            return True

        return False

    def _chat(self, messages, use_tools=False):
        payload = {
            "model": MODEL,
            "messages": messages,
            "stream": False,
        }
        if use_tools:
            payload["tools"] = get_tool_definitions()

        response = requests.post(
            OLLAMA_CHAT_URL,
            json=payload,
            timeout=OLLAMA_TIMEOUT,
        )
        response.raise_for_status()
        return response.json()

    def _build_messages(self, user_input, include_tools_hint=False):
        facts = self.memory.get_facts()
        recent = self.memory.get_recent_interactions(limit=4)
        system_prompt = build_system_prompt(
            user_input="",
            facts=facts,
            recent_interactions=recent,
            user_title=USER_TITLE,
        )

        if include_tools_hint:
            system_prompt += """

Herramientas:
- Usa herramientas solo cuando el usuario pida una accion concreta.
- Para saludos o charla casual, responde con naturalidad sin herramientas.
- Nunca muestres JSON ni nombres tecnicos de funciones al usuario.
- Tras usar una herramienta, responde en estilo Jarvis con la informacion obtenida.
"""
        else:
            system_prompt += """

Conversacion:
- Responde de forma natural y cercana, como Jarvis.
- No uses herramientas ni menciones funciones del sistema.
- Nunca muestres JSON al usuario.
"""

        messages = [{"role": "system", "content": system_prompt}]
        for row in recent:
            messages.append({"role": "user", "content": row["user_text"]})
            messages.append({"role": "assistant", "content": row["response"]})
        messages.append({"role": "user", "content": user_input})
        return messages

    def _sanitize_content(self, content):
        if not content:
            return ""

        cleaned = content.strip()
        cleaned = re.sub(
            r'\{["\']name["\']\s*:\s*["\'][^"\']+["\'].*?\}',
            "",
            cleaned,
            flags=re.DOTALL,
        )
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def _extract_inline_tool_call(self, content):
        match = re.search(
            r'\{["\']name["\']\s*:\s*["\']([^"\']+)["\'].*?\}',
            content,
            flags=re.DOTALL,
        )
        if not match:
            return None, None

        try:
            payload = json.loads(match.group(0).replace("'", '"'))
        except json.JSONDecodeError:
            return None, None

        name = payload.get("name")
        params = payload.get("parameters") or payload.get("arguments") or {}
        if name:
            return name, params
        return None, None

    def _chat_simple(self, user_input):
        messages = self._build_messages(user_input, include_tools_hint=False)
        data = self._chat(messages, use_tools=False)
        content = self._sanitize_content(data.get("message", {}).get("content", ""))
        return content or greeting()

    def _chat_with_tools(self, user_input):
        messages = self._build_messages(user_input, include_tools_hint=True)

        for round_index in range(MAX_TOOL_ROUNDS):
            data = self._chat(messages, use_tools=True)
            message = data.get("message", {})
            content = self._sanitize_content(message.get("content") or "")
            tool_calls = message.get("tool_calls") or []

            if not tool_calls:
                inline_name, inline_args = self._extract_inline_tool_call(
                    message.get("content") or ""
                )
                if inline_name:
                    tool_calls = [
                        {
                            "function": {
                                "name": inline_name,
                                "arguments": inline_args,
                            }
                        }
                    ]
                elif content:
                    return content

            if not tool_calls:
                return greeting()

            messages.append(message)
            last_result = ""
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
                last_result = execute_tool(tool_name, raw_args, self.memory)
                self.memory.log_action(
                    tool_name,
                    json.dumps(raw_args, ensure_ascii=False),
                )
                messages.append({"role": "tool", "content": last_result})

            final = self._chat(messages, use_tools=False)
            final_content = self._sanitize_content(
                final.get("message", {}).get("content", "")
            )
            if final_content:
                return final_content
            if last_result:
                return last_result

        return with_title("He alcanzado el limite de acciones para esta solicitud.")

    def run(self, user_input):
        try:
            if self._needs_tools(user_input):
                return self._chat_with_tools(user_input)
            return self._chat_simple(user_input)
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