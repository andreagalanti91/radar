"""H3 (conferma su seconda sede) e H4 (liquidazioni long nell'ora dell'evento), analisi secondarie del PREREG.

Uso: python3 bt/h3h4.py --sede bybit|spot
Seconda sede: Bybit BTCUSDT perp al minuto (altri/bybit_1m.csv.gz, colonna t in secondi, delta_usd) solo nei minuti
coperti; spot Binance (dati/spot_1m.csv.gz) altrimenti. Liquidazioni: altri/liq_1h.csv (long_liq_usd per ora UTC).
Scrive risultati/tabelle_H3H4.md e risultati/h3h4.json.
"""
import argparse
import json
import os
import numpy as np
import pandas as pd
from comune import BASE, RIS, SOGLIE, ORIZZ, carica_serie, esiti, eventi, periodo, Controlli, boot_diff
FONTI_LIQ = ["binance_cm_BTCUSD_PERP", "gate_BTC_USDT"]
from analisi import riga_stat, fmt_riga, INTEST, pct


def seconda_sede(d, sede):
    t_ms = d["t_ms"]
    n = len(t_ms)
    if sede == "spot":
        return d["delta_spot"], "spot Binance BTCUSDT"
    b = pd.read_csv(os.path.join(BASE, "altri", "bybit_1m.csv.gz"), usecols=["t", "vol_usd", "delta_usd"])
    idx = ((b["t"].to_numpy(np.int64) * 1000 - t_ms[0]) // 60000).astype(np.int64)
    m = (idx >= 0) & (idx < n) & (b["vol_usd"].to_numpy(float) > 0)
    out = np.full(n, np.nan)
    out[idx[m]] = b["delta_usd"].to_numpy(float)[m]
    return out, "Bybit BTCUSDT perp"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sede", choices=("bybit", "spot"), required=True)
    a = ap.parse_args()
    d = carica_serie()
    t_ms, z = d["t_ms"], d["z"]
    es = esiti(d)
    giorno = t_ms // 86_400_000
    per_t = periodo(t_ms)
    ev = {(S, v): eventi(z, t_ms, S, v) for S in SOGLIE for v in (-1, 1)}
    ctr = Controlli(d)  # stesso seed e stesso ordine di analisi.py -> stessi controlli
    ctr.prepara(np.concatenate(list(ev.values())))
    d2, nome_sede = seconda_sede(d, a.sede)
    cop = np.flatnonzero(np.isfinite(d2))
    copertura = (pd.Timestamp(int(t_ms[cop[0]]), unit="ms", tz="UTC").strftime("%Y-%m-%d"),
                 pd.Timestamp(int(t_ms[cop[-1]]), unit="ms", tz="UTC").strftime("%Y-%m-%d"))

    liq = pd.read_csv(os.path.join(BASE, "altri", "liq_1h.csv"))
    liq = liq[liq["fonte"].isin(FONTI_LIQ)].copy()  # Deviazione 16: solo fonti complete, mai sommate
    liq["h"] = (pd.to_datetime(liq["t"], utc=True) - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(hours=1)
    liq["pri"] = liq["fonte"].map({f: k for k, f in enumerate(FONTI_LIQ)})
    liq = liq.sort_values(["h", "pri"]).drop_duplicates("h", keep="first")
    liq_long = liq.set_index("h")["long_liq_usd"]
    liq_fonti = [f"{f} ({(liq['fonte'] == f).sum()} ore)" for f in FONTI_LIQ if (liq["fonte"] == f).any()]
    lh = liq_long.index.to_numpy()
    liq_da, liq_a = lh.min(), lh.max()

    out = {"sede": nome_sede, "copertura_sede": copertura, "liq_fonti": liq_fonti,
           "liq_copertura": [pd.Timestamp(int(liq_da) * 3_600_000, unit="ms", tz="UTC").isoformat(),
                             pd.Timestamp(int(liq_a) * 3_600_000, unit="ms", tz="UTC").isoformat()],
           "tabelle": []}
    md = ["# Tabelle H3/H4 (secondarie; generato da bt/h3h4.py)\n",
          f"Seconda sede: **{nome_sede}**, minuti disponibili {copertura[0]} → {copertura[1]}; eventi fuori copertura "
          "esclusi da H3. Liquidazioni: " + ", ".join(liq_fonti) + f", ore {out['liq_copertura'][0][:16]} → "
          f"{out['liq_copertura'][1][:16]} UTC; eventi fuori copertura esclusi da H4.\n",
          "## H3: VENDITA confermate (delta seconda sede ≤ 0) / solo Binance (> 0)\n", INTEST]
    diff_rows = []
    for S in SOGLIE:
        for P in ("P1", "P2"):
            idx = ev[(S, -1)]
            idx = idx[per_t[idx] == P]
            x = d2[idx]
            conf, solo = idx[np.isfinite(x) & (x <= 0)], idx[np.isfinite(x) & (x > 0)]
            for nome, g in (("CONFERMATO", conf), ("SOLO BINANCE", solo)):
                C = ctr.di(g)
                for h in ORIZZ:
                    s = riga_stat(g, C, es, h, giorno[g], f"{nome}|{S}|{P}|{h}")
                    out["tabelle"].append(dict(gruppo=nome, S=S, P=P, h=h, **s))
                    md.append(fmt_riga(nome, S, P, h, s))
            for h in ORIZZ:
                r = es[h][0]
                b = boot_diff(giorno[conf], r[conf], giorno[solo], r[solo], f"H3diff|{S}|{P}|{h}")
                out["tabelle"].append(dict(gruppo="H3 C−SB", S=S, P=P, h=h, n_c=len(conf), n_sb=len(solo), **b))
                diff_rows.append(f"| {S} | {P} | {h} | {len(conf)} | {len(solo)} | {pct(b['stima'])} [{pct(b['lo'])}; "
                                 f"{pct(b['hi'])}] | {b['p']:.4f} |")
    md += ["\n### Differenza CONFERMATO − SOLO BINANCE (atteso < 0)\n",
           "| S | periodo | h | n conf. | n solo Bin. | differenza [IC95] | p |\n|---|---|---|---|---|---|---|"] + diff_rows

    md += ["\n## H4: VENDITA con / senza liquidazioni long nell'ora UTC dell'evento (solo ore coperte da fonti complete)\n",
           "Attenzione: l'ora dell'evento comprende fino a 59 minuti DOPO t (dato non noto all'ingresso): analisi "
           "descrittiva, non usabile come regola.\n", INTEST]
    diff_rows = []
    for S in SOGLIE:
        for P in ("P1", "P2"):
            idx = ev[(S, -1)]
            idx = idx[per_t[idx] == P]
            ora = t_ms[idx] // 3_600_000
            ll = liq_long.reindex(ora).to_numpy()
            dentro = np.isfinite(ll)  # ora coperta da una fonte completa
            idx, ll = idx[dentro], ll[dentro]
            con, senza = idx[ll > 0], idx[ll <= 0]
            for nome, g in (("CON LIQ. LONG", con), ("SENZA LIQ. LONG", senza)):
                C = ctr.di(g)
                for h in ORIZZ:
                    s = riga_stat(g, C, es, h, giorno[g], f"{nome}|{S}|{P}|{h}")
                    out["tabelle"].append(dict(gruppo=nome, S=S, P=P, h=h, **s))
                    md.append(fmt_riga(nome, S, P, h, s))
            for h in ORIZZ:
                r = es[h][0]
                b = boot_diff(giorno[con], r[con], giorno[senza], r[senza], f"H4diff|{S}|{P}|{h}")
                out["tabelle"].append(dict(gruppo="H4 con−senza", S=S, P=P, h=h, n_con=len(con), n_senza=len(senza),
                                           **b))
                diff_rows.append(f"| {S} | {P} | {h} | {len(con)} | {len(senza)} | {pct(b['stima'])} "
                                 f"[{pct(b['lo'])}; {pct(b['hi'])}] | {b['p']:.4f} |")
    md += ["\n### Differenza CON − SENZA liquidazioni long\n",
           "| S | periodo | h | n con | n senza | differenza [IC95] | p |\n|---|---|---|---|---|---|---|"] + diff_rows
    suf = "" if a.sede == "bybit" else "_spot"
    open(os.path.join(RIS, f"tabelle_H3H4{suf}.md"), "w").write("\n".join(md) + "\n")
    json.dump(out, open(os.path.join(RIS, f"h3h4{suf}.json"), "w"), indent=1, default=float)
    print("\n".join(md[:3]))


if __name__ == "__main__":
    main()
