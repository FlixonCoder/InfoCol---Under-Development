from google import genai
from google.genai import types
from utils.config import GEMINI_API_KEY
import json

import time

client = genai.Client(api_key=GEMINI_API_KEY)

VALID_CATEGORIES = ["tech", "b2b", "saas", "fintech", "education", "non-tech"]
VALID_STAGES = ["planning", "mvp", "launched", "scaling"]

def analyze_startup(company_name, f1_text, f2_text, company_text):

    prompt = f"""
    Analyze this startup.

    Founder 1 profile:
    {f1_text}

    Founder 2 profile:
    {f2_text}

    Company info:
    {company_text}

    RULES:
    - Founder type: tech or non-tech
    - Category: tech, b2b, saas, fintech, education, non-tech
    - Stage: planning, mvp, launched, scaling
    - Detect funding signal

    Return STRICT JSON:

    {{
      "founder1_type": "tech" or "non-tech",
      "founder2_type": "tech" or "non-tech",
      "category": "tech" or "non-tech" or "b2b" or "saas" or "fintech" or "education",
      "stage": "planning" or "mvp" or "launched" or "scaling",
      "funding_detected": true or false
    }}
    """

    while True:
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash-lite",
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0
                )
            )
            break  # Success, exit loop
        except Exception as e:
            print(f"Gemini API error: {e}")
            print("Waiting 1 minute before retrying...")
            time.sleep(60)

    text = response.text.strip()

    # Remove markdown wrapping if present
    if text.startswith("```"):
        text = text.split("```")[1]
        text = text.replace("json", "").strip()

    try:
        result = json.loads(text)
    except:
        return {"error": "Invalid JSON from model", "raw": response.text}

    # Safety validation
    if result["category"] not in VALID_CATEGORIES:
        result["category"] = "unknown"

    if result["stage"] not in VALID_STAGES:
        result["stage"] = "unknown"

    return result

