from mot import *
fl,ft=frames(); w1,w2=W.weekly_bars(fl),W.weekly_bars(ft); s18,s21="2018-01-01","2021-01-01"
S=pd.read_pickle(H+"/S.pkl")
VV=("E1","E5","U2","U3","B1","B4")
print("== costi 0,1% tutto compreso (nessuno scivolamento): d 2018 / 2021 / diff 2026 / finale")
y26=lambda e:e[:"2026-12-31"].iloc[-1]/e["2025-12-31"]-1
K=dict(fs=.001,fp=.001,sl=0.)
e1,T1=run(fl,s18,w=w1,**K);e2,_=run(ft,s21,w=w2,**K);print("W",round(e1.iloc[-1]),round(100*dd(e1),1))
for v in VV:
    a,_=run(fl,s18,v,w=w1,**K);b,_=run(ft,s21,v,w=w2,**K)
    print(v,f"{a.iloc[-1]:,.0f} {100*pari(ret(a),ret(e1))[0]:+.1f} {100*pari(ret(b),ret(e2))[0]:+.1f} {100*(y26(a)-y26(e1)):+.1f}")
b18=S["BTC","18"][0];
for v,m in(("A1","short"),("A3","nl")):
    a=poss(fl,s18,T1,1.,m,**K);print(v,f"{a.iloc[-1]:,.0f} {100*pari(ret(a),ret(b18))[0]:+.1f}")
print("== d per variante senza le k operazioni piu' favorevoli, e senza 2025-26, e senza giorni 2018-20")
T0=S["W","18"][1];ix=fl.index;t0=ix.searchsorted(pd.Timestamp(s18))
for v in VV:
    a,b=ret(S[v,"18"][0]),ret(S["W","18"][0]);D=[]
    for t,u in zip(S[v,"18"][1],T0):
        i,j=t["i0"]-t0,max(t["i1"],u["i1"])-t0+1;D.append((np.prod(1+a[i:j])-np.prod(1+b[i:j]),i,j,t["d"].date()))
    D.sort(reverse=True);o=[]
    x=a.copy()
    for k in range(3): _,i,j,_=D[k];x[i:j]=b[i:j];o.append(f"{100*pari(x,b)[0]:+.1f}")
    # contributo di ciascuna operazione (toglila e guarda il d)
    lo=[]
    for g,i,j,dt in D: y=a.copy();y[i:j]=b[i:j];lo.append((round(100*pari(y,b)[0],1),str(dt)))
    c=ix[t0:]
    m=c<"2025-01-01";m2=c>="2021-01-05"
    print(v,"tolte 1/2/3:",o,"| fino al 2024:",f"{100*pari(a[m],b[m])[0]:+.1f}","| 2018-20:",f"{100*pari(a[c<'2021-01-01'],b[c<'2021-01-01'])[0]:+.1f}","| 2021-24:",f"{100*pari(a[(c>='2021-01-05')&m],b[(c>='2021-01-05')&m])[0]:+.1f}","| leave-one-out min:",sorted(lo)[:3],
      "| log finale var-W per periodo 18-20/21-24/25-26:",[round(float(np.log1p(a[q]).sum()-np.log1p(b[q]).sum()),2) for q in(c<"2021-01-01",(c>="2021-01-01")&m,~m)])
print("== A3")
b=ret(b18)
def A(n,**k):
    for s,f,T,B in((s18,fl,T0,b18),(s21,ft,S["W","21"][1],S["BTC","21"][0])):
        e=poss(f,s,T,1.,"nl",**k);d=pari(ret(e),ret(B));print(f"{n:<46}{s[:4]} {e.iloc[-1]:>12,.0f} {100*cagr(ret(e)):5.1f}% calo {100*dd(e):5.1f}% d={100*d[0]:+.1f} 2026 {100*y26(e):+.1f}%")
A("base");A("contanti",settle="usd");A("funding zero",fund=False);A("funding dimezzato",fmult=.5);A("contanti e funding zero",settle="usd",fund=False)
A("funding -? costo extra 3%/anno",extra=.03)
for mg in(.1,.2,.33,.5): A(f"margine {mg:.0%} in $, regola ogni +{mg*.5:.0%}",marg=mg,rib=mg*.5)
A("nessun margine in $, regola BTC ogni 10%",rib=.10)
# equivalente: vendere i BTC quando W3.2 non e' long (spot, 0.2%)
def sellall(f,s,T):
    O,C=f.open.to_numpy(float),f.close.to_numpy(float);i0=f.index.searchsorted(pd.Timestamp(s));c=60000*.998;e=[];k={}
    L=[t for t in T if t["s"]>0];n=0
    for i in range(i0,len(O)):
        for t in L:
            if t["i0"]==i:n=c/(O[i]*1.002);c=0
            if t["i1"]==i and not t.get("open"):c=n*t["xp"]*.998;n=0
        e.append(c+n*C[i])
    return pd.Series(e,f.index[i0:])
for s,f,T,B in((s18,fl,T0,b18),(s21,ft,S["W","21"][1],S["BTC","21"][0])):
    e=sellall(f,s,T);print("VENDERE i BTC quando W3.2 non e' long",s[:4],f"{e.iloc[-1]:,.0f} {100*cagr(ret(e)):.1f}% calo {100*dd(e):.1f}% d={100*pari(ret(e),ret(B))[0]:+.1f} 2026 {100*y26(e):+.1f}%")
    a=poss(f,s,T,1.,"nl");print("   A3 contro W3.2, pari calo",round(100*pari(ret(a),ret(S['W',s[2:4]][0]))[0],1))
fx=fl.copy();fx["funding"]=fx.funding.where(fx.index>="2020-01-01",.0001*3*.8);e=poss(fx,s18,T0,1.,"nl");print("con funding 2018-19 medio 0,024%/g",round(e.iloc[-1]),round(100*dd(e),1))
print("giorni con dato funding <2020:",int((fl.funding[:'2019-12-31']["2018":].fillna(0)!=0).sum()),"| funding medio annuo nei giorni di short A3 dal 2020:")
L=[t for t in T0 if t["s"]>0];sh=np.ones(len(fl),bool)
for t in L: sh[t["i0"]:t["i1"]]=False
q=pd.Series(fl.funding.fillna(0).to_numpy()[sh],ix[sh])["2018":];print((100*q.groupby(q.index.year).agg(["sum"])).round(1).T.to_string())
# peggior rialzo contro lo short fra i regolamenti
O,C,Hh=(fl[k].to_numpy(float) for k in("open","close","high"));st=t0;st_p=O[t0];g=[]
for t in L: g.append((Hh[st:t["i0"]].max()/st_p-1,ix[st].date()));st,st_p=t["i1"],t["xp"]
print("massimo rialzo contro lo short A3:",[(f"{100*x:.0f}%",str(d)) for x,d in sorted(g,reverse=True)[:6]])
a=ret(S["A3","18"][0]);c=ix[t0:]
for p0,p1 in(("2018","2020"),("2021","2022"),("2023","2024"),("2025","2026")):
    m=(c>=p0)&(c<str(int(p1)+1));print(p0,p1,f"log A3-BTC {np.log1p(a[m]).sum()-np.log1p(b[m]).sum():+.2f}")
