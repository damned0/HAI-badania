#!/usr/bin/env python3
"""WYJSCIE TRAILING CIASNY (2026-12-26, "A jakby z trailing zrobic te zlecenia?"): zamiast sztywnego celu +30% — po dojsciu do +AKT
od 1. nogi stop TRL ponizej szczytu (ciasno: 3-10%), max H h. Szersze (15-35%) policzone w zbr_wyjscie (gorsze od bazy).
Na swiecach 1h: stop liczony od szczytu do POPRZEDNIEJ swiecy, wyjscie po min(stop, otwarcie) — przy ciasnym stopie i duzych
swiecach to przyblizenie (w srodku godziny cena moze najpierw wzrosnac, potem spasc)."""
import os, time
s1 = open("zbr_wyjscie.py").read()
exec(s1.split("R = []; T0 = None")[0].split("import os, time\n", 1)[1])
T80 = time.time(); R = []
W = [("BAZA 60 h", {}), ("TP +30% (wdrozone)", dict(TP=0.30))] + \
    [(f"trailing: od +{int(a*100)}% stop {int(t*100)}% od szczytu, max {H} h", dict(H=H, AKT=a, TRL=t))
     for H in (60, 96) for a in (0.20, 0.30) for t in (0.03, 0.05, 0.08, 0.10)] + \
    [(f"TP +30% albo trailing od +20% stop 10%, max 60 h", dict(TP=0.30, AKT=0.20, TRL=0.10))]
for w, kw in W:
    d, P = wariant(w, **kw)
    if w.startswith(("BAZA", "TP +30% (")) or "od +30% stop 5%, max 60" in w or "od +30% stop 8%, max 60" in w: d.update(odp(w))
    R.append(d); print(f"  {w}: {d['rocznie']}%/r spadek {d['spadek']} ({time.time()-T80:.0f}s)", flush=True)
D_ = pd.DataFrame(R)
print(D_[[c_ for c_ in ["wariant", "rocznie", "spadek", "WR", "PF", "DEV_r1_sr", "r2023", "r2024", "r2025", "r2026", "ucz", "spr", "los_p5", "los_med"] if c_ in D_]].to_string(index=False))
print(f"czas {time.time()-T80:.0f}s")
