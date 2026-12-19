# FORMA do wersji 1.0

Budżet 0 zł. Bez nowych kont i instalacji lokalnych. Wyłącznie symulacja.

- 0.9 — pamięć długoterminowa i rejestrowanie decyzji.
- 0.9.1 — dane historyczne i testy chronologiczne bez informacji z przyszłości.
- 0.9.2 — Elo, Dixon-Coles i kalibracja prawdopodobieństw.
- 0.9.3 — analiza LIVE z uwzględnieniem kompletności i wieku danych.
- 0.9.4 — analiza błędów i automatyczne trenowanie kandydatów.
- 1.0 — łączenie modeli, walidacja przed zmianą wersji i panel inteligencji.

## Dziennik 0.9

Publiczne pliki memory/RRRR-MM-DD.jsonl zawierają zmiany decyzji według czasu polskiego. Identyczny stan z nowym czasem kursu nie tworzy kolejnego wpisu. Stawka AKO jest wspólna dla wszystkich pozycji. Saldo licz wyłącznie z najnowszego stanu każdego kuponu.

Pliki facts-RRRR-MM-DD.jsonl grupują prognozy i kupony według daty pierwotnego zapisu. Zmiany wyniku dopisujemy z tym samym key. Pole at na zewnątrz oznacza czas archiwizacji. Przy migracji starsze fakty mogą już zawierać wynik. Nie używaj ich jako danych wejściowych prognozy. Dane modelowe, porównawcze i potwierdzone kursy rynkowe oceniaj oddzielnie.
