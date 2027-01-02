import pandas as pd, numpy as np
R='/home/user/radar/';D=R+'research/momentum_macro/dati/'
rd=lambda p,c='close':pd.read_csv(p,index_col=0,parse_dates=True)[c].astype(float).dropna()
s=pd.read_csv('mine.csv',index_col=0,parse_dates=True).iloc[:,0]
ff=rd(D+'DFF.csv.gz','DFF')['1985':].resample('D').ffill().reindex(pd.date_range('1985-01-01','2027-01-02')).ffill()
cs=(np.log1p(ff/36000)).cumsum().shift(1,fill_value=0)   # log cassa fino a inizio giorno
px=rd(R+'research/multi_asset/data/SPX.csv.gz');tr=rd(R+'research/multi_asset/data/SPXTR.csv.gz');f=rd(D+'SP500.csv.gz','SP500')
def ext(a,b):
    u=a.index.intersection(b.index).max();return pd.concat([a[:u],b[b.index>u]*a[u]/b[u]])
px2=ext(px,f);tr2=ext(tr,px2);i=tr2.index[0];SPX=pd.concat([px2[px2.index<i]*tr2[i]/px2[i],tr2])
b=rd(D+'btc_frame.csv.gz');bs=rd(R+'research/margini_w32/dati/bitstamp_btcusd_1d.csv.gz');BTC=pd.concat([bs[bs.index<b.index[0]],b])
def nxt(p,t):
    k=p.index.searchsorted(t,side='right');return (p.index[k],p.iloc[k]) if k<len(p) else (None,np.nan)
def fwd(p,h,start):
    o={}
    for t in s[start:].index:
        e=(t+pd.offsets.MonthEnd(h));a=nxt(p,t);c=nxt(p,e)
        if c[0] is None or (c[0]-e).days>7: continue
        o[t]=np.log(c[1]/a[1])-(cs[c[0]]-cs[a[0]])
    return pd.Series(o)
def trend(p):
    m=p.resample('ME').last();return (m>m.rolling(10).mean()).astype(float)
def ols(x,y,z=None):
    X=np.c_[np.ones(len(x)),x] if z is None else np.c_[np.ones(len(x)),x,z]
    return np.linalg.lstsq(X,y,rcond=None)[0][1]
def shift(x,y,z=None,mn=12):
    n=len(x);b0=ols(x,y,z);B=np.array([ols(np.roll(x,k),y,z) for k in range(mn,n-mn+1)])
    return b0,(1+(B>=b0-1e-12).sum())/(1+len(B)),len(B),B
def hac(x,y,L,z=None):
    X=np.c_[np.ones(len(x)),x] if z is None else np.c_[np.ones(len(x)),x,z]
    bb=np.linalg.lstsq(X,y,rcond=None)[0];u=(y-X@bb)[:,None]*X;S=u.T@u
    for l in range(1,L+1):
        G=u[l:].T@u[:-l];S+=(1-l/(L+1))*(G+G.T)
    iv=np.linalg.inv(X.T@X);se=np.sqrt((iv@S@iv)[1,1]);return bb[1],se
def boot(x,y,z,bl,n=4000,seed=1):
    r=np.random.default_rng(seed);T=len(x);k=-(-T//bl);o=[]
    for _ in range(n):
        q=((r.integers(0,T,k)[:,None]+np.arange(bl))%T).ravel()[:T];o.append(ols(x[q],y[q],None if z is None else z[q]))
    return np.array(o)
if __name__=='__main__':
    from statistics import NormalDist as ND
    class norm: cdf=staticmethod(lambda v:ND().cdf(float(v)));ppf=staticmethod(lambda v:ND().inv_cdf(v))
    T=pd.read_csv(R+'research/momentum_macro/p_mercati.csv').set_index('prova')
    print('prova n b p nsp | b_studio p_studio | SE_shift HAC_b/se p | boot IC95 p(b<=0) | MDE 80% a .05 e a .05/14')
    for n,p,h,st,tt in (('M1',SPX,3,'1986-01-31',0),('M2',SPX,6,'1986-01-31',0),('M3',SPX,12,'1986-01-31',0),('M7',BTC,3,'2014-01-31',0),('M8',BTC,6,'2014-01-31',0),('M9',BTC,12,'2014-01-31',0),('M10',SPX,6,'1986-01-31',1),('M11',BTC,6,'2014-01-31',1)):
        y=fwd(p,h,st);x=s[y.index].to_numpy();z=trend(p)[y.index].to_numpy() if tt else None;yy=y.to_numpy()
        b0,pv,k,B=shift(x,yy,z);hb,se=hac(x,yy,int(1.5*h)+1,z);bo=boot(x,yy,z,max(12,2*h));sd=B.std()
        t=hb/se;pw=lambda e,a:1-norm.cdf(norm.ppf(1-a)-e/sd)
        print(n,len(x),round(b0,4),round(pv,4),k,'|',T.b[n],T.p[n],'| sd',round(sd,3),'t',round(t,2),'p',round(1-norm.cdf(t),3),'| IC',np.quantile(bo,[.025,.975]).round(3),round((bo<=0).mean(),3),
          '| MDE',round(sd*(1.645+.842),3),round(sd*(norm.ppf(1-.05/14)+.842),3),'pot. se vero=oss',round(pw(b0,.05),2),round(pw(b0,.05/14),3),'pot. BTC se 0.25/0.5',round(pw(.25,.05),2),round(pw(.5,.05),2),'pmin',round(1/(1+k),4),'x14',round(14/(1+k),3),'IC90 alto',round(b0+1.645*sd,3))
        if n in('M2','M8','M10'):
            print('   sensibilita spostamento min 24:',round(shift(x,yy,z,24)[1],3),' non sovrapposti (media dei',h,'sfasamenti) b:',np.round([ols(x[j::h],yy[j::h],None if z is None else z[j::h]) for j in range(h)],3))
            k2=len(x)//2;print('   meta',ols(x[:k2],yy[:k2],None if z is None else z[:k2]),ols(x[k2:],yy[k2:],None if z is None else z[k2:]),'senza 2008-9',(lambda q:ols(x[q],yy[q],None if z is None else z[q]))(~((y.index>='2007-10')&(y.index<='2009-06'))))
    for nm,p,st in(('SPX',SPX,'1986-01-31'),('BTC',BTC,'2014-01-31')):
        for h in(6,12):
            y=fwd(p,h,st);x=s[y.index];q=x>=.33;r=y>0
            eu=np.exp(y)-1
            # IC differenza via shift
            d0=r[q].mean()-r[~q].mean();B=[];
            for k in range(12,len(x)-11):
                qq=np.roll(q.to_numpy(),k);B.append(r.to_numpy()[qq].mean()-r.mean())
            print(nm,h,'fascia>=.33 n',q.sum(),'positivi',round(r[q].mean()*100,1),'tutti',round(r.mean()*100,1),'sd differenza (shift), punti',round(np.std(B)*100,1),'p2',round(np.mean(np.abs(B)>=abs(r[q].mean()-r.mean())),2),'min/max semplice ecc.',round(eu[q].min()*100),round(eu[q].max()*100))
            raw={t:np.log(nxt(p,t+pd.offsets.MonthEnd(h))[1]/nxt(p,t)[1]) for t in y.index};raw=pd.Series(raw)
            print('    rendimento GREZZO positivo fascia/tutti',round((raw[q]>0).mean()*100,1),round((raw>0).mean()*100,1),'min/max',round((np.exp(raw[q].min())-1)*100),round((np.exp(raw[q].max())-1)*100))
            e=x.round(3);print('    esattamente +0.33:',((x-1/3).abs()<.01).sum(),round(r[(x-1/3).abs()<.01].mean()*100,1),'  0.11..0.25:',((x>.1)&(x<.26)).sum(),round(r[(x>.1)&(x<.26)].mean()*100,1))
