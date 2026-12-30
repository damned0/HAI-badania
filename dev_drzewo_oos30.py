"""Egzamin 2020-22 dla siatki zbr_drzewo30 (same wejscia DEV, bez portfela i fundingu). 2. zakup wazny 24 h od wystawienia; w godzinie wyjscia = nie wszedl; laczna stawka 100 USDT."""
import pandas as pd, numpy as np
d = pd.read_parquet('/srv/hai-dane/zestaw-gb-2020/gb_1h_binance.parquet', columns=['timestamp','high','low','close','volume','sym']); idx = pd.date_range('2020-01-01','2022-12-31 23:00',freq='h'); P = {k: d.pivot_table(index='timestamp',columns='sym',values=k).reindex(idx) for k in ('high','low','close','volume')}; del d
h,l,c,v = (P[k].to_numpy(float) for k in ('high','low','close','volume')); n,m = c.shape; ROK = idx.year.to_numpy()
rp = (pd.DataFrame(h).rolling(14,min_periods=14).max().to_numpy()-pd.DataFrame(l).rolling(14,min_periods=14).min().to_numpy())/c; wiek = np.isfinite(c).cumsum(0); rk = pd.DataFrame(v*c).rolling(720,min_periods=500).sum().rank(axis=1,ascending=False).to_numpy(); rng = np.random.default_rng(1)
GA,GM,GW = (.85,1.,1.15,1.3),(.5,.75,1.,1.25),(1.,2.,3.)
def gen(top,a,b):
    U = (wiek>=720)&np.isfinite(rp)&(rp>0)&(rk<=top); PC = pd.DataFrame(np.where(U,rp,np.nan)).rank(axis=1,pct=True).to_numpy(); R = []; N = 0
    for j in range(m):
        g = np.flatnonzero(PC[:,j]>=.70); g = g[(g>=720)&(g<n-90)]; df = zf = 0
        while True:
            p = np.searchsorted(g,df)
            if p >= len(g): break
            t = int(g[p]); D = min(a*max(.14,1.5*rp[t,j]),.9)
            if D >= .9: df = t+1; continue
            L = c[t,j]*(1-D); L2 = c[t,j]*(1-(1+.5*b)*D); hit = np.flatnonzero(l[t+1:t+25,j]<=L); s = max(t+1,zf); df = t+49+int(hit[0]) if len(hit) else t+24
            if s > t+24: continue
            N += 1; w = np.flatnonzero(l[s:t+25,j]<=L*.998)
            if not len(w): continue
            f = s+int(w[0]); cc,hh,ll = c[f:f+61,j],h[f:f+61,j],l[f:f+61,j]; ok = np.isfinite(cc); k = len(cc) if ok.all() else int(np.argmin(ok))
            if not k: zf = f+1; continue
            tp = np.flatnonzero(hh[1:k]>=L*1.3); x = 1+int(tp[0]) if len(tp) else k-1; E = L*1.3 if len(tp) else cc[k-1]; zf = f+x+1; r2 = np.nan
            if L2 > 0:
                z = np.flatnonzero(ll[:x+1]<=L2*.998)
                if len(z) and f+z[0] <= t+24 and z[0] != x: r2 = (E/L2-1)*100-.2
            R.append((f,j,(E/L-1)*100-.2,r2))
    return pd.DataFrame(R,columns=['f','j','r1','r2']),N
for top in (60,150):
    W = []; X = []
    for a in GA:
        for b in GM:
            q,N = gen(top,a,b)
            for w in GW:
                p = (q.r1+w*q.r2.fillna(0)).to_numpy()/(1+w); s = np.zeros(n//72+1); np.add.at(s,q.f.to_numpy()//72,p); X.append(s); W.append(dict(L1=a,L2=b,w=w,zlec=N,wyp=len(q),pL2=q.r2.notna().mean()*100,WR=(p>0).mean()*100,usd=p.sum()/3,**{f'u{y}':p[ROK[q.f]==y].sum() for y in (2020,2021,2022)},ogon5=np.sort(p)[:max(1,len(p)//20)].mean()))
    W = pd.DataFrame(W); X = np.array(X).T; ib = W.index[(W.L1==1)&(W.L2==1)&(W.w==2)][0]; X = X[X.any(1)]; B = rng.multinomial(len(X),np.ones(len(X))/len(X),5000)@(X-X[:,[ib]]); W['dU'] = (W.usd/W.usd[ib]-1)*100; W['dWR'] = W.WR-W.WR[ib]; W['lepszy'] = (B>0).mean(0)*100
    print(f"\n=== 2020-22 top{top} ==="); print(W.round(1).sort_values('usd',ascending=False).to_string(index=False)); W.to_csv(f'/tmp/claude-0/s/783734077427/scratchpad/oos_{top}.csv',index=False)
