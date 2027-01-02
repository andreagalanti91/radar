import json,urllib.request as u,math,pandas as pd,numpy as np
from mot import frames,R
from concurrent.futures import ThreadPoolExecutor
fl,_=frames();C=fl.close;dv=pd.read_csv(R+"/research/scaglioni_copertura/dati/dvol_btc_1d.csv",index_col=0,parse_dates=True)["close"]/100
def lastfri(y,m): d=pd.Timestamp(y,m,1)+pd.offsets.MonthEnd(0);return d-pd.Timedelta(days=(d.weekday()-4)%7)
M=[lastfri(y,m) for y in range(2021,2028) for m in range(1,13)];Qe=[d for d in M if d.month%3==0]
N=lambda x:.5*(1+math.erf(x/2**.5))
def bl(t,F,K,T,v): s=v*T**.5;d=math.log(F/K)/s+s/2;c=F*N(d)-K*N(d-s);return c if t=="C" else c-F+K
def iv(t,F,K,T,p):
    a,b=.05,3
    for _ in range(50):
        m=(a+b)/2;a,b=(m,b) if bl(t,F,K,T,m)<p else (a,m)
    return a
def q(nm,d):
    a=int(d.tz_localize("UTC").timestamp()*1000)
    try: r=json.load(u.urlopen(u.Request(f"https://www.deribit.com/api/v2/public/get_tradingview_chart_data?instrument_name={nm}&start_timestamp={a}&end_timestamp={a+86399000}&resolution=1D",headers={"User-Agent":"research-client/1.0"}),timeout=20))["result"]
    except Exception: return None
    return (r["close"][0],r["volume"][0]) if r.get("status")=="ok" and r["close"] else None
def one(a):
    d,t,m,g,b=a;F=C[d];E=min(Qe if g==91 else M,key=lambda e:abs((e-d).days-g));T=((E-d).days-1+8/24)/365
    ks=sorted({round(F*(1+m)/s)*s for s in(1000,2000,5000)},key=lambda k:abs(k-F*(1+m)))
    for K in ks:
        r=q(f"BTC-{E.day}{E.strftime('%b%y').upper()}-{K}-{t}",d)
        if r and r[1]>0:
            p=r[0]*F;v=iv(t,F,K,T,p);return dict(d=d.date(),t=t,m=m,g=g,K=K/F-1,T=round(T*365),prezzo=p/F,mod=bl(t,F,K,T,dv[d]+b)/F,mod0=bl(t,F,K,T,dv[d])/F,iv=v*100,dvol=dv[d]*100)
J=[]
for d in pd.date_range("2021-03-26","2026-12-20",freq="28D"):
    J+=[(d,"P",-.2,91,.08),(d,"P",-.1,91,.05),(d,"C",.3,91,0),(d,"P",-.1,30,.05),(d,"C",.1,30,.05)]
with ThreadPoolExecutor(4) as ex: o=[x for x in ex.map(one,J) if x]
x=pd.DataFrame(o);x.to_csv("opz_vere.csv",index=False);x["agg"]=x.iv-x.dvol
for k,z in x.groupby(["t","m","g"]): print(k,"n",len(z),f"prezzo medio vero {100*z.prezzo.mean():.2f}% · studio base {100*z['mod'].mean():.2f}% · senza aggiunta {100*z.mod0.mean():.2f}% | rapporto studio/vero {z['mod'].sum()/z.prezzo.sum():.2f} mediano {(z['mod']/z.prezzo).median():.2f}; senza agg {z.mod0.sum()/z.prezzo.sum():.2f} | punti IV sopra DVOL: mediana {z['agg'].median():+.1f} (quartili {z['agg'].quantile(.25):+.1f}/{z['agg'].quantile(.75):+.1f})")
x["anno"]=pd.to_datetime(x.d).dt.year;print(x.pivot_table(index="anno",columns=["t","m","g"],values="agg",aggfunc="median").round(1).to_string())
