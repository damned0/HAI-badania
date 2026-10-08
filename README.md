# HAI-badania

Repozytorium **tylko na przeliczenia**. Nie ma tu kodu handlowego, konfiguracji
instancji ani sekretow — wejsciem jest jeden plik swiec, wyjsciem tabela.

Powstalo 2026-10-08, bo glowne repo ma w historii plik 521 MB
(`dataset_snpr.parquet`), a GitHub odrzuca pliki powyzej 100 MB. Zamiast
przepisywac historie, ciezkie pomiary chodza tutaj.

## Co tu jest

| plik | co robi |
|---|---|
| `tail_gap.py` | czy prawy ogon nadwyzek ma PRZEWIDYWALNA strukture ponad kontrole |
| `swiece98.parquet` | 98 monet, godzinowe swiece od 2023-01-01, 2,44 mln wierszy, 35 MB |

## Dlaczego ten test, a nie model

Dwa pomysly odpadly PRZED napisaniem trenera:

* **Oracle Gap** — wyrocznia na SZUMIE (+18,2%) bila prawdziwa (+17,0%).
  Maksimum z 98 losowan jest duze niezaleznie od przewidywalnosci, wiec ten test
  pokazywalby ogromny "headroom", ktory jest artefaktem ekstremum.
* **Model rankingowy (LambdaRank)** — korelacja rangowa rangi ATR z nadwyzka to
  **-0,056** przy DODATNIM pieniadzu (decyl 10 daje +0,450% na 24 h, a jego
  MEDIANA jest najgorsza z wszystkich decyli). Ranking optymalizuje kolejnosc,
  czyli dokladnie te ujemna statystyke.

Zostalo jedno pytanie: czy czestosc ekstremalnie dodatnich nadwyzek da sie
podniesc ponad kontrole **w tej samej godzinie**.

## Dwie kontrole, bo jedna nie wystarcza

1. losowa moneta w TEJ SAMEJ godzinie — usuwa efekt godziny,
2. tasowanie selektora w godzinie z zachowaniem LICZBY wybranych — zachowuje
   czestosc ogona tej godziny i zrywa zwiazek moneta-selektor.

Bez drugiej selektor, ktory trafia tylko w zmienne GODZINY, a nie w monety,
wygladalby jak przewaga: w godzinie krachu wiele monet wpada w ogon naraz.
