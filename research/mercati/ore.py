import pickle,time; from concurrent.futures import ThreadPoolExecutor; from g import g
U=pickle.load(open('uni.pkl','rb')); G=86400000; al=sorted({b for u in U.values() for b in u}); fine=max(U)+8; adesso=int(time.time()*1000)//3600000*3600000
def f(b):
    w=[k for k,u in U.items() if b in u]; return g(b+'USDT','1h',(min(w)-22)*G,min((max(w)+16)*G,adesso))
t=time.time()
with ThreadPoolExecutor(14) as ex: H=dict(zip(al,ex.map(f,al)))
pickle.dump(H,open('h1.pkl','wb')); print('FINE',len(H),sum(len(x) for x in H.values()),round(time.time()-t))
