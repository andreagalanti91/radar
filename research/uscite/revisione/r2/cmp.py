import mio, pandas as pd, numpy as np, pickle
R=__import__("pathlib").Path(__file__).resolve().parents[4].as_posix()+"/research/uscite/"
ris=pd.concat([pd.read_csv(R+f"ris_F{k}.csv") for k in (0,1,2,3,4)])
G1=((0.10,1/3),(0.20,1/3))
V={ # nome: (kwargs, filtro regola nel csv)
 "M50 con F0":(dict(sl=.2,rest=(.5,.5,.15)),"F3 restituzione 50% metà"),
 "M50 senza F0":(dict(rest=(.5,.5,.15)),"F3 restituzione 50% metà (senza F0)"),
 "G1 con F0":(dict(sl=.2,tp=G1),"F1 G1"),
 "G1 senza F0":(dict(tp=G1),"F1 G1 (senza F0)"),
 "F2 30/10 A":(dict(sl=.2,scal=(.30,.10,.10)),"F2 scalini +30%/−10%"),
 "F2 30/10 N":(dict(sl=.2,scal=(.30,.10,.10),rientro="N"),"F2 scalini +30%/−10% (rientro N)"),
 "FLOW con F0":(dict(sl=.2,flow=(14,.15,.5)),"F4 FLOW n=14"),
 "FLOW senza F0":(dict(flow=(14,.15,.5)),"F4 FLOW n=14 (senza F0)"),
 "F0":(dict(sl=.2),"F0 stop −20%"),
}
print(sorted(ris.regola.unique())[:60])
P={"BTC18":("BTC","2018"),"BTC21":("BTC","2021"),"ETH21":("ETH","2021"),"BTCIS":("BTC","IS"),"ETHIS":("ETH","IS"),"BTCOOS":("BTC","OOS"),"ETHOOS":("ETH","OOS")}
fin={c:mio.fin_w32(c) for c in P}
out={}; rows=[]
for nome,(kw,rg) in V.items():
    for c,(a,p) in P.items():
        k=dict(kw)
        if k.get("rientro")=="N": k["finestre"]=fin[c]
        r=mio.sim(c,**k); out[(nome,c)]=r; m=mio.riga(r)
        x=ris[(ris.regola==rg)&(ris.asset==a)&(ris.periodo.astype(str)==p)]
        if len(x):
            x=x.iloc[0]; rows.append((nome,c,m["fin"],int(x.fin),round((m["fin"]/x.fin-1)*100,3),m["dd"],x.dd,m["n"],int(x.n),m["peggiore"],x.peggiore))
        else: rows.append((nome,c,m["fin"],None,None,m["dd"],None,m["n"],None,m["peggiore"],None))
    for lab,(cb,ce),per in (("INS21",("BTC21","ETH21"),"2021"),("INSOOS",("BTCOOS","ETHOOS"),"OOS")):
        e=pd.concat([out[(nome,cb)]["eq"],out[(nome,ce)]["eq"]],axis=1).dropna().sum(axis=1)
        fn,dd=mio.met(e); x=ris[(ris.regola==rg)&(ris.asset.isin(["insieme","INSIEME","BTC+ETH","ins"]))&(ris.periodo.astype(str)==per)]
        rows.append((nome,lab,round(fn),int(x.fin.iloc[0]) if len(x) else None,round((fn/x.fin.iloc[0]-1)*100,3) if len(x) else None,round(dd,1),x.dd.iloc[0] if len(x) else None,None,None,None,None))
df=pd.DataFrame(rows,columns="var camp mio_fin note_fin diff% mio_dd note_dd mio_n note_n mio_pegg note_pegg".split())
pd.set_option("display.width",250); pd.set_option("display.max_rows",300); print(df.to_string())
print(ris.asset.unique(), ris.periodo.unique())
pickle.dump({k:dict(ops=v["ops"],eq=v["eq"]) for k,v in out.items()},open("out.pkl","wb"))
