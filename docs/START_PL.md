# Uruchomienie na Windowsie

1. Rozpakuj ZIP.
2. W VS Code otwórz folder financial-procedures-assistant zawierający README.md oraz katalog assistant. Nie otwieraj podfolderu .github.
3. Otwórz Terminal → New Terminal.
4. Wpisz:

```powershell
py -m assistant serve --demo
```

5. Otwórz http://127.0.0.1:8001 i zostaw terminal uruchomiony.

Możesz też dwukrotnie kliknąć start_windows.bat. Ten plik sam przechodzi do właściwego folderu. Ctrl+C zatrzymuje aplikację.

## Pierwsze próby
Kliknij Missing SSI, następnie Find evidence. Zobaczysz fragmenty procedur oraz numery linii. W bezpłatnym trybie program wyszukuje źródła, ale nie generuje interpretacji. Procedury są fikcyjne i napisane po angielsku. Najlepsze wyniki uzyskasz pytaniami po angielsku; kilka polskich terminów ma prostą mapę odpowiedników.

Przycisk Shift handover wstawia kolejne przykładowe pytanie. Możesz dodać własny tekst .md lub .txt przez Add document i pobrać wynik przez Download report. PDF nie jest obsługiwany w tej wersji.

## Tryb z modelem
Jest opcjonalny i wymaga oddzielnego rozliczenia API. Nie wpisuj klucza do kodu ani do rozmowy. W terminalu ustaw OPENAI_API_KEY i OPENAI_MODEL zgodnie z README. W interfejsie wybierz LLM draft i zaznacz zgodę na wysłanie pytania oraz znalezionych fragmentów do OpenAI. Nie używaj poufnych procedur pracodawcy.

## Testy

```powershell
py -m unittest discover -s tests -v
py -m assistant evaluate
```

## GitHub
Repozytorium: financial-procedures-assistant. Prześlij zawartość folderu, a nie sam ZIP. Nie dodawaj pliku procedures.db, kluczy API ani prywatnych dokumentów. Domyślne .gitignore pomaga przy używaniu Gita; przy ręcznym przesyłaniu plików sprawdź je samodzielnie.

## Co studiować
1. retrieval.py: dzielenie tekstu, tokenizacja i ranking.
2. store.py: SQL, hashowanie i historia pytań.
3. engine.py: oddzielenie wyszukiwania od generowania oraz walidacja cytatów.
4. tests/test_assistant.py: poprawne i błędne przypadki.

Twój następny wkład: dodaj nową fikcyjną procedurę, pięć pytań testowych i sprawdź, kiedy wyszukiwarka się myli. Opisz wyniki uczciwie w dokumentacji.
