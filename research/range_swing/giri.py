"""Simula i giri orari veri di radar/range_carta.py (giro al minuto 37) e li confronta con il motore. Uso: giri.py versione moneta da a"""
import sys; sys.path[:0] = ["/home/user/radar"]
import pandas as pd, rs
from c2 import V
from radar import range_carta as R
k, m, a, b = sys.argv[1:5]; a, b = pd.Timestamp(a), pd.Timestamp(b); d = rs.carica(m + "USDT"); d = d[d.close.notna()]; D = rs.Dati(d); dd = d[R.COLT[1:]]; g = dd.close.resample("1D").last(); st = R.vuoto()
vero, memo = R.segnali, {}                # stessa finestra di 40 giorni per tutti i giri di un giorno: un solo calcolo (i segnali non guardano avanti, tests/test_range_carta.py)
def segnali(w, gc, k):
    z = w.index[0]
    if z not in memo: memo.clear(); memo[z] = vero(dd[(dd.index >= z) & (dd.index < z + pd.Timedelta(days=41))], g, k)
    return [s for s in memo[z] if s["t"] <= w.index[-1] + R.Q15]
R.segnali = segnali
for t in pd.date_range(a + pd.Timedelta(minutes=37), b, freq=f"{R.VERS[k]['ore']}h"):
    i = dd.index.searchsorted(t.normalize() - pd.Timedelta(days=40)); w = dd.iloc[i:dd.index.searchsorted(t - R.Q15, side='right')]; R.passo(st, w, g[g.index < t.normalize()].iloc[-260:], k, t, a)
tf, r, c = V[{"4h": "V4", "1h": "V5"}[k]]; x = D.una(tf, r, c, a, b); s = R.riassunto(st); q = rs.conto(x); o = {pd.Timestamp(z["segnale"]) for z in st["chiuse"]}
print(m, k, a.date(), "giri:", s["operazioni"], "op", s["vinte"], "vinte", round(s["conto"]), "| motore:", len(x), "op", int((x.r > 0).sum()), "vinte", round(q["fine"]), "| segnali in comune", len(o & set(x.ingresso)), "persi", st["persi"], "scartati", st["scartati"])
