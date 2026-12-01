
from groq import Groq

from pm_hook.config.settings import settings


class GroqClient:

    def __init__(self):
        self._client = Groq(
            api_key=settings.GROQ_API_KEY
        )

    def generate_response(self, message: str) -> str:

        response = self._client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "user",
                    "content": message
                }
            ]
        )
        print(f"Groq response: {response}")  # Debugging line
        return response.choices[0].message.content
