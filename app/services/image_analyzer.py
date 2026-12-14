
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=True)

SUPPORTED_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp"
}

MODEL_NAME = "gemini-3.5-flash-lite"


def analyze_solar_panel_image(image_path: str) -> dict:
    """
    Analyze a solar-panel inspection image using Gemini.

    Reports visible observations only.
    Does not determine electrical or operational functionality.
    """

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is missing from the project .env file."
        )

    file_path = Path(image_path)

    if not file_path.is_file():
        raise FileNotFoundError("Image file not found.")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_TYPES:
        raise ValueError(
            "Unsupported image format. Use JPG, JPEG, PNG or WEBP."
        )

    if file_path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Image size cannot exceed 10 MB.")

    mime_type = SUPPORTED_TYPES[extension]
    image_bytes = file_path.read_bytes()

    client = genai.Client(api_key=api_key)

    prompt = """
You are the visual evidence analyst for FieldProof,
a solar installation inspection platform.

Carefully inspect the supplied image.

Report:

1. What objects or solar equipment are visibly present?
2. What visible conditions or observations can be identified?
3. Is there visible dust, shading, cracks, corrosion,
   physical damage, or another noticeable issue?
4. What cannot be confirmed from this image?
5. What should a human inspection manager review?

Important rules:

- Only report what is actually visible.
- Never invent damage or observations.
- If something is unclear, explicitly say so.
- Do not claim that a solar panel is electrically
  functional or defective based only on appearance.
- Do not treat an unclear image as proof of a problem.
- Keep the response concise and easy to understand.
"""

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            prompt,
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type
            )
        ],
        config=types.GenerateContentConfig(
            max_output_tokens=700
        )
    )

    analysis_text = (response.text or "").strip()

    if not analysis_text:
        raise ValueError(
            "Gemini returned an empty image analysis."
        )

    return {
        "filename": file_path.name,
        "provider": "Google Gemini",
        "model": MODEL_NAME,
        "analysis": analysis_text
    }
