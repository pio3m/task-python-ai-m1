"""Gotowa atrapa klienta LLM API do lokalnego uruchamiania i testów.

Nie wymaga sieci ani klucza API. Reszta projektu ma korzystać wyłącznie
z interfejsu `create(...)`, takiego samego jak w adapterze prawdziwego SDK.
"""

from dataclasses import dataclass


class LLMError(Exception):
    """Bazowy wyjątek dla błędów klienta LLM."""


class RateLimitError(LLMError):
    """Odpowiednik HTTP 429 (zbyt wiele zapytań)."""


class ServerError(LLMError):
    """Odpowiednik HTTP 5xx (błąd po stronie serwera)."""


class APITimeoutError(LLMError):
    """Przekroczony czas oczekiwania na odpowiedź."""


class AuthenticationError(LLMError):
    """Odpowiednik HTTP 401 (zły lub brakujący klucz API)."""


class BadRequestError(LLMError):
    """Odpowiednik HTTP 400 (niepoprawne zapytanie)."""


@dataclass
class LLMResponse:
    """Odpowiedź modelu: tekst oraz zużycie tokenów."""

    text: str
    usage: dict  # {"input_tokens": int, "output_tokens": int}


def make_response(text: str, input_tokens: int = 100, output_tokens: int = 50) -> LLMResponse:
    """Skrót do tworzenia odpowiedzi w scenariuszach."""
    return LLMResponse(
        text=text,
        usage={"input_tokens": input_tokens, "output_tokens": output_tokens},
    )


class FakeLLMClient:
    """Atrapa klienta odtwarzająca scenariusz (script).

    Każdy element scenariusza to albo `LLMResponse` (zostanie zwrócony),
    albo wyjątek (instancja lub klasa), który zostanie rzucony.
    Każde wywołanie `create()` zużywa jeden element scenariusza.

    Przykład:
        FakeLLMClient([RateLimitError("429"), RateLimitError("429"), make_response("OK")])
    """

    def __init__(self, script: list):
        self.script = list(script)
        self.call_count = 0
        self.last_call = None  # słownik z argumentami ostatniego wywołania

    def create(self, messages: list[dict], model: str, timeout: float, max_tokens: int):
        self.call_count += 1
        self.last_call = {
            "messages": messages,
            "model": model,
            "timeout": timeout,
            "max_tokens": max_tokens,
        }

        if not self.script:
            raise RuntimeError(
                "FakeLLMClient: scenariusz jest pusty, a klient został wywołany "
                f"po raz {self.call_count}. Dodaj więcej kroków do script."
            )

        step = self.script.pop(0)
        is_exception_class = isinstance(step, type) and issubclass(step, BaseException)
        if isinstance(step, BaseException) or is_exception_class:
            raise step
        return step
