import mio, numpy as np, pandas as pd
base={c:mio.sim(c) for c in ("BTC18","ETH21")}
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
for N in (30,45):
    for att in (0.10,0.15,0.20):
        line=[]
        for c in base:
            r=ritardo(c,N,att); d=[]; n=0
            for a,b in zip(base[c]["ops"],r["ops"]):
                d.append(np.log((1+b["pnl"])/(1+a["pnl"]))); n+=any(x[3]=="flow" for x in b["fills"])
            d=np.sort(np.array(d))[::-1]
            e0,e1=base[c]["eq"],r["eq"]; k="2022-12-31"
            is_=(e1.loc[:k].iloc[-1]/e0.loc[:k].iloc[-1]); oos=(e1.iloc[-1]/e0.iloc[-1])/is_
            line.append(f"{c}: x{np.exp(d.sum()):.3f} uscite {n} meglio/peggio {(d>1e-4).sum()}/{(d<-1e-4).sum()} senza 2 migliori x{np.exp(d[2:].sum()):.3f} | fino 2022 x{is_:.3f} dal 2023 x{oos:.3f}")
        print(f"N={N} att={att:.2f} -> "+" || ".join(line))
