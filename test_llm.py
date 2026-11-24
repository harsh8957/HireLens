import asyncio
from backend.config import settings
from backend.services.llm import GeminiProvider, GroqProvider

print("--- ENV / CONFIG CHECK ---")
print(f"GEMINI_API_KEY_1 present: {bool(settings.GEMINI_API_KEY_1)}")
print(f"GROQ_API_KEY present: {bool(settings.GROQ_API_KEY)}")
print(f"GEMINI_MODEL_NAME: {settings.GEMINI_MODEL_NAME}")
print(f"GROQ_MODEL_NAME: {settings.GROQ_MODEL_NAME}")

async def test():
    print("\n--- GEMINI TEST ---")
    if settings.GEMINI_API_KEY_1:
        try:
            gemini = GeminiProvider(settings.GEMINI_API_KEY_1, settings.GEMINI_MODEL_NAME)
            res = await gemini.generate("Say exactly return OK")
            print(f"Gemini status: success, response: {res.strip()}")
        except Exception as e:
            print(f"Gemini status: failed, reason: {repr(e)}")
            
    print("\n--- GROQ TEST ---")
    if settings.GROQ_API_KEY:
        try:
            groq = GroqProvider(settings.GROQ_API_KEY, settings.GROQ_MODEL_NAME)
            res = await groq.generate("Say exactly return OK")
            print(f"Groq status: success, response: {res.strip()}")
        except Exception as e:
            print(f"Groq status: failed, reason: {repr(e)}")

asyncio.run(test())
