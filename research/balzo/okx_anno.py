"""Un anno di candele al minuto perp OKX (pubbliche), con calma: ~9 richieste al secondo in tutto (limite 10)."""
import requests,time,sys,pandas as pd,threading
from concurrent.futures import ThreadPoolExecutor as TP
S=requests.Session();L=threading.Lock();u=[0.]
def pausa():
    with L:
        w=u[0]+.115-time.time()
        if w>0:time.sleep(w)
        u[0]=time.time()
def pag(a,t):
    for n in range(8):
        pausa()
        try:
            r=S.get('https://www.okx.com/api/v5/market/history-candles',params=dict(instId=f'{a}-USDT-SWAP',bar='1m',after=t,limit=100),timeout=15).json()
            if r['code']=='0':return [(int(x[0]),float(x[4]),float(x[7])) for x in r['data']]
        except Exception as e:pass
        time.sleep(1+n)
    return None
da,a_=[int(pd.Timestamp(x).timestamp()*1000) for x in('2025-12-10','2026-12-22')]
for a in('BTC','ZEC','ETH','SOL'):
    with TP(6) as ex:R=list(ex.map(lambda t:pag(a,t),range(da+6_000_000,a_+1,6_000_000)))
    d=pd.DataFrame([y for x in R if x for y in x],columns=['t','c','usd']).drop_duplicates('t').sort_values('t');d.index=pd.to_datetime(d.t,unit='ms');d[['c','usd']].to_pickle(f'raw/okx_{a}.pkl');print(a,len(d),d.index[0],d.index[-1],'pagine perse',sum(x is None for x in R),flush=True)
