"""uscite · FASE 2 · famiglia F4 (uscite informate dai dati) · PREREG.md §4–§7, §9. Regole e motore: `regole.py` (non modificato).
Uso: python3 research/uscite/run_F4.py [n_placebo] → ris_F4.csv, placebo_F4.csv e testo a video (riportato in note_F4.md).

Varianti (ruolo "variante"): F4-FLOW, F4-DVOL, F4-MVRV; F4-OI e F4-LIQ sono descrittive / solo OOS (dati dal 25/10/2022), NON
promuovibili, ma contate in m = 14 e con placebo. Vicini del criterio (e) = R.F4_VICINI (ruolo "vicino"); attivazione +10/+20%
= sensibilità (ruolo "sensibilita_att": etichetta solo per distinguerli dai vicini del §4); "senza_f0" = la sola regola dati.
Qui NON c'è nessuna definizione di segnale usata dal motore: le funzioni `mio_*` sono una RICOSTRUZIONE INDIPENDENTE dai file
grezzi, usata solo per (1) verificare che coincida con R.segnali, (2) verificare l'assenza di sguardo al futuro per troncamento,
(3) mostrare valore e soglia a ogni segnale, (4) leggere lo stato di oggi oltre la fine dei frame (solo informativo)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import regole as R  # noqa: E402

ROOT = R.ROOT
EX = ["binance", "bybit", "okx"]
FONTI = list(R.F4_FONTI)                       # FLOW, OI, LIQ, DVOL, MVRV
PROMUOVIBILI = ("FLOW", "DVOL", "MVRV")
N_PLACEBO = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
pd.set_option("display.width", 330); pd.set_option("display.max_columns", 60); pd.set_option("display.max_colwidth", 70)


def P(*a):
    print(*a, flush=True)


# ====================================================================================== 1. copertura reale delle serie
def _grezzo(nome):
    return pd.read_csv(HERE / "dati" / f"cz_{nome}.csv", parse_dates=["date"])


def copertura():
    P("=" * 30, "1. COPERTURA REALE DELLE SERIE (file grezzi; frame fino al", R.END, ")")
    for nome in ("storico", "oi_liq"):
        d = _grezzo(nome)
        ult = d.date.max()
        P(f"cz_{nome}.csv: ultimo giorno del file {ult.date()} (scartato dal motore: R._serie_cz usa date < massimo) · timestamp = "
          f"mezzanotte UTC della data: {bool((pd.to_datetime(d.t, unit='s') == d.date).all())}")
        cols = [c for c in d.columns if c not in ("asset", "ex", "t", "date", "o", "c")]
        for (a, e), g in d.groupby(["asset", "ex"]):
            g = g.sort_values("date")
            buchi = pd.date_range(g.date.min(), g.date.max()).difference(g.date)
            nan = {c: [str(x.date()) for x in g.loc[g[c].isna(), "date"]] for c in cols}
            zer = {c: [str(x.date()) for x in g.loc[g[c] == 0, "date"]] for c in cols}
            P(f"   {a}/{e}: {g.date.min().date()}→{g.date.max().date()} · righe {len(g)} · giorni mancanti {len(buchi)} · doppioni {int(g.date.duplicated().sum())}"
              f" · vuoti " + ", ".join(f"{c} {len(v)}{(' ' + str(v)) if 0 < len(v) <= 8 else ''}" for c, v in nan.items())
              + " · zeri " + ", ".join(f"{c} {len(v)}{(' ' + str(v)) if 0 < len(v) <= 8 else ''}" for c, v in zer.items()))
    for a in ("BTC", "ETH"):
        for lungo in ((True, False) if a == "BTC" else (False,)):
            f = R.M.frame(a, long=lungo); f = f[f.close.notna()]
            P(f"{a} frame {'lungo' if lungo else 'tool/asset2'}: {f.index.min().date()}→{f.index.max().date()} · giorni mancanti "
              f"{len(pd.date_range(f.index.min(), f.index.max()).difference(f.index))} · pf14z vuoto dal 2018: {int(f.loc['2018':, 'pf14z'].isna().sum())}"
              f" (ultimo vuoto {f.loc['2018':, 'pf14z'][f.loc['2018':, 'pf14z'].isna()].index.max()})")
        z = R.flusso_aggregato(a).dropna()
        P(f"{a} FLOW: z aggregato dei 3 exchange valido {z.index.min().date()}→{z.index.max().date()} · giorni senza valore nell'intervallo "
          f"{len(pd.date_range(z.index.min(), z.index.max()).difference(z.index))} · prima vale il pf14z del frame (Binance; proxy fino al 09/2019)")
        for col, vz in (("oi_usd", False), ("liq_long_usd", True), ("liq_short_usd", True)):
            x = R._agg(a, "oi_liq", col, vuoto_zero=vz).dropna()
            P(f"{a} {col}: aggregato {x.index.min().date()}→{x.index.max().date()} · giorni mancanti {len(pd.date_range(x.index.min(), x.index.max()).difference(x.index))}"
              f" · zeri {int((x == 0).sum())}")
        d1 = pd.read_csv(ROOT / "research" / "opzioni_direzione" / "dati" / f"dvol_{a}_1D.csv", parse_dates=["t"]).set_index("t")["close"]
        dh = pd.read_csv(ROOT / "research" / "opzioni_direzione" / "dati" / f"dvol_{a}_3600.csv", parse_dates=["t"]).set_index("t")["close"]
        ore = dh.groupby(dh.index.normalize()).count()
        P(f"{a} DVOL: {d1.index.min().date()}→{d1.index.max().date()} · righe {len(d1)} · giorni mancanti {len(pd.date_range(d1.index.min(), d1.index.max()).difference(d1.index))}"
          f" · doppioni {int(d1.index.duplicated().sum())} · ultimo giorno con {int(ore.iloc[-1])} ore su 24 (INCOMPLETO, {ore.index[-1].date()}: oltre la fine del frame, "
          f"non entra nel backtest; il codice non lo scarta) · la chiusura giornaliera = ultima ora dello stesso giorno (scarto massimo "
          f"{float((d1 - dh.groupby(dh.index.normalize()).last()).abs().max()):.3f})")
        path = ROOT / "research" / "utxo_pl" / "mvrv.csv" if a == "BTC" else ROOT / "research" / "dati_nuovi" / "data" / "mvrv" / "eth_mvrv.csv"
        m = pd.read_csv(path, parse_dates=["date"]).set_index("date")["mvrv"].astype(float)
        f = R.M.frame(a, long=False); r = f.close.pct_change()
        P(f"{a} MVRV: {m.index.min().date()}→{m.index.max().date()} · righe {len(m)} · giorni mancanti {len(pd.date_range(m.index.min(), m.index.max()).difference(m.index))}"
          f" · soglia a 1.460 giorni piena dal {m.index[1460].date()} · allineamento: corr(ΔMVRV, rendimento dello stesso giorno) "
          f"{m.pct_change().reindex(r.index).corr(r):.3f}, del giorno dopo {m.pct_change().shift(1).reindex(r.index).corr(r):.3f}")
        cz = _grezzo("storico"); cz = cz[(cz.asset == a) & (cz.ex == "binance")].set_index("date")["c"]
        j = pd.concat([f.close, cz, cz.shift(1)], axis=1, keys=["f", "c0", "c1"]).dropna()
        P(f"{a} allineamento Coinalyze: scarto mediano fra chiusura Coinalyze e chiusura del frame, stessa data {float((j.c0 / j.f - 1).abs().median()) * 100:.3f}% · "
          f"spostata di un giorno {float((j.c1 / j.f - 1).abs().median()) * 100:.3f}%")


# ====================================================================================== 2. ricostruzione indipendente dei segnali
def _agg3(asset, nome, col, zero=False, taglio=None, scarta_ultimo=True):
    d = _grezzo(nome)
    if scarta_ultimo:
        d = d[d.date < d.date.max()]
    if taglio is not None:
        d = d[d.date <= taglio]
    d = d[(d.asset == asset) & d.ex.isin(EX)]
    v = d.pivot(index="date", columns="ex", values=col).reindex(columns=EX)
    righe = d.pivot(index="date", columns="ex", values="t").reindex(columns=EX).notna().all(axis=1)
    s = v.fillna(0.0).sum(axis=1) if zero else v.sum(axis=1, skipna=False)
    return s.where(righe)


def _dvol(asset, taglio=None, scarta_ultimo=False):
    d = pd.read_csv(ROOT / "research" / "opzioni_direzione" / "dati" / f"dvol_{asset}_1D.csv", parse_dates=["t"]).set_index("t")["close"]
    if scarta_ultimo:
        d = d.iloc[:-1]
    return d if taglio is None else d[d.index <= taglio]


def _mvrv(asset, taglio=None):
    path = ROOT / "research" / "utxo_pl" / "mvrv.csv" if asset == "BTC" else ROOT / "research" / "dati_nuovi" / "data" / "mvrv" / "eth_mvrv.csv"
    m = pd.read_csv(path, parse_dates=["date"]).set_index("date")["mvrv"].astype(float)
    return m if taglio is None else m[m.index <= taglio]


def mio(close, pf14z, asset, fonte, par, taglio=None, mvrv=None, dvol=None):
    """Ricostruzione dal testo del PREREG §4. Ritorna DataFrame sull'indice di `close`: long, short (segnale del giorno t, dati
    fino a t−1), valore e soglia del GIORNO DEL DATO (t−1 rispetto al segnale). taglio = ultimo giorno di dati esterni ammesso."""
    ix, p = close.index, dict(par)
    c = close if taglio is None else close.where(ix <= taglio)
    out = pd.DataFrame(index=ix)
    if fonte == "FLOW":
        v, bv = _agg3(asset, "storico", "v", taglio=taglio), _agg3(asset, "storico", "bv", taglio=taglio)
        rap = (2 * bv - v).rolling(14).sum() / v.rolling(14).sum()
        z = ((rap - rap.rolling(180, min_periods=90).mean()) / rap.rolling(180, min_periods=90).std()).reindex(ix)
        pz = pf14z if taglio is None else pf14z.where(ix <= taglio)
        s = z.where(z.notna(), pz)
        lf = s.rolling(3, min_periods=2).mean().shift(1)                     # media a 3 giorni, ritardata di un giorno
        n = int(p["n"])
        neg = pd.Series(np.where(lf.isna(), 0, lf < 0), ix).astype(int)
        pos = pd.Series(np.where(lf.isna(), 0, lf > 0), ix).astype(int)
        out["long"], out["short"] = neg.rolling(n).sum() == n, pos.rolling(n).sum() == n
        out["valore"], out["soglia"] = lf, 0.0
        out["fonte_flusso"] = np.where(z.notna(), "3 exchange", "pf14z frame")
        return out
    if fonte == "OI":
        oi = _agg3(asset, "oi_liq", "oi_usd", taglio=taglio).reindex(ix) / c
        n = int(p["n"])
        ch = oi / oi.shift(n) - 1
        thr = ch.shift(1).rolling(365, min_periods=180).quantile(p["q"])
        mv = c / c.shift(n) - 1
        giu = (ch < thr) & thr.notna() & ch.notna()
        out["long"], out["short"] = (giu & (mv < 0)).shift(1, fill_value=False), (giu & (mv > 0)).shift(1, fill_value=False)
        out["valore"], out["soglia"], out["prezzo_3g"] = ch.shift(1), thr.shift(1), mv.shift(1)
        return out
    if fonte == "LIQ":
        for lato, col in (("long", "liq_long_usd"), ("short", "liq_short_usd")):
            x = _agg3(asset, "oi_liq", col, zero=True, taglio=taglio).reindex(ix)
            med = x.shift(1).rolling(int(p["win"]), min_periods=int(p["win"] * 2 / 3)).median()
            out[lato] = ((x >= p["k"] * med) & (med > 0) & x.notna()).shift(1, fill_value=False)
            out[f"valore_{lato}"], out[f"soglia_{lato}"] = x.shift(1), (p["k"] * med).shift(1)
        return out
    if fonte == "DVOL":
        d = (_dvol(asset, taglio) if dvol is None else dvol).reindex(ix)
        thr = d.shift(1).rolling(365, min_periods=180).quantile(p["q"])
        hot = ((d > thr) & thr.notna() & d.notna()).shift(1, fill_value=False)
        out["long"], out["short"], out["valore"], out["soglia"] = hot, hot, d.shift(1), thr.shift(1)
        return out
    if fonte == "MVRV":
        m = _mvrv(asset, taglio) if mvrv is None else mvrv
        lo = m.shift(1).rolling(1460, min_periods=1460).quantile(p["q"])
        hi = m.shift(1).rolling(1460, min_periods=1460).quantile(1 - p["q"])
        out["long"] = ((m > hi) & hi.notna()).reindex(ix, fill_value=False).shift(1, fill_value=False)
        out["short"] = ((m < lo) & lo.notna()).reindex(ix, fill_value=False).shift(1, fill_value=False)
        out["valore"], out["soglia_long"], out["soglia_short"] = m.reindex(ix).shift(1), hi.reindex(ix).shift(1), lo.reindex(ix).shift(1)
        return out
    raise ValueError(fonte)


def _frame(asset, lungo):
    f = R.M.frame(asset, long=lungo)
    return f[f["close"].notna()]


def verifica_segnali():
    P("\n" + "=" * 30, "2. RICOSTRUZIONE INDIPENDENTE DEI SEGNALI E SGUARDO AL FUTURO")
    for a, lungo in (("BTC", True), ("BTC", False), ("ETH", False)):
        f = _frame(a, lungo)
        for fo in FONTI:
            for par in [R.F4_PAR[fo]] + R.F4_VICINI[fo]:
                l, s = R.segnali(a, lungo, fo, par)
                m = mio(f.close, f.pf14z, a, fo, par)
                dl, ds = int((l.reindex(f.index).to_numpy(bool) != m["long"].to_numpy(bool)).sum()), int((s.reindex(f.index).to_numpy(bool) != m["short"].to_numpy(bool)).sum())
                if par == R.F4_PAR[fo] or dl or ds:
                    P(f"   {a} {'lungo' if lungo else 'corto'} {fo:5s} {dict(par)}: giorni diversi fra regole.py e ricostruzione: long {dl}, short {ds} (su {len(f)})"
                      f" · giorni-segnale long {int(l.sum())}, short {int(s.sum())}")
    # troncamento: il segnale del giorno X ricalcolato con i dati esterni fermi a X−1 deve essere identico
    rng = np.random.default_rng(4)
    for a in ("BTC", "ETH"):
        f = _frame(a, False)
        giorni = f.index[(f.index >= "2021-06-01")]
        for fo in FONTI:
            pieno = mio(f.close, f.pf14z, a, fo, R.F4_PAR[fo])
            veri = pieno.index[(pieno["long"] | pieno["short"]) & (pieno.index >= "2021-06-01")]
            prova = list(rng.choice(giorni, 12, replace=False)) + (list(rng.choice(veri, min(12, len(veri)), replace=False)) if len(veri) else [])
            diversi = 0
            for X in prova:
                X = pd.Timestamp(X)
                t = mio(f.close, f.pf14z, a, fo, R.F4_PAR[fo], taglio=X - pd.Timedelta(days=1))
                diversi += int(t.loc[X, "long"] != pieno.loc[X, "long"]) + int(t.loc[X, "short"] != pieno.loc[X, "short"])
            P(f"   troncamento {a} {fo:5s}: {len(prova)} giorni provati (12 a caso + fino a 12 giorni-segnale) con dati fino al giorno prima → segnali diversi: {diversi}")


# ====================================================================================== 3. tabelle, placebo, giudizio
def n_dati(asset, periodo, regola):
    r = R.run(asset, periodo, regola, True)[1]
    return sum(1 for t in R._tutte(r) for u in t["uscite"] if u[3] == "dati")


def righe_di(regola, ruolo, fonte):
    rr = R.tabella(regola, "F4", ruolo)
    for r in rr:
        r["fonte"] = fonte
        r["uscite_dati"] = (n_dati(r["asset"], r["periodo"], regola) if r["asset"] != "BTC+ETH"
                            else n_dati("BTC", r["periodo"], regola) + n_dati("ETH", r["periodo"], regola))
    return rr


def tabelle():
    P("\n" + "=" * 30, "3. TABELLE (R.tabella) → ris_F4.csv")
    tutte, per_fonte = [], {}
    for fo in FONTI:
        var = righe_di(R.F4(fo), "variante", fo)
        vic = [righe_di(R.F4(fo, par=par), "vicino", fo) for par in R.F4_VICINI[fo]]
        att = [righe_di(R.F4(fo, att=x), "sensibilita_att", fo) for x in (0.10, 0.20)]
        sf0 = righe_di(R.senza_f0(R.F4(fo)), "senza_f0", fo)
        per_fonte[fo] = dict(var=var, vic=vic, att=att, sf0=sf0)
        tutte += var + [r for v in vic for r in v] + [r for v in att for r in v] + sf0
        P(f"   {fo}: fatto")
    df = pd.DataFrame(tutte)
    df.to_csv(HERE / "ris_F4.csv", index=False)
    return df, per_fonte


COL = ["regola", "asset", "periodo", "fin", "w32_fin", "rapporto", "cagr", "dd", "w32_dd", "ddgain", "cd", "n", "wr", "peggiore", "w32_peggiore",
       "rest_med", "w32_rest", "restgain", "uscite_dati", "ridotto_r", "ridotto_fin"]


def stampa_tabelle(df):
    for fo in FONTI:
        d = df[df.fonte == fo]
        P(f"\n--- {fo} · variante" + ("" if fo in PROMUOVIBILI else " (DESCRITTIVA, solo OOS, non promuovibile)"))
        P(d[d.ruolo == "variante"][COL + ["senza_migl_fin", "w32_senza_migl_fin", "senza_migl_dd", "w32_senza_migl_dd"]].to_string(index=False))
        P(f"--- {fo} · vicini, sensibilità di attivazione, senza F0 (insieme 2021, insieme OOS e i tre campioni interi)")
        x = d[(d.ruolo != "variante") & d.periodo.isin(["2018", "2021", "OOS"]) & ~((d.periodo == "OOS") & (d.asset != "BTC+ETH"))]
        P(x[["ruolo"] + COL].to_string(index=False))


def giudizi(per_fonte, plac):
    P("\n" + "=" * 30, "4. CRITERI a–h (R.giudica) · f = placebo con Holm m = 14: si chiude nella sintesi; qui il p e ciò che è già certo")
    P("   (e) = vicini del §4 (R.F4_VICINI); e_att = gli stessi + attivazione +10/+20% (sensibilità, non decide).")
    out = []
    for fo in FONTI:
        g = R.giudica(per_fonte[fo]["var"], per_fonte[fo]["vic"])
        g2 = R.giudica(per_fonte[fo]["var"], per_fonte[fo]["vic"] + per_fonte[fo]["att"])
        p = plac[fo]["p"]
        x = {(r["asset"], r["periodo"]): r for r in per_fonte[fo]["var"]}
        out.append(dict(fonte=fo, promuovibile=fo in PROMUOVIBILI, a=g["a"], b=g["b"], c=g["c"], d=g["d"], e=g["e"], e_att=g2["e"],
                        f_p=round(p, 4), f_holm="non passa (p > 0,05)" if p > 0.05 else ("da chiudere nella sintesi" if p > 0.05 / 14 else "passa comunque (p ≤ 0,05/14)"),
                        g=g["g"], h=g["h"], dati_IS=x[("BTC", "IS")]["uscite_dati"] + x[("ETH", "IS")]["uscite_dati"],
                        dati_OOS=x[("BTC", "OOS")]["uscite_dati"] + x[("ETH", "OOS")]["uscite_dati"],
                        passa_senza_f=all(g[k] is True for k in "abcdegh")))
    P(pd.DataFrame(out).to_string(index=False))
    for fo in FONTI:
        P(f"   {fo}: cosa fa cadere i criteri → {motivi(per_fonte[fo]['var'], per_fonte[fo]['vic'])}")
    P("\n   DESCRITTIVO · la sola regola dati (righe «senza F0») con gli stessi criteri (e ed f non calcolabili: i vicini e il placebo del PREREG includono F0):")
    for fo in FONTI:
        g = R.giudica(per_fonte[fo]["sf0"], None)
        P(f"   {fo:5s} senza F0: " + " ".join(f"{k}={'sì' if g[k] else 'NO'}" for k in "abcdgh") + f" → {motivi(per_fonte[fo]['sf0'], [])}")
    return out


def motivi(righe, vicini):
    """Solo per leggere il giudizio: elenca i campioni che fanno cadere ogni criterio (stesse condizioni di R.giudica)."""
    x = {(r["asset"], r["periodo"]): r for r in righe}
    S = [("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021"), ("BTC+ETH", "2021")]
    per = [("BTC", "IS"), ("ETH", "IS"), ("BTC", "OOS"), ("ETH", "OOS"), ("BTC+ETH", "OOS")]
    prot = lambda r: r["ddgain"] >= 3 or r["restgain"] >= 15
    nome = lambda k: f"{k[0]} {k[1]}"
    m = {}
    m["a"] = [f"{nome(k)} {x[k]['rapporto']:.3f}" for k in S if x[k]["rapporto"] < 0.90]
    m["b"] = [f"{nome(k)} ΔDD {x[k]['ddgain']:+.1f} Δrest {x[k]['restgain']:+.1f}" for k in [S[3]] + S[:3] if not prot(x[k])]
    m["c"] = [f"{nome(k)} {x[k]['peggiore']} contro {x[k]['w32_peggiore']}" for k in S[:3] if x[k]["peggiore"] < x[k]["w32_peggiore"] - 0.5]
    m["d"] = [f"{nome(k)} rapporto {x[k]['rapporto']:.3f} ΔDD {x[k]['ddgain']:+.1f} Δrest {x[k]['restgain']:+.1f}" for k in per
              if x[k]["rapporto"] < 0.90 or x[k]["ddgain"] < -1 or x[k]["restgain"] < -5] + ([] if prot(x[per[4]]) else ["insieme OOS senza protezione"])
    m["e"] = []
    for rv in vicini:
        v = {(r["asset"], r["periodo"]): r for r in rv}
        a, o = v[("BTC+ETH", "2021")], v[("BTC+ETH", "OOS")]
        if not (a["rapporto"] >= 0.90 and o["rapporto"] >= 0.90 and a["ddgain"] >= -1 and a["restgain"] >= -5 and (a["ddgain"] > 0 or a["restgain"] > 0)):
            m["e"].append(f"{a['regola']}: insieme 2021 {a['rapporto']:.3f} ΔDD {a['ddgain']:+.1f} Δrest {a['restgain']:+.1f}, OOS {o['rapporto']:.3f}")
    m["g"] = [f"{nome(k)} {x[k]['senza_migl_fin']:.0f} contro {x[k]['w32_senza_migl_fin']:.0f} ({x[k]['senza_migl_fin'] / x[k]['w32_senza_migl_fin']:.3f}), DD {x[k]['senza_migl_dd']} contro {x[k]['w32_senza_migl_dd']}"
              for k in S[:3] if not (x[k]["senza_migl_fin"] >= 0.90 * x[k]["w32_senza_migl_fin"] and x[k]["senza_migl_dd"] >= x[k]["w32_senza_migl_dd"] - 1)]
    m["h"] = [f"{nome(k)} {x[k]['fin']} contro ridotto {x[k]['ridotto_fin']}" for k in S + [("BTC+ETH", "OOS")] if x[k]["ddgain"] > 0 and not x[k]["fin"] > x[k]["ridotto_fin"]]
    return {k: v for k, v in m.items() if v}


def riferimento_f0():
    P("\n" + "=" * 30, "RIFERIMENTO · F0 da solo (R.F0(), identico a ris_F0.csv della famiglia F0: serve solo a separare l'effetto della regola dati da quello dello stop −20%)")
    rr = [R.run(a, p, R.F0()) for a, p in R.CAMPIONI] + [R.insieme("2021", R.F0()), R.insieme("OOS", R.F0())]
    d = pd.DataFrame(rr)
    P(d[["regola", "asset", "periodo", "fin", "cagr", "dd", "cd", "n", "wr", "peggiore", "rest_med"]].to_string(index=False))
    return {(r["asset"], r["periodo"]): r for r in rr}


def placebi():
    P("\n" + "=" * 30, f"5. PLACEBO (R.placebo, {N_PLACEBO} estrazioni, seme 20261204; statistica = CAGR/DD dell'insieme in OOS) → placebo_F4.csv")
    out = {}
    for fo in FONTI:
        r = R.placebo(R.F4(fo), n=N_PLACEBO)
        r["fonte"] = fo
        r["uscite_dati_oos_btc"], r["uscite_dati_oos_eth"] = n_dati("BTC", "OOS", R.F4(fo)), n_dati("ETH", "OOS", R.F4(fo))
        out[fo] = r
        P(f"   {fo:5s}: CAGR/DD variante {r['t_variante']:.3f} · W3.2 {r['t_w32']:.3f} · mediana placebo {r['placebo_mediana']:.3f} · p {r['p']:.4f}"
          f" · uscite OOS BTC {r['uscite_dati_oos_btc']}, ETH {r['uscite_dati_oos_eth']}")
    pd.DataFrame(out.values()).to_csv(HERE / "placebo_F4.csv", index=False)
    return out


# ====================================================================================== 6. ogni segnale: quando, valore, distanza dal MFE
def dettagli(asset, periodo, fonte):
    regola = R.F4(fonte)
    r = R.run(asset, periodo, regola, True)[1]
    cx = R.contesto(asset, periodo)
    idx, O, H, Lo, C = cx["idx"], cx["O"], cx["H"], cx["Lo"], cx["C"]
    f = cx["f"]
    m = mio(f.close, f.pf14z, asset, fonte, R.F4_PAR[fonte])
    out = []
    for t in R._tutte(r):
        for u in t["uscite"]:
            if u[3] != "dati":
                continue
            i = idx.get_loc(pd.Timestamp(u[0]))                    # giorno di esecuzione (apertura); segnale = i−1; dato = i−2
            sg = 1 if t["side"] == "long" else -1
            px0, a, z = t["px0"], t["i_entry"], t["i_exit"]
            fav = (H[a:z + 1] / px0 - 1) if sg > 0 else (1 - Lo[a:z + 1] / px0)
            i_mfe = a + int(np.argmax(fav))
            mossa = (u[1] / px0 - 1) * sg
            altre = [x for x in t["uscite"] if x[3] != "dati"]
            if altre:
                resto = sum(x[2] * (x[1] / px0 - 1) * sg for x in altre) / sum(x[2] for x in altre)
                fine, motivo = altre[-1][0], altre[-1][3]
            else:
                resto, fine, motivo = (C[z] / px0 - 1) * sg, str(idx[z].date()) + " (aperta)", "aperta"
            s = m.iloc[m.index.get_loc(idx[i - 1])]
            lato = "long" if sg > 0 else "short"
            if fonte == "LIQ":
                val, thr = s[f"valore_{lato}"] / 1e6, s[f"soglia_{lato}"] / 1e6
            elif fonte == "MVRV":
                val, thr = s["valore"], s[f"soglia_{lato}"]
            elif fonte in ("OI",):
                val, thr = s["valore"] * 100, s["soglia"] * 100
            else:
                val, thr = s["valore"], s["soglia"]
            out.append(dict(campione=f"{asset} {periodo}", segnale_W32=t["signal"], lato=t["side"], ingresso=t["entry"], px0=round(px0, 2),
                            esecuzione=u[0], px=u[1], mossa_pct=round(mossa * 100, 1), giorni_da_ingresso=i - a,
                            mfe_prima_pct=round(float(fav[:i - a].max()) * 100, 1) if i > a else 0.0,
                            mfe_tot_pct=round(float(fav.max()) * 100, 1), data_mfe=str(idx[i_mfe].date()), giorni_dal_mfe=i - i_mfe,
                            cattura=round(mossa / float(fav.max()), 2), resto_pct=round(resto * 100, 1), fine_resto=fine, motivo_resto=motivo,
                            delta_pct=round((mossa - resto) * 100, 1), valore=round(float(val), 3), soglia=round(float(thr), 3),
                            segnale_vero=bool(s[lato]), flusso=(str(m["fonte_flusso"].iloc[m.index.get_loc(idx[i - 2])]) if fonte == "FLOW" else "")))
    return out


def tutti_i_dettagli():
    P("\n" + "=" * 30, "6. OGNI USCITA «dati»: quando, valore della serie (giorno del dato = 2 giorni prima dell'esecuzione), distanza dal MFE")
    P("   mossa = movimento a favore al prezzo eseguito della metà; resto = movimento medio delle altre uscite della stessa operazione;")
    P("   delta = mossa − resto (> 0: la metà venduta sul segnale ha fatto meglio del resto); giorni_dal_mfe < 0 = prima del massimo;")
    P("   cattura = mossa / MFE dell'operazione. BTC 2018 = frame lungo; BTC 2021 = frame del tool (stesse operazioni dal 2021).")
    D = {}
    for fo in FONTI:
        righe = []
        for a, p in (("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021")):
            righe += dettagli(a, p, fo)
        d = pd.DataFrame(righe)
        D[fo] = d
        P(f"\n--- {fo}: uscite per campione: " + " · ".join(f"{a}{p} {n_dati(a, p, R.F4(fo))}" for a, p in R.CAMPIONI))
        if not len(d):
            P("   nessuna uscita"); continue
        P(d.drop(columns=["px0", "segnale_vero"]).to_string(index=False))
        assert d.segnale_vero.all(), "un'uscita senza segnale nella ricostruzione"
        u = d[~((d.campione == "BTC 2018") & (d.ingresso >= "2021-01-01"))]          # senza i doppioni BTC dal 2021
        P(f"   {fo} senza doppioni (BTC 2018–20 dal frame lungo + BTC dal 2021 + ETH): {len(u)} uscite · prima del MFE {int((u.giorni_dal_mfe < 0).sum())}, "
          f"nel giorno {int((u.giorni_dal_mfe == 0).sum())}, dopo {int((u.giorni_dal_mfe > 0).sum())} · giorni dal MFE mediana {u.giorni_dal_mfe.median():+.0f} · "
          f"cattura mediana {u.cattura.median():.2f} · mossa mediana {u.mossa_pct.median():+.1f}% contro resto {u.resto_pct.median():+.1f}% · "
          f"delta > 0 in {int((u.delta_pct > 0).sum())}/{len(u)}, somma dei delta {u.delta_pct.sum():+.1f} punti (media {u.delta_pct.mean():+.1f})")
        for lato in ("long", "short"):
            w = u[u.lato == lato]
            if len(w):
                P(f"      {lato}: {len(w)} uscite · delta > 0 in {int((w.delta_pct > 0).sum())}/{len(w)} · somma {w.delta_pct.sum():+.1f} · cattura mediana {w.cattura.median():.2f}")
    return D


# ====================================================================================== 7. verifica a mano (un segnale per fonte, dai file grezzi)
def verifica_a_mano(D):
    P("\n" + "=" * 30, "7. VERIFICA A MANO (numpy sui file grezzi, senza regole.py e senza `mio`): prima uscita OOS di ogni fonte su BTC 2021 (o ETH)")
    for fo in FONTI:
        d = D[fo]
        d = d[(d.campione != "BTC 2018")]
        d = d[d.esecuzione >= "2023-01-01"] if (d.esecuzione >= "2023-01-01").any() else d
        if not len(d):
            P(f"   {fo}: nessuna uscita da verificare"); continue
        r = d.iloc[0]
        a = r.campione.split()[0]
        f = _frame(a, False)
        E = pd.Timestamp(r.esecuzione); S = E - pd.Timedelta(days=1); G = E - pd.Timedelta(days=2)     # esecuzione, segnale, dato
        sg = 1 if r.lato == "long" else -1
        seg = f.loc[r.ingresso:S, "close"]
        best = max(seg.max(), f.loc[r.ingresso, "open"]) if sg > 0 else min(seg.min(), f.loc[r.ingresso, "open"])
        g = (best / r.px0 - 1) * sg
        px = f.loc[E, "open"] * (1 - 0.001 * sg)
        P(f"\n   {fo} · {a} {r.lato} entrato il {r.ingresso} a {r.px0:,.2f} · dato del {G.date()} → segnale alla chiusura del {S.date()} → eseguito all'apertura del {E.date()}")
        P(f"      attivazione: miglior chiusura fino al {S.date()} = {best:,.2f} → guadagno {g * 100:+.1f}% (serve ≥ +15%) · "
          f"apertura del {E.date()} {f.loc[E, 'open']:,.2f} × (1 {'−' if sg > 0 else '+'} 0,1%) = {px:,.2f} · prezzo registrato dal motore {r.px:,.2f} · "
          f"{'OK' if abs(px - r.px) < 0.011 and g >= 0.15 else 'DIVERSO'}")
        if fo == "DVOL":
            x = pd.read_csv(ROOT / "research" / "opzioni_direzione" / "dati" / f"dvol_{a}_1D.csv", parse_dates=["t"]).set_index("t")["close"]
            prec = x[(x.index < G)].iloc[-365:].to_numpy()
            P(f"      DVOL del {G.date()} = {x[G]:.2f} · 90° percentile delle {len(prec)} chiusure precedenti ({x[x.index < G].index[-365].date()}→{x[x.index < G].index[-1].date()}) = "
              f"{np.quantile(prec, 0.90):.2f} · sopra: {x[G] > np.quantile(prec, 0.90)}")
        elif fo == "MVRV":
            x = _mvrv(a)
            prec = x[x.index < G].iloc[-1460:].to_numpy()
            q = 0.90 if sg > 0 else 0.10
            P(f"      MVRV del {G.date()} = {x[G]:.4f} · {int(q * 100)}° percentile dei {len(prec)} giorni precedenti = {np.quantile(prec, q):.4f} · "
              f"{'sopra (euforia, contro il long)' if sg > 0 else 'sotto (capitolazione, contro lo short)'}: {(x[G] > np.quantile(prec, q)) if sg > 0 else (x[G] < np.quantile(prec, q))}")
        elif fo == "LIQ":
            c = _grezzo("oi_liq"); c = c[(c.asset == a) & c.ex.isin(EX)]
            col = "liq_long_usd" if sg > 0 else "liq_short_usd"
            tot = c.groupby("date")[col].sum()
            nex = c.groupby("date")["ex"].count()
            tot = tot[nex == 3]
            prec = tot[tot.index < G].iloc[-90:].to_numpy()
            P(f"      liquidazioni {r.lato} del {G.date()} per exchange: " + ", ".join(f"{e} {v / 1e6:.1f} M$" for e, v in c[c.date == G].set_index("ex")[col].items())
              + f" = {tot[G] / 1e6:.1f} M$ · mediana dei {len(prec)} giorni precedenti {np.median(prec) / 1e6:.2f} M$ × 5 = {5 * np.median(prec) / 1e6:.1f} M$ · sopra: {tot[G] >= 5 * np.median(prec)}")
        elif fo == "OI":
            c = _grezzo("oi_liq"); c = c[(c.asset == a) & c.ex.isin(EX)]
            oi = c.groupby("date")["oi_usd"].sum(min_count=3)
            oi = oi[(c.groupby("date")["oi_usd"].count() == 3)]
            mon = (oi / f["close"]).dropna()
            ch = (mon / mon.shift(3) - 1)
            prec = ch[ch.index < G].dropna().iloc[-365:].to_numpy()
            mv = f.loc[G, "close"] / f.loc[G - pd.Timedelta(days=3), "close"] - 1
            P(f"      OI del {G.date()} = {oi[G] / 1e9:.3f} Md$ / chiusura {f.loc[G, 'close']:,.0f} = {mon[G]:,.0f} monete; tre giorni prima {mon[G - pd.Timedelta(days=3)]:,.0f} → "
              f"{ch[G] * 100:+.2f}% · 5° percentile delle {len(prec)} variazioni precedenti {np.quantile(prec, 0.05) * 100:+.2f}% · sotto: {ch[G] < np.quantile(prec, 0.05)} · "
              f"prezzo a 3 giorni {mv * 100:+.1f}% ({'contro' if mv * sg < 0 else 'a favore'} della posizione)")
        elif fo == "FLOW":
            c = _grezzo("storico"); c = c[(c.asset == a) & c.ex.isin(EX)]
            v, bv = c.groupby("date")["v"].sum(), c.groupby("date")["bv"].sum()
            ok = c.groupby("date")["ex"].count() == 3
            v, bv = v[ok], bv[ok]
            rap = pd.Series({d_: (2 * bv[d_ - pd.Timedelta(days=13):d_].sum() - v[d_ - pd.Timedelta(days=13):d_].sum()) / v[d_ - pd.Timedelta(days=13):d_].sum()
                             for d_ in pd.date_range(G - pd.Timedelta(days=220), G)})
            z = pd.Series({d_: (rap[d_] - rap[d_ - pd.Timedelta(days=179):d_].mean()) / rap[d_ - pd.Timedelta(days=179):d_].std()
                           for d_ in pd.date_range(G - pd.Timedelta(days=17), G)})
            lf = pd.Series({d_: z[d_ - pd.Timedelta(days=3):d_ - pd.Timedelta(days=1)].mean() for d_ in pd.date_range(S - pd.Timedelta(days=14), S)})
            P(f"      flusso dei 3 exchange (media a 3 giorni ritardata) nei 15 giorni fino al {S.date()}: " + " ".join(f"{x:+.2f}" for x in lf.to_numpy()))
            segno = (lf < 0) if sg > 0 else (lf > 0)
            P(f"      contro la posizione negli ultimi 14 giorni: {int(segno.iloc[-14:].sum())}/14 · il giorno prima della serie (15° indietro): {'contro' if segno.iloc[0] else 'a favore'}")


# ====================================================================================== 8. oggi (solo informativo)
def oggi():
    P("\n" + "=" * 30, "8. OGGI · posizioni aperte (solo informativo; oltre il 24/11 i prezzi vengono da data/spot.csv, data/eth_spot.csv e dalla")
    P("   chiusura perp Binance di Coinalyze per il 03/12; nessun file di dati è modificato)")
    cz = _grezzo("storico")
    ultimo = cz.date.max()                                           # giorno incompleto: scartato
    for a, spot in (("BTC", "spot.csv"), ("ETH", "eth_spot.csv")):
        b = R.base(a, "2021")["open"]
        f = _frame(a, False)
        sp = pd.read_csv(ROOT / "data" / spot, parse_dates=["date"]).set_index("date")["close"]
        comune = sp.index.intersection(f.index)[-30:]
        cc = cz[(cz.asset == a) & (cz.ex == "binance") & (cz.date < ultimo)].set_index("date")["c"]
        c = pd.concat([f.close, sp[sp.index > f.index.max()]])
        fonte_px = pd.Series("frame", index=f.index).reindex(c.index).fillna("data/" + spot)
        extra = cc[cc.index > c.index.max()]
        c = pd.concat([c, extra]); fonte_px = fonte_px.reindex(c.index).fillna("Coinalyze perp Binance")
        c.loc[c.index.max() + pd.Timedelta(days=1)] = np.nan          # giorno di lettura: il segnale usa i dati fino al giorno prima
        pf = f.pf14z.reindex(c.index)
        sg = 1 if b["side"] == "long" else -1
        px0, ing = b["px0"], pd.Timestamp(b["entry"])
        P(f"\n--- {a} {b['side']} · segnale {b['signal']} · ingresso {b['entry']} a {px0:,.2f} · esposizione {b['expo']} · scarto data/{spot} contro frame sugli ultimi 30 giorni comuni "
          f"{float((sp[comune] / f.close[comune] - 1).abs().max()) * 100:.3f}%")
        cs = c.dropna()
        seg = cs[cs.index >= ing]
        best = seg.cummin() if sg < 0 else seg.cummax()
        g = (best / px0 - 1) * sg
        P(f"   ultima chiusura disponibile {cs.index[-1].date()} {cs.iloc[-1]:,.2f} ({fonte_px[cs.index[-1]]}) → movimento a favore {(cs.iloc[-1] / px0 - 1) * sg * 100:+.1f}% · "
          f"miglior chiusura {best.iloc[-1]:,.2f} il {seg.idxmin().date() if sg < 0 else seg.idxmax().date()} ({g.iloc[-1] * 100:+.1f}%) · "
          f"attivazione +15% in chiusura: {'dal ' + str(g[g >= 0.15].index[0].date()) if (g >= 0.15).any() else 'NON raggiunta'}"
          f" · stop −20% dall'ingresso a {px0 * (1 - 0.2 * sg):,.2f}")
        mv_b = None
        if a == "BTC":
            m0, m1 = _mvrv("BTC"), pd.read_csv(ROOT / "data" / "mvrv.csv", parse_dates=["date"]).set_index("date")["mvrv"].astype(float)
            com = m0.index.intersection(m1.index)
            mv_b = pd.concat([m0, m1[m1.index > m0.index.max()]])
            P(f"   MVRV BTC: file dello studio fino al {m0.index.max().date()} + data/mvrv.csv fino al {m1.index.max().date()} (scarto massimo sui {len(com)} giorni comuni "
              f"{float((m0[com] - m1[com]).abs().max()):.4f})")
        dv = _dvol(a, scarta_ultimo=True)
        for fo in FONTI:
            m = mio(c, pf, a, fo, R.F4_PAR[fo], mvrv=mv_b if fo == "MVRV" else None, dvol=dv if fo == "DVOL" else None)
            lato = "long" if sg > 0 else "short"
            att = g.reindex(m.index).ffill() >= R.ATT
            scatti = m.index[m[lato].to_numpy(bool) & att.to_numpy(bool) & (m.index >= ing)]
            giorni_seg = m.index[m[lato].to_numpy(bool) & (m.index >= ing)]
            if fo == "FLOW":
                lf = m["valore"].dropna()
                contro = (lf > 0) if sg < 0 else (lf < 0)
                k = 0
                for v in contro.to_numpy()[::-1]:
                    if not v:
                        break
                    k += 1
                stato = (f"media a 3 giorni {lf.iloc[-1]:+.2f} (dati fino al {(lf.index[-1] - pd.Timedelta(days=1)).date()}) · giorni consecutivi contro la posizione: {k} su 14 richiesti"
                         f" · ultimi 14: " + " ".join(f"{x:+.1f}" for x in lf.iloc[-14:].to_numpy()))
            elif fo == "OI":
                s = m.dropna(subset=["valore"]).iloc[-1]
                stato = (f"OI in monete a 3 giorni {s['valore'] * 100:+.1f}% (dato del {(m.dropna(subset=['valore']).index[-1] - pd.Timedelta(days=1)).date()}) contro soglia {s['soglia'] * 100:+.1f}% · "
                         f"prezzo a 3 giorni {s['prezzo_3g'] * 100:+.1f}% ({'contro' if s['prezzo_3g'] * sg < 0 else 'a favore'})")
            elif fo == "LIQ":
                s = m.dropna(subset=[f"valore_{lato}"])
                stato = (f"liquidazioni {lato} {s[f'valore_{lato}'].iloc[-1] / 1e6:.1f} M$ (dato del {(s.index[-1] - pd.Timedelta(days=1)).date()}) contro soglia 5 × mediana = "
                         f"{s[f'soglia_{lato}'].iloc[-1] / 1e6:.1f} M$ · massimo dall'ingresso {s.loc[s.index > ing, f'valore_{lato}'].max() / 1e6:.1f} M$")
            elif fo == "DVOL":
                s = m.dropna(subset=["valore"]).iloc[-1]
                stato = f"DVOL {s['valore']:.1f} (dato del {(m.dropna(subset=['valore']).index[-1] - pd.Timedelta(days=1)).date()}, ultimo giorno completo del file) contro 90° percentile {s['soglia']:.1f}"
            else:
                s = m.dropna(subset=["valore"]).iloc[-1]
                stato = (f"MVRV {s['valore']:.3f} (dato del {(m.dropna(subset=['valore']).index[-1] - pd.Timedelta(days=1)).date()}) · capitolazione sotto {s['soglia_short']:.3f} · "
                         f"euforia sopra {s['soglia_long']:.3f}")
            P(f"   {fo:5s}: {stato}")
            P(f"          giorni-segnale contro lo {lato} dall'ingresso: {len(giorni_seg)}" + (f" (primo {giorni_seg[0].date()}, ultimo {giorni_seg[-1].date()})" if len(giorni_seg) else "")
              + " · con attivazione +15%: " + (f"SÌ, primo segnale alla chiusura del {scatti[0].date()} → metà all'apertura del giorno dopo" if len(scatti) else "no"))
        for fo in FONTI:                                              # dentro il frame congelato (fino al 24/11): cosa ha fatto il motore
            r = R.run(a, "2021", R.F4(fo), True)[1]["open"]
            us = [u for u in (r["uscite"] if r else []) if u[3] == "dati"]
            P(f"   motore fino al {R.END} · {fo:5s}: " + (f"metà chiusa il {us[0][0]} a {us[0][1]:,.2f}" if us else "nessuna uscita parziale sull'operazione aperta"))


if __name__ == "__main__":
    copertura()
    verifica_segnali()
    df, per_fonte = tabelle()
    stampa_tabelle(df)
    f0 = riferimento_f0()
    P("\nEffetto marginale della regola dati su F0 (capitale variante / capitale F0 da solo) e sola regola dati su W3.2 (riga senza F0 / W3.2)")
    rows = []
    for fo in FONTI:
        v = df[(df.fonte == fo) & (df.ruolo == "variante")].set_index(["asset", "periodo"])
        z = df[(df.fonte == fo) & (df.ruolo == "senza_f0")].set_index(["asset", "periodo"])
        riga = dict(fonte=fo)
        for k in [("BTC", "2018"), ("BTC", "2021"), ("ETH", "2021"), ("BTC+ETH", "2021"), ("BTC", "IS"), ("ETH", "IS"), ("BTC", "OOS"), ("ETH", "OOS"), ("BTC+ETH", "OOS")]:
            riga[f"{k[0]}{k[1]}"] = f"{v.loc[k, 'fin'] / f0[k]['fin']:.3f} / {z.loc[k, 'fin'] / z.loc[k, 'w32_fin']:.3f}"
        rows.append(riga)
    P(pd.DataFrame(rows).to_string(index=False))
    P("\nRiferimenti: buy & hold")
    P(pd.DataFrame([R.buy_hold(a, p) for a, p in R.CAMPIONI]).to_string(index=False))
    plac = placebi()
    giudizi(per_fonte, plac)
    D = tutti_i_dettagli()
    verifica_a_mano(D)
    oggi()
