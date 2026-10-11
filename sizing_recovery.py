#!/usr/bin/env python3
"""SIZING: 'close > limit' (odbicie potwierdzone ceną) vs cvd_z6, i czy się składają.

Trzy sygnały jakości wypełnienia na świecy wypełnienia:
  cvd_z6 > 0   = kupujący agresywni (przepływ)
  close > limit = dip odbił nad poziom wejścia (cena)
Test: sizing x3 na każdym, suma obu, i kontrola losowa. Głębokość 1.5 (produkcja).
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
    D=pd.read_parquet("/tmp/opencode/swiece_pelne.parquet"); D["timestamp"]=pd.to_datetime(D.timestamp)
    F=pd.read_parquet("/tmp/opencode/cvd.parquet"); F["timestamp"]=pd.to_datetime(F.timestamp)
    grana=D.groupby("sym")["grana"].first()
    W=pd.concat([wsk(g).assign(sym=s) for s,g in D.groupby("sym",sort=True)],ignore_index=True)
    ts=sorted(W.timestamp.unique())
    CE=W.pivot(index="timestamp",columns="sym",values="close").reindex(ts); LO=W.pivot(index="timestamp",columns="sym",values="low").reindex(ts)
    AT=W.pivot(index="timestamp",columns="sym",values="atr").reindex(ts); AP=W.pivot(index="timestamp",columns="sym",values="atrp").reindex(ts)
    BZ=W.pivot(index="timestamp",columns="sym",values="baz").reindex(ts).fillna(False); ZM=W.pivot(index="timestamp",columns="sym",values="zm").reindex(ts).fillna(False)
    CV=F.pivot_table(index="timestamp",columns="symbol",values="cvd_z6").reindex(ts).ffill().reindex(columns=CE.columns)
    syms=CE.columns.to_list(); nt=len(ts)
    C=CE.to_numpy(); Lm=LO.to_numpy(); At=AT.to_numpy(); Ap=AP.to_numpy(); Bz=BZ.to_numpy(); Zm=ZM.to_numpy(); C6=CV.to_numpy()
    is_grana=np.array([bool(grana.get(s,False)) for s in syms]); yrs=pd.Series(ts).dt.year.to_numpy()
    rA=pd.DataFrame(Ap).rank(axis=1,pct=True).to_numpy(); sel=(Bz&Zm)&(rA>=PROG_ATR)&is_grana[None,:]
    we,ret,c6,rec=[],[],[],[]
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
            c6.append(C6[fi[i],oc[i]]); rec.append(1.0 if C[fi[i],oc[i]]>lc[i] else 0.0)
    we=np.array(we); ret=np.array(ret); c6=np.array(c6); rec=np.array(rec)
    mf=np.isfinite(ret)
    we,ret,c6,rec=we[mf],ret[mf],c6[mf],rec[mf]
    ok6=np.isfinite(c6); hi6=ok6&(c6>0); hirec=rec>0.5
    print(f"wypełnień {len(we)} | cvd>0 {hi6.sum()} | close>limit {hirec.sum()}", flush=True)
    print(f"  korelacja (cvd>0 vs close>limit): oba w {int((hi6&hirec).sum())} przypadkach")

    def suma(w): return float(np.sum(ret*w))
    def dd(w):
        eq=np.cumsum(ret*w); return float((eq-np.maximum.accumulate(eq)).min())

    print("\n=== SIZING x3 (głębokość 1.5) ===")
    print(f"  {'wariant':<40} {'suma%':>9} {'maxDD%':>9}")
    w1=np.ones(len(we)); print(f"  {'baseline (1x)':<40} {suma(w1):>+9.1f} {dd(w1):>+9.1f}")
    w=np.where(hi6,3.0,1.0); print(f"  {'cvd_z6>0 x3':<40} {suma(w):>+9.1f} {dd(w):>+9.1f}")
    w=np.where(hirec,3.0,1.0); print(f"  {'close>limit x3':<40} {suma(w):>+9.1f} {dd(w):>+9.1f}")
    w=np.where(hi6&hirec,3.0,1.0); print(f"  {'cvd>0 AND close>limit x3':<40} {suma(w):>+9.1f} {dd(w):>+9.1f}")
    w=np.where(hi6|hirec,3.0,1.0); print(f"  {'cvd>0 OR close>limit x3':<40} {suma(w):>+9.1f} {dd(w):>+9.1f}")
    # close>limit jako samo (bez cvd) — to jest czysto cenowe, działa też bez cvd
    w=np.where(hirec,3.0,1.0); print(f"  {'close>limit x3 (tylko cena)':<40} {suma(w):>+9.1f} {dd(w):>+9.1f}")

    print("\n=== KONTROLA (losowa waga x3 na tylu samo wypełnieniach) ===")
    rng=np.random.default_rng(7)
    for nazw, mask in (("cvd>0", hi6), ("close>limit", hirec)):
        n=int(mask.sum()); los=[]
        for _ in range(200):
            pick=rng.choice(len(we),size=n,replace=False)
            w=np.ones(len(we)); w[pick]=3.0; los.append(suma(w))
        los=np.array(los)
        w=np.where(mask,3.0,1.0)
        print(f"  {nazw}: prawdziwe {suma(w):>+8.1f} | losowa {los.mean():>+8.1f} [{np.percentile(los,5):+.0f}..{np.percentile(los,95):+.0f}] | bije {(suma(w)>los).mean()*100:.0f}%")

if __name__=="__main__":
    main()
