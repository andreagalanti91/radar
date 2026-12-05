"""Soglie d'allarme di W3.2 dal vivo (solo avviso: nessuna azione automatica, non cambia segnali né posizione).

Sullo storico dal vivo (dal primo trade reale W3 nel registro data/journal.json, altrimenti da weekly.LIVE_START):
- drawdown dell'equity della simulazione W3.2 (report["weekly"]["history"]: eq_dates/eq1, posizione aperta valutata
  alla chiusura giornaliera) dal suo massimo nel periodo;
- stop consecutivi: trade chiusi per trailing o stop iniziale IN PERDITA, contati dall'ultimo trade chiuso all'indietro.
Allarme se drawdown ≤ −15% o ≥ 2 stop consecutivi. Un solo avviso Telegram per evento (marker in data/state.json, chiave
"guard": scritto solo se Telegram conferma). Evento drawdown = massimo da cui si misura; evento stop = ultimo stop della serie.
Dal 05/12/2026 il messaggio è l'allarme unico a due livelli di radar/allarme.py (livello 1 «attenzione» = queste soglie;
livello 2 «fuori dal backtest» = radar/limiti.py): qui restano il calcolo (compute, check) e i marcatori (mark).
"""
from __future__ import annotations

import pandas as pd

from . import weekly

DD_ALARM = -15.0          # % dal massimo dell'equity dal vivo
STOPS_ALARM = 2           # stop consecutivi in perdita
STOP_REASONS = ("stop", "trail")


def live_start(journal: dict | None) -> str:
    """Primo ingresso reale W3 nel registro (strategia w2/w3), altrimenti LIVE_START."""
    days = []
    for t in (journal or {}).get("trades", []):
        if t.get("strategy") in ("w2", "w3"):
            for e in t.get("entries") or []:
                if e.get("time"):
                    days.append(str(e["time"])[:10])
    return min(days) if days else weekly.LIVE_START


def compute(wcur: dict, start: str) -> dict:
    h = (wcur or {}).get("history") or {}
    dates, eq = h.get("eq_dates") or [], h.get("eq1") or []
    s = pd.Series(eq, index=pd.to_datetime(dates), dtype=float).dropna()
    s = s[s.index >= pd.Timestamp(start)]
    out = {"since": start, "thresholds": {"dd_pct": DD_ALARM, "stops_in_a_row": STOPS_ALARM}, "dd_pct": None,
           "dd_max_pct": None, "peak_date": None, "stops_in_a_row": 0, "last_stop": None, "alarm": False, "why": []}
    if len(s):
        peak = s.cummax()
        out["dd_pct"] = round(float((s.iloc[-1] / peak.iloc[-1] - 1) * 100), 2)
        out["dd_max_pct"] = round(float((s / peak - 1).min() * 100), 2)
        out["peak_date"] = str(s.idxmax().date())        # massimo da cui si misura il drawdown attuale
        out["eq_date"] = str(s.index[-1].date())
    else:
        print(f"[guard] nessun dato di equity dal {start}: drawdown non calcolato")
    closed = [t for t in h.get("trades", []) if t.get("reason") != "open" and t.get("exit") and t["exit"] >= start]
    n, last = 0, None
    for t in reversed(closed):
        if t.get("reason") in STOP_REASONS and (t.get("pnl_pct") or 0) < 0:
            n += 1
            last = last or t["signal"]
        else:
            break
    out["stops_in_a_row"], out["last_stop"] = n, last
    if out["dd_pct"] is not None and out["dd_pct"] <= DD_ALARM:
        out["why"].append(f"equity {_pct(out['dd_pct'], 1)} dal massimo del {_gma(out['peak_date'])} (soglia {_pct(DD_ALARM, 0)})")
    if n >= STOPS_ALARM:
        out["why"].append(f"{n} stop consecutivi in perdita (ultimo: segnale del {_gma(last)}; soglia {STOPS_ALARM})")
    out["alarm"] = bool(out["why"])
    return out


def _pct(x: float, d: int) -> str:
    """−15,2%: virgola decimale e meno tipografico, come gli altri messaggi."""
    return f"{x:+.{d}f}%".replace(".", ",").replace("-", "−")


def _gma(day) -> str:
    """'2026-12-03' -> '03/12/2026'."""
    try:
        return pd.Timestamp(day).strftime("%d/%m/%Y")
    except Exception:  # noqa: BLE001
        return str(day)


def events(g: dict) -> list[str]:
    ev = []
    if g["dd_pct"] is not None and g["dd_pct"] <= DD_ALARM:
        ev.append(f"dd:{g['peak_date']}")
    if g["stops_in_a_row"] >= STOPS_ALARM:
        ev.append(f"stops:{g['last_stop']}")
    return ev


def state_key(asset: str = "BTC") -> str:
    return "guard" if asset == "BTC" else f"guard_{asset.lower()}"


def check(wcur: dict, st: dict, journal: dict | None = None, asset: str = "BTC") -> tuple[dict, list[str]]:
    """(stato, eventi nuovi) senza inviare nulla: il messaggio è l'allarme unico di radar/allarme.py, che marca gli eventi con
    mark() solo se Telegram conferma. Altri asset di W3.2 (ETH): stesse soglie sul loro storico, dal loro avvio dal vivo,
    chiave st["guard_eth"]."""
    g = compute(wcur, live_start(journal) if asset == "BTC" else weekly.ASSET_LIVE_START[asset])
    g["asset"] = asset
    gs = st.setdefault(state_key(asset), {})
    new = [e for e in events(g) if e not in gs.get("sent", [])]
    gs["last"] = {k: g[k] for k in ("dd_pct", "stops_in_a_row", "alarm")}
    print(f"[guard] {asset} dal {g['since']}: drawdown {g['dd_pct']}% (peggiore {g['dd_max_pct']}%), stop consecutivi "
          f"{g['stops_in_a_row']}, allarme {'SÌ' if g['alarm'] else 'no'}")
    return g, new


def mark(st: dict, asset: str, new: list[str]) -> None:
    gs = st.setdefault(state_key(asset), {})
    gs["sent"] = (list(gs.get("sent", [])) + list(new))[-20:]
