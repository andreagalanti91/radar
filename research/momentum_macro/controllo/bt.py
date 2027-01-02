import sys,numpy as np,pandas as pd,time
sys.path[:0]=['/home/user/radar/research/esame_w32'];import es_stat as ES
A=pd.read_csv('conti.csv',index_col=0,parse_dates=True)
r={k:ES.rend(A[k].to_numpy()) for k in A}
w=r['W3.2'];n=len(w);Y=n/365.25
print('M14 vs W3.2, es_stat originale:',ES.confronto_pari_dd(r['M14'],w,300,91.,np.random.default_rng(20270102)))
def dd(G):return (G/np.maximum(np.maximum.accumulate(G,1),1)-1).min(1)
def solve(R,ob,hi=3.,it=45):   # bisezione mia, punto medio
    a=np.zeros(len(R));b=np.full(len(R),hi)
    for _ in range(it):
        m=(a+b)/2;ok=dd(np.cumprod(1+np.maximum(m[:,None]*R,-.999),1))>=ob;a=np.where(ok,m,a);b=np.where(ok,b,m)
    return (a+b)/2
def delta(a,b,it=45):
    G=np.cumprod(1+a,1);q=solve(b,dd(G),it=it);return G[:,-1]**(1/Y)-np.cumprod(1+np.maximum(q[:,None]*b,-.999),1)[:,-1]**(1/Y)
for k in('M12','M13'):
    rng=np.random.default_rng(7);d=[];o=delta(r[k][None],w[None])[0];o14=ES.confronto_pari_dd(r[k],w,1,91.,np.random.default_rng(1))['delta']
    for _ in range(16):   # 2000 estrazioni, blocchi fissi circolari da 91
        K=-(-n//91);q=((rng.integers(0,n,(125,K))[:,:,None]+np.arange(91))%n).reshape(125,-1)[:,:n];d.append(delta(r[k][q],w[q],26))
    d=np.concatenate(d);print(k,'delta',o,'con 14 passi',o14,'p mia',(1+(d<=1e-7).sum())/2001,'pareggi',(abs(d)<1e-7).mean(),'IC',np.quantile(d,[.025,.975]),'quota identici calo')
    h=n//2;print('  meta',[round(float(((1+x[i]).prod())**(365.25/len(x[i]))-1)*100,1) for x in(r[k],w) for i in(slice(0,h),slice(h,n))],'taglio',A.index[h].date())
    # dove nasce: senza 2018
    i=np.asarray(A.index>='2019-01-01');Y2=i.sum()/365.25;a=r[k][i][None];b=w[i][None];G=np.cumprod(1+a,1);q=solve(b,dd(G));print('  senza 2018: delta',G[0,-1]**(1/Y2)-np.cumprod(1+q[:,None]*b,1)[0,-1]**(1/Y2),'quota',q)
