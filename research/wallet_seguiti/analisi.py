#!/usr/bin/env python3
"""Analisi descrittiva del wallet seguito 0x2fcb… (Hyperliquid).

Uso:  python3 research/wallet_seguiti/analisi.py            # rigenera ANALISI.md, analisi_2fcb.json, tab_*.csv (senza rete)
      python3 research/wallet_seguiti/analisi.py --candele  # riscarica prima tab_candele.csv (candele giornaliere pubbliche)

Ingressi: data/seguiti/<indirizzo>.json e _fills.csv.gz, research/uscite/percorsi.csv, data/spot.csv, data/eth_spot.csv,
research/wallet_seguiti/tab_candele.csv (candele giornaliere pubbliche di Hyperliquid per le monete diverse da BTC/ETH;
la richiesta contiene solo il nome della moneta, mai l'indirizzo del wallet).
Solo descrizione: nessuna previsione, nessun segnale.
"""
import csv, json, sys, time, urllib.request
from pathlib import Path

QUI = Path(__file__).resolve().parent
BASE = QUI.parents[1]
IND = "0x2fcb6898d5a0623de19c3691904927685014c4d8"
F_JSON = BASE / "data" / "seguiti" / f"{IND}.json"
F_FILLS = BASE / "data" / "seguiti" / f"{IND}_fills.csv.gz"
F_CAND = QUI / "tab_candele.csv"
CAND_DAL = "2025-09-15"


def scarica_candele():
    import pandas as pd
    d = json.load(open(F_JSON))
    f = pd.read_csv(F_FILLS, usecols=["coin"])
    monete = sorted(set(f.coin) | {o["moneta"] for o in d["ordini"]} | {p["moneta"] for p in d["posizioni"]})
    t0 = int(pd.Timestamp(CAND_DAL, tz="UTC").timestamp() * 1000)
    t1 = int(d["aggiornato_ms"])
    righe, mancanti = [], []
    for m in monete:
        corpo = json.dumps({"type": "candleSnapshot", "req": {"coin": m, "interval": "1d", "startTime": t0, "endTime": t1}}).encode()
        rq = urllib.request.Request("https://api.hyperliquid.xyz/info", data=corpo, headers={"Content-Type": "application/json"})
        try:
            dati = json.load(urllib.request.urlopen(rq, timeout=30))
        except Exception as e:  # moneta ritirata o errore: resta senza candele
            dati = []
            print("  errore", m, e)
        if not dati:
            mancanti.append(m)
        for k in dati:
            g = time.strftime("%Y-%m-%d", time.gmtime(k["t"] / 1000))
            righe.append([g, m, k["o"], k["h"], k["l"], k["c"]])
        time.sleep(0.25)
    with open(F_CAND, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["giorno", "moneta", "apertura", "massimo", "minimo", "chiusura"])
        w.writerows(righe)
    print(f"candele: {len(righe)} righe, {len(monete) - len(mancanti)} monete; senza candele: {mancanti}")


if __name__ == "__main__" and "--candele" in sys.argv:
    scarica_candele()


# ----------------------------------------------------------------------------------------------------------------------
# Caricamento
# ----------------------------------------------------------------------------------------------------------------------
import numpy as np
import pandas as pd

MATERIE = {"xyz:SILVER", "xyz:CL", "xyz:BRENTOIL"}
INDICI = {"xyz:XYZ100", "xyz:SP500"}
POLVERE = 1000.0  # operazioni sotto 1.000 $ di esposizione massima: residui di inversioni, escluse dalle statistiche in %


def classe(m):
    if m in ("BTC", "ETH"):
        return "BTC ed ETH"
    if m in MATERIE:
        return "Materie prime (xyz)"
    if m in INDICI:
        return "Indici di borsa (xyz)"
    if m.startswith("xyz:"):
        return "Azioni (xyz)"
    return "Monete minori"


def carica():
    d = json.load(open(F_JSON))
    f = pd.read_csv(F_FILLS)
    f["sg"] = np.where(f.side == "B", 1, -1) * f.sz
    f["end"] = f.start + f.sg
    c = pd.read_csv(F_CAND)
    cand = {m: g.set_index("giorno")[["massimo", "minimo", "chiusura"]] for m, g in c.groupby("moneta")}
    for m, p in (("BTC", "spot.csv"), ("ETH", "eth_spot.csv")):  # BTC/ETH: dati del repo; candele scaricate solo oltre la fine
        s = pd.read_csv(BASE / "data" / p).rename(columns={"date": "giorno", "high": "massimo", "low": "minimo", "close": "chiusura"})
        s = s.set_index("giorno")[["massimo", "minimo", "chiusura"]]
        s = s[s.index >= CAND_DAL]
        extra = cand[m][cand[m].index > s.index.max()] if m in cand else s.iloc[:0]
        cand[m] = pd.concat([s, extra])
    return d, f, cand


def spezza(f):
    """Una riga per esecuzione (le inversioni diventano chiusura + apertura), con l'operazione di appartenenza."""
    righe = []
    for c, g in f.groupby("coin", sort=False):
        cur = None
        for r in g.itertuples():
            s = 0.0 if abs(r.start) < 1e-9 else r.start
            e = 0.0 if abs(r.end) < 1e-9 else r.end
            if s == 0 or s * r.sg > 0:
                parti = [("inc", r.sz, s, e)]
            elif s * e >= 0:
                parti = [("dec", r.sz, s, e)]
            else:
                parti = [("dec", abs(s), s, 0.0), ("inc", abs(e), 0.0, e)]
            for tipo, q, ps, pe in parti:
                if (tipo == "inc" and ps == 0) or cur is None:
                    cur = f"{c}|{r.time}"
                righe.append((cur, c, r.time, r.oid, tipo, q, r.px, ps, pe, r.crossed, r.liq,
                              r.pnl if tipo == "dec" else 0.0, r.fee * q / r.sz))
    x = pd.DataFrame(righe, columns="op coin time oid tipo q px ps pe crossed liq pnl fee".split())
    x["ntl"] = x.q * x.px
    x["giorno"] = pd.to_datetime(x.time, unit="ms").dt.strftime("%Y-%m-%d")
    return x


def ordini_eseguiti(x, carico_iniziale=None):
    """Raggruppa le esecuzioni dello stesso ordine (stessa operazione, stesso verso) in un evento, col prezzo medio di carico prima."""
    ev = []
    for op, g in x.groupby("op", sort=False):
        q_tot, costo = 0.0, 0.0  # quantità in posizione e costo (per il prezzo medio di carico)
        primo = g.iloc[0]
        if abs(primo.ps) > 1e-9 and carico_iniziale and op in carico_iniziale:  # inizio non visibile: prezzo di carico ricavato
            q_tot, costo = abs(primo.ps), abs(primo.ps) * carico_iniziale[op]
        lato = "short" if (primo.pe if primo.tipo == "inc" else primo.ps) < 0 else "long"
        chiave = (g.oid != g.oid.shift()) | (g.tipo != g.tipo.shift())
        for _, h in g.groupby(chiave.cumsum(), sort=False):
            tipo, q, ntl = h.tipo.iloc[0], h.q.sum(), h.ntl.sum()
            px = ntl / q
            medio = costo / q_tot if q_tot > 0 else np.nan
            ev.append((op, h.coin.iloc[0], lato, int(h.time.iloc[0]), tipo, q, px, ntl, medio, q_tot,
                       int(h.crossed.max()), int((h.liq == 1).any()), h.pnl.sum()))
            if tipo == "inc":
                q_tot += q
                costo += ntl
            else:
                if q_tot > 0:
                    costo -= costo / q_tot * min(q, q_tot)
                    q_tot = max(q_tot - q, 0.0)
    e = pd.DataFrame(ev, columns="op coin lato time tipo q px ntl medio q_prima taker liq pnl".split())
    e["giorno"] = pd.to_datetime(e.time, unit="ms").dt.strftime("%Y-%m-%d")
    return e


def secondi(t):
    t = pd.Timestamp(t)
    return (t.tz_localize("UTC") if t.tzinfo is None else t).timestamp()


def tab_operazioni(d):
    ops = d["operazioni"]["chiuse"] + d["operazioni"]["aperte"]
    o = pd.DataFrame([{k: v for k, v in r.items() if k != "eventi"} for r in ops])
    for k in ("liquidazione", "regolamento", "senza_esecuzioni", "non_realizzato"):
        if k not in o:
            o[k] = np.nan
    o["classe"] = o.moneta.map(classe)
    o["non_realizzato"] = o.non_realizzato.fillna(0.0)
    o["totale"] = o.netto + o.non_realizzato
    o["apre"] = pd.to_datetime(o.aperta_il)
    o["chiude"] = pd.to_datetime(o.chiusa_il)
    o["giorni"] = o.durata_ore / 24
    s = pd.DataFrame(d["serie"]["conto"], columns=d["serie"]["colonne_conto"])
    s["sec"] = [secondi(g) for g in s.giorno]  # i punti della serie sono presi a fine giornata: qui valgono per le 00:00 UTC del giorno
    o["conto_all_apertura"] = [np.interp(secondi(t), s.sec.values, s.valore_totale.values) if pd.notna(t) else np.nan for t in o.apre]
    o["max_su_conto"] = o.max_usd / o.conto_all_apertura
    return o, s


# ----------------------------------------------------------------------------------------------------------------------
# Analisi
# ----------------------------------------------------------------------------------------------------------------------
def r0(v, n=0):
    return None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), n)


def profilo(o, d):
    vis = o[o.inizio_visibile == True]
    t0, t1 = pd.Timestamp(d["copertura_dal"]), pd.Timestamp(d["copertura_al"])
    mesi = (t1 - t0).days / 30.44
    ch = o[(o.stato == "chiusa") & (o.inizio_visibile == True)]
    veri = vis[vis.max_usd >= POLVERE]
    fasce = [("meno di 1 ora", 0, 1 / 24), ("da 1 ora a 1 giorno", 1 / 24, 1), ("da 1 a 7 giorni", 1, 7),
             ("da 7 a 30 giorni", 7, 30), ("oltre 30 giorni", 30, 1e9)]
    dur = [{"fascia": n, "operazioni": int(((ch.giorni >= a) & (ch.giorni < b)).sum()),
            "netto": r0(ch[(ch.giorni >= a) & (ch.giorni < b)].netto.sum())} for n, a, b in fasce]
    per_cl = []
    for cl, g in o.groupby("classe"):
        per_cl.append({"classe": cl, "operazioni": len(g), "short": int((g.lato == "short").sum()), "long": int((g.lato == "long").sum()),
                       "monete": int(g.moneta.nunique())})
    return {
        "mesi_coperti": r0(mesi, 1), "operazioni": len(o), "chiuse": int((o.stato == "chiusa").sum()), "aperte": int((o.stato == "aperta").sum()),
        "monete": int(o.moneta.nunique()),
        "aperture_visibili": len(vis), "aperture_al_mese": r0(len(vis) / mesi, 1),
        "aperture_non_polvere": len(veri), "aperture_non_polvere_al_mese": r0(len(veri) / mesi, 1),
        "short": int((o.lato == "short").sum()), "long": int((o.lato == "long").sum()),
        "quota_short_pct": r0(100 * (o.lato == "short").mean(), 0),
        "durata_mediana_giorni": r0(ch.giorni.median(), 1),
        "durata_mediana_giorni_non_polvere": r0(ch[ch.max_usd >= POLVERE].giorni.median(), 1),
        "durate": dur, "per_classe": per_cl,
        "max_su_conto_mediana_pct": r0(100 * veri.max_su_conto.median(), 1),
        "max_su_conto_p90_pct": r0(100 * veri.max_su_conto.quantile(0.9), 0),
        "max_su_conto_oltre_100pct": int((veri.max_su_conto > 1).sum()),
        "max_usd_mediana": r0(veri.max_usd.median()),
    }


def rend_prima(cand, moneta, giorno, px, gg):
    c = cand.get(moneta)
    if c is None:
        return np.nan
    g0 = (pd.Timestamp(giorno) - pd.Timedelta(days=gg)).strftime("%Y-%m-%d")
    if g0 not in c.index:
        return np.nan
    return px / c.chiusura[g0] - 1


def chiusura_a(cand, moneta, giorno, delta):
    c = cand.get(moneta)
    g = (pd.Timestamp(giorno) + pd.Timedelta(days=delta)).strftime("%Y-%m-%d")
    return float(c.chiusura[g]) if c is not None and g in c.index else np.nan


def short_passivo(o, cand, d):
    """Riferimento: short a quantità fissa e pesi uguali sulle monete minori su cui è stato short, dall'inizio della copertura a oggi."""
    t0 = d["copertura_dal"][:10]
    righe = []
    for m in sorted(set(o[(o.classe == "Monete minori") & (o.lato == "short")].moneta)):
        k = cand[m].chiusura
        k = k[k.index >= t0]
        if len(k) < 2:
            continue
        meta = k[k.index <= "2026-06-01"]
        mx = cand[m].massimo[cand[m].index >= t0].max()
        righe.append({"moneta": m, "dal": k.index[0], "var_pct": (k.iloc[-1] / k.iloc[0] - 1) * 100, "max_pct": (mx / k.iloc[0] - 1) * 100,
                      "var_a_giugno_pct": (meta.iloc[-1] / meta.iloc[0] - 1) * 100 if len(meta) > 1 else np.nan})
    p = pd.DataFrame(righe)
    peggiore = p.loc[p.max_pct.idxmax()]
    return {"monete": len(p), "risultato_pct": r0(-p.var_pct.mean(), 0), "moneta_peggiore": peggiore.moneta,
            "moltiplicatore_peggiore": r0(1 + peggiore.max_pct / 100, 0), "moltiplicatore_peggiore_a_oggi": r0(1 + peggiore.var_pct / 100, 1),
            "risultato_senza_peggiore_pct": r0(-p[p.moneta != peggiore.moneta].var_pct.mean(), 0),
            "scese": int((p.var_pct < 0).sum()), "variazione_mediana_pct": r0(p.var_pct.median(), 0),
            "almeno_raddoppiate_in_qualche_momento": int((p.max_pct >= 100).sum()),
            "a_giugno_2026_mediana_pct": r0(p.var_a_giugno_pct.median(), 0), "a_giugno_2026_q25_pct": r0(p.var_a_giugno_pct.quantile(0.25), 0),
            "a_giugno_2026_q75_pct": r0(p.var_a_giugno_pct.quantile(0.75), 0)}, p


def ingressi(x, e, o, cand, d):
    inc = x[x.tipo == "inc"].copy()
    inc["classe"] = inc.coin.map(classe)
    out = {"limite_pct_valore": r0(100 * (1 - (inc.ntl * inc.crossed).sum() / inc.ntl.sum()), 0),
           "limite_pct_esecuzioni": r0(100 * (1 - inc.crossed.mean()), 0)}
    out["limite_per_classe"] = [{"classe": cl, "limite_pct_valore": r0(100 * (1 - (g.ntl * g.crossed).sum() / g.ntl.sum()), 0),
                                 "valore_entrato": r0(g.ntl.sum())} for cl, g in inc.groupby("classe")]
    ei = e[e.tipo == "inc"].copy()
    ei["classe"] = ei.coin.map(classe)
    ei["n"] = ei.groupby("op").cumcount()
    ei["px_prec"] = ei.groupby("op").px.shift()
    vis = set(o[o.inizio_visibile == True].id)
    n_ord = ei[ei.op.isin(vis)].groupby("op").size()
    grande = o.set_index("id").max_usd.reindex(n_ord.index) >= POLVERE
    n_ord = n_ord[grande.values]
    out["ordini_ingresso_per_operazione"] = {
        "operazioni": len(n_ord), "mediana": r0(n_ord.median(), 0), "media": r0(n_ord.mean(), 1),
        "un_solo_ordine": int((n_ord == 1).sum()), "da_2_a_5": int(((n_ord >= 2) & (n_ord <= 5)).sum()),
        "da_6_a_20": int(((n_ord >= 6) & (n_ord <= 20)).sum()), "oltre_20": int((n_ord > 20).sum()), "massimo": int(n_ord.max())}
    agg = ei[ei.n > 0].copy()
    sgn = np.where(agg.lato == "short", 1, -1)
    agg["contro_prec"] = sgn * (agg.px / agg.px_prec - 1) > 0      # short: vende più in alto dell'ordine precedente
    agg["contro_medio"] = sgn * (agg.px / agg.medio - 1) > 0       # short: vende sopra il proprio prezzo medio
    agg["dist"] = (agg.px / agg.px_prec - 1).abs() * 100
    out["aggiunte"] = {
        "n": len(agg),
        "peggio_del_precedente": int(agg.contro_prec.sum()), "peggio_del_precedente_pct": r0(100 * agg.contro_prec.mean(), 0),
        "contro_prezzo_medio": int(agg.contro_medio.sum()), "contro_prezzo_medio_pct": r0(100 * agg.contro_medio.mean(), 0),
        "contro_prezzo_medio_pct_valore": r0(100 * (agg.ntl * agg.contro_medio).sum() / agg.ntl.sum(), 0),
        "distanza_mediana_pct": r0(agg.dist.median(), 2), "distanza_p75_pct": r0(agg.dist.quantile(0.75), 2),
        "limite_pct": r0(100 * (1 - agg.taker.mean()), 0)}
    noto = agg[agg.op.isin(vis)]
    out["aggiunte"].update({"n_prezzo_medio_noto": len(noto), "contro_prezzo_medio_noto": int(noto.contro_medio.sum()),
                            "contro_prezzo_medio_noto_pct": r0(100 * noto.contro_medio.mean(), 0),
                            "contro_prezzo_medio_noto_pct_valore": r0(100 * (noto.ntl * noto.contro_medio).sum() / noto.ntl.sum(), 0)})
    per = []
    for cl, g in agg.groupby("classe"):
        per.append({"classe": cl, "aggiunte": len(g), "contro_prezzo_medio_pct": r0(100 * g.contro_medio.mean(), 0),
                    "distanza_mediana_pct": r0(g.dist.median(), 2)})
    out["aggiunte_per_classe"] = per
    # ampiezza della scala: dal primo all'ultimo ordine d'ingresso, nella direzione contraria alla posizione
    amp = []
    for op, g in ei[ei.op.isin(vis)].groupby("op"):
        if len(g) < 3:
            continue
        s = 1 if g.lato.iloc[0] == "short" else -1
        amp.append((op, g.coin.iloc[0], len(g), s * (g.px.max() / g.px.iloc[0] - 1) * 100 if s == 1 else (1 - g.px.min() / g.px.iloc[0]) * 100))
    amp = pd.DataFrame(amp, columns=["op", "coin", "n", "amp"])
    out["scala_ampiezza"] = {"operazioni_con_3_o_piu_ordini": len(amp), "mediana_pct": r0(amp.amp.median(), 1),
                             "p75_pct": r0(amp.amp.quantile(0.75), 1), "massimo_pct": r0(amp.amp.max(), 0)}
    # cosa aveva fatto il prezzo prima: primo ingresso di ogni operazione (inizio visibile, non polvere) e ogni ordine d'ingresso
    primi = ei[(ei.n == 0) & ei.op.isin(vis)].merge(o[["id", "max_usd"]], left_on="op", right_on="id")
    primi = primi[primi.max_usd >= POLVERE].copy()
    for gg in (1, 7, 30):
        primi[f"r{gg}"] = [rend_prima(cand, m, g, p, gg) * 100 for m, g, p in zip(primi.coin, primi.giorno, primi.px)]
        ei[f"r{gg}"] = [rend_prima(cand, m, g, p, gg) * 100 for m, g, p in zip(ei.coin, ei.giorno, ei.px)]
    primi["p7x"] = [(chiusura_a(cand, m, g, -1) / chiusura_a(cand, m, g, -8) - 1) * 100 for m, g in zip(primi.coin, primi.giorno)]  # escluso il giorno d'ingresso
    primi["d7"] = [(chiusura_a(cand, m, g, 7) / p - 1) * 100 for m, g, p in zip(primi.coin, primi.giorno, primi.px)]              # dopo: chiusura a +7 giorni sul suo prezzo
    primi["d30"] = [(chiusura_a(cand, m, g, 30) / p - 1) * 100 for m, g, p in zip(primi.coin, primi.giorno, primi.px)]
    base = {}
    for m, c in cand.items():  # riferimento: variazione "di un giorno qualunque" della stessa moneta nel periodo coperto
        k = c[c.index >= d["copertura_dal"][:10]].chiusura
        base[m] = {gg: (c.chiusura / c.chiusura.shift(gg) - 1).reindex(k.index).median() * 100 for gg in (1, 7, 30)}
    righe = []
    for (cl, lato), g in primi.groupby(["classe", "lato"]):
        riga = {"classe": cl, "lato": lato, "ingressi": len(g)}
        for gg in (1, 7, 30):
            v = g[f"r{gg}"].dropna()
            riga[f"mediana_{gg}g_pct"] = r0(v.median(), 1)
            riga[f"saliti_{gg}g"] = f"{int((v > 0).sum())}/{len(v)}"
            riga[f"tipico_{gg}g_pct"] = r0(np.nanmedian([base[m][gg] for m in g.coin]), 1)
        v = g.r7.dropna()
        riga["oltre_+20_in_7g"] = f"{int((v >= 20).sum())}/{len(v)}"
        riga["monete"] = int(g.coin.nunique())
        riga["senza_dato_7g"] = sorted(g.coin[g.r7.isna()])
        v = g.p7x.dropna()
        riga["prima_7g_escluso_ingresso_pct"] = r0(v.median(), 0)
        riga["saliti_7g_escluso_ingresso"] = f"{int((v > 0).sum())}/{len(v)}"
        riga["oltre_+20_escluso_ingresso"] = f"{int((v >= 20).sum())}/{len(v)}"
        for gg in (7, 30):
            v = g[f"d{gg}"].dropna()
            riga[f"dopo_{gg}g_pct"] = r0(v.median(), 0)
            riga[f"piu_basso_dopo_{gg}g"] = f"{int((v < 0).sum())}/{len(v)}"
        # base: tutte le variazioni chiusura su chiusura delle stesse monete nel periodo coperto, messe insieme
        b7, b30 = [], []
        for m in g.coin.unique():
            if m in cand:
                k = cand[m].chiusura
                dentro = k.index >= d["copertura_dal"][:10]
                b7.append((k / k.shift(7) - 1)[dentro].dropna())
                b30.append((k / k.shift(30) - 1)[dentro].dropna())
        b7, b30 = pd.concat(b7) * 100, pd.concat(b30) * 100
        riga["base_7g_pct"], riga["base_30g_pct"] = r0(b7.median(), 0), r0(b30.median(), 0)
        riga["base_settimane_oltre_+20_pct"] = r0(100 * (b7 >= 20).mean(), 0)
        righe.append(riga)
    out["prima_dell_ingresso"] = righe
    em = ei[(ei.classe == "Monete minori") & (ei.lato == "short")]
    out["vendite_monete_minori_tutti_gli_ordini"] = {
        "ordini": len(em), "mediana_1g_pct": r0(em.r1.median(), 1), "mediana_7g_pct": r0(em.r7.median(), 1), "mediana_30g_pct": r0(em.r30.median(), 1),
        "saliti_7g": f"{int((em.r7 > 0).sum())}/{int(em.r7.notna().sum())}", "oltre_+20_in_7g": f"{int((em.r7 >= 20).sum())}/{int(em.r7.notna().sum())}",
        "pesata_per_valore_7g_pct": r0((em.r7 * em.ntl).sum() / em.ntl[em.r7.notna()].sum(), 1)}
    # orari: solo gli ordini a mercato dicono quando decide (un ordine limite si esegue quando il prezzo ci arriva)
    tk = e[e.taker == 1].copy()
    ora = pd.to_datetime(tk.time, unit="ms", utc=True).dt.tz_convert("Europe/Rome")
    fasce = pd.cut(ora.dt.hour, [-1, 5, 11, 17, 23], labels=["00–06", "06–12", "12–18", "18–24"])
    out["orari_ordini_a_mercato_ora_italiana"] = {k: int(v) for k, v in fasce.value_counts().sort_index().items()}
    out["ore_piu_frequenti_ora_italiana"] = [[int(h), int(n)] for h, n in ora.dt.hour.value_counts().head(4).items()]
    gs = ora.dt.dayofweek.value_counts().sort_index()
    out["giorni_ordini_a_mercato"] = {["lun", "mar", "mer", "gio", "ven", "sab", "dom"][k]: int(v) for k, v in gs.items()}
    out["ordini_a_mercato"] = len(tk)
    ins = pd.to_datetime([q["inserito_il"] for q in d["ordini"]], utc=True).tz_convert("Europe/Rome")
    out["orari_inserimento_ordini_in_attesa"] = {k: int(v) for k, v in pd.cut(ins.hour, [-1, 5, 11, 17, 23], labels=["00–06", "06–12", "12–18", "18–24"]).value_counts().sort_index().items()}
    return out, ei, primi


def estremi(cand, moneta, g0, g1):
    c = cand.get(moneta)
    if c is None:
        return np.nan, np.nan
    k = c[(c.index > g0) & (c.index < g1)]
    return (k.massimo.max(), k.minimo.min()) if len(k) else (np.nan, np.nan)


def uscite(x, e, o, cand, oggi):
    dec = x[x.tipo == "dec"]
    out = {"limite_pct_valore": r0(100 * (1 - (dec.ntl * dec.crossed).sum() / dec.ntl.sum()), 0)}
    ed = e[e.tipo == "dec"].copy()
    sgn = np.where(ed.lato == "short", 1, -1)
    ed["guadagno_pct"] = sgn * (1 - ed.px / ed.medio) * 100
    ed["in_utile"] = ed.pnl > 0
    out["riduzioni"] = {"n": len(ed), "in_utile": int(ed.in_utile.sum()), "in_utile_pct": r0(100 * ed.in_utile.mean(), 0),
                        "in_utile_pct_valore": r0(100 * (ed.ntl * ed.in_utile).sum() / ed.ntl.sum(), 0),
                        "guadagno_mediano_pct": r0(ed.guadagno_pct.median(), 1),
                        "in_perdita_a_mercato_pct_valore": r0(100 * (dec.ntl * dec.crossed)[dec.pnl < 0].sum() / dec.ntl[dec.pnl < 0].sum(), 0),
                        "in_utile_a_mercato_pct_valore": r0(100 * (dec.ntl * dec.crossed)[dec.pnl > 0].sum() / dec.ntl[dec.pnl > 0].sum(), 0)}
    ch = o[(o.stato == "chiusa") & (o.max_usd >= POLVERE)].copy()
    nrid = ed.groupby("op").size().reindex(ch.id).fillna(0).values
    out["chiusura"] = {"operazioni": len(ch), "un_solo_ordine": int((nrid <= 1).sum()), "da_2_a_5": int(((nrid >= 2) & (nrid <= 5)).sum()),
                       "oltre_5": int((nrid > 5).sum()), "mediana_ordini": r0(np.median(nrid), 0)}
    v, p = ch[ch.netto > 0], ch[ch.netto <= 0]
    out["esito_pct"] = {"vincenti": len(v), "perdenti": len(p),
                        "vincenti_mediana_pct": r0(v.netto_pct.median(), 1), "vincenti_p75_pct": r0(v.netto_pct.quantile(0.75), 1),
                        "perdenti_mediana_pct": r0(p.netto_pct.median(), 1), "perdenti_p25_pct": r0(p.netto_pct.quantile(0.25), 1),
                        "peggiore_pct": r0(p.netto_pct.min(), 1), "migliore_pct": r0(v.netto_pct.max(), 1)}
    lung = ch[ch.giorni >= 1]
    v, p = lung[lung.netto > 0], lung[lung.netto <= 0]
    out["esito_pct_oltre_1_giorno"] = {"vincenti": len(v), "perdenti": len(p), "vincenti_mediana_pct": r0(v.netto_pct.median(), 1),
                                       "perdenti_mediana_pct": r0(p.netto_pct.median(), 1)}
    # quando va contro: escursione avversa massima rispetto al primo prezzo d'ingresso (candele giornaliere dei giorni interi + esecuzioni)
    righe = []
    for r in o[(o.max_usd >= POLVERE) & (o.inizio_visibile == True)].itertuples():
        g = e[e.op == r.id]
        if g.empty:
            continue
        s = 1 if r.lato == "short" else -1
        rif = g.px.iloc[0]
        g1 = g.giorno.iloc[-1] if r.stato == "chiusa" else oggi
        hi, lo = estremi(cand, r.moneta, g.giorno.iloc[0], g1)
        hi, lo = np.nanmax([hi, g.px.max()]), np.nanmin([lo, g.px.min()])
        contro = (hi / rif - 1) * 100 if s == 1 else (1 - lo / rif) * 100
        favore = (1 - lo / rif) * 100 if s == 1 else (hi / rif - 1) * 100
        sog = rif * (1 + 0.10 * s)  # prezzo a −10% contro
        dopo = g[(g.px * s >= sog * s)]
        righe.append({"id": r.id, "moneta": r.moneta, "lato": r.lato, "classe": r.classe, "stato": r.stato, "contro_pct": contro, "favore_pct": favore,
                      "netto": r.netto, "totale": r.totale, "aggiunte_oltre_10_contro": int((dopo.tipo == "inc").sum()),
                      "riduzioni_in_perdita": int(((g.tipo == "dec") & (g.pnl < 0)).sum()), "liquidata": bool(r.liquidazione == True),
                      "max_usd": r.max_usd})
    a = pd.DataFrame(righe)
    out["contro"] = []
    for soglia in (10, 20, 50):
        k = a[a.contro_pct >= soglia]
        out["contro"].append({"soglia_pct": soglia, "operazioni": len(k), "su": len(a),
                              "ha_aggiunto_oltre_la_soglia_del_10": int((k.aggiunte_oltre_10_contro > 0).sum()),
                              "finite_in_utile": int(((k.stato == "chiusa") & (k.netto > 0)).sum()),
                              "finite_in_perdita": int(((k.stato == "chiusa") & (k.netto <= 0)).sum()),
                              "ancora_aperte": int((k.stato == "aperta").sum()), "liquidate": int(k.liquidata.sum()),
                              "netto_totale": r0(k.totale.sum())})
    out["contro_peggiori"] = [{"moneta": r.moneta, "lato": r.lato, "contro_pct": r0(r.contro_pct, 0), "netto": r0(r.totale), "stato": r.stato,
                               "aggiunte_oltre_10_contro": r.aggiunte_oltre_10_contro}
                              for r in a.sort_values("contro_pct", ascending=False).head(8).itertuples()]
    liq = []
    for op, g in x[x.liq == 1].groupby("op"):
        r = o[o.id == op].iloc[0]
        liq.append({"moneta": r.moneta, "lato": r.lato, "giorno": g.giorno.iloc[0], "valore_liquidato": r0(g.ntl.sum()),
                    "risultato_della_liquidazione": r0(g.pnl.sum()), "netto_operazione": r0(r.netto), "max_usd": r0(r.max_usd)})
    out["liquidazioni"] = liq
    return out, a, ed


def rischio(x, o, s, cand, d):
    """Esposizione a fine giornata (posizioni × chiusura) e picco dentro la giornata (posizioni × ultimo prezzo noto)."""
    giorni = pd.date_range(d["copertura_dal"][:10], d["aggiornato_il"][:10]).strftime("%Y-%m-%d")
    pos = {r["moneta"]: r["monete"] for r in d["posizioni"] if r["moneta"] in ("ICP", "STBL", "UNI")}  # mai toccate: costanti
    primo = x.groupby("coin").first()
    for m, r in primo.iterrows():  # posizioni già aperte alla prima esecuzione disponibile
        if abs(r.ps) > 1e-9:
            pos[m] = r.ps
    ultimo = {}
    def conto(g):
        return float(np.interp(secondi(g), s.sec.values, s.valore_totale.values))

    def px(m, g):
        c = cand.get(m)
        if c is not None:
            k = c.chiusura[c.index <= g]
            if len(k):
                return float(k.iloc[-1])
        return ultimo.get(m, 0.0)

    righe, picco = [], {"lordo": 0.0}
    per_g = {g: h for g, h in x.groupby("giorno", sort=False)}
    for g in giorni:
        h = per_g.get(g)
        if h is not None:
            ieri = (pd.Timestamp(g) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            prezzi = {m: px(m, ieri) for m in pos}
            cv = conto(g)
            for r in h.itertuples():
                pos[r.coin] = r.pe
                prezzi[r.coin] = r.px
                ultimo[r.coin] = r.px
                if r.ntl < 50000:  # il picco si cerca solo dopo esecuzioni di una certa dimensione
                    continue
                lordo = sum(abs(q) * prezzi.get(m, 0.0) for m, q in pos.items())
                if lordo / cv > picco.get("leva", 0):
                    netto = sum(q * prezzi.get(m, 0.0) for m, q in pos.items())
                    picco = {"lordo": lordo, "netto": netto, "leva": lordo / cv, "quando": pd.Timestamp(r.time, unit="ms").strftime("%Y-%m-%d %H:%M"),
                             "moneta": r.coin, "conto": cv}
        val = {m: q * px(m, g) for m, q in pos.items() if abs(q) > 1e-9}
        lordo = sum(abs(v) for v in val.values())
        netto = sum(val.values())
        cl = {}
        for m, v in val.items():
            cl[classe(m)] = cl.get(classe(m), 0.0) + v
        mg = max(val, key=lambda m: abs(val[m])) if val else ""
        righe.append({"giorno": g, "conto": round(conto(g)), "lordo": round(lordo), "netto": round(netto), "long": round(sum(v for v in val.values() if v > 0)),
                      "short": round(-sum(v for v in val.values() if v < 0)), "posizioni": len(val), "maggiore": mg,
                      "quota_maggiore": round(abs(val[mg]) / lordo, 3) if lordo else 0.0,
                      **{f"netto_{k}": round(v) for k, v in cl.items()}})
    t = pd.DataFrame(righe).fillna(0)
    t["leva_lorda"] = (t.lordo / t.conto).round(3)
    t["leva_netta"] = (t.netto / t.conto).round(3)
    out = {"giorni": len(t),
           "leva_lorda_mediana": r0(t.leva_lorda.median(), 2), "leva_lorda_p90": r0(t.leva_lorda.quantile(0.9), 2), "leva_lorda_max_fine_giornata": r0(t.leva_lorda.max(), 2),
           "leva_lorda_max_giorno": t.giorno[t.leva_lorda.idxmax()],
           "giorni_oltre_1x": int((t.leva_lorda > 1).sum()), "giorni_sotto_0_25x": int((t.leva_lorda < 0.25).sum()),
           "leva_netta_mediana": r0(t.leva_netta.median(), 2), "leva_netta_min": r0(t.leva_netta.min(), 2), "leva_netta_max": r0(t.leva_netta.max(), 2),
           "giorni_netto_short": int((t.netto < 0).sum()), "giorni_netto_long": int((t.netto > 0).sum()),
           "quota_maggiore_mediana_pct": r0(100 * t.quota_maggiore.median(), 0),
           "picco_intragiornaliero": {"quando": picco.get("quando"), "moneta": picco.get("moneta"), "lordo": r0(picco.get("lordo")), "netto": r0(picco.get("netto")),
                                      "leva": r0(picco.get("leva"), 2), "conto": r0(picco.get("conto"))},
           "ora": {"esposizione": d["conto"]["esposizione"], "conto": d["conto"]["valore_totale"], "leva": d["conto"]["leva_effettiva"],
                   "maggiore": d["posizioni"][0]["moneta"], "quota_maggiore_pct": r0(100 * d["posizioni"][0]["valore"] / d["conto"]["esposizione"], 0)}}
    mesi = t.assign(mese=t.giorno.str[:7]).groupby("mese").agg(leva_lorda_media=("leva_lorda", "mean"), leva_lorda_max=("leva_lorda", "max"),
                                                              leva_netta_media=("leva_netta", "mean"), lordo_medio=("lordo", "mean"))
    out["per_mese"] = [{"mese": m, "leva_lorda_media": r0(r.leva_lorda_media, 2), "leva_lorda_max": r0(r.leva_lorda_max, 2),
                        "leva_netta_media": r0(r.leva_netta_media, 2), "lordo_medio": r0(r.lordo_medio)} for m, r in mesi.iterrows()]
    # calo massimo della serie del risultato (depositi e prelievi esclusi); capitale = conto al minimo + perdita
    def calo(serie):
        best = {"calo": 0.0}
        pk, pkg = -1e18, None
        for g, v, ris in zip(serie.giorno, serie.valore_totale, serie.risultato_totale):
            if ris > pk:
                pk, pkg = ris, g
            c = pk - ris
            if c > best["calo"]:
                best = {"calo": c, "dal": pkg, "al": g, "capitale": v + c, "pct": c / (v + c) * 100}
        return {k: (r0(v, 1) if k == "pct" else r0(v) if isinstance(v, float) else v) for k, v in best.items()}
    out["calo_massimo_tutta_la_storia"] = calo(s)
    out["calo_massimo_periodo_coperto"] = calo(s[s.giorno >= d["copertura_dal"][:10]])
    out["punti_serie"] = len(s)
    peg = o[o.stato == "chiusa"].sort_values("netto").iloc[0]
    out["perdita_peggiore"] = {"moneta": peg.moneta, "lato": peg.lato, "netto": r0(peg.netto), "netto_pct": peg.netto_pct, "aperta": peg.aperta_il[:10],
                               "chiusa": peg.chiusa_il[:10], "aggiunte": int(peg.n_aggiunte), "su_conto_pct": r0(100 * -peg.netto / peg.conto_all_apertura, 1)}
    q = d["quadratura"]
    lordo_chiuso = q["realizzato"]["somma_esecuzioni"]
    out["funding"] = {"totale": r0(d["funding"]["totale"]), "commissioni": r0(-q["commissioni"]["somma_esecuzioni"]), "risultato_chiuso_lordo": r0(lordo_chiuso),
                      "funding_su_lordo_pct": r0(100 * -d["funding"]["totale"] / lordo_chiuso, 1),
                      "peggiori": [{"moneta": r.moneta, "lato": r.lato, "funding": r0(r.funding)} for r in o.sort_values("funding").head(4).itertuples()],
                      "migliori": [{"moneta": r.moneta, "lato": r.lato, "funding": r0(r.funding)} for r in o.sort_values("funding").tail(3).iloc[::-1].itertuples()]}
    fm = pd.Series(d["funding"]["giornaliero"])
    out["funding"]["primi_30_giorni"] = r0(fm.sort_index().iloc[:30].sum())
    return out, t


def risultati(o, d, s, x):
    ch = o[o.stato == "chiusa"]
    ap = o[o.stato == "aperta"]
    out = {"netto_realizzato_totale": r0(o.netto.sum()), "netto_chiuse": r0(ch.netto.sum()), "netto_realizzato_aperte": r0(ap.netto.sum()),
           "non_realizzato": r0(o.non_realizzato.sum()), "totale_con_aperto": r0(o.totale.sum())}
    top = ch.sort_values("netto", ascending=False).head(3)
    out["tre_migliori"] = [{"moneta": r.moneta, "lato": r.lato, "aperta": r.aperta_il[:10], "chiusa": r.chiusa_il[:10], "netto": r0(r.netto),
                            "netto_pct": r.netto_pct, "max_usd": r0(r.max_usd)} for r in top.itertuples()]
    out["tre_migliori_somma"] = r0(top.netto.sum())
    out["quota_tre_migliori_su_chiuse_pct"] = r0(100 * top.netto.sum() / ch.netto.sum(), 0)
    out["chiuse_senza_tre_migliori"] = r0(ch.netto.sum() - top.netto.sum())
    top_t = o.sort_values("totale", ascending=False).head(3)
    out["quota_tre_migliori_su_totale_pct"] = r0(100 * top_t.totale.sum() / o.totale.sum(), 0)
    out["totale_senza_tre_migliori"] = r0(o.totale.sum() - top_t.totale.sum())
    out["quota_migliore_su_totale_pct"] = r0(100 * top_t.totale.iloc[0] / o.totale.sum(), 0)
    out["totale_senza_la_migliore"] = r0(o.totale.sum() - top_t.totale.iloc[0])
    peggio = ch.sort_values("netto").head(3)
    out["tre_peggiori"] = [{"moneta": r.moneta, "lato": r.lato, "aperta": r.aperta_il[:10], "chiusa": r.chiusa_il[:10], "netto": r0(r.netto),
                            "netto_pct": r.netto_pct, "max_usd": r0(r.max_usd)} for r in peggio.itertuples()]
    rg = o[o.regolamento == True]
    out["chiusure_d_ufficio"] = {"monete": list(rg.moneta), "netto": r0(rg.netto.sum()), "in_utile": int((rg.netto > 0).sum()), "n": len(rg)}
    v, p = ch[ch.netto > 0], ch[ch.netto <= 0]
    out["win_rate_pct"] = r0(100 * len(v) / len(ch), 0)
    out["vincenti"], out["perdenti"] = len(v), len(p)
    out["guadagno_medio"], out["perdita_media"] = r0(v.netto.mean()), r0(p.netto.mean())
    out["rapporto_medio"] = r0(v.netto.mean() / -p.netto.mean(), 2)
    out["guadagno_mediano"], out["perdita_mediana"] = r0(v.netto.median()), r0(p.netto.median())
    out["rapporto_mediano"] = r0(v.netto.median() / -p.netto.median(), 2)
    v2 = v[v.id != top.id.iloc[0]]
    out["rapporto_medio_senza_la_migliore"] = r0(v2.netto.mean() / -p.netto.mean(), 2)

    def gruppo(g):
        c = g[g.stato == "chiusa"]
        return {"operazioni": len(g), "chiuse": len(c), "vincenti": int((c.netto > 0).sum()),
                "win_rate_pct": r0(100 * (c.netto > 0).mean(), 0) if len(c) else None,
                "netto_chiuse": r0(c.netto.sum()), "realizzato_aperte": r0(g[g.stato == "aperta"].netto.sum()),
                "non_realizzato": r0(g.non_realizzato.sum()), "totale": r0(g.totale.sum()),
                "funding": r0(g.funding.sum()), "realizzato_lordo": r0(g.realizzato.sum()),
                "funding_su_lordo_pct": r0(100 * -g.funding.sum() / g.realizzato.sum(), 0) if g.realizzato.sum() > 0 else None}
    out["per_lato"] = [{"lato": k, **gruppo(g)} for k, g in o.groupby("lato")]
    out["per_classe"] = sorted([{"classe": k, **gruppo(g)} for k, g in o.groupby("classe")], key=lambda r: -r["totale"])
    out["per_classe_lato"] = [{"classe": k[0], "lato": k[1], **gruppo(g)} for k, g in o.groupby(["classe", "lato"])]
    pm = sorted([{"moneta": k, "lati": "/".join(sorted(set(g.lato))), **gruppo(g)} for k, g in o.groupby("moneta")], key=lambda r: -abs(r["totale"]))
    out["per_moneta"] = pm[:12]
    out["monete_in_utile"] = sum(r["totale"] > 0 for r in pm)
    out["monete_totali"] = len(pm)
    mm = o[(o.classe == "Monete minori") & (o.lato == "short")]
    out["short_monete_minori"] = {**gruppo(mm), "monete": int(mm.moneta.nunique()),
                                  "monete_in_utile": int((mm.groupby("moneta").totale.sum() > 0).sum()),
                                  "migliore": r0(mm.totale.max()), "peggiore": r0(mm.totale.min()),
                                  "quota_tre_migliori_pct": r0(100 * mm.totale.nlargest(3).sum() / mm.totale.sum(), 0),
                                  "senza_zec": r0(mm[mm.moneta != "ZEC"].totale.sum())}
    # per mese: realizzato netto (esecuzioni e funding del mese) e variazione del risultato del conto (comprende le posizioni aperte)
    rz = pd.DataFrame(d["serie"]["realizzato"], columns=d["serie"]["colonne_realizzato"])
    rz["mese"] = rz.giorno.str[:7]
    rz["netto"] = rz.risultato_chiuso - rz.commissioni + rz.funding
    m1 = rz.groupby("mese").agg(realizzato_netto=("netto", "sum"), funding=("funding", "sum"), esecuzioni=("esecuzioni", "sum"))
    out["controllo_serie_realizzato"] = r0(rz.netto.sum())
    xa = x[x.coin == "xyz:SILVER"]
    arg = (xa.pnl - xa.fee).groupby(xa.giorno.str[:7]).sum()  # argento: risultato chiuso meno commissioni (funding escluso)
    sp = s[s.giorno >= "2025-11-12"].copy()
    fine = sp.assign(mese=sp.giorno.str[:7]).groupby("mese").risultato_perp.last()
    t0 = float(np.interp(secondi(d["copertura_dal"]), s.sec.values, s.risultato_perp.values))
    var = fine.diff()
    var.iloc[0] = fine.iloc[0] - t0
    aperte_mese = o[o.inizio_visibile == True].assign(mese=lambda k: k.aperta_il.str[:7]).groupby("mese").size()
    chiuse_mese = ch.assign(mese=lambda k: k.chiusa_il.str[:7]).groupby("mese").agg(n=("id", "size"), netto=("netto", "sum"))
    out["per_mese"] = [{"mese": m, "realizzato_netto": r0(r.realizzato_netto), "di_cui_argento": r0(arg.get(m, 0.0)), "variazione_conto_perp": r0(var.get(m)), "funding": r0(r.funding),
                        "aperture": int(aperte_mese.get(m, 0)), "chiusure": int(chiuse_mese.n.get(m, 0)),
                        "netto_operazioni_chiuse_nel_mese": r0(chiuse_mese.netto.get(m, 0.0))} for m, r in m1.iterrows()]
    out["mesi_positivi_realizzato"] = int((m1.realizzato_netto > 0).sum())
    out["mesi_positivi_conto"] = int((var > 0).sum())
    out["mesi"] = len(m1)
    senza = m1.realizzato_netto - arg.reindex(m1.index).fillna(0)
    out["mesi_positivi_senza_argento"] = int((senza > 0).sum())
    out["mese_migliore"] = m1.realizzato_netto.idxmax()
    out["quota_mese_migliore_pct"] = r0(100 * m1.realizzato_netto.max() / m1.realizzato_netto.sum(), 0)
    # prima della copertura: solo la serie del conto
    pre = s[s.giorno < d["copertura_dal"][:10]]
    out["prima_della_copertura"] = {"risultato_all_inizio_copertura": r0(t0), "minimo": r0(pre.risultato_totale.min()),
                                    "minimo_il": pre.giorno[pre.risultato_totale.idxmin()], "massimo": r0(pre.risultato_totale.max()),
                                    "massimo_il": pre.giorno[pre.risultato_totale.idxmax()]}
    out["risultato_totale_conto"] = r0(s.risultato_totale.iloc[-1])
    return out


def confronto_w32(o, t, oggi, cand):
    p = pd.read_csv(BASE / "research" / "uscite" / "percorsi.csv")
    w = {}
    for m, camp in (("BTC", "BTC dal 2021"), ("ETH", "ETH dal 2021")):
        k = p[(p.campione == camp)].copy()
        k["fine"] = [oggi if u == "aperta" else u for u in k.uscita]
        w[m] = k[k.fine >= "2025-11-01"]

    def stato(m, g):
        for r in w[m].itertuples():
            if r.ingresso <= g <= r.fine:
                return r.lato, r
        return "fuori", None

    righe = []
    for r in o[(o.classe == "BTC ed ETH")].sort_values("apre").itertuples():
        lato_w, _ = stato(r.moneta, r.aperta_il[:10])
        rel = "W3.2 fuori" if lato_w == "fuori" else ("d'accordo" if lato_w == r.lato else "contro")
        if rel == "contro":
            ragione = "lui" if r.netto > 0 else "regola simulata"
        elif rel == "d'accordo":
            ragione = "entrambi" if r.netto > 0 else "nessuno dei due"
        else:
            ragione = "—"
        righe.append({"id": r.id, "moneta": r.moneta, "lato": r.lato, "aperta": r.aperta_il[:16].replace("T", " "), "chiusa": r.chiusa_il[:16].replace("T", " ") if isinstance(r.chiusa_il, str) else None,  # aperta: nessuna chiusura (05/12/2026)
                     
                      "durata_ore": r0(r.durata_ore, 1), "max_usd": r0(r.max_usd), "netto": r0(r.netto), "netto_pct": r.netto_pct,
                      "w32": lato_w, "relazione": rel, "ragione_nella_finestra": ragione, "inizio_visibile": bool(r.inizio_visibile), "polvere": bool(r.max_usd < POLVERE)})
    a = pd.DataFrame(righe)
    riep = []
    for rel, g in a.groupby("relazione"):
        riep.append({"relazione": rel, "operazioni": len(g), "in_utile": int((g.netto > 0).sum()), "netto": r0(o[o.id.isin(g.id)].netto.sum()),
                     "entro_24_ore": int((g.durata_ore < 24).sum())})
    # giorni: segno della sua esposizione netta su BTC+ETH a fine giornata contro il lato di W3.2 su BTC
    col = "netto_BTC ed ETH"
    gg = {"stesso lato": 0, "lato opposto": 0, "lui senza posizione": 0, "W3.2 fuori": 0}
    for r in t.itertuples():
        lw, _ = stato("BTC", r.giorno)
        v = getattr(r, "_" + str(list(t.columns).index(col) + 1)) if False else t.at[r.Index, col]
        if lw == "fuori":
            gg["W3.2 fuori"] += 1
        elif abs(v) < 10000:
            gg["lui senza posizione"] += 1
        elif (v > 0) == (lw == "long"):
            gg["stesso lato"] += 1
        else:
            gg["lato opposto"] += 1
    w32 = []
    for m in ("BTC", "ETH"):
        for r in w[m].itertuples():
            riga = {"moneta": m, "lato": r.lato, "dal": r.ingresso, "al": r.uscita, "prezzo_ingresso": r0(r.px_ingresso), "risultato_pct": r0(r.pnl_pct, 1)}
            if r.uscita == "aperta":  # percorsi.csv è fermo alla sua data: variazione del prezzo a favore ricalcolata all'ultimo prezzo disponibile
                ora = float(cand[m].chiusura.iloc[-1])
                riga["prezzo_ora"] = r0(ora)
                riga["risultato_pct"] = r0((ora / r.px_ingresso - 1) * 100 * (1 if r.lato == "long" else -1), 1)
                riga["nota"] = "aperta: solo variazione di prezzo, al " + cand[m].index[-1]
            w32.append(riga)
    return {"righe": righe, "riepilogo": riep, "giorni_btc_eth": gg, "operazioni_w32_nel_periodo": w32,
            # solo operazioni chiuse (come "in utile su N" della sintesi); le aperte restano nelle righe del confronto
            "sue_operazioni_btc_eth": int(a.chiusa.notna().sum()), "sue_entro_24_ore": int((a.durata_ore < 24).sum()),
            "suo_netto_btc_eth": r0(o[(o.classe == "BTC ed ETH") & (o.stato == "chiusa")].netto.sum()),
            "di_cui_polvere": int(a.polvere.sum())}


def scala_ordini(d, cand, o, x):
    pos = {p["moneta"]: p for p in d["posizioni"]}
    conto = d["conto"]["valore_totale"]
    out, tutti = [], []
    ap = x[(x.tipo == "inc") & (x.ps == 0)]
    aperture = {m: h.time.values / 1000.0 for m, h in ap.groupby("coin")}  # istanti (secondi) in cui si apre un'operazione
    oid_eseguiti = set(x.oid)
    for m, g in pd.DataFrame(d["ordini"]).groupby("moneta"):
        g = g.sort_values("prezzo")
        if m in pos:
            ora, fonte = pos[m]["valore"] / abs(pos[m]["monete"]), "posizione"
        else:
            ora, fonte = float(cand[m].chiusura.iloc[-1]), "ultima candela " + cand[m].index[-1]
        dist = (g.prezzo / ora - 1) * 100
        c = cand[m]
        g_ins = g.inserito_il.str[:10]
        dist_ins = [(p_ / float(c.chiusura[gi]) - 1) * 100 if gi in c.index else np.nan for p_, gi in zip(g.prezzo, g_ins)]
        toccato = [bool((c.massimo[c.index > gi] >= p_).any()) for p_, gi in zip(g.prezzo, g_ins)]
        ap_t = aperture.get(m, np.array([]))
        t_ins = [secondi(v) for v in g.inserito_il]
        con_apertura = [bool(len(ap_t) and np.abs(ap_t - ti).min() <= 60) for ti in t_ins]
        parziale = [bool(v in oid_eseguiti) for v in g.oid]
        passi = (g.prezzo / g.prezzo.shift() - 1).dropna() * 100
        ins = g.inserito_il.str[:10]
        ult = o[(o.moneta == m)].sort_values("apre", na_position="first")
        suo = float(pos[m]["ingresso"]) if m in pos else (float(ult.prezzo_ingresso.iloc[-1]) if len(ult) else None)
        out.append({"moneta": m, "classe": classe(m), "prezzo_ora": float(f"{ora:.6g}"), "fonte_prezzo": fonte,
                    "primo_su_suo_ingresso_pct": r0((g.prezzo.iloc[0] / suo - 1) * 100, 0) if suo else None,
                    "posizione_ora_usd": r0(-pos[m]["valore"]) if m in pos else 0.0,
                    "livelli": len(g), "valore": r0(g.valore.sum()), "primo_prezzo": float(g.prezzo.iloc[0]), "ultimo_prezzo": float(g.prezzo.iloc[-1]),
                    "primo_dist_pct": r0(dist.iloc[0], 0), "ultimo_dist_pct": r0(dist.iloc[-1], 0), "primo_valore": r0(g.valore.iloc[0]),
                    "passo_mediano_pct": r0(passi.median(), 1) if len(passi) else None,
                    "inserito_dal": ins.min(), "inserito_al": ins.max(),
                    "posizione_se_tutti_usd": r0(-(pos[m]["valore"] if m in pos else 0.0) - g.valore.sum()),
                    "con_apertura": int(sum(con_apertura)), "eseguiti_in_parte": int(sum(parziale)), "toccati_dopo": int(sum(toccato)),
                    "ins_min": g.inserito_il.min(), "ins_max": g.inserito_il.max(),
                    "parziali": [[float(p_), float(q), float(x[x.oid == v].q.sum())] for p_, q, v, pa in zip(g.prezzo, g.quantita, g.oid, parziale) if pa],
                    "dist_inserimento_mediana_pct": r0(float(np.nanmedian(dist_ins)), 0),
                    "liv": [[float(p_), float(q), round(v), round(di), (None if not np.isfinite(dn) else round(dn)), int(ca)]
                            for p_, q, v, di, dn, ca in zip(g.prezzo, g.quantita, g.valore, dist, dist_ins, con_apertura)]})
        tutti += [(m, di, v, dn, ca, tc, pa, gi) for di, v, dn, ca, tc, pa, gi in zip(dist, g.valore, dist_ins, con_apertura, toccato, parziale, g_ins)]
    out.sort(key=lambda r: -r["valore"])
    a = pd.DataFrame(tutti, columns=["moneta", "dist", "valore", "dist_ins", "con_apertura", "toccato", "parziale", "g_ins"])
    vecchio = (pd.Timestamp(d["aggiornato_il"][:10]) - pd.to_datetime(a.g_ins)).dt.days > 7
    lontani, recenti = a[vecchio], a[~vecchio]  # "lontani": inseriti da più di 7 giorni; "recenti": l'ultima settimana
    od = pd.DataFrame(d["ordini"])
    noti = [r["primo_su_suo_ingresso_pct"] for r in out if r["primo_su_suo_ingresso_pct"] is not None]
    ins = pd.to_datetime(od.inserito_il)
    agg = pd.Timestamp(d["aggiornato_il"])
    eta = (agg - ins).dt.days
    tot = a.valore.sum()
    fasce = []
    for lim in (10, 25, 50, 100, 200, 500):
        k = a[a.dist <= lim]
        fasce.append({"entro_pct": lim, "ordini": len(k), "valore": r0(k.valore.sum()), "monete": int(k.moneta.nunique()),
                      "esposizione_risultante": r0(d["conto"]["esposizione"] + k.valore.sum()),
                      "leva_risultante": r0((d["conto"]["esposizione"] + k.valore.sum()) / conto, 2)})
    riep = {"ordini": len(od), "monete": int(od.moneta.nunique()), "valore": r0(tot), "tutti_in_vendita": bool((od.lato == "vende").all()),
            "riduce_solo": int(od.riduce_solo.sum()), "tipi": sorted(set(od.tipo)), "stop_o_prese_di_profitto": int((od.tipo != "limite").sum()),
            "sotto_il_prezzo": int((a.dist <= 0).sum()),
            "distanza_mediana_pct": r0(a.dist.median(), 0), "distanza_min_pct": r0(a.dist.min(), 0), "distanza_max_pct": r0(a.dist.max(), 0),
            "distanza_mediana_pesata_pct": r0(a.sort_values("dist").dist[(a.sort_values("dist").valore.cumsum() >= tot / 2).values].iloc[0], 0),
            "eta_mediana_giorni": int(eta.median()), "eta_max_giorni": int(eta.max()), "eta_min_giorni": int(eta.min()),
            "inseriti_ultimi_30_giorni": int((eta <= 30).sum()),
            "primo_livello_di_ogni_moneta": r0(sum(r["primo_valore"] for r in out)),
            "esposizione_ora": d["conto"]["esposizione"], "conto": conto,
            "esposizione_se_tutti": r0(d["conto"]["esposizione"] + tot), "leva_se_tutti": r0((d["conto"]["esposizione"] + tot) / conto, 2),
            "esposizione_se_primi_livelli": r0(d["conto"]["esposizione"] + sum(r["primo_valore"] for r in out)),
            "monete_con_ordini_senza_posizione": sorted(r["moneta"] for r in out if r["posizione_ora_usd"] == 0),
            "posizioni_senza_ordini": sorted(set(pos) - set(od.moneta)), "per_fascia": fasce,
            "ordini_con_apertura": int(a.con_apertura.sum()), "valore_con_apertura": r0(a.valore[a.con_apertura].sum()),
            "recenti": len(recenti), "recenti_valore": r0(recenti.valore.sum()), "recenti_monete": sorted(set(recenti.moneta)),
            "recenti_con_apertura": int(recenti.con_apertura.sum()), "lontani_con_apertura": int(lontani.con_apertura.sum()),
            "lontani_dist_ora_min_pct": r0(lontani.dist.min(), 0), "lontani_dist_ora_max_pct": r0(lontani.dist.max(), 0),
            "lontani_eta_mediana_giorni": int((pd.Timestamp(d["aggiornato_il"][:10]) - pd.to_datetime(lontani.g_ins)).dt.days.median()),
            "ordini_eseguiti_in_parte": int(a.parziale.sum()), "ordini_lontani": len(lontani), "valore_lontani": r0(lontani.valore.sum()),
            "lontani_dist_inserimento_mediana_pct": r0(lontani.dist_ins.median(), 0), "lontani_dist_inserimento_q25_pct": r0(lontani.dist_ins.quantile(0.25), 0),
            "lontani_dist_inserimento_q75_pct": r0(lontani.dist_ins.quantile(0.75), 0), "lontani_dist_ora_mediana_pct": r0(lontani.dist.median(), 0),
            "lontani_toccati_dopo_inserimento": int(lontani.toccato.sum()), "lontani_senza_dato_inserimento": int(lontani.dist_ins.isna().sum()),
            "mercati_con_ingresso_noto": len(noti), "primo_livello_sopra_ingresso": int(sum(v > 0 for v in noti)),
            "primo_su_ingresso_mediana_pct": r0(float(np.median(noti)), 0) if noti else None,
            "per_mese_di_inserimento": {k: int(v) for k, v in od.inserito_il.str[:7].value_counts().sort_index().items()}}
    return out, riep


def comportamenti(x, e, o, cand, d, ing, usc, a_contro, oggi):
    c = []

    def agg(frase, num, den, nota=""):
        c.append({"frase": frase, "numeratore": int(num), "denominatore": int(den), "pct": r0(100 * num / den, 0) if den else None, "nota": nota})

    agg("Operazioni aperte al ribasso (short)", (o.lato == "short").sum(), len(o), "tutte le operazioni ricostruite")
    mm = o[(o.classe == "Monete minori")]
    agg("Operazioni su monete minori al ribasso", (mm.lato == "short").sum(), len(mm))
    pr = [r for r in ing["prima_dell_ingresso"] if r["classe"] == "Monete minori" and r["lato"] == "short"][0]
    n, den = map(int, pr["saliti_7g"].split("/"))
    n, den = map(int, pr["saliti_7g_escluso_ingresso"].split("/"))
    agg("Ha aperto lo short su una moneta minore dopo 7 giorni di rialzo (escluso il giorno d'ingresso)", n, den,
        f"mediana {pc(pr['prima_7g_escluso_ingresso_pct'], 0, True)}; base sulle stesse monete {pc(pr['base_7g_pct'], 0, True)}; {pr['ingressi']} operazioni con inizio visibile su {pr['monete']} monete")
    n, den = map(int, pr["oltre_+20_escluso_ingresso"].split("/"))
    agg("…e quel rialzo era almeno del 20%", n, den, f"sulle stesse monete solo il {pc(pr['base_settimane_oltre_+20_pct'])} delle settimane è a +20% o più")
    n, den = map(int, pr["saliti_7g"].split("/"))
    agg("Stessa misura fino al suo prezzo di vendita (comprende il giorno d'ingresso)", n, den, f"mediana {pc(pr['mediana_7g_pct'], 0, True)}; in parte meccanico: un ordine limite sopra il mercato si esegue solo se il prezzo sale")
    n, den = map(int, pr["piu_basso_dopo_7g"].split("/"))
    agg("7 giorni dopo il primo short il prezzo era più basso del suo prezzo di vendita", n, den, f"mediana {pc(pr['dopo_7g_pct'], 0, True)} (base {pc(pr['base_7g_pct'], 0, True)}); a 30 giorni {pc(pr['dopo_30g_pct'], 0, True)} (base {pc(pr['base_30g_pct'], 0, True)})")
    agg("Ha aggiunto alla posizione a un prezzo peggiore del proprio prezzo medio", ing["aggiunte"]["contro_prezzo_medio_noto"], ing["aggiunte"]["n_prezzo_medio_noto"],
        f"solo operazioni con prezzo medio noto senza stime; pesate per valore {pc(ing['aggiunte']['contro_prezzo_medio_noto_pct_valore'])}")
    k = a_contro[a_contro.contro_pct >= 20]
    agg("Operazioni andate contro di almeno il 20% dal primo ingresso in cui ha aggiunto ancora", (k.aggiunte_oltre_10_contro > 0).sum(), len(k),
        "definizione diversa dalla riga sopra: almeno un'aggiunta fatta a un prezzo oltre il 10% contro il primo ingresso")
    kc = k[k.stato == "chiusa"]
    agg("…e l'operazione andata contro del 20% si è poi chiusa in utile", (kc.netto > 0).sum(), len(kc), f"{int((k.stato == 'aperta').sum())} sono ancora aperte")
    # short su monete minori: dopo −20% dal prezzo medio riduce entro 3 giorni?
    num = den = 0
    gia = 0
    for r in o[(o.classe == "Monete minori") & (o.lato == "short") & (o.senza_esecuzioni != True) & (o.max_usd >= POLVERE)].itertuples():
        g = e[e.op == r.id]
        cn = cand.get(r.moneta)
        if g.empty or cn is None:
            continue
        g1 = g.giorno.iloc[-1] if r.stato == "chiusa" else oggi
        for giorno in cn.index[(cn.index > g.giorno.iloc[0]) & (cn.index <= g1)]:
            prima = g[g.giorno < giorno]
            if prima.empty:
                continue
            u = prima.iloc[-1]
            q = u.q_prima + u.q if u.tipo == "inc" else u.q_prima - u.q
            medio = (u.medio * u.q_prima + u.px * u.q) / (u.q_prima + u.q) if u.tipo == "inc" and u.q_prima + u.q > 0 else u.medio
            if q <= 1e-9 or not np.isfinite(medio):
                continue
            if cn.minimo[giorno] <= medio * 0.8:
                den += 1
                fine = (pd.Timestamp(giorno) + pd.Timedelta(days=3)).strftime("%Y-%m-%d")
                dopo = g[(g.giorno >= giorno) & (g.giorno <= fine) & (g.tipo == "dec")]
                num += int(len(dopo) > 0)
                gia += int((prima.tipo == "dec").any())
                break
    agg("Short su moneta minore: la prima volta che il prezzo è sceso del 20% sotto il suo prezzo medio, ha ricomprato una parte entro 3 giorni", num, den,
        f"in {gia} casi su {den} aveva già ricomprato qualcosa prima")
    ed = e[(e.tipo == "dec") & (e.lato == "short") & (e.coin.map(classe) == "Monete minori") & e.medio.notna()].copy()
    ed["g"] = (1 - ed.px / ed.medio) * 100
    agg("Ricoperture su monete minori fatte in guadagno rispetto al suo prezzo medio", (ed.g > 0).sum(), len(ed),
        f"guadagno mediano alla ricopertura {ed.g.median():.0f}%; un quarto oltre il {ed.g.quantile(0.75):.0f}%")
    q = {"mediana": r0(ed.g.median(), 0), "p25": r0(ed.g.quantile(0.25), 0), "p75": r0(ed.g.quantile(0.75), 0)}
    ch = o[(o.stato == "chiusa") & (o.max_usd >= POLVERE)]
    agg("Operazioni chiuse con più ordini scaglionati (non in una volta sola)", usc["chiusura"]["operazioni"] - usc["chiusura"]["un_solo_ordine"], usc["chiusura"]["operazioni"], "escluse 2 operazioni-polvere")
    smc = o[(o.classe == "Monete minori") & (o.lato == "short") & (o.stato == "chiusa")]
    agg("Short su monete minori chiusi in utile", (smc.netto > 0).sum(), len(smc))
    ap = o[o.stato == "aperta"]
    coda = ap.residuo.abs() <= 0.10 * ap.max_monete
    vis_ap = ap[ap.senza_esecuzioni != True]
    coda = (vis_ap.residuo.abs() <= 0.10 * vis_ap.max_monete)
    al = data(d["aggiornato_il"][:10])
    agg(f"Posizioni aperte al {al} ridotte a una 'coda' (meno del 10% della quantità massima avuta)", coda.sum(), len(vis_ap),
        f"escluse le {len(ap) - len(vis_ap)} posizioni senza esecuzioni visibili" if len(ap) > len(vis_ap) else "")
    # rientro sulla stessa moneta entro 30 giorni dalla chiusura
    num = den = 0
    for r in ch.itertuples():
        if (pd.Timestamp(d["copertura_al"]) - r.chiude).days < 30:
            continue
        den += 1
        k = o[(o.moneta == r.moneta) & (o.apre > r.chiude) & (o.apre <= r.chiude + pd.Timedelta(days=30))]
        num += int(len(k) > 0)
    agg("Dopo aver chiuso una moneta l'ha riaperta entro 30 giorni", num, den, "operazioni chiuse da almeno 30 giorni")
    be = o[(o.classe == "BTC ed ETH") & (o.stato == "chiusa")]   # solo chiuse (dal 05/12/2026 c'è un long BTC aperto)
    npb = int((be.max_usd < POLVERE).sum())
    agg("Operazioni su BTC ed ETH chiuse entro 24 ore", (be.durata_ore < 24).sum(), len(be), f"comprese {npb} operazioni-polvere" if npb else "")
    agg("Operazioni su BTC ed ETH chiuse in utile", (be.netto > 0).sum(), len(be), f"netto complessivo {eur(be.netto.sum(), True)}")
    od = pd.DataFrame(d["ordini"])
    nst = int(((od.tipo != "limite") | od.riduce_solo).sum())
    agg(f"Ordini in attesa al {al} che sono vendite a prezzo limite" + (" (nessuno stop fra gli ordini)" if not nst else ""), ((od.lato == "vende") & (od.tipo == "limite") & (~od.riduce_solo)).sum(), len(od),
        f"{int((od.lato == 'compra').sum())} di acquisto, {nst} stop o solo per ridurre")
    lq = o[o.liquidazione == True]
    agg("Operazioni finite con una liquidazione", len(lq), len(o), "tutte piccole: vedi sezione 3")
    return c, q


def flussi(d, s):
    righe = []
    nomi = {"deposit": "deposito", "withdraw": "prelievo", "spotTransfer": "ricevuto da altro indirizzo", "internalTransfer": "ricevuto da altro indirizzo",
            "send": "invio verso HyperEVM"}
    for v in d["flussi"]["voci"]:
        if v["classe"] != "esterno" or v["usd"] == 0:
            continue
        nota = (f"{v['quantita']:.0f} {v['token']}" if v.get("token") and v["token"] != "USDC" else "")
        righe.append({"giorno": v["giorno"], "tipo": nomi.get(v["tipo"], v["tipo"]), "usd": r0(v["usd"]), "nota": nota})
    f = pd.DataFrame(righe)
    f["mese"] = f.giorno.str[:7]
    cop = d["copertura_dal"][:10]
    per_mese = [{"mese": m, "entrate": r0(g.usd[g.usd > 0].sum()), "uscite": r0(g.usd[g.usd < 0].sum())} for m, g in f.groupby("mese")]
    for r in per_mese:  # risultato del conto a fine mese (punti disponibili), per leggere i prelievi accanto ai guadagni
        k = s[s.giorno.str[:7] <= r["mese"]]
        r["risultato_cumulato_a_fine_mese"] = r0(k.risultato_totale.iloc[-1]) if len(k) else None
    return {"depositi": r0(d["flussi"]["depositi"]), "prelievi": r0(d["flussi"]["prelievi"]), "netto": r0(d["flussi"]["netto_esterno"]),
            "di_cui_depositi_veri": r0(f[f.tipo == "deposito"].usd.sum()), "di_cui_ricevuti_da_altri_indirizzi": r0(f[f.tipo == "ricevuto da altro indirizzo"].usd.sum()),
            "di_cui_prelievi_veri": r0(f[f.tipo == "prelievo"].usd.sum()), "di_cui_invii_hyperevm": r0(f[f.tipo == "invio verso HyperEVM"].usd.sum()),
            "entrate_nel_periodo_coperto": r0(f[(f.giorno >= cop) & (f.usd > 0)].usd.sum()), "uscite_nel_periodo_coperto": r0(f[(f.giorno >= cop) & (f.usd < 0)].usd.sum()),
            "conto_ora": d["conto"]["valore_totale"], "risultato_totale": r0(s.risultato_totale.iloc[-1]),
            "voci": righe, "per_mese": per_mese}


# ----------------------------------------------------------------------------------------------------------------------
# Scrittura
# ----------------------------------------------------------------------------------------------------------------------
def eur(v, segno=False):
    """1234567.8 → '1.234.568 $' (con il segno se richiesto)."""
    if v is None:
        return "—"
    s = f"{abs(v):,.0f}".replace(",", ".")
    pre = "−" if v < 0 else ("+" if segno else "")
    return f"{pre}{s} $"


def mln(v, segno=False):
    pre = "−" if v < 0 else ("+" if segno else "")
    return f"{pre}{abs(v) / 1e6:.2f}".replace(".", ",") + " M$"


def pc(v, n=0, segno=False):
    if v is None:
        return "—"
    s = f"{abs(v):,.{n}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    pre = "−" if v < 0 else ("+" if segno else "")
    return f"{pre}{s}%"


def num(v, n=1):
    return "—" if v is None else f"{v:.{n}f}".replace(".", ",").replace("-", "−")


def prezzo(v):
    return mig(v) if v >= 1000 else f"{v:g}".replace(".", ",")


def eur0(v):
    return "—" if not v else eur(v, True)


MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]


def mese_it(m):
    return f"{MESI[int(m[5:7]) - 1]} {m[:4]}"


def mig(n):
    return f"{int(n):,}".replace(",", ".")


def compatto(v):
    return int(v) if float(v).is_integer() else v


def data(g):
    return f"{g[8:10]}/{g[5:7]}/{g[:4]}"


def tabella(testa, righe):
    out = ["| " + " | ".join(testa) + " |", "|" + "---|" * len(testa)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in righe]
    return "\n".join(out)


def nome(m):
    return {"xyz:SILVER": "argento (xyz:SILVER)", "xyz:XYZ100": "indice Nasdaq 100 (xyz:XYZ100)", "xyz:SP500": "indice S&P 500 (xyz:SP500)",
            "xyz:CL": "petrolio (xyz:CL)", "xyz:BRENTOIL": "petrolio Brent (xyz:BRENTOIL)"}.get(m, m)


def incongruenze(d, o, x, res, fl, sc_riep, scala):
    v = []
    csvo = pd.read_csv(QUI / "operazioni_2fcb.csv")
    ok = len(csvo) == len(o) and abs(csvo.netto.sum() - o.netto.sum()) < 1
    v.append(f"Tabella delle operazioni e file dati coincidono ({len(csvo)} operazioni, stesso netto): {'sì' if ok else 'NO'}. "
             f"Continuità delle esecuzioni e identificativi delle operazioni ricalcolati qui da zero: coincidono (123 operazioni dalle esecuzioni + 3 senza esecuzioni).")
    polv = o[o.max_usd < POLVERE]
    polv = polv[polv.senza_esecuzioni != True]
    v.append(f"{len(polv)} operazioni sono residui di pochi dollari lasciati da un'inversione (esposizione massima {', '.join(eur(k) for k in polv.max_usd)}): "
             f"una ha un rendimento di {pc(polv.netto_pct.min())} perché le è stato attribuito il funding di un giorno intero. Contano nel numero delle operazioni "
             f"(126, 105 chiuse, 36 su BTC ed ETH) e in tutti i totali in dollari; sono escluse solo dalle statistiche in percentuale e sul numero di ordini (103 chiuse).")
    lq = x[x.liq == 1]
    v.append(f"Le '3 liquidazioni' esistono ma sono minuscole: {eur(lq.ntl.sum())} liquidati in tutto, risultato {eur(lq.pnl.sum(), True)}; quella su LIT è avvenuta "
             f"in guadagno ({eur(lq[lq.coin == 'LIT'].pnl.sum(), True)}), cosa insolita per una liquidazione vera: potrebbe essere una chiusura forzata di altro tipo. Non sono un evento di rischio.")
    btc = [r for r in scala if r["moneta"] == "BTC"]
    if btc:
        v.append(f"Gli '8,1 M$ di ordini su 20 monete' non sono soprattutto monete minori: {eur(btc[0]['valore'])} ({pc(100 * btc[0]['valore'] / sc_riep['valore'])}) "
                 f"sono il resto non eseguito di 4 ordini su BTC inseriti il {data(btc[0]['inserito_dal'])} insieme all'apertura di uno short poi chiuso, e {eur([r for r in scala if r['moneta'] == 'xyz:SILVER'][0]['valore'])} sono sull'argento.")
    v.append(f"'Depositi {mln(fl['depositi'])}' comprende {eur(fl['di_cui_ricevuti_da_altri_indirizzi'])} ricevuti da altri indirizzi (quasi tutti in ETH, valutati al giorno "
             f"dell'arrivo), non depositi veri; 'uscite {mln(-fl['prelievi'])}' comprende {eur(-fl['di_cui_invii_hyperevm'])} inviati verso HyperEVM, che potrebbero essere rimasti suoi.")
    v.append(f"Il netto delle operazioni chiuse ({mln(res['netto_chiuse'], True)}) non è tutto il realizzato: altri {eur(res['netto_realizzato_aperte'], True)} sono già stati "
             f"incassati sulle 21 operazioni ancora aperte (ricoperture parziali). Realizzato netto del periodo: {mln(res['netto_realizzato_totale'], True)}.")
    v.append("`netto_pct` delle operazioni è calcolato sull'esposizione massima dell'operazione, non sul conto: un −22% su BTC long è stato circa il −13% del conto.")
    q = d["quadratura"]["storia_conto"]
    v.append(f"Scarto fra risultato ricostruito e serie del conto: {eur(q['scarto'], True)} ({pc(abs(q['scarto']) / q['portfolio_perp_dal_periodo'] * 100, 1)} del risultato del periodo), dichiarato dalla ricostruzione e non chiudibile con questi dati.")
    rg = o[o.regolamento == True]
    v.append(f"Tre chiusure d'ufficio per ritiro dal listino ({', '.join(rg.moneta)}) contano fra le operazioni chiuse in utile: netto {eur(rg.netto.sum(), True)}.")
    v.append("Il confronto della sezione 6 usa la simulazione delle regole di W3.2 (percorsi.csv), non posizioni reali: W3 è in uso dal 12/11/2026, W3.2 dal 22/11/2026; il risultato delle posizioni simulate ancora aperte è ricalcolato all'ultimo prezzo.")
    v.append("La serie del conto mostra a luglio 2025 (prima del periodo visibile) un calo di circa 1,09 M$ in quattro settimane: non era tra i fatti riportati dalla ricostruzione.")
    return v


def scrivi(R, tab):
    P, I, U, K, S, W, F = R["profilo"], R["ingressi"], R["uscite"], R["rischio"], R["risultati"], R["confronto_w32"], R["flussi"]
    SR, SC, C = R["scala_riepilogo"], R["scala_ordini"], R["comportamenti"]
    d = R["_d"]
    agg = data(d["aggiornato_il"][:10])
    L = []
    w = L.append
    mm = S["short_monete_minori"]
    be = [r for r in S["per_classe"] if r["classe"] == "BTC ed ETH"][0]
    pri = {(r["classe"], r["lato"]): r for r in I["prima_dell_ingresso"]}
    pm = pri[("Monete minori", "short")]
    btc_o = [r for r in SC if r["moneta"] == "BTC"]
    c20 = [r for r in U["contro"] if r["soglia_pct"] == 20][0]
    t3 = S["tre_migliori"]
    cm, cc = K["calo_massimo_tutta_la_storia"], K["calo_massimo_periodo_coperto"]
    altri_min = min(r["primo_dist_pct"] for r in SC if r["moneta"] != "BTC")
    altri_max = max(r["ultimo_dist_pct"] for r in SC)

    SP = R["short_passivo"]
    fms = [r for r in S["per_classe_lato"] if r["classe"] == "Monete minori" and r["lato"] == "short"][0]
    ub, BR = R["ultima_btc"], R["btc_resto"]
    sintesi = [
        f"Nel periodo visibile ({data(d['copertura_dal'][:10])}–{data(d['copertura_al'][:10])}) {P['short']} operazioni su {P['operazioni']} sono state al ribasso (short); sulle monete minori {mm['operazioni']} short su {mm['monete']} monete.",
        f"I suoi short su monete minori sono arrivati dopo un rialzo: nei 7 giorni precedenti, escluso il giorno d'ingresso, il prezzo era salito in {pm['saliti_7g_escluso_ingresso']} casi (mediana {pc(pm['prima_7g_escluso_ingresso_pct'], 0, True)}); "
        f"misurato fino al suo prezzo di vendita in {pm['saliti_7g']} (mediana {pc(pm['mediana_7g_pct'], 0, True)}). Misura su {pm['ingressi']} operazioni con inizio visibile.",
        f"È entrato a scaglioni con ordini a prezzo limite ({pc(I['limite_pct_valore'])} del valore) e ha ricomprato a pezzi; nelle uscite non si vedono tracce di stop (stop cancellati o manuali non sono visibili).",
        f"Ha incassato {mln(S['netto_realizzato_totale'], True)} netti, di cui {mln(t3[0]['netto'], True)} da una sola operazione (short sull'argento); senza le 3 migliori le operazioni chiuse sono a {eur(S['chiuse_senza_tre_migliori'], True)}.",
        f"Su BTC ed ETH ha perso {eur(-W['suo_netto_btc_eth'])} ({be['vincenti']} operazioni in utile su {be['chiuse']}), operando soprattutto in giornata.",
        f"Ordini in attesa al {agg}: "
        + (f"{mln(BR['valore'])} su BTC sono il resto non eseguito degli ordini con cui ha aperto lo {ub['lato']} del {data(ub['aperta'][:10])}, poi chiuso; " if BR["n"] else "")
        + f"{SR['ordini_lontani']} sono stati inseriti da più di una settimana a prezzi lontani (già a {pc(SR['lontani_dist_inserimento_mediana_pct'], 0, True)} dal prezzo il giorno dell'inserimento, mediana).",
        f"Prima del periodo visibile, a luglio 2025, la serie del conto mostra un calo di circa {mln(cm['calo'])} in quattro settimane ({pc(-cm['pct'])} del capitale di allora): con quali operazioni non si vede.",
    ]
    R["sintesi"] = sintesi
    R["sintesi_oggi"] = 5   # posizione della frase «Oggi», calcolata dalla pagina sui dati correnti (radar/pages/seguiti.js)

    w(f"# Wallet seguito 1 · analisi delle operazioni\n")
    w(f"Indirizzo `{IND}` (Hyperliquid) · dati al {agg} · periodo visibile: dal {data(d['copertura_dal'][:10])} al {data(d['copertura_al'][:10])} "
      f"({num(P['mesi_coperti'])} mesi). Rigenerabile con `python3 research/wallet_seguiti/analisi.py`.\n")
    w("Questa è una descrizione di ciò che il wallet ha fatto, non una previsione né un consiglio: non è una consulenza finanziaria. "
      "Serve come contesto, mai come segnale per W3.2.\n")
    w("Parole usate: **short** = scommessa al ribasso (guadagna se il prezzo scende); **long** = al rialzo; **ordine limite** = ordine lasciato a un prezzo fisso, "
      "che si esegue solo se il mercato ci arriva; **ordine a mercato** = eseguito subito al prezzo che c'è; **esposizione** = valore in dollari delle posizioni; "
      "**funding** = piccolo interesse che chi tiene una posizione su questi contratti paga o riceve ogni ora; **mediana** = il valore di mezzo (metà dei casi sta sopra, metà sotto).\n")
    w("## Il suo metodo in breve\n")
    for s_ in sintesi:
        w(f"- {s_}")
    w("")

    # 1
    ap1 = [r["aperture"] for r in S["per_mese"] if "2025-12" <= r["mese"] <= "2026-05"] or [0]
    ap2 = [r["aperture"] for r in S["per_mese"] if "2026-06" <= r["mese"] <= "2026-11"] or [0]
    w("## 1. Chi è, in sintesi\n")
    w(f"Nota sui conteggi: 2 delle 126 operazioni (2 delle 105 chiuse, entrambe su BTC) sono residui di pochi dollari lasciati da un'inversione ('operazioni-polvere'). "
      f"Restano in tutti i totali in dollari e nei conteggi (126, 105 chiuse, 36 su BTC ed ETH); sono escluse solo dalle statistiche in percentuale e sul numero di ordini per operazione, che per questo usano 103 chiuse.\n")
    w(f"Un conto che nel periodo visibile ha lavorato quasi solo al ribasso, con molte posizioni piccole su monete minori tenute per settimane o mesi e, ogni tanto, poche posizioni molto grandi "
      f"su BTC, ETH, argento e indici di borsa (i mercati del dex `xyz` di Hyperliquid replicano materie prime, indici e azioni).\n")
    w(tabella(["Mercato", "Operazioni", "Short", "Long", "Monete"],
              [[r["classe"], r["operazioni"], r["short"], r["long"], r["monete"]] for r in sorted(P["per_classe"], key=lambda r: -r["operazioni"])]
              + [["**Totale**", P["operazioni"], P["short"], P["long"], P["monete"]]]))
    w("")
    w(f"- **Frequenza**: {P['aperture_visibili']} aperture viste in {num(P['mesi_coperti'])} mesi, cioè {num(P['aperture_al_mese'])} al mese; ma non in modo uniforme: "
      f"fra dicembre 2025 e maggio 2026 da {min(ap1)} a {max(ap1)} al mese, da giugno a novembre 2026 da {min(ap2)} a {max(ap2)} al mese (tabella alla sezione 5).")
    w(f"- **Durata**: mediana {num(P['durata_mediana_giorni'])} giorni. " + "; ".join(f"{r['fascia']}: {r['operazioni']}" for r in P["durate"])
      + f" (operazioni chiuse con inizio visibile). Le operazioni brevissime sono quasi tutte su BTC ed ETH.")
    w(f"- **Dimensione**: l'esposizione massima di un'operazione vale di solito il {num(P['max_su_conto_mediana_pct'])}% del conto (mediana, {eur(P['max_usd_mediana'])}); "
      f"una su dieci supera il {num(P['max_su_conto_p90_pct'], 0)}% e {P['max_su_conto_oltre_100pct']} hanno superato l'intero conto (tutte su BTC, ETH, ZEC, argento o indici).")
    w(f"- **Attività**: {mig(d['n_esecuzioni'])} esecuzioni in {num(P['mesi_coperti'])} mesi: le operazioni sono poche decine al semestre, ma ognuna è stata eseguita con decine o centinaia di piccoli ordini.")
    w(f"\nGrado di certezza: **alto** per il periodo visibile (le posizioni ricostruite coincidono con quelle del conto); **nullo** per marzo–novembre 2025, che non si vede.\n")

    # 2
    w("## 2. Come entra\n")
    oi = I["ordini_ingresso_per_operazione"]
    ag = I["aggiunte"]
    w(f"- **Con ordini limite, non a mercato**: il {pc(I['limite_pct_valore'])} del valore entrato è passato da ordini limite "
      f"(monete minori {pc([r for r in I['limite_per_classe'] if r['classe'] == 'Monete minori'][0]['limite_pct_valore'])}, "
      f"BTC ed ETH {pc([r for r in I['limite_per_classe'] if r['classe'] == 'BTC ed ETH'][0]['limite_pct_valore'])}). L'ordine viene lasciato a un prezzo e si esegue se il mercato ci arriva.")
    w(f"- **A scaglioni**: su {oi['operazioni']} operazioni, {oi['un_solo_ordine']} sono entrate con un solo ordine, {oi['da_2_a_5']} con 2–5, {oi['da_6_a_20']} con 6–20 e "
      f"{oi['oltre_20']} con più di 20 (massimo {oi['massimo']}, lo short sull'argento). Mediana {num(oi['mediana'], 0)} ordini.")
    w(f"- **Ha aggiunto un po' più spesso contro che a favore**: nelle operazioni in cui il suo prezzo medio è noto senza stime, {ag['contro_prezzo_medio_noto']} aggiunte su {mig(ag['n_prezzo_medio_noto'])} ({pc(ag['contro_prezzo_medio_noto_pct'])}) "
      f"sono state fatte a un prezzo peggiore del suo prezzo medio (per uno short: ha venduto ancora più in alto); pesate per il valore sono circa metà ({pc(ag['contro_prezzo_medio_noto_pct_valore'])}). "
      f"Contando anche le operazioni con prezzo medio stimato: {ag['contro_prezzo_medio']} su {mig(ag['n'])} ({pc(ag['contro_prezzo_medio_pct'])}). "
      f"Rispetto all'ordine precedente, {mig(ag['peggio_del_precedente'])} su {mig(ag['n'])} ({pc(ag['peggio_del_precedente_pct'])}) sono a un prezzo più alto: le vendite sono disposte a scala verso l'alto.")
    sa = I["scala_ampiezza"]
    w(f"- **Ampiezza della scala**: nelle {sa['operazioni_con_3_o_piu_ordini']} operazioni con almeno 3 ordini d'ingresso, la distanza fra il primo ordine e il più lontano contro di lui è "
      f"{num(sa['mediana_pct'])}% (mediana); in un quarto dei casi oltre il {num(sa['p75_pct'], 0)}%, nel caso estremo {num(sa['massimo_pct'], 0)}%. "
      f"Fra un ordine e il successivo la distanza tipica è piccola ({num(ag['distanza_mediana_pct'], 2)}%): molti ordini ravvicinati.")
    w(f"\n**Che cosa ha fatto il prezzo prima e dopo il primo ingresso.** Due misure del 'prima', perché non dicono la stessa cosa: "
      f"(a) *escluso il giorno d'ingresso*: chiusura del giorno prima su quella di 8 giorni prima, confrontabile con la base; "
      f"(b) *fino al suo prezzo*: il suo prezzo d'ingresso sulla chiusura di 7 giorni prima; è più alta in parte per costruzione, perché un ordine limite di vendita sopra il mercato si esegue solo se quel giorno il prezzo sale. "
      f"Il 'dopo' è la chiusura a 7 e 30 giorni sul suo prezzo d'ingresso. Base = tutte le variazioni chiusura su chiusura delle stesse monete nel periodo visibile.\n")
    righe = []
    for k in [("Monete minori", "short"), ("Materie prime (xyz)", "short"), ("Azioni (xyz)", "short"), ("BTC ed ETH", "short"), ("BTC ed ETH", "long"), ("Materie prime (xyz)", "long")]:
        r = pri.get(k)
        if r:
            righe.append([f"{k[0]} · {k[1]}", r["ingressi"], f"{pc(r['prima_7g_escluso_ingresso_pct'], 0, True)} · saliti {r['saliti_7g_escluso_ingresso']} · ≥20% {r['oltre_+20_escluso_ingresso']}",
                          f"{pc(r['mediana_7g_pct'], 0, True)} · saliti {r['saliti_7g']}", f"{pc(r['base_7g_pct'], 0, True)}",
                          f"{pc(r['dopo_7g_pct'], 0, True)} · più basso {r['piu_basso_dopo_7g']}", f"{pc(r['dopo_30g_pct'], 0, True)} · più basso {r['piu_basso_dopo_30g']}", f"{pc(r['base_30g_pct'], 0, True)}"])
    w(tabella(["Ingressi", "N.", "7 giorni prima (a) escluso il giorno d'ingresso", "7 giorni prima (b) fino al suo prezzo", "Base 7 giorni", "7 giorni dopo", "30 giorni dopo", "Base 30 giorni"], righe))
    w(f"\nLettura per gli short su monete minori. La misura copre {pm['ingressi']} operazioni con inizio visibile su {pm['monete']} monete (non tutte le {mm['operazioni']} su {mm['monete']}: delle altre non si vede l'inizio)"
      + (f"; senza dato: {', '.join(pm['senza_dato_7g'])} (venduta nei primi giorni di quotazione)" if pm["senza_dato_7g"] else "") + ". "
      f"*Prima*: escluso il giorno d'ingresso il prezzo era salito in {pm['saliti_7g_escluso_ingresso']} casi, mediana {pc(pm['prima_7g_escluso_ingresso_pct'], 0, True)}, e di almeno il 20% in {pm['oltre_+20_escluso_ingresso']}; "
      f"sulle stesse monete solo il {pc(pm['base_settimane_oltre_+20_pct'])} delle settimane è a +20% o più e la variazione di una settimana qualunque è {pc(pm['base_7g_pct'], 0, True)}. Fino al suo prezzo di vendita: {pm['saliti_7g']}, mediana {pc(pm['mediana_7g_pct'], 0, True)}. "
      f"Il rialzo dell'ultimo giorno (mediana {pc(pm['mediana_1g_pct'], 1, True)}) è in buona parte l'effetto meccanico dell'ordine limite, non va letto come una scelta. "
      f"*Dopo*: a 7 giorni il prezzo era più basso del suo prezzo di vendita in {pm['piu_basso_dopo_7g']} casi (mediana {pc(pm['dopo_7g_pct'], 0, True)} contro {pc(pm['base_7g_pct'], 0, True)} di base), a 30 giorni in {pm['piu_basso_dopo_30g']} (mediana {pc(pm['dopo_30g_pct'], 0, True)} contro {pc(pm['base_30g_pct'], 0, True)}). "
      f"Sugli altri mercati i casi sono pochi; su BTC ed ETH non si vede nessuno schema.")
    oo = I["orari_ordini_a_mercato_ora_italiana"]
    gg = I["giorni_ordini_a_mercato"]
    w(f"\n**Orari e giorni** (solo i {I['ordini_a_mercato']} ordini a mercato dicono quando decide: un ordine limite si esegue quando il prezzo ci arriva). Ora italiana: "
      + ", ".join(f"{k} → {v}" for k, v in oo.items()) + f". Quasi mai attivo fra le 12 e le 18 italiane. Giorni: "
      + ", ".join(f"{k} {v}" for k, v in gg.items()) + ": lavora soprattutto nei giorni feriali, meno nel fine settimana.")
    w(f"\nGrado di certezza: **alto** su limite/mercato e scaglioni (dato diretto delle esecuzioni); **medio** sui rialzi precedenti e successivi (candele giornaliere, {pm['ingressi']} ingressi su {pm['monete']} monete, un solo anno di mercato in discesa); "
      f"**basso** per BTC/ETH e materie prime long (pochi casi, nessuno schema chiaro).\n")

    # 3
    w("## 3. Come esce\n")
    ch, es, rd = U["chiusura"], U["esito_pct"], U["riduzioni"]
    w(f"- **A pezzi**: su {ch['operazioni']} operazioni chiuse, {ch['un_solo_ordine']} chiuse con un solo ordine, {ch['da_2_a_5']} con 2–5, {ch['oltre_5']} con più di 5. "
      f"Il {pc(U['limite_pct_valore'])} del valore in uscita è passato da ordini limite.")
    w(f"- **A che punto chiude**: le operazioni vincenti ({es['vincenti']}) rendono di solito il {pc(es['vincenti_mediana_pct'], 1, True)} dell'esposizione massima (un quarto oltre il {pc(es['vincenti_p75_pct'], 0, True)}, "
      f"la migliore {pc(es['migliore_pct'], 0, True)}); le perdenti ({es['perdenti']}) perdono di solito il {pc(es['perdenti_mediana_pct'], 1)} (un quarto oltre il {pc(es['perdenti_p25_pct'], 1)}, la peggiore {pc(es['peggiore_pct'], 0)}). "
      f"Sulle ricoperture di monete minori il guadagno mediano rispetto al suo prezzo medio è {pc(R['ricoperture_minori']['mediana'], 0, True)}; un quarto oltre {pc(R['ricoperture_minori']['p75'], 0, True)}, un quarto in perdita di almeno {pc(-R['ricoperture_minori']['p25'], 0)}.")
    w(f"- **Riduzioni in guadagno o in perdita**: {rd['in_utile']} riduzioni su {rd['n']} ({pc(rd['in_utile_pct'])}) sono in guadagno; pesate per il valore sono il {pc(rd['in_utile_pct_valore'])}, "
      f"perché le uscite in perdita su BTC ed ETH sono poche ma molto grandi.")
    w(f"- **Stop**: non si vedono stop fra i {SR['ordini']} ordini aperti oggi né tracce nelle uscite (le uscite in perdita sono avvenute a mercato nella stessa misura di quelle in guadagno: "
      f"{pc(rd['in_perdita_a_mercato_pct_valore'])} contro {pc(rd['in_utile_a_mercato_pct_valore'])} del valore). Stop cancellati o chiusure manuali decise a un livello prefissato non sono visibili.")
    w(f"\n**Quando un'operazione va contro** (prezzo oltre il primo ingresso, nella direzione sbagliata; {U['contro'][0]['su']} operazioni con inizio visibile):\n")
    w(tabella(["Andata contro di almeno", "Operazioni", "Ha aggiunto ancora", "Chiuse in utile", "Chiuse in perdita", "Ancora aperte", "Liquidate", "Risultato complessivo"],
              [[f"{r['soglia_pct']}%", r["operazioni"], r["ha_aggiunto_oltre_la_soglia_del_10"], r["finite_in_utile"], r["finite_in_perdita"], r["ancora_aperte"], r["liquidate"], eur(r["netto_totale"], True)]
               for r in U["contro"]]))
    cp = U["contro_peggiori"][:4]
    vvv = U["contro_peggiori"][0]
    w(f"\nLettura: fra le {c20['operazioni']} operazioni andate contro di almeno il 20%, in {c20['ha_aggiunto_oltre_la_soglia_del_10']} ha aggiunto ancora "
      f"(qui 'aggiunto' vuol dire almeno un'aggiunta a un prezzo oltre il 10% contro il primo ingresso: è una definizione diversa da quella del 58% della sezione 2, che confronta ogni aggiunta con il prezzo medio). "
      f"Di queste {c20['operazioni']}, {c20['finite_in_utile']} si sono chiuse in utile, {c20['finite_in_perdita']} in perdita e {c20['ancora_aperte']} sono ancora aperte. I casi estremi: "
      + "; ".join(f"{r['moneta']} salita fino a {pc(r['contro_pct'], 0, True)} dal suo primo ingresso → {eur(r['netto'], True)} ({r['stato']})" for r in cp) + ". "
      f"Le posizioni su monete minori erano piccole rispetto al conto, e le perdite sono rimaste piccole anche nel caso {vvv['moneta']}. La posizione grande andata contro è stata invece chiusa in perdita: il long su BTC del {data(S['tre_peggiori'][0]['aperta'])}–{data(S['tre_peggiori'][0]['chiusa'])} "
      f"({pc(S['tre_peggiori'][0]['netto_pct'])} dell'esposizione, {eur(S['tre_peggiori'][0]['netto'], True)}), comprato a scaglioni in discesa e venduto vicino ai minimi.")
    w(f"\n**Le 3 liquidazioni** (chiusura forzata da parte della piattaforma): tutte piccole.\n")
    w(tabella(["Moneta", "Giorno", "Valore liquidato", "Risultato della parte liquidata", "Netto dell'operazione"],
              [[r["moneta"], data(r["giorno"]), eur(r["valore_liquidato"]), eur(r["risultato_della_liquidazione"], True), eur(r["netto_operazione"], True)] for r in sorted(U["liquidazioni"], key=lambda r: r["giorno"])]))
    w(f"\nGrado di certezza: **alto** su come chiude; **medio-basso** sugli stop (si vedono solo gli ordini in attesa oggi e le esecuzioni, non gli ordini cancellati né le decisioni manuali).\n")

    # 4
    w("## 4. Rischio\n")
    pk = K["picco_intragiornaliero"]
    pg = K["perdita_peggiore"]
    w(f"- **Esposizione rispetto al conto** (a fine giornata, {K['giorni']} giorni): mediana {num(K['leva_lorda_mediana'], 2)} volte il conto; in un giorno su dieci oltre {num(K['leva_lorda_p90'], 2)}; "
      f"massimo {num(K['leva_lorda_max_fine_giornata'], 2)} il {data(K['leva_lorda_max_giorno'])}; {K['giorni_oltre_1x']} giorni sopra 1 volta il conto. "
      f"Dentro la giornata il picco è stato {num(pk['leva'], 1)} volte il conto ({mln(pk['lordo'])} il {data(pk['quando'][:10])} alle {pk['quando'][11:]} UTC, uno short su {pk['moneta']} durato {pk['durata_minuti']} minuti e chiuso a {eur(pk['netto_operazione'], True)}).")
    w(f"- **Direzione**: esposizione netta (long meno short) negativa in {K['giorni_netto_short']} giorni su {K['giorni']}; mediana {num(K['leva_netta_mediana'], 2)} volte il conto. È quasi sempre, nel complesso, al ribasso.")
    w(f"- **Concentrazione**: la posizione più grande vale di solito il {pc(K['quota_maggiore_mediana_pct'])} dell'esposizione totale (per mesi è stato l'argento). Oggi: {K['ora']['maggiore']} = {pc(K['ora']['quota_maggiore_pct'])} di {eur(K['ora']['esposizione'])}.")
    w(f"- **Perdita peggiore su una operazione**: {pg['moneta']} {pg['lato']} {data(pg['aperta'])}–{data(pg['chiusa'])}, {eur(pg['netto'], True)} ({pc(-pg['su_conto_pct'], 1)} del conto di allora), dopo {pg['aggiunte']} aggiunte in discesa.")
    w(f"- **Calo massimo del conto** (risultato cumulato, depositi e prelievi esclusi): nel periodo visibile {eur(-cc['calo'])} fra il {data(cc['dal'])} e il {data(cc['al'])} ({pc(-cc['pct'], 1)} del capitale di allora); "
      f"in tutta la storia {eur(-cm['calo'])} fra il {data(cm['dal'])} e il {data(cm['al'])} ({pc(-cm['pct'])}), prima del periodo visibile: non sappiamo con quali operazioni. "
      f"Base di quel {pc(cm['pct'])}: {eur(cm['capitale'])}, cioè il conto al picco ({eur(R['luglio']['conto_al_picco'])}) più il deposito da {mln(R['luglio']['deposito'])} arrivato il {data(R['luglio']['deposito_giorno'])}, a metà del calo. "
      f"**Avvertenza**: la serie ha solo {K['punti_serie']} punti, uno a settimana fino a novembre 2026: i cali veri dentro la settimana possono essere stati più profondi.")
    fu = K["funding"]
    w(f"- **Funding**: {eur(fu['totale'], True)} in tutto, il {pc(fu['funding_su_lordo_pct'], 1)} del risultato chiuso lordo ({mln(fu['risultato_chiuso_lordo'], True)}); commissioni {eur(fu['commissioni'], True)}. "
      f"Il {pc(fu['funding_su_lordo_pct'], 1)} complessivo è basso solo perché lo short sull'argento ne ha incassati {eur(fu['migliori'][0]['funding'])}: **sugli short di monete minori il funding è costato {eur(-fms['funding'])} su {eur(fms['realizzato_lordo'])} di risultato chiuso lordo ({pc(fms['funding_su_lordo_pct'])})**. "
      f"Le monete più care: " + ", ".join(f"{r['moneta']} {eur(r['funding'], True)}" for r in fu["peggiori"][:3]) + ".")
    if btc_o:
        w(f"- **Rischio di coda, messo insieme**: gli ordini residui su BTC valgono {mln(btc_o[0]['valore'])} su un conto di {mln(SR['conto'])} (dopo il milione uscito il 03/12/2026): se il prezzo risalisse a circa {eur(btc_o[0]['primo_prezzo'])} e gli ordini fossero ancora lì, "
          f"si aprirebbe uno short da {num(btc_o[0]['valore'] / SR['conto'], 1)} volte il conto, senza alcun ordine di uscita visibile. Sulle monete minori il caso {vvv['moneta']} (salita fino a {pc(vvv['contro_pct'], 0, True)} dal suo primo ingresso, {eur(vvv['netto'], True)}) "
          f"mostra che una posizione senza stop può moltiplicarsi contro: lì la perdita è rimasta contenuta solo perché la posizione era piccola (esposizione massima {eur(R['vvv_max_usd'])}).")
    w("\nEsposizione media per mese (volte il conto):\n")
    w(tabella(["Mese", "Esposizione media", "Massimo a fine giornata", "Netta media (− = al ribasso)"],
              [[r["mese"], num(r["leva_lorda_media"], 2), num(r["leva_lorda_max"], 2), num(r["leva_netta_media"], 2)] for r in K["per_mese"]]))
    w(f"\nGrado di certezza: **medio**. Le posizioni giorno per giorno sono esatte; il valore del conto fra un punto settimanale e l'altro è interpolato, e comprende il saldo fermo in USDC.\n")

    # 5
    w("## 5. Da dove viene il risultato\n")
    w(tabella(["Voce", "$"], [["Operazioni chiuse (105), netto di commissioni e funding", eur(S["netto_chiuse"], True)],
                               ["Già incassato sulle 21 operazioni ancora aperte", eur(S["netto_realizzato_aperte"], True)],
                               ["**Realizzato netto del periodo**", "**" + eur(S["netto_realizzato_totale"], True) + "**"],
                               ["Guadagno non ancora incassato sulle posizioni aperte", eur(S["non_realizzato"], True)],
                               ["Totale con le posizioni aperte", eur(S["totale_con_aperto"], True)]]))
    w(f"\n**Le 3 operazioni migliori** (obbligo dei criteri):\n")
    w(tabella(["Operazione", "Periodo", "Esposizione massima", "Netto"],
              [[f"{nome(r['moneta'])} {r['lato']}", f"{data(r['aperta'])}–{data(r['chiusa'])}", eur(r["max_usd"]), eur(r["netto"], True)] for r in t3]
              + [["**Somma delle 3**", "", "", "**" + eur(S["tre_migliori_somma"], True) + "**"]]))
    w(f"\n- Le 3 migliori valgono il {pc(S['quota_tre_migliori_su_chiuse_pct'])} del netto delle operazioni chiuse: **senza di esse le altre 102 operazioni chiuse sono a {eur(S['chiuse_senza_tre_migliori'], True)}**.")
    w(f"- Contando anche l'incassato e il non incassato delle operazioni aperte ({mln(S['totale_con_aperto'], True)}), le 3 migliori valgono il {pc(S['quota_tre_migliori_su_totale_pct'])} e il resto è {eur(S['totale_senza_tre_migliori'], True)}; "
      f"la sola operazione sull'argento vale il {pc(S['quota_migliore_su_totale_pct'])}.")
    w(f"- Operazioni chiuse in utile: {S['vincenti']} su {S['vincenti'] + S['perdenti']} ({pc(S['win_rate_pct'])}). Guadagno medio {eur(S['guadagno_medio'])} contro perdita media {eur(-S['perdita_media'])} (rapporto {num(S['rapporto_medio'], 2)}); "
      f"togliendo l'argento il rapporto scende a {num(S['rapporto_medio_senza_la_migliore'], 2)}. Valori di mezzo: guadagno {eur(S['guadagno_mediano'])}, perdita {eur(-S['perdita_mediana'])} (rapporto {num(S['rapporto_mediano'], 2)}).")
    w("\n**Per mercato**\n")
    w(tabella(["Mercato", "Operazioni", "Chiuse in utile", "Netto chiuse", "Incassato su aperte", "Non incassato", "Totale", "di cui funding"],
              [[r["classe"], r["operazioni"], f"{r['vincenti']}/{r['chiuse']}", eur(r["netto_chiuse"], True), eur0(r["realizzato_aperte"]), eur0(r["non_realizzato"]), eur(r["totale"], True), eur(r["funding"], True)] for r in S["per_classe"]]))
    w("\n**Per lato**\n")
    w(tabella(["Lato", "Operazioni", "Chiuse in utile", "Netto chiuse", "Totale con le aperte"],
              [[r["lato"], r["operazioni"], f"{r['vincenti']}/{r['chiuse']}", eur(r["netto_chiuse"], True), eur(r["totale"], True)] for r in S["per_lato"]]))
    lg = [r for r in S["per_classe_lato"] if r["classe"] == "Indici di borsa (xyz)" and r["lato"] == "long"]
    w(f"\nI long sono {S['per_lato'][0]['operazioni']}, quasi in pari solo grazie a un'operazione (long sull'indice Nasdaq 100, {eur(lg[0]['totale'], True) if lg else '—'} in tre giorni); gli altri long hanno perso, soprattutto su BTC.")
    w("\n**Per moneta** (prime 12 per importanza)\n")
    w(tabella(["Moneta", "Lato", "Operazioni", "Chiuse in utile", "Totale con le aperte"],
              [[r["moneta"], r["lati"], r["operazioni"], f"{r['vincenti']}/{r['chiuse']}" if r["chiuse"] else "ancora aperta", eur(r["totale"], True)] for r in S["per_moneta"]]))
    w(f"\nMonete in utile: {S['monete_in_utile']} su {S['monete_totali']}.")
    w("\n**Per mese** (realizzato netto = guadagni e perdite incassati nel mese, meno commissioni, più funding; la colonna 'conto' è la variazione del risultato del conto, che comprende le posizioni aperte ed è presa da punti settimanali)\n")
    w(tabella(["Mese", "Realizzato netto", "di cui argento", "Variazione conto (perp)", "Aperture", "Chiusure"],
              [[r["mese"], eur(r["realizzato_netto"], True), eur(r["di_cui_argento"], True) if r["di_cui_argento"] else "", eur(r["variazione_conto_perp"], True), r["aperture"], r["chiusure"]] for r in S["per_mese"]]))
    w(f"\nMesi con realizzato positivo: {S['mesi_positivi_realizzato']} su {S['mesi']} ({S['mesi_positivi_senza_argento']} su {S['mesi']} togliendo l'argento). Il primo e l'ultimo mese sono parziali.")
    w(f"\n**Abilità ripetuta o colpo singolo?** Tutte e due le cose, e vanno tenute separate:")
    w(f"- *Ripetuto*: lo short sulle monete minori dopo i rialzi. {mm['operazioni']} operazioni su {mm['monete']} monete, {mm['vincenti']} chiuse in utile su {mm['chiuse']}, {mm['monete_in_utile']} monete in utile su {mm['monete']}, "
      f"totale {eur(mm['totale'], True)} (chiuse {eur(mm['netto_chiuse'], True)}, incassato su aperte {eur(mm['realizzato_aperte'], True)}, non incassato {eur(mm['non_realizzato'], True)}); le 3 monete migliori fanno il {pc(mm['quota_tre_migliori_pct'])}, la peggiore {eur(mm['peggiore'], True)}.")
    w(f"- *Quanto ha aiutato il mercato*: il vento era a favore. Delle {SP['monete']} monete, {SP['scese']} sono scese dal {data(d['copertura_dal'][:10])} a oggi (variazione mediana {pc(SP['variazione_mediana_pct'], 0, True)}). "
      f"Ma uno short passivo (stessa quantità tenuta ferma, pesi uguali, sulle stesse {SP['monete']} monete per tutto il periodo) avrebbe reso solo circa {pc(SP['risultato_pct'], 0, True)} del valore iniziale, "
      f"perché {SP['moneta_peggiore']} è salita fino a {num(SP['moltiplicatore_peggiore'], 0)} volte (oggi {num(SP['moltiplicatore_peggiore_a_oggi'], 0)} volte); senza {SP['moneta_peggiore']} {pc(SP['risultato_senza_peggiore_pct'], 0, True)}. "
      f"{SP['almeno_raddoppiate_in_qualche_momento']} monete su {SP['monete']} sono almeno raddoppiate in qualche momento. Quindi il suo risultato non dipende solo dalla direzione: dipende anche dalla dimensione data a ogni moneta e dal momento d'ingresso e di ricopertura. "
      f"Quanto pesi ciascuna delle due cose, con un solo anno, non si può separare.")
    A = R["argento"]
    w(f"- *Colpo singolo*: l'argento ({mln(A['netto'], True)}): venduto da {num(A['primo_prezzo'], 0)} $ in su dal {data(A['aperta'])} dopo un rialzo del {num(A['rialzo_30g_pct'], 0)}% in un mese; "
      f"il {data(A['crollo_giorno'])} il prezzo è crollato del {num(-A['crollo_pct'], 0)}% in un giorno e {eur(A['incassato_primo_mese'])} sono stati incassati già nel primo mese. "
      f"Poi ha continuato a rivendere i rimbalzi e a ricomprare più in basso fino al {data(A['chiusa'])} ({A['ordini_ingresso']} ordini di vendita, {A['ordini_uscita']} di ricopertura): stessa tecnica delle monete minori, "
      f"ma un solo mercato e una dimensione ({mln(A['max_usd'])}) pari a {num(A['max_su_conto'], 1)} volte il conto. Il funding qui lo ha pagato il mercato a lui ({eur(A['funding'], True)}).")
    w(f"- *Ripetuto in negativo*: BTC ed ETH, {be['vincenti']} in utile su {be['chiuse']}, {eur(W['suo_netto_btc_eth'], True)}.")
    cu = S["chiusure_d_ufficio"]
    w(f"\nDue avvertenze sui conti. (1) Fra le chiuse in utile ci sono {cu['in_utile']} chiusure d'ufficio per ritiro dal listino ({', '.join(cu['monete'])}): netto delle tre operazioni {eur(cu['netto'], True)}, di cui {eur(R['regolamento_esecuzioni'], True)} nell'esecuzione di regolamento; l'uscita non è stata una sua scelta. "
      f"(2) Il risultato ricostruito dalle esecuzioni e quello della serie del conto differiscono di {eur(R['scarto_serie'], True)} ({pc(abs(R['scarto_serie']) / R['risultato_serie_periodo'] * 100, 1)} del risultato del periodo): la causa principale è il non realizzato delle posizioni già aperte all'inizio, che non è noto (dettagli nella nota di ricostruzione).")
    w(f"\nGrado di certezza: **alto** sui numeri delle operazioni (quadrano con le esecuzioni; resta lo scarto di {eur(R['scarto_serie'], True)} con la serie del conto); **basso** sulla lettura 'abilità': 12 mesi, un solo tipo di mercato (monete minori in discesa), direzione e scelte non separabili.\n")

    # 6
    w("## 6. BTC ed ETH, e confronto con la simulazione delle regole di W3.2\n")
    w(f"Uso: solo contesto, **mai segnale**. **Attenzione: 'W3.2' qui è la simulazione delle regole di W3.2 applicate al passato** (`research/uscite/percorsi.csv`). W3 è in uso dal 12/11/2026 e W3.2 dal 22/11/2026: "
      f"per quasi tutto il periodo l'utente non aveva quelle posizioni. Le sue operazioni su BTC ed ETH sono {W['sue_operazioni_btc_eth']} (comprese {W['di_cui_polvere']} operazioni-polvere), {W['sue_entro_24_ore']} chiuse entro 24 ore: "
      f"lui qui ha operato in giornata con importi molto grandi, la regola simulata tiene la posizione per mesi. Il confronto dice solo se, mentre lui operava, era dallo stesso lato della regola simulata.\n")
    w("Simulazione delle regole di W3.2 nello stesso periodo (per le posizioni aperte: sola variazione di prezzo a favore, all'ultimo prezzo disponibile):\n")
    w(tabella(["Moneta", "Lato", "Dal", "Al", "Ingresso", "Risultato"],
              [[r["moneta"], r["lato"], data(r["dal"]), data(r["al"]) if r["al"] != "aperta" else f"aperta (prezzo {eur(r['prezzo_ora'])})", eur(r["prezzo_ingresso"]), pc(r["risultato_pct"], 1, True)] for r in W["operazioni_w32_nel_periodo"]]))
    w("\nLe sue operazioni rispetto alla regola simulata (lato della simulazione nel giorno in cui lui ha aperto):\n")
    w(tabella(["Rispetto alla simulazione di W3.2", "Sue operazioni", "In utile", "Entro 24 ore", "Suo netto"],
              [[{"W3.2 fuori": "simulazione fuori dal mercato", "contro": "lato opposto", "d'accordo": "stesso lato"}[r["relazione"]], r["operazioni"], r["in_utile"], r["entro_24_ore"], eur(r["netto"], True)] for r in W["riepilogo"]]
              + [["**Totale**", W["sue_operazioni_btc_eth"], sum(r["in_utile"] for r in W["riepilogo"]), W["sue_entro_24_ore"], eur(W["suo_netto_btc_eth"], True)]]))
    grandi = [r for r in W["righe"] if abs(r["netto"]) >= 20000]
    w(f"\nLe {len(grandi)} operazioni con risultato oltre ±20.000 $ (elenco completo in `tab_confronto_w32.csv`):\n")
    w(tabella(["Moneta", "Lato", "Aperta (UTC)", "Durata", "Esposizione massima", "Netto", "Simulazione W3.2", "Chi era dal lato giusto in quella finestra"],
              [[r["moneta"], r["lato"], data(r["aperta"][:10]) + r["aperta"][10:] if r["inizio_visibile"] else "prima del " + data(r["aperta"][:10]),
                ("non nota" if not r["inizio_visibile"] else f"{r['durata_ore'] * 60:.0f} minuti" if r["durata_ore"] < 1 else f"{r['durata_ore']:.0f} ore" if r["durata_ore"] < 48 else f"{r['durata_ore'] / 24:.0f} giorni"),
                eur(r["max_usd"]), eur(r["netto"], True), r["w32"], r["ragione_nella_finestra"]] for r in grandi]))
    gb = W["giorni_btc_eth"]
    contro = [r for r in W["riepilogo"] if r["relazione"] == "contro"]
    acc = [r for r in W["riepilogo"] if r["relazione"] == "d'accordo"]
    w(f"\n- Giorni (fine giornata, sua esposizione netta su BTC+ETH contro il lato della simulazione su BTC): stesso lato {gb['stesso lato']}, lato opposto {gb['lato opposto']}, lui senza posizione {gb['lui senza posizione']}, simulazione fuori {gb['W3.2 fuori']}.")
    if contro:
        w(f"- **Lato opposto alla simulazione**: {contro[0]['operazioni']} operazioni, {contro[0]['in_utile']} in utile, {eur(contro[0]['netto'], True)}. Quasi tutta la perdita è il long su BTC comprato in discesa ({data(pg['aperta'])}–{data(pg['chiusa'])}) mentre la regola simulata era short: in quella finestra la regola simulata era dal lato giusto.")
    if acc:
        w(f"- **Stesso lato della simulazione**: {acc[0]['operazioni']} operazioni, {acc[0]['in_utile']} in utile, {eur(acc[0]['netto'], True)}: essere dallo stesso lato non è bastato, perché è entrato e uscito in poche ore perdendo sui movimenti brevi.")
    w(f"- In sintesi: su BTC ed ETH, nel periodo visibile, il risultato di questo wallet è {eur(W['suo_netto_btc_eth'], True)}. Le sue mosse su BTC/ETH non confermano né smentiscono le regole di W3.2: gli orizzonti sono diversi e il confronto è con una simulazione, non con posizioni reali dell'utente.")
    w(f"\nGrado di certezza: **alto** sui suoi numeri; **basso** sul confronto (simulazione e non posizioni reali; ore contro mesi; la simulazione su ETH risulta fuori fino a maggio 2026).\n")

    # 7
    w("## 7. Mosse future: dichiarate, non previste\n")
    w(f"Sono solo gli ordini lasciati in attesa al {agg} e ciò che ha fatto in passato. Possono essere cancellati in qualsiasi momento.\n")
    od7 = pd.DataFrame(d["ordini"])
    nv, nc = int((od7.lato == "vende").sum()), int((od7.lato == "compra").sum())
    w(f"- **{SR['ordini']} ordini su {SR['monete']} mercati per {mln(SR['valore'])}: {nv} di vendita e {nc} di acquisto**; {SR['sotto_il_prezzo']} sotto il prezzo attuale. "
      f"{SR['riduce_solo']} 'solo per ridurre', {SR['stop_o_prese_di_profitto']} stop o prese di profitto.")
    if R["btc_aperta"]:
        A7 = R["btc_aperta"]
        w(f"- **BTC aperta**: {A7['lato']} dal {data(A7['aperta'][:10])} ({A7['aperta'][11:16]} UTC), fino a {mln(A7['max_usd'])} a {eur(A7['prezzo_ingresso'])} di prezzo medio.")
    if btc_o and BR["n"]:
        b = btc_o[0]
        w(f"- **BTC: {BR['n']} ordini fra {eur(BR['min'])} e {eur(BR['max'])} per {mln(BR['valore'])} sono il resto non eseguito degli ordini con cui ha aperto lo {ub['lato']} del {data(ub['aperta'][:10])}**: "
          f"inseriti fra le {BR['ins_min'][11:19]} e le {BR['ins_max'][11:19]} UTC, negli stessi secondi dell'apertura ({ub['aperta'][11:19]}); "
          f"lo {ub['lato']} ({mln(ub['max_usd'])} a {eur(ub['prezzo_ingresso'])}) è stato chiuso il {data(ub['chiusa'][:10])} alle {ub['chiusa'][11:16]} con {eur(ub['netto'], True)} e questi ordini sono rimasti in attesa. Non sappiamo se sia una scelta o un residuo dimenticato. "
          f"In tutto su BTC: {b['livelli']} ordini per {mln(b['valore'])}, prezzo circa {eur(b['prezzo_ora'])}. " + R["w32_ora_btc"])
    w(f"- **Gli altri {SR['ordini_lontani']} ordini ({mln(SR['valore_lontani'])}) sono stati messi lontani apposta**: il giorno dell'inserimento erano già a {pc(SR['lontani_dist_inserimento_mediana_pct'], 0, True)} dal prezzo (mediana; quartili {pc(SR['lontani_dist_inserimento_q25_pct'], 0, True)} e {pc(SR['lontani_dist_inserimento_q75_pct'], 0, True)}); "
      f"{SR['lontani_con_apertura']} sono stati inseriti nello stesso minuto in cui apriva una posizione su quella moneta. Da allora i prezzi sono scesi e oggi distano fra {pc(SR['lontani_dist_ora_min_pct'], 0, True)} e {pc(SR['lontani_dist_ora_max_pct'], 0, True)} (mediana {pc(SR['lontani_dist_ora_mediana_pct'], 0, True)}); "
      + R["argento_ordini"] + f"età mediana {SR['lontani_eta_mediana_giorni']} giorni, il più vecchio {SR['eta_max_giorni']}. "
      f"**Nessun prezzo è mai stato toccato dopo l'inserimento** ({SR['lontani_toccati_dopo_inserimento']} su {SR['ordini_lontani']}, sui massimi giornalieri).")
    w(f"- **Che cosa si può dire**: sono ordini lasciati aperti da mesi a prezzi lontani. In {SR['primo_livello_sopra_ingresso']} mercati su {SR['mercati_con_ingresso_noto']} il primo ordine sta sopra il prezzo medio a cui era entrato l'ultima volta (mediana {pc(SR['primo_su_ingresso_mediana_pct'], 0, True)}). "
      f"Se un prezzo arrivasse a quei livelli e l'ordine fosse ancora lì, si eseguirebbe una vendita: questo è meccanico; che cosa ne farebbe poi non lo sappiamo. "
      f"Per {len(SR['monete_con_ordini_senza_posizione'])} mercati ci sono ordini ma nessuna posizione; {len(SR['posizioni_senza_ordini'])} posizioni aperte non hanno alcun ordine (né per aumentare né per chiudere).")
    w("\nScala per mercato (prezzo attuale: dalla posizione se c'è, altrimenti dall'ultima candela giornaliera; 'all'inserimento' = distanza dalla chiusura del giorno in cui l'ordine è stato messo, mediana dei livelli; * = ordini inseriti nello stesso minuto di un'apertura):\n")
    w(tabella(["Mercato", "Livelli", "Valore", "Prezzo ora", "Dal livello", "Al livello", "Distanza oggi", "Distanza all'inserimento", "Primo livello rispetto al suo ultimo prezzo d'ingresso", "Posizione ora", "Inseriti"],
              [[r["moneta"] + (" *" if r["con_apertura"] else ""), r["livelli"], eur(r["valore"]), prezzo(r["prezzo_ora"]), prezzo(r["primo_prezzo"]), prezzo(r["ultimo_prezzo"]),
                f"{pc(r['primo_dist_pct'], 0, True)} … {pc(r['ultimo_dist_pct'], 0, True)}", pc(r["dist_inserimento_mediana_pct"], 0, True), pc(r["primo_su_suo_ingresso_pct"], 0, True), eur(r["posizione_ora_usd"], True) if r["posizione_ora_usd"] else "nessuna",
                data(r["inserito_dal"]) + ("" if r["inserito_dal"] == r["inserito_al"] else "–" + data(r["inserito_al"]))] for r in SC]))
    w("\nChe cosa diventerebbe l'esposizione (oggi " + eur(SR["esposizione_ora"]) + f", {num(SR['esposizione_ora'] / SR['conto'], 2)} volte il conto):\n")
    w(tabella(["Se si eseguissero…", "Ordini", "Valore", "Esposizione risultante", "Volte il conto"],
              [[f"gli ordini entro +{r['entro_pct']}% dal prezzo", r["ordini"], eur(r["valore"]), eur(r["esposizione_risultante"]), num(r["leva_risultante"], 2)] for r in SR["per_fascia"] if r["entro_pct"] in (25, 100, 200, 500)]
              + [["solo il primo livello di ogni mercato", SR["monete"], eur(SR["primo_livello_di_ogni_moneta"]), eur(SR["esposizione_se_primi_livelli"]), num(SR["esposizione_se_primi_livelli"] / SR["conto"], 2)],
                 ["tutti", SR["ordini"], eur(SR["valore"]), eur(SR["esposizione_se_tutti"]), num(SR["leva_se_tutti"], 2)]]))
    w(f"\nGli ordini su BTC sono gli unici a distanza di un movimento ordinario. Elenco completo dei livelli in `tab_scala_ordini.csv`.")
    w("\n**Che cosa ha fatto in passato, con la frequenza** (quante volte / su quante):\n")
    w(tabella(["Comportamento", "Casi", "%", "Nota"], [[r["frase"], f"{r['numeratore']}/{r['denominatore']}", pc(r["pct"]), r["nota"]] for r in C]))
    w(f"\nGrado di certezza: **alto** sugli ordini (fotografia del {agg}); **medio** sulle frequenze (un solo anno, un solo tipo di mercato). Nessuna di queste frequenze è una previsione.\n")

    # 8
    w("## 8. Depositi e prelievi (separati dal risultato)\n")
    w(tabella(["Giorno", "Movimento", "$", "Nota"], [[data(r["giorno"]), r["tipo"], eur(r["usd"], True), r["nota"]] for r in F["voci"]]))
    w(f"\n- Entrate {mln(F['depositi'])} (depositi {mln(F['di_cui_depositi_veri'])} + {mln(F['di_cui_ricevuti_da_altri_indirizzi'])} ricevuti da altri indirizzi, quasi tutti in ETH), "
      f"uscite {mln(-F['prelievi'])} (prelievi {mln(-F['di_cui_prelievi_veri'])} + {mln(-F['di_cui_invii_hyperevm'])} inviati verso HyperEVM). Saldo: ha portato fuori {mln(-F['netto'])} più di quanto ha messo, e sul conto restano {mln(F['conto_ora'])}: "
      f"la somma, {mln(F['risultato_totale'], True)}, è il risultato di tutta la storia.")
    w(f"- **Ha portato fuori fondi a blocchi grandi.** " + F["racconto"])
    w(f"- Nel periodo visibile ha fatto entrare {eur(F['entrate_nel_periodo_coperto'])} e uscire {mln(-F['uscite_nel_periodo_coperto'])}.")
    w(f"- " + F["racconto_luglio"])
    w(f"\nGrado di certezza: **alto** sui movimenti; **nullo** su dove vanno i fondi dopo l'uscita e su chi possiede gli indirizzi di provenienza.\n")

    # 9
    w("## 9. Che cosa NON possiamo sapere\n")
    for s_ in R["limiti"]:
        w(f"- {s_}")
    w("")

    # 10
    w("## 10. Che cosa può imparare l'utente (osservazioni, non consigli)\n")
    for s_ in R["osservazioni"]:
        w(f"{s_}")
    w("")
    w("## Incongruenze e avvertenze sui dati della ricostruzione\n")
    for s_ in R["incongruenze"]:
        w(f"- {s_}")
    w("")
    w("## File\n")
    w("- `analisi.py`: rigenera questa nota, `analisi_2fcb.json` e le tabelle `tab_*.csv` (senza rete; `--candele` riscarica le candele giornaliere pubbliche).")
    w("- `tab_candele.csv`: candele giornaliere pubbliche di Hyperliquid (per BTC ed ETH si usano `data/spot.csv` e `data/eth_spot.csv` fin dove arrivano).")
    w("- " + "; ".join(f"`{k}`" for k in tab) + ".")
    return "\n".join(L) + "\n"


def main():
    d, f, cand = carica()
    oggi = d["aggiornato_il"][:10]
    x = spezza(f)
    o, s = tab_operazioni(d)
    e = ordini_eseguiti(x, {r.id: r.prezzo_ingresso for r in o[o.inizio_visibile == False].itertuples()})
    assert set(x.op) | {"ICP|0", "STBL|0", "UNI|0"} >= set(o.id) and len(set(x.op) - set(o.id)) == 0, "operazioni ricostruite diverse dal file dati"
    R = {"_d": d}
    R["profilo"] = profilo(o, d)
    R["ingressi"], ei, primi = ingressi(x, e, o, cand, d)
    R["uscite"], a_contro, ed = uscite(x, e, o, cand, oggi)
    R["rischio"], t = rischio(x, o, s, cand, d)
    R["risultati"] = risultati(o, d, s, x)
    R["confronto_w32"] = confronto_w32(o, t, oggi, cand)
    R["short_passivo"], tab_passivo = short_passivo(o, cand, d)
    R["scala_ordini"], R["scala_riepilogo"] = scala_ordini(d, cand, o, x)
    R["comportamenti"], R["ricoperture_minori"] = comportamenti(x, e, o, cand, d, R["ingressi"], R["uscite"], a_contro, oggi)
    R["flussi"] = flussi(d, s)
    S, K, F, W, SR = R["risultati"], R["rischio"], R["flussi"], R["confronto_w32"], R["scala_riepilogo"]

    # fatti specifici usati nel testo
    pk = K["picco_intragiornaliero"]
    op_pk = o[(o.moneta == pk["moneta"]) & (o.aperta_il.str[:10] <= pk["quando"][:10]) & (o.chiusa_il.fillna("9999").str[:10] >= pk["quando"][:10])].sort_values("max_usd").iloc[-1]
    pk["durata_minuti"], pk["netto_operazione"] = int(round(op_pk.durata_ore * 60)), r0(op_pk.netto)
    ar = o[o.moneta == "xyz:SILVER"].sort_values("netto").iloc[-1]
    ga = e[e.op == ar.id]
    ca = cand["xyz:SILVER"]
    var = (ca.chiusura / ca.chiusura.shift() - 1) * 100
    primi_gg = var[(var.index >= ar.aperta_il[:10])].iloc[:10]
    R["argento"] = {"netto": r0(ar.netto), "aperta": ar.aperta_il[:10], "chiusa": ar.chiusa_il[:10], "primo_prezzo": r0(ga.px.iloc[0], 1),
                    "rialzo_30g_pct": r0(rend_prima(cand, "xyz:SILVER", ga.giorno.iloc[0], ga.px.iloc[0], 30) * 100, 0), "crollo_giorno": primi_gg.idxmin(), "crollo_pct": r0(primi_gg.min(), 0),
                    "incassato_primo_mese": [r["di_cui_argento"] for r in S["per_mese"] if r["mese"] == ar.aperta_il[:7]][0],
                    "ordini_ingresso": int((ga.tipo == "inc").sum()), "ordini_uscita": int((ga.tipo == "dec").sum()), "max_usd": r0(ar.max_usd),
                    "max_su_conto": r0(ar.max_su_conto, 1), "funding": r0(ar.funding)}
    ub = o[(o.moneta == "BTC") & (o.stato == "chiusa")].sort_values("apre").iloc[-1]
    ba = o[(o.moneta == "BTC") & (o.stato == "aperta")].sort_values("apre")
    R["btc_aperta"] = None if ba.empty else {"aperta": ba.aperta_il.iloc[-1], "lato": ba.lato.iloc[-1], "max_usd": r0(ba.max_usd.iloc[-1]), "prezzo_ingresso": r0(ba.prezzo_ingresso.iloc[-1])}
    # ordini BTC rimasti dall'apertura dell'ultima chiusa: stesso lato d'ingresso, inseriti entro 60 s dall'apertura
    t_ub, lato_ing = secondi(ub.aperta_il), ("vende" if ub.lato == "short" else "compra")
    resto = [q for q in d["ordini"] if q["moneta"] == "BTC" and q["lato"] == lato_ing and abs(secondi(q["inserito_il"]) - t_ub) <= 60]
    R["btc_resto"] = {"n": len(resto), "valore": r0(sum(q["valore"] for q in resto)), "min": min((q["prezzo"] for q in resto), default=None),
                      "max": max((q["prezzo"] for q in resto), default=None), "ins_min": min((q["inserito_il"] for q in resto), default=""), "ins_max": max((q["inserito_il"] for q in resto), default="")}
    R["ultima_btc"] = {"chiusa": ub.chiusa_il or "", "aperta": ub.aperta_il, "durata_ore": r0(ub.durata_ore, 1), "max_usd": r0(ub.max_usd), "prezzo_ingresso": r0(ub.prezzo_ingresso), "netto": r0(ub.netto), "lato": ub.lato}
    wb = [r for r in W["operazioni_w32_nel_periodo"] if r["moneta"] == "BTC" and r["al"] == "aperta"]
    R["w32_ora_btc"] = (f"Per confronto, le regole di W3.2 sono {wb[0]['lato']} su BTC dal {data(wb[0]['dal'])} a {eur(wb[0]['prezzo_ingresso'])}: "
                        + ("stessa direzione" if wb[0]["lato"] == "short" else "direzione opposta") + ", ma questo resta contesto e non segnale.") if wb else "Le regole di W3.2 oggi non hanno posizione su BTC."
    so = [r for r in R["scala_ordini"] if r["moneta"] == "xyz:SILVER"]
    R["argento_ordini"] = (f"l'argento a {prezzo(so[0]['primo_prezzo'])}–{prezzo(so[0]['ultimo_prezzo'])} $ con il prezzo a circa {so[0]['prezzo_ora']:.0f} $; " if so else "")
    fm = {r["mese"]: r for r in F["per_mese"]}
    usc_max = min(F["per_mese"], key=lambda r: r["uscite"])
    prima_u = s[s.giorno.str[:7] <= usc_max["mese"]]
    dopo_u = s[s.giorno.str[:7] == usc_max["mese"]].valore_totale.iloc[-1]
    succ = [r for r in F["per_mese"] if r["mese"] > usc_max["mese"] and r["entrate"] > 0]
    F["racconto"] = (f"L'uscita più grande è di {mese_it(usc_max['mese'])}: {mln(-usc_max['uscite'])}, quando il risultato cumulato era {mln(usc_max['risultato_cumulato_a_fine_mese'], True)}; "
                     f"sul conto sono rimasti {eur(dopo_u)}" + (f", e in {mese_it(succ[0]['mese'])} ha rimesso {mln(succ[0]['entrate'])}" if succ else "")
                     + ". Dopo, solo uscite: " + ", ".join(f"{mln(-r['uscite'])} in {mese_it(r['mese'])}" for r in F["per_mese"] if r["mese"] > usc_max["mese"] and r["uscite"] < 0) + ".")
    dep = max((v for v in F["voci"] if v["tipo"] == "deposito" and v["giorno"] < d["copertura_dal"][:10] and v["giorno"] < "2025-08"), key=lambda v: v["usd"])
    k = s[(s.giorno >= dep["giorno"])].iloc[:4]
    F["racconto_luglio"] = (f"Il {data(dep['giorno'])} ha depositato {mln(dep['usd'])}; nelle due settimane successive il risultato del conto è passato da {eur(k.risultato_totale.iloc[0], True)} a "
                            f"{eur(k.risultato_totale.min(), True)} ({eur(k.risultato_totale.min() - k.risultato_totale.iloc[0], True)}): un deposito grande è arrivato subito prima della perdita più grande. Con quali operazioni, non si vede.")
    q = d["quadratura"]["storia_conto"]
    cm = K["calo_massimo_tutta_la_storia"]
    dep_calo = [v for v in F["voci"] if v["usd"] > 0 and cm["dal"] < v["giorno"] <= cm["al"]]
    dep_calo = max(dep_calo, key=lambda v: v["usd"]) if dep_calo else {"usd": 0.0, "giorno": cm["dal"]}
    R["luglio"] = {"conto_al_picco": r0(float(s[s.giorno == cm["dal"]].valore_totale.iloc[0])), "deposito": dep_calo["usd"], "deposito_giorno": dep_calo["giorno"]}
    R["vvv_max_usd"] = r0(a_contro.sort_values("contro_pct").max_usd.iloc[-1])
    R["regolamento_esecuzioni"] = r0(f[f.dir == "Settlement"].pnl.sum())
    R["scarto_serie"], R["risultato_serie_periodo"] = q["scarto"], q["portfolio_perp_dal_periodo"]
    SP = R["short_passivo"]
    ap2 = [r["aperture"] for r in S["per_mese"] if "2026-06" <= r["mese"] <= "2026-11"] or [0]
    pmr = [r for r in R["ingressi"]["prima_dell_ingresso"] if r["classe"] == "Monete minori" and r["lato"] == "short"][0]
    fms = [r for r in S["per_classe_lato"] if r["classe"] == "Monete minori" and r["lato"] == "short"][0]
    pre = s[s.giorno < d["copertura_dal"][:10]]
    pre_min = pre.risultato_totale.min()
    pre_max = pre[pre.index >= pre.risultato_totale.idxmin()].risultato_totale.max()
    mm = S["short_monete_minori"]
    be = [r for r in S["per_classe"] if r["classe"] == "BTC ed ETH"][0]
    P = R["profilo"]
    R["limiti"] = [
        f"**La storia prima del {data(d['copertura_dal'][:10])}**: circa un terzo dell'attività ({mln(q['volume_portfolio_perp'] - q['volume_esecuzioni'])} di scambi su {mln(q['volume_portfolio_perp'])}) non è visibile. "
        f"In quel tratto il conto ha prima perso {mln(cm['calo'])} e poi ne ha guadagnati {mln(pre_max - pre_min)}: non sappiamo con quali monete né con quale metodo. Tutto ciò che è scritto qui vale per l'ultimo anno.",
        "**Altri conti dello stesso proprietario**: riceve fondi da tre indirizzi e ne invia verso HyperEVM; non possiamo sapere se ha altri wallet, conti su altre piattaforme o conti collegati non dichiarati.",
        "**Coperture fuori da Hyperliquid**: gli short sulle monete minori potrebbero coprire monete possedute altrove (per esempio ricevute come investitore o come compenso). In quel caso il 'guadagno' visto qui sarebbe solo metà della storia e il suo 'pensiero' sarebbe proteggere un patrimonio, non scommettere al ribasso. Lo stesso vale per l'argento.",
        f"**Spot e staking**: nel periodo non compra né vende monete vere; i 533 ETH ricevuti nel 2025 non sono più sul conto e non sappiamo a che prezzo sono stati venduti. Ha {d['conto']['staking_hype']:,.0f} HYPE in staking".replace(",", ".") + " e un token (MAX) senza prezzo; il risultato totale del conto comprende circa " + mln(q["portfolio_totale"] - q["portfolio_perp_totale"]) + " di spot/staking che qui non è analizzato.",
        "**Gli ordini cancellati e le decisioni manuali**: vediamo solo gli ordini in attesa oggi. Non sappiamo quante volte ha messo e tolto ordini, né se ha usato stop poi cancellati o chiuso a mano a livelli prefissati. Per gli ordini rimasti su BTC non sappiamo se siano una scelta o un residuo.",
        "**Le intenzioni**: le frequenze misurano che cosa ha fatto, non perché. Non sappiamo perché da giugno 2026 ha operato meno, né che cosa farebbe se gli ordini lontani venissero eseguiti. Un comportamento visto per un anno in un mercato in discesa può cambiare se il mercato cambia.",
        "**Selezione**: questo wallet è stato scelto perché ha guadagnato. Chi ha usato lo stesso metodo e ha perso non lo stiamo guardando.",
    ]
    R["osservazioni"] = [
        f"1. **Il risultato è molto concentrato.** Una operazione (argento) vale il {pc(S['quota_migliore_su_totale_pct'])} del totale e senza le 3 migliori le operazioni chiuse sono a {eur(S['chiuse_senza_tre_migliori'], True)}. "
        f"Visto da fuori il totale sembra il frutto di un anno intero, ma il grosso viene da pochi giorni di gennaio 2026. Vale per qualsiasi wallet: prima del totale, guardare che cosa resta togliendo le 3 operazioni migliori.",
        f"2. **La parte che si è ripetuta è una sola.** Short su monete minori arrivati dopo un rialzo (mediana {pc(pmr['prima_7g_escluso_ingresso_pct'], 0, True)} nei 7 giorni prima escluso il giorno d'ingresso, {pc(pmr['mediana_7g_pct'], 0, True)} fino al suo prezzo), "
        f"con ordini limite e posizioni piccole (di solito il {num(P['max_su_conto_mediana_pct'])}% del conto): {mm['vincenti']} chiuse in utile su {mm['chiuse']}. Il mercato ha aiutato ({SP['scese']} monete su {SP['monete']} scese), "
        f"ma uno short passivo sulle stesse monete avrebbe reso circa {pc(SP['risultato_pct'], 0, True)}: dimensione e momento hanno contato. È un metodo che va contro il movimento; le regole di W3.2 lo seguono: sono due cose diverse.",
        f"3. **Le perdite grandi che vediamo vengono da posizioni grandi.** Le monete minori gli sono andate contro anche del 100–800% con perdite contenute, perché ogni posizione pesava pochi punti percentuali del conto. "
        f"Le perdite pesanti sono il long su BTC mediato in discesa ({eur(S['tre_peggiori'][0]['netto'], True)}, {pc(-K['perdita_peggiore']['su_conto_pct'], 0)} del conto) e, prima del periodo visibile, il {pc(-cm['pct'])} di luglio 2025 (di cui non si vedono le operazioni). "
        f"Fra gli ordini di oggi non ci sono stop; se ne abbia usati di manuali o poi cancellati non si vede.",
        f"4. **Su BTC ed ETH il risultato è negativo.** {be['vincenti']} operazioni in utile su {be['chiuse']}, {eur(W['suo_netto_btc_eth'], True)}, in gran parte in giornata con importi molto grandi (fino a {num(K['picco_intragiornaliero']['leva'], 1)} volte il conto per mezz'ora). "
        f"Ha perso sia quando era dal lato opposto alla simulazione delle regole di W3.2 sia quando era dallo stesso lato. Le sue mosse su BTC/ETH non aggiungono informazione alla strategia settimanale dell'utente.",
        f"5. **Da giugno 2026 ha operato poco e ha fatto uscire fondi.** Da giugno a novembre 2026 ha aperto da {min(ap2)} a {max(ap2)} operazioni al mese, oggi l'esposizione è pari al {num(SR['esposizione_ora'] / SR['conto'] * 100, 0)}% del conto e nel periodo sono usciti {mln(-F['uscite_nel_periodo_coperto'])}. "
        f"Il calo di attività è arrivato quando le monete su cui era short erano già scese (a inizio giugno 2026: mediana {pc(SP['a_giugno_2026_mediana_pct'], 0, True)} dal {data(d['copertura_dal'][:10])}, metà dei casi fra {pc(SP['a_giugno_2026_q25_pct'], 0, True)} e {pc(SP['a_giugno_2026_q75_pct'], 0, True)}). Il motivo non è noto.",
        f"6. **Aspetti sfavorevoli da non dimenticare.** Lo short senza stop visibile con aggiunte in salita ha una perdita potenziale non limitata su ogni posizione ({SP['moneta_peggiore']} è arrivata a {num(SP['moltiplicatore_peggiore'], 0)} volte). "
        f"Il funding sugli short di monete minori è costato il {pc(fms['funding_su_lordo_pct'])} del risultato lordo. Gli ordini residui su BTC, se eseguiti, aprirebbero uno short da {num(sum(r['valore'] for r in R['scala_ordini'] if r['moneta'] == 'BTC') / SR['conto'], 1)} volte il conto senza uscita visibile. "
        f"E un anno senza incidenti gravi non dimostra che il metodo sia sicuro: l'unico calo grande che vediamo (luglio 2025) è fuori dal periodo ricostruito.",
    ]
    R["incongruenze"] = incongruenze(d, o, x, S, F, SR, R["scala_ordini"])

    # tabelle
    tab = {}
    pd.DataFrame(S["per_mese"]).to_csv(QUI / "tab_per_mese.csv", index=False)
    tab["tab_per_mese.csv"] = 1
    tutte = sorted([{"moneta": k, "classe": classe(k), "lati": "/".join(sorted(set(g.lato))), "operazioni": len(g), "chiuse": int((g.stato == "chiusa").sum()),
                     "chiuse_in_utile": int(((g.stato == "chiusa") & (g.netto > 0)).sum()), "netto_chiuse": round(g[g.stato == "chiusa"].netto.sum(), 2),
                     "incassato_su_aperte": round(g[g.stato == "aperta"].netto.sum(), 2), "non_incassato": round(g.non_realizzato.sum(), 2), "totale": round(g.totale.sum(), 2),
                     "funding": round(g.funding.sum(), 2), "esposizione_massima": round(g.max_usd.max(), 2)} for k, g in o.groupby("moneta")], key=lambda r: -r["totale"])
    pd.DataFrame(tutte).to_csv(QUI / "tab_per_moneta.csv", index=False)
    tab["tab_per_moneta.csv"] = 1
    pd.DataFrame([{"moneta": r["moneta"], "prezzo": l[0], "quantita": l[1], "valore": l[2], "distanza_pct": l[3], "distanza_all_inserimento_pct": l[4], "inserito_con_apertura": l[5],
                   "prezzo_ora": r["prezzo_ora"]} for r in R["scala_ordini"] for l in r["liv"]]).to_csv(QUI / "tab_scala_ordini.csv", index=False)
    tab_passivo.round(2).to_csv(QUI / "tab_short_passivo.csv", index=False)
    tab["tab_short_passivo.csv"] = 1
    tab["tab_scala_ordini.csv"] = 1
    t[["giorno", "conto", "lordo", "netto", "long", "short", "posizioni", "maggiore", "quota_maggiore", "leva_lorda", "leva_netta"]].to_csv(QUI / "tab_esposizione_giornaliera.csv", index=False)
    tab["tab_esposizione_giornaliera.csv"] = 1
    pd.DataFrame(W["righe"]).drop(columns=["id"]).to_csv(QUI / "tab_confronto_w32.csv", index=False)
    tab["tab_confronto_w32.csv"] = 1
    pi = primi[["op", "coin", "lato", "giorno", "px", "r1", "r7", "r30", "p7x", "d7", "d30"]].rename(columns={"coin": "moneta", "px": "prezzo", "r1": "var_1g_pct", "r7": "var_7g_pct", "r30": "var_30g_pct",
                                                                                             "p7x": "var_7g_escluso_ingresso_pct", "d7": "dopo_7g_pct", "d30": "dopo_30g_pct"}).round(4)
    pi.to_csv(QUI / "tab_ingressi.csv", index=False)
    tab["tab_ingressi.csv"] = 1
    a_contro.drop(columns=["id"]).round(2).sort_values("contro_pct", ascending=False).to_csv(QUI / "tab_quando_va_contro.csv", index=False)
    tab["tab_quando_va_contro.csv"] = 1

    md = scrivi(R, tab)
    (QUI / "ANALISI.md").write_text(md, encoding="utf-8")

    pm = pmr
    numeri = {
        "copertura_dal": d["copertura_dal"][:10], "copertura_al": d["copertura_al"][:10], "mesi_coperti": P["mesi_coperti"],
        "operazioni": P["operazioni"], "chiuse": P["chiuse"], "aperte": P["aperte"], "monete": P["monete"],
        "operazioni_al_mese": P["aperture_al_mese"], "durata_mediana_giorni": P["durata_mediana_giorni"],
        "lato_prevalente": "short", "quota_short_pct": P["quota_short_pct"],
        "dimensione_mediana_su_conto_pct": P["max_su_conto_mediana_pct"],
        "win_rate_pct": S["win_rate_pct"], "rapporto_guadagno_perdita_medi": S["rapporto_medio"], "rapporto_senza_la_migliore": S["rapporto_medio_senza_la_migliore"],
        "netto_realizzato": S["netto_realizzato_totale"], "netto_chiuse": S["netto_chiuse"], "non_realizzato": S["non_realizzato"], "totale_con_aperto": S["totale_con_aperto"],
        "tre_migliori": S["tre_migliori"], "quota_tre_migliori_su_chiuse_pct": S["quota_tre_migliori_su_chiuse_pct"], "chiuse_senza_tre_migliori": S["chiuse_senza_tre_migliori"],
        "quota_tre_migliori_su_totale_pct": S["quota_tre_migliori_su_totale_pct"], "totale_senza_tre_migliori": S["totale_senza_tre_migliori"],
        "quota_migliore_su_totale_pct": S["quota_migliore_su_totale_pct"],
        "ordini_limite_ingresso_pct": R["ingressi"]["limite_pct_valore"], "ordini_limite_uscita_pct": R["uscite"]["limite_pct_valore"],
        "aggiunte_contro_pct": R["ingressi"]["aggiunte"]["contro_prezzo_medio_noto_pct"], "aggiunte_contro": f"{R['ingressi']['aggiunte']['contro_prezzo_medio_noto']}/{R['ingressi']['aggiunte']['n_prezzo_medio_noto']}",
        "aggiunte_contro_pct_valore": R["ingressi"]["aggiunte"]["contro_prezzo_medio_noto_pct_valore"], "ordini_ingresso_mediana": R["ingressi"]["ordini_ingresso_per_operazione"]["mediana"],
        "rialzo_prima_short_monete_minori": {"operazioni": pm["ingressi"], "monete": pm["monete"], "senza_dato": pm["senza_dato_7g"],
                                             "escluso_giorno_ingresso": {"mediana_pct": pm["prima_7g_escluso_ingresso_pct"], "saliti": pm["saliti_7g_escluso_ingresso"], "almeno_20": pm["oltre_+20_escluso_ingresso"]},
                                             "fino_al_suo_prezzo": {"mediana_pct": pm["mediana_7g_pct"], "saliti": pm["saliti_7g"], "almeno_20": pm["oltre_+20_in_7g"]},
                                             "base_7g_pct": pm["base_7g_pct"], "base_settimane_almeno_20_pct": pm["base_settimane_oltre_+20_pct"]},
        "dopo_short_monete_minori": {"dopo_7g_pct": pm["dopo_7g_pct"], "piu_basso_7g": pm["piu_basso_dopo_7g"], "base_7g_pct": pm["base_7g_pct"],
                                     "dopo_30g_pct": pm["dopo_30g_pct"], "piu_basso_30g": pm["piu_basso_dopo_30g"], "base_30g_pct": pm["base_30g_pct"]},
        "short_passivo": R["short_passivo"], "funding_short_monete_minori": {"funding": fms["funding"], "realizzato_lordo": fms["realizzato_lordo"], "pct": fms["funding_su_lordo_pct"]},
        "chiusure_d_ufficio": S["chiusure_d_ufficio"], "scarto_con_serie_conto": R["scarto_serie"], "operazioni_polvere": 2,
        "esposizione_su_conto_mediana": K["leva_lorda_mediana"], "esposizione_su_conto_max_fine_giornata": K["leva_lorda_max_fine_giornata"],
        "picco_intragiornaliero": pk, "giorni_netto_short": K["giorni_netto_short"], "giorni": K["giorni"],
        "calo_massimo_periodo_coperto": K["calo_massimo_periodo_coperto"], "calo_massimo_tutta_la_storia": K["calo_massimo_tutta_la_storia"],
        "perdita_peggiore": K["perdita_peggiore"], "funding": K["funding"]["totale"], "commissioni": K["funding"]["commissioni"],
        "mesi_positivi": S["mesi_positivi_realizzato"], "mesi": S["mesi"], "mesi_positivi_senza_argento": S["mesi_positivi_senza_argento"],
        "short_monete_minori": {k: v for k, v in mm.items() if k not in ("win_rate_pct", "migliore", "senza_zec")}, "btc_eth": {"in_utile": be["vincenti"], "operazioni": W["sue_operazioni_btc_eth"], "entro_24_ore": W["sue_entro_24_ore"], "netto": W["suo_netto_btc_eth"]},
        "esposizione_ora": SR["esposizione_ora"], "conto_ora": SR["conto"], "ordini_in_attesa": SR["ordini"], "ordini_in_attesa_valore": SR["valore"],
        "liquidazioni": [{k: v for k, v in r.items() if k != "max_usd"} for r in R["uscite"]["liquidazioni"]],
    }
    senza_md = lambda v: v.replace("**", "").replace("*", "").replace("`", "")
    J = {
        "versione": 1, "indirizzo": IND, "aggiornato_il": d["aggiornato_il"], "nota": "Descrizione, non previsione né consiglio. Contesto, mai segnale per W3.2.",
        "sintesi": R["sintesi"], "sintesi_oggi": R["sintesi_oggi"], "numeri": numeri,
        "per_mese": [{k: v for k, v in r.items() if k not in ("funding", "netto_operazioni_chiuse_nel_mese")} for r in S["per_mese"]], "per_moneta": [{k: v for k, v in r.items() if k not in ("win_rate_pct", "realizzato_lordo", "funding_su_lordo_pct", "funding", "realizzato_aperte", "non_realizzato")} for r in S["per_moneta"]], "per_lato": S["per_lato"], "per_classe": S["per_classe"],
        "prima_dell_ingresso": [{k: v for k, v in r.items() if "_1g" not in k and "tipico" not in k and k not in ("saliti_30g", "senza_dato_7g")}
                                                          for r in R["ingressi"]["prima_dell_ingresso"] if r["ingressi"] >= 7], "quando_va_contro": R["uscite"]["contro"],
        "scala_riepilogo": {k: (len(v) if k in ("monete_con_ordini_senza_posizione", "posizioni_senza_ordini") else v) for k, v in SR.items() if k != "per_mese_di_inserimento"},
        "scala_legenda_livelli": ["prezzo", "quantita", "valore", "distanza_pct", "distanza_all_inserimento_pct", "inserito_con_apertura (1 = stesso minuto di un'apertura)"],
        "scala_ordini": [{**{k: v for k, v in r.items() if k not in ("fonte_prezzo", "classe", "liv", "primo_valore", "posizione_se_tutti_usd", "passo_mediano_pct", "ins_min", "ins_max", "toccati_dopo", "parziali")},
                          "liv": [[compatto(c) for c in l] for l in r["liv"]]} for r in R["scala_ordini"]],
        "comportamenti": R["comportamenti"],
        "confronto_w32": {"etichetta": "Simulazione delle regole di W3.2 (W3 in uso dal 12/11/2026, W3.2 dal 22/11/2026): non posizioni reali dell'utente", "w32": W["operazioni_w32_nel_periodo"], "riepilogo": W["riepilogo"], "giorni_btc_eth": W["giorni_btc_eth"],
                          "legenda_righe": ["moneta", "lato", "aperta", "durata_ore (null = inizio non visibile)", "max_usd", "netto", "w32", "relazione", "ragione"],
                          "righe": [[r["moneta"], r["lato"], r["aperta"], r["durata_ore"] if r["inizio_visibile"] else None, r["max_usd"], r["netto"], r["w32"], r["relazione"], r["ragione_nella_finestra"]] for r in W["righe"]]},
        "flussi": {k: v for k, v in F.items() if k not in ("racconto", "racconto_luglio", "per_mese", "voci")},
        "limiti": [senza_md(v).split(". ")[0].rstrip(".") + "." for v in R["limiti"]],
    }
    def interi(v):  # 1234.0 → 1234: stesso numero, file più piccolo
        if isinstance(v, dict):
            return {k: interi(c) for k, c in v.items()}
        if isinstance(v, list):
            return [interi(c) for c in v]
        return int(v) if isinstance(v, float) and v.is_integer() else v
    testo = json.dumps(interi(J), ensure_ascii=False, separators=(",", ":"))
    (QUI / "analisi_2fcb.json").write_text(testo + "\n", encoding="utf-8")
    print(f"ANALISI.md {len(md.encode()) / 1024:.1f} KB · analisi_2fcb.json {len(testo.encode()) / 1024:.1f} KB · tabelle: {', '.join(tab)}")
    assert len(testo.encode()) < 40_000, "analisi_2fcb.json oltre 40 KB"


if __name__ == "__main__":
    main()
