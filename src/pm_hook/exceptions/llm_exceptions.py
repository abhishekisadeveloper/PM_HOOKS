from pm_hook.core.exceptions import AppError


class LLMError(AppError):
    """Base exception for LLM-related failures."""


class LLMConfigurationError(LLMError):
    def __init__(self, message="LLM configuration error"):
        super().__init__(
            message=message,
            code="LLM_CONFIGURATION_ERROR",
            status_code=503
        )


class LLMRequestError(LLMError):
    def __init__(self, message="Invalid LLM request"):
        super().__init__(
            message=message,
            code="LLM_REQUEST_ERROR",
            status_code=400
        )


class LLMRequestTooLargeError(LLMError):
    def __init__(self, message="LLM request is too large"):
        super().__init__(
            message=message,
            code="LLM_REQUEST_TOO_LARGE",
            status_code=413
        )


class LLMRateLimitError(LLMError):
    def __init__(self, message="LLM rate limit exceeded"):
        super().__init__(
            message=message,
            code="LLM_RATE_LIMIT_ERROR",
            status_code=429
        )


class LLMProviderUnavailableError(LLMError):
    def __init__(self, message="LLM provider is temporarily unavailable"):
        super().__init__(
            message=message,
            code="LLM_PROVIDER_UNAVAILABLE",
            status_code=503
        )


class LLMConnectionError(LLMError):
    def __init__(self, message="Could not connect to LLM provider"):
        super().__init__(
            message=message,
            code="LLM_CONNECTION_ERROR",
            status_code=503
        )


class LLMTimeoutError(LLMError):
    def __init__(self, message="LLM request timed out"):
        super().__init__(
            message=message,
            code="LLM_TIMEOUT_ERROR",
            status_code=504
        )


class LLMProviderError(LLMError):
    def __init__(self, message="Unexpected LLM provider error"):
        super().__init__(
            message=message,
            code="LLM_PROVIDER_ERROR",
            status_code=502
        )


class LLMResponseError(LLMError):
    def __init__(self, message="Invalid response received from LLM"):
        super().__init__(
            message=message,
            code="LLM_RESPONSE_ERROR",
            status_code=502
        )