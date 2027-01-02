import sys; sys.dont_write_bytecode=True
import numpy as np,pandas as pd,time
import base
import es_motore as M, es_dati as ED
def sh(R): return R.mean(-1)/R.std(-1,ddof=1)*np.sqrt(365)
for k in('BTC21','ETH21'):
    s=pd.read_pickle(k+'.pkl'); m=s['m'].to_numpy(); fu=s['fu'].to_numpy(); X=s['X'].to_numpy(); K=s['K'].to_numpy(); T=len(m)
    m=m.copy(); 
    net=lambda X,K:X*m-np.minimum(X,0)*fu-K
    oss=sh(net(X,K)); vero=sh(s['r'].to_numpy())
    S=[q for q in range(7,T,7) if 420<=q<=T-420]
    solo=np.array([sh(net(np.roll(X,q),np.roll(K,q))) for q in S])
    print(k,'T',T,'oss appr',round(oss,3),'Sharpe vero',round(vero,3),'p solo',(1+(solo>=oss).sum())/(1+len(S)),'solo max',solo.max().round(2),'z',round((oss-solo.mean())/solo.std(),2))
    cx=M.contesto(s['f'],ED.START[k]); cx['cd']=M.condizioni(cx)
    P,KK,iw=M.pannello(cx)
    print('  mia X contro pannello: max diff',np.abs(P[iw]-X).max().round(4),'costi',np.abs(KK[iw]-K).max().round(5))
    # massimo, roll esplicito
    def maxnull(P,KK,S):
        out=[]
        for q in S:
            A=np.roll(P,q,1);B=np.roll(KK,q,1); out.append(sh(A*m-np.minimum(A,0)*fu-B))
        return np.array(out)
    N=maxnull(P,KK,S); mx=N.max(1)
    so=sh(P*m-np.minimum(P,0)*fu-KK)
    print('  D1 p',(1+(mx>=oss).sum())/(1+len(S)),'con Sharpe vero',(1+(mx>=vero).sum())/(1+len(S)),'max del nullo',np.sort(mx)[-5:].round(3),'mediana',np.median(mx).round(2),'q95',np.quantile(mx,.95).round(2))
    print('  miglior regola osservata',so.max().round(2),'rango',(so>oss).sum()+1, 'z del massimo',round((oss-mx.mean())/mx.std(),2))
    # autocorrelazione del massimo fra spostamenti vicini -> numero efficace
    a=mx-mx.mean(); ac=[(a[:-l]*a[l:]).mean()/a.var() for l in range(1,40)]
    L=next((i for i,v in enumerate(ac) if v<0.05),39); tau=1+2*sum(ac[:L]); print('  autocorr lag1-4',np.round(ac[:4],2),'tempo di correlazione (sett.)',round(tau,1),'spostamenti indipendenti circa',round(len(S)/tau))
    from statistics import NormalDist; import math
    b=mx.std()*math.sqrt(6)/math.pi; g=mx.mean()-.5772*b; print('  p Gumbel (coda parametrica)',round(1-math.exp(-math.exp(-(oss-g)/b)),4),'con Sharpe vero',round(1-math.exp(-math.exp(-(vero-g)/b)),4),' p normale',round(1-NormalDist().cdf((oss-mx.mean())/mx.std()),5))
    # minimo spostamento diverso; passo 1 giorno
    for mn in (30,182,300,420):
        SS=[q for q in range(7,T,7) if mn<=q<=T-mn]; mm=maxnull(P,KK,SS).max(1); print('   minimo',mn,'n',len(SS),'p',round((1+(mm>=oss).sum())/(1+len(SS)),4),'sup.',int((mm>=oss).sum()))
    # solo direzione: esposizione scalata alla volatilita' vera del giorno (toglie il vantaggio di dimensionamento)
    at=pd.Series(s['f'].close.pct_change().rolling(98).std().shift(1)).reindex(s['eq'].index).to_numpy()
    dimX=np.sign(X); d1=sh(net(dimX,K*0)); dn=np.array([sh(net(np.roll(dimX,q),0)) for q in S]); print('  sola direzione +-1: oss',d1.round(2),'p solo',(1+(dn>=d1).sum())/(1+len(S)),'max',dn.max().round(2))
    vt=np.clip(.25/(2.5*at*np.sqrt(7)*1.2),0,1)
    dn=np.array([sh(net(np.roll(dimX,q)*vt,0)) for q in S]); dv=sh(net(dimX*vt,0)); print('  direzione spostata, quota su volatilita vera: oss',dv.round(2),'p solo',(1+(dn>=dv).sum())/(1+len(S)),'max',dn.max().round(2))
    # posizionamento casuale delle operazioni (permuta operazioni e attese)
    rng=np.random.default_rng(7); 
    ch=np.flatnonzero(np.diff(np.sign(X)*1.0+ (K>0)*0)!=0)+1; ed=np.r_[0,ch,T]; seg=[(ed[i],ed[i+1]) for i in range(len(ed)-1)]
    c=0;B=20000;mxs=[]
    for _ in range(B):
        o=rng.permutation(len(seg)); ix=np.concatenate([np.arange(*seg[j]) for j in o]); v=sh(net(X[ix],K[ix])); mxs.append(v)
    mxs=np.array(mxs); print('  permutazione operazioni/attese: p solo',(1+(mxs>=oss).sum())/(B+1),'q99.9',np.quantile(mxs,.999).round(2))
    # robustezza: togli le n migliori operazioni dalle osservate
