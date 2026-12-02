> ⭐ ***README** to coś więcej niż opis. Poprzez nie **pokazujesz swoje mocne strony** – swoją dokładność, sposób myślenia i podejście do rozwiązywania problemów. Niech Twoje README pokaże, że masz **świetne predyspozycje do rozwoju!***
> 
> 🎁 *Zacznij od razu. Skorzystaj z **[szablonu README i wskazówek](https://github.com/devmentor-pl/readme-template)**.* 

&nbsp;


# Stwórz backend Document Assistant: klient LLM z zarządzaniem promptami i kontrolą kosztów

Zbuduj backend asystenta, który analizuje dokumenty biznesowe (faktury, umowy, raporty) i odpowiada na pytania użytkownika przez LLM API. Kod ma być bezpieczny (żadnych kluczy w repozytorium), odporny na błędy API i ma pilnować kosztów.

W repozytorium jest gotowa atrapa klienta API (`fake_client.py`), więc całość uruchomisz bez klucza i za 0 zł. Nazwy klas, metod i struktur danych dobierasz sam. Jeśli czegoś nie określono niżej, wybierz rozwiązanie, które uważasz za sensowne, i opisz je krótko w README.

**Zakres projektu:**

- budowa zapytań do LLM: System Prompt, User Message i przykład few-shot,
- szablony promptów z wersjami oraz zarządzanie kontekstem (tokeny, przycinanie),
- konfiguracja i sekrety w `.env`, ponawianie zapytań po błędach API,
- liczenie kosztów z pola `usage` i pilnowanie budżetu,
- (nice to have) testy jednostkowe z atrapami i testy ewaluacyjne.


**Co dostajesz na start:**

- `fake_client.py`: atrapa klienta z wyjątkami `RateLimitError` (429), `ServerError` (5xx), `APITimeoutError`, `AuthenticationError` (401), `BadRequestError` (400), odpowiedzią `LLMResponse` (`text` + `usage` z `input_tokens` i `output_tokens`) i klasą `FakeLLMClient`. Atrapa odtwarza „scenariusz”, czyli listę kolejnych kroków. Każdy krok to odpowiedź do zwrócenia albo wyjątek do rzucenia. Przeczytaj ją przed rozpoczęciem pracy. Reszta Twojego kodu ma korzystać z jej metody `create(...)`.


**Co powinno znaleźć się w Twoim projekcie?**

1. **Konfiguracja (`config.py` + `.env.example`)**, wczytywana przez `python-dotenv`. Ma zawierać: klucz API, nazwę modelu, timeout, maksymalną liczbę ponowień, rozmiar okna kontekstu, limit tokenów odpowiedzi, miesięczny budżet w USD i cennik modeli (USD za 1 000 000 tokenów wejściowych i wyjściowych). Brak klucza nie może powodować błędu przy imporcie. Program zgłasza błąd dopiero wtedy, gdy próbujesz użyć prawdziwego API. Plik `.env` dodaj do `.gitignore`.

2. **Szablony promptów (`prompt_templates.py`)**:
   - każdy szablon ma nazwę, wersję, treść system promptu i treść user message oraz metodę, która wstawia do nich parametry,
   - brak parametru kończy się czytelnym wyjątkiem z nazwą tego parametru,
   - rejestr szablonów pozwala pobrać szablon po nazwie i wersji. Bez podanej wersji zwraca najnowszą,
   - przygotuj szablony dla `invoice`, `contract` i `report`. Szablon `invoice` ma mieć dwie wersje: `v1` i `v2`.

3. **Budowanie wiadomości (`message_builder.py`)**: funkcja `build_messages()` tworzy listę wiadomości `{"role": ..., "content": ...}` w tej kolejności:
   - `system` z personą, instrukcjami, ograniczeniami (np. „nie wymyślaj danych spoza dokumentu”) i formatem odpowiedzi,
   - opcjonalne przykłady few-shot (pary `user`/`assistant`),
   - na końcu `user` z pytaniem i dokumentem otoczonym ogranicznikami, np. `<document>...</document>`.

4. **Tokeny i kontekst (`tokens.py`)**:
   - liczenie tokenów tekstu i listy wiadomości przez `tiktoken`. Dla nieznanego modelu użyj kodowania `o200k_base`,
   - przycinanie tekstu do limitu tokenów strategią `head` (zostaje początek) i `head_tail` (zostaje początek i koniec, a w środku znacznik `[...]`). Wynik nie przekracza limitu. Tekst, który się mieści, wraca bez zmian,
   - przycinanie historii rozmowy: najpierw usuwasz najstarsze wiadomości, ale zawsze zostają `system` i ostatnia wiadomość `user`,
   - sprawdzenie, czy wiadomości razem z limitem tokenów odpowiedzi mieszczą się w oknie kontekstu. Wynik równy oknu się mieści.

5. **Koszty (`costs.py`)**:
   - koszt w USD: `input_tokens / 1_000_000 * cena_input + output_tokens / 1_000_000 * cena_output`. Nieznany model kończy się wyjątkiem,
   - `CostTracker` z miesięcznym budżetem: zapisuje wywołanie (model, `usage`, data), sprawdza, czy kolejny koszt zmieści się w budżecie danego miesiąca, i zwraca raport miesięczny (liczba wywołań, tokeny wejściowe i wyjściowe, koszt łączny, pozostała kwota). Datę zawsze przekazujesz jako argument. Nie używaj `date.today()`.

6. **Klient (`client.py`)**: klasa `DocumentAssistantClient`, której przekazujesz obiekt API (atrapę albo adapter prawdziwego SDK), konfigurację, `CostTracker` i funkcję `sleep`:
   - `call_api_with_retry()` ponawia wywołanie po `RateLimitError`, `ServerError` i `APITimeoutError`. Przed ponowieniem nr `n` (liczonym od 0) czeka `min(base_delay * 2 ** n, max_delay) + jitter`, gdzie jitter to losowa liczba z przedziału `0..jitter_max`. Po `AuthenticationError` i `BadRequestError` nie ponawia wywołania. Gdy skończą się próby, rzuca `LLMCallFailedError` z liczbą wykonanych prób,
   - `ask()` buduje wiadomości i przycina dokument, jeśli się nie mieści. Potem szacuje koszt i przy przekroczeniu budżetu rzuca `BudgetExceededError` **bez** wywołania API. Na koniec wywołuje API z retry, zapisuje rzeczywisty koszt z `usage` i zwraca co najmniej: tekst odpowiedzi, koszt, wersję promptu i informację, czy dokument został przycięty,
   - adapter prawdziwego SDK `openai` to cienka klasa z tym samym `create(...)` co `FakeLLMClient`. Zwraca obiekt `LLMResponse` i zamienia błędy SDK na wyjątki z `fake_client.py`.

7. **Skrypt `main.py`**: domyślnie działa na `FakeLLMClient` i pokazuje:
   - odpowiedzi dla 2–3 dokumentów z katalogu `data/`,
   - scenariusz `[RateLimitError, RateLimitError, odpowiedź]`,
   - przycięcie długiego dokumentu,
   - odrzucenie zapytania po przekroczeniu budżetu,
   - raport kosztów za ustaloną datę.

   Z flagą `--real` używa prawdziwego API i wymaga klucza w `.env`.


**Dodatkowe wymagania:**

- Żaden klucz API nie trafia do repozytorium ani do logów. Sprawdź to w historii `git`.
- Każdy moduł ma jedną odpowiedzialność: `client.py` nie zawiera treści promptów, a `prompt_templates.py` nic nie wie o API.
- Wyjątki mają czytelne komunikaty (nazwa brakującego parametru, liczba prób, kwota przekroczenia budżetu).
- **Krok dalej (nice to have): testy.** Dodaj katalog `tests/` z testami `pytest`, które nie łączą się z siecią, oraz osobny zestaw ewaluacyjny oznaczony markerem `@pytest.mark.eval`. Ten zestaw uruchamia się tylko przez `pytest -m eval` i jest pomijany, gdy nie ma klucza API.

:bulb: **Podpowiedź:**  
Do testów jednostkowych przydadzą się `unittest.mock` (`MagicMock`, `side_effect`, `call_args`) i `pytest-mock`. Doczytaj też, jak zarejestrować własny marker i jak wykluczyć go z domyślnego uruchomienia w `pyproject.toml`.
Zajrzyj tutaj:  
[pytest: How to mark test functions with attributes](https://docs.pytest.org/en/stable/how-to/mark.html)  
[OpenAI Evals: repozytorium i dokumentacja](https://github.com/openai/evals)


**Co powinieneś zrobić?**

- Załóż projekt (np. `uv init`) i dodaj zależności: `openai`, `python-dotenv`, `tiktoken`. Dodaj `pytest` i `pytest-mock`, jeśli piszesz testy. Wygeneruj `requirements.txt`.
- Przygotuj katalog `data/` z co najmniej trzema dokumentami: fakturą, umową i raportem. Jeden dokument ma być na tyle długi, żeby przy małym oknie kontekstu (np. 500 tokenów) trzeba go było przyciąć.
- W cenniku ustaw model testowy z cenami 2,50 USD / 1M tokenów wejściowych i 10,00 USD / 1M tokenów wyjściowych.


**Funkcjonalności, które powinieneś pokazać (w `main.py` albo w testach):**

- Koszt wywołania z `usage = {"input_tokens": 1200, "output_tokens": 300}` dla modelu testowego wynosi `0.006` USD.
- Pobranie szablonu `invoice` z rejestru bez podania wersji zwraca `v2`. Brak parametru kończy się wyjątkiem z nazwą tego parametru.
- `build_messages()` dla faktury z jednym przykładem few-shot zwraca role w kolejności `system`, `user`, `assistant`, `user`.
- Dla scenariusza `[RateLimitError, RateLimitError, odpowiedź]` z `base_delay=1`, `max_delay=30` i jitterem równym `0` API zostaje wywołane 3 razy, a `sleep` dostaje kolejno `1` i `2`. Po `AuthenticationError` jest dokładnie 1 wywołanie i ani jednego `sleep`.
- `CostTracker` z wywołaniami z dni `2025-03-10`, `2025-03-28` i `2025-04-01` pokazuje 2 wywołania w raporcie za marzec 2025 i 1 wywołanie w raporcie za kwiecień 2025.
- `ask()` przy wyczerpanym budżecie rzuca `BudgetExceededError`, a licznik wywołań atrapy (`call_count`) nie rośnie.


**Twoje rozwiązanie powinno składać się z:**

- `fake_client.py` (gotowy, możesz go rozszerzyć) i adaptera prawdziwego SDK (w tym pliku albo osobno, np. `openai_adapter.py`),
- `config.py`, `.env.example`, `.gitignore` (z wpisem `.env`),
- `prompt_templates.py`, `message_builder.py`, `tokens.py`, `costs.py`, `client.py`,
- `main.py` i katalogu `data/` z przykładowymi dokumentami,
- `pyproject.toml` i `requirements.txt`,
- opcjonalnie `tests/` z testami jednostkowymi i zestawem `eval`,
- `README.md` z instrukcją uruchomienia i krótkim opisem architektury oraz przyjętych założeń.

&nbsp;

> ⭐ ***README** to coś więcej niż opis. Poprzez nie **pokazujesz swoje mocne strony** – swoją dokładność, sposób myślenia i podejście do rozwiązywania problemów. Niech Twoje README pokaże, że masz **świetne predyspozycje do rozwoju!***
> 
> 🎁 *Zacznij od razu. Skorzystaj z **[szablonu README i wskazówek](https://github.com/devmentor-pl/readme-template)**.* 
