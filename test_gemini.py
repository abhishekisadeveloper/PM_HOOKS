from pm_hook.clients.groq_client import GroqClient


groq = GroqClient()

response = groq.generate_response(
    "hi"
)

print(response)