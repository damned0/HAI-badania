import numpy as np,pandas as pd,glob
d=pd.concat(map(pd.read_csv,glob.glob('kit_wyn/*/*.csv'))).sort_values('n').reset_index(drop=True)
D=np.load('kit_dane/kit31.npz');W,M,t,kol=D['W'],D['M'],D['t'],D['kol'];LB=1848
print('plan',len(M),'jest',len(d),'chwil',len(np.unique(M[:,0])),'monet w planie',len(np.unique(M[:,1])),'monet policzonych',d.j.nunique()); print(pd.Series(kol[d.j]).value_counts().to_dict())
print('daty',pd.to_datetime(t[d.i.min()],unit='s'),pd.to_datetime(t[d.i.max()],unit='s'))
# prawdziwy ruch rynku: srednia ze wszystkich monet planu w danej chwili
yw=100*W[:,LB+11,3]/W[:,LB-1,3]-100; rm=pd.Series(yw).groupby(M[:,0].astype(int)).mean(); d['rm']=d.i.map(rm); d['m']=d.y-d.rm
rng=np.random.default_rng(1)
def ci(s):
    g=s.groupby(d.i.loc[s.index]);a,b=g.sum().to_numpy(),g.size().to_numpy();q=rng.integers(0,len(a),(4000,len(a)));v=a[q].sum(1)/b[q].sum(1);return f"{s.mean():+.3f} [{np.quantile(v,.025):+.3f},{np.quantile(v,.975):+.3f}] chwil {len(a)}"
a=d.k_med.abs()/d.x; sg=np.sign(d.k_med)
for nz,mk in (('wszystkie',a>=0),('top20%',a>=a.quantile(.8)),('top10%',a>=a.quantile(.9)),('srodek 40-80',(a>=a.quantile(.4))&(a<a.quantile(.8))),('dol 40',a<a.quantile(.4))):
    x=d[mk]; print(nz,len(x),'SHORT',round(100*(sg[mk]<0).mean()),'% KiT',ci(sg[mk]*x.y),'| bez rynku',ci(sg[mk]*x.m),'| zawsze SHORT',ci(-x.y))
x=d[a>=a.quantile(.8)];ch=np.sort(d.i.unique())
for z in range(4):
    c=x[x.i.isin(ch[z*30:z*30+30])]; print(' top20 cwiartka',z+1,len(c),round((np.sign(c.k_med)*c.y).mean(),2),'zawsze SHORT',round(-c.y.mean(),2))
h=W[d.n,LB-48:LB]; p=W[d.n,LB-1,3]; d['g']=(h[:,:,1].max(1)/p*100-100)/d.x; d['dd']=(100-h[:,:,2].min(1)/p*100)/d.x
# prosta statystyka na boks: odleglosci do krawedzi, regresja logistyczna; uczenie na pierwszej polowie WSZYSTKICH okien planu
P=W[:,LB-1,3];H=W[:,LB-48:LB];X0=.9*M[:,2]*np.sqrt(12)*100;G=(H[:,:,1].max(1)/P*100-100)/X0;B=(100-H[:,:,2].min(1)/P*100)/X0
F=W[:,LB:LB+12];Y=((F[:,:,1].max(1)<=H[:,:,1].max(1))&(F[:,:,2].min(1)>=H[:,:,2].min(1))).astype(float)
def ce(g,b): return np.c_[np.ones(len(g)),np.minimum(g,3),np.minimum(b,3),np.log(g+.05),np.log(b+.05)]
chM=np.sort(np.unique(M[:,0]));gr=chM[len(chM)//2];u=M[:,0]<gr;A=ce(G,B);w=np.zeros(5)
for _ in range(50): q=1/(1+np.exp(-A[u]@w));w+=np.linalg.solve(A[u].T@(A[u]*(q*(1-q))[:,None])+1e-3*np.eye(5),A[u].T@(Y[u]-q)-1e-3*w)
T=d[d.i>=gr];st=1/(1+np.exp(-ce(T.g.to_numpy(),T.dd.to_numpy())@w));assert (Y[T.n]==T.y_pud).all()
b=lambda q:100*(q-T.y_pud)**2
print('BOKS blad: KiT',b(T.k_pud).mean().round(2),'prosta statystyka',b(st).mean().round(2),'srednia obu',b((st+T.k_pud)/2).mean().round(2),'KiT-stat',ci(b(T.k_pud)-b(st)),'obie-stat',ci(b((st+T.k_pud)/2)-b(st)))
