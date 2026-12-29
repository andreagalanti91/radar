import pickle,re,numpy as np,pandas as pd
D=pickle.load(open('d1.pkl','rb')); G=86400000
STAB=re.compile(r'^(USD|EUR|GBP|AUD|TRY|BRL|DAI|TUSD|FDUSD|PAX$|PAXG|XAUT|BUSD|SUSD|RLUSD|XUSD|RWUSD|BFUSD|AEUR|EURI|UST$|USTC|FRAX$|U$|WBTC|WBETH|BNSOL|BETH|WSTETH|CDCETH)')
def escl(b): return bool(STAB.match(b)) or b.endswith(('UP','DOWN','BULL','BEAR')) and b not in('JUP','SYRUP') or (b.endswith('B') and b not in {'AMB','ARB','BB','BNB','BOB','CKB','DGB','MOB','PHB','SHIB','TRB','VIB','YB'})
V={}
for b,a in D.items():
    if len(a)<200 or escl(b): continue
    V[b]=pd.Series(a[:,5],index=(a[:,0]//G).astype(int))
V=pd.DataFrame(V); eta=V.notna().cumsum(); m=V.rolling(30,min_periods=25).mean().where(eta>=200)
C=pd.DataFrame({b:pd.Series(D[b][:,4],index=(D[b][:,0]//G).astype(int)) for b in V}); s=np.log(C).diff().rolling(30,min_periods=25).std(); m=m.where(s>.006)
g0=int(pd.Timestamp('2022-01-03').value//10**6//G); U={}
for g in range(g0,int(V.index[-1])+1,7): r=m.loc[g-1].dropna().sort_values(ascending=False); U[g]=list(r.index[:45])
pickle.dump(U,open('uni.pkl','wb'))
if __name__=='__main__':
    al=sorted({b for u in U.values() for b in u}); print(len(U),'settimane',len(al),'monete'); k=max(U); print(U[k]); 
    for b in 'SPYB QQQB NVDAB TSLAB AAPLB METAB MSFTB GOOGLB AMZNB MSTRB COINB PAXG'.split(): print(b,len(D[b]),D[b][-1][4],round(D[b][-30:,5].mean()/1e6,1),end=' | ')
