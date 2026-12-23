"""Candele 1h dello spot Binance dal 2018 (o dalla quotazione) → 1h, 4h, 1d; confronto con le giornaliere ufficiali."""
import sys;sys.argv=['x','niente'];exec(open('archivio.py').read())
from concurrent.futures import ThreadPoolExecutor as TP
L50='BTC ETH BNB XRP SOL TRX HYPE ZEC DOGE LINK ADA XLM BCH LTC CC NEAR UNI AVAX SUI GRAM HBAR TAO SHIB CRO OKB ENA PEPE VVV AAVE PIEVERSE MORPHO SKY ASTER ALGO WLD DOT PUMP ICP BTW ETC ONDO ARB JUP NIGHT PI POL RENDER LIT ATOM INJ'.split()
ms=[f'{y}-{m:02d}' for y in range(2018,2027) for m in range(1,13) if (y,m)<=(2026,11)];gd=gg(D.date(2026,12,1));righe=[]
def serie(s,iv):
    with TP(24) as ex:r=list(ex.map(get,[f'spot/monthly/klines/{s}/{iv}/{s}-{iv}-{m}.zip' for m in ms]+[f'spot/daily/klines/{s}/{iv}/{s}-{iv}-{g}.zip' for g in gd]))
    err=sum(isinstance(x,Exception) for x in r);q=[]
    for x in r:
        if isinstance(x,pd.DataFrame) and len(x):
            x.columns=range(x.shape[1]);x=x[[0,1,2,3,4,5,7,8,10]].astype(float);x.columns='t open high low close volume volume_usd scambi acquisti_usd'.split();t=x.t.where(x.t<1e14,x.t/1000);x.index=pd.to_datetime(t.astype('int64'),unit='ms');q.append(x.drop(columns='t'))
    if not q:return None,err
    x=pd.concat(q).sort_index();return x[~x.index.duplicated()],err
AG=dict(open='first',high='max',low='min',close='last',volume='sum',volume_usd='sum',scambi='sum',acquisti_usd='sum')
for a in L50:
    h,e=serie(a+'USDT','1h');d,e2=serie(a+'USDT','1d')
    if h is None:righe.append(dict(moneta=a,dal=None));print(a,'assente',flush=True);continue
    q=h.index.floor('4h');h4=h.groupby(q).agg(AG);g=h.groupby(h.index.floor('1D')).agg(AG);att=pd.date_range(h.index[0],h.index[-1],freq='1h');j=g.join(d,rsuffix='_u',how='inner');diff={c:float((abs(j[c]/j[c+'_u']-1)>1e-6).sum()) for c in('open','high','low','close')}
    for n,x in(('1h',h),('4h',h4),('1d',g)):x=x.copy();x['delta_usd']=2*x.acquisti_usd-x.volume_usd;x.index.name='inizio_utc';x.to_pickle(f'storico/{a}_{n}.pkl')
    righe.append(dict(moneta=a,dal=h.index[0],al=h.index[-1],ore=len(h),ore_mancanti=len(att)-len(h),h4=len(h4),giorni=len(g),giorni_ufficiali=len(d),giorni_diversi=max(diff.values()),errori=e+e2));print(righe[-1],flush=True)
pd.DataFrame(righe).to_csv('storico/controllo.csv',index=False)
