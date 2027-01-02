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
