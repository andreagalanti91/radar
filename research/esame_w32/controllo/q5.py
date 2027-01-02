import sys; sys.dont_write_bytecode=True
import numpy as np,pandas as pd,os
import base; W=base.W
B='/tmp/claude-0/s/465421424736/scratchpad/min/build/'
s={k:pd.read_pickle(k+'.pkl') for k in('BTC21','ETH21')}
S={}
for k,a in(('BTC21','BTC'),('ETH21','ETH')):
    z=np.load(B+a+'USDT_abs_spot.npz'); zp=np.load(B+a+'USDT_1m.npz'); x=s[k]
    t=z['t'].astype('int64'); g=t//1440; l=z['l'];h=z['h'];c=z['c']
    day=lambda q:(pd.Timestamp(q)-pd.Timestamp(0)).days
    eq=x['eq']; pe=eq.shift(1).fillna(1.); pc=x['f'].close.shift(1).reindex(eq.index)
    g0=day(eq.index[0]); g1=day(eq.index[-1]); m=(g>=g0)&(g<=g1); t,g,l,h,c=t[m],g[m],l[m],h[m],c[m]; i=g-g0
    X=x['X'].to_numpy(); PE=pe.to_numpy(); PC=pc.to_numpy().copy()
    # equity nel minuto = equity ieri + quantita' * (prezzo - riferimento) ; giorno d'ingresso: riferimento = prezzo d'ingresso e costo
    Q=X*PE/PC; REF=PC.copy(); COST=np.zeros(len(eq)); stopd={}
    for T in x['tr']+[x['op']]:
        e=eq.index.get_loc(pd.Timestamp(T['entry'])); REF[e]=T['entry_px']; COST[e]=abs(Q[e])*T['entry_px']*(W.FEE_SPOT if T['side']=='long' else W.FEE_PERP)
        if T.get('reason') in('trail','stop'): stopd[eq.index.get_loc(pd.Timestamp(T['exit']))]=T
    lo=PE[i]-COST[i]+Q[i]*(np.where(Q[i]>=0,l,h)-REF[i]); hi=PE[i]-COST[i]+Q[i]*(np.where(Q[i]>=0,h,l)-REF[i])
    ev=[]
    for j,T in stopd.items():
        mm=np.flatnonzero(i==j); sd=1 if T['side']=='long' else -1; lv=T['stop']
        hit=mm[(l[mm]<=lv) if sd>0 else (h[mm]>=lv)]; 
        if len(hit): lo[hit[0]:mm[-1]+1]=eq.iloc[j]; hi[hit[0]+1:mm[-1]+1]=eq.iloc[j]
        # slittamento reale sul mercato giusto
        zz=(t,l,h,c) if sd>0 else tuple(zp[q] for q in('t','l','h','c')); tt=zz[0].astype('int64'); mm=np.flatnonzero(tt//1440==g0+j); u=mm[(zz[1][mm]<=lv) if sd>0 else (zz[2][mm]>=lv)]
        if len(u):
            u=u[0]; f=lambda p:round(sd*(lv-p)/lv*100,2); hh=(tt[u]//60+1)*60+10; w=np.searchsorted(tt,hh,side='right')-1; p5=np.searchsorted(tt,tt[u]+5,side='right')
            ev.append((T['exit'],T['side'],round(lv,2),'chius.1m',f(zz[3][u]),'pegg.5m',f(zz[1][u:p5].min() if sd>0 else zz[2][u:p5].max()),'avviso',f(zz[3][w])))
    print(k); [print('  ',e) for e in ev]
    pk=np.maximum.accumulate(np.r_[1,eq.to_numpy()])[:-1]; d1=lo/pk[i]-1; d2=lo/np.maximum.accumulate(np.r_[1,hi])[:-1]-1
    print('  calo chiusure',round(((eq/np.maximum.accumulate(np.r_[1,eq])[1:])-1).min()*100,1),'dentro/chiusure',round(d1.min()*100,1),pd.Timestamp(0)+pd.Timedelta(days=int(g[d1.argmin()])),'assoluto',round(d2.min()*100,1))
    b=1.
    if k=='BTC21': b=eq[eq.index<s['ETH21']['eq'].index[0]].iloc[-1]
    S[k]=(t,lo/b,hi/b,eq/b)
t,ia,ib=np.intersect1d(S['BTC21'][0],S['ETH21'][0],return_indices=True)
lo=(S['BTC21'][1][ia]+S['ETH21'][1][ib])/2;hi=(S['BTC21'][2][ia]+S['ETH21'][2][ib])/2; d=s['ETH21']['eq'].index; e=((S['BTC21'][3][d]+S['ETH21'][3])/2).to_numpy()
pk=np.maximum.accumulate(np.r_[1,e])[:-1]; i=t//1440-t[0]//1440; d1=lo/pk[i]-1;d2=lo/np.maximum.accumulate(np.r_[1,hi])[:-1]-1
print('BTC+ETH dentro',round(d1.min()*100,1),pd.Timestamp(0)+pd.Timedelta(minutes=int(t[d1.argmin()])),'assoluto',round(d2.min()*100,1))
# perdita congiunta con pesi veri dei due conti (mai ribilanciati)
import es_motore as M, es_dati as ED
C={k:M.contesto(s[k]['f'],ED.START[k]) for k in s}; R={k:M.w32(C[k],True) for k in s}
def joint(peso):
    out=[]
    for q in d[1:]:
        v=[];w=[]
        for k in s:
            c,r=C[k],R[k]; i=c['idx'].get_loc(q); e0=r['eq'][i-1-c['t0']]; w.append(e0/(s['BTC21']['eq'][s['BTC21']['eq'].index<d[0]].iloc[-1] if k=='BTC21' else 1) if peso else 1.)
            Q=r['Q'][i]
            if Q==0: v.append(0.);continue
            sg=np.sign(Q);px=r['STOP'][i]*(1-W.SLIP*sg); v.append((r['CASH'][i]+Q*px-r['COST'][i]-abs(Q)*px*(W.FEE_SPOT if sg>0 else W.FEE_PERP))/e0-1)
        out.append((np.dot(v,w)/sum(w),min(v)))
    o=pd.DataFrame(out,d[1:]); return o
for p in(0,1):
    o=joint(p); print('congiunta','pesi veri' if p else 'pesi uguali','mediana',(100*o[0].median()).round(1),'p10',(100*o[0].quantile(.1)).round(1),'min',(100*o[0].min()).round(1),o[0].idxmin().date(),'| singolo conto min',(100*o[1].min()).round(1),'giorni < -20%',(o[0]<-.2).mean().round(3))
# crolli contemporanei, dal minuto (spot)
E={}
for a in('BTC','ETH'):
    z=np.load(B+a+'USDT_abs_spot.npz');g=z['t'].astype('int64')//1440;u,f=np.unique(g,return_index=True); k=u<=(pd.Timestamp('2026-11-24')-pd.Timestamp(0)).days
    E[a]=pd.Series(np.minimum.reduceat(z['l'],f)/z['o'][f]-1,u)[k]
for x in(.05,.08,.10):
    b=E['BTC']<=-x; h=E['ETH']<=-x; print('ribasso',x,int(b.sum()),int(h.sum()),round((b&h.reindex(b.index,fill_value=False)).sum()/b.sum(),2))
