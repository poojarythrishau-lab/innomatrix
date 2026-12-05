import os
from dotenv import load_dotenv
from google import genai
from groq import Groq

load_dotenv()

# 1. Test Gemini with automatic model fallback
gemini_key = os.getenv("GEMINI_API_KEY")
gemini_models = ["gemini-4-hydrogen", "gemini-3.5-flash-lite", "gemini-3.8-flash"]

if not gemini_key:
    print("GEMINI ERROR: GEMINI_API_KEY missing in .env")
else:
    client = genai.Client(api_key=gemini_key)
    for m in gemini_models:
        try:
            res = client.models.generate_content(
                model=m,
                contents="Reply with exactly: GEMINI OK",
            )
            print(f"Gemini ({m}):", res.text.strip())
            break
        except Exception as e:
            print(f"Gemini ({m}) busy/failed:", e)

# 2. Test Groq backup
groq_key = os.getenv("GROQ_API_KEY")
if not groq_key:
    print("GROQ ERROR: GROQ_API_KEY missing in .env")
else:
    try:
        gclient = Groq(api_key=groq_key)
        res = gclient.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[{"role": "user", "content": "Reply with exactly: GROQ OK"}],
        )
        print("Groq:", res.choices[0].message.content.strip())
    except Exception as e:
        print("GROQ ERROR:", e)