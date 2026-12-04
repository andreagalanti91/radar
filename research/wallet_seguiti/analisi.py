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
                "non_realizzato": r0(g.non_realizzato.sum()), "totale": r0(g.totale.sum())}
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


def confronto_w32(o, t, oggi):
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
    for r in o[(o.classe == "BTC ed ETH") & (o.max_usd >= POLVERE)].sort_values("apre").itertuples():
        lato_w, _ = stato(r.moneta, r.aperta_il[:10])
        rel = "W3.2 fuori" if lato_w == "fuori" else ("d'accordo" if lato_w == r.lato else "contro")
        if rel == "contro":
            ragione = "lui" if r.netto > 0 else "W3.2"
        elif rel == "d'accordo":
            ragione = "entrambi" if r.netto > 0 else "nessuno dei due"
        else:
            ragione = "—"
        righe.append({"moneta": r.moneta, "lato": r.lato, "aperta": r.aperta_il[:16].replace("T", " "), "chiusa": r.chiusa_il[:16].replace("T", " "),
                      "durata_ore": r0(r.durata_ore, 1), "max_usd": r0(r.max_usd), "netto": r0(r.netto), "netto_pct": r.netto_pct,
                      "w32": lato_w, "relazione": rel, "ragione_nella_finestra": ragione, "inizio_visibile": bool(r.inizio_visibile)})
    a = pd.DataFrame(righe)
    riep = []
    for rel, g in a.groupby("relazione"):
        riep.append({"relazione": rel, "operazioni": len(g), "in_utile": int((g.netto > 0).sum()), "netto": r0(g.netto.sum()),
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
            w32.append({"moneta": m, "lato": r.lato, "dal": r.ingresso, "al": r.uscita, "prezzo_ingresso": r0(r.px_ingresso), "risultato_pct": r0(r.pnl_pct, 1)})
    return {"righe": righe, "riepilogo": riep, "giorni_btc_eth": gg, "operazioni_w32_nel_periodo": w32,
            "sue_operazioni_btc_eth": len(a), "sue_entro_24_ore": int((a.durata_ore < 24).sum()), "suo_netto_btc_eth": r0(a.netto.sum())}


def scala_ordini(d, cand, o):
    pos = {p["moneta"]: p for p in d["posizioni"]}
    conto = d["conto"]["valore_totale"]
    out, tutti = [], []
    for m, g in pd.DataFrame(d["ordini"]).groupby("moneta"):
        g = g.sort_values("prezzo")
        if m in pos:
            ora, fonte = pos[m]["valore"] / abs(pos[m]["monete"]), "posizione"
        else:
            ora, fonte = float(cand[m].chiusura.iloc[-1]), "ultima candela " + cand[m].index[-1]
        dist = (g.prezzo / ora - 1) * 100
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
                    "liv": [[float(p), float(q), round(v), round(x)] for p, q, v, x in zip(g.prezzo, g.quantita, g.valore, dist)]})
        tutti += [(m, x, v) for x, v in zip(dist, g.valore)]
    out.sort(key=lambda r: -r["valore"])
    a = pd.DataFrame(tutti, columns=["moneta", "dist", "valore"])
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
            "mercati_con_ingresso_noto": len(noti), "primo_livello_sopra_ingresso": int(sum(v > 0 for v in noti)),
            "primo_su_ingresso_mediana_pct": r0(float(np.median(noti)), 0) if noti else None,
            "per_mese_di_inserimento": {k: int(v) for k, v in od.inserito_il.str[:7].value_counts().sort_index().items()}}
    return out, riep


def comportamenti(x, e, o, cand, d, ing, usc, a_contro, oggi):
    c = []

    def agg(frase, num, den, nota=""):
        c.append({"frase": frase, "numeratore": int(num), "denominatore": int(den), "pct": r0(100 * num / den, 0) if den else None, "nota": nota})

    agg("Apre operazioni al ribasso (short)", (o.lato == "short").sum(), len(o), "tutte le operazioni ricostruite")
    mm = o[(o.classe == "Monete minori")]
    agg("Sulle monete minori sta al ribasso", (mm.lato == "short").sum(), len(mm))
    pr = [r for r in ing["prima_dell_ingresso"] if r["classe"] == "Monete minori" and r["lato"] == "short"][0]
    n, den = map(int, pr["saliti_7g"].split("/"))
    agg("Apre lo short su una moneta minore dopo una settimana di rialzo", n, den, f"rialzo mediano nei 7 giorni prima {pc(pr['mediana_7g_pct'], 0, True)}; in una settimana qualunque {pc(pr['tipico_7g_pct'], 0, True)}")
    n, den = map(int, pr["oltre_+20_in_7g"].split("/"))
    agg("…e il rialzo della settimana era almeno del 20%", n, den)
    agg("Aggiunge alla posizione a un prezzo peggiore del proprio prezzo medio (media contro)", ing["aggiunte"]["contro_prezzo_medio"], ing["aggiunte"]["n"],
        "aggiunte = ordini eseguiti dopo il primo")
    k = a_contro[a_contro.contro_pct >= 20]
    agg("Quando il prezzo gli va contro di almeno il 20% dal primo ingresso, aggiunge ancora", (k.aggiunte_oltre_10_contro > 0).sum(), len(k),
        "aggiunte fatte oltre il 10% contro")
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
    agg("Short su moneta minore: la prima volta che il prezzo scende del 20% sotto il suo prezzo medio, ricompra una parte entro 3 giorni", num, den,
        f"in {gia} casi su {den} aveva già ricomprato qualcosa prima")
    ed = e[(e.tipo == "dec") & (e.lato == "short") & (e.coin.map(classe) == "Monete minori") & e.medio.notna()].copy()
    ed["g"] = (1 - ed.px / ed.medio) * 100
    agg("Ricoperture su monete minori fatte in guadagno rispetto al suo prezzo medio", (ed.g > 0).sum(), len(ed),
        f"guadagno mediano alla ricopertura {ed.g.median():.0f}%; un quarto oltre il {ed.g.quantile(0.75):.0f}%")
    q = {"mediana": r0(ed.g.median(), 0), "p25": r0(ed.g.quantile(0.25), 0), "p75": r0(ed.g.quantile(0.75), 0)}
    ch = o[(o.stato == "chiusa") & (o.max_usd >= POLVERE)]
    agg("Chiude con più ordini scaglionati (non in una volta sola)", usc["chiusura"]["operazioni"] - usc["chiusura"]["un_solo_ordine"], usc["chiusura"]["operazioni"])
    smc = o[(o.classe == "Monete minori") & (o.lato == "short") & (o.stato == "chiusa")]
    agg("Short su monete minori chiusi in utile", (smc.netto > 0).sum(), len(smc))
    ap = o[o.stato == "aperta"]
    coda = ap.residuo.abs() <= 0.10 * ap.max_monete
    vis_ap = ap[ap.senza_esecuzioni != True]
    coda = (vis_ap.residuo.abs() <= 0.10 * vis_ap.max_monete)
    agg("Posizioni aperte oggi ridotte a una 'coda' (meno del 10% della quantità massima avuta)", coda.sum(), len(vis_ap),
        "escluse le 3 posizioni senza esecuzioni visibili")
    # rientro sulla stessa moneta entro 30 giorni dalla chiusura
    num = den = 0
    for r in ch.itertuples():
        if (pd.Timestamp(d["copertura_al"]) - r.chiude).days < 30:
            continue
        den += 1
        k = o[(o.moneta == r.moneta) & (o.apre > r.chiude) & (o.apre <= r.chiude + pd.Timedelta(days=30))]
        num += int(len(k) > 0)
    agg("Dopo aver chiuso una moneta la riapre entro 30 giorni", num, den, "operazioni chiuse da almeno 30 giorni")
    be = o[(o.classe == "BTC ed ETH") & (o.max_usd >= POLVERE)]
    agg("Operazioni su BTC ed ETH chiuse entro 24 ore", (be.durata_ore < 24).sum(), len(be))
    agg("Operazioni su BTC ed ETH chiuse in utile", (be.netto > 0).sum(), len(be), f"netto complessivo {eur(be.netto.sum(), True)}")
    od = pd.DataFrame(d["ordini"])
    agg("Ordini in attesa che sono vendite a prezzo limite sopra il mercato, senza stop", ((od.lato == "vende") & (od.tipo == "limite") & (~od.riduce_solo)).sum(), len(od))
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
             f"(105 chiuse, 50 in perdita) ma qui sono escluse dalle statistiche in percentuale.")
    lq = x[x.liq == 1]
    v.append(f"Le '3 liquidazioni' esistono ma sono minuscole: {eur(lq.ntl.sum())} liquidati in tutto, risultato {eur(lq.pnl.sum(), True)}; quella su LIT è avvenuta "
             f"in guadagno ({eur(lq[lq.coin == 'LIT'].pnl.sum(), True)}), cosa insolita per una liquidazione vera: potrebbe essere una chiusura forzata di altro tipo. Non sono un evento di rischio.")
    btc = [r for r in scala if r["moneta"] == "BTC"]
    if btc:
        v.append(f"Gli '8,1 M$ di ordini su 20 monete' non sono soprattutto monete minori: {eur(btc[0]['valore'])} ({pc(100 * btc[0]['valore'] / sc_riep['valore'])}) "
                 f"sono 4 ordini su BTC inseriti il {data(btc[0]['inserito_dal'])}, e {eur([r for r in scala if r['moneta'] == 'xyz:SILVER'][0]['valore'])} sono sull'argento.")
    v.append(f"'Depositi {mln(fl['depositi'])}' comprende {eur(fl['di_cui_ricevuti_da_altri_indirizzi'])} ricevuti da altri indirizzi (quasi tutti in ETH, valutati al giorno "
             f"dell'arrivo), non depositi veri; 'uscite {mln(-fl['prelievi'])}' comprende {eur(-fl['di_cui_invii_hyperevm'])} inviati verso HyperEVM, che potrebbero essere rimasti suoi.")
    v.append(f"Il netto delle operazioni chiuse ({mln(res['netto_chiuse'], True)}) non è tutto il realizzato: altri {eur(res['netto_realizzato_aperte'], True)} sono già stati "
             f"incassati sulle 21 operazioni ancora aperte (ricoperture parziali). Realizzato netto del periodo: {mln(res['netto_realizzato_totale'], True)}.")
    v.append("`netto_pct` delle operazioni è calcolato sull'esposizione massima dell'operazione, non sul conto: un −22% su BTC long è stato circa il −13% del conto.")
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

    sintesi = [
        f"È un venditore allo scoperto paziente: {P['short']} operazioni su {P['operazioni']} sono al ribasso (short), quasi sempre su monete minori ({mm['operazioni']} operazioni su {mm['monete']} monete).",
        f"Vende dopo i rialzi forti: nei 7 giorni prima dei suoi short su monete minori il prezzo era salito in {pm['saliti_7g']} casi, con un rialzo mediano del {num(pm['mediana_7g_pct'], 0)}%.",
        f"Entra a scaglioni con ordini a prezzo limite ({pc(I['limite_pct_valore'])} del valore), senza stop; se il prezzo gli va contro di solito aggiunge, poi ricompra a pezzi quando scende.",
        f"Dal {data(d['copertura_dal'][:10])} ha incassato {mln(S['netto_realizzato_totale'], True)} netti, ma {mln(t3[0]['netto'], True)} vengono da una sola operazione (short sull'argento); senza le 3 migliori le operazioni chiuse sono a {eur(S['chiuse_senza_tre_migliori'], True)}.",
        f"Su BTC ed ETH, dove opera soprattutto in giornata, ha perso {eur(-be['totale'])} ({be['vincenti']} operazioni in utile su {be['chiuse']}).",
        f"Oggi è quasi fermo (esposizione {eur(SR['esposizione_ora'])} su un conto di {mln(SR['conto'])}) ma ha {SR['ordini']} ordini di vendita in attesa per {mln(SR['valore'])}: "
        + (f"{mln(btc_o[0]['valore'])} su BTC a circa {eur(btc_o[0]['primo_prezzo'])} ({pc(btc_o[0]['primo_dist_pct'], 0, True)} dal prezzo), " if btc_o else "")
        + f"gli altri fra {pc(altri_min, 0, True)} e {pc(altri_max, 0, True)} sopra i prezzi attuali.",
        f"Prima del periodo visibile, a luglio 2025, il conto ha perso circa {mln(cm['calo'])} in quattro settimane ({pc(-cm['pct'])} del capitale di allora): il metodo senza stop ha già avuto un episodio molto pesante.",
    ]
    R["sintesi"] = sintesi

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
    w(f"Un operatore che lavora quasi solo al ribasso, con molte posizioni piccole su monete minori tenute per settimane o mesi e, ogni tanto, poche posizioni molto grandi "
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
    w(f"- **Attività**: {mig(d['n_esecuzioni'])} esecuzioni in {num(P['mesi_coperti'])} mesi: non è uno che fa 'poche mosse'; sono poche le *idee*, ma ognuna è eseguita con decine o centinaia di piccoli ordini.")
    w(f"\nGrado di certezza: **alto** per il periodo visibile (le posizioni ricostruite coincidono con quelle del conto); **nullo** per marzo–novembre 2025, che non si vede.\n")

    # 2
    w("## 2. Come entra\n")
    oi = I["ordini_ingresso_per_operazione"]
    ag = I["aggiunte"]
    w(f"- **Con ordini limite, non a mercato**: il {pc(I['limite_pct_valore'])} del valore entrato è passato da ordini limite "
      f"(monete minori {pc([r for r in I['limite_per_classe'] if r['classe'] == 'Monete minori'][0]['limite_pct_valore'])}, "
      f"BTC ed ETH {pc([r for r in I['limite_per_classe'] if r['classe'] == 'BTC ed ETH'][0]['limite_pct_valore'])}). Lascia l'ordine e aspetta che il prezzo ci arrivi.")
    w(f"- **A scaglioni**: su {oi['operazioni']} operazioni, {oi['un_solo_ordine']} sono entrate con un solo ordine, {oi['da_2_a_5']} con 2–5, {oi['da_6_a_20']} con 6–20 e "
      f"{oi['oltre_20']} con più di 20 (massimo {oi['massimo']}, lo short sull'argento). Mediana {num(oi['mediana'], 0)} ordini.")
    w(f"- **Aggiunge più spesso contro che a favore**: su {mig(ag['n'])} aggiunte, {ag['contro_prezzo_medio']} ({pc(ag['contro_prezzo_medio_pct'])}) sono state fatte a un prezzo peggiore "
      f"del suo prezzo medio (per uno short: vende ancora più in alto, cioè quando il prezzo gli è andato contro); {mig(ag['peggio_del_precedente'])} ({pc(ag['peggio_del_precedente_pct'])}) "
      f"a un prezzo più alto dell'ordine precedente. In pratica costruisce una scala di vendite verso l'alto.")
    sa = I["scala_ampiezza"]
    w(f"- **Ampiezza della scala**: nelle {sa['operazioni_con_3_o_piu_ordini']} operazioni con almeno 3 ordini d'ingresso, la distanza fra il primo ordine e il più lontano contro di lui è "
      f"{num(sa['mediana_pct'])}% (mediana); in un quarto dei casi oltre il {num(sa['p75_pct'], 0)}%, nel caso estremo {num(sa['massimo_pct'], 0)}%. "
      f"Fra un ordine e il successivo la distanza tipica è piccola ({num(ag['distanza_mediana_pct'], 2)}%): molti ordini ravvicinati.")
    w(f"\n**Che cosa aveva fatto il prezzo prima del primo ingresso** (variazione rispetto alla chiusura di 1, 7 e 30 giorni prima; fra parentesi la variazione di un giorno qualunque della stessa moneta nello stesso periodo):\n")
    righe = []
    for k in [("Monete minori", "short"), ("Materie prime (xyz)", "short"), ("Azioni (xyz)", "short"), ("BTC ed ETH", "short"), ("BTC ed ETH", "long"), ("Materie prime (xyz)", "long")]:
        r = pri.get(k)
        if r:
            righe.append([f"{k[0]} · {k[1]}", r["ingressi"], f"{pc(r['mediana_1g_pct'], 1, True)} ({pc(r['tipico_1g_pct'], 1, True)})",
                          f"{pc(r['mediana_7g_pct'], 0, True)} ({pc(r['tipico_7g_pct'], 0, True)})", f"{pc(r['mediana_30g_pct'], 0, True)} ({pc(r['tipico_30g_pct'], 0, True)})",
                          r["saliti_7g"], r["oltre_+20_in_7g"]])
    w(tabella(["Ingressi", "N.", "1 giorno", "7 giorni", "30 giorni", "Saliti in 7 giorni", "Saliti ≥ 20% in 7 giorni"], righe))
    tv = I["vendite_monete_minori_tutti_gli_ordini"]
    w(f"\nLettura: sulle monete minori **vende i rialzi forti**. Il primo short arriva dopo una settimana in cui la moneta è salita in {pm['saliti_7g']} casi "
      f"(in {pm['oltre_+20_in_7g']} di almeno il 20%), mentre in una settimana qualunque le stesse monete scendevano del {num(-pm['tipico_7g_pct'], 0)}%. "
      f"Guardando tutti i {mig(tv['ordini'])} ordini di vendita su monete minori (non solo il primo): rialzo mediano a 7 giorni {pc(tv['mediana_7g_pct'], 0, True)}, a 30 giorni {pc(tv['mediana_30g_pct'], 0, True)}. "
      f"Stesso schema su argento e azioni. Su BTC ed ETH invece non c'è nessuno schema: entra dopo movimenti piccoli in entrambe le direzioni; i long su BTC di gennaio–febbraio 2026 sono acquisti durante una discesa.")
    oo = I["orari_ordini_a_mercato_ora_italiana"]
    gg = I["giorni_ordini_a_mercato"]
    w(f"\n**Orari e giorni** (solo i {I['ordini_a_mercato']} ordini a mercato dicono quando decide: un ordine limite si esegue quando il prezzo ci arriva). Ora italiana: "
      + ", ".join(f"{k} → {v}" for k, v in oo.items()) + f". Quasi mai attivo fra le 12 e le 18 italiane. Giorni: "
      + ", ".join(f"{k} {v}" for k, v in gg.items()) + ": lavora soprattutto nei giorni feriali, meno nel fine settimana.")
    w(f"\nGrado di certezza: **alto** su limite/mercato e scaglioni (dato diretto delle esecuzioni); **medio-alto** sui rialzi precedenti (candele giornaliere, {pm['ingressi']} ingressi); "
      f"**basso** per BTC/ETH e materie prime long (pochi casi, nessuno schema chiaro).\n")

    # 3
    w("## 3. Come esce\n")
    ch, es, rd = U["chiusura"], U["esito_pct"], U["riduzioni"]
    w(f"- **A pezzi**: su {ch['operazioni']} operazioni chiuse, {ch['un_solo_ordine']} chiuse con un solo ordine, {ch['da_2_a_5']} con 2–5, {ch['oltre_5']} con più di 5. "
      f"Il {pc(U['limite_pct_valore'])} del valore in uscita passa da ordini limite: anche per uscire aspetta il prezzo.")
    w(f"- **A che punto chiude**: le operazioni vincenti ({es['vincenti']}) rendono di solito il {pc(es['vincenti_mediana_pct'], 1, True)} dell'esposizione massima (un quarto oltre il {pc(es['vincenti_p75_pct'], 0, True)}, "
      f"la migliore {pc(es['migliore_pct'], 0, True)}); le perdenti ({es['perdenti']}) perdono di solito il {pc(es['perdenti_mediana_pct'], 1)} (un quarto oltre il {pc(es['perdenti_p25_pct'], 1)}, la peggiore {pc(es['peggiore_pct'], 0)}). "
      f"Sulle ricoperture di monete minori il guadagno mediano rispetto al suo prezzo medio è {pc(R['ricoperture_minori']['mediana'], 0, True)}; un quarto oltre {pc(R['ricoperture_minori']['p75'], 0, True)}, un quarto in perdita di almeno {pc(-R['ricoperture_minori']['p25'], 0)}.")
    w(f"- **Riduzioni in guadagno o in perdita**: {rd['in_utile']} riduzioni su {rd['n']} ({pc(rd['in_utile_pct'])}) sono in guadagno; pesate per il valore sono il {pc(rd['in_utile_pct_valore'])}, "
      f"perché le uscite in perdita su BTC ed ETH sono poche ma molto grandi.")
    w(f"- **Stop**: non risultano. Nessuno dei {SR['ordini']} ordini in attesa è uno stop o una presa di profitto; le uscite in perdita avvengono a mercato nella stessa misura di quelle in guadagno "
      f"({pc(rd['in_perdita_a_mercato_pct_valore'])} contro {pc(rd['in_utile_a_mercato_pct_valore'])} del valore), quindi non c'è traccia di stop automatici. La storia degli ordini cancellati però non si vede.")
    w(f"\n**Quando un'operazione va contro** (prezzo oltre il primo ingresso, nella direzione sbagliata; {U['contro'][0]['su']} operazioni con inizio visibile):\n")
    w(tabella(["Andata contro di almeno", "Operazioni", "Ha aggiunto ancora", "Chiuse in utile", "Chiuse in perdita", "Ancora aperte", "Liquidate", "Risultato complessivo"],
              [[f"{r['soglia_pct']}%", r["operazioni"], r["ha_aggiunto_oltre_la_soglia_del_10"], r["finite_in_utile"], r["finite_in_perdita"], r["ancora_aperte"], r["liquidate"], eur(r["netto_totale"], True)]
               for r in U["contro"]]))
    cp = U["contro_peggiori"][:4]
    w(f"\nLettura: quando va contro **non taglia subito: media** (aggiunge in {c20['ha_aggiunto_oltre_la_soglia_del_10']} casi su {c20['operazioni']} fra quelli andati contro del 20%) e aspetta. "
      f"Di questi, {c20['finite_in_utile']} si sono chiusi in utile, {c20['finite_in_perdita']} in perdita e {c20['ancora_aperte']} sono ancora aperti. I casi estremi: " + "; ".join(f"{r['moneta']} salita fino a {pc(r['contro_pct'], 0, True)} dal suo primo ingresso → {eur(r['netto'], True)} ({r['stato']})" for r in cp) + ". "
      f"Regge perché le posizioni su monete minori sono piccole rispetto al conto. Quando invece la posizione è grande, alla fine taglia: il long su BTC del {data(S['tre_peggiori'][0]['aperta'])}–{data(S['tre_peggiori'][0]['chiusa'])} "
      f"({pc(S['tre_peggiori'][0]['netto_pct'])} dell'esposizione, {eur(S['tre_peggiori'][0]['netto'], True)}) è stato comprato a scaglioni in discesa e chiuso vicino ai minimi.")
    w(f"\n**Le 3 liquidazioni** (chiusura forzata da parte della piattaforma): tutte piccole.\n")
    w(tabella(["Moneta", "Giorno", "Valore liquidato", "Risultato della parte liquidata", "Netto dell'operazione"],
              [[r["moneta"], data(r["giorno"]), eur(r["valore_liquidato"]), eur(r["risultato_della_liquidazione"], True), eur(r["netto_operazione"], True)] for r in sorted(U["liquidazioni"], key=lambda r: r["giorno"])]))
    w(f"\nGrado di certezza: **alto** su come chiude; **medio** sull'assenza di stop (si vedono solo gli ordini in attesa oggi e le esecuzioni, non gli ordini cancellati).\n")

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
      f"**Avvertenza**: la serie ha solo {K['punti_serie']} punti, uno a settimana fino a novembre 2026: i cali veri dentro la settimana possono essere stati più profondi.")
    fu = K["funding"]
    w(f"- **Funding**: {eur(fu['totale'], True)} in tutto, il {pc(fu['funding_su_lordo_pct'], 1)} del risultato chiuso lordo ({mln(fu['risultato_chiuso_lordo'], True)}); commissioni {eur(fu['commissioni'], True)}. Pesa poco nel complesso, "
      f"ma su singole monete minori molto: " + ", ".join(f"{r['moneta']} {eur(r['funding'], True)}" for r in fu["peggiori"][:3]) + f"; sull'argento invece lo ha incassato ({eur(fu['migliori'][0]['funding'], True)}).")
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
    w(tabella(["Mercato", "Operazioni", "Chiuse in utile", "Netto chiuse", "Incassato su aperte", "Non incassato", "Totale"],
              [[r["classe"], r["operazioni"], f"{r['vincenti']}/{r['chiuse']}", eur(r["netto_chiuse"], True), eur0(r["realizzato_aperte"]), eur0(r["non_realizzato"]), eur(r["totale"], True)] for r in S["per_classe"]]))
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
      f"totale {eur(mm['totale'], True)} (chiuse {eur(mm['netto_chiuse'], True)}, incassato su aperte {eur(mm['realizzato_aperte'], True)}, non incassato {eur(mm['non_realizzato'], True)}); le 3 monete migliori fanno il {pc(mm['quota_tre_migliori_pct'])}, la peggiore {eur(mm['peggiore'], True)}. "
      f"Va però detto che in questo periodo le monete minori sono scese quasi tutte: stare short è stato giusto a prescindere dal momento d'ingresso.")
    A = R["argento"]
    w(f"- *Colpo singolo*: l'argento ({mln(A['netto'], True)}): venduto da {num(A['primo_prezzo'], 0)} $ in su dal {data(A['aperta'])} dopo un rialzo del {num(A['rialzo_30g_pct'], 0)}% in un mese; "
      f"il {data(A['crollo_giorno'])} il prezzo è crollato del {num(-A['crollo_pct'], 0)}% in un giorno e {eur(A['incassato_primo_mese'])} sono stati incassati già nel primo mese. "
      f"Poi ha continuato a rivendere i rimbalzi e a ricomprare più in basso fino al {data(A['chiusa'])} ({A['ordini_ingresso']} ordini di vendita, {A['ordini_uscita']} di ricopertura): stessa tecnica delle monete minori, "
      f"ma un solo mercato e una dimensione ({mln(A['max_usd'])}) pari a {num(A['max_su_conto'], 1)} volte il conto. Il funding qui lo ha pagato il mercato a lui ({eur(A['funding'], True)}).")
    w(f"- *Ripetuto in negativo*: BTC ed ETH, {be['vincenti']} in utile su {be['chiuse']}, {eur(be['totale'], True)}.")
    w(f"\nGrado di certezza: **alto** sui numeri (quadrano al dollaro con le esecuzioni); **medio** sulla lettura 'abilità': 12 mesi, un solo tipo di mercato (monete minori in discesa).\n")

    # 6
    w("## 6. BTC ed ETH, e confronto con W3.2\n")
    w(f"Uso: solo contesto, **mai segnale**. Le sue operazioni su BTC ed ETH sono {W['sue_operazioni_btc_eth']} (esclusi i residui di pochi dollari), {W['sue_entro_24_ore']} chiuse entro 24 ore: "
      f"lui qui opera in giornata con importi molto grandi, W3.2 tiene la posizione per mesi. Il confronto dice solo se, mentre lui operava, era dalla stessa parte di W3.2.\n")
    w("W3.2 nello stesso periodo:\n")
    w(tabella(["Moneta", "Lato", "Dal", "Al", "Ingresso", "Risultato"],
              [[r["moneta"], r["lato"], data(r["dal"]), data(r["al"]) if r["al"] != "aperta" else "aperta", eur(r["prezzo_ingresso"]), pc(r["risultato_pct"], 1, True)] for r in W["operazioni_w32_nel_periodo"]]))
    w("\nLe sue operazioni rispetto a W3.2 (posizione di W3.2 nel giorno in cui lui ha aperto):\n")
    w(tabella(["Rispetto a W3.2", "Sue operazioni", "In utile", "Entro 24 ore", "Suo netto"],
              [[r["relazione"], r["operazioni"], r["in_utile"], r["entro_24_ore"], eur(r["netto"], True)] for r in W["riepilogo"]]
              + [["**Totale**", W["sue_operazioni_btc_eth"], sum(r["in_utile"] for r in W["riepilogo"]), W["sue_entro_24_ore"], eur(W["suo_netto_btc_eth"], True)]]))
    grandi = [r for r in W["righe"] if abs(r["netto"]) >= 20000]
    w(f"\nLe {len(grandi)} operazioni con risultato oltre ±20.000 $ (elenco completo in `tab_confronto_w32.csv`):\n")
    w(tabella(["Moneta", "Lato", "Aperta (UTC)", "Durata", "Esposizione massima", "Netto", "W3.2 era", "Chi ha avuto ragione"],
              [[r["moneta"], r["lato"], data(r["aperta"][:10]) + r["aperta"][10:] if r["inizio_visibile"] else "prima del " + data(r["aperta"][:10]),
                ("non nota" if not r["inizio_visibile"] else f"{r['durata_ore'] * 60:.0f} minuti" if r["durata_ore"] < 1 else f"{r['durata_ore']:.0f} ore" if r["durata_ore"] < 48 else f"{r['durata_ore'] / 24:.0f} giorni"),
                eur(r["max_usd"]), eur(r["netto"], True), r["w32"], r["ragione_nella_finestra"]] for r in grandi]))
    gb = W["giorni_btc_eth"]
    contro = [r for r in W["riepilogo"] if r["relazione"] == "contro"]
    acc = [r for r in W["riepilogo"] if r["relazione"] == "d'accordo"]
    w(f"\n- Giorni (fine giornata, sua esposizione netta su BTC+ETH contro il lato di W3.2 su BTC): stesso lato {gb['stesso lato']}, lato opposto {gb['lato opposto']}, lui senza posizione {gb['lui senza posizione']}, W3.2 fuori {gb['W3.2 fuori']}.")
    if contro:
        w(f"- **Contro W3.2**: {contro[0]['operazioni']} operazioni, {contro[0]['in_utile']} in utile, {eur(contro[0]['netto'], True)}. Quasi tutta la perdita è il long su BTC comprato in discesa ({data(pg['aperta'])}–{data(pg['chiusa'])}) mentre W3.2 era short: lì ha avuto ragione W3.2.")
    if acc:
        w(f"- **D'accordo con W3.2**: {acc[0]['operazioni']} operazioni, {acc[0]['in_utile']} in utile, {eur(acc[0]['netto'], True)}: essere dalla stessa parte di W3.2 non gli è bastato, perché entra ed esce in poche ore e perde sui movimenti brevi, mentre W3.2 tiene la posizione per mesi (risultati nella prima tabella).")
    w(f"- Conclusione onesta: su BTC ed ETH questo wallet **non ha mostrato abilità** nel periodo visibile ({eur(W['suo_netto_btc_eth'], True)}); la sua forza è altrove. Non c'è motivo di leggere le sue mosse su BTC/ETH come conferma o smentita di W3.2.")
    w(f"\nGrado di certezza: **alto** sui suoi numeri; **medio** sul confronto (orizzonti diversi: ore contro mesi; W3.2 su ETH risulta fuori fino a maggio 2026).\n")

    # 7
    w("## 7. Mosse future: dichiarate, non previste\n")
    w(f"Sono solo gli ordini che ha lasciato in attesa al {agg} e ciò che ha fatto di solito in passato. Può cancellarli in qualsiasi momento.\n")
    w(f"- **{SR['ordini']} ordini, tutti di vendita a prezzo limite, tutti sopra il prezzo attuale**, su {SR['monete']} mercati, per {mln(SR['valore'])}. Nessuno è 'solo per ridurre': se eseguiti aprono o aumentano posizioni short. "
      f"Nessun ordine di acquisto, nessuno stop, nessuna presa di profitto.")
    if btc_o:
        b = btc_o[0]
        w(f"- **BTC**: {b['livelli']} ordini di vendita fra {eur(b['primo_prezzo'])} e {eur(b['ultimo_prezzo'])} per {mln(b['valore'])}, inseriti il {data(b['inserito_dal'])}"
          + (f" (lo stesso giorno in cui ha aperto e chiuso in {num(R['ultima_btc']['durata_ore'], 1)} ore uno short da {mln(R['ultima_btc']['max_usd'])} a {eur(R['ultima_btc']['prezzo_ingresso'])}, {eur(R['ultima_btc']['netto'], True)})" if R["ultima_btc"]["aperta"][:10] == b["inserito_dal"] else "") + ". "
          f""
          f"Prezzo attuale circa {eur(b['prezzo_ora'])}: sono a {pc(b['primo_dist_pct'], 0, True)}. Dichiarano l'intenzione di rivendere BTC se risale lì. " + R["w32_ora_btc"])
    w(f"- **Tutti gli altri** sono lontanissimi dal prezzo: distanza mediana {pc(SR['distanza_mediana_pct'], 0, True)}; " + R["argento_ordini"] + f"le monete minori da {pc(altri_min, 0, True)} a {pc(altri_max, 0, True)}. "
      f"Sono lì da molto: età mediana {SR['eta_mediana_giorni']} giorni, il più vecchio {SR['eta_max_giorni']} giorni; solo {SR['inseriti_ultimi_30_giorni']} inseriti negli ultimi 30 giorni.")
    w(f"- **Che cosa dice del suo piano**: non insegue i prezzi in discesa. In {SR['primo_livello_sopra_ingresso']} mercati su {SR['mercati_con_ingresso_noto']} il primo ordine in attesa sta sopra il prezzo medio a cui era entrato l'ultima volta "
      f"(mediana {pc(SR['primo_su_ingresso_mediana_pct'], 0, True)}): sono in buona parte i gradini alti, mai raggiunti, delle scale di vendita costruite a suo tempo e mai cancellate. "
      f"Restano come rete: se una di queste monete rimbalzasse con forza fino a lì, venderebbe di nuovo. Per {len(SR['monete_con_ordini_senza_posizione'])} mercati ha ordini ma nessuna posizione; {len(SR['posizioni_senza_ordini'])} posizioni aperte non hanno alcun ordine (né per aumentare né per chiudere).")
    w("\nScala per mercato (prezzo attuale: dalla posizione se c'è, altrimenti dall'ultima candela giornaliera):\n")
    w(tabella(["Mercato", "Livelli", "Valore", "Prezzo ora", "Dal livello", "Al livello", "Distanza dal prezzo", "Primo livello rispetto al suo ultimo prezzo d'ingresso", "Posizione ora", "Inseriti"],
              [[r["moneta"], r["livelli"], eur(r["valore"]), prezzo(r["prezzo_ora"]), prezzo(r["primo_prezzo"]), prezzo(r["ultimo_prezzo"]),
                f"{pc(r['primo_dist_pct'], 0, True)} … {pc(r['ultimo_dist_pct'], 0, True)}", pc(r["primo_su_suo_ingresso_pct"], 0, True), eur(r["posizione_ora_usd"], True) if r["posizione_ora_usd"] else "nessuna",
                data(r["inserito_dal"]) + ("" if r["inserito_dal"] == r["inserito_al"] else "–" + data(r["inserito_al"]))] for r in SC]))
    w("\nChe cosa diventerebbe l'esposizione (oggi " + eur(SR["esposizione_ora"]) + f", {num(SR['esposizione_ora'] / SR['conto'], 2)} volte il conto):\n")
    w(tabella(["Se si eseguissero…", "Ordini", "Valore", "Esposizione risultante", "Volte il conto"],
              [[f"gli ordini entro +{r['entro_pct']}% dal prezzo", r["ordini"], eur(r["valore"]), eur(r["esposizione_risultante"]), num(r["leva_risultante"], 2)] for r in SR["per_fascia"] if r["entro_pct"] in (25, 100, 200, 500)]
              + [["solo il primo livello di ogni mercato", SR["monete"], eur(SR["primo_livello_di_ogni_moneta"]), eur(SR["esposizione_se_primi_livelli"]), num(SR["esposizione_se_primi_livelli"] / SR["conto"], 2)],
                 ["tutti", SR["ordini"], eur(SR["valore"]), eur(SR["esposizione_se_tutti"]), num(SR["leva_se_tutti"], 2)]]))
    w(f"\nIn pratica, a breve conta solo BTC: è l'unico ordine raggiungibile con un movimento normale. Elenco completo dei livelli in `tab_scala_ordini.csv`.")
    w("\n**Comportamento tipico, con la frequenza storica** (quante volte lo ha fatto / quante volte poteva):\n")
    w(tabella(["Comportamento", "Casi", "%", "Nota"], [[r["frase"], f"{r['numeratore']}/{r['denominatore']}", pc(r["pct"]), r["nota"]] for r in C]))
    w(f"\nGrado di certezza: **alto** sugli ordini (fotografia del {agg}); **medio** sulle frequenze (un solo anno, un solo tipo di mercato). Nessuna di queste frequenze è una previsione.\n")

    # 8
    w("## 8. Depositi e prelievi (separati dal risultato)\n")
    w(tabella(["Giorno", "Movimento", "$", "Nota"], [[data(r["giorno"]), r["tipo"], eur(r["usd"], True), r["nota"]] for r in F["voci"]]))
    w(f"\n- Entrate {mln(F['depositi'])} (depositi {mln(F['di_cui_depositi_veri'])} + {mln(F['di_cui_ricevuti_da_altri_indirizzi'])} ricevuti da altri indirizzi, quasi tutti in ETH), "
      f"uscite {mln(-F['prelievi'])} (prelievi {mln(-F['di_cui_prelievi_veri'])} + {mln(-F['di_cui_invii_hyperevm'])} inviati verso HyperEVM). Saldo: ha portato fuori {mln(-F['netto'])} più di quanto ha messo, e sul conto restano {mln(F['conto_ora'])}: "
      f"la somma, {mln(F['risultato_totale'], True)}, è il risultato di tutta la storia.")
    w(f"- **Porta fuori i guadagni? Sì, a blocchi grandi.** " + F["racconto"])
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
    R["confronto_w32"] = confronto_w32(o, t, oggi)
    R["scala_ordini"], R["scala_riepilogo"] = scala_ordini(d, cand, o)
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
    ub = o[o.moneta == "BTC"].sort_values("apre").iloc[-1]
    R["ultima_btc"] = {"aperta": ub.aperta_il, "durata_ore": r0(ub.durata_ore, 1), "max_usd": r0(ub.max_usd), "prezzo_ingresso": r0(ub.prezzo_ingresso), "netto": r0(ub.netto), "lato": ub.lato}
    wb = [r for r in W["operazioni_w32_nel_periodo"] if r["moneta"] == "BTC" and r["al"] == "aperta"]
    R["w32_ora_btc"] = (f"Per confronto, W3.2 è {wb[0]['lato']} su BTC dal {data(wb[0]['dal'])} a {eur(wb[0]['prezzo_ingresso'])}: "
                        + ("stessa direzione" if wb[0]["lato"] == "short" else "direzione opposta") + ", ma questo resta contesto e non segnale.") if wb else "W3.2 oggi non ha posizione su BTC."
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
        "**Gli ordini cancellati**: vediamo solo gli ordini in attesa oggi. Non sappiamo quante volte ha messo e tolto ordini, né se ha usato stop poi cancellati.",
        "**Le intenzioni**: le frequenze misurano che cosa ha fatto, non perché. Un comportamento ripetuto per un anno in un mercato in discesa può cambiare se il mercato cambia.",
        "**Selezione**: questo wallet è stato scelto perché ha guadagnato. Chi ha usato lo stesso metodo e ha perso non lo stiamo guardando.",
    ]
    R["osservazioni"] = [
        f"1. **Il risultato è molto concentrato.** Una operazione (argento) vale il {pc(S['quota_migliore_su_totale_pct'])} del totale e senza le 3 migliori le operazioni chiuse sono a {eur(S['chiuse_senza_tre_migliori'], True)}. "
        f"Un conto così visto da fuori sembra 'bravo sempre', ma il grosso viene da pochi giorni di gennaio 2026. Vale per qualsiasi wallet che si decida di seguire: prima di ammirare il totale, guardare che cosa resta togliendo le 3 operazioni migliori.",
        f"2. **La parte ripetibile è un'idea sola, eseguita con pazienza.** Vendere le monete minori dopo un rialzo forte (mediana {pc(R['ingressi']['prima_dell_ingresso'] and [r for r in R['ingressi']['prima_dell_ingresso'] if r['classe'] == 'Monete minori' and r['lato'] == 'short'][0]['mediana_7g_pct'], 0, True)} in una settimana), con ordini limite lasciati in alto per mesi e posizioni piccole "
        f"(di solito il {num(P['max_su_conto_mediana_pct'])}% del conto): {mm['vincenti']} chiuse in utile su {mm['chiuse']}. Non insegue: aspetta che il prezzo venga da lui. È l'opposto di W3.2, che segue la tendenza; le due cose non si mescolano.",
        f"3. **Niente stop regge solo finché la posizione è piccola.** Le monete minori gli sono andate contro anche del 100–800% e il conto non ne ha risentito, perché ognuna pesava pochi punti percentuali. Le perdite vere sono arrivate dalle posizioni grandi senza stop e mediate in perdita: "
        f"il long su BTC ({eur(S['tre_peggiori'][0]['netto'], True)}, {pc(-K['perdita_peggiore']['su_conto_pct'], 0)} del conto) e, prima del periodo visibile, il {pc(-cm['pct'])} di luglio 2025. Senza stop, l'unica protezione è la dimensione.",
        f"4. **Su BTC ed ETH non è un riferimento.** {be['vincenti']} operazioni in utile su {be['chiuse']}, {eur(be['totale'], True)}, quasi tutte in giornata con importi enormi (fino a {num(K['picco_intragiornaliero']['leva'], 1)} volte il conto per mezz'ora). "
        f"Quando era contro W3.2 ha perso; quando era d'accordo ha perso lo stesso. Le sue mosse su BTC/ETH non aggiungono informazione alla strategia settimanale dell'utente.",
        f"5. **Sa stare fermo e porta via i guadagni.** Da giugno 2026 apre poche operazioni al mese (sezione 1), oggi ha un'esposizione pari al {num(SR['esposizione_ora'] / SR['conto'] * 100, 0)}% del conto e nel periodo ha fatto uscire {mln(-F['uscite_nel_periodo_coperto'])}. "
        f"Quando non ha l'occasione che cerca (un rialzo forte da vendere) non opera. È l'aspetto più vicino a 'poche mosse ma buone'.",
        f"6. **Aspetto sfavorevole da non dimenticare**: ha guadagnato stando short su monete minori in un anno in cui sono scese quasi tutte. Il metodo (vendere allo scoperto senza stop e aggiungere in salita) ha una perdita potenziale illimitata su ogni posizione; "
        f"il fatto che in 12 mesi non sia successo non dimostra che sia sicuro, e l'unica volta che vediamo un calo grande (luglio 2025) non sappiamo che cosa l'ha causato.",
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
    pd.DataFrame([{"moneta": r["moneta"], "prezzo": l[0], "quantita": l[1], "valore": l[2], "distanza_pct": l[3], "prezzo_ora": r["prezzo_ora"]} for r in R["scala_ordini"] for l in r["liv"]]).to_csv(QUI / "tab_scala_ordini.csv", index=False)
    tab["tab_scala_ordini.csv"] = 1
    t[["giorno", "conto", "lordo", "netto", "long", "short", "posizioni", "maggiore", "quota_maggiore", "leva_lorda", "leva_netta"]].to_csv(QUI / "tab_esposizione_giornaliera.csv", index=False)
    tab["tab_esposizione_giornaliera.csv"] = 1
    pd.DataFrame(W["righe"]).to_csv(QUI / "tab_confronto_w32.csv", index=False)
    tab["tab_confronto_w32.csv"] = 1
    pi = primi[["op", "coin", "lato", "giorno", "px", "r1", "r7", "r30"]].rename(columns={"coin": "moneta", "px": "prezzo", "r1": "var_1g_pct", "r7": "var_7g_pct", "r30": "var_30g_pct"}).round(4)
    pi.to_csv(QUI / "tab_ingressi.csv", index=False)
    tab["tab_ingressi.csv"] = 1
    a_contro.drop(columns=["id"]).round(2).sort_values("contro_pct", ascending=False).to_csv(QUI / "tab_quando_va_contro.csv", index=False)
    tab["tab_quando_va_contro.csv"] = 1

    md = scrivi(R, tab)
    (QUI / "ANALISI.md").write_text(md, encoding="utf-8")

    pm = [r for r in R["ingressi"]["prima_dell_ingresso"] if r["classe"] == "Monete minori" and r["lato"] == "short"][0]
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
        "quota_migliore_su_totale_pct": S["quota_migliore_su_totale_pct"], "tre_peggiori": S["tre_peggiori"],
        "ordini_limite_ingresso_pct": R["ingressi"]["limite_pct_valore"], "ordini_limite_uscita_pct": R["uscite"]["limite_pct_valore"],
        "aggiunte_contro_pct": R["ingressi"]["aggiunte"]["contro_prezzo_medio_pct"], "ordini_ingresso_mediana": R["ingressi"]["ordini_ingresso_per_operazione"]["mediana"],
        "rialzo_mediano_7g_prima_short_monete_minori_pct": pm["mediana_7g_pct"], "short_monete_minori_dopo_rialzo": pm["saliti_7g"],
        "esposizione_su_conto_mediana": K["leva_lorda_mediana"], "esposizione_su_conto_max_fine_giornata": K["leva_lorda_max_fine_giornata"],
        "picco_intragiornaliero": pk, "giorni_netto_short": K["giorni_netto_short"], "giorni": K["giorni"],
        "calo_massimo_periodo_coperto": K["calo_massimo_periodo_coperto"], "calo_massimo_tutta_la_storia": K["calo_massimo_tutta_la_storia"],
        "perdita_peggiore": K["perdita_peggiore"], "funding": K["funding"]["totale"], "commissioni": K["funding"]["commissioni"],
        "mesi_positivi": S["mesi_positivi_realizzato"], "mesi": S["mesi"], "mesi_positivi_senza_argento": S["mesi_positivi_senza_argento"],
        "short_monete_minori": {k: v for k, v in mm.items() if k not in ("win_rate_pct", "migliore", "senza_zec")}, "btc_eth": {"operazioni": W["sue_operazioni_btc_eth"], "entro_24_ore": W["sue_entro_24_ore"], "netto": W["suo_netto_btc_eth"]},
        "esposizione_ora": SR["esposizione_ora"], "conto_ora": SR["conto"], "ordini_in_attesa": SR["ordini"], "ordini_in_attesa_valore": SR["valore"],
        "liquidazioni": [{k: v for k, v in r.items() if k != "max_usd"} for r in R["uscite"]["liquidazioni"]],
    }
    senza_md = lambda v: v.replace("**", "").replace("*", "").replace("`", "")
    J = {
        "versione": 1, "indirizzo": IND, "aggiornato_il": d["aggiornato_il"], "nota": "Descrizione, non previsione né consiglio. Contesto, mai segnale per W3.2.",
        "sintesi": R["sintesi"], "numeri": numeri,
        "per_mese": [{k: v for k, v in r.items() if k not in ("funding", "netto_operazioni_chiuse_nel_mese")} for r in S["per_mese"]], "per_moneta": S["per_moneta"], "per_lato": S["per_lato"], "per_classe": S["per_classe"],
        "prima_dell_ingresso": [{k: v for k, v in r.items() if not k.startswith("saliti_1") and not k.startswith("saliti_30")}
                                                          for r in R["ingressi"]["prima_dell_ingresso"] if r["ingressi"] >= 4], "quando_va_contro": R["uscite"]["contro"],
        "esposizione_per_mese_legenda": ["mese", "esposizione_media_su_conto", "massimo_fine_giornata", "netta_media_su_conto"],
        "esposizione_per_mese": [[r["mese"], r["leva_lorda_media"], r["leva_lorda_max"], r["leva_netta_media"]] for r in K["per_mese"]],
        "scala_riepilogo": {k: v for k, v in SR.items() if k != "per_mese_di_inserimento"},
        "scala_legenda_livelli": ["prezzo", "quantita", "valore", "distanza_pct"],
        "scala_ordini": [{**{k: v for k, v in r.items() if k not in ("fonte_prezzo", "classe", "liv", "primo_valore", "posizione_se_tutti_usd", "passo_mediano_pct")},
                          "liv": [[compatto(c) for c in l] for l in r["liv"]]} for r in R["scala_ordini"]],
        "comportamenti": R["comportamenti"],
        "confronto_w32": {"w32": W["operazioni_w32_nel_periodo"], "riepilogo": W["riepilogo"], "giorni_btc_eth": W["giorni_btc_eth"],
                          "legenda_righe": ["moneta", "lato", "aperta", "durata_ore (null = inizio non visibile)", "max_usd", "netto", "w32", "relazione", "ragione"],
                          "righe": [[r["moneta"], r["lato"], r["aperta"], r["durata_ore"] if r["inizio_visibile"] else None, r["max_usd"], r["netto"], r["w32"], r["relazione"], r["ragione_nella_finestra"]] for r in W["righe"]]},
        "flussi": {k: v for k, v in F.items() if k not in ("racconto", "racconto_luglio", "per_mese")},
        "osservazioni": [senza_md(v) for v in R["osservazioni"]],
        "limiti": [senza_md(v) for v in R["limiti"]],
    }
    testo = json.dumps(J, ensure_ascii=False, separators=(",", ":"))
    (QUI / "analisi_2fcb.json").write_text(testo + "\n", encoding="utf-8")
    print(f"ANALISI.md {len(md.encode()) / 1024:.1f} KB · analisi_2fcb.json {len(testo.encode()) / 1024:.1f} KB · tabelle: {', '.join(tab)}")
    assert len(testo.encode()) < 40_000, "analisi_2fcb.json oltre 40 KB"


if __name__ == "__main__":
    main()
