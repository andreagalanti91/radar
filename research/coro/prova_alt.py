"""Controllo della catena su monete finte (passeggiata casuale), senza risultati veri: forma dei dati e tempi."""
import sys, time; from pathlib import Path; import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent)); import run
rng=np.random.default_rng(0); n=1300; t=time.time()
for k in range(2):
    c=100*np.exp(np.cumsum(rng.normal(0,.04,n))); o=np.r_[100,c[:-1]]
    d=pd.DataFrame(dict(open=o,high=np.maximum(o,c)*1.01,low=np.minimum(o,c)*.99,close=c,quote_volume=1e6,tbs=.5+rng.normal(0,.01,n),f=0.0),index=pd.date_range("2021-01-01",periods=n))
    s,x=run.moneta(("X",d)); print(x.shape,x.isna().sum().sum(),run.sharpe_pesato(np.ones((1,len(x))),x.to_numpy()).round(2))
print(round((time.time()-t)/2,2),"s per moneta")
