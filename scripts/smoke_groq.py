"""Manual smoke check for the configured Groq client.

Run explicitly when debugging provider connectivity:
    python scripts/smoke_groq.py

This is intentionally outside pytest so the test suite never needs a live API.
"""

from pm_hook.clients.groq_client import GroqClient


def main() -> None:
    groq = GroqClient()
    response = groq.generate_response(
        messages=[{"role": "user", "content": "hi"}]
    )
    print(response)


if __name__ == "__main__":
    main()
