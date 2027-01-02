# bootstrap mio, p centrato, scambio di blocchi, calibrazione sotto H0
from mot import *
import sys
S=pd.read_pickle(H+"/S.pkl")
def dds(Rr): x=np.cumprod(1+Rr,1); m=np.maximum(np.maximum.accumulate(x,1),1);return (x/m-1).min(1)
def PD(A,B,it=13):
    a,b=dds(A),dds(B);k=a<b; X=np.where(k[:,None],A,B);t=np.where(k,b,a);l=np.zeros(len(A));u=np.ones(len(A))
    for _ in range(it):
        m=(l+u)/2;g=dds(m[:,None]*X)>t;l=np.where(g,m,l);u=np.where(g,u,m)
    y=365.25/A.shape[1];C=lambda X:np.exp(np.log1p(X).sum(1)*y)-1
    X=l[:,None]*X
    return np.where(k,C(X)-C(B),C(A)-C(X))
def pos(rng,T,n,L=91): s=rng.integers(0,T,(n,-(-T//L)));return ((s[:,:,None]+np.arange(L))%T).reshape(n,-1)[:,:T]
def boot(a,b,n,rng,L=91): return np.concatenate([PD(a[p],b[p]) for p in (pos(rng,len(a),min(200,n-j),L) for j in range(0,n,200))])
def swap(a,b,n,rng,L=91):  # H0: variante e riferimento (a pari calo) scambiabili blocco per blocco
    k=-(-len(a)//L);o=[]
    for j in range(0,n,200):
        z=np.repeat(rng.random((200,k))<.5,L,1)[:,:len(a)];o.append(PD(np.where(z,a,b),np.where(z,b,a)))
    return np.concatenate(o)
if __name__=="__main__":
    rng=np.random.default_rng(7)
    for v in sys.argv[1:]:
        r=ret(S[v,"18"][0]);b=ret(S["BTC" if v[0]=="A" else "W","18"][0]);d,wa,wb=pari(r,b)
        x=boot(r,b,2000,rng);s=swap(wa*r,wb*b,2000,rng)
        print(f"{v} d={100*d:+.1f} p_studio={np.mean(x<=0):.4f} p_centrato={np.mean(x-d>=d):.4f} mediana boot={100*np.median(x):+.1f} IC {100*np.quantile(x,.025):.0f}/{100*np.quantile(x,.975):.0f} p_scambio={np.mean(s>=d-1e-12):.4f} | sd H0 {100*s.std():.1f}",flush=True)
