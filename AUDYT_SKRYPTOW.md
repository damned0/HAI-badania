# Audyt skryptow pomiarowych — 12.10.2026

30 skryptow przepuszczonych przez 11 punktow `METODOLOGIA_POMIAROW.md`.
Podzial na dwie klasy, bo nie kazdy skrypt potrzebuje wszystkiego:

- **A — werdykt o PIENIADZU** (porownuje warianty po sumie albo sredniej zwrotu).
  Tu brak odjecia rynku, blokady monety, slotow albo pulapu **falszuje wniosek**.
- **B — pomiar WLASCIWOSCI** (czestosc, trafnosc, zaleznosc). Slotow nie
  potrzebuje; odjecie rynku i owszem, jesli porownuje zwroty.

---

## A. Skrypty wydajace werdykt o pieniadzu

| skrypt | stan | co nie tak |
| --- | --- | --- |
| `ful_wfv.py` | **POPRAWIONY 12.10** | indeks rynku byl srednia CEN; USDT bez rynku i bez kosztu; brak pulapu |
| `wfv_doktryny.py` | czysty | — |
| `kapital_doktryny.py` | czysty | — |
| `cykl_zlecenia.py` | czysty | — |
| `bramki_na_dev.py` | czysty | — |
| `ranking_wypelnienia.py` | czysty | — |
| `porownanie_dev_kandydat.py` | czysty | — |
| `doktryna_wfv.py` | **NIE UZYWAC** | brak blokady monety i slotow; "okna 45d" to okna 45-GODZINNE (`t // 45`) |
| `doktryna_wfv_kap.py` | **NIE UZYWAC** | to samo co wyzej |
| `bramka_funding.py` | wadliwy | rynek nieodjety, brak blokady monety i slotow |
| `glebokosc_sizing.py` | wadliwy | rynek nieodjety, brak blokady monety i slotow |
| `podnies_wr.py` | wadliwy | rynek nieodjety, brak blokady monety i slotow |
| `wyjscie_limit.py` | wadliwy | rynek nieodjety, brak blokady monety i slotow |
| `cel_kontrole.py` | wadliwy | brak blokady monety i slotow |
| `stopy_reaktywne.py` | wadliwy | brak blokady monety i slotow |
| `momentum_kontrole.py` | wadliwy | brak blokady monety i slotow; warunek "limit nie wszedl" patrzy 24 h w przod |
| `poslizg.py` | wadliwy | cofka z t+1 przy wejsciu po cenie z t; warunek "limit nie wszedl"; brak blokady i slotow |
| `kandydat_pelna.py` | wady ZNANE | oba przecieki kandydata — opisane, kandydat ZAMKNIETY 09.10 |
| `kandydat_bez_przecieku.py` | wady ZNANE | liczy je SWIADOMIE, zeby zmierzyc ich udzial |

## B. Skrypty mierzace wlasciwosc

Bez zastrzezen: `ogon_pnl.py`, `ranker_test.py`, `short_lustro.py`.

Rynek nieodjety — do przejrzenia, jesli porownuja zwroty, nie same czestosci:
`mlotek_sizing.py`, `sizing_recovery.py`, `sizing_cvd.py`, `ogon_model.py`,
`potwierdzenie_gleb.py`, `sklonnosc_odbicia.py`, `tail_gap.py`, `skala_kapital.py`.

---

## Poprawka w `ful_wfv.py` — co bylo nie tak i ile to robilo

### 1. Indeks rynku byl SREDNIA CEN, nie srednia zwrotow

```python
idx = np.nanmean(np.where(umask[None,:], C, np.nan), axis=1)   # BYLO
ret_mkt = idx[wy] / idx[f] - 1
```

BTC to **92,7% sumy cen** wszystkich monet, trzy najdrozsze to 96,9%. Czyli
indeks byl w praktyce cena BTC — a monety wchodzace i wypadajace ze zbioru
powodowaly skoki. Zmierzone na 33 012 okienkach 24 h:

| indeks | srednia | odchylenie | skrajne |
| --- | --- | --- | --- |
| srednia CEN (bylo) | +4,4741% | 165,5 | −98,4% .. +6245,8% |
| srednia ZWROTOW (jest) | +0,1601% | 3,65 | −26,3% .. +23,3% |

Korelacja miedzy nimi **0,021**. Sredni blad **6,10 punktu procentowego na
transakcje** — przy przewadze doktryny ~2,1% na transakcje to kasuje pomiar.

### 2. Liczba w USDT byla BRUTTO

```python
pnls.append(SZEROKOSC*mult*ret_raw*100/100.0)   # BYLO: bez rynku I bez kosztu
```

Dwie liczby w raporcie byly przekrzywione w **przeciwne** strony: USDT
zawyzone (brutto), a `sr/tx` zanizone (odejmowalo szum ze srednia +4,47%).
Dlatego nie dawaly sie ze soba pogodzic.

### 3. Brak pulapu zaangazowania

Bylo tylko 20 slotow. Przy mnozniku x5 wartosc otwartych pozycji dochodzila do
2500 USDT bez ograniczenia. Zmierzone 12.10: ciasny pulap wycina wlasnie
powiekszone, czyli najlepsze wejscia — wiec pulap musi byc jawny i >= 20x
najwieksza pozycja. Dodany `PULAP=1000.0` z przydzialem w kolejnosci wypelnien.

### Po poprawce — dwa niezalezne skrypty sie zgadzaja

| | zlecen | wejsc | USDT | sr/tx | trafnosc |
| --- | --- | --- | --- | --- | --- |
| `wfv_doktryny.py` | 10 720 | **209** | +120,9 | +2,314% | 61,7% |
| `ful_wfv.py` po poprawce | 10 528 | **209** | +123,0 | +2,35% | 62% |

Odniesienie z metodologii: 209 wejsc, +2,1..2,3% na transakcje, trafnosc 60-62%.
Oba odtwarzaja. Roznica w liczbie zlecen (10 528 wobec 10 720) bierze sie z
innego traktowania brzegu danych i rozgrzewki wskaznikow.

---

## Co z tego wynika

1. **Wyniki z `doktryna_wfv.py` i `doktryna_wfv_kap.py` sa niewazne.** Jesli
   jakikolwiek wniosek w raportach na nich stoi, trzeba go przeliczyc.
2. **Siedem skryptow z klasy A ma wady** i ich liczby sa zawyzone. Przed
   uzyciem ktoregokolwiek — poprawic albo przeliczyc poprawnym.
3. **Czystych jest szesc** i na nich mozna sie oprzec: `wfv_doktryny`,
   `kapital_doktryny`, `cykl_zlecenia`, `bramki_na_dev`, `ranking_wypelnienia`,
   `porownanie_dev_kandydat` — plus `ful_wfv` po dzisiejszej poprawce.
4. **Kazdy nowy skrypt zaczyna sie wierszem odtwarzajacym 209 wejsc.** Dwa
   razy w tym tygodniu ten wiersz zlapal blad, ktorego inaczej bym nie zobaczyl.
