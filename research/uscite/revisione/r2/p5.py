import pandas as pd, numpy as np, sys
from pathlib import Path; sys.path.insert(0,D:=str(Path(__file__).resolve().parent))
import mio
R=str(Path(__file__).resolve().parents[4])+"/"
cz=pd.read_csv(R+"research/uscite/dati/cz_storico.csv",parse_dates=["date"])
for a,fn,ent,camp in (("BTC","data/spot.csv","2026-11-16","BTC21"),("ETH","data/eth_spot.csv","2026-11-09","ETH21")):
    sp=pd.read_csv(R+fn,index_col=0,parse_dates=True); fr=mio.frame(a,False)
    j=sp.index.intersection(fr.index); j=j[j>="2026-10-01"]
    print(f"\n=== {a}: candele {fn} fino al {sp.index[-1].date()} (frame fino al {fr.index[-1].date()}); scarto max spot/frame da ottobre {float(((sp.loc[j,['open','high','low','close']]-fr.loc[j,['open','high','low','close']]).abs()/fr.loc[j,['open','high','low','close']]).max().max()):.5f}")
    x=sp.loc[ent:]; p0=x.open.iloc[0]*0.999
    op=[t for t in mio.sim(camp)["ops"] if t["reason"]=="aperta"][0]; print("ingresso short",ent,"apertura",x.open.iloc[0],"-> prezzo",round(p0,2),"| motore: ingresso",op["entry"],round(op["p0"],2),"stop W3.2 al 24/11 (valido dal 25/11):",round(min(op["stop"],op["best"]+2.5*op["atr"]),2))
    print(x[["open","high","low","close"]].round(2).to_string())
    best=x.open.iloc[0]; lev=None; hit=None; g1=[None,None]; scal=None
    for d,r in x.iterrows():
        if lev is not None and hit is None and r.high>=lev: hit=(d.date(),round(max(r.open,lev)*1.001,2),round(lev,2))
        for k,q in enumerate((0.90,0.80)):
            if g1[k] is None and r.low<=p0*q: g1[k]=(d.date(),round(min(r.open,p0*q)*1.001,2))
        best=min(best,r.close); g=1-best/p0
        if g>=0.15 and hit is None:
            nl=p0*(1-0.5*g); lev=nl if lev is None else min(lev,nl)
        if g>=0.30: scal=p0*(1-(0.30+np.floor((g-0.30)/0.10+1e-9)*0.10-0.10))
    last=x.close.iloc[-1]; g=1-best/p0
    print(f"ultima chiusura {x.index[-1].date()}: {last:.2f} = {100*(1-last/p0):+.1f}% | miglior chiusura {best:.2f} = {g*100:+.1f}% | minimo toccato {x.low.min():.2f} = {100*(1-x.low.min()/p0):+.1f}%")
    print("STOP -20%:",round(p0*1.2,2))
    print("M50: attivazione a chiusura <=",round(p0*0.85,2),"| attiva" if g>=0.15 else "| NON attiva","| livello meta':",round(lev,2) if lev else "n/d (se si attivasse esattamente a +15%: "+str(round(p0*(1-0.075),2))+")","| scattata:",hit)
    print("M33 (info): livello",round(p0*(1-0.67*g),2) if g>=0.15 else None)
    print("G1: 1/3 a",round(p0*0.9,2),"->",g1[0],"| 1/3 a",round(p0*0.8,2),"->",g1[1])
    print("F2 +30/-10: si arma a chiusura <=",round(p0*0.70,2),"-> stop a +20% =",round(p0*0.80,2),"| oggi:",("armato, stop "+str(round(scal,2))) if scal else "non armato")
    c=cz[(cz.asset==a)&(cz.ex=="binance")].tail(3)[["date","o","c"]]; print("perp Binance (cz_storico, chiusure; ultimo giorno incompleto):\n",c.to_string(index=False))
