# opzioni con codice mio (A4,A5,A6 su BTC posseduti; B2/B3 su W3.2 con premio in cash flow), griglia su bump, spread; U4/U1 dai conti dello studio
from mot import *
import math
class norm: cdf=staticmethod(lambda x:.5*(1+math.erf(x/2**.5)))
fl,ft=frames();S=pd.read_pickle(H+"/S.pkl");w=W.weekly_bars(fl)
dv=pd.read_csv(R+"/research/scaglioni_copertura/dati/dvol_btc_1d.csv",index_col=0,parse_dates=True)["close"].reindex(fl.index).to_numpy()/100
O,C=fl.open.to_numpy(),fl.close.to_numpy();i0=fl.index.get_loc("2021-03-25");ix=fl.index
def bl(t,F,K,T,v):
    if T<=0:return max(0,(K-F) if t=="P" else F-K)
    s=v*T**.5;d=np.log(F/K)/s+s/2;c=F*norm.cdf(d)-K*norm.cdf(d-s);return c if t=="C" else c-F+K
def A(legs,bm=1,sp=.04,g=91,vm=1.):
    n=60000/O[i0];L=None;e=[]
    for i in range(i0,len(O)):
        if L is None or i>=exp:
            x=0
            if L: x=sum(n*(s*bl(t,O[i],K,0,1)-(O[i]*.0003 if bl(t,O[i],K,0,1)>0 else 0)) for t,K,b,s in L)
            n+=x/(O[i]*(1.002 if x>0 else .998));exp=i+g
            L=[(t,O[i]*(1+m),b*bm/100,s) for t,m,b,s in legs]
            c=sum(s*bl(t,O[i],K,g/365,dv[i-1]*vm+b)*(1+s*sp)+O[i]*.0003 for t,K,b,s in L)
            n=n*O[i]*.998/(O[i]*.998+c) if c>0 else n*O[i]*1.002/(O[i]*1.002+c)
        e.append(n*(C[i]+sum(s*bl(t,C[i],K,(exp-i-1)/365,dv[i]*vm+b) for t,K,b,s in L)))
    return pd.Series(e,ix[i0:])
btc=pd.Series(C[i0:]/O[i0]*60000,ix[i0:])
V={"A4":[("P",-.2,8,1)],"A5":[("P",-.1,5,1)],"A6":[("P",-.2,8,1),("C",.3,0,-1)]}
for v,l in V.items():
    for n,k in(("base",{}),("skew 0",dict(bm=0)),("skew0 spread0",dict(bm=0,sp=0)),("DVOL x0,9 skew0 spread0",dict(bm=0,sp=0,vm=.9))):
        e=A(l,**k);print(v,n,f"{e.iloc[-1]:,.0f} calo {100*dd(e):.1f}% d={100*pari(ret(e),ret(btc))[0]:+.1f}")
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
for v,th in(("B2",None),("B3",.2)):
    for n,k in(("base",{}),("skew 0",dict(bm=0)),("skew0 spread0",dict(bm=0,sp=0)),("DVOL x0,9 skew0 spread0",dict(bm=0,sp=0,vm=.9))):
        e=B(th,**k);print(v,n,f"{e.iloc[-1]:,.0f} calo {100*dd(e):.1f}% d={100*pari(ret(e),ret(e0))[0]:+.1f}")
st=pd.read_csv(R+"/research/scaglioni_copertura/conti_giornalieri.csv.gz",index_col=0,parse_dates=True)
b=ret(S["W","18"][0]);c=st.index;T0=S["W","18"][1]
for v in("U1","U4","U2","U3","B1","E1","E3","E6","B4"):
    a=ret(st[v]);f=lambda m:round(100*pari(a[m],b[m])[0],1);y=a.copy();t=[t for t in T0 if str(t["d"].date())=="2019-05-13"][0];k=fl.index.get_loc("2018-01-01");y[t["i0"]-k:t["i1"]-k+1]=b[t["i0"]-k:t["i1"]-k+1]
    lg=lambda m:round(float(np.log1p(a[m]).sum()-np.log1p(b[m]).sum()),2)
    print(v,"senza 2019-05-13:",round(100*pari(y,b)[0],1),"fino 2024:",f(c<"2025"),"2021-24:",f((c>="2021-01-05")&(c<"2025")),"2025-26:",f(c>="2025"),"| log var-W 18-20,21-24,25-26:",lg(c<"2021"),lg((c>="2021")&(c<"2025")),lg(c>="2025"),"| CAGR a pari VOL:",round(100*(cagr(a)-cagr(b*a.std()/b.std())),1))
