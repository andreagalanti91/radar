"""Il mercato delle opzioni su BTC ed ETH per la pagina Opzioni (23/12/2026, revisione della sezione): costo delle opzioni, contratti aperti e
scambi delle 24 ore per prezzo d'esercizio, tutte le scadenze. Fonte: Deribit, dati pubblici senza chiave, tre chiamate per moneta a ogni giro.
Solo informazioni: nessun segnale, nessun avviso, le sette regole di radar/opzioni.py e W3.2 non cambiano. ETH è solo in lettura.

Limiti dichiarati: contratti aperti e scambi non dicono chi compra e chi vende (ogni contratto ha un compratore e un venditore)."""
from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import opex as X

UTC = timezone.utc
API = "https://www.deribit.com/api/v2/public/"
MONETE = ("BTC", "ETH")
FILE = "mercato.json"            # data/opex/mercato.json: ultimo dato buono, riscritto al più ogni SALVA_ORE
SALVA_ORE = 12
CARE, ECONOMICHE = 80, 20        # percentile della volatilità implicita nell'ultimo anno: sopra = care, sotto = economiche
ATTIVI_N = 5                     # contratti più scambiati mostrati
NUOVI_QUOTA = 0.01               # "più scambi che contratti aperti" solo se il contratto fa almeno l'1% degli scambi del giorno
GIORNI_COSTO = 30


def costo_pct(vol: float, giorni: float = GIORNI_COSTO) -> float:
    """Prezzo teorico di un'opzione al prezzo di mercato, in % del prezzo della moneta (Black, strike = termine)."""
    return round(100 * math.erf(vol / 100 * math.sqrt(giorni / 365) / 2 / math.sqrt(2)), 1)


def leggi_catena(moneta: str, get) -> tuple[list[dict], float]:
    """Contratti [{exp, strike, type, oi, vol, usd, iv, und, nome}] e prezzo indice. oi e vol (24 ore) in monete."""
    res = (get(API + "get_book_summary_by_currency", {"currency": moneta, "kind": "option"}) or {}).get("result") or []
    out, px = [], 0.0
    for x in res:
        p = X.parse_deribit_name(str(x.get("instrument_name", "")))
        if p is None:
            continue
        out.append({"exp": p[0], "strike": p[1], "type": p[2], "oi": X._f(x.get("open_interest")), "vol": X._f(x.get("volume")),
                    "usd": X._f(x.get("volume_usd")), "iv": X._f(x.get("mark_iv")) or None, "und": X._f(x.get("underlying_price")) or None})
        px = px or X._f(x.get("estimated_delivery_price"))
    if not out or px <= 0:
        raise RuntimeError(f"Deribit {moneta}: contratti o prezzo mancanti")
    return out, px


def costo(moneta: str, now: datetime, get) -> dict:
    """Volatilità implicita a 30 giorni (indice DVOL) di oggi contro l'ultimo anno, e quanto la moneta si è mossa davvero."""
    ms = lambda t: int(t.timestamp() * 1000)
    j = get(API + "get_volatility_index_data", {"currency": moneta, "start_timestamp": ms(now - timedelta(days=365)), "end_timestamp": ms(now),
                                                "resolution": "1D"})
    serie = [(int(r[0]), float(r[4])) for r in ((j or {}).get("result") or {}).get("data") or [] if X._f(r[4]) > 0]
    if len(serie) < 200:
        raise RuntimeError(f"Deribit {moneta}: storia della volatilità troppo corta ({len(serie)} giorni)")
    v = [x for _, x in serie]
    ora, media = v[-1], sum(v) / len(v)
    pctl = round(100 * sum(x < ora for x in v[:-1]) / (len(v) - 1))
    h = (get(API + "get_historical_volatility", {"currency": moneta}) or {}).get("result") or []
    g = lambda t: datetime.fromtimestamp(t / 1000, UTC).strftime("%Y-%m-%d")
    righe = serie[:-1][::-3][::-1] + serie[-1:]
    return {"ora": round(ora, 1), "media": round(media, 1), "min": round(min(v), 1), "max": round(max(v), 1), "pctl": pctl, "giorni": len(v),
            "stato": "care" if pctl >= CARE else "economiche" if pctl <= ECONOMICHE else "nella norma",
            "reale": round(X._f(h[-1][1]), 1) if h and X._f(h[-1][1]) > 0 else None,
            "costo_pct": costo_pct(ora), "costo_medio_pct": costo_pct(media), "serie": [[g(t), round(x, 1)] for t, x in righe]}


def _n(x: float) -> float | int:
    return round(x) if x >= 100 else round(x, 1)


def scadenza(cs: list[dict], e: datetime, px: float, now: datetime) -> dict | None:
    """Una scadenza: valore, put/call, massimo dolore, muri, movimento atteso e strike [prezzo, OI call, OI put, scambi call, scambi put]."""
    ch = X.chain_of(cs, e)
    s = X.summarize(ch, px)
    if s["oi_call"] + s["oi_put"] <= 0:
        return None
    vol: dict[float, list[float]] = {}
    for c in cs:
        if c["exp"] == e and c["vol"] > 0:
            vol.setdefault(c["strike"], [0.0, 0.0])[0 if c["type"] == "C" else 1] += c["vol"]
    v = X.vol_of(cs, e)
    vc, vp = (sum(x[i] for x in vol.values()) for i in (0, 1))
    righe = [[int(k) if k == int(k) else k, _n(a), _n(b), *(_n(x) for x in vol.get(k, (0.0, 0.0)))] for k, (a, b) in ch.items() if a + b > 0 or k in vol]
    return {"exp": e.isoformat(), "tipo": X.kind_of(e), "valore": s["notional"], "put_call": s["put_call"], "oi_call": _n(s["oi_call"]),
            "oi_put": _n(s["oi_put"]), "vol_call": _n(vc), "vol_put": _n(vp), "dolore": s["max_pain"], "muro_call": s["call_wall"],
            "muro_put": s["put_wall"], "iv": v["iv_atm"], "skew": v["skew"],
            "atteso_pct": X.mov_pct(v["iv_atm"], (e - now).total_seconds() / 86400), "strike": righe}


def mercato(cs: list[dict], px: float, now: datetime) -> dict:
    vivi = [c for c in cs if c["exp"] > now and c["strike"] > 0]
    somma = lambda k, t: sum(c[k] for c in vivi if c["type"] == t)  # noqa: E731
    oc, op, vc, vp = somma("oi", "C"), somma("oi", "P"), somma("vol", "C"), somma("vol", "P")
    if oc + op <= 0:
        raise RuntimeError("Deribit: nessun contratto aperto")
    att = sorted((c for c in vivi if c["vol"] > 0), key=lambda c: -c["vol"])[:ATTIVI_N]
    sc = [x for e in sorted({c["exp"] for c in vivi}) if (x := scadenza(vivi, e, px, now))]
    return {"prezzo": round(px, 2), "oi_call": round(oc), "oi_put": round(op), "vol_call": round(vc), "vol_put": round(vp),
            "put_call": round(op / oc, 2) if oc > 0 else None, "put_call_vol": round(vp / vc, 2) if vc > 0 else None,
            "valore": round((oc + op) * px), "valore_vol": round((vc + vp) * px),
            "attivi": [{"tipo": "call" if c["type"] == "C" else "put", "strike": c["strike"], "exp": c["exp"].isoformat(), "vol": _n(c["vol"]),
                        "aperti": _n(c["oi"]), "premi": round(c["usd"]), "nuovo": c["vol"] > c["oi"] and c["vol"] >= NUOVI_QUOTA * (vc + vp)} for c in att],
            "scadenze": sc}


def giro(data_dir: Path, now: datetime | None = None, get=None) -> dict | None:
    """Un giro orario. Una fonte giù lascia l'ultimo dato salvato con la sua ora (vecchio = True); senza nulla la moneta manca."""
    now, get = now or datetime.now(UTC), get or X._get
    f = Path(data_dir) / "opex" / FILE
    try:
        prima = json.loads(f.read_text())
    except (OSError, ValueError):
        prima = {}
    out, freschi = {}, 0
    for m in MONETE:
        old = prima.get(m) or {}
        try:
            cs, px = leggi_catena(m, get)
            d = mercato(cs, px, now) | {"ts": now.isoformat(timespec="minutes"), "vecchio": False}
            freschi += 1
        except Exception as e:  # noqa: BLE001
            print(f"[radar] mercato opzioni {m}: catena non letta ({e!r})")
            d = {k: v for k, v in old.items() if k != "costo"}
            if not d:
                continue
            d["vecchio"] = True
            d["scadenze"] = [s for s in d["scadenze"] if datetime.fromisoformat(s["exp"]) > now]
        try:
            d["costo"] = costo(m, now, get)
        except Exception as e:  # noqa: BLE001
            print(f"[radar] mercato opzioni {m}: costo non letto ({e!r})")
            d["costo"] = old.get("costo")
        out[m] = d
    if not out:
        return None
    ultimo = (prima.get("BTC") or {}).get("ts")
    if freschi == len(MONETE) and (not ultimo or now - datetime.fromisoformat(ultimo) >= timedelta(hours=SALVA_ORE)):
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, separators=(",", ":")) + "\n")
        tmp.replace(f)
    return out
