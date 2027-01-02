from mot import *
from r2 import boot,swap
fl,ft=frames();S=pd.read_pickle(H+"/S.pkl");b=ret(S["W","18"][0]);src=open(H+"/mot.py").read()
g={"__file__":H+"/mot.py"};exec(src.replace('if var=="B1" and not hd and s*(c/ep-1)>=.2: hd=hn=True','if var=="B1":\n                    if not h and s*(c/ep-1)>=.2: hn=True\n                    elif h and s*(c/ep-1)<.2: tr(-h,c,fp);h=0'),g)
e,T=g["run"](fl,"2018-01-01","B1");a=ret(e);rng=np.random.default_rng(11);c=e.index;d,wa,wb=pari(a,b)
print("B1 alternativa finale",round(e.iloc[-1]),"calo",round(100*dd(e),1),"d",round(100*d,1),"p",np.mean(boot(a,b,3000,rng)<=0),"scambio",np.mean(swap(wa*a,wb*b,2000,rng)>=d),"fino 2024",round(100*pari(a[c<"2025"],b[c<"2025"])[0],1))
k=c.get_loc("2018-01-01");i0=fl.index.get_loc("2018-01-01");o=[]
for t,u in zip(T,S["W","18"][1]):
    y=a.copy();i,j=t["i0"]-i0,t["i1"]-i0+1;y[i:j]=b[i:j];o.append((round(100*pari(y,b)[0],1),str(t["d"].date())))
print(sorted(o)[:3])
r=ret(S["A3","18"][0]);B=ret(S["BTC","18"][0]);print("A3 p 4000",np.mean(boot(r,B,4000,rng)<=0))
