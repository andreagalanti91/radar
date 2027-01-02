import sys; sys.dont_write_bytecode=True
import numpy as np,pandas as pd,time
import base
Y=365.25
def idx(T,H,B,L,rng):
    # bootstrap stazionario, vettoriale: inizio blocco + distanza dall'ultimo inizio
    new=rng.random((B,H))<1/L; new[:,0]=True
    st=rng.integers(0,T,(B,H)); h=np.arange(H); last=np.maximum.accumulate(np.where(new,h,0),1)
    return (np.take_along_axis(st,last,1)+h-last)%T
def ddm(G): return (G/np.maximum(np.maximum.accumulate(G,1),1)-1).min(1)
s={k:pd.read_pickle(k+'.pkl') for k in('BTC21','ETH21')}
d=s['BTC21']['eq'].index.intersection(s['ETH21']['eq'].index)
def taglia(k,t):
    r=s[k]['r'].copy(); a=s[k]['act']; r[a]-=t/np.sqrt(365)*r.std(ddof=1)*len(r)/a.sum(); return r
TAG=dict(BTC21=.25,ETH21=.30)
comb=lambda a,b:(lambda e:e/np.r_[1,e[:-1]]-1)((np.cumprod(1+a)+np.cumprod(1+b))/2)
# regole semplici mie
def sempl(k,sma):
    f=s[k]['f']; i=s[k]['eq'].index; c=f.close
    w=c[c.index.dayofweek==6]; on=(w>w.rolling(40).mean()); on=on.reindex(f.index).ffill().fillna(False).astype(bool).shift(1,fill_value=False)
    if not sma: on[:]=True
    pc=c.shift(1); cst=.002
    on=on.copy(); on[f.index<i[0]]=False
    if sma:
        fd=i[i.dayofweek==6][0]; on[f.index<=fd]=False
    pr=on.shift(1,fill_value=False)
    r=pd.Series(0.,f.index)
    r[on&pr]=(c/pc-1)[on&pr]; r[on&~pr]=(c/f.open*(1-cst)-1)[on&~pr]; r[~on&pr]=(f.open/pc*(1-cst)-1)[~on&pr]
    return r[i]
if __name__=='__main__':
    v=comb(*[s[k]['r'][d].to_numpy() for k in s]); cen=comb(*[taglia(k,TAG[k])[d].to_numpy() for k in s])
    T=len(d); print('T',T,'fin',np.prod(1+v)*1e4,np.prod(1+cen)*1e4)
    for nome,q in(('SMA40',True),('tieni',False)):
        b=comb(*[sempl(k,q)[d].to_numpy() for k in s])
        for L in(30,91,180,365):
            rng=np.random.default_rng(99+L); B=3000; P=idx(T,T,B,L,rng)
            res={}
            for nn,a in(('W3.2',v),('CENTRALE',cen)):
                def delta(A,Bb):
                    G=np.cumprod(1+A,1); da=ddm(G); lo=np.zeros(len(A));hi=np.full(len(A),3.)
                    for _ in range(13):
                        w=(lo+hi)/2; ok=ddm(np.cumprod(np.maximum(1+w[:,None]*Bb,1e-3),1))>=da; lo=np.where(ok,w,lo);hi=np.where(ok,hi,w)
                    g=np.cumprod(np.maximum(1+lo[:,None]*Bb,1e-3),1)[:,-1]
                    return G[:,-1]**(Y/T)-g**(Y/T),lo,da,G[:,-1]**(Y/T)-1
                o=delta(a[None],b[None]); D=[];DA=[]
                for z in range(0,B,300):
                    x=delta(a[P[z:z+300]],b[P[z:z+300]]); D.append(x[0]);DA.append(x[2])
                D=np.concatenate(D);DA=np.concatenate(DA)
                # a pari volatilita' (meno rumoroso): differenza di Sharpe
                sh=lambda R:R.mean(1)/R.std(1)*np.sqrt(365)
                dS=np.concatenate([sh(a[P[z:z+300]])-sh(b[P[z:z+300]]) for z in range(0,B,300)])
                print(nome,L,nn,'delta',round(100*o[0][0],1),'w',round(o[1][0],2),'IC',np.round(100*np.quantile(D,[.025,.975]),1),'p',round((1+(D<=0).sum())/(B+1),4),
                  '| p centrato',round((1+(D-D.mean()>=o[0][0]).sum())/(B+1),4),'| dSharpe',round((sh(a[None])-sh(b[None]))[0],2),'p',round((1+(dS<=0).sum())/(B+1),4),'| calo W boot 5/50/95',np.round(100*np.quantile(DA,[.05,.5,.95]),0),flush=True)
