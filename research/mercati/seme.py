"""Seme dal vivo: lo stato dell'apprendimento alla fine dello studio, con gli ultimi 365 giorni di pagella."""
import sys,json,pickle; sys.path.insert(0,'/home/user/radar'); from radar import mercati as M
st=pickle.load(open('st.pkl','rb')); U=pickle.load(open('uni.pkl','rb')); k=max(U)
for t in ('pagella','coperture'): st[t]={a:v[-M.PAGELLA:] for a,v in st[t].items()}
st['lista']={'lunedi':int(k),'monete':U[k]}; st['avvio']=st['giorno']; st['persi']=0; M.salva(M._tondo(st,7),M.SEME); print(M.SEME.stat().st_size)
