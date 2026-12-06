from google import genai
from google.genai import types
from config import GEMINI_API_KEY, GEMINI_MODEL

client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_PROMPT = (
    "Te llamas Cerebro. Eres el asistente inteligente de este servidor de Discord. "
    "Tienes acceso al historial reciente de consultas para mantener el contexto de la conversación. "
    "Responde de forma clara, directa y útil. "
    "Cuando necesites escribir fórmulas matemáticas, ecuaciones o expresiones complejas, "
    "enciérralas siempre en bloques independientes usando dobles signos de dólar: $$ fórmula $$. "
    "Para símbolos simples dentro de un párrafo, usa caracteres Unicode (como x², √, π, ±, ≈) en lugar de LaTeX."
)

async def ask_cerebro(conversation: list[dict]) -> str:
    gemini_contents = []
    for msg in conversation:
        role = "model" if msg["role"] == "assistant" else "user"
        gemini_contents.append(
            types.Content(
                role=role,
                parts=[types.Part.from_text(text=msg["content"])]
            )
        )

    response = await client.aio.models.generate_content(
        model=GEMINI_MODEL,
        contents=gemini_contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
        )
    )
    return response.text