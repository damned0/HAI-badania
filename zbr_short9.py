#!/usr/bin/env python3
"""ZBR — SHORT: POLACZENIE (2026-12-22). Mniejszy short z przesunieciem do DEV (SHR 15/DEV 40, SHR 20/DEV 35) x wyjscie
'zero po 8%' (stop na +0,3% po zysku 8%) vs obecne. Odpornosc 100 losowan."""
src = open("zbr_short8.py").read()
exec(src.split('\nprint("\\n=== 1) WARTOSC SHORTA ===", flush=True)')[0])
exec("_WYJ0 = wyjscie\nBE, TR, STG = None, None, None\n" + "def wyjscie" + src.split("\ndef wyjscie")[1].split("\nkontrola = shr()")[0])
OBEC = shr(); BE = 8; ZERO8 = shr(); BE = None
R = []
for sh, dv in ((0.30, 0.0), (0.20, 0.10), (0.15, 0.15)):
    u = dict(UB); u["SHR"] = sh; u["DEV"] = UB["DEV"] + dv
    for nm, P in (("obecne", OBEC), ("zero po 8%", ZERO8)):
        TX["NOWY"] = P; R.append(wiersz(f"SHR {sh:.0%} DEV {u['DEV']:.0%} | wyjscia {nm}", u, los=100))
        print(f"  {R[-1]['wariant']}: {R[-1]['rocznie']}% / {R[-1]['spadek']}%", flush=True)
print(pd.DataFrame(R).drop(columns=["sh_tx", "sh_WR", "sh_sr", "sh_najg"]).to_string(index=False))
