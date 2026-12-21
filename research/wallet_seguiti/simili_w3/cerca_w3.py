"""Conti con la strategia di Wallet 3 (criteri: CRITERI_W3.md, fissati prima di guardare i candidati).

Solo API pubblica di Hyperliquid: classifica pubblica (stats-data.hyperliquid.xyz, come ../simili/cerca.py) e
POST api.hyperliquid.xyz/info con la classe Api di radar/scout.py (budget di peso al minuto, attesa sui 429).
Ricostruzione delle operazioni: radar/seguiti.py, importato in sola lettura. Nessun avviso, nessuna scrittura fuori da
questa cartella e dalla cache (scratchpad, risposte grezze, non versionata).

Uso (dalla radice del repo):
    python research/wallet_seguiti/simili_w3/cerca_w3.py tutto
    python research/wallet_seguiti/simili_w3/cerca_w3.py universo|fase_b|fase_c0|fase_c|finali|rapporto
"""
from __future__ import annotations

import gzip
import json
import math
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from radar import scout, seguiti  # noqa: E402  (sola lettura)

CACHE = Path(os.environ.get("CERCA_W3_CACHE", "/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/cache"))
DATI = HERE / "dati"
W3 = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"
SEGUITI = {"0x2fcb6898d5a0623de19c3691904927685014c4d8", "0x1271bf72a18549ee6d2ea3ab7e5dd4ae1c4eb05f", W3}
DAY = scout.DAY
LB_URL = "https://stats-data.hyperliquid.xyz/Mainnet/leaderboard"
# ---- criteri (CRITERI_W3.md): non si toccano
P_VALUE, P_PNL_REL, P_VLM_MIN, P_VLM_MAX, P_MONTH, MAX_A = 300_000, 0.20, 0.3, 20.0, -0.10, 150
B_VALUE, B_HIST, B_DD, V_MIN = 300_000, 270, 0.35, 10_000
E_BE, E_MAKER = 0.30, 0.40
S_OPS_MIN, S_OPS_MAX, S_BE, S_SHORT, S_LONG, S_MAKER, S_ADD, S_DUR_MIN_H, S_DUR_MAX_H, S_LEV = 30, 600, 0.50, 0.40, 0.15, 0.60, 2.0, 6, 240, 5.0
MAX_PAGES, COPY_MIN = 6, 0.30
FILTRI_S = ["S1_operazioni", "S2_btc_eth", "S3_long_short", "S4_maker", "S5_aggiunte", "S6_durata", "S7_leva"]

api = scout.Api(600)


# ------------------------------------------------------------------ utilità
def jload(p: Path, default=None):
    try:
        if p.suffix == ".gz":
            return json.loads(gzip.decompress(p.read_bytes()))
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return default


def jsave(p: Path, obj, indent=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    s = json.dumps(obj, indent=indent, separators=None if indent else (",", ":"), default=str)
    p.write_bytes(gzip.compress(s.encode()) if p.suffix == ".gz" else s.encode())


def cached(kind: str, key: str, body: dict, weight: int, gz=False):
    p = CACHE / kind / f"{key}.json{'.gz' if gz else ''}"
    d = jload(p, "MISSING")
    if d == "MISSING":
        d = api.post(body, weight)
        jsave(p, d)
    return d


def run_info() -> dict:
    p = DATI / "run.json"
    r = jload(p)
    if not r:
        r = {"now_ms": int(time.time() * 1000), "date": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
        jsave(p, r, 1)
    return r


def day(ms) -> str:
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------ fase A: classifica
def static():
    CACHE.mkdir(parents=True, exist_ok=True)
    out = []
    for name, url in (("leaderboard", LB_URL), ("vaults", scout.VAULTS)):
        p = CACHE / f"{name}.json"
        if not p.exists():
            p.write_bytes(requests.get(url, timeout=180).content)
        out.append(json.loads(p.read_text()))
    return out[0].get("leaderboardRows", []), {x["summary"]["vaultAddress"].lower() for x in out[1]}


def lb_row(r: dict) -> dict:
    w = {k: {kk: float(vv or 0) for kk, vv in d.items()} for k, d in r.get("windowPerformances", [])}
    av = float(r.get("accountValue") or 0)
    return {"address": r["ethAddress"].lower(), "display": r.get("displayName") or "", "value_lb": av,
            "pnl_all_lb": w.get("allTime", {}).get("pnl", 0), "roi_all_lb": w.get("allTime", {}).get("roi", 0),
            "pnl_month_lb": w.get("month", {}).get("pnl", 0), "vlm_month_lb": w.get("month", {}).get("vlm", 0)}


def esito_a(c: dict, vset: set) -> str | None:
    """Primo filtro della fase A non superato (None = superati tutti)."""
    v = c["value_lb"]
    if v < P_VALUE:
        return "P1_valore"
    if c["address"] in vset:
        return "vault"
    if c["pnl_all_lb"] <= 0 or c["pnl_all_lb"] < P_PNL_REL * v:
        return "P2_risultato"
    if not (P_VLM_MIN * v <= c["vlm_month_lb"] <= P_VLM_MAX * v):
        return "P3_attivita"
    if c["pnl_month_lb"] < P_MONTH * v:
        return "P4_mese"
    return None


def universo():
    rows, vset = static()
    cnt, surv, w3 = {"righe": len(rows)}, [], None
    for r in rows:
        c = lb_row(r)
        e = esito_a(c, vset)
        if c["address"] == W3:
            w3 = {**c, "esito_a": e}
        if c["address"] in SEGUITI:
            cnt["seguiti"] = cnt.get("seguiti", 0) + 1
            continue
        if e:
            cnt[e] = cnt.get(e, 0) + 1
        else:
            surv.append(c)
    surv.sort(key=lambda c: -c["pnl_all_lb"] / c["value_lb"])
    cnt["passano"] = len(surv)
    cnt["fuori_budget"] = max(0, len(surv) - MAX_A)
    jsave(DATI / "fase_a.json", {"conteggi": cnt, "w3_classifica": w3, "candidati": surv[:MAX_A], "fuori_budget": [c["address"] for c in surv[MAX_A:]]}, 1)
    log("[A]", cnt, "W3:", w3 and w3["esito_a"])


# ------------------------------------------------------------------ fase B: portfolio, rendimento ponderato
def twr_index(pts: list) -> list[float]:
    idx = [1.0]
    for (_, a0, p0), (_, _a1, p1) in zip(pts, pts[1:]):
        r = (p1 - p0) / a0 if a0 >= V_MIN else 0.0
        idx.append(idx[-1] * (1 + max(r, -0.99)))
    return idx


def at(pts: list, idx: list, t: int) -> float:
    k = 0
    for i, p in enumerate(pts):
        if p[0] <= t:
            k = i
    return idx[k]


def grid_returns(pts: list, idx: list, grid: list[int]) -> dict[int, float]:
    """Rendimento dell'indice fra due punti consecutivi della griglia, con chiave = inizio del periodo."""
    out, prev, pg = {}, None, None
    for g in grid:
        if g < pts[0][0] or g > pts[-1][0] + DAY:
            prev = None
            continue
        v = at(pts, idx, g)
        if prev is not None:
            out[pg] = v / prev - 1
        prev, pg = v, g
    return out


def weeks(t0: int, t1: int) -> list[int]:
    d = datetime.fromtimestamp(t0 / 1000, timezone.utc)
    g = int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp() * 1000)
    g += ((6 - datetime.fromtimestamp(g / 1000, timezone.utc).weekday()) % 7) * DAY   # domenica 00:00 UTC
    out = []
    while g <= t1:
        out.append(g)
        g += 7 * DAY
    return out


def month_ends(t0: int, t1: int) -> list[int]:
    d = datetime.fromtimestamp(t0 / 1000, timezone.utc)
    y, m, out = d.year, d.month, []
    while True:
        g = int(datetime(y, m, 1, tzinfo=timezone.utc).timestamp() * 1000)
        if g > t1:
            out.append(t1)
            break
        out.append(g)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def port_metrics(port, now_ms: int) -> dict:
    P = dict(port or [])
    pts_all = scout.points(P.get("allTime", {}))
    k0 = next((i for i, p in enumerate(pts_all) if p[1] >= V_MIN), None)
    if k0 is None or len(pts_all) - k0 < 3:
        return {"ok": False}
    pts = pts_all[k0:]
    idx = twr_index(pts)
    t0, t1 = pts[0][0], pts[-1][0]
    days = max((t1 - t0) / DAY, 1)
    mid = (t0 + t1) // 2
    i_mid = at(pts, idx, mid)
    dds = [scout.max_dd(idx)]
    for w in ("month", "week"):
        p2 = scout.points(P.get(w, {}))
        if len(p2) >= 3:
            dds.append(scout.max_dd(twr_index(p2)))
    tot = idx[-1] - 1
    ann = (1 + tot) ** (365 / days) - 1 if tot > -1 else -1
    me = grid_returns(pts, idx, month_ends(t0, t1))
    pp = scout.points(P.get("perpAllTime", {}))
    return {"ok": True, "value": pts[-1][1], "pnl_all": pts_all[-1][2], "perp_pnl_all": pp[-1][2] if pp else None,
            "max_value": max(p[1] for p in pts), "start": day(t0), "history_days": round(days, 1),
            "twr_total": tot, "twr_annual": ann, "twr_h1": i_mid - 1, "twr_h2": idx[-1] / i_mid - 1,
            "dd": max(dds), "dd_alltime": dds[0], "ratio": ann / max(max(dds), 0.01),
            "months_pos": sum(1 for v in me.values() if v > 0), "months_neg": sum(1 for v in me.values() if v < 0),
            "monthly": {day(k)[:7]: round(v, 4) for k, v in me.items()},
            "pnl_30d": scout.pnl_between(port, now_ms - 30 * DAY, now_ms), "pnl_365d": scout.pnl_between(port, now_ms - 365 * DAY, now_ms),
            "weekly": {str(k): v for k, v in grid_returns(pts, idx, weeks(t0, t1)).items()}}


def esito_b(m: dict) -> dict:
    if not m.get("ok"):
        return {"B1_valore": False, "B2_storia": False, "B3_meta": False, "B4_calo": False}
    return {"B1_valore": m["value"] >= B_VALUE, "B2_storia": m["history_days"] >= B_HIST,
            "B3_meta": m["twr_h1"] > 0 and m["twr_h2"] > 0, "B4_calo": m["dd"] <= B_DD}


def fase_b(tutti: bool = False):
    """tutti=True: estensione ai conti "fuori budget" della fase A (aggiunta dopo il primo giro, soglie invariate)."""
    now = run_info()["now_ms"]
    A = jload(DATI / "fase_a.json")
    out = {}
    todo = [W3] + [c["address"] for c in A["candidati"]] + (A["fuori_budget"] if tutti else [])
    for i, a in enumerate(todo):
        try:
            m = port_metrics(cached("port", a, {"type": "portfolio", "user": a}, 20, gz=True), now)
        except Exception as e:  # noqa: BLE001
            log("[B] errore", a, repr(e))
            continue
        m.update(address=a, esito_b=esito_b(m))
        out[a] = m
        if i % 25 == 0:
            log(f"[B] {i}/{len(todo)} chiamate {api.calls}")
    jsave(DATI / "fase_b.json", out)
    ok = [a for a, m in out.items() if a != W3 and all(m["esito_b"].values())]
    log("[B] passano", len(ok), "W3:", out.get(W3, {}).get("esito_b"))


# ------------------------------------------------------------------ fase C0: pre-esame sulle ultime 2.000 esecuzioni
def perp_stats(fills: list[dict], t_from: int) -> dict:
    vol, be, maker = 0.0, 0.0, 0.0
    for f in fills:
        if f["time"] < t_from or seguiti.mercato(f["coin"]) != "perp":
            continue
        n = seguiti._f(f["sz"]) * seguiti._f(f["px"])
        vol += n
        be += n if f["coin"] in ("BTC", "ETH") else 0
        maker += n if not f["crossed"] else 0
    return {"vol": vol, "be_share": be / vol if vol else None, "maker_share": maker / vol if vol else None}


def minute_keys(fills: list[dict], t_from: int) -> set:
    return {(f["coin"], f["side"], f["time"] // 60000) for f in fills if f["time"] >= t_from and seguiti.mercato(f["coin"]) == "perp"}


def overlap_w3(cand: list[dict], w3: list[dict], t_from: int) -> tuple[float | None, int]:
    """Quota delle esecuzioni di Wallet 3 (moneta, lato, minuto) con una corrispondente nel candidato, da t_from."""
    tmin = max(t_from, min((f["time"] for f in cand), default=t_from))
    kw = minute_keys(w3, tmin)
    if not kw:
        return None, 0
    hit = len(kw & minute_keys(cand, tmin))
    return hit / len(kw), len(kw)


def w3_fills(now: int) -> list[dict]:
    d = full_fills(W3, now)
    return d["fills"]


def fase_c0():
    now = run_info()["now_ms"]
    B = jload(DATI / "fase_b.json")
    todo = [a for a, m in B.items() if a != W3 and all(m["esito_b"].values())]
    todo.sort(key=lambda a: -B[a]["ratio"])
    w3f = w3_fills(now)
    out = {}
    for i, a in enumerate(todo):
        rows = cached("fills_last", a, {"type": "userFills", "user": a}, 20, gz=True) or []
        api.log.append((time.time(), len(rows) // 20))
        fills = [seguiti.normalizza(f, a) for f in rows]
        st = perp_stats(fills, 0)
        ov, nk = overlap_w3(fills, w3f, 0)
        st.update(n=len(fills), first=day(min(f["time"] for f in fills)) if fills else None, overlap_w3=ov, w3_keys=nk,
                  esito_c0={"E1_btc_eth": (st["be_share"] or 0) >= E_BE, "E2_maker": (st["maker_share"] or 0) >= E_MAKER})
        out[a] = st
        if i % 10 == 0:
            log(f"[C0] {i}/{len(todo)} chiamate {api.calls}")
    jsave(DATI / "fase_c0.json", out, 1)
    log("[C0] passano", sum(1 for x in out.values() if all(x["esito_c0"].values())), "di", len(out),
        "| sovrapposizione max", max(((x["overlap_w3"] or 0), a) for a, x in out.items()) if out else None)


# ------------------------------------------------------------------ fase C: 12 mesi di esecuzioni, posizioni
def full_fills(a: str, now: int) -> dict:
    p = CACHE / "fills365" / f"{a}.json.gz"
    d = jload(p)
    if d:
        return d
    t_from = now - 365 * DAY
    fills, complete = seguiti.raccogli_fills(api, a, t_from, MAX_PAGES)
    fills = seguiti.ordina(fills)
    d = {"complete": complete, "fills": fills, "first": fills[0]["time"] if fills else None}
    jsave(p, d)
    return d


_DEXES = None


def dexes() -> list[str]:
    global _DEXES
    if _DEXES is None:
        _DEXES = [""] + [d["name"] for d in (cached("meta", "perpDexs", {"type": "perpDexs"}, 20) or []) if d]
    return _DEXES


def state_light(a: str) -> dict:
    p = CACHE / "ch" / f"{a}.json"
    d = jload(p)
    if d:
        return d
    av, ntl, pos = 0.0, 0.0, []
    for dx in dexes():
        cs = api.post({"type": "clearinghouseState", "user": a, **({"dex": dx} if dx else {})}, 2) or {}
        av += seguiti._f((cs.get("marginSummary") or {}).get("accountValue"))
        for x in cs.get("assetPositions") or []:
            if seguiti._f(x["position"]["szi"]):
                q = seguiti.posizione(x["position"])
                ntl += q["valore"]
                pos.append(q)
    d = {"perp_value": av, "exposure": ntl, "positions": sorted(pos, key=lambda q: -q["valore"])}
    jsave(p, d)
    return d


def ops_metrics(fills: list[dict], t_from: int) -> dict:
    ops = seguiti.ricostruisci(fills)
    seguiti.marca_polvere(ops)
    closed = [o for o in ops if o["stato"] == "chiusa" and o["chiusa_ms"] >= t_from and not o.get("polvere")]
    n = len(closed)
    if not n:
        return {"n_closed": 0}
    net = [o["netto"] for o in closed]
    gains, losses = sum(x for x in net if x > 0), -sum(x for x in net if x < 0)
    tot = sum(net)
    top3 = sum(sorted(net, reverse=True)[:3])
    durs = [o["durata_ore"] for o in closed]
    adds = [o["n_aggiunte"] for o in closed]
    sh = sum(1 for o in closed if o["lato"] == "short")
    by_coin = {}
    for o in closed:
        by_coin[o["moneta"]] = by_coin.get(o["moneta"], 0.0) + o["netto"]
    shorts = [o for o in closed if o["lato"] == "short"]
    return {"n_closed": n, "n_short": sh, "n_long": n - sh, "short_share": sh / n, "long_share": (n - sh) / n,
            "win_rate": sum(1 for x in net if x > 0) / n, "win_rate_short": (sum(1 for o in shorts if o["netto"] > 0) / len(shorts)) if shorts else None,
            "profit_factor": gains / losses if losses > 0 else None, "net_closed": tot, "top3_share": top3 / tot if tot > 0 else None,
            "adds_mean": statistics.mean(adds), "adds_max": max(adds), "dur_median_h": statistics.median(durs), "dur_mean_h": statistics.mean(durs),
            "be_result_share": (by_coin.get("BTC", 0) + by_coin.get("ETH", 0)) / tot if tot > 0 else None,
            "coins_result": sorted(((c, round(v)) for c, v in by_coin.items()), key=lambda x: -x[1])[:8],
            "hip3_ops": sum(1 for o in closed if o["dex"]), "n_open_ops": sum(1 for o in ops if o["stato"] == "aperta"),
            "worst": round(min(net)), "best": round(max(net))}


def c_metrics(a: str, now: int, w3f: list[dict], value: float) -> dict:
    t_from = now - 365 * DAY
    d = full_fills(a, now)
    fills = d["fills"]
    cover_from = max(t_from, d["first"] or now) if not d["complete"] else t_from
    st = state_light(a)
    m = {"complete": d["complete"], "n_fills": len(fills), "cover_from": day(cover_from), "cover_days": round((now - cover_from) / DAY, 1),
         **perp_stats(fills, t_from), **ops_metrics(fills, t_from), "perp_value": st["perp_value"], "exposure": st["exposure"],
         "lev_total": st["exposure"] / value if value > 0 else None, "n_positions": len(st["positions"]),
         "positions": st["positions"][:12], "upnl_neg": sum(q["non_realizzato"] for q in st["positions"] if q["non_realizzato"] < 0),
         "n_pos_neg": sum(1 for q in st["positions"] if q["non_realizzato"] < 0)}
    if a != W3:
        m["overlap_w3"], m["w3_keys"] = overlap_w3(fills, w3f, t_from)
    return m


def esito_s(m: dict) -> dict:
    n = m.get("n_closed", 0)
    return {"S1_operazioni": S_OPS_MIN <= n <= S_OPS_MAX, "S2_btc_eth": (m.get("be_share") or 0) >= S_BE,
            "S3_long_short": n > 0 and m["short_share"] >= S_SHORT and m["long_share"] >= S_LONG,
            "S4_maker": (m.get("maker_share") or 0) >= S_MAKER, "S5_aggiunte": n > 0 and m["adds_mean"] >= S_ADD,
            "S6_durata": n > 0 and S_DUR_MIN_H <= m["dur_median_h"] <= S_DUR_MAX_H,
            "S7_leva": m.get("lev_total") is not None and m["lev_total"] <= S_LEV}


def fase_c(deadline_min: float = 20):
    now = run_info()["now_ms"]
    B, C0 = jload(DATI / "fase_b.json"), jload(DATI / "fase_c0.json")
    w3f = w3_fills(now)
    todo = [W3] + sorted([a for a, x in C0.items() if all(x["esito_c0"].values())], key=lambda a: -B[a]["ratio"])
    out = jload(DATI / "fase_c.json", {}) or {}
    t_start = time.time()
    for i, a in enumerate(todo):
        if a in out:
            continue
        if time.time() - t_start > deadline_min * 60:
            log("[C] tempo finito, restano", len(todo) - i)
            break
        try:
            m = c_metrics(a, now, w3f, B[a]["value"])
        except Exception as e:  # noqa: BLE001
            log("[C] errore", a, repr(e))
            continue
        m["esito_s"] = esito_s(m)
        out[a] = m
        jsave(DATI / "fase_c.json", out)
        log(f"[C] {i}/{len(todo)} {a[:10]} chiuse {m.get('n_closed')} passa {all(m['esito_s'].values())} chiamate {api.calls}")
    jsave(DATI / "fase_c.json", out)


# ------------------------------------------------------------------ classifica, finali
def ranked():
    B, C = jload(DATI / "fase_b.json"), jload(DATI / "fase_c.json")
    rows = []
    for a, c in C.items():
        if a == W3:
            continue
        miss = [k for k, v in c["esito_s"].items() if not v]
        copia = (c.get("overlap_w3") or 0) >= COPY_MIN
        rows.append({"address": a, "miss": miss, "copia": copia, **B[a], **c})
    full = sorted([r for r in rows if not r["miss"] and not r["copia"]], key=lambda r: (-r["ratio"], -r["history_days"]))
    one = sorted([r for r in rows if len(r["miss"]) == 1 and not r["copia"]], key=lambda r: (-r["ratio"], -r["history_days"]))
    return full, one, rows


def corr(x: dict, y: dict) -> tuple[float | None, int]:
    ks = sorted(set(x) & set(y))
    if len(ks) < 12:
        return None, len(ks)
    a, b = [x[k] for k in ks], [y[k] for k in ks]
    ma, mb = statistics.mean(a), statistics.mean(b)
    sa = math.sqrt(sum((v - ma) ** 2 for v in a))
    sb = math.sqrt(sum((v - mb) ** 2 for v in b))
    return (sum((u - ma) * (v - mb) for u, v in zip(a, b)) / (sa * sb) if sa and sb else None), len(ks)


def counterparties(ledger, a: str) -> set:
    out = set()
    for x in ledger or []:
        d = x.get("delta") or {}
        for k in ("user", "destination", "vault"):
            v = d.get(k)
            if isinstance(v, str) and v.startswith("0x") and v.lower() != a:
                out.add(v.lower())
    return out


def is_system(a: str) -> bool:
    return a.startswith("0x20000000000000000000000000000000") or a == "0x" + "2" * 40


def finali():
    full, one = ranked()[:2]
    picks = full[:5]
    reserves = one[:3] if len(full) < 5 else full[5:8]
    B = jload(DATI / "fase_b.json")
    w3cp = counterparties(cached("ledger", W3, {"type": "userNonFundingLedgerUpdates", "user": W3, "startTime": 0}, 20), W3)
    w3subs = cached("subs", W3, {"type": "subAccounts", "user": W3}, 20) or []
    w3cp |= {s.get("subAccountUser", "").lower() for s in w3subs if isinstance(s, dict)}
    out = {"w3_controparti": len(w3cp), "w3_subaccount": [s.get("subAccountUser") for s in w3subs if isinstance(s, dict)], "wallet": {}}
    for r in [{"address": W3}] + picks + reserves:
        a = r["address"]
        st = seguiti.raccogli_stato(api, a, dexes())
        info = {"posizioni": st["posizioni"], "ordini": st["ordini"], "n_ordini": len(st["ordini"]),
                "n_ordini_limite": sum(1 for o in st["ordini"] if o["tipo"] == "limite"),
                "valore_ordini": round(sum(o["valore"] for o in st["ordini"])), "per_dex": st["per_dex"]}
        if a != W3:
            role = cached("role", a, {"type": "userRole", "user": a}, 60)
            cp = counterparties(cached("ledger", a, {"type": "userNonFundingLedgerUpdates", "user": a, "startTime": 0}, 20), a)
            shared = sorted(v for v in (cp & (w3cp | {W3})) if not is_system(v))
            info.update(role=role, controparti_comuni_w3=shared, n_controparti=len(cp))
            info["corr_w3"], info["corr_weeks"] = corr(B[a]["weekly"], B[W3]["weekly"])
        out["wallet"][a] = info
        log("[finali]", a[:10], "ordini", info["n_ordini"], "corr", info.get("corr_w3"))
    out["scelti"] = [r["address"] for r in picks]
    out["riserve"] = [r["address"] for r in reserves]
    out["riserve_tipo"] = "manca un filtro di stile" if len(full) < 5 else "classifica 6-8"
    jsave(DATI / "finali.json", out, 1)


def rapporto():
    A, B, C0, C = (jload(DATI / f) for f in ("fase_a.json", "fase_b.json", "fase_c0.json", "fase_c.json"))
    full, one, rows = ranked()
    cnt_b = {}
    for a, m in B.items():
        if a == W3:
            continue
        k = next((k for k, v in m["esito_b"].items() if not v), "passano")
        cnt_b[k] = cnt_b.get(k, 0) + 1
    cnt_c0 = {}
    for a, x in C0.items():
        k = next((k for k, v in x["esito_c0"].items() if not v), "passano")
        cnt_c0[k] = cnt_c0.get(k, 0) + 1
    cnt_s = {k: sum(1 for r in rows if k in r["miss"]) for k in FILTRI_S}
    first_s = {}
    for r in rows:
        k = r["miss"][0] if r["miss"] else "passano"
        first_s[k] = first_s.get(k, 0) + 1
    S = {"run": run_info(), "fase_a": A["conteggi"], "w3_classifica": A["w3_classifica"], "fase_b_primo_non_superato": cnt_b,
         "fase_c0": cnt_c0, "fase_c_profilati": len(rows), "fase_c_non_superano": cnt_s, "fase_c_primo_non_superato": first_s,
         "passano_tutti": [r["address"] for r in full], "manca_uno": [(r["address"], r["miss"]) for r in one],
         "copie": [(r["address"], r["overlap_w3"]) for r in rows if r["copia"]],
         "overlap_max": sorted(((x.get("overlap_w3") or 0, a) for a, x in {**C0, **{k: v for k, v in C.items() if k != W3}}.items()), reverse=True)[:8],
         "w3": {**B[W3], **C[W3], "esito_b": B[W3]["esito_b"], "esito_s": C[W3]["esito_s"]}}
    keep = [k for k in rows[0].keys() if k not in ("weekly",)] if rows else []
    S["profili"] = [{k: r.get(k) for k in keep} for r in sorted(rows, key=lambda r: (len(r["miss"]), -r["ratio"]))]
    jsave(DATI / "rapporto.json", S, 1)
    print(json.dumps({k: v for k, v in S.items() if k not in ("profili", "w3")}, indent=1, default=str))



# ------------------------------------------------------------------ tabelle per SIMILI_W3.md
def _p(x, d=0):
    return "–" if x is None else f"{x * 100:+.{d}f}%".replace(".", ",") if x < 0 or d >= 0 else ""


def _pc(x, d=0):
    return "–" if x is None else f"{x * 100:.{d}f}%".replace(".", ",")


def _u(x):
    return "–" if x is None else f"{x:,.0f}".replace(",", ".")


def _n(x, d=1):
    return "–" if x is None else f"{x:.{d}f}".replace(".", ",")


def scheda(a: str, B: dict, C: dict, F: dict, ruolo: str) -> str:
    b, c, f = B[a], C[a], F["wallet"].get(a, {})
    pos = f.get("posizioni") or [{"moneta": q["moneta"], "lato": q["lato"], "valore": q["valore"], "non_realizzato": q["non_realizzato"]} for q in c["positions"]]
    pos_s = "; ".join(f"{q['moneta']} {q['lato']} {_u(q['valore'])} ({'+' if q['non_realizzato'] >= 0 else ''}{_u(q['non_realizzato'])})" for q in pos[:8]) or "nessuna"
    ords = f.get("ordini") or []
    by = {}
    for o in ords:
        k = (o["moneta"], o["lato"])
        by[k] = by.get(k, 0) + 1
    ord_s = ", ".join(f"{m} {l} ×{n}" for (m, l), n in sorted(by.items(), key=lambda x: -x[1])[:8])
    role = (f.get("role") or {}).get("role") if f else None
    mesi = b["monthly"]
    tx = [f"### {ruolo} · `{a}`",
          f"- Conto {_u(b['value'])} $ (conto perp {_u(c['perp_value'])}; massimo {_u(b['max_value'])}). Storia dal {b['start']} ({_n(b['history_days'], 0)} giorni). Risultato totale {_u(b['pnl_all'])} $, perp {_u(b['perp_pnl_all'])} $; 365 g {_u(b['pnl_365d'])}; 30 g {_u(b['pnl_30d'])}.",
          f"- Rendimento ponderato {_pc(b['twr_total'])} totale, {_pc(b['twr_annual'])} annuo (prima metà {_pc(b['twr_h1'])}, seconda {_pc(b['twr_h2'])}). Calo massimo {_pc(b['dd'], 1)}. Rapporto {_n(b['ratio'], 2)}. Mesi positivi {b['months_pos']}, negativi {b['months_neg']}: " + ", ".join(f"{k} {_pc(v)}" for k, v in list(mesi.items())[-12:]) + ".",
          f"- Operazioni chiuse in 12 mesi {c.get('n_closed')} ({c.get('n_short')} short, {c.get('n_long')} long), vinte {_pc(c.get('win_rate'))} (short {_pc(c.get('win_rate_short'))}), profit factor {_n(c.get('profit_factor'))}, risultato delle chiuse {_u(c.get('net_closed'))} $, quota delle 3 migliori {_pc(c.get('top3_share'))}; migliore {_u(c.get('best'))}, peggiore {_u(c.get('worst'))}.",
          f"- Volume perp 12 m {_u(c.get('vol'))} $: BTC+ETH {_pc(c.get('be_share'))} del volume, {_pc(c.get('be_result_share'))} del risultato. Monete per risultato: " + ", ".join(f"{m} {_u(v)}" for m, v in c.get("coins_result", [])) + f". Operazioni HIP-3: {c.get('hip3_ops')}.",
          f"- Stile: maker {_pc(c.get('maker_share'))} del volume; aggiunte medie {_n(c.get('adds_mean'))} (massimo {c.get('adds_max')}); durata mediana {_n(c.get('dur_median_h'), 0)} h, media {_n((c.get('dur_mean_h') or 0) / 24)} giorni. Esecuzioni lette {c['n_fills']} dal {c['cover_from']}{'' if c['complete'] else ' (tratto parziale)'}.",
          f"- Oggi: {c['n_positions']} posizioni, leva sul conto intero {_n(c.get('lev_total'), 2)}; perdenti aperte {c['n_pos_neg']} per {_u(c['upnl_neg'])} $. Posizioni: {pos_s}. Ordini aperti {f.get('n_ordini', '–')} (limite {f.get('n_ordini_limite', '–')}, valore {_u(f.get('valore_ordini'))} $){': ' + ord_s if ord_s else ''}."]
    if a != W3:
        es = {**b["esito_b"], **c["esito_s"]}
        si = [k for k, v in c["esito_s"].items() if v]
        no = [k for k, v in c["esito_s"].items() if not v]
        tx.append(f"- Somiglianza con Wallet 3: coincide su {', '.join(si) or 'nulla'}; non coincide su {', '.join(no) or 'nulla'}. "
                  f"Correlazione dei rendimenti settimanali con Wallet 3 {_n(f.get('corr_w3'), 2)} su {f.get('corr_weeks', '–')} settimane. "
                  f"Esecuzioni di Wallet 3 nello stesso minuto (moneta e lato): {_pc(c.get('overlap_w3'), 1)}. Ruolo: {role or '–'}; controparti comuni con Wallet 3: {', '.join(f.get('controparti_comuni_w3') or []) or 'nessuna'}.")
        _ = es
    return "\n".join(tx)


def testo():
    B, C, F = jload(DATI / "fase_b.json"), jload(DATI / "fase_c.json"), jload(DATI / "finali.json", {"wallet": {}})
    full, one, rows = ranked()
    lines = ["| # | Indirizzo | Conto $ | Rend. pond. totale | annuo | Calo max | Rapporto | Op. chiuse | Vinte | PF | BTC+ETH vol | Short | Maker | Aggiunte medie | Durata mediana | Corr. sett. W3 |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    lst = [(W3, "W3")] + [(r["address"], str(i + 1)) for i, r in enumerate(full[:5])] + [(a, f"R{i + 1}") for i, a in enumerate(F.get("riserve", []))]
    for a, k in lst:
        b, c, f = B[a], C[a], F["wallet"].get(a, {})
        lines.append(f"| {k} | `{a}` | {_u(b['value'])} | {_pc(b['twr_total'])} | {_pc(b['twr_annual'])} | {_pc(b['dd'], 1)} | {_n(b['ratio'], 2)} | {c.get('n_closed')} | {_pc(c.get('win_rate'))} | "
                     f"{_n(c.get('profit_factor'))} | {_pc(c.get('be_share'))} | {_pc(c.get('short_share'))} | {_pc(c.get('maker_share'))} | {_n(c.get('adds_mean'))} | {_n(c.get('dur_median_h'), 0)} h | {_n(f.get('corr_w3'), 2) if a != W3 else '–'} |")
    out = "\n".join(lines) + "\n\n" + "\n\n".join(scheda(a, B, C, F, "Wallet 3 (riferimento)" if a == W3 else (f"{k} · " + ("riserva" if k.startswith("R") else "scelto"))) for a, k in lst)
    (DATI / "tabelle.md").write_text(out)
    print(out)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tutto"
    steps = {"universo": universo, "fase_b": lambda: fase_b("tutti" in sys.argv[2:] or cmd == "tutto"), "fase_c0": fase_c0, "fase_c": fase_c, "finali": finali, "rapporto": rapporto, "testo": testo}
    for k in (steps if cmd == "tutto" else [cmd]):
        log("==", k)
        steps[k]()
