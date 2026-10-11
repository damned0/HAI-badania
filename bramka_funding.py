#!/usr/bin/env python3
"""BRAMKA FUNDING — gate + ranking + kontrola. Funding jako wymiar ponad ATR.

Pytanie: czy stopa fundingu (pozycjonowanie lewarowanych) dodaje cos do rankingu
ATR, ktorego uzywa doktryna. Korelacja funding% vs atr% = +0,115 (słabe), a
funding%>0,8 najmocniejszy na NISKIM ATR — czyli moze łapać cos, co ATR odrzuca.
Tu: gate (funding%>0,8) + ranking (top-K po funding% zamiast ATR) + kontrola losowa.
"""
import sys
import numpy as np, pandas as pd

HZ=24; WAZNE=24; GLEBOKOSC=2.0; K=3; PROG_ATR=0.40; KOSZT=0.0885

def wskazniki(g):
    g=g.sort_values("timestamp")
    H,L,C,V=g.high,g.low,g.close,g.volume
    atr=(H.rolling(14).max()-L.rolling(14).min())
    sr=C.rolling(20).mean(); od=C.rolling(20).std(); bbw=4*od/sr*100
    bmed=bbw.rolling(720,min_periods=240).median()
    tk=(H.rolling(9).max()+L.rolling(9).min())/2; kj=(H.rolling(26).max()+L.rolling(26).min())/2
    sa=((tk+kj)/2).shift(26); sb=((H.rolling(52).max()+L.rolling(52).min())/2).shift(26)
    kud=pd.concat([sa,sb],axis=1).min(axis=1)
    d=C.diff(); zy=d.clip(lower=0).rolling(14).mean(); stl=(-d.clip(upper=0)).rolling(14).mean()
    rsi=100-100/(1+zy/stl.replace(0,np.nan))
    vz=(V-V.rolling(168).mean())/V.rolling(168).std()
    mn24=L.rolling(24).min().shift(1)
    zm=((L<mn24)&(C>mn24)).rolling(3,min_periods=1).max().shift(1).fillna(0)>0
    poz4=(rsi<40).astype(int)+(C<kud).astype(int)+(tk<=kj).astype(int)+(vz>1.0).astype(int)
    szer=(bbw>bmed).fillna(False)
    return pd.DataFrame({"timestamp":g.timestamp.values,"close":C.values,"high":H.values,
                         "low":L.values,"atr":atr.values,"atrp":(atr/C*100).values,
                         "baz":szer&(poz4>=2),"zm":zm.values})

def main():
    D=pd.read_parquet("swiece_pelne.parquet"); D["timestamp"]=pd.to_datetime(D.timestamp)
    F=pd.read_parquet("funding.parquet"); F["timestamp"]=pd.to_datetime(F.timestamp)
    grana=D.groupby("sym")["grana"].first()
    print(f"swiece {D.sym.nunique()} monet | funding {F.symbol.nunique()} monet", flush=True)
    W=[wskazniki(g).assign(sym=s) for s,g in D.groupby("sym",sort=True)]
    W=pd.concat(W,ignore_index=True)
    ts=sorted(W.timestamp.unique())
    CE=W.pivot(index="timestamp",columns="sym",values="close").reindex(ts)
    HI=W.pivot(index="timestamp",columns="sym",values="high").reindex(ts)
    LO=W.pivot(index="timestamp",columns="sym",values="low").reindex(ts)
    AT=W.pivot(index="timestamp",columns="sym",values="atr").reindex(ts)
    AP=W.pivot(index="timestamp",columns="sym",values="atrp").reindex(ts)
    BZ=W.pivot(index="timestamp",columns="sym",values="baz").reindex(ts).fillna(False)
    ZM=W.pivot(index="timestamp",columns="sym",values="zm").reindex(ts).fillna(False)
    FU=F.pivot_table(index="timestamp",columns="symbol",values="funding_rate").reindex(ts).ffill()
    FU=FU.reindex(columns=CE.columns)
    syms=CE.columns.to_list(); nt=len(ts)
    C=CE.to_numpy(); H=HI.to_numpy(); Lm=LO.to_numpy(); At=AT.to_numpy(); Ap=AP.to_numpy()
    Bz=BZ.to_numpy(); Zm=ZM.to_numpy(); Fu=FU.to_numpy()
    is_grana=np.array([bool(grana.get(s,False)) for s in syms])
    yrs=pd.Series(ts).dt.year.to_numpy()
    rA=pd.DataFrame(Ap).rank(axis=1,pct=True).to_numpy()
    rF=pd.DataFrame(Fu).rank(axis=1,pct=True).to_numpy()   # NaN gdzie brak funding
    sel=(Bz&Zm)&(rA>=PROG_ATR)&is_grana[None,:]
    print(f"przekrój {nt:,} godzin x {len(syms)} monet", flush=True)

    def zbierz(rank_fn):
        we,ret,sc=[],[],[]
        for t in range(nt-WAZNE-HZ-1):
            cols=np.where(sel[t])[0]
            if len(cols)==0: continue
            r=rank_fn(t)
            valid=cols[np.isfinite(r[cols])]
            if len(valid)==0: continue
            order=valid[np.argsort(-r[valid])][:K]
            lim=C[t,order]-GLEBOKOSC*At[t,order]
            wa=np.isfinite(lim)&(lim>0); order,lim=order[wa],lim[wa]
            if len(order)==0: continue
            fk=np.full(len(order),-1); filled=np.zeros(len(order),bool)
            for k in range(1,WAZNE+1):
                m=~filled&(Lm[t+k,order]<=lim); fk[m]=k; filled[m]=True
            if not filled.any(): continue
            fi=t+fk[filled]; wy=fi+HZ
            oc,lc=order[filled],lim[filled]
            for i in range(len(fi)):
                we.append(fi[i]); ret.append((C[wy[i],oc[i]]/lc[i]-1)*100); sc.append(oc[i])
        return np.array(we),np.array(ret),np.array(sc)

    def rep(we,ret,etyk):
        net=ret-KOSZT
        if len(net)<30: print(f"  {etyk:<34} n={len(net)}"); return
        print(f"  {etyk:<34} n={len(net):>5} sr={net.mean():>+6.3f}% WR={(net>0).mean()*100:>5.1f}% med={np.median(net):>+6.3f}%")

    print("\n=== RANKING: ATR vs FUNDING vs ATR+funding (top-K=3) ===")
    we_a,ret_a,sc_a=zbierz(lambda t: rA[t])
    rep(we_a,ret_a,"ATR (dzisiejszy ranking)")
    we_f,ret_f,sc_f=zbierz(lambda t: rF[t])
    rep(we_f,ret_f,"funding% (zamiast ATR)")
    we_m,ret_m,sc_m=zbierz(lambda t: 0.5*rA[t]+0.5*rF[t])
    rep(we_m,ret_m,"ATR+funding (pół na pół)")

    print("\n=== GATE: funding% > 0,8 (na rankingu ATR) + kontrola losowa ===")
    fr=np.array([rF[t,c] for t,c in zip(we_a,sc_a)])
    net=ret_a-KOSZT
    m=net  # reference
    hi=np.isfinite(fr)&(fr>0.8)
    rep(we_a,ret_a,"odniesienie (wszystkie)")
    # gate na rankingu ATR
    net_hi=net[hi]; we_hi=we_a[hi]
    if len(net_hi)>=30:
        print(f"  {'funding%>0,8 (gate)':<34} n={len(net_hi):>5} sr={net_hi.mean():>+6.3f}% WR={(net_hi>0).mean()*100:>5.1f}% med={np.median(net_hi):>+6.3f}%")
    # kontrola: losowa moneta w tej samej godzinie (rynek, 24h)
    rng=np.random.default_rng(11)
    kc=rng.integers(0,len(syms),size=len(we_a))
    ec=C[we_a,kc]
    mkt=(C[np.minimum(we_a+HZ,nt-1),kc]/ec-1)*100
    print(f"  {'kontrola: losowa moneta (rynek 24h)':<34} n={len(mkt):>5} sr={mkt.mean():>+6.3f}% WR={(mkt>0).mean()*100:>5.1f}%")
    mkt_hi=mkt[hi]
    if len(mkt_hi)>=30:
        print(f"  {'kontrola losowa, te same godziny (hi)':<34} n={len(mkt_hi):>5} sr={mkt_hi.mean():>+6.3f}% WR={(mkt_hi>0).mean()*100:>5.1f}%")

    print("\n=== funding%>0,8 po latach (gate) ===")
    y=np.array([yrs[t] for t in we_a])
    for yy in sorted(set(y)):
        m3=hi&(y==yy); r=net[m3]
        if len(r)>=10:
            print(f"  {yy}: n={len(r):>4} sr={r.mean():>+6.3f}% WR={(r>0).mean()*100:>5.1f}%")

if __name__=="__main__":
    main()
