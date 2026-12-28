#!/usr/bin/env python3
"""WYJSCIA DEV OD NOWA (2026-12-28) na poprawionym tescie. Baza = ZBR dzis (DEV 0,55, cel 30%, 60 h, przerwa, BEZ dokupienia).
czas; cel x czas; kroczacy stop (szczyt liczony od wypelnienia); przegrani wychodza wczesniej; wygrani trzymani dluzej. Wybor 2023-24, ocena 2025-26."""
exec(open("zbr_wsp28.py").read())
W_ = [("BAZA cel30 60h", {})]
for tp in (0, 0.30):
    for H in (12, 24, 36, 48, 60, 72, 96, 120, 168):
        if (tp, H) != (0.30, 60): W_.append((f"cel{tp*100:.0f} {H}h", dict(TP=tp, H=H)))
W_ += [(f"cel{tp*100:.0f} {H}h", dict(TP=tp, H=H)) for tp in (0.15, 0.20, 0.40, 0.50) for H in (60, 96)]
W_ += [(f"krocz +{a*100:.0f} stop{t*100:.0f} {H}h", dict(TP=0, H=H, AKT=a, TRL=t)) for H in (60, 120) for a in (0.10, 0.20, 0.30) for t in (0.08, 0.15, 0.25)]
W_ += [(f"przegrani({p*100:+.0f}%) wychodza po {t}h, reszta {H}h", dict(H=H, T1=t, P1=p)) for t, H in ((12, 60), (24, 60), (36, 60), (60, 96), (60, 120)) for p in (-0.10, 0.0, 0.10)]
R = []; PP = {}
for w, kw in W_:
    PP[w] = gen(**kw); d = bieg2(w, PP[w], pelny=False); d["sr_r1"] = round(PP[w].r1.mean(), 2); R.append(d); print(f"  {w}: {d['rocznie']} / {d['spadek']} ({time.time()-T28:.0f}s)", flush=True)
B0_ = W_[0][0]; print("\n=== WSZYSTKIE, wg 2023-24 ==="); D = tab28(sorted(R, key=lambda d: -d["ucz"]), B0_)
top = [w for w in D.wariant if w != B0_][:5] + [w for w in D.assign(o=D.rocznie / D.spadek.abs()).sort_values("o", ascending=False).wariant if w != B0_][:3]
print("\n=== ODPORNOSC: baza, 5 najlepszych na 2023-24, 3 najlepsze zysk/spadek ==="); tab28([bieg2(w, PP[w]) for w in dict.fromkeys([B0_] + top)], B0_)
print(f"korelacja rang wariantow 2023-24 vs 2025-26: {D.ucz.corr(D.spr, method='spearman'):.2f}; czas {time.time()-T28:.0f}s")
