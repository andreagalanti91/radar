# Ricalcoli a mano: solo candele grezze (data/spot.csv, Binance spot) e aritmetica esplicita; nessun motore.
import pandas as pd, numpy as np, csv
sp=pd.read_csv(__import__("pathlib").Path(__file__).resolve().parents[4].as_posix()+"/data/spot.csv",index_col=0,parse_dates=True)[["open","high","low","close"]]
ft=pd.read_csv(__import__("pathlib").Path(__file__).resolve().parents[4].as_posix()+"/research/w32_ufficiale/f_tool.csv.gz",index_col=0,parse_dates=True)
j=sp.index.intersection(ft.index); j=j[j>="2021-01-01"]
print("candele data/spot.csv vs frame f_tool dal 2021: max scarto relativo", float(((sp.loc[j]-ft.loc[j,["open","high","low","close"]]).abs()/sp.loc[j]).max().max()))
def c(d): r=sp.loc[d]; return r.open,r.high,r.low,r.close
print("\n(a) M50 - BTC short segnale 02/01/2022")
o,h,l,cl=c("2022-01-03"); p0=o*0.999; print("apertura 03/01",o,"-> ingresso",round(p0,2),"; soglia +15% in chiusura:",round(p0*0.85,2))
best=o; lev=None
for d in pd.date_range("2022-01-03","2022-02-04"):
    o,h,l,cl=c(d)
    if lev is not None and h>=lev:
        px=max(o,lev)*1.001; print(d.date(),"massimo",h,">= livello",round(lev,2),"apertura",o,"-> meta' a",round(px,2),"= mov",round((1-px/p0)*100,2),"%"); break
    best=min(best,cl); g=1-best/p0
    if g>=0.15:
        nl=p0*(1-0.5*g); 
        if lev is None or nl<lev: lev=nl; print(d.date(),"chiusura",cl,"miglior chiusura",best,"guadagno",round(g*100,2),"% -> livello",round(lev,2))
o,h,l,cl=c("2022-03-28"); print("W3.2 chiude il resto 28/03/2022 apertura",o,"-> ",round(o*1.001,2),"mov",round((1-o*1.001/p0)*100,2),"%; media pesata M50:",round((0.5*(1-41196.31/p0)+0.5*(1-o*1.001/p0))*100,2),"% contro W3.2",round((1-o*1.001/p0)*100,2),"%")

print("\n(b) G1 - BTC long segnale 22/10/2023")
o,h,l,cl=c("2023-10-23"); p0=o*1.001; t1,t2=p0*1.10,p0*1.20; print("apertura 23/10",o,"ingresso",round(p0,2),"TP1",round(t1,2),"TP2",round(t2,2))
d1=d2=None
for d in pd.date_range("2023-10-23","2024-01-01"):
    o,h,l,cl=c(d)
    if d1 is None and h>=t1: d1=d; print(d.date(),"massimo",h,"apertura",o,"-> 1/3 a",round(max(o,t1)*0.999,2))
    if d2 is None and h>=t2: d2=d; print(d.date(),"massimo",h,"apertura",o,"-> 1/3 a",round(max(o,t2)*0.999,2))
o,h,l,cl=c("2024-01-01"); x=o*0.999; print("resto: W3.2 esce 01/01/2024 apertura",o,"->",round(x,2))
mv=(1/3)*(t1*0.999/p0-1)+(1/3)*(t2*0.999/p0-1)+(1/3)*(x/p0-1); print("movimento medio pesato G1",round(mv*100,2),"% contro W3.2",round((x/p0-1)*100,2),"%; commissioni spot 0,1% per lato: pnl ~",round((mv-0.001-0.001*(1+mv))*100,2),"% (expo 1,0)")

print("\n(c) F2 +30/-10 - BTC long segnale 22/01/2023 e rientro")
o,h,l,cl=c("2023-01-23"); p0=o*1.001; print("ingresso",round(p0,2),"; +30% =",round(p0*1.3,2))
best=o; lev=None
for d in pd.date_range("2023-01-23","2023-04-21"):
    o,h,l,cl=c(d)
    if lev is not None and l<=lev:
        px=min(o,lev)*0.999; print(d.date(),"minimo",l,"<= scalino",round(lev,2),"apertura",o,"-> uscita totale a",round(px,2),"mov",round((px/p0-1)*100,2),"%"); break
    best=max(best,cl); g=best/p0-1
    if g>=0.30:
        k=np.floor((g-0.30)/0.10+1e-9); nl=p0*(1+0.30+k*0.10-0.10)
        if lev is None or nl>lev: lev=nl; print(d.date(),"chiusura",cl,"guadagno",round(g*100,2),"% -> stop a +",int(round((0.2+k*0.1)*100)),"% =",round(lev,2))
x1=px
o,h,l,cl=c("2023-05-08"); p1=o*1.001; print("rientro (segnale W3.2 dom 07/05/2023) apertura 08/05",o,"->",round(p1,2),"(",round((p1/x1-1)*100,2),"% sopra l'uscita)")
print("candela 17/08/2023:",c("2023-08-17"))
