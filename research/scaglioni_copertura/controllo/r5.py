import json,urllib.request as u,re,math,pandas as pd,numpy as np
g=lambda x:json.load(u.urlopen(u.Request("https://www.deribit.com/api/v2/public/"+x,headers={"User-Agent":"research-client/1.0"}),timeout=30))["result"]
B=g("get_book_summary_by_currency?currency=BTC&kind=option")
from datetime import datetime,timezone
now=datetime.now(timezone.utc);o=[]
for b in B:
    _,d,k,t=b["instrument_name"].split("-");e=datetime.strptime(d,"%d%b%y").replace(tzinfo=timezone.utc,hour=8);T=(e-now).total_seconds()/86400
    if b["bid_price"] and b["ask_price"]: o.append((d,round(T),t,float(k)/b["underlying_price"]-1,b["mark_iv"],b["bid_price"],b["ask_price"],b["mark_price"]))
q=pd.DataFrame(o,columns="exp T t m iv bid ask mark".split());q["mezzo_spread"]=(q.ask-q.bid)/2/q.mark
for t,m,T0 in(("P",-.1,30),("C",.1,30),("P",-.2,91),("P",-.1,91),("C",.3,91)):
    z=q[(q.t==t)&((q.m-m).abs()<.035)];z=z.assign(x=(z["T"]-T0).abs());z=z[z.x==z.x.min()] if len(z) else z
    print(t,m,T0);print(z.drop(columns="x").round(4).to_string(index=False))
z=q[(q.m.abs()<.02)];print("ATM");print(z.groupby("T").iv.mean().round(1).to_string())
ms=lambda s:int(pd.Timestamp(s,tz="UTC").timestamp()*1000)
print("DVOL",g(f"get_volatility_index_data?currency=BTC&start_timestamp={ms('2026-12-30')}&end_timestamp={ms('2027-01-02T12:00')}&resolution=1D")["data"])
for i,a in(("BTC-29DEC23-34000-P","2023-11-25"),("BTC-30SEP22-17000-P","2022-07-01")):
    try: r=g(f"get_tradingview_chart_data?instrument_name={i}&start_timestamp={ms(a)}&end_timestamp={ms(a)+20*86400000}&resolution=1D");print(i,r.get("close",[])[:5],r.get("status"))
    except Exception as e: print(i,e)
try:
    r=json.load(u.urlopen("https://history.deribit.com/api/v2/public/get_last_trades_by_instrument?instrument_name=BTC-29DEC23-34000-P&count=5&include_old=true",timeout=30))["result"];print(json.dumps(r)[:600])
except Exception as e: print(e)
