import pandas as pd,numpy as np,sc
t=pd.Timestamp('2026-12-31');S=pd.read_csv('mineS.csv',index_col=0,parse_dates=True);s=pd.read_csv('mine.csv',index_col=0,parse_dates=True).iloc[:,0]
me=S.index[S.index>='2006-07']
H={};
for u in me:
    _,o=sc.score(u,det=True);H[u]={k:a-b for k,(a,b,_) in o.items()}
H=pd.DataFrame(H).T
print('variazione oggi vs mediana |variazione| dal 2006-07 e percentile di |oggi|; frequenza di cambio segno mese su mese')
for k in H: print(k,round(H[k].iloc[-1],4),'mediana|.|',round(H[k].abs().median(),4),'pct',round((H[k].abs()<abs(H[k].iloc[-1])).mean()*100),'cambio segno %',round(100*(S[k].loc[me].diff().abs()>0).mean()))
print('FINESTRE/RITARDI alternativi: punteggio oggi')
for h in(77,84,91,98,105):
    for e in(-7,0,1,2,3,5,7):
        if h!=91 and e not in(0,):continue
        q=sc.score(t,e,H=h);print('finestra',h,'ritardo extra',e,round(np.nanmean(list(q.values())),2),[k for k in q if q[k]!=S.loc[t,k]])
print('liquidita giorni recenti:');
for d in('2026-09-16','2026-09-23','2026-09-30','2026-12-16','2026-12-23','2026-12-30'):
    d=pd.Timestamp(d);print(d.date(),round((sc.W[d]-sc.TG[d])/1000-sc.RR[:d].iloc[-1]))
print('DGS2 attorno',sc.D2['2026-09-25':'2026-10-05'].to_dict().values(),sc.D2['2026-12-21':].tolist());print('BAA',sc.BA['2026-09-25':'2026-10-05'].tolist(),sc.BA['2026-12-21':].tolist())
for k in('UNRATE','INDPRO','CPIAUCNS'):print(k,sc.V[k][t].iloc[-16:].round(3).to_dict())
# revisioni INDPRO del primo rilascio: |var 3 mesi| cambia segno?
v=sc.V['INDPRO'];f=[]
for u in S.index[S.index>='2006-07'][:-3]:
    a=v[u];m=a.index.max();m3=m-pd.DateOffset(months=3);w=v[u+pd.offsets.MonthEnd(3)]
    if m in w and m3 in w and m3 in a:f.append(((a[m]/a[m3]-1),(w[m]/w[m3]-1)))
f=np.array(f);print('INDPRO: revisione a 3 mesi mediana |.| punti %',100*np.median(abs(f[:,0]-f[:,1])),'oggi %',100*(102.2902/102.236-1),'segno cambia',np.mean(np.sign(f[:,0])!=np.sign(f[:,1])),'se |x|<0.1%',np.mean((np.sign(f[:,0])!=np.sign(f[:,1]))[abs(f[:,0])<.001]))
n=s.shift(-1);q=(s-1/3).abs()<.01;print('dopo un mese a +0,33 (tutti)',q.sum(),'resta >=.33:',round((n[q].dropna()>=.33).mean(),2),'dal 2006-07',round((n[q]['2006-07':].dropna()>=.33).mean(),2))
print('ultimi 13',s.iloc[-13:].round(2).tolist())
# M12: 2018
A=pd.read_csv('conti.csv',index_col=0,parse_dates=True)
for k in A:
    e=A[k];dd=e/np.maximum(e.cummax(),1)-1;print(k,'calo max',dd.min(),dd.idxmin().date(),'senza 2018',(lambda x:((x/x.cummax()-1).min(),(x/x.cummax()-1).idxmin().date()))(e['2018-12-31':]),'dal 2020',(lambda x:(x/x.cummax()-1).min())(e['2019-12-31':]))
