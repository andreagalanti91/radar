e0,T=run(fl,"2021-03-25",w=w)
def B(thr,bm=5,sp=.04,vm=1.):   # overlay a flussi: quantita' come W3.2, scalata col conto
    r=ret(e0);f=1.;out=np.empty(len(r));pos={}
    eqv=60000.;j=0;o=None;pc=nc=0.
    for t in T: pos[t["i0"]]=t
    cur=None;e=[];val=0.
    base=np.r_[60000,e0.to_numpy()];scale=1.;cash=0.
    for i in range(i0,len(O)):
        if i in pos: cur=pos[i];hit=thr is None
        if cur is not None:
            s=cur["s"];last=(i==cur["i1"] and not cur.get("open"));px=cur["xp"] if last else O[i]
            q=abs(cur["ex"]*cur["e0"]/(O[cur["i0"]]*(1+.001*s)))*scale
            if o and (last or i>=o[3]):
                v=bl(o[0],px,o[1],(o[3]-i)/365,dv[i-1]*vm+bm/100);cash+=o[2]*(v*(1 if i>=o[3] else 1-sp)-(px*.0003 if v>0 else 0));o=None
            if not last and o is None and hit:
                t="P" if s>0 else "C";K=O[i]*(1-.1*s);v=bl(t,O[i],K,30/365,dv[i-1]*vm+bm/100);o=(t,K,q,i+30);cash-=q*(v*(1+sp)+O[i]*.0003)
            if thr and s*(C[i]/(O[cur["i0"]]*(1+.001*s))-1)>=thr: hit=True
            if last: 
                tot=base[i-i0+1]*scale+cash;scale=tot/base[i-i0+1];cash=0;cur=None
        val=o[2]*bl(o[0],C[i],o[1],(o[3]-i-1)/365,dv[i]*vm+bm/100) if o else 0
        e.append(base[i-i0+1]*scale+cash+val)
    return pd.Series(e,ix[i0:])
