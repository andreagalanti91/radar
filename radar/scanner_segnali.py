"""Registro dei segnali dello scanner, solo in percentuale (richiesta dell'utente del 14/12/2026: «Toglierei tutti i capitali, andrei
solo a %. Fai un registro con tutti i segnali che mi hai dato, così vediamo la % settimanale/mensile/annuale di profitto o
perdita»). Solo informativo: nessun ordine, nessun capitale, nessun effetto sulle regole dello scanner né su W3.2.

File: data/scanner_segnali.json (giro).

Dal vivo (chiave "vivo"):
- istantanee: una per settimana dello scanner pubblicato (domenica UTC dal 29/11/2026, INIZIO_VIVO), con i soli campi che servono
  (istantanea). Si aggiunge la settimana nuova e si sostituisce quella della stessa settimana se il risultato è cambiato
  (provvisorio -> definitivo, apertura del lunedì arrivata). Le settimane fino al 13/12/2026 vengono dalla storia git di
  data/scanner.json (ramo dei dati): per ogni settimana l'ultima versione pubblicata;
- operazioni (registro_vivo, ricostruite ogni volta dalle istantanee): ogni ingresso dato dallo scanner (evento «ingresso»,
  ingresso all'apertura del lunedì, prezzo px_in della riga; se non ancora noto la chiusura della domenica, «stimato», corretto la
  settimana dopo) più le posizioni già aperte alla prima settimana («già aperta al primo scanner», prezzo d'ingresso originale).
  Uscita quando la moneta non è più nello stesso verso con lo stesso ingresso: prezzo del motore (px_out, uscita in settimana
  sullo stop) oppure la chiusura della domenica della decisione (uscita all'apertura del lunedì: «stimato»). Moneta senza dati:
  resta aperta, prezzo fermo;
- rendimento del paniere a pesi uguali (paniere): stessa quota su ogni posizione aperta.
  (b) chiuse più aperte: rendimento della settimana (domenica -> domenica) = media dei rendimenti delle posizioni tenute in quella
      settimana (dalla chiusura della domenica prima, o dal prezzo d'ingresso, alla chiusura della domenica, o al prezzo
      d'uscita), nel verso della posizione; settimane composte per mese, anno e dall'inizio; settimana senza posizioni = 0;
  (a) solo chiuse (realizzato): media dei risultati delle operazioni chiuse nel periodo (stessa quota per operazione).
  Per le posizioni già aperte all'inizio conta solo il tratto dall'inizio (chiusura della prima domenica). Un'uscita del lunedì
  all'apertura conta nella settimana della domenica che l'ha decisa. Il mese e l'anno sono quelli della domenica che chiude la
  settimana. Confronto: BTC buy & hold sulle stesse settimane (chiusure della domenica). Senza commissioni, funding né leva.

Storico ricostruito (chiave "ricostruito"): le stesse regole (radar.weekly.simulate come radar.scanner.stato_moneta) sull'anno
prima del registro dal vivo (52 settimane fino al 29/11/2026), con i dati in cache dello scanner, sull'universo di oggi (bias di
sopravvivenza; lezione 123: scegliere gli asset con un buon passato non funziona). Calcolato a posteriori, non segnali dati. Si
rigenera solo se manca o se cambia radar.scanner.REGOLE. Stesso metodo del paniere; DD sul paniere settimanale.
"""
from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

FILE = "scanner_segnali.json"
VERSIONE = 1
INIZIO_VIVO = "2026-11-29"      # prima settimana dello scanner pubblicata dal vivo (segnali eseguibili dal lunedì 30/11/2026)
SETTIMANE_RICOSTRUITE = 52
CAMPI = ("t", "lato", "ing", "sig", "px_in", "px_fonte", "ult", "trail", "evento", "da", "uscita", "px_out", "motivo")
NOTA_PRE = "già aperta al primo scanner"
NOTA_MANC = "dati mancanti"
FONTE_APERTURA = "apertura lunedì"   # come radar.scanner.FONTE_APERTURA
METODO = ("Paniere a pesi uguali: stessa quota su ogni posizione aperta. Rendimento della settimana (domenica → domenica) = media "
          "dei rendimenti delle posizioni tenute in quella settimana, nel verso della posizione; settimane composte per mese, anno "
          "e dall'inizio; settimana senza posizioni = 0%. «Solo chiuse» = media dei risultati delle operazioni chiuse nel periodo. "
          "Le posizioni già aperte all'inizio contano dalla chiusura della prima domenica. Il mese è quello della domenica che chiude "
          "la settimana. Prezzi di chiusura e d'uscita del modello, senza commissioni, funding né leva.")
AVVISO_RICOSTRUITO = ("Universo di oggi ({n} monete): le monete "
                      "uscite dalla top 200 nell'anno mancano (bias di sopravvivenza). Lezione 123: scegliere gli asset con un buon "
                      "passato non funziona.")


def _ok(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x == x and x not in (float("inf"), float("-inf"))


def _r(x, n=2):
    return round(float(x), n) + 0.0 if _ok(x) else None


def _sg(lato: str) -> int:
    return 1 if lato == "long" else -1


def _d(s) -> date:
    return date.fromisoformat(str(s)[:10])


def _giorno(s, delta: int) -> str:
    return str(_d(s) + timedelta(days=delta))


# ------------------------------------------------------------------ istantanee dal vivo
def istantanea(out: dict) -> dict | None:
    """Parte di un risultato dello scanner (data/scanner.json) che serve al registro: settimana, BTC, righe con i soli CAMPI."""
    if not out or not out.get("settimana") or not out.get("righe"):
        return None
    righe = []
    for r in out["righe"]:
        if not r.get("t"):
            continue
        x = {k: r[k] for k in CAMPI if r.get(k) is not None}
        x.setdefault("lato", None)
        righe.append(x)
    btc = next((r.get("ult") for r in out["righe"] if r.get("t") == "BTC"), None)
    return {"settimana": str(out["settimana"])[:10], "calcolato": out.get("calcolato"), "provvisorio": bool(out.get("provvisorio")),
            "btc": btc, "righe": righe}


def registra(doc: dict, out: dict | None) -> bool:
    """Aggiunge (o sostituisce, se cambiata) l'istantanea della settimana di `out`. Settimane prima di INIZIO_VIVO, risultati non
    aggiornati (dati.ritardo) o più vecchi dell'ultima registrata: nessun effetto. True se è cambiato qualcosa."""
    if not out or (out.get("dati") or {}).get("ritardo"):
        return False
    s = istantanea(out)
    if not s or s["settimana"] < INIZIO_VIVO:
        return False
    V = doc.setdefault("vivo", {}).setdefault("istantanee", [])
    fatte = [x["settimana"] for x in V]
    if fatte and s["settimana"] < max(fatte):
        return False
    if s["settimana"] in fatte:
        i = fatte.index(s["settimana"])
        if V[i] == s:
            return False
        V[i] = s
        return True
    V.append(s)
    V.sort(key=lambda x: x["settimana"])
    return True


def chiave(o: dict) -> str:
    return f'{o["t"]}|{o["lato"]}|{o["ing"]}'


def registro_vivo(ist: list[dict], motore: dict | None = None) -> list[dict]:
    """Operazioni dalle istantanee settimanali (in ordine). Ogni operazione: t, lato, ing, px_in, marks {domenica: chiusura},
    pre (già aperta alla prima settimana), usc/px_out/stimato/motivo se chiusa, ult/ult_sett se aperta. `motore` = {chiave:
    uscita del motore} (uscite_motore): sostituisce le uscite stimate."""
    S = sorted(ist, key=lambda x: x["settimana"])
    ops, aperte = [], {}
    for k, s in enumerate(S):
        dom, righe = s["settimana"], {r["t"]: r for r in s["righe"]}
        lun = _giorno(dom, 1)
        for t, o in list(aperte.items()):
            r = righe.get(t)
            if r is None or r.get("lato") is None:            # senza dati: resta aperta, prezzo fermo
                o["nota"] = NOTA_MANC
                continue
            o.pop("nota", None)
            if r["lato"] == o["lato"] and (r.get("ing") or (lun if r.get("evento") == "ingresso" else None)) == o["ing"]:
                if o.get("px_in_stimato") and _ok(r.get("px_in")):
                    o["px_in"] = r["px_in"]
                    o.pop("px_in_stimato")
                if _ok(r.get("ult")):
                    o["marks"][dom] = o["ult"] = r["ult"]
                    o["ult_sett"] = dom
                if _ok(r.get("trail")):
                    o["trail"] = r["trail"]
                continue
            stessa = r.get("evento") == "uscita" and r.get("da") == o["lato"] and r.get("ing") in (None, o["ing"])
            if o.get("px_in_stimato") and stessa and _ok(r.get("px_in")):
                o["px_in"] = r["px_in"]
                o.pop("px_in_stimato")
            px = r.get("ult") if _ok(r.get("ult")) else o.get("ult")
            tr, sg = o.get("trail"), _sg(o["lato"])
            if stessa and _ok(r.get("px_out")) and r.get("uscita"):
                o.update(usc=r["uscita"], px_out=r["px_out"], stimato=False, motivo=r.get("motivo"))
            elif not stessa and _ok(tr) and _ok(px) and (px - tr) * sg < 0:
                # uscita non riportata dallo scanner (la stessa domenica la moneta ha un segnale nuovo) e chiusura oltre lo stop
                # mobile della settimana prima: lo stop è scattato in settimana; prezzo stimato = livello dello stop, giorno ignoto
                o.update(usc=dom, px_out=tr, stimato=True, motivo="stop mobile (stimato)")
            else:
                o.update(usc=lun, px_out=px, stimato=True, motivo=r.get("motivo") if stessa and r.get("motivo") else
                         "verso opposto" if r["lato"] in ("long", "short") else "uscita non vista dallo scanner")
                if _ok(px):
                    o["marks"][dom] = px
            o.pop("ult", None)
            o.pop("ult_sett", None)
            del aperte[t]
        for r in s["righe"]:
            if r.get("lato") not in ("long", "short") or r["t"] in aperte:
                continue
            nuova = r.get("evento") == "ingresso"
            ing = lun if nuova else r.get("ing")
            if not ing or any(o["t"] == r["t"] and o["ing"] == ing for o in ops):
                continue
            o = {"t": r["t"], "lato": r["lato"], "ing": ing, "sig": r.get("sig"), "sett": dom, "marks": {}}
            if _ok(r.get("trail")):
                o["trail"] = r["trail"]
            if nuova:
                if _ok(r.get("px_in")) and r.get("px_fonte") == FONTE_APERTURA:
                    o["px_in"] = r["px_in"]
                else:   # apertura del lunedì non ancora nota: chiusura della domenica, corretta la settimana dopo
                    o["px_in"], o["px_in_stimato"] = r.get("ult"), True
            else:
                if not _ok(r.get("px_in")):
                    continue
                o["px_in"] = r["px_in"]
                o["marks"][dom] = o["ult"] = r.get("ult")
                o["ult_sett"] = dom
                if k == 0:
                    o["pre"] = True
                else:
                    o["nota"] = "comparsa a metà (dati tornati o ricalcolo)"
            ops.append(o)
            aperte[r["t"]] = o
    for o in ops:
        m = (motore or {}).get(chiave(o))
        if o.get("usc") and o.get("stimato") and m:
            o.update(usc=m["usc"], px_out=m["px_out"], motivo=m["motivo"], stimato=False)
    return ops


def uscite_motore(ops: list[dict], universo: list[dict], cache: Path, seed_dir: Path | None) -> dict:
    """Uscite stimate rifatte con il motore: stesse candele in cache dello scanner, radar.weekly.simulate come stato_moneta,
    operazione con lo stesso ingresso e verso; giorno, prezzo (radar.scanner._exit_px, slittamento incluso) e motivo. Solo le
    uscite già avvenute nei dati (un'uscita all'apertura del lunedì si trova quando l'archivio ha quel giorno)."""
    import numpy as np
    import pandas as pd

    from . import scanner as SC
    from . import weekly as W
    mon = {c["ticker"]: c for c in universo if c.get("perp")}
    da_fare = {}
    for o in ops:
        if o.get("usc") and o.get("stimato") and o["t"] in mon:
            da_fare.setdefault(o["t"], []).append(o)
    trovate = {}
    for t, oo in da_fare.items():
        try:
            c = mon[t]
            s = SC.cache_moneta(c, Path(cache), date.today() - timedelta(days=SC.WINDOW_DAYS), seed_dir)
            f = SC.feats(s["spot"], s["perp"], s["funding"])
            if f is None or not len(f):
                continue
            w = W.weekly_bars(f)
            ok = w[w["sma"].notna() & w["flow"].notna()]
            if ok.empty:
                continue
            with np.errstate(divide="ignore", invalid="ignore"):
                sim = W.simulate(f, start=str((ok.index[0] + pd.Timedelta(days=1)).date()))
            for o in oo:
                tr = next((x for x in sim["trades"] if x["entry"] == o["ing"] and x["side"] == o["lato"]), None)
                if tr and tr.get("exit"):
                    trovate[chiave(o)] = {"usc": tr["exit"], "px_out": SC._px(SC._exit_px(f, tr)),
                                          "motivo": SC.MOTIVO_BREVE.get(tr["reason"], tr["reason"])}
        except Exception as e:  # noqa: BLE001
            print(f"[radar] scanner: uscita di {t} dal motore non calcolata ({e!r})")
    return trovate


# ------------------------------------------------------------------ paniere a pesi uguali
def _fine_eff(o: dict) -> date | None:
    """Giorno in cui la posizione smette di contare nel paniere: l'uscita del lunedì all'apertura conta nella domenica che l'ha
    decisa (stesso prezzo d'uscita); un'uscita in settimana (stop) il suo giorno."""
    if not o.get("usc"):
        return None
    u = _d(o["usc"])
    return u - timedelta(days=1) if u.weekday() == 0 else u


def _mark(o: dict, d: str):
    """Ultimo prezzo noto della posizione alla domenica `d` (o prima); prezzo d'ingresso se non ce n'è."""
    m = [k for k in o.get("marks") or {} if k <= d and _ok(o["marks"][k])]
    return o["marks"][max(m)] if m else o.get("px_in")


def _base(o: dict, d0: str):
    """Prezzo da cui si conta il risultato nel paniere: chiusura della prima domenica per le posizioni già aperte."""
    return _mark(o, d0) if o["ing"] <= d0 else o.get("px_in")


def rend_op(o: dict, base=None, fine=None) -> float | None:
    """Risultato % nel verso della posizione da `base` (predefinito px_in) a `fine` (px_out, altrimenti l'ultimo prezzo)."""
    a = o.get("px_in") if base is None else base
    b = fine if fine is not None else o.get("px_out") if o.get("usc") else o.get("ult")
    if not (_ok(a) and _ok(b) and a > 0):
        return None
    return (b / a - 1) * _sg(o["lato"]) * 100


def _comp(xs: list[float]) -> float:
    v = 1.0
    for x in xs:
        v *= 1 + x / 100
    return (v - 1) * 100


def _dd(xs: list[float]) -> float:
    v = picco = 1.0
    dd = 0.0
    for x in xs:
        v *= 1 + x / 100
        picco = max(picco, v)
        dd = min(dd, v / picco - 1)
    return dd * 100


def paniere(ops: list[dict], domeniche: list[str], btc: dict) -> dict:
    """Rendimenti a pesi uguali per settimana, mese, anno e dall'inizio (vedi METODO). `domeniche` in ordine, `btc` = {domenica:
    chiusura di BTC}. Settimana k = (domeniche[k-1], domeniche[k]]."""
    D = sorted(domeniche)
    d0 = D[0] if D else None
    W = []
    for a, b in zip(D, D[1:]):
        da, db = _d(a), _d(b)
        rr, real = [], []
        for o in ops:
            if not _ok(o.get("px_in")) or o["ing"] > b:
                continue
            fe = _fine_eff(o)
            if fe is not None and fe <= da:
                continue
            ini = _mark(o, a) if o["ing"] <= a else o["px_in"]
            chiusa = fe is not None and fe <= db
            fin = o.get("px_out") if chiusa else _mark(o, b)
            x = rend_op(o, ini, fin)
            if x is None:
                continue
            rr.append(x)
            if chiusa:
                y = rend_op(o, _base(o, d0), o.get("px_out"))
                if y is not None:
                    real.append(y)
        bt = (btc[b] / btc[a] - 1) * 100 if _ok(btc.get(a)) and _ok(btc.get(b)) and btc[a] > 0 else None
        W.append({"s": b, "b": sum(rr) / len(rr) if rr else 0.0, "n": len(rr), "real": real, "btc": bt})

    def agg(chiave) -> list[dict]:
        G = {}
        for w in W:
            G.setdefault(chiave(w["s"]), []).append(w)
        out = []
        for k, ws in G.items():
            real = [y for w in ws for y in w["real"]]
            bt = [w["btc"] for w in ws]
            out.append({"p": k, "b": _r(_comp([w["b"] for w in ws])), "a": _r(sum(real) / len(real)) if real else None,
                        "na": len(real), "btc": _r(_comp(bt)) if all(x is not None for x in bt) else None, "sett": len(ws)})
        return out
    real = [y for w in W for y in w["real"]]
    bt = [w["btc"] for w in W]
    tot = {"b": _r(_comp([w["b"] for w in W])) if W else None, "a": _r(sum(real) / len(real)) if real else None, "na": len(real),
           "wr": _r(sum(y > 0 for y in real) / len(real) * 100, 0) if real else None,
           "btc": _r(_comp(bt)) if W and all(x is not None for x in bt) else None,
           "dd": _r(_dd([w["b"] for w in W])) if W else None,
           "btc_dd": _r(_dd(bt)) if W and all(x is not None for x in bt) else None, "sett": len(W), "dal": d0, "al": D[-1] if D else None}
    sett = [{"p": w["s"], "b": _r(w["b"]), "n": w["n"], "a": _r(sum(w["real"]) / len(w["real"])) if w["real"] else None,
             "na": len(w["real"]), "btc": _r(w["btc"])} for w in W]
    return {"settimane": sett, "mesi": agg(lambda s: s[:7]), "anni": agg(lambda s: s[:4]), "totale": tot}


def curva(P: dict, d0: str | None) -> list[dict]:
    """Indici a base 100 alla prima domenica: paniere (chiuse e aperte) e BTC buy & hold, una voce per settimana."""
    if not d0:
        return []
    out, b, x = [{"s": d0, "b": 100.0, "btc": 100.0}], 100.0, 100.0
    for w in P.get("settimane") or []:
        b *= 1 + (w["b"] or 0) / 100
        x = x * (1 + w["btc"] / 100) if w.get("btc") is not None else x
        out.append({"s": w["p"], "b": round(b, 2), "btc": round(x, 2)})
    return out


def _riga_op(o: dict, d0: str | None = None) -> dict:
    """Operazione compatta per la pagina: prezzi delle monete e risultati in %, nessun importo."""
    x = {k: o[k] for k in ("t", "lato", "ing", "px_in", "usc", "px_out", "stimato", "motivo", "pre", "px_in_stimato", "nota",
                           "ult", "ult_sett") if o.get(k) is not None}
    if not o.get("usc") and not o.get("ult_sett"):
        x["attesa"] = True   # ingresso del lunedì: nessuna chiusura ancora dopo l'ingresso
    x["rend"] = _r(rend_op(o))
    if o.get("pre") and d0:
        x["rend_dal"] = _r(rend_op(o, _base(o, d0)))
    return x


def riepilogo_vivo(ist: list[dict], motore: dict | None = None) -> dict | None:
    if not ist:
        return None
    S = sorted(ist, key=lambda x: x["settimana"])
    ops = registro_vivo(S, motore)
    D = [s["settimana"] for s in S]
    btc = {s["settimana"]: s.get("btc") for s in S}
    P = paniere(ops, D, btc)
    ordine = sorted(ops, key=lambda o: (o.get("usc") is not None, o.get("usc") or "", o["ing"], o["t"]), reverse=True)
    ap = [o for o in ops if not o.get("usc")]
    return {"inizio": D[0], "ultima": D[-1], "provvisorio": bool(S[-1].get("provvisorio")), "settimane_n": len(D),
            "operazioni": [_riga_op(o, D[0]) for o in sorted(ordine, key=lambda o: o.get("usc") is not None)],
            "n": len(ops), "n_aperte": len(ap), "n_chiuse": len(ops) - len(ap), "n_pre": sum(bool(o.get("pre")) for o in ops),
            "n_nuove": sum(not o.get("pre") for o in ops), "curva": curva(P, D[0]), **P}


# ------------------------------------------------------------------ storico ricostruito
def ricostruisci(universo: list[dict], cache: Path, seed_dir: Path | None, fine: str = INIZIO_VIVO,
                 settimane: int = SETTIMANE_RICOSTRUITE) -> dict:
    """Stesse regole dello scanner (radar.weekly.simulate come stato_moneta) sulle `settimane` settimane fino alla domenica `fine`,
    con i dati in cache, sulle monete dell'universo con perp. Operazioni nel periodo (anche quelle già aperte all'inizio, contate
    dall'inizio) e paniere a pesi uguali."""
    import numpy as np
    import pandas as pd

    from . import scanner as SC
    from . import weekly as W
    fin = _d(fine)
    ini = fin - timedelta(weeks=settimane)
    D = [str(ini + timedelta(weeks=k)) for k in range(settimane + 1)]
    ops, btc, usate, scartate = [], {}, [], []
    for c in universo:
        if not c.get("perp"):
            continue
        try:
            s = SC.cache_moneta(c, Path(cache), fin - timedelta(days=SC.WINDOW_DAYS), seed_dir)
            f = SC.feats(s["spot"], s["perp"], s["funding"])
        except Exception:  # noqa: BLE001
            f = None
        if f is None or not len(f):
            scartate.append(c["ticker"])
            continue
        f = f[f.index <= pd.Timestamp(fin)]
        if not len(f) or f.index[-1] < pd.Timestamp(fin):
            scartate.append(c["ticker"])
            continue
        w = W.weekly_bars(f)
        ok = w[w["sma"].notna() & w["flow"].notna()]
        if ok.empty or ok.index[0] >= pd.Timestamp(fin):
            scartate.append(c["ticker"])
            continue
        with np.errstate(divide="ignore", invalid="ignore"):
            o = W.simulate(f, start=str((ok.index[0] + pd.Timedelta(days=1)).date()))
        cl = f["close"]
        dom = {d: float(cl.loc[pd.Timestamp(d)]) for d in D if pd.Timestamp(d) in cl.index}
        if c["ticker"] == "BTC":
            btc = dom
        usate.append(c["ticker"])
        for t in o["trades"] + ([o["open"]] if o["open"] else []):
            if t["entry"] > str(fin) or (t.get("exit") and t["exit"] <= str(ini)):
                continue
            x = {"t": c["ticker"], "lato": t["side"], "ing": t["entry"], "px_in": SC._px(SC._entry_px(f, t)),
                 "marks": {d: v for d, v in dom.items() if t["entry"] <= d and (not t.get("exit") or d < t["exit"])}}
            if t["entry"] <= str(ini):
                x["pre"] = True
            if t.get("exit"):
                x.update(usc=t["exit"], px_out=SC._px(SC._exit_px(f, t)), motivo=SC.MOTIVO_BREVE.get(t["reason"], t["reason"]))
            else:
                x["ult"], x["ult_sett"] = float(cl.iloc[-1]), str(fin)
            ops.append(x)
    P = paniere(ops, D, btc)
    righe = sorted((_riga_op(o, D[0]) for o in ops), key=lambda o: (o["ing"], o["t"]))
    return {"regole": SC.REGOLE, "calcolato": datetime.now(timezone.utc).isoformat(timespec="minutes"), "dal": D[0], "al": D[-1],
            "n_monete": len(usate), "n_universo": sum(bool(c.get("perp")) for c in universo), "scartate": scartate,
            "avviso": AVVISO_RICOSTRUITO.format(n=len(usate)), "operazioni": righe, "n": len(ops),
            "n_pre": sum(bool(o.get("pre")) for o in ops), **P}


# ------------------------------------------------------------------ file e giro
def vuoto() -> dict:
    return {"versione": VERSIONE, "vivo": {"inizio": INIZIO_VIVO, "istantanee": []}, "ricostruito": None, "aggiornato": None}


def carica(path: Path) -> dict:
    try:
        doc = json.loads(Path(path).read_text()) if Path(path).exists() else None
    except Exception:  # noqa: BLE001
        doc = None
    if not isinstance(doc, dict) or not isinstance((doc.get("vivo") or {}).get("istantanee"), list):
        doc = vuoto()
    return doc


def riepilogo(doc: dict) -> dict:
    """Dati per la pagina (out["segnali"]): registro dal vivo con i rendimenti, storico ricostruito separato, metodo."""
    rc = doc.get("ricostruito")
    if isinstance(rc, dict):
        rc = dict({k: v for k, v in rc.items() if k != "settimane"}, curva=curva(rc, rc.get("dal")))
    V = doc.get("vivo") or {}
    return {"vivo": riepilogo_vivo(V.get("istantanee") or [], V.get("motore")), "ricostruito": rc, "metodo": METODO,
            "fonte_vivo": (doc.get("vivo") or {}).get("fonte"), "aggiornato": doc.get("aggiornato")}


_PREDEFINITO = object()


def giro(out: dict | None, data_dir: Path, now: datetime | None = None, cache: Path | None = None, seed_dir=_PREDEFINITO,
         universo: list[dict] | None = None, calcola: bool = True) -> dict | None:
    """Registra la settimana di `out` (se nuova o cambiata), rigenera lo storico ricostruito se manca o se è cambiato REGOLE (solo
    con `calcola`), salva data/scanner_segnali.json e restituisce il riepilogo per la pagina. Errori: None, lo scanner non cambia."""
    try:
        from . import scanner as SC
        path = Path(data_dir) / FILE
        doc = carica(path)
        cambiato = registra(doc, out)
        if calcola:
            cache = Path(cache) if cache is not None else SC.CACHE_DIR
            seed_dir = SC.SEED_DIR if seed_dir is _PREDEFINITO else seed_dir
            V, rc = doc["vivo"], doc.get("ricostruito")

            def uni():
                return universo if universo is not None else SC.universo_precedente(cache)["monete"]
            try:   # uscite stimate: giorno e prezzo del motore appena i dati in cache le contengono
                noti = V.get("motore") or {}
                ops = [o for o in registro_vivo(V["istantanee"], noti) if o.get("usc") and o.get("stimato")]
                if ops:
                    nuove = uscite_motore(ops, uni(), cache, seed_dir)
                    if nuove:
                        V["motore"] = dict(noti, **nuove)
                        cambiato = True
            except Exception as e:  # noqa: BLE001
                print(f"[radar] scanner: uscite dal motore non calcolate ({e!r})")
            if not isinstance(rc, dict) or rc.get("regole") != SC.REGOLE:
                try:
                    nuovo = ricostruisci(uni(), cache, seed_dir)
                    if nuovo.get("n_monete"):
                        doc["ricostruito"] = nuovo
                        cambiato = True
                except Exception as e:  # noqa: BLE001
                    print(f"[radar] scanner: storico ricostruito dei segnali non calcolato ({e!r})")
        if cambiato:
            doc["aggiornato"] = (pd_now(now)).isoformat(timespec="minutes")
            Path(data_dir).mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":"), default=str))
            tmp.replace(path)
        return riepilogo(doc) if doc["vivo"]["istantanee"] or doc.get("ricostruito") else None
    except Exception as e:  # noqa: BLE001
        print(f"[radar] scanner: registro dei segnali non aggiornato ({e!r})")
        return None


def pd_now(now: datetime | None) -> datetime:
    now = now or datetime.now(timezone.utc)
    return now if now.tzinfo else now.replace(tzinfo=timezone.utc)
