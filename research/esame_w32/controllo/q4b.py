import sys; sys.dont_write_bytecode=True
import warnings; warnings.filterwarnings('ignore')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): import q4
from q4 import *
for t,n in((dict(BTC21=.19,ETH21=.13),'7 quote + taglio calcolato sui 7 g'),):
    for a in(1,3): riga(n,[t7(k,t[k]) for k in s],a)
# periodi: CENTRALE senza il 2021; e per anno
e=Bo.comb(*com); ser=pd.Series(e,d); print('W3.2 BTC+ETH per anno',((1+ser).groupby(d.year).prod()-1).mul(100).round(1).to_dict())
for k,c in zip(s,com): print(k,((1+pd.Series(c,d)).groupby(d.year).prod()-1).mul(100).round(1).to_dict())
m=d>='2022-01-01'; riga('CENTRALE senza 2021',[x[m] for x in cen],3); m=d>='2024-01-01'; riga('CENTRALE solo 2024-26',[x[m] for x in cen],3)
# incertezza di lambda: taglio pieno alla mediana (lam=0) e nessuna correzione; correlazione tra meta' con famiglia
cx={k:M.contesto(s[k]['f'],ED.START[k]) for k in s}
for k in s:
    c=cx[k];P,KK,iw=M.pannello(c);t0=c['t0'];m=np.r_[0,np.diff(c['Cn'])/c['Cn'][:-1]][t0:];R=(P*m-np.minimum(P,0)*c['FUn'][t0:]-KK)[:864]
    dd=s[k]['eq'].index
    for cut in('2023-01-01','2023-07-01','2024-01-01','2024-07-01','2025-01-01'):
        h=dd.searchsorted(pd.Timestamp(cut)); a,b=sh(R[:,:h]),sh(R[:,h:]); ro=np.corrcoef(a,b)[0,1]; l=max(0,2*ro/(1+ro)); S=sh(R); print(k,cut,'rho',ro.round(2),'lam',round(l,2),'taglio',round((1-l)*(S[iw]-np.median(S)),2),'W3.2 prima/dopo',a[iw].round(2),b[iw].round(2),'mediana dopo',np.median(b).round(2))
for k,v in(('mediana famiglia (lam=0)',{'BTC21':.53,'ETH21':.38}),):
    for a in(1,3): riga(k,C(v),a)
