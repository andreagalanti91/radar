"""Registro delle previsioni esterne (data/previsioni_esterne.csv) che si chiude da solo quando l'esito è noto.

Solo registro: nessun avviso Telegram, nessun effetto su W3.2, la dashboard non cambia (report["previsioni_esterne"] = dati).

Dati, nessuna fonte nuova:
- candele orarie BTCUSDT: archivio dei giorni chiusi data/spot_1h.csv (d["spot_1h"] del giro, data-api.binance.vision) più le ore
  chiuse di oggi già scaricate dagli avvisi di mercato nello stesso giro (avvisi_mercato.hourly_giro: Binance spot, riserva
  Coinbase in USD, scarto tipico ±0,1%). Solo ore chiuse (indice = apertura, UTC senza fuso);
- chiusure settimanali per R3: chiusura giornaliera della domenica UTC dello spot giornaliero (f["close"], stesso dato di W3.2).

Regole di valutazione:
- idempotente: un esito registrato non cambia più, salvo parziale -> riuscita (C2, C3);
- ordine rigoroso: il "dopo" è una candela strettamente successiva a quella del tocco (stessa candela = nessuna sequenza);
- niente look-ahead: si usano solo candele chiuse prima di `now`;
- dati mancanti = nessuna decisione: si valuta solo il tratto continuo di candele a partire dall'inizio della previsione (un buco
  ferma la lettura lì), e la decisione "alla scadenza" richiede il tratto continuo fino all'ultima ora/settimana utile;
- fonti incoerenti (archivio e ore del giro diverse di oltre MAX_SCARTO sulle ore in comune) = nessuna decisione nel giro;
- il CSV si riscrive solo quando cambia uno stato.
"""
from __future__ import annotations

import csv
import io
from pathlib import Path

import pandas as pd

FILE = "previsioni_esterne.csv"
COLONNE = ["id", "autore", "data", "asset", "tesi", "criterio", "inizio", "scadenza", "stato", "data_esito", "nota_esito"]
STATI = ("aperta", "riuscita", "parziale", "fallita", "scaduta")
FINALI = ("riuscita", "fallita", "scaduta")
ORA = pd.Timedelta(hours=1)
MAX_SCARTO = 0.01        # archivio orario contro ore del giro (Binance o Coinbase) sulle ore in comune: oltre, dati incoerenti
MAX_ETA_H = 2.0          # ultima ora chiusa più vecchia di così: solo una nota nel log (si decide comunque sul tratto noto)

# soglie fissate il 09/12/2026 (non cambiarle)
G1_TOCCO, G1_CHIUSURA = 51_700.0, 50_000.0
C2_INVALIDA, C2_ZONA, C2_CHIUSURA, C2_OBIETTIVO = 56_950.0, (52_400.0, 54_500.0), 47_860.0, 40_700.0
R3_MA_BREVE, R3_MA_LUNGA, R3_SETTIMANE = 50, 200, 26
# soglie fissate il 14/12/2026 (non cambiarle): short già aperto a 47.860 (BTCUSDT perp), tocchi inclusivi (>= stop, <= target)
C3_ENTRATA, C3_STOP, C3_T1, C3_T2 = 47_860.0, 49_568.2, 46_361.8, 44_274.8


def _p(x: float) -> str:
    """51700.5 -> "51.701" (migliaia col punto, come il resto del tool)."""
    return f"{x:,.0f}".replace(",", ".")


def _p1(x: float) -> str:
    """49568.2 -> "49.568,2" (livelli con un decimale)."""
    return f"{x:,.1f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _short(prezzo: float) -> str:
    """Risultato % di uno short da C3_ENTRATA chiuso a `prezzo`: "+3,13%"."""
    return f"{(C3_ENTRATA - prezzo) / C3_ENTRATA * 100:+.2f}%".replace(".", ",")


def _ts(x) -> pd.Timestamp:
    t = pd.Timestamp(x)
    return t.tz_convert("UTC").tz_localize(None) if t.tzinfo is not None else t


def _indice(idx) -> pd.DatetimeIndex:
    idx = pd.DatetimeIndex(pd.to_datetime(idx, utc=True))
    return idx.tz_convert("UTC").tz_localize(None)


def _h(t: pd.Timestamp) -> str:
    return f"{t:%Y-%m-%d %H:%M}"


def _fine(scadenza) -> pd.Timestamp:
    """Prima ora fuori dalla finestra: scadenza 23:59 -> 00:00 del giorno dopo (contano le candele aperte prima)."""
    return _ts(scadenza).ceil("h")


# ------------------------------------------------------------------ dati

def orarie_valide(h: pd.DataFrame | None, now) -> pd.DataFrame:
    """Candele orarie pulite: indice UTC senza fuso, ordinate, senza doppioni, solo ore chiuse a `now`, scartate le righe con
    prezzi mancanti, ≤ 0 o massimo < minimo (diventano buchi: nessuna decisione oltre)."""
    if h is None or not len(h):
        return pd.DataFrame(columns=["open", "high", "low", "close"])
    d = h.copy()
    d.index = _indice(d.index)
    d = d[~d.index.duplicated(keep="last")].sort_index()
    d = d[["open", "high", "low", "close"]].apply(pd.to_numeric, errors="coerce")
    ok = d.notna().all(axis=1) & (d > 0).all(axis=1) & (d["high"] >= d["low"])
    scarti = int((~ok).sum())
    if scarti:
        print(f"[previsioni] {scarti} candele orarie scartate (prezzi mancanti o non validi)")
    d = d[ok]
    return d[d.index + ORA <= _ts(now)]


def unisci_orarie(archivio: pd.DataFrame | None, giro: pd.DataFrame | None, now) -> tuple[pd.DataFrame, str | None]:
    """Archivio dei giorni chiusi + ore del giro (queste dopo l'ultima ora dell'archivio). Restituisce (candele, problema):
    problema non None = fonti incoerenti sulle ore in comune (nessuna decisione nel giro)."""
    a, g = orarie_valide(archivio, now), orarie_valide(giro, now)
    if not len(g):
        return a, None
    if not len(a):
        return g, None
    comuni = a.index.intersection(g.index)
    if len(comuni):
        scarto = float(((g.loc[comuni, "close"] / a.loc[comuni, "close"]) - 1).abs().median())
        if scarto > MAX_SCARTO:
            return a, (f"archivio orario e ore del giro diversi del {scarto * 100:.1f}% (mediana su {len(comuni)} ore in "
                       "comune)")
    return pd.concat([a, g[g.index > a.index[-1]]]), None


def tratto(h: pd.DataFrame, inizio, fine) -> tuple[pd.DataFrame, bool, str | None]:
    """Candele con apertura in [inizio, fine), continue a partire da `inizio`: (tratto, completo, buco).
    completo = il tratto arriva all'ultima ora della finestra; buco = descrizione del primo buco (dati presenti dopo)."""
    inizio, fine = _ts(inizio), _ts(fine)
    sel = h[(h.index >= inizio) & (h.index < fine)] if len(h) else h
    if not len(sel) or sel.index[0] != inizio:
        dopo = len(sel) > 0
        return sel.iloc[:0], False, (f"manca la candela delle {_h(inizio)} UTC" if dopo else None)
    salti = sel.index.to_series().diff() != ORA
    salti.iloc[0] = False
    buco = None
    if salti.any():
        k = int(salti.values.argmax())
        buco = f"buco dopo la candela delle {_h(sel.index[k - 1])} UTC"
        sel = sel.iloc[:k]
    return sel, sel.index[-1] == fine - ORA, buco


def chiusure_domenica(daily: pd.DataFrame | pd.Series | None, now) -> pd.Series:
    """Chiusure della domenica UTC dalle candele giornaliere (indice = giorno), solo giorni chiusi a `now`."""
    if daily is None or not len(daily):
        return pd.Series(dtype=float)
    s = daily["close"] if isinstance(daily, pd.DataFrame) else daily
    s = pd.to_numeric(s, errors="coerce")
    s.index = _indice(s.index).normalize()
    s = s[~s.index.duplicated(keep="last")].sort_index()
    s = s[(s.index.day_of_week == 6) & (s.index + pd.Timedelta(days=1) <= _ts(now))]
    return s[s > 0].dropna()


# ------------------------------------------------------------------ valutatori: (nuovo stato | None, data_esito, nota, dettaglio)

def _attesa(c: pd.DataFrame, buco: str | None, extra: str = "") -> str:
    base = f"dati orari fino alle {_h(c.index[-1])} UTC" if len(c) else "nessuna candela oraria utile"
    return "; ".join(x for x in (base, buco, extra) if x)


def valuta_g1(h: pd.DataFrame, r: dict) -> tuple:
    c, completo, buco = tratto(h, r["inizio"], _fine(r["scadenza"]))
    tocco = None
    for t, x in c.iterrows():
        if tocco is not None and x["close"] < G1_CHIUSURA:      # candela strettamente successiva al tocco
            return ("riuscita", _h(t), f"massimo {_p(tocco[1])} alle {_h(tocco[0])} UTC, poi chiusura {_p(x['close'])} "
                    f"alle {_h(t)} UTC", None)
        if tocco is None and x["high"] >= G1_TOCCO:
            tocco = (t, float(x["high"]))
    t_info = f"tocco ≥ {_p(G1_TOCCO)} alle {_h(tocco[0])} UTC" if tocco else f"nessun tocco ≥ {_p(G1_TOCCO)}"
    if completo:
        return "fallita", _h(_ts(r["scadenza"])), f"scadenza senza la sequenza ({t_info})", None
    return None, None, None, _attesa(c, buco, t_info)


def valuta_c2(h: pd.DataFrame, r: dict) -> tuple:
    c, completo, buco = tratto(h, r["inizio"], _fine(r["scadenza"]))
    tocco, parz = None, None
    for t, x in c.iterrows():
        if parz is not None:
            if x["low"] < C2_OBIETTIVO:
                return ("riuscita", _h(t), f"{parz[2]}; poi minimo {_p(x['low'])} alle {_h(t)} UTC", None)
            continue
        if x["high"] > C2_INVALIDA:          # prima del completamento (anche nella stessa candela della chiusura)
            return ("fallita", _h(t), f"massimo {_p(x['high'])} > {_p(C2_INVALIDA)} alle {_h(t)} UTC prima della sequenza",
                    None)
        if tocco is not None and x["close"] < C2_CHIUSURA:
            parz = (t, x["close"], f"massimo {_p(tocco[1])} alle {_h(tocco[0])} UTC, poi chiusura {_p(x['close'])} alle "
                                   f"{_h(t)} UTC")
            continue
        if tocco is None and C2_ZONA[0] <= x["high"] <= C2_ZONA[1]:
            tocco = (t, float(x["high"]))
    if parz is not None:
        return "parziale", _h(parz[0]), parz[2], (None if completo else _attesa(c, buco, f"in attesa di un minimo < "
                                                                                       f"{_p(C2_OBIETTIVO)}"))
    t_info = f"tocco in zona alle {_h(tocco[0])} UTC" if tocco else "nessun tocco in zona 52.400–54.500"
    if completo:
        return "fallita", _h(_ts(r["scadenza"])), f"scadenza senza la sequenza ({t_info})", None
    return None, None, None, _attesa(c, buco, t_info)


def valuta_c2_parziale(h: pd.DataFrame, r: dict) -> tuple:
    """C2 già parziale: solo il passaggio a riuscita, con un minimo < 40.700 in una candela successiva alla parziale."""
    da = _ts(r["data_esito"]) + ORA
    fine = _fine(r["scadenza"])
    if da >= fine:
        return None, None, None, "parziale definitiva (nessuna ora dopo la parziale)"
    c, completo, buco = tratto(h, da, fine)
    for t, x in c.iterrows():
        if x["low"] < C2_OBIETTIVO:
            return ("riuscita", _h(t), f"{r.get('nota_esito') or 'parziale'}; poi minimo {_p(x['low'])} alle {_h(t)} UTC",
                    None)
    if completo:
        return None, None, None, "parziale definitiva: scadenza senza minimo < " + _p(C2_OBIETTIVO)
    return None, None, None, _attesa(c, buco, f"parziale, in attesa di un minimo < {_p(C2_OBIETTIVO)}")


def valuta_c3(h: pd.DataFrame, r: dict) -> tuple:
    """C3 short da 47.860: fallita se un massimo >= stop prima del target 1 (stessa candela target/stop = fallita); parziale al
    primo minimo <= T1; riuscita se il minimo <= T2 arriva prima dello stop (anche nella candela della parziale: scendendo il
    prezzo passa per T1 prima di T2, salvo che la stessa candela tocchi lo stop); scaduta a fine finestra senza target."""
    c, completo, buco = tratto(h, r["inizio"], _fine(r["scadenza"]))
    for t, x in c.iterrows():
        if x["high"] >= C3_STOP:                 # prima del target 1, o nella stessa candela del target: regola prudente
            return ("fallita", _h(t), f"massimo {_p(x['high'])} >= stop {_p1(C3_STOP)} alle {_h(t)} UTC prima del target 1"
                    f"; short da {_p(C3_ENTRATA)}: {_short(C3_STOP)}", None)
        if x["low"] <= C3_T1:
            parz = f"minimo {_p(x['low'])} <= target 1 {_p1(C3_T1)} alle {_h(t)} UTC; short da {_p(C3_ENTRATA)}: {_short(C3_T1)}"
            if x["low"] <= C3_T2:
                return ("riuscita", _h(t), f"{parz}; target 2 {_p1(C3_T2)} nella stessa candela; short: {_short(C3_T2)}",
                        None)
            r2 = {**r, "data_esito": _h(t), "nota_esito": parz}
            nuovo, d2, nota2, det2 = valuta_c3_parziale(h, r2)
            if nuovo == "riuscita":
                return nuovo, d2, nota2, None
            return "parziale", _h(t), parz, det2
    if completo:
        u = float(c["close"].iloc[-1])
        return ("scaduta", _h(_ts(r["scadenza"])), f"scadenza senza target né stop; ultima chiusura {_p(u)}; short da "
                f"{_p(C3_ENTRATA)}: {_short(u)}", None)
    return None, None, None, _attesa(c, buco, f"nessun tocco di stop {_p1(C3_STOP)} né target 1 {_p1(C3_T1)}")


def valuta_c3_parziale(h: pd.DataFrame, r: dict) -> tuple:
    """C3 già parziale: riuscita se in una candela successiva un minimo <= T2 arriva prima di un massimo >= stop (stessa
    candela = stop, regola prudente); stop toccato o scadenza = parziale definitiva."""
    da = _ts(r["data_esito"]) + ORA
    fine = _fine(r["scadenza"])
    if da >= fine:
        return None, None, None, "parziale definitiva (nessuna ora dopo la parziale)"
    c, completo, buco = tratto(h, da, fine)
    for t, x in c.iterrows():
        if x["high"] >= C3_STOP:
            return None, None, None, (f"parziale definitiva: stop {_p1(C3_STOP)} toccato alle {_h(t)} UTC (massimo "
                                      f"{_p(x['high'])}) prima del target 2")
        if x["low"] <= C3_T2:
            return ("riuscita", _h(t), f"{r.get('nota_esito') or 'parziale'}; poi minimo {_p(x['low'])} <= target 2 "
                    f"{_p1(C3_T2)} alle {_h(t)} UTC; short: {_short(C3_T2)}", None)
    if completo:
        return None, None, None, f"parziale definitiva: scadenza senza target 2 {_p1(C3_T2)}"
    return None, None, None, _attesa(c, buco, f"parziale, in attesa del target 2 {_p1(C3_T2)} prima dello stop")


def valuta_r3(w: pd.Series, r: dict, now=None) -> tuple:
    """MA semplici 50/200 sulle chiusure della domenica; incrocio = prima domenica dopo la data della previsione con
    MA50 < MA200 e la precedente MA50 ≥ MA200, entro la scadenza."""
    if w is None or not len(w):
        return None, None, None, "chiusure settimanali assenti"
    primo = _ts(r["data"]).normalize() + pd.offsets.Week(weekday=6)        # prima domenica DOPO la data della previsione
    limite = _ts(r["scadenza"]).normalize()
    da = max(w.index[0], primo - pd.Timedelta(weeks=2 * R3_MA_LUNGA))      # storia per le medie (continua da qui)
    # ultima domenica chiusa a `now` (senza `now`: l'ultima nei dati): una domenica chiusa che manca è un buco, non un'attesa
    ultima = (_ts(now) - pd.Timedelta(days=1)).normalize() if now is not None else w.index[-1]
    ultima = ultima - pd.Timedelta(days=(ultima.day_of_week + 1) % 7)
    s = w.reindex(pd.date_range(da, max(ultima, w.index[-1]), freq="W-SUN"))
    if s.isna().iloc[0] or int(s[s.index < primo].notna().cumprod().sum()) < R3_MA_LUNGA + 1:
        return None, None, None, f"chiusure settimanali insufficienti per la MA{R3_MA_LUNGA} prima del {primo:%Y-%m-%d}"
    if s.isna().any():          # tratto continuo: un buco ferma la lettura
        k = int(s.isna().values.argmax())
        buco = f"manca la chiusura della domenica {s.index[k]:%Y-%m-%d}"
        s = s.iloc[:k]
    else:
        buco = None
    m1, m2 = s.rolling(R3_MA_BREVE).mean(), s.rolling(R3_MA_LUNGA).mean()
    incrocio = None
    for i in range(1, len(s)):
        t = s.index[i]
        if t < primo or t > limite:
            continue
        if m1.iloc[i] < m2.iloc[i] and m1.iloc[i - 1] >= m2.iloc[i - 1]:
            incrocio = t
            break
    ult = s.index[-1]
    if incrocio is None:
        if ult >= limite:
            return "scaduta", f"{limite:%Y-%m-%d}", f"nessun incrocio MA{R3_MA_BREVE} < MA{R3_MA_LUNGA} entro la scadenza", None
        return None, None, None, "; ".join(x for x in (
            f"domenica {ult:%Y-%m-%d}: MA{R3_MA_BREVE} {_p(m1.iloc[-1])}, MA{R3_MA_LUNGA} {_p(m2.iloc[-1])}, nessun incrocio",
            buco) if x)
    storia = w[w.index <= incrocio]
    cima = storia.idxmax()
    rif_t = storia[storia.index >= cima].idxmin()
    rif = float(storia[rif_t])
    base = (f"incrocio domenica {incrocio:%Y-%m-%d}; minimo di riferimento {_p(rif)} (domenica {rif_t:%Y-%m-%d}, dal massimo "
            f"del ciclo {_p(float(storia[cima]))} del {cima:%Y-%m-%d})")
    dopo = s[s.index > incrocio].iloc[:R3_SETTIMANE]
    for t, v in dopo.items():
        if v < rif:
            return "fallita", f"{t:%Y-%m-%d}", f"{base}; chiusura {_p(v)} della domenica {t:%Y-%m-%d} sotto il minimo", None
    if len(dopo) == R3_SETTIMANE:
        return "riuscita", f"{dopo.index[-1]:%Y-%m-%d}", f"{base}; {R3_SETTIMANE} settimane senza chiusure sotto", None
    return None, None, None, "; ".join(x for x in (f"{base}; {len(dopo)}/{R3_SETTIMANE} settimane senza chiusure sotto", buco)
                                       if x)


ORARIE = {"G1": valuta_g1, "C2": valuta_c2, "C3": valuta_c3}
PARZIALI = {"C2": valuta_c2_parziale, "C3": valuta_c3_parziale}      # parziale che può ancora diventare riuscita
SETTIMANALI = {"R3": valuta_r3}


# ------------------------------------------------------------------ registro

def leggi(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as fh:
        righe = list(csv.DictReader(fh))
    for r in righe:
        for k in COLONNE:
            r[k] = r.get(k) or ""
    return righe


def scrivi(path, righe: list[dict]) -> None:
    from .data import write_atomic
    buf = io.StringIO()
    wr = csv.DictWriter(buf, fieldnames=COLONNE, lineterminator="\n", extrasaction="ignore")
    wr.writeheader()
    wr.writerows(righe)
    write_atomic(path, buf.getvalue())


def valuta(righe: list[dict], h: pd.DataFrame | None, w: pd.Series | None, now=None) -> tuple[list[dict], list[dict]]:
    """Valuta le righe aperte (e le parziali di PARZIALI). h = candele orarie pulite o None (nessuna decisione oraria); w = chiusure della
    domenica o None. Restituisce (righe aggiornate, esiti per il report). Le righe chiuse non si toccano."""
    nuove, esiti = [], []
    for r in righe:
        r = dict(r)
        stato, pid = r["stato"], r["id"]
        res, cambiato = (None, None, None, None), False
        if stato not in STATI:
            res = (None, None, None, f"stato sconosciuto «{stato}»: riga non valutata")
        elif stato in FINALI:
            res = (None, None, None, "esito registrato")
        elif stato == "parziale" and pid not in PARZIALI:
            res = (None, None, None, "parziale definitiva")
        elif pid in ORARIE:
            if h is None:
                res = (None, None, None, "candele orarie non utilizzabili: nessuna decisione")
            elif stato == "parziale":
                res = PARZIALI[pid](h, r)
            else:
                res = ORARIE[pid](h, r)
        elif pid in SETTIMANALI:
            res = SETTIMANALI[pid](w, r, now) if w is not None else (None, None, None, "chiusure settimanali non utilizzabili")
        else:
            res = (None, None, None, "nessun valutatore per questa previsione")
        nuovo, data_esito, nota, dettaglio = res
        consentito = nuovo and nuovo != stato and (stato == "aperta" or (stato == "parziale" and nuovo == "riuscita"))
        if consentito:
            print(f"[previsioni] {pid} {r['autore']}: {stato} -> {nuovo} ({data_esito}) · {nota}")
            r.update(stato=nuovo, data_esito=data_esito, nota_esito=nota)
            cambiato = True
        else:
            print(f"[previsioni] {pid} {r['autore']}: {stato} · {dettaglio or r.get('nota_esito') or ''}".rstrip(" ·"))
        nuove.append(r)
        esiti.append({"id": pid, "autore": r["autore"], "asset": r["asset"], "tesi": r["tesi"], "scadenza": r["scadenza"],
                      "stato": r["stato"], "data_esito": r["data_esito"] or None, "nota_esito": r["nota_esito"] or None,
                      "dettaglio": None if cambiato else dettaglio, "cambiato": cambiato})
    return nuove, esiti


def giro(d: dict | None, f: pd.DataFrame | None, now=None, data_dir=None, giro_orario=None) -> list[dict] | None:
    """Giro orario: legge il registro, valuta, riscrive il CSV solo se uno stato cambia. `giro_orario` = candele orarie del giro
    (se None si prendono da avvisi_mercato.hourly_giro, riusate se già scaricate). Mai eccezioni verso il giro (le gestisce
    cli._soft); None se il registro manca."""
    if data_dir is None:
        from .data import DATA_DIR as data_dir
    path = Path(data_dir) / FILE
    now = _ts(pd.Timestamp.utcnow() if now is None else now)
    if not path.exists():
        print(f"[previsioni] registro {FILE} assente: niente da valutare")
        return None
    righe = leggi(path)
    if not any(r["stato"] == "aperta" or (r["stato"] == "parziale" and r["id"] in PARZIALI) for r in righe):
        print("[previsioni] nessuna previsione aperta")
        return valuta(righe, None, None)[1]
    archivio = (d or {}).get("spot_1h")
    if archivio is None and (Path(data_dir) / "spot_1h.csv").exists():
        archivio = pd.read_csv(Path(data_dir) / "spot_1h.csv", index_col=0, parse_dates=True)
    fonte = None
    if giro_orario is None:
        try:
            from .avvisi_mercato import hourly_giro
            giro_orario, fonte = hourly_giro("BTC", now)
        except Exception as e:  # noqa: BLE001
            print(f"[previsioni] ore del giro non lette ({type(e).__name__}): solo l'archivio data/spot_1h.csv")
    h, problema = unisci_orarie(archivio, giro_orario, now)
    if problema:
        print(f"[previsioni] fonti incoerenti: {problema}; nessuna decisione oraria in questo giro")
        h = None
    elif not len(h):
        print("[previsioni] candele orarie assenti: nessuna decisione oraria")
    else:
        eta = (now - (h.index[-1] + ORA)) / ORA
        print(f"[previsioni] candele orarie fino alle {_h(h.index[-1])} UTC (archivio + {fonte or 'nessuna ora del giro'})"
              + (f", vecchie di {eta:.0f} ore: si decide solo sul tratto noto" if eta > MAX_ETA_H else ""))
    w = chiusure_domenica(f, now)
    if not len(w):
        print("[previsioni] chiusure della domenica assenti: nessuna decisione settimanale")
    nuove, esiti = valuta(righe, h, w, now)
    if any(e["cambiato"] for e in esiti):
        scrivi(path, nuove)
        print(f"[previsioni] registro aggiornato: {FILE}")
    return esiti
