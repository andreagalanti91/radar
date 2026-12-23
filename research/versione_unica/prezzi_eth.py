"""Prezzi veri delle opzioni ETH ai segnali di W3.2 (Deribit, API pubblica dello storico). Regole nel PREREG. Uscita: opzioni_eth.csv.
Contratto: fra quelli quotati all'ingresso (creation_timestamp), venerdì più vicino a 30 giorni fra 20 e 50, prezzo d'esercizio più vicino all'indice."""
import json, sys, time, urllib.request, warnings
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
warnings.filterwarnings("ignore"); H = Path(__file__).resolve().parent; R = H.parents[1]; sys.path.insert(0, str(R))
B = "https://history.deribit.com/api/v2/public/"; C = H / "cache"; C.mkdir(exist_ok=True); FINE = "2026-12-21"


def get(nome, q):
    p = C / f"{nome}.json"
    if p.exists(): return json.loads(p.read_text())
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(B + q, headers={"User-Agent": "research-client"}), timeout=60) as r: x = json.loads(r.read())["result"]
            p.write_text(json.dumps(x)); return x
        except Exception as e:
            if k == 3: raise
            time.sleep(2 * (k + 1))


def contratti():
    x = get("strumenti_scaduti", "get_instruments?currency=ETH&kind=option&expired=true&count=10000") + get("strumenti_vivi", "get_instruments?currency=ETH&kind=option&expired=false")
    d = pd.DataFrame([{k: z[k] for k in ("instrument_name", "strike", "option_type", "expiration_timestamp", "creation_timestamp")} for z in x]).drop_duplicates("instrument_name")
    d["scad"], d["nato"] = pd.to_datetime(d.expiration_timestamp, unit="ms"), pd.to_datetime(d.creation_timestamp, unit="ms"); return d


def candele(i, t):
    """Candele orarie del contratto con scambi avvenuti, ±24 ore da t: (ora, prezzo nella moneta, volume)."""
    a, b = (int((t + pd.Timedelta(hours=h)).timestamp() * 1000) for h in (-24, 24)); p = C / f"{i}_{t:%Y%m%d%H}_c.json"
    if p.exists(): x = json.loads(p.read_text())
    else:
        u = f"https://www.deribit.com/api/v2/public/get_tradingview_chart_data?instrument_name={i}&start_timestamp={a}&end_timestamp={b}&resolution=60"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=30) as r: x = json.loads(r.read())["result"]
        p.write_text(json.dumps(x))
    return [(pd.Timestamp(m, unit="ms"), c, v) for m, c, v in zip(x.get("ticks", []), x.get("close", []), x.get("volume", [])) if v]


def spot(cur, t):
    x = json.loads((C / f"spot_{cur}_{t:%Y%m%d%H}.json").read_text()) if (C / f"spot_{cur}_{t:%Y%m%d%H}.json").exists() else None
    if x is None:
        u = f"https://data-api.binance.vision/api/v3/klines?symbol={cur}USDT&interval=1h&startTime={int(t.timestamp() * 1000)}&limit=1"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-client"}), timeout=30) as r: x = json.loads(r.read())
        (C / f"spot_{cur}_{t:%Y%m%d%H}.json").write_text(json.dumps(x))
    return float(x[0][4])


def vicino(i, t):
    """Candela con scambi più vicina a t: prezzo nella moneta e indice della stessa ora."""
    x = candele(i, t); cur = i[:3]
    for h in (6, 24):
        y = [z for z in x if abs((z[0] + pd.Timedelta(minutes=30) - t).total_seconds()) <= h * 3600]
        if y: z = min(y, key=lambda q: abs((q[0] + pd.Timedelta(minutes=30) - t).total_seconds())); return dict(price=z[1], index_price=spot(cur, z[0]), iv=None), len(y), h
    return None, 0, None


def segnali():
    from radar import weekly as W
    from radar.data import load_asset
    from radar.features import build_features
    f = build_features(load_asset("ETH")); f = f[f.close.notna()][:FINE]; r = W.simulate(f); return f, r["trades"] + ([r["open"]] if r["open"] else [])


def una(a):
    t, D, f = a; t0 = pd.Timestamp(t["entry"]) + pd.Timedelta(hours=12); S0 = float(f.open[t["entry"]]); tipo = "call" if t["side"] == "long" else "put"
    d = D[(D.option_type == tipo) & (D.nato <= t0) & (D.scad.dt.dayofweek == 4)].copy(); d["gg"] = (d.scad.dt.normalize() - t0.normalize()).dt.days; d = d[d.gg.between(20, 50)]
    if d.empty: return dict(entra=t["entry"], lato=t["side"], nota="nessuna scadenza quotata fra 20 e 50 giorni")
    g = min(d.gg.unique(), key=lambda x: (abs(x - 30), x)); d = d[d.gg == g].assign(dk=lambda x: (x.strike - S0).abs()).sort_values("dk"); x0 = None
    for n, c in enumerate(d.head(4).itertuples()):                       # il più vicino; se senza scambi in ±24 ore, il successivo
        x0, ns, h = vicino(c.instrument_name, t0)
        if x0: break
    if not x0: return dict(entra=t["entry"], lato=t["side"], contratto=d.instrument_name.iloc[0], gg=int(g), nota="nessuno scambio")
    S, P = x0["index_price"], x0["price"] * x0["index_price"]; costo = P * 1.03 + min(.0003 * S, .125 * P); fine = pd.Timestamp(t["exit"]) if t.get("exit") else pd.Timestamp(FINE); r = {}
    if c.scad.normalize() <= fine:
        ST = float(f.open[c.scad.normalize()]) if c.scad.normalize() in f.index else None; px = regol(c.scad); ST = px or ST; r["cons"] = bool(px)
        v = max(ST - c.strike, 0) if tipo == "call" else max(c.strike - ST, 0); val, esce, fu = v - min(.0002 * ST, .125 * v), c.scad.normalize(), "scadenza"
    else:
        t1 = fine + pd.Timedelta(hours=12); x1, _, h1 = vicino(c.instrument_name, t1); esce = fine; aperta = not t.get("exit")
        if x1: P1, S1 = x1["price"] * x1["index_price"], x1["index_price"]; fu = f"scambio ±{h1}h" + (" (ancora aperta)" if aperta else "")
        else:
            sys.path.insert(0, str(H.parent / "w32_unita")); import wu as U; S1 = float(f.close[esce]); x0["iv"] = 100 * viva(tipo, S, c.strike, (c.scad - t0).total_seconds() / 86400 / 365, P, U); P1 = U.bs("C" if tipo == "call" else "P", S1, c.strike, (c.scad - t1).total_seconds() / 86400 / 365, x0["iv"] / 100); fu = "stima (vol. d'ingresso)"
        val = P1 * .97 - min(.0003 * S1, .125 * P1)
    return dict(entra=t["entry"], lato=t["side"], contratto=c.instrument_name, gg=int(g), strike=c.strike, scad=str(c.scad.date()), indice=S, premio=round(P, 2), premio_pct=round(P / S * 100, 2), scambi=ns, finestra=h, ordine=n, esce=str(esce.date()), uscita=fu + ("" if r.get("cons", True) else " (prezzo 00:00)"), mult=round(max(val, 0) / costo, 4), nota="")


def regol(scad):
    """Prezzo di consegna ufficiale Deribit del giorno di scadenza (08:00 UTC)."""
    return CONS.get(str(scad.date()))


def viva(tipo, S, K, T, P, U):
    """Volatilità implicita del premio pagato (bisezione)."""
    a, b = .05, 5.
    for _ in range(60):
        m = (a + b) / 2; a, b = (m, b) if U.bs("C" if tipo == "call" else "P", S, K, T, m) < P else (a, m)
    return a


def controllo_btc():
    """Il metodo delle candele sulle opzioni BTC con premio vero noto."""
    d = pd.read_csv(R / "research/opzioni_import/storico_prezzi_veri.csv"); r = []
    for x in d[d.entra >= "2021"].itertuples():
        z, _, h = vicino(x.contratto, pd.Timestamp(x.entra) + pd.Timedelta(hours=12)); r.append((x.entra, x.contratto, round(100 * x.premio, 2), round(100 * z["price"], 2) if z else None, h))
    r = pd.DataFrame(r, columns=["entra", "contratto", "vero", "candele", "ore"]); r["scarto"] = (r.candele / r.vero - 1).round(3); return r


def consegne():
    r = {}
    for o in range(0, 2600, 100):
        with urllib.request.urlopen(urllib.request.Request(f"https://www.deribit.com/api/v2/public/get_delivery_prices?index_name=eth_usd&offset={o}&count=100", headers={"User-Agent": "research-client"}), timeout=30) as x: r |= {z["date"]: float(z["delivery_price"]) for z in json.loads(x.read())["result"]["data"]}
    return r


if __name__ == "__main__":
    k = controllo_btc(); print(k.to_string(index=False)); print("scarto mediano assoluto", k.scarto.abs().median(), "· senza prezzo", int(k.candele.isna().sum())); CONS = consegne(); print(len(CONS), "consegne dal", min(CONS)); f, T = segnali(); D = contratti(); print(len(D), "contratti ETH, dal", D.nato.min().date())
    with ThreadPoolExecutor(5) as e: r = list(e.map(una, [(t, D, f) for t in T]))
    d = pd.DataFrame(r); d.to_csv(H / "opzioni_eth.csv", index=False); print(d.drop(columns=["nota"]).to_string(index=False)); print(d.nota[d.nota.fillna("") != ""].tolist())
