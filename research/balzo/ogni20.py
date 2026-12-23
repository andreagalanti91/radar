"""Episodi a minuto chiuso contro lettura ogni 20 secondi (candela in corso). Spot Binance a 1 secondo."""
import io, zipfile, json, requests, numpy as np, pandas as pd, bal as B, ciclo2 as C
from concurrent.futures import ProcessPoolExecutor as PP, ThreadPoolExecutor as TP
SG = json.load(open("../../radar/sentinella_soglie.json"))["monete"]; GG = pd.date_range("2026-08-24", "2026-11-30")


def giorno(a):
    m, g = a
    for _ in range(3):
        try: r = requests.get(f"https://data.binance.vision/data/spot/daily/klines/{m}USDT/1s/{m}USDT-1s-{g:%Y-%m-%d}.zip", timeout=60); r.raise_for_status(); z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4, 7]).to_numpy(float); break
        except Exception as e: x = None
    if x is None: return None
    s = (x[:, 0] // (1e6 if x[0, 0] > 1e14 else 1e3)).astype("int64"); s0 = int(g.timestamp()); o = pd.DataFrame({"c": x[:, 1], "u": x[:, 2]}, index=s)[~pd.Index(s).duplicated()].reindex(range(s0, s0 + 86400)); return o.c.to_numpy(), o.u.fillna(0).to_numpy()


def uno(m):
    with TP(8) as ex: R = list(ex.map(giorno, [(m, g) for g in GG]))
    pers = sum(r is None for r in R); R = [r if r else (np.full(86400, np.nan), np.zeros(86400)) for r in R]; c = pd.Series(np.concatenate([r[0] for r in R])).ffill().bfill().to_numpy(); U = np.r_[0, np.cumsum(np.concatenate([r[1] for r in R]))]; lc = np.log(c); d = B.carica(m); s = pd.Series(np.log(d["c"]), d["i"] + B.MIN); s = s[s.index.hour * 60 + s.index.minute == 0].diff().rolling(30).std(); sg = s.reindex(GG).to_numpy()
    mn = np.arange(300, len(c), 60); v5 = U[mn] - U[mn - 300]; md = pd.Series(v5)[::5].rolling(2016).median().reindex(range(len(v5)), method="ffill").shift(5).to_numpy(); out = []
    for modo, passo in (("minuto chiuso", 60), ("ogni 20 s", 20)):
        t = np.arange(8 * 86400, len(c), passo) + (0 if passo == 60 else 7); t = t[t < len(c)]; k0 = (t - 1) // 60 * 60 - 240                                   # 4 minuti chiusi + quello in corso (o appena chiuso)
        v = (U[t] - U[k0]) / md[np.clip((t - 1) // 60 - 5, 0, len(md) - 1)]; z = (lc[t - 1] - lc[k0 - 1]) / (sg[t // 86400] * (5 / 1440) ** .5); S = np.where((np.abs(z) >= 1.5) & (v >= 2), np.abs(z) * np.sqrt(v), 0)
        for verso, dd in (("su", 1), ("giù", -1)):
            for liv in ("giallo", "rosso"):
                for f in (1, 1.05, 1.1, 1.15, 1.2): q = t[(S >= f * SG[m][verso][liv]) & (dd * z > 0)]; out.append((m, modo, verso, liv, f, int((np.diff(q, prepend=-10 ** 9) >= 14400).sum())))
    return pers, out


if __name__ == "__main__":
    with PP(2) as ex: R = list(ex.map(uno, ["BTC", "ZEC"]))
    print("giorni mancanti", [r[0] for r in R]); T = pd.DataFrame([x for r in R for x in r[1]], columns=["m", "modo", "verso", "liv", "soglia", "n"]); print(T.pivot_table(index=["liv", "m", "verso"], columns=["modo", "soglia"], values="n").to_string()); print(T.groupby(["liv", "modo", "soglia"]).n.sum().unstack().to_string())
