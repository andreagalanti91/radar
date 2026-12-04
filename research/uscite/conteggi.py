"""uscite · FASE 1 · conteggi (NESSUN rendimento di variante: solo quante operazioni tocca ogni regola e la copertura dei dati)
e «caso finto» della lezione 101 (W3.2 a rischio ridotto contro i criteri a e b: è W3.2, non una variante d'uscita).
Uso: python3 research/uscite/conteggi.py → conteggi.txt"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import regole as R

out = []
# ------------------------------------------------------------------ copertura dei dati F4
out.append("COPERTURA DEI DATI F4 (primo giorno con valore valido del segnale, cioè dopo finestre e ritardi; frame fino al 24/11/2026)")
d = pd.read_csv(HERE / "dati" / "cz_oi_liq.csv", parse_dates=["date"])
out.append("cz_oi_liq.csv: " + " · ".join(f"{a}/{e} {g.date.min().date()}→{g.date.max().date()} (oi {g.oi_usd.notna().sum()}, liq {g.liq_long_usd.notna().sum()})"
                                           for (a, e), g in d.groupby(["asset", "ex"])))
for a in ("BTC", "ETH"):
    z = R.flusso_aggregato(a)
    oi = R._agg(a, "oi_liq", "oi_usd"); lq = R._agg(a, "oi_liq", "liq_long_usd", vuoto_zero=True)
    out.append(f"{a}: flusso aggregato z valido dal {z.dropna().index.min().date()} · OI aggregato dal {oi.dropna().index.min().date()} "
               f"(soglia a 365 g con 180 minimi: segnale dal {(oi.dropna().index.min() + pd.Timedelta(days=184)).date()}) · liquidazioni dal "
               f"{lq.dropna().index.min().date()} (mediana a 90 g con 60 minimi: segnale dal {(lq.dropna().index.min() + pd.Timedelta(days=61)).date()})")
    for fo in R.F4_FONTI:
        l, s = R.segnali(a, False, fo)
        l, s = l[l.index >= "2021-01-01"], s[s.index >= "2021-01-01"]
        out.append(f"   {fo:5s} giorni-segnale dal 2021: contro i long {int(l.sum()):4d} · contro gli short {int(s.sum()):4d} (su {len(l)}) · "
                   f"primo {str(min(l[l].index.min(), s[s].index.min()).date())}")

# ------------------------------------------------------------------ operazioni toccate (solo conteggi)
VAR = [("F0", R.F0()), ("F1", R.F1("G1")), ("F1", R.F1("G2")), ("F2", R.F2(*R.F2_ESEMPIO))] + [("F3", R.F3(Z, q)) for Z, q in R.F3_VARIANTI] \
      + [("F4", R.F4(fo)) for fo in R.F4_FONTI]
out.append("\nOPERAZIONI TOCCATE (conteggi: operazioni della variante con rientro A · operazioni con almeno un'uscita aggiunta · numero di uscite aggiunte per tipo)")
out.append("F2 è contata sull'esempio dell'incarico (+20→+5 …): la configurazione giudicata si sceglie in IS in fase 2. F5 dipende dalle scelte in IS.")
rows = []
for fam, rg in VAR:
    riga = dict(famiglia=fam, regola=rg.nome)
    for a, p in (("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021"), ("BTC", "IS"), ("ETH", "IS"), ("BTC", "OOS"), ("ETH", "OOS")):
        _, r = R.run(a, p, rg, True)
        tr = r["trades"] + ([r["open"]] if r["open"] else [])
        tipi = {}
        for t in tr:
            for u in t["uscite"]:
                if u[3] in ("sl", "tp", "scal", "rest", "dati"):
                    tipi[u[3]] = tipi.get(u[3], 0) + 1
        tocc = sum(1 for t in tr if any(u[3] in ("sl", "tp", "scal", "rest", "dati") for u in t["uscite"]))
        nb = R.run(a, p)["n"]
        riga[f"{a}{p}"] = f"{len(tr)}op(W3.2 {nb}) toccate {tocc} " + ",".join(f"{k}{v}" for k, v in sorted(tipi.items()))
    rows.append(riga)
pd.set_option("display.width", 320); pd.set_option("display.max_colwidth", 60)
out.append(pd.DataFrame(rows).to_string(index=False))

# ------------------------------------------------------------------ caso finto (lezione 101): W3.2 a rischio ridotto
out.append("\nCASO FINTO · W3.2 a rischio ridotto (R allo stop iniziale) contro i criteri (a) capitale ≥ 90% e (b) DD migliore di ≥ 3 punti")
out.append("(la restituzione mediana non cambia con R: è una grandezza di prezzo). Se una riga passasse a+b, il criterio premierebbe il solo effetto scala.")
rows = []
for r in (0.25, 0.225, 0.20, 0.175, 0.15, 0.125, 0.10):
    riga = dict(R=r)
    for a, p in (("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021")):
        fin, dd, _ = R._w32_r(a, p, r)
        f0, d0, _ = R._w32_r(a, p, 0.25)
        riga[f"{a}{p}"] = f"{fin:,} ({fin / f0:.2f}) DD {dd} (Δ{dd - d0:+.1f}) {'a+b' if fin / f0 >= 0.90 and dd - d0 >= 3 else '—'}"
    e = pd.concat([R._w32_r("BTC", "2021", r)[2], R._w32_r("ETH", "2021", r)[2]], axis=1).dropna().sum(axis=1)
    e0 = pd.concat([R._w32_r("BTC", "2021", 0.25)[2], R._w32_r("ETH", "2021", 0.25)[2]], axis=1).dropna().sum(axis=1)
    m, m0 = R.metriche_eq(e, 20000.0), R.metriche_eq(e0, 20000.0)
    riga["insieme2021"] = f"{m['fin']:,} ({m['fin'] / m0['fin']:.2f}) DD {m['dd']} (Δ{m['dd'] - m0['dd']:+.1f}) {'a+b' if m['fin'] / m0['fin'] >= 0.90 and m['dd'] - m0['dd'] >= 3 else '—'}"
    rows.append(riga)
out.append(pd.DataFrame(rows).to_string(index=False))
out.append("\nRIFERIMENTI W3.2 (motore di regole.py, identico a radar.weekly) e buy & hold")
rows = [R.run(a, p) for a, p in R.CAMPIONI] + [R.insieme("2021"), R.insieme("OOS")] + [R.buy_hold(a, p) for a, p in R.CAMPIONI]
out.append(pd.DataFrame(rows).drop(columns=["uscite_agg", "op_toccate"]).to_string(index=False))
txt = "\n".join(out)
print(txt)
(HERE / "conteggi.txt").write_text(txt + "\n")
