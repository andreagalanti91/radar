import mio, numpy as np, pandas as pd
pd.set_option("display.width",250)
P=pd.read_csv(__import__("pathlib").Path(__file__).resolve().parents[4].as_posix()+"/research/uscite/percorsi.csv"); print(P.campione.value_counts().to_dict(), P.groupby(["campione","periodo"]).size().to_dict())
rows=[]
for c,lab in (("BTC18","BTC dal 2018"),("ETH21","ETH dal 2021")):
    r=mio.sim(c); f=r["f"]; H,Lw,C,O=(f[k].to_numpy() for k in ("high","low","close","open")); pc=P[P.campione==lab].reset_index(drop=True)
    assert len(pc)==len(r["ops"]),(len(pc),len(r["ops"]))
    for t,(_,q) in zip(r["ops"],pc.iterrows()):
        s,p0=t["s"],t["p0"]; i0,i1=t["i0"],t["i1"]
        fav=np.array([(H[i]/p0-1) if s>0 else (1-Lw[i]/p0) for i in range(i0,i1+1)]); adv=np.array([(Lw[i]/p0-1) if s>0 else (1-H[i]/p0) for i in range(i0,i1+1)])
        cls=np.array([(C[i]/p0-1)*s for i in range(i0,i1+1)])
        if t["reason"]!="aperta":  # nel giorno di uscita conta solo fino al prezzo di uscita: approssimo escludendo estremi dopo l'uscita -> uso estremi fino al giorno prima + prezzo d'uscita
            ex=(t["exit_px"]/p0-1)*s; fav[-1]=max(ex,(O[i1]/p0-1)*s); adv[-1]=min(ex,(O[i1]/p0-1)*s)
        fin=(t["exit_px"]/p0-1)*s
        d=dict(camp=c[:3],per="IS" if t["signal"]<="2022-12-31" else "OOS",segnale=t["signal"],lato=s,mfe=fav.max(),mae=adv.min(),fin=fin,aperta=t["reason"]=="aperta",pnl=t["pnl"],
               d_mfe=abs(fav.max()*100-q.mfe_pct), d_fin=abs(fin*100-q.uscita_pct))
        for X in (.10,.20,.30,.50):
            k=np.argmax(fav>=X) if (fav>=X).any() else None
            d[f"t{int(X*100)}"]=k is not None
            if k is not None:
                after=adv[k+1:] if k+1<len(adv) else np.array([])
                d[f"t{int(X*100)}_sotto5"]=bool((after<0.05).any()) or fin<0.05; d[f"t{int(X*100)}_neg"]=bool((after<0).any()) or fin<0
                d[f"t{int(X*100)}_extra"]=fav[k:].max()-X
        for Y in (.05,.10,.15,.20):
            k=np.argmax(adv<=-Y) if (adv<=-Y).any() else None
            d[f"l{int(Y*100)}"]=k is not None
            if k is not None: d[f"l{int(Y*100)}_poi_pos"]=bool((cls[k:]>0).any()); d[f"l{int(Y*100)}_poi10"]=bool((fav[k+1:]>=0.10).any()) if k+1<len(fav) else False
        rows.append(d)
T=pd.DataFrame(rows); print("scarto max con percorsi.csv: mfe",T.d_mfe.max().round(2),"punti; uscita",T.d_fin.max().round(2),"punti; aperte:",T.aperta.sum())
print(T[T.d_mfe>0.6][["camp","segnale","mfe","d_mfe","d_fin"]])
T.to_pickle("T.pkl")
def grp(lab,m):
    X=T[m]; out=[]
    print(f"\n=== {lab} (n={len(X)}, chiuse in utile {int((X.fin>0).sum())}, pnl>0 {int((X.pnl>0).sum())})")
    for L in (10,20,30,50):
        Y=X[X[f"t{L}"]]; 
        if not len(Y): print(f"  toccato +{L}%: 0"); continue
        fn=Y.fin*100
        print(f"  toccato +{L}%: {len(Y)}/{len(X)} | esito finale mediana {fn.median():+.0f}% (min {fn.min():+.0f}, 25° {fn.quantile(.25):+.0f}, 75° {fn.quantile(.75):+.0f}, max {fn.max():+.0f}) | chiuse sotto +{L}%: {int((fn<L).sum())} | chiuse sotto +5%: {int((fn<5).sum())} | chiuse in perdita: {int((fn<0).sum())} | durante: tornate sotto +5% {int(Y[f't{L}_sotto5'].sum())}, sotto l'ingresso {int(Y[f't{L}_neg'].sum())} | salite di altri >=10 punti dopo il tocco: {int((Y[f't{L}_extra']>=0.10).sum())}")
    for L in (5,10,15,20):
        Y=X[X[f"l{L}"]]
        if not len(Y): print(f"  toccato -{L}%: 0"); continue
        fn=Y.fin*100
        print(f"  toccato -{L}%: {len(Y)}/{len(X)} | esito finale mediana {fn.median():+.0f}% (min {fn.min():+.0f}, max {fn.max():+.0f}) | chiuse in utile {int((fn>0).sum())} | chiuse meglio di -{L}%: {int((fn>-L).sum())} | poi una chiusura giornaliera sopra l'ingresso: {int(Y[f'l{L}_poi_pos'].sum())} | poi toccato +10%: {int(Y[f'l{L}_poi10'].sum())}")
grp("BTC IS 2018-2022",(T.camp=="BTC")&(T.per=="IS")); grp("BTC OOS 2023->",(T.camp=="BTC")&(T.per=="OOS")); grp("ETH IS 2021-2022",(T.camp=="ETH")&(T.per=="IS")); grp("ETH OOS 2023->",(T.camp=="ETH")&(T.per=="OOS")); grp("BTC tutte",T.camp=="BTC"); grp("ETH tutte",T.camp=="ETH"); grp("TUTTE (23+15)",T.camp!="")
