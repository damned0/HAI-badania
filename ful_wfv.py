#!/usr/bin/env python3
"""FUL WFV — pomiar DOKTRYNY zgodny z METODOLOGIA_POMIAROW.md.

Umowa (11 punktow): USDT glowna miara, rynek odjety, 20 slotow + jedno zlecenie
na monete + przydzial w kolejnosci WYPELNIEN, koszt 0,0885% od wartosci pozycji,
98 i 133, okres + lata, wiersz odtwarzajacy +209 wejsc.

Odniesienie (F+S, gleb. 2.0, plaskie 25 USDT, 98 granych, od 2025-01-01,
3 zlecenia/godz, 20 slotow): ~10 720 zlecen, 209 wejsc, sr/tx +2,1..2,3%,
trafnosc 60-62%.
"""
import sys
import numpy as np, pandas as pd

HZ=24; WAZNE=24; K=3; SLOTY=20; KOSZT=0.0885
PULAP=1000.0   # pulap zaangazowania w USDT (wartosc otwartych pozycji)
SZEROKOSC=25.0   # pozycja bazowa w USDT

def wsk(g):
    g=g.sort_values("timestamp"); H,L,C,V=g.high,g.low,g.close,g.volume
    atr=(H.rolling(14).max()-L.rolling(14).min()); sr=C.rolling(20).mean(); od=C.rolling(20).std(); bbw=4*od/sr*100
    bmed=bbw.rolling(720,min_periods=240).median(); tk=(H.rolling(9).max()+L.rolling(9).min())/2; kj=(H.rolling(26).max()+L.rolling(26).min())/2
    sa=((tk+kj)/2).shift(26); sb=((H.rolling(52).max()+L.rolling(52).min())/2).shift(26); kud=pd.concat([sa,sb],axis=1).min(axis=1)
    d=C.diff(); zy=d.clip(lower=0).rolling(14).mean(); stl=(-d.clip(upper=0)).rolling(14).mean(); rsi=100-100/(1+zy/stl.replace(0,np.nan))
    vz=(V-V.rolling(168).mean())/V.rolling(168).std(); mn24=L.rolling(24).min().shift(1)
    zm=((L<mn24)&(C>mn24)).rolling(3,min_periods=1).max().shift(1).fillna(0)>0
    poz4=(rsi<40).astype(int)+(C<kud).astype(int)+(tk<=kj).astype(int)+(vz>1.0).astype(int); szer=(bbw>bmed).fillna(False)
    return pd.DataFrame({"timestamp":g.timestamp.values,"close":C.values,"low":L.values,"high":H.values,
                         "atr":atr.values,"atrp":(atr/C*100).values,"baz":szer&(poz4>=2),"zm":zm.values})

def main():
    D=pd.read_parquet("swiece_pelne.parquet"); D["timestamp"]=pd.to_datetime(D.timestamp)
    OD="2025-01-01" if len(sys.argv)<2 or sys.argv[1]!="pelny" else "2023-01-01"
    D=D[D.timestamp >= OD]
    grana=D.groupby("sym")["grana"].first()
    print(f"okres od {OD}: {D.timestamp.min():%Y-%m-%d} .. {D.timestamp.max():%Y-%m-%d}, "
          f"{D.sym.nunique()} monet", flush=True)
    W=pd.concat([wsk(g).assign(sym=s) for s,g in D.groupby("sym",sort=True)],ignore_index=True)
    ts=sorted(W.timestamp.unique())
    CE=W.pivot(index="timestamp",columns="sym",values="close").reindex(ts)
    LO=W.pivot(index="timestamp",columns="sym",values="low").reindex(ts)
    HI=W.pivot(index="timestamp",columns="sym",values="high").reindex(ts)
    AT=W.pivot(index="timestamp",columns="sym",values="atr").reindex(ts)
    AP=W.pivot(index="timestamp",columns="sym",values="atrp").reindex(ts)
    BZ=W.pivot(index="timestamp",columns="sym",values="baz").reindex(ts).fillna(False)
    ZM=W.pivot(index="timestamp",columns="sym",values="zm").reindex(ts).fillna(False)
    syms=CE.columns.to_list(); nt=len(ts)
    C=CE.to_numpy(); Lm=LO.to_numpy(); H=HI.to_numpy(); At=AT.to_numpy(); Ap=AP.to_numpy()
    Bz=BZ.to_numpy(); Zm=ZM.to_numpy()
    is_grana=np.array([bool(grana.get(s,False)) for s in syms])
    yrs=pd.Series(ts).dt.year.to_numpy()

    def symulacja(gl, mnoznik_fn, umask, tolerancja=0.0):
        """mnoznik_fn(sym_idx, fill_idx) -> mnoznik wielkosci. Zwraca (zlecen, wejsc, pnls_USDT, pnls_pct_adj)."""
        rA=pd.DataFrame(Ap).rank(axis=1,pct=True).to_numpy()
        syg=(Bz&Zm)&(rA>=0.40)&umask[None,:]   # F+S + prog ATR 0.40
        # --- indeks rynku = srednia ZWROTOW, skumulowana (NIE srednia CEN) ---
        # POPRAWKA 12.10 (audyt): bylo nanmean(C) = srednia CEN. BTC to 92,7%
        # sumy cen, wiec indeks byl w praktyce BTC, a monety wchodzace i
        # wypadajace ze zbioru powodowaly skoki. Zmierzone na 33 012 okienkach
        # 24 h: srednia CEN dawala zwrot rynku o sredniej +4,47% i odchyleniu
        # 165% (skrajne -98%..+6246%), srednia ZWROTOW +0,16% i 3,65%
        # (-26%..+23%). Korelacja miedzy nimi 0,021, sredni blad 6,10 punktu
        # procentowego na transakcje — przy przewadze ~2,1% to kasuje pomiar.
        _CU = np.where(umask[None,:], C, np.nan)
        _rr = np.nanmean(_CU[1:] / _CU[:-1] - 1.0, axis=1)
        _rr = np.nan_to_num(_rr, nan=0.0, posinf=0.0, neginf=0.0)
        idx = np.concatenate([[1.0], np.cumprod(1.0 + _rr)])
        # --- przydzial: zlecenia, potem wypełnienia, potem sloty ---
        zlecenia=[]   # (t_place, coin, limit, valid_until)
        zablok=np.zeros((nt, len(syms)), dtype=bool)   # coin zablokowany zyjącym zleceniem
        for t in range(nt-1):
            cands=np.where(syg[t] & ~zablok[t])[0]
            if len(cands)==0: continue
            order=cands[np.argsort(-Ap[t,cands])][:K]
            lim=C[t,order]-gl*At[t,order]
            wa=np.isfinite(lim)&(lim>0); order,lim=order[wa],lim[wa]
            if len(order)==0: continue
            vu=min(t+WAZNE, nt-1)
            for c_,l_ in zip(order,lim):
                zlecenia.append((t,c_,l_,vu))
                zablok[t:vu+1,c_]=True
        # --- wypełnienia (pierwsze dotknięcie po złożeniu) ---
        wyp=[]   # (fill_t, coin, limit, place_t)
        for (tp,c_,l_,vu) in zlecenia:
            f=-1
            for k in range(tp+1, vu+1):
                if Lm[k,c_]<=l_*(1-tolerancja): f=k; break
            if f>=0:
                wyp.append((f,c_,l_,tp))
        wyp.sort()   # kolejność wypełnień
        # --- sloty (20, trzymanie 24h od wypełnienia) ---
        sloty_free=[-1]*SLOTY  # godzina zwolnienia
        wart_otw=[0.0]*SLOTY   # wartosc pozycji w slocie (do pulapu)
        pnls=[]; pnls_adj=[]
        wejsc=0
        for (f,c_,l_,tp) in wyp:
            # zwolnij sloty, ktorych czas minął
            for i in range(SLOTY):
                if sloty_free[i]!=-1 and sloty_free[i]<=f:
                    sloty_free[i]=-1; wart_otw[i]=0.0
            if all(s!=-1 for s in sloty_free):
                continue   # brak slotu
            i=sloty_free.index(-1)
            wy=min(f+HZ, nt-1)
            if not (np.isfinite(C[wy,c_]) and np.isfinite(l_) and l_>0):
                continue
            mult=mnoznik_fn(c_, f, l_)
            # POPRAWKA 12.10 (audyt): pulap zaangazowania. Bylo tylko 20 slotow,
            # wiec przy mnozniku x5 wartosc otwartych pozycji dochodzila do
            # 2500 USDT bez zadnego ograniczenia. Zmierzone 12.10: ciasny pulap
            # wycina wlasnie powiekszone (najlepsze) wejscia, wiec musi byc
            # jawny i >= 20x najwieksza pozycja.
            if sum(wart_otw) + SZEROKOSC*mult > PULAP:
                continue   # brak pulapu
            wart_otw[i]=SZEROKOSC*mult
            sloty_free[i]=wy
            wejsc+=1
            ret_raw=C[wy,c_]/l_-1
            ret_mkt=idx[wy]/idx[f]-1 if idx[f]!=0 else 0.0
            # POPRAWKA 12.10 (audyt): USDT liczone bylo z ret_raw — BEZ odjecia
            # rynku i BEZ kosztu, czyli brutto. Dwie liczby w raporcie byly
            # przekrzywione w PRZECIWNE strony: USDT zawyzone, %/tx zanizone.
            netto_pct = (ret_raw - ret_mkt) * 100 - KOSZT       # % pozycji, netto
            pnls.append(SZEROKOSC * mult * netto_pct / 100.0)   # USDT, netto
            pnls_adj.append(netto_pct)                          # % pozycji ponad rynek
        return len(zlecenia), wejsc, np.array(pnls), np.array(pnls_adj)

    def raport(etyk, gl, mnoznik_fn, umask, tol=0.0):
        z,w,pnl,adj=symulacja(gl,mnoznik_fn,umask,tol)
        if len(pnl)==0:
            print(f"  {etyk}: brak"); return
        print(f"  {etyk}: zlecen {z}, wejsc {w}, PnL {pnl.sum():+.1f} USDT, "
              f"sr/tx {np.mean(adj):+.2f}% pozycji, trafnosc {(adj>0).mean()*100:.0f}%")

    def plaski(c,f,l): return 1.0
    def sizing(c,f,l):
        m=1.0
        if C[f,c]>l: m=3.0
        a=At[f,c]
        if np.isfinite(a) and a>0 and (l-Lm[f,c])/a>0.5 and C[f,c]>l: m=5.0
        return m

    u98=np.array([bool(grana.get(s,False)) for s in syms])
    u133=np.ones(len(syms),bool)

    print("\n=== ODTWORZENIE ODNIESIENIA (F+S, gleb 2.0, plasko, 98, 20 slotow) ===", flush=True)
    raport("98 granych [touch]", 2.0, plaski, u98, 0.0)
    raport("98 granych [cross -15%]", 2.0, plaski, u98, 0.0005)
    raport("133 [cross]", 2.0, plaski, u133, 0.0005)

    print("\n=== SIZING (gleb 1.5) — plasko vs mnozniki ===", flush=True)
    raport("98, gleb1.5, plasko [touch]", 1.5, plaski, u98, 0.0)
    raport("98, gleb1.5, plasko [cross]", 1.5, plaski, u98, 0.0005)
    raport("98, gleb1.5, mnozniki [touch]", 1.5, sizing, u98, 0.0)
    raport("98, gleb1.5, mnozniki [cross]", 1.5, sizing, u98, 0.0005)
    raport("133, gleb1.5, mnozniki [cross]", 1.5, sizing, u133, 0.0005)

if __name__=="__main__":
    main()
