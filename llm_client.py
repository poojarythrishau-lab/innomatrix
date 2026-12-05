import io
import json
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq
from PIL import Image, ImageOps

load_dotenv()

GEMINI_KEY = os.getenv("GEMINI_API_KEY")
GROQ_KEY = os.getenv("GROQ_API_KEY")

GEMINI_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
]
GROQ_MODEL = "openai/gpt-oss-120b"


def _clean_json(raw_text: str) -> dict:
    """Strips markdown fences if present and parses JSON safely."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        lines = [line for line in lines if not line.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    return json.loads(cleaned)


def extract_order_json(
    catalog_names: list[str],
    raw_text: str = "",
    image_bytes: bytes | None = None,
    audio_bytes: bytes | None = None,
    audio_mime: str = "audio/ogg",
) -> tuple[dict, str]:
    """
    Extracts structured order data from WhatsApp text, handwritten slip images,
    and/or WhatsApp voice notes (Kannada/Hindi/English).
    Returns (parsed_dict, model_used).
    """
    catalog_str = ", ".join(catalog_names) if catalog_names else "None provided"

    system_instruction = (
        "You are an operations data-extraction engine for an Indian micro/small business. "
        "Extract customer details and ordered items from the provided text, handwritten slip image, or voice note audio "
        "(which may be in English, Kannada, Hindi, or mixed Indian English). "
        "Match each requested item to the closest name in the Store Catalog if possible; if unsure or illegible, "
        "keep the best guess and mark confidence as 'Low' with a clear note for owner review. "
        "Return ONLY valid JSON matching this exact schema:\n"
        "{\n"
        '  "customer_name": "string (use Walk-in Customer if missing)",\n'
        '  "customer_phone": "string (empty if missing)",\n'
        '  "urgency": "Normal or Urgent",\n'
        '  "items": [\n'
        "    {\n"
        '      "raw_text": "exact phrase or spoken item from order",\n'
        '      "matched_item_name": "closest catalog item name or best guess",\n'
        '      "quantity": 1,\n'
        '      "confidence": "High or Medium or Low",\n'
        '      "note": "reason if quantity/item is unclear, else empty string"\n'
        "    }\n"
        "  ]\n"
        "}"
    )

    source_hints = []
    if raw_text.strip():
        source_hints.append(f"Customer Message / Notes: {raw_text.strip()}")
    if image_bytes:
        source_hints.append("Attached: Handwritten order slip image.")
    if audio_bytes:
        source_hints.append("Attached: Customer WhatsApp voice note audio.")

    user_prompt = (
        f"Store Catalog Items: [{catalog_str}]\n\n"
        + "\n".join(source_hints)
        + "\n\nExtract all ordered items into the required JSON structure."
    )

    contents: list = [user_prompt]
    if image_bytes:
        pil_img = ImageOps.exif_transpose(Image.open(io.BytesIO(image_bytes)))
        contents.append(pil_img)
    if audio_bytes:
        clean_audio_mime = "audio/mp4" if audio_mime == "video/mp4" else audio_mime
        contents.append(types.Part.from_bytes(data=audio_bytes, mime_type=clean_audio_mime))

    last_error = "Unknown error"

    # 1. Try Gemini Flash-Lite first for fast multimodal extraction
    if GEMINI_KEY:
        client = genai.Client(api_key=GEMINI_KEY)
        for model_name in GEMINI_MODELS:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        temperature=0.1,
                    ),
                )
                if response.text:
                    data = _clean_json(response.text)
                    return data, f"Gemini ({model_name})"
            except Exception as e:
                last_error = str(e)
                continue

    # 2. Fallback to Groq for text orders
    if GROQ_KEY and raw_text.strip():
        try:
            gclient = Groq(api_key=GROQ_KEY)
            response = gclient.chat.completions.create(
                model=GROQ_MODEL,
                messages=[
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
            )
            raw_reply = response.choices[0].message.content
            data = _clean_json(raw_reply)
            return data, f"Groq ({GROQ_MODEL})"
        except Exception as e:
            last_error = str(e)

    return {"error": f"Extraction failed: {last_error}", "items": []}, "Error"