> ⭐ ***README** to coś więcej niż opis. Poprzez nie **pokazujesz swoje mocne strony** – swoją dokładność, sposób myślenia i podejście do rozwiązywania problemów. Niech Twoje README pokaże, że masz **świetne predyspozycje do rozwoju!***
> 
> 🎁 *Zacznij od razu. Skorzystaj z **[szablonu README i wskazówek](https://github.com/devmentor-pl/readme-template)**.* 

&nbsp;


# Stwórz backend Document Assistant: klient LLM z zarządzaniem promptami, budżetem i testami

Zbuduj backend asystenta, który analizuje dokumenty biznesowe (faktury, umowy, raporty) i odpowiada na pytania użytkownika przez LLM API. Kod ma być bezpieczny (żadnych kluczy w repozytorium), odporny na błędy API, kontrolować koszty, a jego logikę ma sprawdzać zestaw testów, który działa bez sieci, bez klucza API i za 0 zł.

**Zakres projektu:**

- budowa zapytań do LLM: System Prompt, User Message i przykłady few-shot,
- zarządzanie promptami (szablony i wersje w kodzie) oraz kontekstem (tokeny, przycinanie dokumentu i historii rozmowy),
- konfiguracja i sekrety w `.env`, odporność klienta na błędy (timeout, retry, backoff, jitter),
- liczenie kosztów na podstawie pola `usage` i pilnowanie budżetu,
- osobne testy jednostkowe z atrapami (Mock/Stub) i testy ewaluacyjne uruchamiane na prawdziwym modelu.


**Co powinno znaleźć się w Twoim projekcie?**

1. Moduł `config.py` – jedno miejsce konfiguracji, wartości wczytywane z `.env` przez `python-dotenv`:
   - `OPENAI_API_KEY` – klucz API (`str | None`). Brak klucza **nie może** wywołać błędu przy imporcie modułu ani w testach jednostkowych. Błąd ma się pojawić dopiero wtedy, gdy ktoś spróbuje utworzyć prawdziwego klienta API,
   - `MODEL` – nazwa modelu (`str`), wartość domyślna np. `gpt-4o-mini`,
   - `REQUEST_TIMEOUT` – timeout jednego wywołania w sekundach (`float`),
   - `MAX_RETRIES` – maksymalna liczba ponowień (`int`),
   - `CONTEXT_WINDOW` – rozmiar okna kontekstu modelu w tokenach (`int`),
   - `MAX_OUTPUT_TOKENS` – limit tokenów odpowiedzi (`int`),
   - `MONTHLY_BUDGET_USD` – miesięczny budżet (`float`),
   - cennik modeli: koszt w USD za 1 000 000 tokenów wejściowych i za 1 000 000 tokenów wyjściowych, osobno dla każdego obsługiwanego modelu.

   Do repozytorium dołącz `.env.example` ze wszystkimi kluczami i pustymi lub przykładowymi wartościami. Prawdziwy `.env` dodaj do `.gitignore`.

2. Moduł `prompt_templates.py`:
   - klasa `PromptTemplate` z polami `name` (`str`), `version` (`str`, np. `"v1"`), `system_template` (`str`), `user_template` (`str`),
   - metoda `render(**params) -> tuple[str, str]` zwraca wyrenderowany system prompt i user message. Jeśli brakuje któregoś parametru, rzuca czytelny wyjątek `MissingPromptParameterError` z nazwą tego parametru. Dosłowne klamry w treści szablonu (np. przykład JSON) nie mogą psuć renderowania,
   - rejestr promptów z funkcjami `register(template)` oraz `get_template(name: str, version: str | None = None) -> PromptTemplate`. Gdy nie podasz `version`, funkcja zwraca najnowszą wersję. Gdy szablon lub wersja nie istnieje, rzuca wyjątek,
   - co najmniej po jednym szablonie dla typów `invoice`, `contract` i `report`, a dla jednego z nich dwie wersje (`v1` i `v2`) różniące się treścią instrukcji.

3. Moduł `message_builder.py` z funkcją `build_messages(document: str, user_question: str, doc_type: str, template_version: str | None = None, few_shot: list[tuple[str, str]] | None = None, history: list[dict] | None = None) -> list[dict]`:
   - zwraca listę słowników `{"role": ..., "content": ...}` zgodną z formatem Chat Completions API,
   - pierwsza wiadomość to zawsze `system`. System prompt zawiera cztery elementy: personę, instrukcje operacyjne, twarde ograniczenia (np. „nie wymyślaj danych spoza dokumentu”) i oczekiwany format odpowiedzi,
   - przykłady few-shot trafiają po system prompcie jako pary wiadomości `user`/`assistant`,
   - historia rozmowy (jeśli jest) trafia po przykładach,
   - ostatnia wiadomość to `user` z treścią dokumentu wyraźnie oddzieloną ogranicznikami (np. `<document>...</document>`) i z pytaniem użytkownika.

4. Moduł `tokens.py`:
   - klasa `TokenEstimator` (wrapper na `tiktoken`) z metodą `estimate_tokens(text: str) -> int` i z encoderem dobranym do modelu. Dla nieznanego modelu ma działać fallback do domyślnego kodowania (np. `o200k_base`). Konstruktor ma przyjmować opcjonalny własny tokenizer, żeby w testach dało się go podmienić,
   - metoda `estimate_messages_tokens(messages: list[dict]) -> int`,
   - funkcja `trim_text_to_tokens(text: str, max_tokens: int, strategy: str = "head", estimator: TokenEstimator | None = None) -> str` z dwiema strategiami: `"head"` (zostaje sam początek) i `"head_tail"` (zostaje początek i koniec, a w środku znacznik pominięcia, np. `[...]`). Wynik nigdy nie przekracza `max_tokens`. Tekst, który już się mieści, wraca bez zmian. Nieznana strategia powoduje `ValueError`,
   - funkcja `trim_history(messages: list[dict], max_tokens: int, estimator: TokenEstimator | None = None) -> list[dict]`, która usuwa najstarsze wiadomości rozmowy, ale **zawsze** zachowuje wiadomość `system` i ostatnią wiadomość `user`,
   - funkcja `fits_in_context(messages: list[dict], context_window: int, max_output_tokens: int, estimator: TokenEstimator | None = None) -> bool`, która sprawdza, czy zapytanie razem z zarezerwowanym miejscem na odpowiedź mieści się w oknie kontekstu.

5. Moduł `costs.py`:
   - funkcja `calculate_cost(usage: dict, model: str) -> float` licząca koszt w USD z pól `input_tokens` i `output_tokens` według wzoru: `input_tokens / 1_000_000 * cena_input + output_tokens / 1_000_000 * cena_output`. Nieznany model albo brak pola w `usage` powoduje czytelny wyjątek,
   - funkcja `estimate_cost(messages: list[dict], model: str, expected_output_tokens: int) -> float`, która szacuje koszt przed wysłaniem zapytania (na podstawie `TokenEstimator`),
   - klasa `CostTracker(monthly_budget_usd: float)` z metodami:
     - `record(usage: dict, model: str, day: datetime.date) -> float` zapisuje wywołanie i zwraca jego koszt,
     - `total(year: int, month: int) -> float` zwraca sumę kosztów w danym miesiącu,
     - `can_afford(estimated_cost: float, year: int, month: int) -> bool`,
     - `monthly_report(year: int, month: int) -> dict` ze słownikiem zawierającym co najmniej klucze `calls`, `input_tokens`, `output_tokens`, `total_cost_usd`, `budget_usd`, `remaining_usd`.

     Data jest **zawsze** przekazywana jako argument. `CostTracker` nie korzysta z `date.today()`.

6. Moduł `fake_client.py` – atrapa klienta API do lokalnego uruchamiania i testów:
   - własne wyjątki: `RateLimitError` (odpowiednik HTTP 429), `ServerError` (5xx), `APITimeoutError`, `AuthenticationError` (401), `BadRequestError` (400),
   - klasa `FakeLLMClient(script: list)`, gdzie `script` to kolejne zachowania: odpowiedź do zwrócenia albo wyjątek do rzucenia,
   - metoda `create(messages: list[dict], model: str, timeout: float, max_tokens: int)`, która zwraca obiekt odpowiedzi z polami `text` (`str`) i `usage` (`{"input_tokens": int, "output_tokens": int}`) i zapamiętuje liczbę wywołań oraz argumenty ostatniego wywołania.

   Ten sam interfejs `create(...)` ma mieć cienki adapter na prawdziwy SDK (`OpenAIClientAdapter`), który mapuje błędy SDK na wyjątki powyżej i odczytuje `usage` z odpowiedzi.

7. Moduł `client.py` z klasą `DocumentAssistantClient(api, settings, cost_tracker, sleep=time.sleep, rand=random.uniform)`:
   - `api` to dowolny obiekt z metodą `create(...)`: `FakeLLMClient` albo adapter prawdziwego SDK (wstrzykiwanie zależności),
   - metoda `call_api_with_retry(messages: list[dict], timeout: float, max_retries: int)` ponawia wywołanie przy `RateLimitError`, `ServerError` i `APITimeoutError`. Czas oczekiwania przed ponowieniem nr `n` (liczony od 0) wynosi `min(base_delay * 2 ** n, max_delay) + jitter`, gdzie jitter pochodzi z `rand(0, jitter_max)`. Przy `AuthenticationError` i `BadRequestError` **nie** ponawia, tylko od razu przekazuje błąd dalej. Po wyczerpaniu prób rzuca wyjątek `LLMCallFailedError` z informacją o liczbie prób i ostatnim błędzie,
   - metoda `ask(document: str, question: str, doc_type: str, template_version: str | None = None, day: datetime.date) -> AssistantAnswer`:
     - buduje wiadomości,
     - przycina dokument, jeśli zapytanie nie mieści się w oknie kontekstu,
     - sprawdza budżet na podstawie estymacji (gdy go przekracza, rzuca `BudgetExceededError` **bez** wywołania API),
     - wywołuje API z retry,
     - wyciąga tekst odpowiedzi (pusta odpowiedź oznacza wyjątek),
     - zapisuje rzeczywisty koszt z `usage` w `CostTracker`,
   - `AssistantAnswer` (dataclass) ma pola: `text` (`str`), `usage` (`dict`), `cost_usd` (`float`), `prompt_version` (`str`), `was_trimmed` (`bool`).

8. Skrypt `main.py`, który domyślnie (bez klucza API) uruchamia asystenta na `FakeLLMClient` dla 2–3 przykładowych dokumentów i wypisuje odpowiedzi oraz raport kosztów za ustaloną datę. Z flagą `--real` korzysta z prawdziwego API (wtedy wymaga klucza w `.env`).

9. Katalog `tests/` z testami `pytest`:
   - testy jednostkowe w plikach `tests/test_*.py` używające `unittest.mock` (`MagicMock`, `side_effect`, `call_args`) i/lub `pytest-mock` (`mocker.patch`),
   - testy ewaluacyjne w osobnym pliku (np. `tests/evals/test_eval_answers.py`) oznaczone markerem `@pytest.mark.eval`.


**Dodatkowe wymagania:**

- Żaden klucz API nie może trafić do repozytorium ani do logów. Sprawdź to w historii `git` przed oddaniem projektu.
- Testy jednostkowe nie mogą łączyć się z siecią ani zależeć od bieżącej daty i losowości. `sleep` i `rand` podmieniasz w testach atrapami, a daty przekazujesz jawnie (np. `date(2025, 3, 15)`). Cały zestaw jednostkowy ma działać bez pliku `.env` i wykonywać się w ciągu kilku sekund.
- Testy logiki przycinania mają działać bez pobierania plików kodowania `tiktoken`. Użyj w nich prostego, wstrzykniętego tokenizera, np. „1 słowo = 1 token”.
- Konfigurację `pytest` (zarejestrowany marker `eval`, domyślne pomijanie testów ewaluacyjnych przez `addopts`) umieść w `pyproject.toml`.
- Każdy moduł ma jedną odpowiedzialność. `client.py` nie zawiera treści promptów, a `prompt_templates.py` nie wie nic o API.
- Wyjątki mają czytelne komunikaty (np. nazwa brakującego parametru, liczba wykonanych prób, kwota przekroczenia budżetu).
- **Krok dalej: zaprojektuj harness ewaluacyjny dla LLM.** Przygotuj w `tests/evals/` zestaw co najmniej 5 przypadków testowych (dokument, pytanie, oczekiwane fakty, np. kwota brutto, NIP, termin płatności) zapisanych w pliku danych (`tests/evals/cases.json`). Wspólny klient do prawdziwego API udostępnij w `conftest.py` jako fixture. Gdy w środowisku nie ma klucza API, fixture pomija testy (`pytest.skip`). Każdy test eval sprawdza, czy odpowiedź modelu zawiera oczekiwane fakty, a na koniec przebiegu wypisuje podsumowanie: liczbę zaliczonych przypadków i łączny koszt przebiegu. Testy eval uruchamiasz wyłącznie jawnie (`pytest -m eval`) i nigdy nie są częścią domyślnego `pytest`.

:bulb: **Podpowiedź:**  
Doczytaj, jak w `pytest` rejestruje się własne markery i jak wybiera się lub wyklucza testy opcją `-m`. Zobacz też, jak zbudowane są gotowe frameworki ewaluacyjne: jak opisują przypadki testowe (dane wejściowe + oczekiwany wynik) i jak liczą metryki. Twój harness może być ich bardzo uproszczoną wersją.
Zajrzyj tutaj:  
[pytest – How to mark test functions with attributes](https://docs.pytest.org/en/stable/how-to/mark.html)  
[OpenAI Evals – repozytorium i dokumentacja](https://github.com/openai/evals)


**Co powinieneś zrobić?**

- Załóż projekt (np. `uv init`), dodaj zależności (`openai`, `python-dotenv`, `tiktoken`, `pytest`, `pytest-mock`) i wygeneruj `requirements.txt`.
- Przygotuj katalog `data/` z co najmniej trzema przykładowymi dokumentami: krótką fakturą, umową i raportem. Jeden z nich ma być na tyle długi, żeby przy małym ustawionym `CONTEXT_WINDOW` (np. 500 tokenów) wymagał przycięcia.
- Przygotuj skrypty dla `FakeLLMClient` odtwarzające typowe scenariusze: sukces za pierwszym razem, dwa błędy 429 i sukces, same błędy 5xx aż do wyczerpania prób, błąd 401, pusta odpowiedź.
- W cenniku w `config.py` ustaw dla modelu testowego ceny, które pozwolą łatwo sprawdzić obliczenia. Przykład kontrolny: przy cenie 2,50 USD / 1M tokenów wejściowych i 10,00 USD / 1M tokenów wyjściowych wywołanie z `usage = {"input_tokens": 1200, "output_tokens": 300}` kosztuje dokładnie `0.006` USD.


**Funkcjonalności, które powinieneś napisać:**

- Renderowanie szablonu `invoice` w dwóch wersjach (`v1`, `v2`) i pobranie najnowszej wersji z rejestru bez podawania numeru. Test sprawdza, że brak parametru kończy się `MissingPromptParameterError` z nazwą tego parametru.
- `build_messages()` dla faktury z jednym przykładem few-shot. Test sprawdza kolejność ról (`system`, `user`, `assistant`, `user`) oraz to, że dokument w ostatniej wiadomości jest otoczony ogranicznikami.
- Przycinanie: przy tokenizerze „1 słowo = 1 token” tekst 100-słowowy przycięty do 20 tokenów strategią `head` ma najwyżej 20 tokenów i zaczyna się od pierwszego słowa. Strategią `head_tail` zawiera też ostatnie słowo i znacznik pominięcia. Tekst krótszy od limitu wraca bez zmian.
- `trim_history()` usuwa najstarsze wiadomości, a wiadomość `system` i ostatnie pytanie użytkownika zostają nawet przy bardzo małym limicie.
- `fits_in_context()` zwraca `False`, gdy suma tokenów wiadomości i `max_output_tokens` przekracza okno kontekstu, a dla wartości dokładnie równej limitowi zwraca `True`.
- Retry: dla scenariusza `[RateLimitError, RateLimitError, sukces]` z `base_delay=1`, `max_delay=30` i jitterem podmienionym na `0` klient wykonuje 3 wywołania API, a atrapa `sleep` zostaje wywołana z wartościami `1` i `2`. Dla samych `ServerError` przy `max_retries=3` wykonuje dokładnie 4 wywołania i rzuca `LLMCallFailedError`. Dla `AuthenticationError` wykonuje dokładnie 1 wywołanie i nie wywołuje `sleep`.
- Test z `MagicMock` jako `api` sprawdza przez `call_args`, że do `create()` trafił poprawny model, timeout i lista wiadomości.
- Test z `mocker.patch` podmienia funkcję z innego modułu (np. `time.sleep` używane przez `client.py` albo `load_dotenv` w `config.py`).
- Koszty: `calculate_cost()` daje `0.006` dla przykładu kontrolnego. `CostTracker` po zapisaniu wywołań z dat `2025-03-10`, `2025-03-28` i `2025-04-01` w raporcie za marzec 2025 pokazuje 2 wywołania, a w raporcie za kwiecień 1 wywołanie.
- `ask()` przy wyczerpanym budżecie rzuca `BudgetExceededError`, a atrapa API nie zostaje wywołana ani razu (sprawdzisz to przez `assert_not_called()`).
- Polecenie `pytest` uruchamia tylko testy jednostkowe (wszystkie zielone, bez `.env`), a `pytest -m eval` uruchamia wyłącznie testy ewaluacyjne (pomijane, gdy brak klucza API).


**Twoje rozwiązanie powinno składać się z:**

- `config.py` i `.env.example` – konfiguracja, cennik i ładowanie sekretów,
- `prompt_templates.py` – `PromptTemplate`, rejestr i wersje promptów,
- `message_builder.py` – `build_messages()`,
- `tokens.py` – `TokenEstimator`, `trim_text_to_tokens()`, `trim_history()`, `fits_in_context()`,
- `costs.py` – `calculate_cost()`, `estimate_cost()`, `CostTracker`,
- `fake_client.py` – atrapa klienta API, wyjątki i adapter prawdziwego SDK,
- `client.py` – `DocumentAssistantClient` z `call_api_with_retry()` i `ask()`,
- `main.py` – demonstracja działania na atrapie (i opcjonalnie na prawdziwym API),
- `data/` – przykładowe dokumenty,
- `tests/` – testy jednostkowe (`test_*.py`) oraz `tests/evals/` z `conftest.py`, `cases.json` i testami oznaczonymi `@pytest.mark.eval`,
- `pyproject.toml` (zależności i konfiguracja `pytest`), `requirements.txt` i `.gitignore` (z wpisem `.env`),
- `README.md` z opisem projektu, instrukcją uruchomienia (`main.py`, testy jednostkowe, testy eval) i krótkim opisem przyjętej architektury.

&nbsp;

> ⭐ ***README** to coś więcej niż opis. Poprzez nie **pokazujesz swoje mocne strony** – swoją dokładność, sposób myślenia i podejście do rozwiązywania problemów. Niech Twoje README pokaże, że masz **świetne predyspozycje do rozwoju!***
> 
> 🎁 *Zacznij od razu. Skorzystaj z **[szablonu README i wskazówek](https://github.com/devmentor-pl/readme-template)**.* 
