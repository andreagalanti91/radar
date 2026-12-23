"""Rotazione BTC-oro, W3.2 + oro, opzioni vendute, short prima degli sblocchi."""
from comune import *
import inspect, json
os.chdir(RIC / "tre_nuove"); sys.path[:0] = [str(RIC / "tre_nuove")]
import tn as N, run as R
ES = {k: v for x in "ABC" for k, v in json.loads((RIC / f"tre_nuove/esiti_{x}.json").read_text()).items()}; DA, A1 = R.DA, R.A1
G = "Oro, opzioni vendute, sblocchi"
b, g = (pd.read_csv(RIC / f"tre_nuove/dati/{k}.csv", index_col=0, parse_dates=True).iloc[:, 0] for k in ("btc", "gld")); P = pd.DataFrame({"btc": b, "oro": g.reindex(b.index, method="ffill")})[:A1]


def rotazione(n, nome, sett, tetto, testo):
    q = N.quote_rot(P, sett, tetto); e, per, _ = N.conto_rot(P, q, DA, A1); r = P.pct_change().fillna(0.0)[DA:A1]; Q = q.reindex(P.index).ffill().shift(1)[DA:A1].fillna(0.0); giro = (Q - Q.shift(1).fillna(0)).abs(); cost = pd.DataFrame({"btc": giro.btc * .001, "oro": giro.oro * .0005}); pr = e.shift(1).fillna(1.); out = []
    for a, nm in (("btc", "BTC"), ("oro", "Oro (ETF GLD)")):                          # un'operazione = periodo con la moneta in portafoglio
        d = (Q[a] * r[a] - cost[a]) * pr * K0; dentro = (Q[a] > 0).to_numpy(); i = 0; L = len(Q)
        while i < L:
            if not dentro[i]: i += 1; continue
            j = i
            while j + 1 < L and dentro[j + 1]: j += 1
            u = d.iloc[i:j + 1].sum() + (d.iloc[j + 1] if j + 1 < L else 0); g0 = Q.index[i] - N.G; ap = j == L - 1       # il costo d'uscita cade il giorno dopo
            out.append(op(nm, 1, g0, None if ap else Q.index[j], float(P[a][g0]), float(P[a][Q.index[j]]), float(Q[a].iloc[i] * pr.iloc[i] * K0), float(u), "ancora aperta" if ap else "l'altro è più forte, o entrambi scendono")); i = j + 1
    salva(n, nome, G, testo, e * K0, out, ES[n]["sola"]["finale"], 60, nota="Il calo supera il limite del 10% chiesto dall'utente.")


rotazione("A1", "Rotazione BTC-oro 8 settimane", (8,), None, "Ogni mercoledì confronta BTC e oro nelle ultime 8 settimane: tiene quello salito di più. Se scendono entrambi resta in dollari.")
rotazione("A2", "Rotazione BTC-oro 4/8/12 settimane", (4, 8, 12), None, "Come la rotazione a 8 settimane, dividendo il conto fra tre misure: 4, 8 e 12 settimane.")
rotazione("A3", "Rotazione BTC-oro con volatilità limitata", (4, 8, 12), .4, "Come la 4/8/12, ma riduce le quote quando la volatilità supera il 40% l'anno.")
# A4
ix = R.W32.index; ro = P.oro.pct_change().fillna(0).reindex(ix); mer = P.oro[P.index.dayofweek == 2]; s = (mer > mer.shift(12)).astype(float); s = pd.Series(s.to_numpy(), s.index + N.G).reindex(P.index).ffill().shift(1).reindex(ix).fillna(0); tot = 0; out = []
for a, r in R.RR.items():
    x = pd.Series(1.0, ix); tr = r["trades"] + ([r["open"]] if r["open"] else [])
    for t in tr: x[T(t["entry"]):T(t.get("exit") or ix[-1])] = max(0.0, 1 - t["expo"])
    q = s * x; dq = (q - q.shift(1).fillna(0)).abs(); re_ = R.EQ[a].pct_change().fillna(R.EQ[a].iloc[0] - 1); oro = q * ro - dq * .0005; e = (1 + re_ + oro).cumprod() / 2; pr = e.shift(1).fillna(.5); tot = tot + e; dw, do = re_ * pr * K0, oro * pr * K0
    for t in tr: ap = not t.get("exit"); z = ix[-1] if ap else T(t["exit"]); out.append(op(a, t["side"], t["entry"], None if ap else z, t["entry_px"], float(R.FF[a].close[z]) if ap else t["exit_px"], t["expo"] * float(pr[T(t["entry"])]) * K0, float(dw[T(t["entry"]):z].sum()), MOT.get(None if ap else t["reason"], t.get("reason"))))
    i = 0; d_ = (q > 0).to_numpy()
    while i < len(q):
        if not d_[i]: i += 1; continue
        j = i
        while j + 1 < len(q) and d_[j + 1]: j += 1
        ap = j == len(q) - 1; out.append(op(f"Oro (conto {a})", 1, q.index[i] - N.G, None if ap else q.index[j], float(P.oro[q.index[i] - N.G]), float(P.oro[q.index[j]]), float(q.iloc[i] * pr.iloc[i] * K0), float(do.iloc[i:j + 1].sum() + (do.iloc[j + 1] if not ap else 0)), "ancora aperta" if ap else "oro sotto il valore di 12 settimane prima, o capitale tornato a W3.2")); i = j + 1
salva("A4", "W3.2 + oro nella parte ferma", G, "W3.2 invariata; i soldi che W3.2 non usa comprano oro quando l'oro è sopra il valore di 12 settimane prima.", tot * K0, out, ES["A4"]["sola"]["finale"], 60, nota="Gran parte del merito è della salita dell'oro nel 2023–26: tenere sempre l'oro avrebbe reso +801% in tutto.")
# C
src = inspect.getsource(N.short_sblocchi); v0 = 'peso=(u - p["c0"]) / p["cap"], motivo=mot)'; assert src.count(v0) == 1
src = src.replace(v0, 'peso=(u - p["c0"]) / p["cap"], motivo=mot, usd=u - p["c0"], n=p["n"], pin=p["px"], pout=px)').replace("return pd.Series(eq, ix)[da:a], es", 'return pd.Series(eq, ix)[da:a], es, [dict(serie=p["s"], entra=ix[p["i"]], usd=p["m"] - p["c0"], n=p["n"], pin=p["px"], pout=C[i1, p["j"]]) for p in pos]'); ns = dict(N.__dict__); exec(src, ns)
d = pd.read_csv(RIC / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); d = d[~d.serie.str.contains("#|SETTLED|BTCUSDT|USDCUSDT")]; cal = pd.date_range(d.data.min(), A1); MM = {k: d.pivot(index="data", columns="serie", values=v).reindex(cal) for k, v in (("open", "open"), ("high", "high"), ("close", "close"), ("f", "f"), ("vm", "quote_volume"))}
MM["vm"] = MM["vm"].rolling(30, min_periods=20).mean().shift(1); BT = R.FF["BTC"][["open", "close", "funding"]].reindex(cal); BT["funding"] = BT.funding.fillna(0); c = R.FF["BTC"].close; sotto = (c < c.ewm(span=50, adjust=False).mean()).shift(1).reindex(cal).fillna(False).to_numpy(bool)
EV = N.eventi(pd.read_csv(RIC / "tre_nuove/dati/sblocchi.csv.gz"), pd.read_csv(RIC / "tre_nuove/dati/mappa.csv"))
for n, nome, kw, testo in (("C1", "Short prima degli sblocchi", dict(prima=30, dopo=0), "Vende allo scoperto una moneta 30 giorni prima che si sblocchi almeno il 5% dei suoi token; chiude il giorno dello sblocco. Stop 30%, massimo 4 posizioni."), ("C2", "Short prima degli sblocchi, coperto con BTC", dict(prima=30, dopo=0, coperta=True), "Come sopra, comprando BTC per lo stesso importo: guadagna se la moneta fa peggio di BTC, anche in un mercato che sale."),
                           ("C3", "Short da 14 giorni prima a 14 dopo lo sblocco", dict(prima=14, dopo=14, coperta=True), "Short coperto con BTC, aperto 14 giorni prima dello sblocco e chiuso 14 giorni dopo."), ("C4", "Short prima degli sblocchi, solo con BTC debole", dict(prima=30, dopo=0, filtro=sotto), "Short 30 giorni prima dello sblocco, solo se BTC è sotto la media a 50 giorni.")):
    e, es, ap = ns["short_sblocchi"](EV, MM, BT, DA, A1, **kw); nm = lambda z: z.replace("USDT", "")  # noqa: E731
    o = [op(nm(x["serie"]), -1, x["entra"], x["esce"], x["pin"], x["pout"], x["n"] * K0, x["usd"] * K0, "stop 30%" if x["motivo"] == "stop" else "data prevista") for x in es] + [op(nm(x["serie"]), -1, x["entra"], None, x["pin"], x["pout"], x["n"] * K0, x["usd"] * K0, "ancora aperta") for x in ap]
    salva(n, nome, G, testo, e * K0, o, ES[n]["sola"]["finale"], 2, nota="Il guadagno comprende la copertura in BTC." if kw.get("coperta") else "")


