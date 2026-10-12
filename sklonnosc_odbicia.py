#!/usr/bin/env python3
"""PER-COIN SKŁONNOŚĆ DO ODBICIA — test POZA PRÓBĄ.

Skłonność monety = średni zwrot jej wypełnień, liczony TYLKO na okresie treningu.
Ranking monet po tej skłonności testowany na drugim okresie (i odwrotnie).
Jeśli top 20% "odbijających" nadal bije dół poza próbą — to realny sygnał.
Głębokość 1.5, F+S, 98 granych.
"""
import numpy as np, pandas as pd

HZ=24; WAZNE=24; GLEBOKOSC=1.5; K=3; PROG_ATR=0.40; KOSZT=0.0885

def wsk(g):
    g=g.sort_values("timestamp"); H,L,C,V=g.high,g.low,g.close,g.volume
    atr=(H.rolling(14).max()-L.rolling(14).min()); sr=C.rolling(20).mean(); od=C.rolling(20).std(); bbw=4*od/sr*100
    bmed=bbw.rolling(720,min_periods=240).median(); tk=(H.rolling(9).max()+L.rolling(9).min())/2; kj=(H.rolling(26).max()+L.rolling(26).min())/2
    sa=((tk+kj)/2).shift(26); sb=((H.rolling(52).max()+L.rolling(52).min())/2).shift(26); kud=pd.concat([sa,sb],axis=1).min(axis=1)
    d=C.diff(); zy=d.clip(lower=0).rolling(14).mean(); stl=(-d.clip(upper=0)).rolling(14).mean(); rsi=100-100/(1+zy/stl.replace(0,np.nan))
    vz=(V-V.rolling(168).mean())/V.rolling(168).std(); mn24=L.rolling(24).min().shift(1)
    zm=((L<mn24)&(C>mn24)).rolling(3,min_periods=1).max().shift(1).fillna(0)>0
    poz4=(rsi<40).astype(int)+(C<kud).astype(int)+(tk<=kj).astype(int)+(vz>1.0).astype(int); szer=(bbw>bmed).fillna(False)
    return pd.DataFrame({"timestamp":g.timestamp.values,"close":C.values,"low":L.values,"atr":atr.values,"atrp":(atr/C*100).values,"baz":szer&(poz4>=2),"zm":zm.values})

def main():
    D=pd.read_parquet("swiece_pelne.parquet"); D["timestamp"]=pd.to_datetime(D.timestamp)
    grana=D.groupby("sym")["grana"].first()
    W=pd.concat([wsk(g).assign(sym=s) for s,g in D.groupby("sym",sort=True)],ignore_index=True)
    ts=sorted(W.timestamp.unique())
    CE=W.pivot(index="timestamp",columns="sym",values="close").reindex(ts); LO=W.pivot(index="timestamp",columns="sym",values="low").reindex(ts)
    AT=W.pivot(index="timestamp",columns="sym",values="atr").reindex(ts); AP=W.pivot(index="timestamp",columns="sym",values="atrp").reindex(ts)
    BZ=W.pivot(index="timestamp",columns="sym",values="baz").reindex(ts).fillna(False); ZM=W.pivot(index="timestamp",columns="sym",values="zm").reindex(ts).fillna(False)
    syms=CE.columns.to_list(); nt=len(ts)
    C=CE.to_numpy(); Lm=LO.to_numpy(); At=AT.to_numpy(); Ap=AP.to_numpy(); Bz=BZ.to_numpy(); Zm=ZM.to_numpy()
    is_grana=np.array([bool(grana.get(s,False)) for s in syms]); yrs=pd.Series(ts).dt.year.to_numpy()
    rA=pd.DataFrame(Ap).rank(axis=1,pct=True).to_numpy(); sel=(Bz&Zm)&(rA>=PROG_ATR)&is_grana[None,:]
    we,ret,sym,yr=[],[],[],[]
    for t in range(nt-WAZNE-HZ-1):
        cols=np.where(sel[t])[0]
        if len(cols)==0: continue
        order=cols[np.argsort(-Ap[t,cols])][:K]; lim=C[t,order]-GLEBOKOSC*At[t,order]
        wa=np.isfinite(lim)&(lim>0); order,lim=order[wa],lim[wa]
        if len(order)==0: continue
        fk=np.full(len(order),-1); filled=np.zeros(len(order),bool)
        for k in range(1,WAZNE+1):
            m=~filled&(Lm[t+k,order]<=lim); fk[m]=k; filled[m]=True
        if not filled.any(): continue
        fi=t+fk[filled]; wy=fi+HZ; oc,lc=order[filled],lim[filled]
        for i in range(len(fi)):
            we.append(fi[i]); ret.append((C[wy[i],oc[i]]/lc[i]-1)*100-KOSZT)
            sym.append(syms[oc[i]]); yr.append(yrs[t])
    we=np.array(we); ret=np.array(ret); sym=np.array(sym); yr=np.array(yr)
    mf=np.isfinite(ret); ret,sym,yr=ret[mf],sym[mf],yr[mf]
    print(f"wypełnień {len(ret)} | monet {len(set(sym))}", flush=True)

    def przebieg(train_years, etyk):
        tr = np.isin(yr, train_years)
        te = ~tr
        # skłonność per moneta na treningu
        df = pd.DataFrame({"sym": sym[tr], "ret": ret[tr]})
        g = df.groupby("sym").ret.agg(["mean", "count"])
        g = g[g["count"] >= 5]   # minimalna próbka treningowa
        skl = {s: g.loc[s, "mean"] for s in g.index}
        test_sym = sym[te]
        test_skl = np.array([skl.get(s, np.nan) for s in test_sym])
        ok = np.isfinite(test_skl)
        q = pd.Series(test_skl[ok]).quantile([0.5, 0.8]).values
        top = ok & (test_skl >= q[1])
        bot = ok & (test_skl <= q[0])
        print(f"\n=== {etyk} (skłonność z treningu, test na drugim okresie) ===")
        print(f"  monety w treningu: {len(g)} | test n={int(ok.sum())}")
        r_t = ret[te][top]; r_b = ret[te][bot]
        if len(r_t) >= 20 and len(r_b) >= 20:
            print(f"  top 20% odbijających: n={len(r_t):>5} sr={r_t.mean():>+6.3f}% WR={(r_t>0).mean()*100:>5.1f}%")
            print(f"  dolne 50%:           n={len(r_b):>5} sr={r_b.mean():>+6.3f}% WR={(r_b>0).mean()*100:>5.1f}%")
            print(f"  ROZPIĘTOŚĆ: {r_t.mean()-r_b.mean():>+6.3f}%")

    przebieg((2023, 2024), "tren 2023-24 -> test 2025-26")
    przebieg((2025, 2026), "tren 2025-26 -> test 2023-24")

if __name__=="__main__":
    main()
