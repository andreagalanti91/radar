"""Card "Funding e flussi dei futures" (E2, variante A): SOLO CONTESTO per la posizione aperta di W3.2 su BTC ed ETH.

Nessun effetto su W3.2 (radar/weekly.py non cambia e non legge questo modulo), nessun avviso Telegram: dice soltanto quanto è
lontana, domenica, la regola di uscita per distribuzione del lato aperto. Verifica storica e soglie: research/funding_flussi/
(PREREG.md, README.md); i numeri riproducono research/funding_flussi/anteprima_dati.py, che però leggeva anche
research/funding_flussi/cache/ (non esiste in produzione): qui si usano solo i file di data/ scritti dal giro orario.

Regola letta (definizioni di weekly.py, sola lettura): long esce se fund7 > FUND_HOT (0,0009 al giorno) e flusso < 0;
short esce se fund7 < FUND_COLD (−0,0003 al giorno) e flusso > 0. fund7 = media lun–dom del funding giornaliero (somma dei
3 pagamenti 00/08/16 UTC); flusso = live_flow = media di pf14z di giovedì, venerdì, sabato.

Stime per domenica (come l'anteprima):
- funding: giorni chiusi della settimana + pagamenti di oggi già avvenuti + pagamenti mancanti alla media degli ultimi 3
  pagamenti (24 ore; la verifica dal 2021 dice che il tasso "orario" istantaneo è più rumoroso). Stessa stima 24 ore prima.
- flusso: pf14z di gio/ven/sab già chiusi, i mancanti all'ultimo pf14z disponibile; 24 ore prima: senza l'ultimo pf14z.
- progresso = stima fund7 di domenica / soglia del lato (≥ 1 soglia raggiunta; negativo = funding dal lato opposto).

I SEI STATI della card (campo esito.frase), in quest'ordine di precedenza:
  1. "attiva"        funding oltre soglia E flusso dal lato della regola → "scatterebbe" domenica
  2. "vicina"        progresso ≥ 0,8 (anche con funding oltre soglia ma flusso non ancora dal lato della regola)
  3. "lontana"       progresso < 0,5 (il caso di quasi tutte le settimane: è corretto così, vedi README della verifica)
  4. "si avvicina"   0,5 ≤ progresso < 0,8 e progresso > progresso di 24 ore prima + 0,1
  5. "si allontana"  0,5 ≤ progresso < 0,8 e progresso < progresso di 24 ore prima − 0,1
  6. "stabile"       0,5 ≤ progresso < 0,8 e variazione in 24 ore entro ±0,1 → testo "a metà strada, ferma"
Fuori dai sei: "non disponibile" (disponibile = False, motivo esplicito) con file mancanti o vecchi, nessuna posizione aperta,
dati insufficienti. Mai eccezioni verso il giro; mai dati inventati.

Nessuna riserva (decisione del 05/12): se i pagamenti 8h (data/cz_funding_8h.csv, da Coinalyze: dipende dalla chiave) sono
fermi da più di MAX_AGE_PAY_H ore lo stato è "non disponibile" con il motivo esplicito; il funding giornaliero non li sostituisce.

Differenza voluta dall'anteprima: la stima "24 ore prima" fatta il lunedì prima delle 24:00 non conta i pagamenti della
domenica precedente (l'anteprima li sommava alla settimana nuova); un giorno chiuso senza funding si stima e si segnala in
`controlli` invece di valere 0.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import pandas as pd

from .features import build_features
from .weekly import FUND_COLD, FUND_HOT, live_flow

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PREFIX = {"BTC": "", "ETH": "eth_"}

VICINA, LONTANA, DELTA_24H = 0.8, 0.5, 0.1     # soglie del progresso (anteprima, stato/ux-varianti/funding/)
MAX_AGE_PAY_H = 17          # ultimo pagamento 8h più vecchio di così (un pagamento saltato + 1 ora): non disponibile
MAX_AGE_FLOW_D = 3          # pf14z almeno fino a D−3 (archivio perp Binance ~1 giorno di ritardo, OKX provvisorio)
MAX_AGE_FEAT_D = 3          # candele spot (indice delle feature) almeno fino a D−3
MAX_AGE_LIVE_H = 3          # campione orario del funding: solo mostrato, più vecchio = nota in controlli
MAX_GIORNI_STIMATI = 2      # giorni chiusi della settimana senza funding: oltre questo numero la stima non è affidabile
COERENZA_8H = 5e-5          # scarto massimo fra funding giornaliero e somma dei 3 pagamenti dello stesso giorno

STATI = {
    "attiva": "La regola di distribuzione scatterebbe domenica.",
    "vicina": "La regola di distribuzione è vicina.",
    "lontana": "La regola di distribuzione è lontana.",
    "si avvicina": "La regola di distribuzione si sta avvicinando.",
    "si allontana": "La regola di distribuzione si sta allontanando.",
    "stabile": "La regola di distribuzione è a metà strada, ferma.",
}
NON_DISPONIBILE = "non disponibile"
NOTA = "Solo contesto: non entra in W3.2 e non genera avvisi."


# ------------------------------------------------------------------------------------------------ funzioni pure
def _f(x):
    """float JSON-sicuro (NaN/None -> None)."""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(x) or math.isinf(x) else x


def non_disponibile(asset: str, motivo: str, side: str | None = None, asof=None) -> dict:
    return {"asset": asset, "disponibile": False, "stato": NON_DISPONIBILE, "motivo": motivo, "side": side,
            "asof": None if asof is None else str(asof), "nota": NOTA}


def classifica(prog: float, prog24: float | None, funding_ok: bool, flusso_ok: bool) -> str:
    """Uno dei sei stati (vedi docstring del modulo). Senza progresso di 24 ore prima la fascia centrale è "stabile"."""
    if funding_ok and flusso_ok:
        return "attiva"
    if prog >= VICINA:
        return "vicina"
    if prog < LONTANA:
        return "lontana"
    if prog24 is not None and prog > prog24 + DELTA_24H:
        return "si avvicina"
    if prog24 is not None and prog < prog24 - DELTA_24H:
        return "si allontana"
    return "stabile"


def _proj(t: pd.Timestamp, week, closed: dict, pays: pd.Series):
    """fund7 di domenica stimato al tempo t: giorni chiusi + pagamenti di oggi + mancanti alla media degli ultimi 3 pagamenti.
    Ritorna (stima, valore per pagamento usato) o (None, None)."""
    d0 = t.normalize()
    in_week = d0 >= week[0]
    if not in_week:            # t cade nella settimana prima: nessun giorno chiuso e nessun pagamento di questa settimana
        d0 = week[0]
    p = pays[pays.index <= t]
    if len(p) < 3:
        return None, None
    per_pay = float(p.iloc[-3:].mean())
    paid = [float(pays[d0 + pd.Timedelta(hours=h)]) for h in (0, 8, 16)
            if in_week and d0 + pd.Timedelta(hours=h) <= t and d0 + pd.Timedelta(hours=h) in pays.index]
    kn = []
    for d in week:
        if d < d0:
            kn.append(closed[d] if closed.get(d) is not None else 3 * per_pay)
    rem = 3 * len([d for d in week if d >= d0]) - len(paid)
    return (sum(kn) + sum(paid) + rem * per_pay) / 7, per_pay


def compute(asset: str, side: str | None, now, feats: pd.DataFrame | None, pays: pd.Series | None,
            daily_raw: pd.Series | None, live: pd.Series | None = None, cz_flow_today: float | None = None) -> dict:
    """Campi della card A per un asset. Funzione pura, senza file né rete.

    feats: feature giornaliere (features.build_features, solo righe con `close`): colonne "funding" e "pf14z".
    pays: pagamenti di funding 8h (indice = ora del pagamento 00/08/16 UTC, frazione per 8 ore).
    daily_raw: funding giornaliero del file (somma dei 3 pagamenti, senza riempimenti).
    live: campioni orari del funding previsto dal vivo (solo mostrato). cz_flow_today: flusso perp Binance di oggi finora."""
    try:
        return _compute(asset, side, pd.Timestamp(now), feats, pays, daily_raw, live, cz_flow_today)
    except Exception as e:  # noqa: BLE001   l'indicatore è accessorio: mai eccezioni verso il giro
        return non_disponibile(asset, f"errore di calcolo ({type(e).__name__}: {str(e)[:80]})", side, now)


def _compute(asset, side, now, feats, pays, daily_raw, live, cz_flow_today) -> dict:
    if side not in ("long", "short"):
        return non_disponibile(asset, "nessuna posizione aperta di W3.2", None, now)
    if feats is None or not len(feats) or "funding" not in feats or "pf14z" not in feats:
        return non_disponibile(asset, "feature giornaliere mancanti", side, now)
    D = now.normalize()
    S = D + pd.Timedelta(days=6 - D.dayofweek)                 # domenica della settimana in corso (oggi se è domenica)
    week = list(pd.date_range(S - pd.Timedelta(days=6), S))
    controlli = []
    pays = (pays if pays is not None else pd.Series(dtype=float)).dropna().sort_index()
    pays = pays[pays.index <= now]
    daily_raw = (daily_raw if daily_raw is not None else pd.Series(dtype=float)).dropna().sort_index()
    daily_raw = daily_raw[daily_raw.index < D]

    last_feat = feats.index.max()
    if last_feat < D - pd.Timedelta(days=MAX_AGE_FEAT_D):
        return non_disponibile(asset, f"candele giornaliere ferme al {last_feat.date()}", side, now)

    # ---- pagamenti 8h: freschi o non disponibile (nessuna riserva)
    if len(pays) < 3 or now - pays.index.max() > pd.Timedelta(hours=MAX_AGE_PAY_H):
        ult = f"{pays.index.max():%d/%m %H:%M} UTC" if len(pays) else "nessun dato"
        return non_disponibile(asset, f"funding fermo (ultimo pagamento 8h: {ult})", side, now)

    # ---- giorni chiusi della settimana: file giornaliero, poi somma dei 3 pagamenti, poi valore W3.2 riempito, poi stimato
    ffun = feats["funding"]
    closed, stimati = {}, []
    for d in week:
        if d >= D:
            continue
        p3 = [pays.get(d + pd.Timedelta(hours=h)) for h in (0, 8, 16)]
        s8 = sum(p3) if all(v is not None and not pd.isna(v) for v in p3) else None
        if d in daily_raw.index:
            closed[d] = float(daily_raw[d])
            if s8 is not None and abs(s8 - closed[d]) > COERENZA_8H:
                controlli.append(f"funding del {d:%d/%m}: giornaliero {closed[d]:.6f} contro somma dei pagamenti {s8:.6f}")
        elif s8 is not None:
            closed[d] = float(s8)
        elif d in ffun.index and not pd.isna(ffun[d]):
            closed[d] = float(ffun[d])
            controlli.append(f"funding del {d:%d/%m} mancante: uso l'ultimo valore riempito di W3.2")
        else:
            closed[d] = None
            stimati.append(d)
    if stimati:
        if len(stimati) > MAX_GIORNI_STIMATI:
            return non_disponibile(asset, f"funding mancante per {len(stimati)} giorni della settimana", side, now)
        controlli.append("funding stimato per " + ", ".join(f"{d:%d/%m}" for d in stimati))

    fp, per_pay = _proj(now, week, closed, pays)
    fp24, _ = _proj(now - pd.Timedelta(hours=24), week, closed, pays)
    if fp is None:
        return non_disponibile(asset, "pagamenti di funding insufficienti", side, now)
    fund7_now = float(ffun.fillna(0).iloc[-7:].mean())       # quello che W3.2 legge oggi (weekly.evaluate)

    # ---- flusso
    pf = feats["pf14z"].dropna()
    if len(pf) < 2:
        return non_disponibile(asset, "flusso dei futures (pf14z) mancante", side, now)
    if pf.index[-1] < D - pd.Timedelta(days=MAX_AGE_FLOW_D):
        return non_disponibile(asset, f"flusso dei futures fermo al {pf.index[-1].date()}", side, now)
    lf = live_flow(feats).dropna()
    flow_now = float(lf.iloc[-1]) if len(lf) else None
    flow_days = [S - pd.Timedelta(days=k) for k in (3, 2, 1)]
    last_pf = float(pf.iloc[-1])
    flow_est = sum(float(pf[d]) if d in pf.index else last_pf for d in flow_days) / 3
    flow_est24 = sum(float(pf[d]) if d in pf.index and d < pf.index[-1] else float(pf.iloc[-2]) for d in flow_days) / 3

    # ---- esito
    sg = 1 if side == "long" else -1
    thr = FUND_HOT if sg > 0 else FUND_COLD
    fok = fp > thr if sg > 0 else fp < thr
    flok = flow_est < 0 if sg > 0 else flow_est > 0
    prog = fp / thr
    prog24 = None if fp24 is None else fp24 / thr
    frase = classifica(prog, prog24, bool(fok), bool(flok))

    # ---- campioni solo mostrati e controlli di qualità
    live_v = live_t = None
    if live is not None and len(live.dropna()):
        lv = live.dropna().sort_index()
        lv = lv[lv.index <= now]
        if len(lv):
            live_v, live_t = float(lv.iloc[-1]), lv.index[-1]
            if now - live_t > pd.Timedelta(hours=MAX_AGE_LIVE_H):
                controlli.append(f"campione orario del funding vecchio ({live_t:%d/%m %H:%M} UTC)")
    if cz_flow_today is not None and not (-1 <= cz_flow_today <= 1):
        controlli.append(f"flusso di oggi fuori scala ({cz_flow_today}): scartato")
        cz_flow_today = None
    if len(pays) >= 2 and pays.iloc[-1] == pays.iloc[-2]:
        controlli.append("ultimo pagamento 8h identico al precedente (possibile valore provvisorio)")
    if prog > 3 or prog < -6:
        controlli.append(f"stima del funding insolita (progresso {prog:+.2f})")

    return {
        "asset": asset, "disponibile": True, "stato": frase, "motivo": None, "side": side,
        "asof": str(now), "domenica": str(S.date()), "nota": NOTA,
        "funding": {"soglia_giorno": thr, "fund7_ora": _f(fund7_now), "stima_domenica": _f(fp), "stima_24h_prima": _f(fp24),
                    "media_ultimi_3_pagamenti_8h": _f(per_pay), "metodo": "pagamenti 8h",
                    "ultimo_pagamento_t": str(pays.index.max()) if len(pays) else None,
                    "ultimo_campione_orario": _f(live_v), "ultimo_campione_t": None if live_t is None else str(live_t),
                    "giorni_settimana": [[str(d.date()), _f(closed.get(d)) if d < D else None] for d in week]},
        "flusso": {"live_flow_ora": _f(flow_now), "stima_domenica": _f(flow_est), "stima_24h_prima": _f(flow_est24),
                   "ultimo_pf14z_giorno": str(pf.index[-1].date()), "oggi_parziale_coinalyze": _f(cz_flow_today)},
        "esito": {"funding_ok": bool(fok), "flusso_ok": bool(flok), "progresso_funding": _f(prog),
                  "progresso_24h_prima": _f(prog24), "frase": frase, "testo": STATI[frase]},
        "storia": storia(ffun, lf, D),
        "controlli": controlli,
    }


STORIA_GIORNI = 60          # giorni mostrati nel grafico della card (Posizioni): solo disegno


def storia(funding: pd.Series, flusso: pd.Series, oggi: pd.Timestamp, n: int = STORIA_GIORNI) -> dict:
    """Serie giornaliere per il grafico (22/12/2026): stesse definizioni di W3.2, fund7 = media 7 giorni del funding giornaliero,
    flusso = live_flow. Ultimi `n` giorni chiusi; None dove manca il dato."""
    f7 = funding.fillna(0).rolling(7).mean()
    f7 = f7[f7.index < oggi].iloc[-n:]
    return {"d": [str(t.date()) for t in f7.index], "fund7": [None if _f(v) is None else round(_f(v), 7) for v in f7],
            "flusso": [None if _f(flusso.get(t)) is None else round(_f(flusso.get(t)), 3) for t in f7.index]}


# ------------------------------------------------------------------------------------------------ lettura dei file di data/
def _csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, index_col=0, parse_dates=True)


def load(asset: str, data_dir=DATA_DIR, now=None) -> dict:
    """Legge i file di data/ per un asset. Ritorna gli argomenti di compute() o {"errore": motivo}."""
    data_dir, px = Path(data_dir), PREFIX[asset]
    need = {k: data_dir / f"{px}{k}.csv" for k in ("spot", "perp", "funding", "metrics")}
    miss = [p.name for p in list(need.values()) + [data_dir / "cz_funding_8h.csv"] if not p.exists()]
    if miss:
        return {"errore": "mancano " + ", ".join(miss)}
    d = {k: _csv(p) for k, p in need.items()}
    fng = data_dir / "fng.csv"
    d["fng"] = _csv(fng) if fng.exists() else pd.DataFrame(columns=["fng"])
    if "fng" not in d["fng"]:
        d["fng"] = pd.DataFrame(columns=["fng"])
    f = build_features(d)
    f = f[f["close"].notna()]
    cz = pd.read_csv(data_dir / "cz_funding_8h.csv", parse_dates=["time"]).set_index("time")
    pays = cz[asset].dropna() if asset in cz else pd.Series(dtype=float)
    pays.index = pays.index.round("h")
    pays = pays.groupby(level=0).last()
    out = {"feats": f, "pays": pays, "daily_raw": d["funding"]["funding"], "live": None, "cz_flow_today": None}
    lp = data_dir / "funding_live.csv"
    if lp.exists():
        lv = pd.read_csv(lp, parse_dates=["time"])
        lv = lv[lv["asset"] == asset].set_index("time")
        out["live"] = lv["binance"].dropna() if "binance" in lv else None
    cp = data_dir / "cz_daily.csv"       # solo BTC: il file non ha la colonna dell'asset (Coinalyze, perp Binance BTCUSDT)
    if asset == "BTC" and cp.exists() and now is not None:
        cd = pd.read_csv(cp, parse_dates=["date"])
        cd = cd[(cd["exchange"] == "binance") & (cd["date"] == pd.Timestamp(now).normalize())]
        if len(cd) and "flow" in cd and not pd.isna(cd["flow"].iloc[-1]):
            out["cz_flow_today"] = float(cd["flow"].iloc[-1])
    return out


def _side_from_state(data_dir: Path, asset: str) -> str | None:
    try:
        st = json.loads((Path(data_dir) / "state.json").read_text())
        w = st.get("weekly" if asset == "BTC" else "weekly_eth") or {}
    except Exception:  # noqa: BLE001
        return None
    return w.get("side") if w.get("status") in ("aperto", "uscita") and w.get("side") in ("long", "short") else None


def build(data_dir=DATA_DIR, sides: dict | None = None, now=None, assets=("BTC", "ETH"), verbose: bool = True) -> dict:
    """Campo `funding_ctx` del report: {"BTC": {...}, "ETH": {...}}. sides = {"BTC": "short", ...} dal giro (None = flat);
    senza `sides` si legge data/state.json. now = ora del giro (UTC, default adesso). Mai eccezioni."""
    now = pd.Timestamp.now(tz="UTC").tz_localize(None).floor("min") if now is None else pd.Timestamp(now)
    out = {}
    for a in assets:
        side = (sides or {}).get(a) if sides is not None else _side_from_state(data_dir, a)
        try:
            src = load(a, data_dir, now)
            r = non_disponibile(a, src["errore"], side, now) if "errore" in src else compute(a, side, now, **src)
        except Exception as e:  # noqa: BLE001
            r = non_disponibile(a, f"file non leggibili ({type(e).__name__}: {str(e)[:80]})", side, now)
        out[a] = r
        if verbose:
            if r["disponibile"]:
                print(f"[funding_ctx] {a} {r['side']}: {r['stato']} · fund7 domenica ≈ {r['funding']['stima_domenica']:.6f} "
                      f"(soglia {r['funding']['soglia_giorno']}) · flusso ≈ {r['flusso']['stima_domenica']:+.2f}"
                      + (f" · controlli: {'; '.join(r['controlli'])}" if r["controlli"] else ""))
            else:
                print(f"[funding_ctx] {a}: non disponibile ({r['motivo']})")
    return out
