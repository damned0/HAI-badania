"""Egzamin 2020-22: druga noga DEV wg opoznienia od pierwszej (glowny podzial z gory: <=6 h / >6 h; uklad wejsc jak zbr_szesc_oos28)."""
import pandas as pd, numpy as np
d = pd.read_parquet('/srv/hai-dane/zestaw-gb-2020/gb_1h_binance.parquet', columns=['timestamp','high','low','close','volume','sym']); idx = pd.date_range('2020-01-01','2022-12-31 23:00',freq='h'); P = {k: d.pivot_table(index='timestamp',columns='sym',values=k).reindex(idx) for k in ('high','low','close','volume')}; del d
h,l,c,v = (P[k].to_numpy(float) for k in ('high','low','close','volume')); n,m = c.shape
roz = pd.DataFrame(h).rolling(14,min_periods=14).max().to_numpy()-pd.DataFrame(l).rolling(14,min_periods=14).min().to_numpy(); rp = roz/c; wiek = np.isfinite(c).cumsum(0); rk = pd.DataFrame(v*c).rolling(720,min_periods=500).sum().rank(axis=1,ascending=False).to_numpy(); rng = np.random.default_rng(1)
def gen(top):
    U = (wiek>=720)&np.isfinite(rp)&(rp>0)&(rk<=top); PC = pd.DataFrame(np.where(U,rp,np.nan)).rank(axis=1,pct=True).to_numpy(); R = []
    for j in range(m):
        g = np.flatnonzero(PC[:,j]>=.70); g = g[(g>=720)&(g<n-90)]; wol = 0
        for t in g:
            if t < wol: continue
            D = max(.14,1.5*rp[t,j])
            if D >= .9: continue
            L = c[t,j]*(1-D); w = np.flatnonzero(l[t+1:t+25,j] <= L*.998)
            if not len(w): wol = t+25; continue
            f = t+1+w[0]; cc = c[f:f+61,j]; hh = h[f:f+61,j]; ll = l[f:f+61,j]; ok = np.isfinite(cc); k = len(cc) if ok.all() else int(np.argmin(ok))
            if not k: wol = f+1; continue
            cc,hh,ll = cc[:k],hh[:k],ll[:k]; tp = np.flatnonzero(hh[1:] >= L*1.3); x = 1+tp[0] if len(tp) else k-1; E = L*1.3 if len(tp) else cc[-1]; wol = f+x+1; L2 = c[t,j]*(1-1.5*D); r2 = f2 = np.nan
            if 1.5*D < .95:
                z = np.flatnonzero(ll[:x+1] <= L2*.998)
                if len(z) and not (len(tp) and z[0]==x): f2 = z[0]; r2 = (E/L2-1)*100-.2
            R.append((f,j,(E/L-1)*100-.2,f2,r2))
    return pd.DataFrame(R,columns=['f','j','r1','h2','r2'])
for top in (60,150,200):
    X = gen(top); X['rok'] = idx[X.f].year; Y = X[X.h2.notna()].reset_index(drop=True); print(f"\n=== 2020-22 top{top}: wejsc {len(X)}, druga noga {len(Y)} ({len(Y)/len(X):.0%})")
    print(Y.groupby([pd.cut(Y.h2,[-1,0,1,3,6,12,24,36,60]),'rok'],observed=True).r2.agg(['mean','median','size']).unstack().round(2).to_string()); print(Y.groupby(pd.cut(Y.h2,[-1,0,3,6,12,24,60]),observed=True).r2.agg(['mean','median',lambda q:(q>0).mean(),lambda q:q.quantile(.05),'size']).round(2).to_string())
    for H in (3,6,12):
        a = (Y.h2<=H).to_numpy(); r = Y.r2.to_numpy(); dd = (Y.f//24).to_numpy(); G = [np.flatnonzero(dd==q) for q in np.unique(dd)]; B = []
        for _ in range(2000):
            i = np.concatenate([G[q] for q in rng.integers(0,len(G),len(G))]); B.append(r[i][a[i]].mean()-r[i][~a[i]].mean())
        print(f"<= {H} h minus pozniej: {r[a].mean()-r[~a].mean():+.2f} [{np.percentile(B,5):+.1f}..{np.percentile(B,95):+.1f}]; pozniejsze sr {r[~a].mean():+.2f}, WR {(r[~a]>0).mean():.0%}, najgorsze 5% {np.quantile(r[~a],.05):.0f}; lata", {int(q): round(r[a&(Y.rok==q)].mean()-r[~a&(Y.rok==q)].mean(),1) for q in sorted(Y.rok.unique())})
    for w,z in (('baza',9e9),('2. noga do 3 h',3),('2. noga do 6 h',6),('2. noga do 12 h',12),('bez 2. nogi',-1)):
        p = X.r1+2*np.where(X.h2<=z,X.r2.fillna(0),0); s = p.groupby(X.f//24).sum().cumsum(); print(f"  {w:16s} suma {p.sum():8.0f}  najgorsze 5% poz. {np.sort(p)[:max(1,len(p)//20)].mean():7.1f}  obsuniecie sumy {(s-s.cummax()).min():8.0f}  zysk/obsuniecie {p.sum()/-(s-s.cummax()).min():.2f}")
