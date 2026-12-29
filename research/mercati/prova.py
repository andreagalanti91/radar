"""Esecuzione unica dello studio «Mercati» (PREREG.md): rivive giorno per giorno l'apprendimento di radar/mercati.py e dà i verdetti."""
import json,time; from dati import *; import pandas as pd
M.PAGELLA=10**6; st=M.vuoto(); t=time.time(); ult=20816; P={}
prezzo=lambda b,g: (lambda a,i: float(a[i,4]) if i>=0 and a[i,0]==g*G-M.ORA else None)(H[b],int(np.searchsorted(H[b][:,0],g*G))-1) if b in H else None
def corri(st,da,a):
    for g in range(da,a+1):
        ch={b for o in (1,7,30) for b in st['foto'].get(str(g-o),{'m':{}})['m']}; M.matura(st,g,{b:prezzo(b,g) for b in ch}); M.fotografa(st,g,giorno(g))
corri(st,gl[0],ult); print('giri',round(time.time()-t),'s'); pickle.dump(st,open('st.pkl','wb'))
d=lambda s:int(pd.Timestamp(s).value//10**6//G); I0,I1=d('2023-01-01'),d('2025-01-01'); R=np.random.default_rng(29122026); Z=[]
for k,v in st['pagella'].items():
    a=np.array(v); a=a[a[:,0]>=I0]; x=a[:,1]; n=len(x); i=(R.integers(0,n,(10000,-(-n//28)))[:,:,None]+np.arange(28)).reshape(10000,-1)[:,:n]%n; p=(1+(x[i].mean(1)<=0).sum())/10001; Z.append([k,x.mean(),x[a[:,0]<I1].mean(),x[a[:,0]>=I1].mean(),p])
o=sorted(range(len(Z)),key=lambda i:Z[i][4]); mx=0
for j,i in enumerate(o): mx=max(mx,min(1,Z[i][4]*(len(Z)-j))); Z[i].append(mx)
for k,m,a,b,p,h in Z: print(f'{k:20s} guadagno x1e4 {1e4*m:+.2f} (2023-24 {1e4*a:+.2f}, 2025-26 {1e4*b:+.2f}) p {p:.4f} Holm {h:.3f}','AIUTA' if h<.05 and a>0 and b>0 else 'ipotesi' if a>0 and b>0 else 'non aiuta')
for q,v in st['coperture'].items():
    a=np.array(v); a=a[a[:,0]>=I0]; y=pd.to_datetime(a[:,0]*G,unit='ms').year; c=a[:,1].sum()/a[:,2].sum(); print('fascia',q,'giorni: dentro',round(100*c,1),{int(z):round(100*a[y==z,1].sum()/a[y==z,2].sum(),1) for z in sorted(set(y))},'REGGE' if 75<=100*c<=85 else 'non regge')
for m in ('tendenza','range','forza','fase','ritracciamento'):
    for oz in (1,7): print(m,oz,'media',round(100*M.media(st,oz),1),{c:(round(100*M.prob(st,m,c,oz),1),round(v[1])) for c,v in st['conti'][f'{m}|{oz}'].items()})
print('casi',sum(int(b[1]) for b in [st['base']['1']]),'giorni pagella',len(st['pagella']['fase|1']))
