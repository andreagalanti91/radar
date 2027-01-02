import sys,os,time
sys.dont_write_bytecode=True
sys.path.insert(0,'/home/user/radar/research/esame_w32')
import numpy as np,pandas as pd
import es_dati as ED
W=ED.W
t=time.time()
# esposizione ricostruita SOLO da radar.weekly.simulate (operazioni + equity)
def serie(k):
    f=ED.D.frame_principale(k); f=f[f.close.notna()]
    r=W.simulate(f,start=ED.START[k]); eq=r['equity']/1e4
    c=f.close.reindex(eq.index); o=f.open.reindex(eq.index)
    pc=f.close.shift(1).reindex(eq.index)
    m=(c/pc-1); fu=f.funding.fillna(0).reindex(eq.index)
    X=pd.Series(0.,eq.index); K=X.copy(); act=pd.Series(False,eq.index)
    pe=eq.shift(1).fillna(1.)
    for T in r['trades']+([r['open']] if r['open'] else []):
        s=1 if T['side']=='long' else -1
        e=pd.Timestamp(T['entry']); x=pd.Timestamp(T['exit']) if 'exit' in T else eq.index[-1]
        q=s*T['expo']*T['eq0']/T['entry_px']
        op=T.get('reason') in('ema','dist')
        d=eq.index[(eq.index>=e)&((eq.index<x) if op else (eq.index<=x))]
        X[d]=q*pc[d]/pe[d]; act[d]=True
        fee=(W.FEE_SPOT if s>0 else W.FEE_PERP)+W.SLIP
        K[e]+=T['expo']*fee
        if 'exit' in T: K[x]+=T['expo']*fee
    return dict(f=f,eq=eq,r=eq/pe-1,m=m,fu=fu,X=X,K=K,act=act,o=o,c=c,tr=r['trades'],op=r['open'])
if __name__=='__main__':
    for k in('BTC21','ETH21','BTC18'):
        s=serie(k); pd.to_pickle({a:b for a,b in s.items()},k+'.pkl')
        print(k,round(s['eq'].iloc[-1]*1e4,2),len(s['tr']),s['op'] is not None,round(s['X'].abs().mean(),3),time.time()-t)
        for T in s['tr']+[s['op']]: print('  ',T['entry'],T.get('exit'),T['side'],T['expo'],round(T['pnl'],3),T.get('reason'))
