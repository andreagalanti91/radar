import pandas as pd, numpy as np
T=pd.read_pickle("T.pkl")
def b(s): return int(s.astype(bool).sum())
G=[("BTC IS 18-22",(T.camp=="BTC")&(T.per=="IS")),("BTC OOS 23->",(T.camp=="BTC")&(T.per=="OOS")),("ETH IS 21-22",(T.camp=="ETH")&(T.per=="IS")),("ETH OOS 23->",(T.camp=="ETH")&(T.per=="OOS")),("BTC tutte",T.camp=="BTC"),("ETH tutte",T.camp=="ETH"),("TUTTE",T.camp!="")]
print("GUADAGNO | gruppo | toccato/n | finale mediana (min..max) | chiuse <livello | chiuse <+5% | chiuse in perdita | durante: tornate <+5% | durante: tornate sotto ingresso | altri >=10 punti dopo")
for L in (10,20,30,50):
    for lab,m in G:
        X=T[m]; Y=X[X[f"t{L}"].astype(bool)]
        if not len(Y): print(f"+{L}% | {lab} | 0/{len(X)}"); continue
        fn=Y.fin*100
        print(f"+{L}% | {lab} | {len(Y)}/{len(X)} | {fn.median():+.0f} ({fn.min():+.0f}..{fn.max():+.0f}) | {int((fn<L).sum())} | {int((fn<5).sum())} | {int((fn<0).sum())} | {b(Y[f't{L}_sotto5'])} | {b(Y[f't{L}_neg'])} | {int((Y[f't{L}_extra']>=0.10).sum())}")
print("\nPERDITA | gruppo | toccato/n | finale mediana (min..max) | chiuse in utile | chiuse meglio del livello | poi chiusura sopra ingresso | poi toccato +10%")
for L in (5,10,15,20):
    for lab,m in G:
        X=T[m]; Y=X[X[f"l{L}"].astype(bool)]
        if not len(Y): print(f"-{L}% | {lab} | 0/{len(X)}"); continue
        fn=Y.fin*100
        print(f"-{L}% | {lab} | {len(Y)}/{len(X)} | {fn.median():+.0f} ({fn.min():+.0f}..{fn.max():+.0f}) | {int((fn>0).sum())} | {int((fn>-L).sum())} | {b(Y[f'l{L}_poi_pos'])} | {b(Y[f'l{L}_poi10'])}")
print(T[T["l20"].astype(bool)][["camp","per","segnale","lato","mfe","mae","fin","pnl"]].round(3).to_string())
print(T[T.aperta][["camp","segnale","mfe","fin"]])
