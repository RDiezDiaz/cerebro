import os
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")

if not DISCORD_TOKEN or not GEMINI_API_KEY:
    raise ValueError("Faltan DISCORD_TOKEN o GEMINI_API_KEY en el archivo .env")