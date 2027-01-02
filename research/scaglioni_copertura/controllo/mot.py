import sys,os,warnings; warnings.filterwarnings("ignore"); sys.dont_write_bytecode=True
R="/home/user/radar"; sys.path.insert(0,R); os.chdir(R)
import numpy as np, pandas as pd
import radar.data as D
from radar import weekly as W
from radar.features import build_features
H=os.path.dirname(os.path.abspath(__file__))
def frames():
    p=H+"/fr.pkl"
    if os.path.exists(p): return pd.read_pickle(p)
    ft=build_features(D.load_all()); ft=ft[ft.close.notna()&(ft.index<="2027-01-01")]
    old=pd.read_csv(R+"/research/w32_ufficiale/f_lungo.csv.gz",index_col=0,parse_dates=True)
    c=["open","high","low","close","pf14z","funding"]
    fl=pd.concat([old.loc[old.index<ft.index[0],c],ft[c]]).sort_index()
    for k in ("pf14z","funding"): fl[k]=ft[k].reindex(fl.index).fillna(old[k].reindex(fl.index))
    pd.to_pickle((fl,ft[c]),p); return fl,ft[c]
# contabilita' a flussi: cash in $ , q posizione, h copertura; equity = cash + (q+h)*C
def run(f,start,var="W",fs=.001,fp=.0005,sl=.001,fund=True,w=None,cap=60000.):
    w=W.weekly_bars(f) if w is None else w
    sig={d:r for d,r in zip(w.index,w.to_dict("records"))}
    ix=f.index;O,Hi,L,C=(f[k].to_numpy(float) for k in("open","high","low","close"))
    F=f.funding.fillna(0).to_numpy(float)*(1 if fund else 0)
    t0=ix.searchsorted(pd.Timestamp(start)); cash=cap;q=h=0.;s=0;ordn=None;T=[];eq=[]
    def tr(dq,px,fee):   # esegue dq a px grezzo
        nonlocal cash
        p=px*(1+sl*np.sign(dq)); cash-=dq*p+abs(dq)*p*fee; return p
    for i in range(t0,len(ix)):
        o,hi,lo,c=O[i],Hi[i],L[i],C[i]
        if ordn:
            k,a=ordn; ordn=None
            if k=="x":
                tr(-q-h,o,fee) if not h else (tr(-q,o,fee),tr(-h,o,fp)); q=h=0;P.update(i1=i,xp=o,pnl=cash/P["e0"]-1,why=a[0]);T.append(P);s=0
            else:
                s,k0=a;atr=k0["atr"];ex=min(1,.25/(2.5*atr/k0["close"]));fee=fs if s>0 else fp
                P=dict(i0=i,s=s,e0=cash,ex=ex,d=ix[i]);ep=o*(1+sl*s);N=ex*cash;best=o;ca=atr;stop=k0["close"]-s*2.5*atr
                n={"E1":3,"E5":2}.get(var,1); dq=s*N/n/ep;tr(dq,o,fee);q=dq;q0=q
                sched=[i+2,i+4] if var=="E1" else [];addlev=ep+s*.5*atr if var=="E5" else None
                tp=[ep+s*2.5*atr*m for m in({"U2":[1],"U3":[1,2]}.get(var,[]))];frac={"U2":.5,"U3":1/3}.get(var)
                hd=False;hn=False
        if s:
            if i in sched: dq=s*N/n/(o*(1+sl*s));tr(dq,o,fee);q+=dq
            if hn: h=-.5*q;tr(h,o,fp);hn=False
            tl=best-s*2.5*ca;stop=max(stop,tl) if s>0 else min(stop,tl)
            bad,good=(lo,hi) if s>0 else(hi,lo); hit=(bad<=stop) if s>0 else(bad>=stop)
            if var=="B4":
                lv=ep*(1-.05*s);touch=s*(bad-lv)<=0;back=s*(good-ep)>=0
                worse=lambda x:min(o,x) if s>0 else max(o,x)
                if hit:
                    if not h and touch and s*(worse(lv)-worse(stop))>0: h=-q;tr(h,worse(lv),fp)
                elif h and back:
                    x=max(o,ep) if s>0 else min(o,ep);tr(-h,x,fp);h=0
                    if s*(c-lv)<=0:h=-q;tr(h,lv,fp)
                elif not h and touch:
                    h=-q;tr(h,worse(lv),fp)
                    if s*(c-ep)>=0:tr(-h,ep,fp);h=0
            if hit:
                x=min(o,stop) if s>0 else max(o,stop)
                tr(-q,x,fee); 
                if h: tr(-h,x,fp)
                q=h=0;P.update(i1=i,xp=x,pnl=cash/P["e0"]-1,why="stop");T.append(P);s=0
            else:
                while tp and s*(good-tp[0])>=0:
                    x=max(o,tp[0]) if s>0 else min(o,tp[0]);d=-frac*q0;tr(d,x,fee);q+=d;tp.pop(0)
                cash-=((q if s<0 else 0)+h)*c*F[i]
                best=max(best,c) if s>0 else min(best,c)
                if addlev and i<=P["i0"]+27 and s*(c-addlev)>=0: sched=[i+1];addlev=None
                if var=="B1" and not hd and s*(c/ep-1)>=.2: hd=hn=True
        eq.append(cash+(q+h)*c)
        if ix[i].dayofweek==6 and ix[i] in sig:
            k0=sig[ix[i]]
            if s:
                ca=k0["atr"]
                if s*(k0["close"]-k0["ema21"])<0: ordn=("x",("ema",))
                elif k0["dist_long" if s>0 else "dist_short"]: ordn=("x",("dist",))
            elif k0["long"]: ordn=("e",(1,k0))
            elif k0["short"]: ordn=("e",(-1,k0))
    op=None
    if s: op=dict(P,i1=len(ix)-1,pnl=(eq[-1]-abs(q)*c*fee-abs(h)*c*fp)/P["e0"]-1,open=True)
    return pd.Series(eq,ix[t0:]),T+([op] if op else [])
# BTC posseduti: n monete; ritorna equity. periods da trades
def poss(f,start,T,quota=1.,mode="short",settle="btc",fund=True,fs=.001,fp=.0005,sl=.001,cap=60000.,marg=0.,fmult=1.,rib=None,extra=0.):
    """marg: quota del capitale tenuta in contanti come margine all'inizio e ricostituita a ogni apertura (BTC venduti/comprati).
    rib: se lo short perde piu' di rib dall'ultimo regolamento si regola vendendo BTC. extra: costo annuo sul nozionale coperto"""
    ix=f.index;O,C=f.open.to_numpy(float),f.close.to_numpy(float);F=f.funding.fillna(0).to_numpy(float)*fund*fmult
    hi=f.high.to_numpy(float)
    t0=ix.searchsorted(pd.Timestamp(start));n=cap/O[t0];cash=0.;h=0.;eq=[];ev={}
    for t in T:
        if t["s"]==(-1 if mode=="short" else 1):
            ev.setdefault(t["i0"],[]).append(("on" if mode=="short" else "off",O[t["i0"]]))
            if not t.get("open"): ev.setdefault(t["i1"],[]).append(("off" if mode=="short" else "on",t["xp"]))
    def spot(usd,px):
        nonlocal n,cash
        if usd>0: n+=usd/(px*(1+fs+sl))
        else: n+=usd/(px*(1-fs-sl))
        cash-=usd
    def on(px):
        nonlocal h,cash
        if marg: spot(cash-marg*(n*px+cash),px)
        h=-quota*n;p=px*(1-sl);cash+=-h*p-(-h)*p*fp
    def off(px):
        nonlocal h,cash
        p=px*(1+sl);cash+=h*p-(-h)*p*fp;h=0
        if settle=="btc": spot(cash,px)
    if mode!="short": on(O[t0])
    for i in range(t0,len(ix)):
        for k,px in ev.get(i,[]): (on if k=="on" else off)(px)
        if h:
            cash-=h*C[i]*F[i]+(-h)*C[i]*extra/365
            net=cash+h*C[i]          # contante libero (negativo = debito)
            if rib is not None and net<-rib*n*C[i]: spot(net,C[i]); h2=-quota*n; d=h2-h; cash-=d*C[i]*(1+sl)+abs(d)*C[i]*fp; h=h2
        eq.append(n*C[i]+cash+h*C[i])
    return pd.Series(eq,ix[t0:])
def dd(e,c0=60000.): x=np.r_[c0,np.asarray(e)];return (x/np.maximum.accumulate(x)-1).min()
def ret(e,c0=60000.): x=np.r_[c0,np.asarray(e)];return x[1:]/x[:-1]-1
def cagr(r,y=365.25): return np.prod(1+r)**(y/len(r))-1
def ddr(r): x=np.cumprod(np.r_[1,1+r]);return (x/np.maximum.accumulate(x)-1).min()
def pari(a,b):   # bisezione mia
    da,db=ddr(a),ddr(b); x,t=(a,db) if da<db else (b,da); l,u=0.,1.
    for _ in range(40):
        m=(l+u)/2; l,u=(m,u) if ddr(m*x)>t else (l,m)
    return (cagr(l*a)-cagr(b),l,1.) if da<db else (cagr(a)-cagr(l*b),1.,l)
