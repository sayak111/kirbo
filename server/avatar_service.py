from google import genai
from groq import Groq, APIError, APIConnectionError

from lib.avatar import validate_avatar
from lib.config import (
    GENAI_API_KEY, 
    GENAI_MODEL, 
    GROQ_API_KEY,      
    GROQ_MODEL         
)

def generate_avatar(description):
    print("--- [PSCO DEBUG] generate_avatar() called ---")
    
    if not isinstance(description, str):
        raise ValueError("Character description must be text.")
    description = description.strip()
    if not description:
        raise ValueError("Describe the character first.")
    if len(description) > 240:
        raise ValueError("Character descriptions must be 240 characters or fewer.")

    prompt = (
        "Design a clean, readable pixel-art game avatar from the character description below. "
        "The final sprite is 16 by 16 pixels and will be enlarged to 32 by 32 using nearest-neighbor scaling. "
        "Use only these palette indexes: 0 transparent, 1 dark outline, 2 skin, 3 skin shadow, "
        "4 clothing, 5 accent, 6 highlight, 7 off-white. "
        "Create one centered, front-facing character with a simple silhouette and clear face. "
        "Use index 0 for background and keep the sprite inside the canvas. "
        "Return exactly 16 lines of exactly 16 characters each, separated by newline characters. "
        "Each character must be a digit from 0 through 7. Do not include any other content.\n\n"
        f"Character description: {description}"
    )

    text = None

    # --- 1. Try Primary API (Groq) First ---
    print(f"--- [PSCO DEBUG] Checking GROQ_API_KEY. Present? {bool(GROQ_API_KEY)} (Model: {GROQ_MODEL}) ---")
    if GROQ_API_KEY and GROQ_API_KEY.strip():
        try:
            print("--- [PSCO DEBUG] Attempting connection to Groq API... ---")
            groq_client = Groq(api_key=GROQ_API_KEY.strip())
            completion = groq_client.chat.completions.create(
                model=GROQ_MODEL,  
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                temperature=0.3,
                reasoning_effort="low",  
            )
            text = completion.choices[0].message.content
            print(f"--- [PSCO DEBUG] Groq responded successfully! Length of text: {len(text) if text else 'None'} ---")
        except (APIError, APIConnectionError, Exception) as groq_err:
            print(f"--- [PSCO DEBUG FAIL] Groq failed: {groq_err}. Switching to Gemini fallback... ---")

    # --- 2. Fallback to Secondary API (Google GenAI) if Groq failed or wasn't configured ---
    if not text or not text.strip():
        print(f"--- [PSCO DEBUG] Groq text empty/failed. Falling back to Gemini (Model: {GENAI_MODEL})... ---")
        if not GENAI_API_KEY or not GENAI_API_KEY.strip():
            raise RuntimeError("AI avatar generation failed on primary API (Groq) and Gemini fallback is not configured.")
        
        try:
            client = genai.Client(api_key=GENAI_API_KEY.strip())
            response = client.models.generate_content(
                model=GENAI_MODEL,
                contents=prompt,
            )
            text = response.text
            print(f"--- [PSCO DEBUG] Gemini responded successfully! Length of text: {len(text) if text else 'None'} ---")
        except Exception as e:
            raise RuntimeError(f"Both primary (Groq) and fallback (Gemini) AI providers failed. Gemini error: {e}")

    # --- 3. Validate Output ---
    print("--- [PSCO DEBUG] Raw text output received from AI provider: ---")
    print(repr(text))
    print("-------------------------------------------------------------")

    if not isinstance(text, str) or not text.strip():
        raise RuntimeError("AI returned no avatar data. Try again.")

    try:
        validated = validate_avatar(text.strip().splitlines())
        print("--- [PSCO DEBUG] Validation PASSED successfully! ---")
        return validated
    except ValueError as exc:
        print(f"--- [PSCO DEBUG FAIL] Validation FAILED: {exc} ---")
        raise RuntimeError(f"AI returned an invalid pixel grid: {exc}") from exc