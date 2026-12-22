"""Archivio pubblico data.binance.vision → parquet/pickle per moneta. Uso: scarica.py kl|spot|met|book"""
import sys,io,zipfile,requests,pandas as pd,numpy as np,datetime as D,os,threading
from concurrent.futures import ThreadPoolExecutor as TP
B='https://data.binance.vision/data/';M=['BTC','ETH','SOL','ZEC','XRP','DOGE','BNB','LINK','LTC','ADA','AVAX','DASH'];L=threading.local();K=sys.argv[1];FINE=D.date(2026,12,21)
def get(p):
    s=getattr(L,'s',None) or requests.Session();L.s=s
    for i in range(4):
        try:
            r=s.get(B+p,timeout=60)
            if r.status_code==404:return None
            r.raise_for_status();z=zipfile.ZipFile(io.BytesIO(r.content));b=z.read(z.namelist()[0]);h=None if b[:1].isdigit() else 0
            return pd.read_csv(io.BytesIO(b),header=h)
        except Exception as e:
            if i==3:return e
mesi=[f'{y}-{m:02d}' for y in range(2020,2027) for m in range(1,13) if (y,m)<=(2026,11)];gg=lambda a:[(a+D.timedelta(n)).isoformat() for n in range((FINE-a).days+1)]
def kl(x,c):
    x.columns=range(x.shape[1]);x=x[[0,1,2,3,4,7,8,10]].astype(float);x.columns='t o h l c usd n tb'.split();t=x.t.where(x.t<1e14,x.t/1000);x.index=pd.to_datetime(t.astype('int64'),unit='ms');return x.drop(columns='t').astype('float32' if c else 'float64')
def job(a,nome,files,f):
    if os.path.exists(f'raw/{nome}_{a}.pkl'):return
    with TP(8) as ex:r=list(ex.map(get,files))
    er=[p for p,x in zip(files,r) if isinstance(x,Exception)];x=pd.concat([f(q) for q in r if isinstance(q,pd.DataFrame) and len(q)]).sort_index();x=x[~x.index.duplicated()];x.to_pickle(f'raw/{nome}_{a}.pkl');print(nome,a,len(x),x.index[0],x.index[-1],'mancanti',sum(q is None for q in r),'errori',len(er),er[:2],flush=True)
if K in('kl','spot'):
    r='futures/um' if K=='kl' else 'spot'
    for a in M:s=a+'USDT';job(a,K,[f'{r}/monthly/klines/{s}/1m/{s}-1m-{m}.zip' for m in mesi]+[f'{r}/daily/klines/{s}/1m/{s}-1m-{g}.zip' for g in gg(D.date(2026,12,1))],lambda x:kl(x,1))
if K=='met':
    def f(x):x.index=pd.to_datetime(x['create_time']);return x[['sum_open_interest','sum_open_interest_value','count_toptrader_long_short_ratio','sum_taker_long_short_vol_ratio']].apply(pd.to_numeric,errors='coerce').set_axis(['oi','oiv','top','tk'],axis=1)
    for a in M:s=a+'USDT';job(a,'met',[f'futures/um/daily/metrics/{s}/{s}-metrics-{g}.zip' for g in gg(D.date(2021,1,1))],f)
if K=='book':
    def f(x):x=x.pivot_table(index='timestamp',columns='percentage',values='notional',aggfunc='last');x.index=pd.to_datetime(x.index);x=x.astype('float32').resample('5min').last();x.columns=[f'{float(c):g}' for c in x.columns];return x
    for a in ['BTC','ZEC','ETH','SOL']:s=a+'USDT';job(a,'book',[f'futures/um/daily/bookDepth/{s}/{s}-bookDepth-{g}.zip' for g in gg(D.date(2023,1,1))],f)
if K=='fund':
    def f(x):x.columns=range(x.shape[1]);x.index=pd.to_datetime(x[0].astype('int64'),unit='ms').round('s');return x[[2]].astype(float).set_axis(['f'],axis=1)
    for a in M:s=a+'USDT';job(a,'fund',[f'futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip' for m in mesi],f)

if K=='nuove':
    import subprocess
    M2='TRX DOT BCH ATOM UNI FIL NEAR AAVE ETC XLM XTZ ALGO XMR SAND MANA RUNE AXS CRV SNX COMP'.split()
    ff=lambda x:(setattr(x,'columns',range(x.shape[1])),setattr(x,'index',pd.to_datetime(x[0].astype('int64'),unit='ms').round('s')),x[[2]].astype(float).set_axis(['f'],axis=1))[2]
    for a in M2[int(sys.argv[2])::int(sys.argv[3])]:
        s=a+'USDT';job(a,'kl',[f'futures/um/monthly/klines/{s}/1m/{s}-1m-{m}.zip' for m in mesi]+[f'futures/um/daily/klines/{s}/1m/{s}-1m-{g}.zip' for g in gg(D.date(2026,12,1))],lambda x:kl(x,1));job(a,'fund',[f'futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip' for m in mesi],ff)
if K=='vecchie':
    for a in 'BTC ETH BNB LTC XRP ADA TRX LINK'.split():s=a+'USDT';job(a,'old',[f'spot/monthly/klines/{s}/1m/{s}-1m-{y}-{m:02d}.zip' for y in range(2017,2021) for m in range(1,13)],lambda x:kl(x,1))
