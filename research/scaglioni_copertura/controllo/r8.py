from mot import *
exec(open(H+"/o6.py").read()); exec(open(H+"/o6b.py").read())
from r2 import boot,swap
print("== opzioni tarate sui prezzi veri (put20 +2, put10 -2, call30 +2,5; mezzo spread 2%)")
V={"A4":[("P",-.2,2,1)],"A5":[("P",-.1,-2,1)],"A6":[("P",-.2,2,1),("C",.3,2.5,-1)]}
rng=np.random.default_rng(3)
for v,l in V.items():
    e=A(l,sp=.02);r,b=ret(e),ret(btc);x=boot(r,b,600,rng);print(v,f"{e.iloc[-1]:,.0f} calo {100*dd(e):.1f}% d={100*pari(r,b)[0]:+.1f} p={np.mean(x<=0):.2f} 2026 {100*(e[:'2026-12-31'].iloc[-1]/e['2025-12-31']-1):+.1f}%")
    D=[];I=i0
    for s in range(0,91,13):
        i0=I+s;bb=pd.Series(C[i0:]/O[i0]*60000,ix[i0:]);D.append(round(100*pari(ret(A(l,sp=.02)),ret(bb))[0],1))
    i0=I;print("   spostando la data dei rinnovi di 13 giorni:",D)
for v,th in(("B2",None),("B3",.2)):
    e=B(th,bm=-2,sp=.02);r,b=ret(e),ret(e0);x=boot(r,b,600,rng);print(v,f"{e.iloc[-1]:,.0f} calo {100*dd(e):.1f}% d={100*pari(r,b)[0]:+.1f} p={np.mean(x<=0):.2f}")
print("== interpretazioni alternative")
S=pd.read_pickle(H+"/S.pkl");W0=ret(S["W","18"][0]);b18=ret(S["BTC","18"][0]);src=open(H+"/mot.py").read()
def alt(n,old,new,v):
    assert old in src; g={"__file__":H+"/mot.py"};exec(src.replace(old,new),g);o=[]
    for f,s,k in((fl,"2018-01-01","18"),(ft,"2021-01-01","21")): a,_=g["run"](f,s,v);o.append(100*pari(ret(a),ret(S["W",k][0]))[0]);
    a=ret(g["run"](fl,"2018-01-01",v)[0]);print(n,f"d18 {o[0]:+.1f} d21 {o[1]:+.1f} p={np.mean(boot(a,W0,600,rng)<=0):.2f}",flush=True)
alt("B1 copertura tolta se il guadagno torna <20% (riapribile)",'if var=="B1" and not hd and s*(c/ep-1)>=.2: hd=hn=True','if var=="B1":\n                    if not h and s*(c/ep-1)>=.2: hn=True\n                    elif h and s*(c/ep-1)<.2: tr(-h,c,fp);h=0',"B1")
alt("E5 senza scadenza","i<=P[\"i0\"]+27 and ","","E5")
alt("U2 livello dalla chiusura del segnale","tp=[ep+","tp=[k0['close']+","U2")
alt("U3 livello dalla chiusura del segnale","tp=[ep+","tp=[k0['close']+","U3")
alt("B4 una sola copertura per operazione",'elif not h and touch:','elif not h and touch and not hd:\n                    hd=True',"B4")
K=dict(fs=.001,fp=.001,sl=0.);T0=S["W","18"][1];w1=W.weekly_bars(fl)
r0=ret(run(fl,"2018-01-01",w=w1,**K)[0])
for v in("U3","B1","B4"): a=ret(run(fl,"2018-01-01",v,w=w1,**K)[0]);print(v,"costi 0,1%: p",np.mean(boot(a,r0,1000,rng)<=0))
for n,k in(("costi 0,1%",K),("contanti",dict(settle="usd")),("funding zero",dict(fund=False))):
    a=ret(poss(fl,"2018-01-01",T0,1.,"nl",**k));print("A3",n,"p",np.mean(boot(a,b18,1000,rng)<=0),flush=True)
a=ret(S["A3","18"][0])
for LL in(30,182): print("A3 blocchi",LL,"p",np.mean(boot(a,b18,1000,rng,LL)<=0))
OO,CC=fl.open.to_numpy(),fl.close.to_numpy();t0=fl.index.get_loc("2018-01-01");z=[]
for g in range(t0,len(fl)-364):
    o,c=OO[g:g+365],CC[g:g+365];k=np.arange(365);q=(k%7==0)&(k//7<52);u=np.cumsum(q*60000/52/o/1.002001);e=60000-60000*np.cumsum(q)/52+u*c;f=60000/o[0]/1.002001*c;z.append((e[-1],f[-1],dd(e),dd(f)))
z=np.array(z);print("DCA 1 anno",len(z),"mediane",np.median(z,0).round(2),"DCA>subito",np.mean(z[:,0]>z[:,1]).round(3))
