import sys,numpy as np,pandas as pd
exec(open('w.py').read().split("# benchmark mensili")[0].replace('print(','(lambda *a,**k:None)(').replace(".to_csv('conti.csv')",""))
sys.path[:0]=['/home/user/radar/research/esame_w32'];import es_stat as ES
def dl(a,b):
    a,b=ES.rend(np.asarray(a)),ES.rend(np.asarray(b));G=np.cumprod(1+a)[None];y=len(a)/365.25;q=ES.scala_dd(b[None],ES.dd_righe(G),3.,45);return 100*(G[0,-1]**(1/y)-np.cumprod(1+q[0]*b)[-1]**(1/y))
print('M12 delta',round(dl(m12,eq),2))
K=[t for t in tr if con(t)]
for t in K:
    print(' senza dimezzare',t['entry'],t['side'],'pnl',round(t['pnl'],3),'-> delta',round(dl(half(lambda z:.5 if con(z) and z is not t else 1.),eq),2))
print(' perdenti fra i contrari',sum(t['pnl']<0 for t in K),'su',len(K),'pnl medio',round(np.mean([t['pnl'] for t in K]),3),'| altri: perdenti',sum(t['pnl']<0 for t in tr if not con(t)),'su',len(tr)-len(K),'medio',round(np.mean([t['pnl'] for t in tr if not con(t)]),3))
for a in('2019-01-01','2020-01-01','2021-01-01'):
    i=eq.index>=a;p=lambda e:(e/e.shift(1).fillna(1.))[i].cumprod();print(' dal',a,'M12',round(dl(p(m12),p(eq)),2),'M13',round(dl(p(r13['equity']),p(eq)),2))
e=eq;pk=e[:'2020-05-11'].idxmax();print('calo W3.2: picco',pk.date(),'fondo 2020-05-11')
for k,v in(('M12',m12),('M13',r13['equity']),('M14',r14['equity'])):
    z=ES.confronto_pari_dd(ES.rend(v.to_numpy()),ES.rend(eq.to_numpy()),4000,91.,np.random.default_rng(20270102));print(k,'14 passi, 4000 estr.: p',round(z['p'],4),'delta',z['delta'],'Holm x14' ,round(14*z['p'],3))
sc_=s['1986-01':];st=0;n=0
for st0,m in(('SPX',s),('BTC',s['2014-01-31':])):
    st=0;n=0
    for v in m:
        q=1 if v>=.33 else -1 if v<=-.33 else st
        n+=(st!=0 and q!=st);st=q
    print(st0,'traversate',n)
from mk import BTC
for a in(2015,2016,2017,2019,2020): pass
