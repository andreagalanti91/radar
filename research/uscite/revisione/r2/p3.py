import pickle, pandas as pd, numpy as np, mio
out=pickle.load(open("out.pkl","rb"))
pd.set_option("display.width",250); pd.set_option("display.max_rows",300)
base={c:mio.sim(c) for c in ("BTC18","BTC21","ETH21")}
def episodi(nome,c):
    b=base[c]; e0=b["eq"]; e1=out[(nome,c)]["eq"]; ix=e0.index
    bd=[b["f"].index[t["i0"]] for t in b["ops"]]; rows=[]
    for k,t in enumerate(b["ops"]):
        a=ix.get_loc(bd[k]); z=ix.get_loc(bd[k+1])-1 if k+1<len(bd) else len(ix)-1
        s0=e0.iloc[a-1] if a>0 else 10000.; s1=e1.iloc[a-1] if a>0 else 10000.
        r0=e0.iloc[z]/s0-1; r1=e1.iloc[z]/s1-1
        rows.append(dict(camp=c,segnale=t["signal"],lato="L" if t["s"]>0 else "S",w32=r0*100,var=r1*100,dlog=np.log((1+r1)/(1+r0)),mfe=t["mfe"]*100,real0=t["real"]*100))
    return pd.DataFrame(rows)
for nome in ("M50 con F0","M50 senza F0","G1 con F0","G1 senza F0","FLOW con F0","FLOW senza F0","F0"):
    print("\n#####",nome)
    for lab,cs in (("BTC18",["BTC18"]),("BTC21",["BTC21"]),("ETH21",["ETH21"]),("INS21 (somma log)",["BTC21","ETH21"]),("BTC18+ETH21",["BTC18","ETH21"])):
        ep=pd.concat([episodi(nome,c) for c in cs]); d=ep.dlog.sort_values(ascending=False)
        tot=d.sum(); 
        print(f"{lab:18s} n={len(ep)} rapporto tutti={np.exp(tot):.3f} | senza i 2 episodi migliori={np.exp(d.iloc[2:].sum()):.3f} | senza i 2 peggiori={np.exp(d.iloc[:-2].sum()):.3f} | meglio/peggio/uguale={(d>1e-4).sum()}/{(d<-1e-4).sum()}/{(d.abs()<=1e-4).sum()} | top2 dlog={d.iloc[0]:+.3f},{d.iloc[1]:+.3f} bottom2={d.iloc[-1]:+.3f},{d.iloc[-2]:+.3f}")
    ep=pd.concat([episodi(nome,c) for c in ("BTC18","ETH21")]); ep["d_punti"]=ep["var"]-ep["w32"]
    x=ep.sort_values("dlog"); print("peggiori:\n",x.head(4)[["camp","segnale","lato","w32","var","d_punti","mfe"]].round(1).to_string(index=False)); print("migliori:\n",x.tail(4)[["camp","segnale","lato","w32","var","d_punti","mfe"]].round(1).to_string(index=False))
    # per anno
    for c in ("BTC18","ETH21"):
        y0=base[c]["eq"].resample("YE").last(); y1=out[(nome,c)]["eq"].resample("YE").last()
        r0=pd.concat([pd.Series([10000.]),y0]).pct_change().dropna()*100; r1=pd.concat([pd.Series([10000.]),y1]).pct_change().dropna()*100
        print(c,"per anno W3.2:",[f"{y.year}:{v:+.0f}" for y,v in r0.items()]); print(c,"per anno var :",[f"{y.year}:{v:+.0f}" for y,v in r1.items()], "anni meglio/peggio:",int((r1-r0>0.5).sum()),"/",int((r1-r0<-0.5).sum()))
# restituzione sul MFE dell'operazione originale (varianti senza F0: stesse operazioni di W3.2)
print("\n##### restituzione del guadagno massimo (MFE al tocco dell'operazione originale W3.2, MFE>=10%)")
for nome in ("M50 senza F0","G1 senza F0","FLOW senza F0"):
    for lab,cs in (("BTC18",["BTC18"]),("BTC21",["BTC21"]),("ETH21",["ETH21"]),("BTC18+ETH21",["BTC18","ETH21"])):
        R=[]
        for c in cs:
            o0=base[c]["ops"]; o1=out[(nome,c)]["ops"]; assert len(o0)==len(o1) and all(a["signal"]==b["signal"] for a,b in zip(o0,o1))
            for a,b in zip(o0,o1):
                if a["mfe"]>=0.10: R.append((a["mfe"],a["real"],b["real"],any(f[3] in("rest","tp","flow") for f in b["fills"])))
        R=np.array(R,float); g0=(R[:,0]-R[:,1])/R[:,0]; g1=(R[:,0]-R[:,2])/R[:,0]
        print(f"{nome:14s} {lab:12s} n={len(R)} agisce su {int(R[:,3].sum())} | restituzione mediana W3.2 {np.median(g0)*100:.0f}% -> {np.median(g1)*100:.0f}% | media {g0.mean()*100:.0f}% -> {g1.mean()*100:.0f}% | movimento realizzato medio {R[:,1].mean()*100:.1f} -> {R[:,2].mean()*100:.1f} punti (MFE medio {R[:,0].mean()*100:.1f}) | somma realizzata {R[:,1].sum()*100:.0f} -> {R[:,2].sum()*100:.0f} | op. con realizzato migliore/peggiore {(R[:,2]>R[:,1]+1e-9).sum()}/{(R[:,2]<R[:,1]-1e-9).sum()}")
