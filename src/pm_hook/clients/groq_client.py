import groq # To create a error handling for Groq API interactions
from groq import Groq # To create a client instance for interacting with the Groq API

from pm_hook.config.settings import settings
from pm_hook.exceptions.llm_exceptions import (
    LLMConfigurationError,
    LLMConnectionError,
    LLMProviderError,
    LLMProviderUnavailableError,
    LLMRateLimitError,
    LLMRequestError,
    LLMRequestTooLargeError,
    LLMResponseError,
    LLMTimeoutError,
)


class GroqClient:

    def __init__(self):
        self._client = Groq(
            api_key=settings.GROQ_API_KEY,
            max_retries=2,
            timeout=30.0,
        )

    def generate_response(self, message: str) -> str:
        # From here will try to generate a response from the Groq API, and handle any exceptions that may arise during the process by raising appropriate custom exceptions defined in llm_exceptions.py
        try:
            response = self._client.chat.completions.create(
                model="openai/gpt-oss-20b",
                messages=[
                    {
                        "role": "user",
                        "content": message
                    }
                ],
        )
        
            content = response.choices[0].message.content

            if content is None:
                raise LLMResponseError()

            return content

        except LLMResponseError:
            raise

        except groq.APITimeoutError  as exc:
            raise LLMTimeoutError() from exc

        except groq.APIConnectionError as exc:
            raise LLMConnectionError() from exc

        except groq.APIStatusError as exc: # This is called exception chaining. from exc

            status_code = exc.status_code

            if status_code == 401 or status_code == 403:
                raise LLMConfigurationError() from exc

            if status_code == 404:
                raise LLMConfigurationError(
                    "The configured LLM model was not found."
                ) from exc

            if status_code == 413:
                raise LLMRequestTooLargeError() from exc

            if status_code == 422 or status_code == 400:
                raise LLMRequestError() from exc

            if status_code == 429:
                raise LLMRateLimitError() from exc

            if status_code == 498:
                raise LLMProviderUnavailableError(
                    "Groq Flex capacity is currently unavailable."
                ) from exc

            if status_code >= 500:
                raise LLMProviderUnavailableError() from exc

            raise LLMProviderError() from exc

        except groq.APIError as exc:
            raise LLMProviderError() from exc
