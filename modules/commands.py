from datetime import datetime
import os


def handle_command(text: str):

    text = text.lower().strip()

    # 🕒 hora
    if "hora" in text:
        return f"⏰ Son las {datetime.now().strftime('%H:%M:%S')}"

    # 📂 abrir carpeta
    if text.startswith("abre"):
        app = text.replace("abre", "").strip()

        # ejemplo simple (Windows)
        try:
            os.startfile(app)
            return f"📂 Abriendo: {app}"
        except:
            return f"❌ No pude abrir: {app}"

    return None