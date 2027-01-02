import sys; sys.dont_write_bytecode=True
import numpy as np,pandas as pd
import base, es_motore as M, es_dati as ED
sh=lambda R:R.mean(-1)/R.std(-1,ddof=1)*np.sqrt(365)
s=pd.read_pickle('BTC21.pkl'); m=s['m'].to_numpy(); fu=s['fu'].to_numpy(); T=len(m)
cx=M.contesto(s['f'],ED.START['BTC21']); P,KK,iw=M.pannello(cx)
net=lambda X,K:X*m-np.minimum(X,0)*fu-K
a=net(P[iw],KK[iw]); r=s['r'].to_numpy(); df=pd.Series(r-a,s['eq'].index)
print('giorni con scarto maggiore reale-approssimato'); print((100*df[df.abs()>.004]).round(2).to_string()); print('somma log',df.sum().round(3))
# scarto per tutta la famiglia: Sharpe vero (corsa) contro approssimato
cds={};ve=[]
fl={k:M.flusso_n(cx,k) for k in(1,3,7)}
for p in M.griglia_w():
    c=(p['sma'],p['ema'],p['f1']); cds.setdefault(c,M.condizioni(cx,*c)); 
    e=M.corsa(cx,cds[c],M.segnali(cds[c],fl[p['fl']] if p['fl'] else None,fl[p['fl'] or 3],'vero' if p['ds'] else 'nessuna'),k=p['k'],short_ok=p['sh'])['eq']
    ve.append(sh(e/np.r_[1,e[:-1]]-1))
ve=np.array(ve); ap=sh(net(P,KK))[:864]; print('famiglia: appr-vero mediana',np.median(ap-ve).round(3),'q10/q90',np.quantile(ap-ve,[.1,.9]).round(3),'W3.2',(ap-ve)[iw].round(3),'rango vero W3.2',(ve>ve[iw]).sum()+1,'max vero',ve.max().round(2),'mediana vera',np.median(ve).round(3))
def mxs(SS):
    o=[]
    for q in SS:
        A=np.roll(P,q,1);B=np.roll(KK,q,1);o.append(sh(A*m-np.minimum(A,0)*fu-B).max())
    return np.array(o)
oss=sh(a);v=sh(r)
S=[q for q in range(7,T,7) if 30<=q<=T-30]; x=mxs(S)
for q,y in zip(S,x):
    if y>=v: print('  spostamento',q,'(ritardo)' if q<T/2 else '(anticipo %d g)'%(T-q),y.round(2))
SS=[q for q in range(420,T-419) if q%7]; x=mxs(SS[::3]); print('spostamenti non settimanali',len(x),'p appr',(1+(x>=oss).sum())/(1+len(x)),'p vero',(1+(x>=v).sum())/(1+len(x)),'max',x.max().round(3))
