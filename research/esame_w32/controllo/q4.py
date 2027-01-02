import sys; sys.dont_write_bytecode=True
import warnings; warnings.filterwarnings('ignore')
import numpy as np,pandas as pd
import boot as Bo, base, es_motore as M, es_dati as ED
from boot import idx,ddm,Y,s,d,taglia,TAG
def mc(ser,H,B,L,seed,doppio=False):
    rng=np.random.default_rng(seed); F=[];D=[];T=len(ser[0])
    for z in range(0,B,2000):
        b=min(2000,B-z); p=idx(T,H,b,L,rng)
        if doppio: o=idx(T,T,b,L,rng); p=np.take_along_axis(o,p,1)
        G=sum(np.cumprod(1+x[p],1) for x in ser)/len(ser); F.append(G[:,-1]);D.append(ddm(G))
    return np.concatenate(F),np.concatenate(D)
def riga(n,ser,a,L=91,B=20000,dp=False):
    H=round(a*Y); F,D=mc(ser,H,B,L,1234,dp); q=np.percentile(F,[5,10,50,90]); c=100*(np.percentile(F,[10,50,90])**(1/a)-1)
    print(f'{n:34s} {a}a L{L}{" doppio" if dp else ""}: cap60k p5/10/50/90',np.round(q*60,1),'CAGR p10/50/90',c.round(1),'perdita',(F<1).mean().round(3),'calo p50/p10/p5',np.round(100*np.percentile(D,[50,10,5]),1),'P>15/20/25/30/40',[(D<-x).mean().round(3) for x in(.15,.2,.25,.3,.4)],flush=True)
C=lambda t:[taglia(k,t[k])[d].to_numpy() for k in s]
cen=C(TAG); com=C(dict(BTC21=0,ETH21=0))
for a in(1,3):
    riga('com e',com,a); riga('CENTRALE',cen,a)
for L in(30,180): 
    for a in(1,3): riga('CENTRALE',cen,a,L)
for a in(1,3): riga('CENTRALE',cen,a,91,20000,True)
# giorni: famiglia e W3.2 per ogni giorno di decisione
sh=lambda R:R.mean(-1)/R.std(-1,ddof=1)*np.sqrt(365)
q7={}
for k in s:
    f=s[k]['f']; out=[]; eqs=[]
    for g in range(7):
        h=f.copy(); z=pd.Timedelta(days=6-g); h.index=h.index+z; cx=M.contesto(h,str((pd.Timestamp(ED.START[k])+z).date()))
        P,KK,iw=M.pannello(cx); t0=cx['t0']; m=np.r_[0,np.diff(cx['Cn'])/cx['Cn'][:-1]][t0:]; S=sh(P*m-np.minimum(P,0)*cx['FUn'][t0:]-KK)[:864]
        e=M.w32(cx)['eq']; eqs.append(pd.Series(e,s[k]['eq'].index)); out.append((round(S[iw],2),round(float(np.median(S)),2),int((S>S[iw]).sum())+1))
    print(k,'giorno lun..dom (Sharpe W3.2 appr, mediana famiglia, rango)',out,'| media dei 7: W3.2',np.mean([o[0] for o in out]).round(2),'mediana fam.',np.mean([o[1] for o in out]).round(2))
    E=pd.concat(eqs,axis=1).mean(axis=1); q7[k]=E/E.shift(1).fillna(1)-1; print('   7 quote Sharpe',sh(q7[k].to_numpy()).round(2),'fin',round(E.iloc[-1]*1e4))
def t7(k,t):
    r=q7[k].copy(); r-=t/np.sqrt(365)*r.std(ddof=1); return r[d].to_numpy()
s7=[q7[k][d].to_numpy() for k in s]; s7c=[t7(k,TAG[k]) for k in s]
for a in(1,3): riga('7 quote com e',s7,a); riga('7 quote + taglio famiglia CENTRALE',s7c,a)
