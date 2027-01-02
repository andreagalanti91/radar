from mot import *
fl,ft=frames(); w1,w2=W.weekly_bars(fl),W.weekly_bars(ft)
st=pd.read_csv(R+"/research/scaglioni_copertura/conti_giornalieri.csv.gz",index_col=0,parse_dates=True)
pr=pd.read_csv(R+"/research/scaglioni_copertura/prove.csv").set_index("prova")
S={}
for k,(f,s,w) in {"18":(fl,"2018-01-01",w1),"21":(ft,"2021-01-01",w2)}.items():
    e0,T0=run(f,s,w=w); S["W",k]=(e0,T0)
    b=f.close[s:]/f.open[s:].iloc[0]*60000; S["BTC",k]=(b,[])
    for v in("E1","E5","U2","U3","B1","B4"): S[v,k]=run(f,s,v,w=w)
    for v,m in(("A1","short"),("A3","nl")): S[v,k]=(poss(f,s,T0,1.,m),[])
pd.to_pickle(S,H+"/S.pkl")
for v in("W","BTC","E1","E5","U2","U3","B1","B4","A1","A3"):
    o=[v]
    for k in("18","21"):
        e,T=S[v,k];r=ret(e);o+=[f"{e.iloc[-1]:,.0f} {100*cagr(r):.1f}% {100*dd(e):.1f}%"]
        ref=S["BTC" if v[0]=="A" else "W",k][0]
        if v not in("W","BTC"): d=pari(r,ret(ref));o+=[f"d={100*d[0]:+.2f} q={d[1]:.2f}/{d[2]:.2f}"]
    e,T=S[v,"18"];y=e["2025-12-31":];TT=[t for t in T if t.get("i1")>=fl.index.get_loc("2026-01-01")]
    o+=[f"2026: {60000*y.iloc[-1]/y.iloc[0]:,.0f} dd {100*(y/y.cummax()-1).min():.1f}% n={len(TT)} win={sum(t['pnl']>0 for t in TT)}", f"n={len(T)} win={np.mean([t['pnl']>0 for t in T]) if T else 0:.3f}"]
    c={"W":"W3.2"}.get(v,v);o+=[f"scarto max vs studio {abs(st[c]-e).max():.2f}$"]
    print(" | ".join(o))
for t in S["W","18"][1]: print(t["d"].date(),t["s"],round(t["ex"],2),f"{100*t['pnl']:+.1f}",t.get("why"),fl.index[t["i1"]].date())
e=S["W","18"][0];x=e/np.maximum.accumulate(np.r_[60000,e])[1:]-1;i=x.idxmin();print("calo max W3.2",i.date(),"dal picco",e[:i].idxmax().date())
