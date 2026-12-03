from google.adk.models.google_llm import Gemini
from google.genai import types

def make_model():
    return Gemini(
        model="gemini-flash-lite-latest",
        retry_options=types.HttpRetryOptions(initial_delay=2, attempts=5),
    )
