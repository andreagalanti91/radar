import mio, numpy as np, pandas as pd, pickle
out=pickle.load(open("out.pkl","rb"))
base={c:mio.sim(c) for c in ("BTC18","BTC21","ETH21")}
# 1) cosa fa scattare FLOW: il flusso o l'attivazione a +15%?
print("camp segnale lato | attivazione(+15% chiusura) | uscita FLOW | giorni dall'attivazione | striscia contro al segnale | mov uscita% | MFE% | mov finale W3.2% | meta' meglio del resto?")
tot=same=0
for c in ("BTC18","ETH21"):
    asset,lungo,start,end=mio.CAMP[c]; f=mio.frame(asset,lungo,end); a,b,lf=mio.seg_flow(f,asset,14); C=f["close"].to_numpy(); ix=f.index
    for t0,t in zip(base[c]["ops"],out[("FLOW senza F0",c)]["ops"]):
        fl=[x for x in t["fills"] if x[3]=="flow"]
        if not fl: continue
        s=t["s"]; best=None; ia=None
        for i in range(t["i0"],t["i1"]+1):
            best=C[i] if best is None else (max(best,C[i]) if s>0 else min(best,C[i]))
            if (best/t["p0"]-1)*s>=0.15: ia=i; break
        ie=ix.get_loc(pd.Timestamp(fl[0][0])); isig=ie-1
        x=(lf<0) if s>0 else (lf>0); k=0; j=isig
        while j>=0 and x.iloc[j]: k+=1; j-=1
        mvf=(fl[0][1]/t["p0"]-1)*s*100; mvw=(t0["exit_px"]/t0["p0"]-1)*s*100
        tot+=1; same+= (isig==ia)
        print(c,t["signal"],"L" if s>0 else "S","|",ix[ia].date(),"|",fl[0][0],"|",isig-ia,"|",k,"|",round(mvf,1),"|",round(t["mfe"]*100,1),"|",round(mvw,1),"|","si" if mvf>mvw else "NO")
print("uscite FLOW scattate il giorno stesso dell'attivazione (flusso gia' contro da >=14 g):",same,"su",tot)
# 2) controllo: meta' venduta N giorni dopo l'attivazione, senza alcun dato di flusso
def ritardo(c,N,att=0.15):
    asset,lungo,start,end=mio.CAMP[c]; f=mio.frame(asset,lungo,end); C=f["close"].to_numpy(); arr=np.zeros(len(f),bool)
    for t in base[c]["ops"]:
        s=t["s"]; best=None
        for i in range(t["i0"],t["i1"]+1):
            best=C[i] if best is None else (max(best,C[i]) if s>0 else min(best,C[i]))
            if (best/t["p0"]-1)*s>=att:
                if i+N<=t["i1"]-1: arr[i+N]=True
                break
    return mio.sim(c,flow=(0,att,0.5),sig=(arr,arr))
W={c:mio.met(base[c]["eq"]) for c in base}
print("\nmeta' venduta N giorni dopo la prima chiusura >= +15% (nessun dato): rapporto capitale su W3.2 e DD")
for N in (0,3,7,14,21,30,45,60):
    r={c:mio.met(ritardo(c,N)["eq"]) for c in base}
    print(f"N={N:2d}: "+" | ".join(f"{c} {r[c][0]/W[c][0]:.3f} (DD {r[c][1]:.1f})" for c in base))
print("FLOW senza F0: "+" | ".join(f"{c} {mio.met(out[('FLOW senza F0',c)]['eq'])[0]/W[c][0]:.3f}" for c in base))
# 3) placebo proprio: stesso insieme di operazioni toccate da FLOW, giorno a caso fra attivazione e fine operazione (corsa continua)
rng=np.random.default_rng(7); res={c:[] for c in base}
info={}
for c in base:
    asset,lungo,start,end=mio.CAMP[c]; f=mio.frame(asset,lungo,end); C=f["close"].to_numpy(); L=[]
    for t,tv in zip(base[c]["ops"],out[("FLOW senza F0",c)]["ops"]):
        if not any(x[3]=="flow" for x in tv["fills"]): continue
        s=t["s"]; best=None
        for i in range(t["i0"],t["i1"]+1):
            best=C[i] if best is None else (max(best,C[i]) if s>0 else min(best,C[i]))
            if (best/t["p0"]-1)*s>=0.15: L.append((i,t["i1"]-1)); break
    info[c]=(len(f),L)
for _ in range(300):
    for c in base:
        n,L=info[c]; arr=np.zeros(n,bool)
        for a,b in L: arr[rng.integers(a,max(a,b)+1)]=True
        res[c].append(mio.met(mio.sim(c,flow=(0,0.15,0.5),sig=(arr,arr))["eq"])[0]/W[c][0])
print("\nplacebo proprio (300 estrazioni; stesse operazioni toccate, giorno a caso fra attivazione e fine): rapporto capitale su W3.2")
for c in base:
    x=np.array(res[c]); v=mio.met(out[("FLOW senza F0",c)]["eq"])[0]/W[c][0]
    print(c,"FLOW",round(v,3),"placebo mediana",round(np.median(x),3),"5-95%",np.round(np.quantile(x,[.05,.95]),3),"p =",round((1+(x>=v).sum())/(1+len(x)),3),"| quota placebo > 1:",round((x>1).mean(),2))
