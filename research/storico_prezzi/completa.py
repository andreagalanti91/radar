"""Completa le ore: buchi di Binance da Coinbase (BTC, ETH, LTC, XRP, ADA…), ultimi giorni dall'API; ricontrolla."""
import pandas as pd,numpy as np,requests,time,sys,glob
S=requests.Session();AG=dict(open='first',high='max',low='min',close='last',volume='sum',volume_usd='sum',scambi='sum',acquisti_usd='sum',delta_usd='sum')
def cb(a,t0,t1):
    o=[]
    while t0<t1:
        e=min(t0+pd.Timedelta('299h'),t1);r=S.get(f'https://api.exchange.coinbase.com/products/{a}-USD/candles',params=dict(granularity=3600,start=t0.isoformat(),end=e.isoformat()),timeout=20)
        if r.status_code==404:break
        r.raise_for_status()
        o+=r.json();t0=e;time.sleep(.15)
    x=pd.DataFrame(o,columns='t low high open close volume'.split());x.index=pd.to_datetime(x.t,unit='s');return x[~x.index.duplicated()].sort_index()
ris=[]
def uno(p):
    a=p.split('/')[1][:-7];h=pd.read_pickle(p)
    if a=='LIT':return
    h['fonte']='Binance'
    r=S.get('https://data-api.binance.vision/api/v3/klines',params=dict(symbol=a+'USDT',interval='1h',startTime=int(h.index[-1].timestamp()*1000)+3600000,limit=200),timeout=15).json();n=pd.DataFrame(r).iloc[:-1]
    if len(n):q=n[[1,2,3,4,5,7,8,10]].astype(float);q.columns=list(AG)[:8];q.index=pd.to_datetime(n[0].astype('int64'),unit='ms');q['delta_usd']=2*q.acquisti_usd-q.volume_usd;q['fonte']='Binance';h=pd.concat([h,q[~q.index.isin(h.index)]])
    import os
    if (h.index.minute!=0).any():
        fuori=h.index[(h.index.minute!=0)|(h.index.second!=0)|(h.index.microsecond!=0)];h=h.drop(fuori)
        if os.path.exists(f'raw/old_{a}.pkl'):
            o=pd.read_pickle(f'raw/old_{a}.pkl').astype(float).loc[fuori[0].floor('1D'):fuori[-1].ceil('1D')];g=o.groupby(o.index.floor('1h'));q=pd.DataFrame(dict(open=g.o.first(),high=g.h.max(),low=g.l.min(),close=g.c.last(),volume_usd=g.usd.sum(),scambi=g.n.sum(),acquisti_usd=g.tb.sum(),k=g.size()));q=q[(q.k>=45)&~q.index.isin(h.index)].drop(columns='k');q['volume']=q.volume_usd/q.close;q['delta_usd']=2*q.acquisti_usd-q.volume_usd;q['fonte']='Binance (dai minuti)';h=pd.concat([h,q])
    h=h.sort_index();man=pd.date_range(h.index[0],h.index[-1],freq='1h').difference(h.index);k=0
    if len(man):
        g=np.split(man,np.flatnonzero(np.diff(man)>pd.Timedelta('1h'))+1)
        for x in g:
            x=pd.DatetimeIndex(x)
            for prova in range(4):
                try:c=cb(a,x[0],x[-1]+pd.Timedelta('1h'));c=c[c.index.isin(x)];break
                except Exception as e:c=[];ult=repr(e)[:90];time.sleep(1)
            else:print('ERRORE',a,x[0],ult)
            if len(c):q=c[['open','high','low','close','volume']].copy();q['volume_usd']=c.volume*c.close;q['fonte']='Coinbase';h=pd.concat([h,q]);k+=len(c)
    h=h.sort_index();h.index.name='inizio_utc';h4=h.groupby(h.index.floor('4h')).agg(AG);d=h.groupby(h.index.floor('1D')).agg(AG);d4=pd.concat([h4]);
    for n_,x in(('1h',h),('4h',h4),('1d',d)):x.index.name='inizio_utc';x.to_pickle(f'storico/{a}_{n_}f.pkl')
    ris.append(dict(moneta=a,dal=str(h.index[0])[:16],al=str(h.index[-1])[:16],ore=len(h),h4=len(h4),giorni=len(d),giorni_attesi=(h.index[-1].floor('1D')-h.index[0].floor('1D')).days+1,ore_da_coinbase=k,ore_mancanti=len(pd.date_range(h.index[0],h.index[-1],freq='1h'))-len(h)))
from concurrent.futures import ThreadPoolExecutor as TP
with TP(4) as ex:list(ex.map(uno,sorted(glob.glob('storico/*_1h.pkl'))))
ris.sort(key=lambda x:x['moneta'])
R=pd.DataFrame(ris);R.to_csv('storico/riepilogo.csv',index=False);print(R.to_string(index=False))
