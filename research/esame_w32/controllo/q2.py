import sys; sys.dont_write_bytecode=True
import numpy as np,pandas as pd,multiprocessing as mp
import base, es_motore as M, es_dati as ED
CX={}
def prep(k,f,st):
    c=M.contesto(f,st); c['cd']=M.condizioni(c); c['d']=c['idx'][c['t0']:]
    c['wk']=np.array([(x-pd.Timestamp('2016-01-03')).days//7 for x in c['w'].index[c['ok']]]); c['v']=np.flatnonzero((c['dj']>=c['t0']-1)&np.isfinite(c['flow'])); CX[k]=c
for k in('BTC21','ETH21'): prep(k,ED.D.frame_principale(k),ED.START[k])
u=ED.alt_incluse()
for r in u.itertuples(): prep(r.ticker,ED.D.frame_alt(r.ticker),r.inizio)
def run(c,a,b,us='vero'): return M.corsa(c,c['cd'],M.segnali(c['cd'],a,b,us))['eq']
D0=CX['ETH21']['d'][0]
def coppia(ea,eb):
    a=pd.Series(ea,CX['BTC21']['d']); return np.log((a.iloc[-1]/(a[a.index<D0].iloc[-1])+eb[-1])/2)
def perm(sd):
    rng=np.random.default_rng([555,sd]); L=8; off=rng.integers(L); key=rng.random(120); o={}
    F={}
    for k,c in CX.items():
        v=c['v']; b=(c['wk'][v]+off)//L; ordn=np.lexsort((v,key[b])); f=c['flow'].copy(); f[v]=c['flow'][v[ordn]]; F[k]=f
    for m in(0,1):
        e={k:run(c,F[k] if m==0 else c['flow'],F[k] if m else c['flow']) for k,c in CX.items()}
        o[m]={k:np.log(x[-1]) for k,x in e.items()}; o[m]['C']=coppia(e['BTC21'],e['ETH21'])
    return o
if __name__=='__main__':
    B=600
    with mp.get_context('fork').Pool(2) as p: R=p.map(perm,range(B),chunksize=10)
    W={k:run(c,c['flow'],c['flow']) for k,c in CX.items()}; tr={k:np.log(x[-1]) for k,x in W.items()}; tr['C']=coppia(W['BTC21'],W['ETH21'])
    for m,n in((0,'ingresso'),(1,'uscita')):
        S={k:run(c,None,c['flow']) if m==0 else run(c,c['flow'],None,'nessuna') for k,c in CX.items()}; sz={k:np.log(x[-1]) for k,x in S.items()}; sz['C']=coppia(S['BTC21'],S['ETH21'])
        Z={k:np.array([r[m][k] for r in R]) for k in tr}
        for k in('BTC21','ETH21','C'): print(n,k,'vero',round(np.exp(tr[k])*1e4),'finto med',round(np.exp(np.median(Z[k]))*1e4),'senza',round(np.exp(sz[k])*1e4),'p',round((1+(Z[k]>=tr[k]-1e-12).sum())/(B+1),4),'| p(finto>=senza)',(Z[k]>=sz[k]).mean().round(3))
        al=[k for k in CX if k not in('BTC21','ETH21')]
        z=np.array([(tr[k]-Z[k].mean())/max(Z[k].std(),1e-9) for k in al]); g=np.array([tr[k]-sz[k] for k in al])
        zb=[(tr[k]-Z[k].mean())/Z[k].std() for k in('BTC21','ETH21')]
        pa=np.array([(1+(Z[k]>=tr[k]-1e-12).sum())/(B+1) for k in al])
        print('   alt: quota che batte "senza"',(g>0).mean().round(2),'mediana log vero-senza',np.median(g).round(2),'z medio',z.mean().round(2),'quota p<=.05',(pa<=.05).mean().round(3),'| z BTC/ETH',np.round(zb,2),'alt con z>=BTC',int((z>=zb[0]).sum()),'z>=ETH',int((z>=zb[1]).sum()))
        # vero contro SENZA filtro: bootstrap appaiato su BTC+ETH
        def rr(E): 
            a=pd.Series(E['BTC21'],CX['BTC21']['d']); a=a/a[a.index<D0].iloc[-1]; x=(a[a.index>=D0].to_numpy()+E['ETH21'])/2; return np.diff(np.log(np.r_[1,x])),x
        from boot import idx
        a,ea=rr(W);b,eb=rr(S); df=a-b; T=len(df)
        for L in(30,91,180):
            q=df[idx(T,T,5000,L,np.random.default_rng(L))].sum(1); print('   vero-senza BTC+ETH log',df.sum().round(3),'L',L,'p',((q<=0).sum()+1)/5001,'IC',np.quantile(q,[.025,.975]).round(2))
        print('   giorni in cui differiscono',int((np.abs(df)>1e-9).sum()),'su',T,'contributo per anno',pd.Series(df,CX['ETH21']['d']).groupby(CX['ETH21']['d'].year).sum().round(2).to_dict())
