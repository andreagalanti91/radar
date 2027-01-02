import sys,pandas as pd,numpy as np
sys.path[:0]=['/home/user/radar'];import radar.weekly as W
R='/home/user/radar/research/momentum_macro/'
f=pd.read_csv(R+'dati/btc_frame.csv.gz',index_col=0,parse_dates=True)
s=pd.read_csv('mine.csv',index_col=0,parse_dates=True).iloc[:,0]
r=W.simulate(f,'2018-01-01',1.0);eq=r['equity'];print('W3.2 x60k',60000*eq.iloc[-1],'al 31/12',60000*eq['2026-12-31'])
tr=r['trades']+[dict(r['open'],exit=None,reason='aperta')]
def sc(t): return s[:pd.Timestamp(t['signal'])].iloc[-1]
def half(rule):
    ret=pd.Series(0.,eq.index);prev=eq.shift(1).fillna(1.);out=pd.Series(index=eq.index,dtype=float);c=1.;last=eq.index[0];
    for t in tr:
        a=pd.Timestamp(t['entry']);b=pd.Timestamp(t['exit']) if t['exit'] else eq.index[-1]
        q=rule(t);e0=t['eq0'];seg=eq[a:b]; 
        out[last:a-pd.Timedelta(days=1)]=c if last<a else np.nan
        # se l'uscita e' all'apertura e c'e' reingresso lo stesso giorno, gestito dal trade seguente
        x=seg.copy()
        if t['exit'] : x.iloc[-1]=e0*(1+t['pnl'])
        out[a:b]=c*(1+q*(x/e0-1));c=out[b];last=b+pd.Timedelta(days=1)
    if last<=eq.index[-1]: out[last:]=c
    return out
def dd(e): e=np.r_[1.,np.asarray(e)];return (e/np.maximum.accumulate(e)-1).min()
con=lambda t:(sc(t)<-1e-12) if t['side']=='long' else (sc(t)>1e-12)
m12=half(lambda t:.5 if con(t) else 1.);w0=half(lambda t:1.)
print('ricomposizione W3.2 scarto',(w0/eq-1).abs().max())
# M13: nuova simulazione con segnali mascherati
orig=W.weekly_bars
def masked(th):
    def g(f):
        w=orig(f).copy();x=s.reindex(w.index,method='ffill').fillna(0)
        w['long']=w['long']&~(x<-th-1e-12);w['short']=w['short']&~(x>th+1e-12);return w
    return g
W.weekly_bars=masked(0.);r13=W.simulate(f,'2018-01-01',1.);W.weekly_bars=masked(.5);r14=W.simulate(f,'2018-01-01',1.);W.weekly_bars=orig
A={'W3.2':eq,'M12':m12,'M13':r13['equity'],'M14':r14['equity']}
c=pd.read_csv(R+'conti_w32.csv.gz',index_col=0,parse_dates=True)
for k,e in A.items():
    e6=e[:'2026-12-31'];g=e['2026':'2026-12-31']/e['2025-12-31']
    print(k,'finale',round(60000*e6.iloc[-1]),'calo',round(100*dd(e6),1),'| 2026',round(60000*g.iloc[-1]),round(100*dd(g),1),'| scarto max col conto dello studio',(e/e.iloc[0]/(c[k]/c[k].iloc[0])-1).abs().max())
ch=lambda T:[t for t in T if t['exit'] and t['exit'][:4]=='2026' and t['exit']<'2027']
for k,T in(('W3.2',r['trades']),('M13',r13['trades']),('M14',r14['trades'])): print(k,'chiuse 2026',[(t['entry'],t['exit'],t['side'],round(t['pnl'],3)) for t in ch(T)],'tot',len(T),'aperta',{'W3.2':r,'M13':r13,'M14':r14}[k]['open'] is not None)
pd.DataFrame(A).to_csv('conti.csv')
print('M14 identica',np.array_equal(A['M14'],A['W3.2']),'max contrarieta agli ingressi',max((-sc(t) if t['side']=='long' else sc(t)) for t in tr))
# benchmark mensili
sys.path.insert(0,'.');from mk import BTC,SPX,cs
p=BTC['2018':'2026-12-31']
m=BTC.resample('ME').last();tren=(m>m.rolling(10).mean())
me=pd.date_range('2017-12-31','2026-12-31',freq='ME')
def mens(pos,cost=.0015,p=p,cash=None):
    c=1.;on=False;n=0;e=[];tg=pos.reindex(p.index,method='ffill') # segnale di fine mese
    # esecuzione: chiusura del primo giorno successivo al fine mese
    sig=pd.Series(False,p.index)
    for t,v in pos.items(): sig[p.index>t]=bool(v)
    pr=p.iloc[0];ops=[];ent=None
    for d,x in p.items():
        if on: c*=x/pr
        elif cash is not None and d>p.index[0]: c*=np.exp(cash[d]-cash[dprev])
        want=sig[d]
        if want!=on:
            c*=1-cost
            if want: ent=(d,x)
            else: ops.append((ent[0],d,x/ent[1]*(1-cost)**2-1))
            on=want
        e.append(c);pr=x;dprev=d
    return pd.Series(e,p.index),ops,on
for k,pos in(('punteggio>0',s[me]>0),('tendenza',tren[me]),('tieni',pd.Series(True,me))):
    e,o,on=mens(pos);g=e['2026']/e['2025-12-31'];oo=[x for x in o if x[1].year==2026]
    print(k,'finale',round(60000*e.iloc[-1]),round(100*dd(e),1),'| 2026',round(60000*g.iloc[-1]),round(100*dd(g),1),oo,'chiuse tot',len(o),'aperta',on)
print('BTC 2026 puro',p.iloc[-1]/p['2025-12-31']-1,'mesi 2026 con punteggio>0',(s['2025-12-31':'2026-11-30']>0).sum(),'/12')
px=SPX['1986-02':'2026-12-31'];ms=SPX.resample('ME').last();tt=ms>ms.rolling(10).mean();me2=pd.date_range('1986-01-31','2026-12-31',freq='ME')
for k,pos in(('SPX punteggio>0',s[me2]>0),('SPX tendenza',tt[me2]),('SPX tieni',pd.Series(True,me2))):
    e,o,on=mens(pos,.0005,px,cs);y=(e.index[-1]-e.index[0]).days/365.25;ex=(s[me2]>0).mean();print(k,round(100*(e.iloc[-1]**(1/y)-1),2),round(100*dd(e),1),len(o))
