"""Il voto di ogni livello vicino se BTC ci arrivasse adesso. Modello addestrato su tutto lo storico BTC ed ETH; contesto dalle candele a 15 minuti di oggi."""
import sys, json, time, numpy as np, v, m
sys.path.append("/tmp/claude-0/s/531790966300/scratchpad/wt"); import requests
from radar import dwell_vivi as V
T = {s: v.tocchi(m.Min(s), s) for s in ("BTC", "ETH")}; X = np.concatenate([t["X"] for t in T.values()]); y = np.concatenate([t["y"] for t in T.values()]); r = np.clip(np.concatenate([t["esi"][1][:, 0] for t in T.values()]), -.03, .06); M = y >= 2018; X, y, r = X[M], y[M], r[M]
cv = np.zeros(len(y))
for b in np.unique(y): z = y == b; cv[z] = v.voti(0, X[~z], r[~z], X[z])
so = np.quantile(cv, .9); ora = int(time.time() * 1000); c = V.candele(ora, requests.get); L = V.calcola(c, V.miei()); px = c[-1, 3]; Q = V.Q; t = c[:, 0]
gm = time.gmtime(ora / 1000); im = (ora // V.G - (gm.tm_mday - 1)) * V.G; q = c[t >= im]; vm = (q[:, 1:4].mean(1) * q[:, 4]).sum() / q[:, 4].sum(); lun = (ora // V.G - gm.tm_wday) * V.G; w = c[(t >= lun - 7 * V.G) & (t < lun)]; wh, wl = w[:, 1].max(), w[:, 2].min()
k = requests.get("https://data-api.binance.vision/api/v3/klines", params=dict(symbol="BTCUSDT", interval="1d", limit=201), timeout=9).json(); d = np.array([float(x[4]) for x in k])[:-1]; tr = np.sign(d[-1] - d.mean()); lv = np.sort([x["prezzo"] for x in L]); o = (ora % V.G) / V.G * 2 * np.pi; out = []
for x in L:
    p = x["prezzo"]
    if abs(p / px - 1) > .09: continue
    s = -1 if p > px else 1; pr = p * (1 + s * .001); R = lambda n: -(pr / c[-n, 3] - 1) * s; pos = (pr - wl) / (wh - wl); u = c[-96:]; amp = max(u[:, 1].max(), p) / min(u[:, 2].min(), p) - 1
    olt = lv[lv > p * 1.008] if s < 0 else lv[lv < p * .992][::-1]; die = lv[lv < p * .992][::-1] if s < 0 else lv[lv > p * 1.008]; S = abs(olt[0] / pr - 1) + .002 if len(olt) else .025; Tt = abs(die[0] / pr - 1) if len(die) else .02; S = S if .008 <= S <= .05 else .025; Tt = Tt if .008 <= Tt <= .06 else .02
    f = np.array([[R(96), R(16), R(4), R(672), (pr / vm - 1) * s, tr * s, 1 - pos if s > 0 else pos, amp, S, Tt, abs(p / (round(p / 1000) * 1000) - 1), x["tipo"] in ("memoria", "tuo"), s, gm.tm_wday >= 5, np.sin(o), np.cos(o)]], float)
    vo = float(v.voti(0, X, r, f)[0]); out.append(dict(prezzo=p, tipo=x["tipo"], verso="short" if s < 0 else "long", corsa=float(R(96)), voto=vo, entra=bool(vo > so)))
    print(f"{p:8.0f} {x['tipo']:8s} {out[-1]['verso']:5s} corsa 24h {R(96)*100:+.1f}% voto {vo*1e4:+.1f} pb {'ENTRA' if vo > so else 'no'}")
print("prezzo", px, "soglia", so * 1e4); json.dump(dict(prezzo=float(px), soglia=float(so), livelli=out), open(v.Q / "cache/oggi.json", "w"))
W = dict((tuple(k), z) for k, z in np.load(v.Q / "cache/ops.npy", allow_pickle=True))[(0, 1, 1)]; n = 0; co = []
for j, t in enumerate(T.values()): e = {(a, b): i for i, (a, b) in enumerate(zip(t["e"], t["s"]))}; co += [t["X"][e[(int(z[1]), z[3])]] for z in W[W[:, 2] == j]]
co = np.array(co); print("operazioni scelte: corsa 24h mediana", np.median(co[:, 0]), "quota ≥3%", (co[:, 0] >= .03).mean(), "≥5%", (co[:, 0] >= .05).mean(), "ampiezza mediana", np.median(co[:, 7]), "weekend", co[:, 13].mean())
