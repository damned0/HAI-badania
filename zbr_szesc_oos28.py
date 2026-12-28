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
def zw(j,t,w):
    q = m5(j); k = np.searchsorted(q[0],t); return q[3][k-1]/q[3][k-1-w]-1 if k > w+1 and t-q[0][k-1] <= 600000 else np.nan
DUZE = list(np.argsort(-np.nan_to_num(np.nanmean(np.where(np.isfinite(c),v*c,np.nan),0))*np.isfinite(c).mean(0)))[:60]
def dod(j,k,L,ro):
    q = m5(j); t = q[0][k]; z = np.array([zw(x,t,6) for x in DUZE if x != j]); return (1-L/q[1][k-48:k].max())/ro, (np.nanmean(z<=-.03) if np.isfinite(z).sum()>10 else np.nan), zw(btc,t,4), L/q[3][k-4]-1, pd.Timestamp(t,unit='ms').hour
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
            R.append((f,j,r,*dod(j,k,L,ro),(1-L/q[3][k-3])/ro,(1-L/q[3][k-12])/ro,5.*(min(k,288)-w8[-1]) if len(w8) else 1440.,q[3][min(k,len(q[3])-1)]/L-1))
    return pd.DataFrame(R,columns=['f','j','r','g4','szer','btc20','mon20','godz','s15','s60','min8','posl'])

rng = np.random.default_rng(1)
def boot(X,m):
    m = np.asarray(m); r = X.r.to_numpy(); d = (X.f//24).to_numpy(); u = np.unique(d); g = {q:np.flatnonzero(d==q) for q in u}; B = []
    for _ in range(2000):
        i = np.concatenate([g[q] for q in rng.choice(u,len(u))]); a = m[i]
        if a.any() and (~a).any(): B.append(r[i][a].mean()-r[i][~a].mean())
    return f"roznica {r[m].mean()-r[~m].mean():+.2f} [{np.percentile(B,2.5):+.1f}..{np.percentile(B,97.5):+.1f}] n={m.sum()}, lata " + str({int(y):round(float(r[m&(X.rok==y).to_numpy()].mean()-r[~m&(X.rok==y).to_numpy()].mean()),1) for y in sorted(X.rok.unique())})
for top in (200,60):
    X = gen(top); X['rok'] = idx[X.f].year; sz = (X.min8<=10.01).to_numpy(); gl = (X.g4>=2.5).to_numpy(); wz = X.mon20-X.btc20; sr = (X.szer>=.25).to_numpy(); print(f"\n=== 2020-22 top{top}: {len(X)} wejsc")
    for n_,g in (("szybkosc x glebokosc",np.where(sz,np.where(gl,'szybki+gleboki','szybki plytki'),np.where(gl,'wolny gleboki','wolny plytki'))),("szerokosc",np.where(sz,np.where(sr,'szybki szeroki','szybki samotny'),np.where(sr,'wolny szeroki','wolny samotny'))),("pora",pd.cut(X.godz,[-1,7,15,23],labels=['Azja','Europa','USA']).astype(str)),("moneta minus BTC",pd.cut(wz,[-9,-.12,-.06,-.03,9]).astype(str))): print(X.assign(g=g).groupby('g').r.agg(['mean','median','size']).round(2).to_string())
    print('szybki+gleboki wobec szybkich plytkich:',boot(X[sz].reset_index(drop=True),gl[sz])); print('szeroki wobec samotnego:',boot(X,sr)); print('  wsrod szybkich:',boot(X[sz].reset_index(drop=True),sr[sz])); print('mocniej niz BTC o 6%:',boot(X,wz<=-.06)); print('  wsrod wolnych (nie-szybkich):',boot(X[~sz].reset_index(drop=True),(wz<=-.06).to_numpy()[~sz])); print('Azja:',boot(X,X.godz<=7)); print('USA:',boot(X,X.godz>15))
