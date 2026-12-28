"""Egzamin poza proba: szybkosc spadku -> wynik wejscia DEV, 2020-2022 (progi ustalone na 2023-24, top200). Regula: siatka DEV x1: ranga rozstepu 14h/cena >=70% w uniwersum,
limit c*(1-max(14%,1.5*rozstep)), wazny 24 h, przebicie 0.2%, 60 h, cel +30% (nie w godzinie wypelnienia), koszt 0.2%."""
import pandas as pd, numpy as np, os
d = pd.read_parquet('/srv/hai-dane/zestaw-gb-2020/gb_1h_binance.parquet', columns=['timestamp','high','low','close','volume','sym']); idx = pd.date_range('2020-01-01','2022-12-31 23:00',freq='h'); P = {k: d.pivot_table(index='timestamp',columns='sym',values=k).reindex(idx) for k in ('high','low','close','volume')}; del d
S = [s for s in P['close'].columns if os.path.exists(f'm5b/{s}.parquet')]; h,l,c,v = (P[k][S].to_numpy(float) for k in ('high','low','close','volume')); n,m = c.shape
roz = pd.DataFrame(h).rolling(14,min_periods=14).max().to_numpy()-pd.DataFrame(l).rolling(14,min_periods=14).min().to_numpy(); rp = roz/c; wiek = np.isfinite(c).cumsum(0); ob = pd.DataFrame(v*c).rolling(720,min_periods=500).sum(); rk = ob.rank(axis=1,ascending=False).to_numpy()
M5 = {}
def m5(j):
    if j not in M5: q = pd.read_parquet(f'm5b/{S[j]}.parquet').drop_duplicates('ms').sort_values('ms'); M5[j] = (q.ms.to_numpy('int64'),q.high.to_numpy(float),q.low.to_numpy(float),q.close.to_numpy(float))
    return M5[j]
ms = idx.as_unit('ms').asi8; btc = S.index('BTC')
def gen(top):
    U = (wiek>=720)&np.isfinite(rp)&(rp>0)&(rk<=top); PC = pd.DataFrame(np.where(U,rp,np.nan)).rank(axis=1,pct=True).to_numpy(); R = []
    for j in range(m):
        t = 720; g = np.flatnonzero(PC[:,j]>=.70); g = g[(g>=720)&(g<n-90)]; wol = 0
        for t in g:
            if t < wol: continue
            D = min(max(.14,1.5*rp[t,j]),.9); 
            if D >= .9: continue
            L = c[t,j]*(1-D); w = np.flatnonzero(l[t+1:t+25,j] <= L*.998)
            if not len(w): wol = t+25; continue
            f = t+1+w[0]; cc = c[f:f+61,j]; hh = h[f:f+61,j]; ok = np.isfinite(cc)
            if not ok.all(): cc = cc[:np.argmin(ok)]; hh = hh[:len(cc)]
            if not len(cc): wol = f+1; continue
            tp = np.flatnonzero(hh[1:] >= L*1.3); ex = f+(1+tp[0] if len(tp) else len(cc)-1); r = 30-.2 if len(tp) else (cc[-1]/L-1)*100-.2; wol = ex+1
            q = m5(j); a,e = np.searchsorted(q[0],[ms[f],ms[f]+3600000]); z = np.flatnonzero(q[2][a:e] <= L)
            if not len(z) or a+z[0] < 60: continue
            k = a+z[0]; ro = roz[f-1,j]/c[f-1,j]; w8 = np.flatnonzero(q[3][max(k-288,0):k] >= L*1.08)
            R.append((f,j,r,(1-L/q[3][k-3])/ro,(1-L/q[3][k-12])/ro,5.*(min(k,288)-w8[-1]) if len(w8) else 1440.,q[3][min(k,len(q[3])-1)]/L-1))
    return pd.DataFrame(R,columns=['f','j','r','s15','s60','min8','posl'])
PR = dict(s15=[.188,.416,.834,1.669],s60=[.335,.619,1.03,1.808],min8=[5.01,10.01,40.01,160.01]); rng = np.random.default_rng(1)
for top in (200,60):
    X = gen(top); X['rok'] = idx[X.f].year; X['dz'] = X.f//24; print(f'\n=== top{top}: {len(X)} wejsc, sr {X.r.mean():+.2f}%, WR {(X.r>0).mean():.0%}; lata', X.groupby('rok').r.agg(['mean','size']).round(2).to_dict('index'))
    for k,p in PR.items():
        b = np.digitize(X[k],p); T = X.assign(b=b).groupby('b').r.agg(['mean','median',lambda v:(v>0).mean(),'min','size']).round(2); T.columns = ['sr','mediana','WR','min','n']; print(k,'rho',round(X[k].corr(X.r,method='pearson'),3),'rang',round(pd.Series(b).corr(X.r),3)); print(T.to_string())
        sz = b >= 3 if k != 'min8' else b <= 1; print('  szybkie minus reszta po latach:',{y:round(X.r[sz&(X.rok==y)].mean()-X.r[~sz&(X.rok==y)].mean(),2) for y in sorted(X.rok.unique())}, 'szybkich',sz.sum())
        dn = X.dz.unique(); gr = {q:np.flatnonzero(X.dz.to_numpy()==q) for q in dn}; r = X.r.to_numpy(); B = []
        for _ in range(3000):
            i = np.concatenate([gr[q] for q in rng.choice(dn,len(dn))]); s_ = sz[i] if isinstance(sz,np.ndarray) else sz.to_numpy()[i]; B.append(r[i][s_].mean()-r[i][~s_].mean() if s_.any() and (~s_).any() else 0)
        print('  roznica %.2f, przedzial 95%% (losowanie dni) %.2f..%.2f, szansa >0 %.1f%%'%(r[sz].mean()-r[~sz].mean(),*np.percentile(B,[2.5,97.5]),np.mean(np.array(B)>0)*100))
        print('  z zakupem po zamknieciu swiecy 5m dotkniecia:', round((((1+r/100)/(1+X.posl)-1)*100)[sz].mean(),2), 'reszta', round((((1+r/100)/(1+X.posl)-1)*100)[~sz].mean(),2))
