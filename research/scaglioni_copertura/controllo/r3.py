# calibrazione: dati sintetici sotto H0 (blocchi scambiati a caso), p come nello studio
from r2 import *
rng=np.random.default_rng(int(sys.argv[2]));v=sys.argv[1]
r=ret(S[v,"18"][0]);b=ret(S["BTC" if v[0]=="A" else "W","18"][0]);d,wa,wb=pari(r,b);r=wa*r;b=wb*b;T=len(r);P=[]
for _ in range(120):
    p=pos(rng,T,1)[0];z=np.repeat(rng.random(-(-T//91))<.5,91)[:T];a1=np.where(z,r[p],b[p]);b1=np.where(z,b[p],r[p])
    P.append(np.mean(boot(a1,b1,200,rng)<=0))
P=np.array(P);print(v,"H0: quota p<=.05",np.mean(P<=.05),"p<=.10",np.mean(P<=.1),"p<=.25",np.mean(P<=.25),"mediana",np.median(P),"p>=.9",np.mean(P>=.9))
