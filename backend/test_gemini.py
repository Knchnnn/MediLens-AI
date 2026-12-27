
print("TEST STARTED")

import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

print("API key loaded:", bool(api_key))
print("Model:", model)

try:
    client = genai.Client(api_key=api_key)

    print("Sending request to Gemini...")

    response = client.models.generate_content(
        model=model,
        contents="Explain blood glucose in two sentences."
    )

    print("\nGemini Response:")
    print(response.text)

except Exception as error:
    print("\nERROR:", type(error).__name__)
    print(str(error))

print("\nTEST FINISHED")
