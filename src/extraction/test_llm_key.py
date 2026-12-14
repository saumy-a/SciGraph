"""
Day 5: Check that your LLM API key works before building the extractor.

Setup:
    1. Create a file named .env in the repo root (and make sure .env is in .gitignore):
           LLM_PROVIDER=gemini          # or: groq
           GEMINI_API_KEY=your_key_here
           GROQ_API_KEY=your_key_here
           LLM_MODEL=                   # fill in a model name from the provider's docs
    2. Install the client for your provider:
           pip install google-genai     # for Gemini
           pip install groq             # for Groq
    3. Run:  python src/extraction/test_llm_key.py

Model names change often. Copy a current model name from the provider's
documentation into LLM_MODEL rather than trusting any name written here.
"""
import os

from dotenv import load_dotenv

load_dotenv()
provider = os.getenv("LLM_PROVIDER", "gemini").lower()
model = os.getenv("LLM_MODEL")
if not model:
    raise SystemExit("Set LLM_MODEL in .env (copy a current model name from the provider docs).")

PROMPT = 'Reply with only this JSON: {"status": "ok"}'

if provider == "gemini":
    from google import genai

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    reply = client.models.generate_content(model=model, contents=PROMPT).text
elif provider == "groq":
    from groq import Groq

    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    reply = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": PROMPT}]
    ).choices[0].message.content
else:
    raise SystemExit(f"Unknown LLM_PROVIDER: {provider}")

print(f"Provider: {provider} | Model: {model}")
print("Reply:", reply)
