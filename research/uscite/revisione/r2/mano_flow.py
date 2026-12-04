# (d) FLOW a mano: cz_storico.csv grezzo, cicli espliciti (niente pandas rolling, niente motore).
import csv, statistics as st, datetime as dt
rows={}
for r in csv.DictReader(open(__import__("pathlib").Path(__file__).resolve().parents[4].as_posix()+"/research/uscite/dati/cz_storico.csv")):
    if r["asset"]!="BTC" or r["ex"] not in("binance","bybit","okx"): continue
    if r["v"]=="" or r["bv"]=="": continue
    rows.setdefault(r["date"],{})[r["ex"]]=(float(r["v"]),float(r["bv"]))
days=sorted(rows); 
def D(s): return dt.date.fromisoformat(s)
allday=[(D(days[0])+dt.timedelta(n)).isoformat() for n in range((D("2023-03-20")-D(days[0])).days+1)]
v={};dl={}
for d in allday:
    x=rows.get(d,{})
    if len(x)==3: v[d]=sum(a for a,b in x.values()); dl[d]=sum(2*b-a for a,b in x.values())
print("primo giorno con 3 exchange:",min(v))
def ratio(d):
    i=allday.index(d); w=allday[i-13:i+1]
    if i<13 or any(k not in v for k in w): return None
    return sum(dl[k] for k in w)/sum(v[k] for k in w)
R={d:ratio(d) for d in allday}
def z(d):
    i=allday.index(d); w=[R[k] for k in allday[max(0,i-179):i+1] if R[k] is not None]
    if R[d] is None or len(w)<90: return None
    return (R[d]-st.mean(w))/st.stdev(w)
Z={d:z(d) for d in allday if d>="2023-02-20"}
print("giorno   z(giorno)   lf = media z dei 3 giorni precedenti")
n=0
for k in range(14):
    d=(D("2023-03-04")+dt.timedelta(k)).isoformat(); i=allday.index(d); lf=st.mean(Z[x] for x in allday[i-3:i]); n+=lf<0
    print(d,round(Z[d],3),round(lf,3))
i=allday.index("2023-03-03"); print("03/03 lf:",round(st.mean(Z[x] for x in allday[i-3:i]),3))
print("giorni contro (lf<0) fra 04/03 e 17/03:",n,"su 14")
import pandas as pd
sp=pd.read_csv(__import__("pathlib").Path(__file__).resolve().parents[4].as_posix()+"/data/spot.csv",index_col=0,parse_dates=True)
p0=sp.loc["2023-01-23","open"]*1.001; bc=sp.loc["2023-01-23":"2023-03-17","close"].max()
print("ingresso",round(p0,2),"miglior chiusura fino al 17/03",bc,"=",round((bc/p0-1)*100,2),"% (>=15%); chiusure 13-17/03:",sp.loc["2023-03-13":"2023-03-17","close"].round(0).tolist())
o=sp.loc["2023-03-18","open"]; print("apertura 18/03/2023",o,"-> meta' a",round(o*0.999,2),"= +",round((o*0.999/p0-1)*100,2),"%")
print("primo giorno in cui guadagno in chiusura >=15%:",sp.loc["2023-01-23":"2023-03-17","close"][lambda s:s>=p0*1.15].index[:3].date)
