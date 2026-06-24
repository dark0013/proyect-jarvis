import subprocess


class Brain:

    def ask(self, prompt):

        full_prompt = f"""
                        Eres Jarvis.

                        Tu nombre es Jarvis.
                        Hablas en español.
                        Eres un asistente inteligente, profesional y directo.
                        Responde de forma breve y útil.

                        Usuario:
                        {prompt}
                        """

        result = subprocess.run(
            ["ollama", "run", "llama3.1", full_prompt],
            capture_output=True,
            text=True,
            encoding="utf-8"
        )

        return result.stdout.strip()