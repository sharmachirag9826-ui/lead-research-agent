from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()
reply = client.models.generate_content(
    model="gemini-3.1-flash-lite",
    contents="Say hello in one sentence.",
)
print(reply.text)