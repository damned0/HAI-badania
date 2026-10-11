#!/usr/bin/env python3
"""GŁĘBOKOŚĆ POTWIERDZENIA ODBICIA — 1/2/3 świece nad limitem.

close>limit (1 świeca) daje +212% sizingu. Czy 2-3 świece nad limitem (odbicie
TRWA) dają mocniej? Sizing x3 na każdym poziomie potwierdzenia, + kontrola.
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
    is_grana=np.array([bool(grana.get(s,False)) for s in syms])
    rA=pd.DataFrame(Ap).rank(axis=1,pct=True).to_numpy(); sel=(Bz&Zm)&(rA>=PROG_ATR)&is_grana[None,:]
    we,ret,sc,r1,r2,r3=[],[],[],[],[],[]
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
            j=fi[i]; c=oc[i]
            we.append(j); ret.append((C[wy[i],c]/lc[i]-1)*100-KOSZT); sc.append(c)
            cj=C[j,c]
            r1.append(cj>lc[i])
            r2.append(cj>lc[i] and (j+1<nt and C[j+1,c]>lc[i]))
            r3.append(cj>lc[i] and (j+2<nt and C[j+1,c]>lc[i] and C[j+2,c]>lc[i]))
    we=np.array(we); ret=np.array(ret); sc=np.array(sc); r1=np.array(r1); r2=np.array(r2); r3=np.array(r3)
    mf=np.isfinite(ret); we,ret,sc,r1,r2,r3=we[mf],ret[mf],sc[mf],r1[mf],r2[mf],r3[mf]
    print(f"wypełnień {len(we)} | close>limit {r1.sum()} | 2 świece {r2.sum()} | 3 świece {r3.sum()}", flush=True)

    def suma(w): return float(np.sum(ret*w))
    def dd(w):
        eq=np.cumsum(ret*w); return float((eq-np.maximum.accumulate(eq)).min())

    print("\n=== SIZING x3 wg głębokości potwierdzenia ===")
    print(f"  {'wariant':<40} {'n(x3)':>7} {'suma%':>9} {'maxDD%':>9} {'zysk/DD':>8}")
    w=np.ones(len(we)); print(f"  {'baseline (1x)':<40} {0:>7} {suma(w):>+9.1f} {dd(w):>+9.1f} {suma(w)/abs(dd(w)):>+8.1f}")
    for mask,etyk in ((r1,"close>limit (1 świeca)"),(r2,"2 świece nad limitem"),(r3,"3 świece nad limitem")):
        w=np.where(mask,3.0,1.0)
        print(f"  {'x3: '+etyk:<40} {int(mask.sum()):>7} {suma(w):>+9.1f} {dd(w):>+9.1f} {suma(w)/abs(dd(w)):>+8.1f}")

    print("\n=== kontrola losowa (x3 na tej samej liczbie) ===")
    rng=np.random.default_rng(7)
    for mask,etyk in ((r1,"close>limit"),(r2,"2 świece"),(r3,"3 świece")):
        n=int(mask.sum()); los=[]
        for _ in range(200):
            pick=rng.choice(len(we),size=n,replace=False)
            w=np.ones(len(we)); w[pick]=3.0; los.append(suma(w))
        los=np.array(los)
        w=np.where(mask,3.0,1.0)
        print(f"  {etyk}: prawdziwe {suma(w):>+8.1f} | losowa {los.mean():>+8.1f} [{np.percentile(los,5):+.0f}..{np.percentile(los,95):+.0f}] | bije {(suma(w)>los).mean()*100:.0f}%")

if __name__=="__main__":
    main()
