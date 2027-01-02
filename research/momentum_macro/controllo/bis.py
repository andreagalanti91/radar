import sys,numpy as np,pandas as pd
sys.path[:0]=['/home/user/radar/research/esame_w32','/home/user/radar']
import es_stat as S
orig=S.scala_dd
def con45(R,ob,wmax=3.,it=14): return orig(R,ob,wmax,45)
# ---- scaglioni
sys.path.insert(0,'/home/user/radar/research/scaglioni_copertura')
c=pd.read_csv('/home/user/radar/research/scaglioni_copertura/conti_giornalieri.csv.gz',index_col=0,parse_dates=True)
p=pd.read_csv('/home/user/radar/research/scaglioni_copertura/prove.csv').set_index('prova')
def pari(A,R,it):
    y=A.shape[1]/S.G365;da,dr=S.dd_righe(S.curve(A)),S.dd_righe(S.curve(R));wa=np.ones(len(A));wr=wa.copy();k=da<dr
    if k.any(): wa[k]=orig(A[k],dr[k],1.,it)
    k=dr<da
    if k.any(): wr[k]=orig(R[k],da[k],1.,it)
    C=lambda X,w:S.curve(w[:,None]*X)[:,-1]**(1/y)-1
    return C(A,wa)-C(R,wr)
def prova(a,r,it,n=4000):
    T=len(a);g=np.random.default_rng(20270102);k=-(-T//91);o=[]
    for j in range(0,n,250):
        ini=g.integers(0,T,size=(250,k));q=((ini[:,:,None]+np.arange(91))%T).reshape(250,-1)[:,:T];o.append(pari(a[q],r[q],it))
    o=np.concatenate(o);return pari(a[None],r[None],it)[0],(1+(o<=0).sum())/(n+1),(abs(o)<2e-5).mean()
vs=sys.argv[1].split(',') if len(sys.argv)>1 and sys.argv[1]!='D' else []
for v in vs:
    x=c[v].dropna();rif=c['BTC' if v[0]=='A' else 'W3.2'].reindex(x.index)
    if x.index[0]>c.index[0]:
        rr=rif/c['BTC' if v[0]=='A' else 'W3.2'].shift(1).reindex(x.index)-1;b=rr.to_numpy();a=np.r_[x.iloc[0]/60000-1,(x/x.shift(1)-1).to_numpy()[1:]]
    else: a,b=S.rend(x.to_numpy()/60000),S.rend(rif.to_numpy()/60000)
    u,w=prova(a,b,16),prova(a,b,45);print(v,'studio',p.delta[v],p.p[v],'| 16 passi',round(u[0],6),round(u[1],5),'| 45 passi',round(w[0],6),round(w[1],5),'quasi pari',u[2],flush=True)
if len(sys.argv)>1 and sys.argv[1]=='D':
    import es_dati as ED,es_motore as M,es_run as E
    fr=ED.principali();cx={k:M.contesto(fr[k],ED.START[k]) for k in E.PRIN}
    for k in cx.values(): k['cd']=M.condizioni(k);k['date']=k['idx'][k['t0']:];k['base']=M.corsa(k,k['cd'],M.segnali(k['cd'],k['flow'],k['flow']),stato=True)
    ctx=dict(cx=cx);d,a,b=E.appaia(ctx);ra=S.rend(E.eq_insieme(a,b));sr={k:E.rend_semplici(cx[k]) for k in E.PRIN}
    for nm,q in(('D6','tendenza SMA40'),('D7','compra e tieni')):
        rb=S.rend(E.eq_insieme(*[pd.Series(sr[z][q],cx[z]['date'])[d].to_numpy() for z in E.PRIN]))
        for it,f in((14,orig),(45,con45)):
            S.scala_dd=f;z=S.confronto_pari_dd(ra,rb,5000,91.,np.random.default_rng([E.SEME,6]));print(nm,it,z,flush=True)
