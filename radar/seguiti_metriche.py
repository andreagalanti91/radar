"""Metriche di lettura dei wallet seguiti (per decidere se copiare un wallet): funzioni pure, senza rete.

Le chiama radar/seguiti.py (componi e aggiorna) sui dati già raccolti:
  rendimento(conto, dal)            rendimento ponderato nel tempo (TWR) dalla serie del conto, calo massimo, mesi, indice
  qualita(chiuse, aperte, ...)      vinte, perdenti tenute aperte, aggiunte in perdita, profit factor, concentrazione, durata
  scenario_ordini(...)              dove porterebbero la posizione gli ordini aperti (giro di lato, leva risultante)
  w32(...)                          lato del wallet su BTC/ETH rispetto a W3.2, oggi e negli ultimi 180 giorni
  confronto(docs, btc)              tabella dei wallet e correlazione dei rendimenti settimanali (data/seguiti/confronto.json)

Il caricamento dei dati di W3.2 (state.json e storico di radar.weekly.simulate) è in carica_contesto(): non alza mai eccezioni,
senza dati ritorna None nelle parti mancanti.
"""
from __future__ import annotations

import csv
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

MINIMO_VALORE = 1000.0     # $: sotto questo valore del conto il rendimento del tratto non si calcola (conto quasi vuoto)
MIN_GIORNI_ANNUO = 90      # sotto questa durata il rendimento annualizzato non si dà (esploderebbe su pochi giorni)
SOGLIA_AGGIUNTA = 0.01     # aggiunta "in perdita" se il prezzo è peggiore del medio di almeno l'1% (esclude le scale d'ingresso)
GIORNI_STORICO = 180
MIN_SETTIMANE_CORR = 4


# ------------------------------------------------------------------ utilità
def _r(x, d: int = 4):
    return None if x is None else round(float(x), d)


def _sig(x, n: int = 8):
    if x is None:
        return None
    x = float(x)
    return 0.0 if x == 0 else float(f"{x:.{n}g}")


def _giorno(s: str) -> date:
    return date.fromisoformat(str(s)[:10])


def _ms(iso: str | None) -> int | None:
    if not iso:
        return None
    return int(datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp() * 1000)


def _mediana(v: list[float]):
    v = sorted(v)
    if not v:
        return None
    m = len(v) // 2
    return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2


def _vere(ops: list[dict]) -> list[dict]:
    return [o for o in ops or [] if not o.get("polvere")]


# ------------------------------------------------------------------ 1. rendimento ponderato nel tempo
def rendimenti_puntuali(conto: list[list], dal: str | None = None, minimo: float = MINIMO_VALORE) -> tuple[list[tuple[str, float | None]], int]:
    """Serie del conto [giorno, valore_totale, risultato_totale, ...] → [(giorno, r)], r del tratto dal punto prima (Modified
    Dietz): r = Δrisultato / (valore prima + ½ flussi), flussi = Δvalore − Δrisultato (depositi, prelievi, trasferimenti).
    Senza flussi è Δrisultato / valore prima. Il mezzo flusso serve nei tratti radi: 300 k$ depositati in un conto da 2 k$ a
    metà settimana non fanno sembrare +88% un guadagno di 1,8 k$. I punti con valore sotto `minimo` si scartano (conto vuoto o
    dato anomalo, es. 915 $ in un giorno di passaggio al conto unificato): il tratto si misura a cavallo. r = None per il primo
    punto e per i tratti con denominatore sotto `minimo`. Ritorna anche quanti punti sono stati scartati."""
    tutte = [r for r in conto or [] if len(r) > 2 and r[1] is not None and r[2] is not None and (dal is None or r[0] >= dal)]
    righe = [r for r in tutte if float(r[1]) >= minimo]
    out, prec = [], None
    for r in righe:
        if prec is None:
            out.append((r[0], None))
        else:
            v0, dp = float(prec[1]), float(r[2]) - float(prec[2])
            den = v0 + 0.5 * ((float(r[1]) - v0) - dp)
            out.append((r[0], dp / den if den >= minimo else None))
        prec = r
    return out, len(tutte) - len(righe)


def _nota_campionamento(giorni: list[str]) -> tuple[str, str | None]:
    lunghi = [(a, b) for a, b in zip(giorni, giorni[1:]) if (_giorno(b) - _giorno(a)).days > 1]
    if not lunghi:
        return ("Rendimento ponderato nel tempo (Modified Dietz fra un punto e l'altro, flussi a metà tratto). Un punto al giorno "
                "(ultimo valore del giorno UTC): i cali dentro la giornata non si vedono."), giorni[0] if giorni else None
    dal_g = lunghi[-1][1]
    passo = max((_giorno(b) - _giorno(a)).days for a, b in lunghi)
    return (f"Rendimento ponderato nel tempo (Modified Dietz fra un punto e l'altro, flussi a metà tratto). Punti radi fino al {dal_g} (fino a {passo} giorni fra uno e l'altro: storia del conto dell'API), poi uno al giorno. "
            "Rendimento e calo massimo sono misurati fra un punto e l'altro: i cali dentro un intervallo non si vedono, quindi "
            "`dd_max` è una stima per difetto nel tratto rado."), dal_g


def rendimento(conto: list[list], dal: str | None = None, minimo: float = MINIMO_VALORE) -> dict | None:
    """TWR della serie del conto (dal giorno `dal` compreso, se dato). None se ci sono meno di due punti utili.
    twr, annuo, dd_max: frazioni (0,5 = +50%; dd negativo). indice: base 100 al primo punto. mesi: rendimento per mese di
    calendario (tratti assegnati al mese del giorno d'arrivo)."""
    pts, saltati = rendimenti_puntuali(conto, dal, minimo)
    if len(pts) < 2:
        return None
    cum, picco, g_picco = 1.0, 1.0, pts[0][0]
    dd, dd_dal, dd_al = 0.0, None, None
    indice, mesi = [[pts[0][0], 100.0]], {}
    for g, r in pts[1:]:
        if r is not None:
            cum *= 1 + r
            mesi[g[:7]] = mesi.get(g[:7], 1.0) * (1 + r)
        indice.append([g, round(100 * cum, 2)])
        if cum > picco:
            picco, g_picco = cum, g
        elif cum / picco - 1 < dd:
            dd, dd_dal, dd_al = cum / picco - 1, g_picco, g
    giorni = (_giorno(pts[-1][0]) - _giorno(pts[0][0])).days
    annuo = (cum ** (365.0 / giorni) - 1) if giorni >= MIN_GIORNI_ANNUO and cum > 0 else None
    nota, _ = _nota_campionamento([p[0] for p in pts])
    if saltati:
        nota += f" Punti scartati: {saltati} (valore del conto sotto {minimo:.0f} $, il tratto si misura a cavallo)."
    if annuo is None:
        nota += f" `annuo` solo da {MIN_GIORNI_ANNUO} giorni in su."
    return {"twr": _r(cum - 1), "annuo": _r(annuo), "dd_max": _r(dd), "dd_dal": dd_dal, "dd_al": dd_al,
            "mesi": [[m, _r(v - 1)] for m, v in sorted(mesi.items())], "indice": indice,
            "dal": pts[0][0], "al": pts[-1][0], "giorni": giorni, "n_punti": len(pts), "nota": nota}


def rendimento_con_seguito(conto: list[list], aggiunto: str | None) -> dict | None:
    """rendimento() su tutta la serie più `dal_seguito`: lo stesso calcolo solo dal giorno in cui il wallet è entrato
    nell'elenco (l'unico tratto non viziato dalla scelta dei sopravvissuti: il wallet è stato scelto guardando il passato)."""
    out = rendimento(conto)
    if out is None:
        return None
    ds = rendimento(conto, aggiunto) if aggiunto else None
    if ds:
        ds = {k: ds[k] for k in ("twr", "annuo", "dd_max", "dd_dal", "dd_al", "dal", "al", "giorni", "n_punti")}
    out["dal_seguito"] = ds
    return out


# ------------------------------------------------------------------ 2. qualità delle operazioni
def aggiunte_sotto_media(eventi: list[list], lato: str, soglia: float = SOGLIA_AGGIUNTA) -> int:
    """Quante aggiunte ('+') sono avvenute a un prezzo peggiore del prezzo medio di carico di almeno `soglia` (long: sotto il
    medio; short: sopra), cioè con la posizione in perdita in quel momento. Eventi [secondi, tipo, quantità, prezzo]; le
    riduzioni tolgono quantità senza cambiare il medio."""
    q, medio, n = 0.0, None, 0
    s = 1 if lato == "long" else -1
    for ev in eventi or []:
        _, tipo, qq, px = ev[0], ev[1], float(ev[2] or 0), float(ev[3] or 0)
        if tipo in ("a", "+"):
            if tipo == "+" and medio and s * (px / medio - 1) <= -soglia:
                n += 1
            medio = (medio * q + px * qq) / (q + qq) if (medio and q + qq > 0) else px
            q += qq
        elif tipo in ("-", "c"):
            q = max(0.0, q - qq)
    return n


def qualita(chiuse: list[dict], aperte: list[dict], ora_ms: int, volumi: dict[str, float] | None = None) -> dict:
    """Numeri sulla qualità delle operazioni (le operazioni-polvere sono escluse). `volumi` = volume in $ per moneta."""
    ch, ap = _vere(chiuse), _vere(aperte)
    nette = [float(o.get("netto") or 0.0) for o in ch]
    vinte = sum(1 for x in nette if x > 0)
    perdenti = []
    for o in ap:
        nr = o.get("non_realizzato")
        tot = o.get("netto_con_aperto", nr)
        if nr is None or tot is None or tot >= 0:
            continue
        t0 = _ms(o.get("aperta_il"))
        perdenti.append({"moneta": o["moneta"], "lato": o["lato"], "non_realizzato": round(float(nr), 2),
                         "netto_con_aperto": round(float(tot), 2),
                         "pct": round(100 * float(nr) / o["max_usd"], 2) if o.get("max_usd") else None,
                         "giorni": round((ora_ms - t0) / 86_400_000, 1) if t0 else None})
    perdenti.sort(key=lambda p: p["non_realizzato"])
    lordo_v, lordo_p = sum(x for x in nette if x > 0), -sum(x for x in nette if x < 0)
    tot = sum(nette)
    valutabili = [o for o in ch if o.get("inizio_visibile")]
    con_agg = [o for o in valutabili if aggiunte_sotto_media(o.get("eventi"), o["lato"]) > 0]
    ap_agg = [o["moneta"] for o in ap if o.get("inizio_visibile") and aggiunte_sotto_media(o.get("eventi"), o["lato"]) > 0]
    vol_tot = sum((volumi or {}).values())
    return {
        "n_chiuse": len(ch),
        "vinte_chiuse": _r(vinte / len(ch)) if ch else None,
        "perdenti_aperte": perdenti,
        "non_realizzato_perdenti": round(sum(p["non_realizzato"] for p in perdenti), 2),
        "vinte_corretta": _r(vinte / (len(ch) + len(perdenti))) if (ch or perdenti) else None,
        "aggiunte_in_perdita": {
            "chiuse_con_aggiunte": len(con_agg), "su": len(valutabili),
            "quota": _r(len(con_agg) / len(valutabili)) if valutabili else None,
            "di_cui_chiuse_in_utile": sum(1 for o in con_agg if (o.get("netto") or 0) > 0),
            "aperte_con_aggiunte": sorted(set(ap_agg)),
            "nota": (f"Operazioni con almeno un'aggiunta a un prezzo peggiore del medio di carico di almeno {SOGLIA_AGGIUNTA:.0%} "
                     "(posizione in perdita in quel momento). Approssimato: si usano gli eventi compatti (esecuzioni dello stesso "
                     "ordine unite, oltre 24 eventi quelli vicini fusi); escluse le operazioni con inizio non visibile.")},
        "profit_factor": round(lordo_v / lordo_p, 2) if lordo_p > 0 else None,
        "quota_3_migliori": _r(sum(sorted(nette, reverse=True)[:3]) / tot) if tot > 0 else None,
        "durata_mediana_ore": _r(_mediana([o["durata_ore"] for o in ch if o.get("durata_ore") is not None]), 1),
        "quota_volume": ({k: _r((volumi or {}).get(k, 0.0) / vol_tot) for k in ("BTC", "ETH")} if vol_tot > 0 else None),
    }


# ------------------------------------------------------------------ 3. scenario degli ordini aperti
def _applica(cur: float, o: dict) -> float:
    """Stesse regole di seguiti.azioni_ordini: un ordine `riduce_solo` (o su tutta la posizione) al massimo chiude."""
    q = float(o.get("quantita") or 0)
    segno = 1 if o["lato"] == "compra" else -1
    if o.get("riduce_solo") or o.get("su_tutta_la_posizione"):
        riducibile = abs(cur) if cur * segno < 0 else 0.0
        q = riducibile if (o.get("su_tutta_la_posizione") or not q) else min(q, riducibile)
    return cur + segno * q


def _lato(x: float) -> int:
    return 0 if abs(x) <= 1e-12 else (1 if x > 0 else -1)


def scenario_ordini(ordini: list[dict], posizioni: list[dict], prezzi: dict[str, float], base: float | None) -> dict:
    """Per ogni moneta con ordini: posizione ora e posizione se il prezzo esegue tutti gli ordini da una parte, livello per
    livello dal prezzo attuale verso l'esterno (`se_scende`: ordini sotto il prezzo, `se_sale`: ordini sopra; le due parti si
    leggono ognuna dalla posizione di ora). `posizione_se_tutti` = il percorso che porta alla posizione più grande in $.
    Totale: esposizione con ogni moneta al suo percorso più grande (caso peggiore, tutte insieme) e leva su `base`."""
    pos = {p["moneta"]: float(p.get("monete") or 0) for p in posizioni or []}
    valore_pos = {p["moneta"]: abs(float(p.get("valore") or 0)) for p in posizioni or []}
    per: dict[str, list[dict]] = {}
    for o in ordini or []:
        per.setdefault(o["moneta"], []).append(o)
    monete, espo_tutti, senza_prezzo = {}, 0.0, 0
    for c in sorted(per):
        px = prezzi.get(c) or next((o.get("prezzo_ora") for o in per[c] if o.get("prezzo_ora")), None)
        ora = pos.get(c, 0.0)
        out = {"prezzo_ora": px, "posizione_ora": {"monete": _sig(ora), "usd": round(ora * px, 2) if px else None}}
        percorsi = {}
        for nome, verso in (("se_scende", -1), ("se_sale", 1)):
            lista = [o for o in per[c] if o.get("distanza_pct") is not None and (o["distanza_pct"] < 0) == (verso < 0)]
            lista.sort(key=lambda o: abs(o["distanza_pct"]))
            cur, livelli = ora, []
            for o in lista:
                cur = _applica(cur, o)
                if livelli and livelli[-1][0] == o["prezzo"]:
                    livelli[-1][1] = _sig(cur)
                else:
                    livelli.append([o["prezzo"], _sig(cur)])
            if livelli:
                fine_px = livelli[-1][0]
                percorsi[nome] = {"livelli": livelli, "monete": _sig(cur), "usd": round(cur * fine_px, 2),
                                  "gira": _lato(ora) != 0 and _lato(cur) == -_lato(ora),
                                  "gira_a": next((lv[0] for lv in livelli if _lato(ora) != 0 and _lato(lv[1]) == -_lato(ora)), None)}
        senza_prezzo += sum(1 for o in per[c] if o.get("distanza_pct") is None)
        out.update(percorsi)
        if percorsi:
            nome, p = max(percorsi.items(), key=lambda kv: abs(kv[1]["usd"]))
            out["posizione_se_tutti"] = {"monete": p["monete"], "usd": p["usd"], "percorso": nome}
            out["gira"] = p["gira"]
            espo_tutti += max(abs(p["usd"]), abs(ora * px) if px else 0.0)
        else:
            espo_tutti += valore_pos.get(c, 0.0)
        monete[c] = out
    espo_tutti += sum(v for c, v in valore_pos.items() if c not in per)
    espo_ora = sum(valore_pos.values())
    return {"monete": monete,
            "esposizione_ora": round(espo_ora, 2), "esposizione_se_tutti": round(espo_tutti, 2),
            "leva_ora": _r(espo_ora / base, 3) if base else None, "leva_se_tutti": _r(espo_tutti / base, 3) if base else None,
            "ordini_senza_prezzo": senza_prezzo,
            "nota": ("Ogni percorso esegue in ordine di distanza tutti gli ordini da una parte del prezzo (sotto = se il prezzo scende, "
                     "sopra = se sale), con le regole di azioni_ordini (riduce_solo al massimo chiude). Il prezzo non può toccare le due "
                     "parti insieme: `posizione_se_tutti` è il percorso con la posizione più grande in $, valutata al prezzo dell'ultimo "
                     "livello. `esposizione_se_tutti` somma, moneta per moneta, quel percorso (o la posizione di ora se più grande) e le "
                     "posizioni senza ordini: caso peggiore con tutti i percorsi eseguiti insieme; `leva_se_tutti` è sulla stessa base "
                     "di `conto.leva_effettiva`.")}


# ------------------------------------------------------------------ 4. confronto con W3.2
def lato_wallet(posizioni: list[dict], moneta: str) -> str:
    for p in posizioni or []:
        if p.get("moneta") == moneta and float(p.get("monete") or 0) != 0:
            return "long" if float(p["monete"]) > 0 else "short"
    return "flat"


def lato_w32(st: dict | None) -> str | None:
    """Lato di W3.2 da data/state.json ("weekly" / "weekly_eth"): in posizione con status 'aperto' o 'uscita' (uscita decisa,
    da eseguire), flat con 'nessuno' o 'segnale' (ingresso non ancora eseguito). None se lo stato manca."""
    if not isinstance(st, dict) or not st:
        return None
    if st.get("status") in ("aperto", "uscita") and st.get("side") in ("long", "short"):
        return st["side"]
    return "flat"


def etichetta(wallet: str, w: str | None) -> str | None:
    if w is None:
        return None
    if w == "flat":
        return "W3.2 flat"
    if wallet == "flat":
        return "wallet flat"
    return "stesso lato" if wallet == w else "lato opposto"


def storico_lati(ops: list[dict], moneta: str, intervalli: list[list], ultimo_dati: str, oggi: str, copertura_dal: str | None,
                 giorni: int = GIORNI_STORICO) -> dict | None:
    """Giorni concordi/discordi/neutri fra il lato del wallet e quello di W3.2 a fine giornata (UTC) negli ultimi `giorni`.
    ops: operazioni del documento (aperta_il, chiusa_il, lato, moneta; polvere esclusa). intervalli: [[ingresso, uscita|None,
    lato]] di W3.2 (in posizione dal giorno d'ingresso compreso al giorno d'uscita escluso). Si contano solo i giorni coperti
    dalle esecuzioni del wallet e dai dati di W3.2."""
    fine = min(_giorno(oggi), _giorno(ultimo_dati))
    inizio = fine - timedelta(days=giorni - 1)
    if copertura_dal:
        inizio = max(inizio, _giorno(copertura_dal))
    if fine < inizio:
        return None
    tratti = []
    for o in _vere(ops):
        if o.get("moneta") != moneta or not o.get("aperta_il"):
            continue
        tratti.append((_ms(o["aperta_il"]), _ms(o.get("chiusa_il")), o["lato"]))
    conc = disc = neutri = 0
    d = inizio
    while d <= fine:
        t = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000) + 86_400_000 - 1
        lw = next((lt for a, b, lt in tratti if a <= t and (b is None or b > t)), "flat")
        ds = d.isoformat()
        l3 = next((lt for a, b, lt in intervalli if a <= ds and (b is None or ds < b)), "flat")
        if lw == "flat" or l3 == "flat":
            neutri += 1
        elif lw == l3:
            conc += 1
        else:
            disc += 1
        d += timedelta(days=1)
    return {"dal": inizio.isoformat(), "al": fine.isoformat(), "giorni": conc + disc + neutri, "concordi": conc, "discordi": disc,
            "neutri": neutri, "quota_concordi": _r(conc / (conc + disc)) if conc + disc else None}


def w32(posizioni: list[dict], ops: list[dict], contesto: dict | None, oggi: str, copertura_dal: str | None) -> dict:
    """Per BTC ed ETH: lato del wallet ora, lato di W3.2 (data/state.json), etichetta e storico degli ultimi 180 giorni."""
    contesto = contesto or {}
    out = {}
    for c in ("BTC", "ETH"):
        lw = lato_wallet(posizioni, c)
        l3 = (contesto.get("lati") or {}).get(c)
        s = (contesto.get("storico") or {}).get(c)
        out[c] = {"wallet": lw, "w32": l3, "etichetta": etichetta(lw, l3),
                  "storico": storico_lati(ops, c, s["intervalli"], s["ultimo_giorno"], oggi, copertura_dal) if s else None}
    return out


def intervalli_w32(r: dict) -> list[list]:
    """Risultato di radar.weekly.simulate → [[ingresso, uscita|None, lato]]."""
    out = [[t["entry"], t["exit"], t["side"]] for t in r.get("trades") or []]
    if r.get("open"):
        out.append([r["open"]["entry"], None, r["open"]["side"]])
    return out


def carica_contesto(dati: Path, log=print) -> dict:
    """Lati di W3.2 oggi (dati/state.json) e storico delle posizioni di W3.2 (radar.weekly.simulate sui csv di `dati`, come
    radar/cli.py: spot/perp/funding/metrics/fng per BTC, eth_* per ETH) e chiusure settimanali di BTC per il confronto.
    Non alza mai eccezioni: le parti mancanti sono None."""
    out = {"lati": None, "storico": {"BTC": None, "ETH": None}, "btc_chiusure": None}
    try:
        st = json.loads((dati / "state.json").read_text(encoding="utf-8"))
        out["lati"] = {"BTC": lato_w32(st.get("weekly")), "ETH": lato_w32(st.get("weekly_eth"))}
    except (OSError, ValueError, AttributeError):
        pass
    for asset, pref in (("BTC", ""), ("ETH", "eth_")):
        nomi = [f"{pref}{n}" for n in ("spot", "perp", "funding", "metrics")] + ["fng"]
        if not all((dati / f"{n}.csv").exists() for n in nomi):
            continue
        try:
            import pandas as pd
            from .features import build_features
            from . import weekly
            d = {n[len(pref):] if n != "fng" else n: pd.read_csv(dati / f"{n}.csv", index_col=0, parse_dates=True) for n in nomi}
            f = build_features(d)
            r = weekly.simulate(f)
            f = f[f["close"].notna()]
            out["storico"][asset] = {"intervalli": intervalli_w32(r), "ultimo_giorno": str(f.index[-1].date())}
        except Exception as e:  # noqa: BLE001 - qualunque problema dei dati: storico assente, il giro continua
            log(f"metriche: storico W3.2 {asset} non calcolato ({type(e).__name__}: {e})")
    try:
        with open(dati / "spot.csv", encoding="utf-8", newline="") as fh:
            out["btc_chiusure"] = [(r["date"][:10], float(r["close"])) for r in csv.DictReader(fh) if r.get("close")]
    except (OSError, ValueError, KeyError):
        pass
    return out


# ------------------------------------------------------------------ 5. confronto fra wallet
def _settimana(g: str) -> str:
    y, w, _ = _giorno(g).isocalendar()
    return f"{y}-W{w:02d}"


def settimanali_conto(conto: list[list]) -> dict[str, float]:
    """Rendimenti per settimana ISO (lun-dom) composti dai tratti della serie del conto (tratto assegnato alla settimana del
    giorno d'arrivo: nel tratto rado un tratto di 7 giorni può stare a cavallo di due settimane)."""
    pts, _ = rendimenti_puntuali(conto)
    acc: dict[str, float] = {}
    for g, r in pts:
        if r is not None:
            acc[_settimana(g)] = acc.get(_settimana(g), 1.0) * (1 + r)
    return {k: v - 1 for k, v in acc.items()}


def settimanali_prezzo(chiusure: list[tuple[str, float]]) -> dict[str, float]:
    ultimo: dict[str, float] = {}
    for g, c in sorted(chiusure or []):
        ultimo[_settimana(g)] = c
    ks = sorted(ultimo)
    return {b: ultimo[b] / ultimo[a] - 1 for a, b in zip(ks, ks[1:]) if ultimo[a]}


def correlazione(a: dict[str, float], b: dict[str, float]) -> tuple[float | None, int]:
    k = sorted(set(a) & set(b))
    n = len(k)
    if n < MIN_SETTIMANE_CORR:
        return None, n
    x, y = [a[i] for i in k], [b[i] for i in k]
    mx, my = sum(x) / n, sum(y) / n
    sxy = sum((p - mx) * (q - my) for p, q in zip(x, y))
    sx, sy = math.sqrt(sum((p - mx) ** 2 for p in x)), math.sqrt(sum((q - my) ** 2 for q in y))
    return (round(sxy / (sx * sy), 3) if sx > 0 and sy > 0 else None), n


def confronto(docs: list[dict], btc_chiusure: list[tuple[str, float]] | None, ora_iso: str | None) -> dict:
    """Tabella delle metriche principali dei wallet e correlazione dei rendimenti settimanali (fra wallet e con BTC)."""
    righe, serie, nomi = [], [], []
    for d in docs:
        rend, q = d.get("rendimento") or {}, d.get("qualita") or {}
        sc, c = d.get("scenario_ordini") or {}, d.get("conto") or {}
        ds = rend.get("dal_seguito") or {}
        nome = d.get("nome") or d.get("indirizzo", "")[:10]
        righe.append({"indirizzo": d.get("indirizzo"), "nome": nome, "aggiornato_il": d.get("aggiornato_il"),
                      "twr": rend.get("twr"), "annuo": rend.get("annuo"), "dd_max": rend.get("dd_max"), "dal": rend.get("dal"),
                      "dal_seguito": {"twr": ds.get("twr"), "dd_max": ds.get("dd_max"), "dal": ds.get("dal")} if ds else None,
                      "vinte_chiuse": q.get("vinte_chiuse"), "vinte_corretta": q.get("vinte_corretta"),
                      "profit_factor": q.get("profit_factor"), "durata_mediana_ore": q.get("durata_mediana_ore"),
                      "quota_volume": q.get("quota_volume"), "leva_effettiva": c.get("leva_effettiva"),
                      "esposizione_se_tutti": sc.get("esposizione_se_tutti"), "leva_se_tutti": sc.get("leva_se_tutti"),
                      "w32": {k: (v or {}).get("etichetta") for k, v in (d.get("w32") or {}).items()} or None})
        nomi.append(nome)
        serie.append(settimanali_conto((d.get("serie") or {}).get("conto") or []))
    btc = settimanali_prezzo(btc_chiusure) if btc_chiusure else None
    if btc:
        nomi.append("BTC")
        serie.append(btc)
    mat = [[None] * len(serie) for _ in serie]
    nset = [[0] * len(serie) for _ in serie]
    for i in range(len(serie)):
        for j in range(i, len(serie)):
            r, n = correlazione(serie[i], serie[j])
            mat[i][j] = mat[j][i] = (1.0 if i == j and r is not None else r)
            nset[i][j] = nset[j][i] = n
    return {"aggiornato_il": ora_iso, "wallet": righe,
            "correlazione": {"etichette": nomi, "matrice": mat, "n_settimane": nset,
                             "nota": ("Correlazione di Pearson dei rendimenti per settimana ISO (lun-dom): wallet dalla serie del conto "
                                      "(rendimento ponderato nel tempo), BTC dalla chiusura spot di domenica. Nel tratto in cui la storia "
                                      f"del conto è rada un tratto può stare a cavallo di due settimane. Meno di {MIN_SETTIMANE_CORR} "
                                      "settimane in comune: null.")}}
