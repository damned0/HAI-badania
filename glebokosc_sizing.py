#!/usr/bin/env python3
"""GLEBOKOSC x SIZING cvd_z6 — siatka. Która głębokość daje ile TxPD i co wnosi sizing.

Dla każdej głębokości (1,0 / 1,5 / 2,0 rozstępu): wypełnienia, sr/tx, WR, TxPD,
i efekt sizingu cvd_z6 (x3 na cvd_z6>0). F+S, 98 granych, K=3.
"""
import numpy as np, pandas as pd

HZ=24; WAZNE=24; K=3; PROG_ATR=0.40; KOSZT=0.0885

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
    F=pd.read_parquet("cvd.parquet"); F["timestamp"]=pd.to_datetime(F.timestamp)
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
    lata=(ts[-1]-ts[0]).days/365.25
    print(f"przekrój {nt:,} godzin, {lata:.2f} lat", flush=True)

    def zbierz(gl):
        we,ret,c6=[],[],[]
        for t in range(nt-WAZNE-HZ-1):
            cols=np.where(sel[t])[0]
            if len(cols)==0: continue
            order=cols[np.argsort(-Ap[t,cols])][:K]; lim=C[t,order]-gl*At[t,order]
            wa=np.isfinite(lim)&(lim>0); order,lim=order[wa],lim[wa]
            if len(order)==0: continue
            fk=np.full(len(order),-1); filled=np.zeros(len(order),bool)
            for k in range(1,WAZNE+1):
                m=~filled&(Lm[t+k,order]<=lim); fk[m]=k; filled[m]=True
            if not filled.any(): continue
            fi=t+fk[filled]; wy=fi+HZ; oc,lc=order[filled],lim[filled]
            for i in range(len(fi)):
                we.append(fi[i]); ret.append((C[wy[i],oc[i]]/lc[i]-1)*100-KOSZT); c6.append(C6[fi[i],oc[i]])
        return np.array(we),np.array(ret),np.array(c6)

    print(f"\n{'głęb.':>6} {'tx':>6} {'TxPD':>6} {'sr/tx':>8} {'WR':>6} {'med':>7} | {'x3 suma':>9} {'x3 TxPD':>8}")
    for gl in (1.0, 1.5, 2.0):
        we,ret,c6=zbierz(gl)
        net=ret
        ok=np.isfinite(c6); hi=ok&(c6>0)
        w=np.where(hi,3.0,1.0)
        suma3=np.sum(ret*w)
        print(f"{gl:>6.1f} {len(we):>6} {len(we)/lata:>7.1f} {np.nanmean(net):>+8.3f}% "
              f"{np.nanmean(net>0)*100:>5.1f}% {np.nanmedian(net):>+7.3f}% | {np.nansum(ret*w):>+9.0f}")

if __name__=="__main__":
    main()
