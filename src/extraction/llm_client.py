"""
One function, call_llm(system, user) -> str, hiding which provider is used.
Switch providers by changing LLM_PROVIDER in .env; nothing else in the project changes.

.env needs:
    LLM_PROVIDER=gemini            # or groq
    LLM_MODEL=<a current model name from the provider's docs>
    GEMINI_API_KEY=...             # if using Gemini
    GROQ_API_KEY=...               # if using Groq
"""
import os

from dotenv import load_dotenv

load_dotenv()


def call_llm(system: str, user: str) -> str:
    """Send one request and return the raw text reply (expected to be JSON)."""
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    model = os.getenv("LLM_MODEL")
    if not model:
        raise RuntimeError("Set LLM_MODEL in .env")

    if provider == "gemini":
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        resp = client.models.generate_content(
            model=model,
            contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=0,
                response_mime_type="application/json",
            ),
        )
        return resp.text

    if provider == "groq":
        from groq import Groq

        client = Groq(api_key=os.environ["GROQ_API_KEY"])
        resp = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return resp.choices[0].message.content

    raise RuntimeError(f"Unknown LLM_PROVIDER: {provider}")