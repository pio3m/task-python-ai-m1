> ⭐ ***README** to coś więcej niż opis. Poprzez nie **pokazujesz swoje mocne strony** – swoją dokładność, sposób myślenia i podejście do rozwiązywania problemów. Niech Twoje README pokaże, że masz **świetne predyspozycje do rozwoju!***
> 
> 🎁 *Zacznij od razu. Skorzystaj z **[szablonu README i wskazówek](https://github.com/devmentor-pl/readme-template)**.* 

&nbsp;


# Stwórz backend Document Assistant: klient LLM z zarządzaniem promptami, budżetem i testami

Zbuduj backend asystenta, który analizuje dokumenty biznesowe (faktury, umowy, raporty) i odpowiada na pytania użytkownika przez LLM API. Kod ma być bezpieczny (żadnych kluczy w repozytorium), odporny na błędy API i pilnować kosztów. Jego logikę ma sprawdzać zestaw testów, który działa bez sieci, bez klucza API i za 0 zł.

Gotowa atrapa klienta API (`fake_client.py`) jest już w repozytorium, więc możesz skupić się na własnej logice. Nazwy klas, metod i typów zwracanych wartości dobierz sam. Liczy się to, żeby projekt robił to, co opisano niżej, i dało się go sensownie przetestować.

**Zakres projektu:**

- budowa zapytań do LLM: System Prompt, User Message i przykłady few-shot,
- zarządzanie promptami (szablony i wersje w kodzie) oraz kontekstem (tokeny, przycinanie dokumentu i historii rozmowy),
- konfiguracja i sekrety w `.env`, odporność klienta na błędy (timeout, retry, backoff, jitter),
- liczenie kosztów na podstawie pola `usage` i pilnowanie budżetu,
- osobne testy jednostkowe z atrapami (Mock/Stub) i testy ewaluacyjne uruchamiane na prawdziwym modelu.


**Co dostajesz na start:**

- `fake_client.py`: gotowa atrapa klienta. Zawiera wyjątki `RateLimitError` (429), `ServerError` (5xx), `APITimeoutError`, `AuthenticationError` (401) i `BadRequestError` (400), prostą odpowiedź z polami `text` oraz `usage` (`input_tokens`, `output_tokens`) i klasę `FakeLLMClient`. Atrapa odtwarza „scenariusz”, czyli listę kolejnych zachowań: odpowiedź do zwrócenia albo wyjątek do rzucenia. Zlicza też wywołania i pamięta argumenty ostatniego z nich. Przeczytaj ją, zanim zaczniesz. Reszta kodu ma korzystać z jej interfejsu `create(...)`.


**Co powinno znaleźć się w Twoim projekcie?**

1. **Konfiguracja (`config.py`)** w jednym miejscu, z wartościami wczytywanymi z `.env` przez `python-dotenv`. Powinna obejmować:
   - klucz API,
   - nazwę modelu (z sensowną wartością domyślną),
   - timeout i maksymalną liczbę ponowień,
   - rozmiar okna kontekstu i limit tokenów odpowiedzi,
   - miesięczny budżet w USD,
   - cennik modeli (koszt za 1 000 000 tokenów wejściowych i wyjściowych, osobno dla każdego modelu).

   Brak klucza nie może powodować błędu przy imporcie ani w testach jednostkowych. Błąd ma się pojawić dopiero przy próbie utworzenia prawdziwego klienta API. Dołącz `.env.example` ze wszystkimi kluczami. Prawdziwy `.env` dodaj do `.gitignore`.

2. **Szablony promptów (`prompt_templates.py`)**:
   - szablon ma nazwę, wersję oraz osobne treści dla system promptu i user message, a także metodę renderującą go z parametrami,
   - brakujący parametr powoduje własny, czytelny wyjątek z nazwą tego parametru,
   - dosłowne klamry w treści szablonu (np. przykład JSON) nie mogą psuć renderowania,
   - jest rejestr szablonów: rejestrowanie oraz pobieranie po nazwie i opcjonalnej wersji (bez wersji dostajesz najnowszą, a gdy szablon lub wersja nie istnieje, dostajesz wyjątek),
   - są co najmniej po jednym szablonie dla `invoice`, `contract` i `report`. Dla jednego z nich zrób dwie wersje (`v1` i `v2`) różniące się treścią instrukcji.

3. **Budowanie wiadomości (`message_builder.py`)** z funkcją `build_messages()`, która z dokumentu, pytania, typu dokumentu i opcjonalnych: wersji szablonu, przykładów few-shot oraz historii rozmowy tworzy listę wiadomości w formacie Chat Completions (`{"role": ..., "content": ...}`):
   - pierwsza wiadomość to zawsze `system`. System prompt zawiera cztery elementy: personę, instrukcje operacyjne, twarde ograniczenia (np. „nie wymyślaj danych spoza dokumentu”) i oczekiwany format odpowiedzi,
   - dalej idą przykłady few-shot (pary `user`/`assistant`), a po nich historia rozmowy (jeśli jest),
   - ostatnia wiadomość to `user` z dokumentem wyraźnie oddzielonym ogranicznikami (np. `<document>...</document>`) i z pytaniem użytkownika.

4. **Tokeny i kontekst (`tokens.py`)**:
   - estymacja liczby tokenów tekstu i listy wiadomości z użyciem `tiktoken`. Encoder dobierz do modelu, a dla nieznanego modelu użyj domyślnego kodowania (np. `o200k_base`). Zadbaj, żeby w testach dało się podmienić tokenizer na prosty własny,
   - przycinanie tekstu do limitu tokenów dwiema strategiami: `head` (zostaje początek) i `head_tail` (zostaje początek i koniec, a w środku znacznik pominięcia, np. `[...]`). Wynik nigdy nie przekracza limitu, tekst który się mieści wraca bez zmian, a nieznana strategia powoduje `ValueError`,
   - przycinanie historii rozmowy: usuwa najstarsze wiadomości, ale **zawsze** zachowuje wiadomość `system` i ostatnią wiadomość `user`,
   - sprawdzanie, czy zapytanie razem z zarezerwowanym miejscem na odpowiedź mieści się w oknie kontekstu (wartość dokładnie równa limitowi się mieści).

5. **Koszty (`costs.py`)**:
   - obliczanie kosztu w USD z pól `input_tokens` i `output_tokens` według wzoru: `input_tokens / 1_000_000 * cena_input + output_tokens / 1_000_000 * cena_output`. Nieznany model albo brak pola w `usage` powoduje czytelny wyjątek,
   - szacowanie kosztu przed wysłaniem zapytania (na podstawie estymacji tokenów wiadomości i oczekiwanej długości odpowiedzi),
   - `CostTracker` z miesięcznym budżetem, który potrafi: zapisać wywołanie (z modelem, `usage` i datą), podać sumę kosztów w danym miesiącu, odpowiedzieć, czy kolejne wywołanie o danym koszcie mieści się w budżecie, oraz zwrócić raport miesięczny (liczba wywołań, tokeny wejściowe i wyjściowe, koszt łączny, budżet, pozostała kwota).

   Data jest **zawsze** przekazywana jako argument. `CostTracker` nie korzysta z `date.today()`.

6. **Adapter prawdziwego SDK**: cienka klasa z tym samym interfejsem `create(...)` co `FakeLLMClient`. Mapuje błędy SDK `openai` na wyjątki z `fake_client.py` i zwraca odpowiedź w takim samym kształcie (`text` + `usage`). Potrzebujesz go do trybu `--real` i do testów ewaluacyjnych.

7. **Klient (`client.py`)** `DocumentAssistantClient`, któremu wstrzykujesz: obiekt API (atrapę albo adapter), ustawienia, `CostTracker` oraz funkcje `sleep` i losowania jittera (żeby dało się je podmienić w testach):
   - metoda z ponawianiem (`call_api_with_retry`) ponawia wywołanie przy `RateLimitError`, `ServerError` i `APITimeoutError`. Czas oczekiwania przed ponowieniem nr `n` (liczony od 0) wynosi `min(base_delay * 2 ** n, max_delay) + jitter`, gdzie jitter to losowa wartość z przedziału `0..jitter_max`. Parametry `base_delay`, `max_delay` i `jitter_max` mają być konfigurowalne. Przy `AuthenticationError` i `BadRequestError` nie ponawiasz, tylko od razu przekazujesz błąd dalej. Po wyczerpaniu prób rzucasz własny wyjątek `LLMCallFailedError` z informacją o liczbie prób i ostatnim błędzie,
   - metoda `ask(...)` przyjmuje dokument, pytanie, typ dokumentu, opcjonalną wersję szablonu i datę. Kolejno:
     - buduje wiadomości,
     - przycina dokument, jeśli zapytanie nie mieści się w oknie kontekstu,
     - sprawdza budżet na podstawie estymacji (gdy go przekracza, rzuca `BudgetExceededError` **bez** wywołania API),
     - wywołuje API z retry,
     - wyciąga tekst odpowiedzi (pusta odpowiedź oznacza wyjątek),
     - zapisuje rzeczywisty koszt z `usage` w `CostTracker`,
   - wynik `ask()` powinien zawierać co najmniej: tekst odpowiedzi, `usage`, koszt, użytą wersję promptu i informację, czy dokument został przycięty.

8. **Skrypt `main.py`**: domyślnie (bez klucza API) uruchamia asystenta na `FakeLLMClient` dla 2–3 przykładowych dokumentów i wypisuje odpowiedzi oraz raport kosztów za ustaloną datę. Z flagą `--real` korzysta z prawdziwego API (wtedy wymaga klucza w `.env`).

9. **Katalog `tests/`** z testami `pytest`:
   - testy jednostkowe w `tests/test_*.py` używające `unittest.mock` (`MagicMock`, `side_effect`, `call_args`) i/lub `pytest-mock` (`mocker.patch`),
   - testy ewaluacyjne w osobnym pliku (np. `tests/evals/test_eval_answers.py`) oznaczone markerem `@pytest.mark.eval`.


**Dodatkowe wymagania:**

- Żaden klucz API nie może trafić do repozytorium ani do logów. Sprawdź to w historii `git` przed oddaniem projektu.
- Testy jednostkowe nie mogą łączyć się z siecią ani zależeć od bieżącej daty i losowości. `sleep` i jitter podmieniasz w testach atrapami, a daty przekazujesz jawnie (np. `date(2025, 3, 15)`). Cały zestaw jednostkowy ma działać bez pliku `.env` i wykonywać się w ciągu kilku sekund.
- Testy logiki przycinania mają działać bez pobierania plików kodowania `tiktoken`. Użyj w nich prostego, wstrzykniętego tokenizera, np. „1 słowo = 1 token”.
- Konfigurację `pytest` (zarejestrowany marker `eval`, domyślne pomijanie testów ewaluacyjnych przez `addopts`) umieść w `pyproject.toml`.
- Każdy moduł ma jedną odpowiedzialność. `client.py` nie zawiera treści promptów, a `prompt_templates.py` nie wie nic o API.
- Wyjątki mają czytelne komunikaty (np. nazwa brakującego parametru, liczba wykonanych prób, kwota przekroczenia budżetu).
- **Krok dalej: zaprojektuj harness ewaluacyjny dla LLM.** Przygotuj w `tests/evals/` zestaw co najmniej 5 przypadków testowych (dokument, pytanie, oczekiwane fakty, np. kwota brutto, NIP, termin płatności) zapisanych w pliku danych (`tests/evals/cases.json`). Wspólny klient do prawdziwego API udostępnij w `conftest.py` jako fixture. Gdy w środowisku nie ma klucza API, fixture pomija testy (`pytest.skip`). Każdy test eval sprawdza, czy odpowiedź modelu zawiera oczekiwane fakty, a na koniec przebiegu wypisuje podsumowanie: liczbę zaliczonych przypadków i łączny koszt przebiegu. Testy eval uruchamiasz wyłącznie jawnie (`pytest -m eval`) i nigdy nie są częścią domyślnego `pytest`.

:bulb: **Podpowiedź:**  
Doczytaj, jak w `pytest` rejestruje się własne markery i jak wybiera się lub wyklucza testy opcją `-m`. Zobacz też, jak zbudowane są gotowe frameworki ewaluacyjne: jak opisują przypadki testowe (dane wejściowe + oczekiwany wynik) i jak liczą metryki. Twój harness może być ich bardzo uproszczoną wersją.
Zajrzyj tutaj:  
[pytest: How to mark test functions with attributes](https://docs.pytest.org/en/stable/how-to/mark.html)  
[OpenAI Evals: repozytorium i dokumentacja](https://github.com/openai/evals)


**Co powinieneś zrobić?**

- Załóż projekt (np. `uv init`), dodaj zależności (`openai`, `python-dotenv`, `tiktoken`, `pytest`, `pytest-mock`) i wygeneruj `requirements.txt`.
- Przygotuj katalog `data/` z co najmniej trzema przykładowymi dokumentami: krótką fakturą, umową i raportem. Jeden z nich ma być na tyle długi, żeby przy małym ustawionym oknie kontekstu (np. 500 tokenów) wymagał przycięcia.
- Przygotuj w testach scenariusze dla `FakeLLMClient` odtwarzające typowe sytuacje: sukces za pierwszym razem, dwa błędy 429 i sukces, same błędy 5xx aż do wyczerpania prób, błąd 401, pusta odpowiedź.
- W cenniku w `config.py` ustaw dla modelu testowego ceny, które pozwolą łatwo sprawdzić obliczenia. Przykład kontrolny: przy cenie 2,50 USD / 1M tokenów wejściowych i 10,00 USD / 1M tokenów wyjściowych wywołanie z `usage = {"input_tokens": 1200, "output_tokens": 300}` kosztuje dokładnie `0.006` USD.


**Funkcjonalności, które powinieneś pokazać (najlepiej w testach):**

- Renderowanie szablonu `invoice` w dwóch wersjach (`v1`, `v2`) i pobranie najnowszej wersji z rejestru bez podawania numeru. Brak parametru kończy się wyjątkiem z nazwą tego parametru.
- `build_messages()` dla faktury z jednym przykładem few-shot: kolejność ról to `system`, `user`, `assistant`, `user`, a dokument w ostatniej wiadomości jest otoczony ogranicznikami.
- Przycinanie: przy tokenizerze „1 słowo = 1 token” tekst 100-słowowy przycięty do 20 tokenów strategią `head` ma najwyżej 20 tokenów i zaczyna się od pierwszego słowa. Strategia `head_tail` zawiera też ostatnie słowo i znacznik pominięcia. Tekst krótszy od limitu wraca bez zmian.
- Przycinanie historii usuwa najstarsze wiadomości, a wiadomość `system` i ostatnie pytanie użytkownika zostają nawet przy bardzo małym limicie.
- Sprawdzenie okna kontekstu zwraca `False`, gdy suma tokenów wiadomości i limitu odpowiedzi przekracza okno, a dla wartości dokładnie równej limitowi zwraca `True`.
- Retry: dla scenariusza `[RateLimitError, RateLimitError, sukces]` z `base_delay=1`, `max_delay=30` i jitterem podmienionym na `0` klient wykonuje 3 wywołania API, a atrapa `sleep` zostaje wywołana z wartościami `1` i `2`. Dla samych `ServerError` przy `max_retries=3` wykonuje dokładnie 4 wywołania i rzuca `LLMCallFailedError`. Dla `AuthenticationError` wykonuje dokładnie 1 wywołanie i nie wywołuje `sleep`.
- Test z `MagicMock` jako obiektem API sprawdza przez `call_args`, że do `create()` trafił poprawny model, timeout i lista wiadomości.
- Test z `mocker.patch` podmienia funkcję z innego modułu (np. `time.sleep` używane przez `client.py` albo `load_dotenv` w `config.py`).
- Koszty: dla przykładu kontrolnego koszt wynosi `0.006`. `CostTracker` po zapisaniu wywołań z dat `2025-03-10`, `2025-03-28` i `2025-04-01` w raporcie za marzec 2025 pokazuje 2 wywołania, a w raporcie za kwiecień 1 wywołanie.
- `ask()` przy wyczerpanym budżecie rzuca `BudgetExceededError`, a atrapa API nie zostaje wywołana ani razu (sprawdzisz to przez `assert_not_called()`).
- Polecenie `pytest` uruchamia tylko testy jednostkowe (wszystkie zielone, bez `.env`), a `pytest -m eval` uruchamia wyłącznie testy ewaluacyjne (pomijane, gdy brak klucza API).


**Twoje rozwiązanie powinno składać się z:**

- `fake_client.py`: gotowa atrapa klienta (dostajesz ją na start, możesz ją rozszerzyć),
- adaptera prawdziwego SDK (w `fake_client.py` albo w osobnym module, np. `openai_adapter.py`),
- `config.py` i `.env.example`: konfiguracja, cennik i ładowanie sekretów,
- `prompt_templates.py`: szablony, rejestr i wersje promptów,
- `message_builder.py`: budowanie listy wiadomości,
- `tokens.py`: estymacja tokenów, przycinanie tekstu i historii, kontrola okna kontekstu,
- `costs.py`: liczenie i szacowanie kosztów oraz `CostTracker`,
- `client.py`: `DocumentAssistantClient` z ponawianiem i metodą `ask()`,
- `main.py`: demonstracja działania na atrapie (i opcjonalnie na prawdziwym API),
- `data/`: przykładowe dokumenty,
- `tests/`: testy jednostkowe (`test_*.py`) oraz `tests/evals/` z `conftest.py`, `cases.json` i testami oznaczonymi `@pytest.mark.eval`,
- `pyproject.toml` (zależności i konfiguracja `pytest`), `requirements.txt` i `.gitignore` (z wpisem `.env`),
- `README.md` z opisem projektu, instrukcją uruchomienia (`main.py`, testy jednostkowe, testy eval) i krótkim opisem przyjętej architektury.

&nbsp;

> ⭐ ***README** to coś więcej niż opis. Poprzez nie **pokazujesz swoje mocne strony** – swoją dokładność, sposób myślenia i podejście do rozwiązywania problemów. Niech Twoje README pokaże, że masz **świetne predyspozycje do rozwoju!***
> 
> 🎁 *Zacznij od razu. Skorzystaj z **[szablonu README i wskazówek](https://github.com/devmentor-pl/readme-template)**.* 
