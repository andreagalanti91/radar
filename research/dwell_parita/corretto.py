import sys, json, numpy as np; A=int(sys.argv[1])
import motore as M
M.estendi(); z=M.h.Mon("BTC"); off,lv,_=z.D.fonte(False)
for k in [k for k in sys.modules if k=="radar" or k.startswith("radar.")]: del sys.modules[k]
sys.path.insert(0,"/tmp/claude-0/s/531790966300/scratchpad/wt"); from radar import infraday as I
MM=60_000; g0=int(z.g0.value//86_400_000_000_000); Y=np.flatnonzero(z.anno==A); i0=max(Y[0]-2881,0); i1=min(Y[-1]+1+14400,len(z.C)); t=(g0*1440+np.arange(i0,i1))*MM; K=np.c_[t,z.O[i0:i1],z.H[i0:i1],z.L[i0:i1],z.C[i0:i1]]
L=lambda g: lv[off[g-g0]:off[g-g0+1]].tolist()
out={}
for n in ("nuovo",):
    st=I.vuoto(); st["avvio"]=int(t[0]); st["visto"]=int(t[1440]); I.avanza(st,K,L)
    out[n]=[[c["entrata"],c["uscita"],c["d"],c["px"],c["r"],c["peggio"],c["quota"],c["perche"],c["px_uscita"]] for c in st["chiuse"] if z.anno[c["entrata"]//MM-g0*1440]==A]
json.dump(out,open(f"/tmp/claude-0/s/531790966300/scratchpad/nuo_{A}.json","w")); print(A,len(out["nuovo"]))
