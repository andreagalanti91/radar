import requests,pickle,time,re,sys,numpy as np
from concurrent.futures import ThreadPoolExecutor
B='https://data-api.binance.vision/api/v3/'; S=requests.Session(); G=86400000
S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=16))
def g(s,iv,da,a):
    o=[];t=da;p={'1d':G,'1h':G//24}[iv]
    while t<a:
        for k in range(6):
            r=S.get(B+'klines',params=dict(symbol=s,interval=iv,startTime=t,endTime=a-1,limit=1000),timeout=30)
            if r.status_code in(429,418): time.sleep(int(r.headers.get('Retry-After',20))); continue
            break
        x=r.json() if r.ok else []
        if not x: break
        o+=[(int(k[0]),float(k[1]),float(k[2]),float(k[3]),float(k[4]),float(k[7])) for k in x]; t=x[-1][0]+p
        if len(x)<1000: break
    return np.array(o,float)
if __name__=='__main__':
    i=S.get(B+'exchangeInfo',timeout=60).json(); sy=[(s['symbol'],s['baseAsset'],s['status']) for s in i['symbols'] if s['quoteAsset']=='USDT']; print(len(sy),sum(x[2]!='TRADING' for x in sy))
    print([s for s in i['symbols'] if s['symbol']=='NVDABUSDT'][0].get('permissionSets'),[k for k in i['symbols'][0]]); print([x[1] for x in sy if x[1].endswith('B') and len(x[1])>3 and x[2]=='TRADING'])
    a=int(time.time()*1000)//G*G; t=time.time()
    with ThreadPoolExecutor(12) as ex: D=dict(zip([x[1] for x in sy],ex.map(lambda x:g(x[0],'1d',1577836800000,a),sy)))
    pickle.dump(D,open('d1.pkl','wb')); print(len(D),round(time.time()-t))
