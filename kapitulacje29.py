#!/usr/bin/env python3
"""KAPITULACJE I GWALTOWNE SKOKI (29.12): jak czesto, jak dlugo, co potem. 200 najwiekszych krypto z danej chwili, z martwymi, swiece 1h 2023-01..2026-12.
Zdarzenie: zamkniecie o X od szczytu (dolka) z ostatnich 48 h, pierwsze na monecie od 7 dni. Koniec ruchu: skrajny punkt, zanim cena odda polowe calego ruchu.  python kapitulacje29.py KATALOG"""
import sys; K = sys.argv[1]; s = open("ruch412.py").read(); exec(compile(s[:s.index("ch = np.flatnonzero")].replace("<= 100", "<= 200"), "x", "exec"))
HN, LN, CN, UN = H.to_numpy(float), L.to_numpy(float), C.to_numpy(float), U.to_numpy(); N = len(ix); od = np.flatnonzero(ix >= "2023-01-01")[0]; W = []
mx, mn = H.rolling(48, min_periods=40).max().to_numpy(), L.rolling(48, min_periods=40).min().to_numpy(); ML = (UN[od:].sum() / 24 / 365)
for kier, X in ((-1, .2), (-1, .3), (-1, .5), (1, .2), (1, .3), (1, .5), (1, 1.0)):
    r = (CN / (mx if kier < 0 else mn) - 1) * kier
    for j in range(len(kol)):
        ost = -999
        for i in np.flatnonzero((r[:, j] >= X) & UN[:, j]):
            if i < od or i - ost < 168: ost = i if i - ost < 168 else ost; continue
            ost = i; a = i - 47; w0 = a + int(np.nanargmax(HN[a:i + 1, j]) if kier < 0 else np.nanargmin(LN[a:i + 1, j])); st = HN[w0, j] if kier < 0 else LN[w0, j]; p = CN[i, j]
            seg = (LN if kier < 0 else HN)[w0:i + 1, j]; e = w0 + int(np.nanargmin(seg) if kier < 0 else np.nanargmax(seg)); sk = (LN if kier < 0 else HN)[e, j]; kon = False
            for t in range(i + 1, min(i + 720, N)):
                x, y = ((LN[t, j], HN[t, j]) if kier < 0 else (HN[t, j], LN[t, j]))
                if x == x and (x < sk if kier < 0 else x > sk): sk, e = x, t
                elif y == y and abs(y - sk) >= abs(st - sk) / 2: kon = True; break
            d = dict(m=kol[j], j=j, i=i, X=X, kier=kier, rok=ix[i].year, dz=str(ix[i].date()), do_progu=i - w0, trwa=e - w0, caly=abs(sk / st - 1), po=e - i, kon=kon, polowa=t - e if kon else np.nan)
            for h in (4, 24, 72, 168, 720):
                q = CN[i + 1:i + h + 1, j]; q = q[np.isfinite(q)]; d[f"z{h}"] = q[-1] / p - 1 if i + h < N and len(q) else np.nan
            hh, ll = HN[i + 1:i + 169, j], LN[i + 1:i + 169, j]
            if len(hh) and np.isfinite(hh).any() and i + 168 < N: d["mx7"], d["mn7"] = np.nanmax(hh) / p - 1, np.nanmin(ll) / p - 1
            hh = HN[i + 1:i + 721, j]; d["powrot30"] = float(np.nanmax(hh) >= st) if kier < 0 and i + 720 < N and np.isfinite(hh).any() else np.nan; ll = LN[i + 1:i + 721, j]; d["oddal30"] = float(np.nanmin(ll) <= st * 1.02) if kier > 0 and i + 720 < N and np.isfinite(ll).any() else np.nan
            W.append(d)
D = pd.DataFrame(W); print("moneto-lat", round(ML), "monet", len(kol)); q_ = lambda x, l=(.25, .5, .75, .9): [round(float(v), 3) for v in x.quantile(list(l))]
for (kier, X), g in D.groupby(["kier", "X"]):
    wsp = g.groupby("dz").m.transform("nunique"); print(f"\n=== {'SPADEK' if kier < 0 else 'SKOK'} o {X:.0%} w 48 h: zdarzen {len(g)}, na monete rocznie {len(g) / ML:.1f}, monet {g.m.nunique()}, lata {g.groupby('rok').size().to_dict()}; w dniach gdy >=10 monet naraz {(wsp >= 10).mean():.0%}, dni takich {g[wsp >= 10].dz.nunique()}, najwiecej {g.groupby('dz').size().nlargest(4).to_dict()}")
    print(f"   do progu h {q_(g.do_progu)}, caly ruch h {q_(g.trwa)}, od zauwazenia do konca h {q_(g.po)}, caly rozmiar {q_(g.caly)}; oddanie polowy ruchu: {g.kon.mean():.0%} w 30 dni, godzin od skrajnego punktu {q_(g.polowa.dropna())}")
    print("   potem mediana/srednia/na plus:", {f"{h} h": f"{g[f'z{h}'].median():+.1%}/{g[f'z{h}'].mean():+.1%}/{(g[f'z{h}'] > 0).mean():.0%}" for h in (4, 24, 72, 168, 720)}, "| w 7 dni najwyzej/najnizej mediana", f"{g.mx7.median():+.0%}/{g.mn7.median():+.0%}", "| sr. 24 h wg lat", {int(k): f"{v:+.1%}" for k, v in g.groupby('rok').z24.mean().items()}, "| 7 dni wg lat", {int(k): f"{v:+.1%}" for k, v in g.groupby('rok').z168.mean().items()})
    print("   powrot do poziomu sprzed ruchu w 30 dni:", f"{(g.powrot30 if kier < 0 else g.oddal30).mean():.0%}", "| sam / masowo (>=10): 24 h", f"{g.z24[wsp < 10].mean():+.1%} / {g.z24[wsp >= 10].mean():+.1%}", "7 dni", f"{g.z168[wsp < 10].mean():+.1%} / {g.z168[wsp >= 10].mean():+.1%}")
print("\n=== TENDENCJA DO POWTORKI: szansa na ruch >=30% w ciagu 30 dni po poprzednim tej samej monety, wobec zwyklej")
for a_, b_, nm in ((-1, -1, "spadek po spadku"), (1, 1, "skok po skoku"), (1, -1, "spadek po skoku"), (-1, 1, "skok po spadku")):
    A, B_ = D[(D.X == .3) & (D.kier == a_)], D[(D.X == .3) & (D.kier == b_)]; bi = {m: g.i.to_numpy() for m, g in B_.groupby("m")}; f = lambda m, i: bool(((bi.get(m, np.array([])) > i) & (bi.get(m, np.array([])) <= i + 720)).any()); A = A[A.i < N - 720]; rg = np.random.default_rng(1); w, k = np.nonzero(UN[od:N - 720:24]); z = rg.choice(len(w), 20000)
    print(f"   {nm}: {np.mean([f(m, i) for m, i in zip(A.m, A.i)]):.0%} wobec zwyklych {np.mean([f(kol[k[q]], od + 24 * w[q]) for q in z]):.0%}")
g = D[(D.X == .3)].groupby(["m", "kier"]).size().unstack(fill_value=0); lat = (pd.Series(UN[od:].sum(0), kol) / 8760); g = g[lat.reindex(g.index) > 1]; print("   monety z co najmniej rokiem w setkach:", len(g), "bez zadnego spadku 30%:", int((g[-1] == 0).sum()), "| najczesciej spadaja", (g[-1] / lat).nlargest(8).round(1).to_dict(), "| najczesciej skacza", (g[1] / lat).nlargest(8).round(1).to_dict())
print("   duze monety, spadki/skoki 30% rocznie:", {m: (int(g[-1].get(m, 0)), int(g[1].get(m, 0))) for m in ("BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "LINKUSDT") if m in g.index})
sz = C.cummax().iloc[-1]; ko = C.ffill().iloc[-1]; o_ = 1 - ko / sz; print(f"\n=== KOMPLETNA KAPITULACJA: ile monet jest teraz (albo w chwili zdjecia) ponizej szczytu z danych o co najmniej 50/70/80/90/95%: {[f'{(o_ >= x).mean():.0%}' for x in (.5, .7, .8, .9, .95)]} z {len(o_)}")
czas = []
for m in kol:
    c = C[m].dropna(); p = c.cummax(); x = np.flatnonzero((c / p <= .2).to_numpy())
    if len(x): i0 = x[0]; czas.append((i0 - int(np.argmax(c.to_numpy()[:i0 + 1]))) / 24)
print("   od szczytu do -80%, dni:", q_(pd.Series(czas)), "monet", len(czas))
