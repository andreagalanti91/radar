import pandas as pd, numpy as np
D='/home/user/radar/research/momentum_macro/dati/'
TD=pd.Timedelta
def cur(s): 
    d=pd.read_csv(D+s+'.csv.gz',parse_dates=['date']); return d.set_index('date')[s]
W,TG,RR,IC,BA,D2,DX=[cur(s) for s in 'WALCL WTREGEN RRPONTSYD ICNSA BAA10Y DGS2 DTWEXBGS'.split()]
V={s:{k:g.set_index('date')['value'] for k,g in pd.read_csv(D+s+'_epoca.csv.gz',parse_dates=['vintage','date']).groupby('vintage')} for s in 'M2SL INDPRO UNRATE CPIAUCNS'.split()}
def last(s,t,maxage=45):
    x=s[:t]
    if not len(x) or (t-x.index[-1]).days>maxage: return np.nan
    return x.iloc[-1]
def score(t,lagextra=0,det=False,H=91):
    p=t-TD(days=H);o={}
    L=lambda d: d+lagextra
    def nl(u):
        r=RR[:u-TD(days=L(1))]; r=r.iloc[-1] if len(r) else 0
        return last(W,u-TD(days=L(8)),38)-last(TG,u-TD(days=L(8)),38)-1000*r
    o['liquidita']=(nl(t),nl(p),1)
    def g(v,m,k): # valore del mese m-k
        return v.get(m-pd.DateOffset(months=k),np.nan)
    v=V['M2SL'][t];m=v.index.max();o['moneta']=(g(v,m,0)/g(v,m,12)-1,g(v,m,3)/g(v,m,15)-1,1)
    v=V['CPIAUCNS'][t];m=v.index.max();o['inflazione']=(round(100*(g(v,m,0)/g(v,m,12)-1),1),round(100*(g(v,m,3)/g(v,m,15)-1),1),-1)
    x=IC[:t-TD(days=L(8))]
    ma=x.rolling(4).mean();yy=ma/ma.shift(52)-1
    o['sussidi']=(yy.iloc[-1],yy.iloc[-14],-1)
    v=V['UNRATE'][t];m=v.index.max()
    def a3(k):
        z=[g(v,m,k+i) for i in range(3)];z=[q for q in z if q==q];return np.mean(z) if len(z)>=2 else np.nan
    o['disoccupazione']=(a3(0),a3(3),-1)
    v=V['INDPRO'][t];m=v.index.max();o['produzione']=(g(v,m,0),g(v,m,3),1)
    o['credito']=(last(BA,t-TD(days=L(1))),last(BA,p-TD(days=L(1))),-1)
    o['tassi']=(last(D2,t-TD(days=L(1))),last(D2,p-TD(days=L(1))),-1)
    o['dollaro']=(last(DX,t-TD(days=L(8))),last(DX,p-TD(days=L(8))),-1)
    s={}
    for k,(a,b,sg) in o.items():
        d=a-b
        s[k]=np.nan if d!=d else (0. if abs(d)<1e-9 else float(np.sign(d)*sg))
        if k=='disoccupazione' and d==d: s[k]=1. if d<=1e-9 else -1.
    return (s,o) if det else s
if __name__=='__main__':
    me=pd.date_range('1985-12-31','2026-12-31',freq='ME')
    S=pd.DataFrame({t:score(t) for t in me}).T
    T=pd.read_csv('/home/user/radar/research/momentum_macro/voci_segni.csv',index_col=0,parse_dates=True)
    P=pd.read_csv('/home/user/radar/research/momentum_macro/punteggio.csv',index_col=0,parse_dates=True)['punteggio']
    S=S[T.columns]
    df=~((S==T)|(S.isna()&T.isna()))
    print('segni diversi',df.sum().to_dict(),'su',S.size)
    for c in T: 
        for t in S.index[df[c]]: print(t.date(),c,S.loc[t,c],T.loc[t,c])
    mine=S.mean(axis=1).where(S.notna().sum(axis=1)>=4)
    print('max diff punteggio',(mine-P).abs().max(),'mesi',len(P),'NaN',P.isna().sum())
    mine.to_csv('mine.csv');S.to_csv('mineS.csv')
    print('voci mancanti per voce dal 2006-07',T['2006-07':].isna().sum().to_dict(), 'prima',T[:'2006-06'].isna().sum().to_dict())
    # ritardo supplementare
    for e in (3,7):
        A=pd.DataFrame({t:score(t,e) for t in me}).T[T.columns];a=A.mean(axis=1)
        print('ritardo +',e,'corr',a.corr(P),'segni cambiati',(A!=T).where(T.notna()).mean().round(3).to_dict())
    # ALFRED vs oggi
    z=me[-1];
    s,o=score(z,det=True)
    for k in o:print(k,o[k],s[k])
    # unita'
    for d in ('2022-12-28','2021-05-26','2026-12-23'): d=pd.Timestamp(d);print(d.date(),'W',W[:d].iloc[-1],'TGA',TG[:d].iloc[-1],'RRP mld',RR[:d].iloc[-1])
    # CPI/INDPRO rebasing in vintages
    for s in V:
        mx=max((v.pct_change().abs().max(),k.date()) for k,v in V[s].items());print(s,'salto max nel vintage',mx, 'max eta mesi',max((k.year-v.index.max().year)*12+k.month-v.index.max().month for k,v in V[s].items()))
    print('mesi in cui il CPI o altro e del mese stesso:',[(s,k) for s in V for k,v in V[s].items() if v.index.max().month==k.month][:5])
