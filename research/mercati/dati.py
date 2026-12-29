import sys,pickle,numpy as np; sys.path.insert(0,'/home/user/radar')
from radar import mercati as M
G=M.G; D=pickle.load(open('d1.pkl','rb')); H=pickle.load(open('h1.pkl','rb')); U=pickle.load(open('uni.pkl','rb')); gl=sorted(U)
def lista(g): return U[max(k for k in gl if k<=g)]
def taglia(a,t,n): i=int(np.searchsorted(a[:,0],t)); return a[max(0,i-n):i]
def giorno(g):
    m={}
    for b in lista(g):
        if b not in H: continue
        h,d=taglia(H[b],g*G,1000),taglia(D[b],g*G,1000)
        if len(h) and h[-1,0]==g*G-M.ORA and (x:=M.misura(h,d)): m[b]=x
    M.forze(m); return m
