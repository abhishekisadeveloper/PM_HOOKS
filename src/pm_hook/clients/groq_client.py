import groq # To create a error handling for Groq API interactions
from groq import Groq # To create a client instance for interacting with the Groq API
from typing import Any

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

    def generate_response(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        response_format: dict[str, Any] | None = None,
    ):

        try:
            request_params = {
                "model": "openai/gpt-oss-20b",
                "messages": messages,
                "temperature": 0.2,
            }

            if tools:
                request_params["tools"] = tools
                request_params["tool_choice"] = "auto"
                
            if response_format:
                request_params["response_format"] = response_format

            response = self._client.chat.completions.create(
                **request_params
            )

            if not response.choices:
                raise LLMResponseError(
                    "Groq returned an empty response."
                )

            message = response.choices[0].message

            # Content can be None when the model requests a tool call.
            if message.content is None and not message.tool_calls:
                raise LLMResponseError(
                    "Groq returned neither content nor tool calls."
                )

            return message
        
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
