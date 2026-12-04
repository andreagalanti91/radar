import sys, time
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
import regole as R, pandas as pd, numpy as np
from radar import weekly as W
t=time.time()
for (a,p),rif in R.RIF.items():
    cx=R.contesto(a,p); R.L.setp(W)
    ref=W.simulate(cx["f"], start=R.PERIODI[(a,p)][1]); mio=R.simula(cx,R.W32)
    print(a,p,round(ref["equity"].iloc[-1]),round(mio["equity"].iloc[-1]),float((ref["equity"]-mio["equity"]).abs().max()),len(ref["trades"]),len(mio["trades"]))
print("t",time.time()-t)
t=time.time(); R.simula(R.contesto("BTC","OOS"),R.F0()); print("1 sim OOS",time.time()-t)
# OOS da flat vs continuo
for a in ("BTC","ETH"):
    for per in ("OOS","2021"):
        r=R.simula(R.contesto(a,per),R.W32)
        for t_ in R._tutte(r):
            if t_["entry"]>="2022-09-01" and t_["entry"]<"2023-07-01" or (t_.get("exit") or "9")>="2022-12-01" and t_["entry"]<"2023-01-10":
                print(a,per,t_["side"],t_["entry"],t_.get("exit"),t_["reason"],round(t_["pnl"]*100,1),round(t_["entry_px"]))
