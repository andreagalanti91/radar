"""Il 22/12/2026 rivissuto con il motore vero (radar/sentinella.py), minuto per minuto, sui dati registrati: candele perp OKX, acquisti a mercato spot Binance, open interest (5 minuti) e liquidazioni OKX di BTC e ZEC. Il book di quelle ore non era registrato. Uso: python rivivi.py [da] [a]"""
import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0, "../.."); from radar import sentinella as S
RAW = os.environ.get("BALZO_RAW", "/tmp/claude-0/s/531790966300/scratchpad/balzo/raw"); EV = pd.read_pickle(RAW + "/../evento.pkl"); sg = json.loads(S.SOGLIE_FILE.read_text()); ms = lambda t: int(pd.Timestamp(t).timestamp() * 1000)


class Registrata:
    def __init__(self): self.k = {a: pd.read_pickle(f"{RAW}/sett_{a}.pkl") for a in sg["monete"]}; self.ora = 0; self.d = {a: pd.read_pickle(f"{RAW}/kl_{a}.pkl").c for a in sg["monete"]}
    def candele(self, a, prima=None): k = self.k[a]; k = k[k.t < self.ora]; return (k.tail(300) if prima is None else k[k.t < prima].tail(100)).to_numpy().tolist()
    def sigma(self, a): c = self.d[a]; c = c[(c.index.hour == 23) & (c.index.minute == 59)][-31:]; return float(np.log(c.astype(float)).diff().std())
    def taker(self, a): x = EV["bn", a]; x = x[x.t.astype("int64") < self.ora].tail(32) if "t" in x and x.t.dtype.kind != "M" else x[x.index < pd.Timestamp(self.ora, unit="ms")].tail(32); return {ms(i): (float(b), float(u)) for i, b, u in zip(x.index, x.tbu, x.usd)}
    def book(self, a): raise RuntimeError("non registrato")
    def oi(self, a): x = EV["oi", a]; x = x[x.index <= pd.Timestamp(self.ora, unit="ms") - pd.Timedelta("5min")]; return float(x.iloc[-1, 2])
    def liq(self, a, lato, da): x = EV["liq", a]; x = x[(x.index >= pd.Timestamp(da, unit="ms")) & (x.index < pd.Timestamp(self.ora, unit="ms")) & (x.posSide == lato)]; ct = {"BTC": .01, "ZEC": .01, "ETH": .1, "SOL": 1.}[a]; return float((x.sz.astype(float) * ct * x.bkPx.astype(float)).sum())


if __name__ == "__main__":
    da, a = (sys.argv[1:] + ["2026-12-22 00:00", "2026-12-22 22:29"])[:2] if len(sys.argv) > 1 else ("2026-12-22 00:00", "2026-12-22 22:29"); r = Registrata(); r.ora = ms(da); out = []
    s = S.Sentinella(sg, r, {}, lambda t, **k: (out.append((r.ora, k["disable_notification"], t)), True)[1], lambda *x: None); s.k = {m: {x[0]: x for x in r.k[m][r.k[m].t < r.ora].to_numpy().tolist()} for m in sg["monete"]}
    for t in pd.date_range(da, a, freq="1min"): r.ora = ms(t); s.passo(r.ora)
    for t, sil, x in out: print(f"\n=== {pd.Timestamp(t, unit='ms'):%H:%M} UTC {'(silenzioso)' if sil else '(con suono)'}\n{x}")
