"""Rivive un tratto recente con il motore vero scaricando i minuti (OKX e spot Binance): per i periodi in cui la prova dal vivo era ferma. Senza book, posizioni e liquidazioni. Uso: python recupera.py DA A (UTC)"""
import sys, json, time, pandas as pd
sys.path.insert(0, "../.."); from radar import sentinella as S
sg = json.loads(S.SOGLIE_FILE.read_text()); ms = lambda t: int(pd.Timestamp(t).timestamp() * 1000); da, a = sys.argv[1:3]; V = S.Rete()


class Passata:
    def __init__(self):
        self.k, self.t, self.s, self.ora = {}, {}, {}, 0
        for m in sg["monete"]:
            x = S.Sentinella(sg, V, {}, lambda *q, **k: True, dorme=lambda q: time.sleep(.11)); x.storia(m, ms(da)); d = x.k[m]; p = max(ms(a), ms(da)) + 60_000
            while min(y for y in [p]) > ms(da): q = V.candele(m, p); d |= {y[0]: y for y in q}; p = min(y[0] for y in q); time.sleep(.11)
            self.k[m] = pd.DataFrame([d[y] for y in sorted(d)], columns=["t", "c", "u"]); self.s[m] = V.sigma(m); self.t[m] = {}
            for i in range(ms(da) - 1_200_000, ms(a), 60_000_000): self.t[m] |= {int(y[0]): (float(y[10]), float(y[7])) for y in V.j(S.BIN + "klines", symbol=m + "USDT", interval="1m", startTime=i, limit=1000)}
    def candele(self, m, prima=None): k = self.k[m]; return k[k.t < self.ora].tail(300).to_numpy().tolist()
    def sigma(self, m): return self.s[m]
    def taker(self, m): return self.t[m]
    def book(self, m): raise RuntimeError
    oi = book
    def liq(self, *q): raise RuntimeError


if __name__ == "__main__":
    r = Passata(); s = S.Sentinella(sg, r, {}, lambda *q, **k: True, lambda *q: None); s.k = {m: {y[0]: y for y in r.k[m][r.k[m].t < ms(da)].to_numpy().tolist()} for m in sg["monete"]}; mx = {}
    for t in pd.date_range(da, a, freq="1min"):
        r.ora = ms(t)
        for e in s.passo(r.ora): print(f"{t:%d/%m %H:%M} UTC {e['a']} {e['liv']} {e['d']:+d} prezzo {e['px']:.2f} V {e['V']} z {e['z']}")
        for m in sg["monete"]:
            q = S.misura(s._serie(m), r.s[m])
            if q: v = "su" if q["z5"] > 0 else "giù"; mx[m] = max(mx.get(m, 0), S.punteggio(q) / sg["monete"][m][v]["giallo"])
    print("massimo raggiunto rispetto alla soglia:", {m: f"{100*v:.0f}%" for m, v in mx.items()}); print({m: (round(float(r.k[m].c.iloc[-1]), 2)) for m in r.k})
