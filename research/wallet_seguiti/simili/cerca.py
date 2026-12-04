"""Ricerca di wallet Hyperliquid simili al wallet di riferimento (research/wallet_seguiti/CRITERI.md, Parte 2).

Solo API pubblica di Hyperliquid (POST api.hyperliquid.xyz/info e classifica stats-data.hyperliquid.xyz, la stessa di
radar/scout.py). Nessuna lettura di Hyperdash, nessun avviso Telegram, nessuna scrittura fuori da questa cartella.
radar/scout.py è importato come libreria in sola lettura (Api con il throttle, points, index_of, max_dd, pnl_between).

Uso (dalla radice del repo):
    python research/wallet_seguiti/simili/cerca.py universo   # classifica -> universo.csv
    python research/wallet_seguiti/simili/cerca.py fase1      # portfolio dei prioritari -> dati/fase1.json
    python research/wallet_seguiti/simili/cerca.py fase2      # fills, posizioni -> dati/fase2.json
    python research/wallet_seguiti/simili/cerca.py finali     # ruolo e collegamenti dei primi in classifica
    python research/wallet_seguiti/simili/cerca.py rapporto   # profili.csv, dati/schede.json, dati/tabelle.md
    python research/wallet_seguiti/simili/cerca.py tutto
Le risposte grezze restano in cache/ (non versionata: decine di MB); i dati intermedi compatti in dati/.

APPROSSIMAZIONI DICHIARATE PRIMA DI GUARDARE CHI PASSA (scritte il 04/12/2026, prima del primo giro)
A0. Budget di chiamate. Dopo il pre-filtro sulla classifica restano migliaia di conti: si legge `portfolio` solo per i
    prioritari = unione dei primi 300 per risultato totale e dei primi 300 per risultato totale / valore del conto
    (le due grandezze che fanno salire nella classifica finale), più tutti gli indirizzi noti a radar/scout.py e il
    riferimento. Fase 2 (esecuzioni, posizioni) per chi passa i filtri 1, 2, 3, 4, 6 nella fase 1, al massimo 300
    nell'ordine della classifica finale. Chi resta fuori dal budget è contato a parte, non è "bocciato".
A0-bis (aggiunta dopo la fase 1 sui 559 prioritari, criteri invariati). Solo 7 prioritari superavano i filtri 1, 2,
    3, 4, 6: la priorità per risultato totale pesca soprattutto grandi detentori di HYPE spot. Per non far dipendere
    l'esito dalla priorità scelta in A0, la fase 1 (una chiamata `portfolio` a testa) è stata estesa a TUTTI i conti che
    passano il pre-filtro (`fase1 tutti`). Nessuna soglia è cambiata; il tetto di 300 per la fase 2 resta.
A1. Valore del conto = ultimo punto di `portfolio.allTime.accountValueHistory` (conto intero: perp + spot + tutti i DEX),
    lo stesso valore che mostra la classifica. Il valore del solo conto perp è riportato a parte.
A2. Storia = giorni dal primo punto di `portfolio.allTime` con valore o risultato diversi da zero. Le esecuzioni
    disponibili sono solo le ~10.000 più recenti, quindi "prima esecuzione disponibile" sottostimerebbe i conti attivi.
A3. Risultato totale = ultimo punto di `portfolio.allTime.pnlHistory`; risultato a 30 giorni = variazione del risultato
    nella finestra `month`, confrontata con −5% del valore A1.
A4. Calo massimo % = come radar/scout.py (indice time-weighted Modified Dietz, depositi/prelievi neutralizzati), ma su
    TUTTA la storia `allTime`, e il massimo con le finestre fitte `month` e `week`. I punti di `allTime` sono radi
    (circa settimanali): i cali dentro l'intervallo fra due punti non si vedono, il calo vero può essere maggiore.
    Calo massimo in dollari (per la classifica) = massima discesa picco-minimo della curva del risultato cumulato
    (`allTime`, e il massimo con `month` e `week`), partendo da zero; minimo tecnico 1% del valore del conto per non
    dividere per zero.
A5. Operazione = da posizione zero a posizione zero sulla stessa moneta perp (anche dei DEX HIP-3), ricostruita da
    `startPosition` delle esecuzioni; un'inversione long↔short chiude un'operazione e ne apre un'altra. Le esecuzioni
    spot non sono operazioni (se ne riporta il numero). Esecuzioni: `userFills` (le 2.000 più recenti, non aggregate);
    se non coprono 90 giorni, `userFillsByTime` in avanti da 90 giorni fa, al massimo 5 pagine (10.000 esecuzioni);
    se ancora non bastano si usa il solo tratto recente continuo e le aperture/mese si calcolano su quel tratto.
    Aperture al mese = aperture negli ultimi 90 giorni / 3 (o sul tratto coperto, riportato a 30 giorni).
    Durata mediana = mediana sulle operazioni attive negli ultimi 90 giorni (chiuse nella finestra oppure ancora
    aperte). Per quelle ancora aperte vale la durata fin qui; per quelle aperte prima della prima esecuzione disponibile
    vale il tempo dalla prima esecuzione disponibile: in entrambi i casi un limite inferiore (prudente rispetto alla
    soglia "≥ 2 giorni"). Nessuna operazione attiva nei 90 giorni = filtro 5 non misurabile = non superato.
A5-bis (correzione di misura dopo il primo giro, soglie invariate). Il primo in classifica risultava avere
    un'operazione "ancora aperta" da 1.375 giorni ma nessuna posizione in `clearinghouseState` e nessuna esecuzione da
    oltre 90 giorni: la catena delle esecuzioni non vede certe chiusure (mercati chiusi/regolati, esecuzioni mancanti).
    Correzione: un'operazione è "ancora aperta" solo se la moneta è fra le posizioni attuali; altrimenti la chiusura non
    è osservata e l'operazione non conta fra le attive (colonna n_ops_ghost). Viceversa una posizione attuale senza
    esecuzioni disponibili conta come operazione aperta prima dei dati (durata ≥ tempo dalla prima esecuzione
    disponibile, e comunque ≥ 90 giorni se non ci sono esecuzioni nella finestra).
A6. Volume mensile = `portfolio.month.vlm` / valore A1 (nel pre-filtro: volume `month` della classifica / valore).
A7. Leva effettiva = somma dei valori assoluti delle posizioni su tutti i DEX perp / valore del conto perp
    (`clearinghouseState`, come scout.cross_check): è la misura più severa. La leva sul conto intero è riportata a parte.
    Conto perp a zero con esposizione zero = leva 0.
A8. Vault = indirizzo nell'elenco pubblico dei vault. Per i soli primi 20 della classifica finale (userRole pesa 60):
    `userRole` deve essere "user" (un sub-account passa solo se il master non è il riferimento) e il registro
    depositi/trasferimenti non deve avere controparti in comune con il riferimento né il riferimento stesso.
A8-bis (correzione di misura dopo il primo giro, soglie dei criteri invariate). La regola "nessuna controparte in
    comune" bocciava 15 finalisti su 20 per indirizzi di infrastruttura: il distributore del token MAX (presente in
    13 registri), l'indirizzo di sistema 0x2000…0000 (USDC verso HyperEVM), il ponte che accredita UETH (invia solo
    UETH, presente in 3 registri). Non sono legami fra persone. Regola corretta: una controparte comune conta solo se
    NON è infrastruttura; infrastruttura = indirizzo di sistema (0x2000…00xx, 0x2222…2222) oppure controparte di
    almeno 3 dei 21 registri letti (riferimento + 20 finalisti). Resta bocciato chi ha scambi diretti col riferimento
    o condivide una sua controparte propria. Le controparti di infrastruttura in comune restano elencate in dati/finali.json.
A9. Classifica finale = risultato totale A3 / calo massimo in dollari A4; a parità storia più lunga. La preferenza
    BTC/ETH long e short NON cambia l'ordine: è segnalata in ogni scheda (quota BTC/ETH del volume a 90 giorni,
    operazioni long e short su BTC/ETH), e si indica il primo in classifica che la soddisfa se non è fra i 5.
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import statistics
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
from radar import scout  # noqa: E402  (sola lettura)

CACHE, DATI = HERE / "cache", HERE / "dati"
REF = "0x2fcb6898d5a0623de19c3691904927685014c4d8"
DAY = 86400_000
# ---- criteri (CRITERI.md, Parte 2): non si toccano
MIN_VALUE, MIN_HIST, DD_MAX, M30_MIN = 250_000, 180, 0.25, -0.05
OPEN_MAX, DUR_MIN, TURN_MAX, LEV_MAX = 30, 2.0, 20.0, 3.0
# ---- budget (A0)
TOP_PNL, TOP_RATIO, MAX_F2, N_FINAL, MAX_PAGES, HUB_MIN = 300, 300, 300, 20, 5, 3
FILTERS = ["f1_valore", "f2_storia", "f3_risultato", "f4_calo", "f5_poche_mosse", "f6_volume", "f7_leva", "f8_vault_collegato"]


def jload(p: Path, default=None):
    try:
        if p.suffix == ".gz":
            return json.loads(gzip.decompress(p.read_bytes()))
        return json.loads(p.read_text())
    except Exception:  # noqa: BLE001
        return default


def jsave(p: Path, obj, indent=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    s = json.dumps(obj, indent=indent, separators=None if indent else (",", ":"))
    p.write_bytes(gzip.compress(s.encode()) if p.suffix == ".gz" else s.encode())


def run_info() -> dict:
    """Istante di riferimento fissato al primo giro (riproducibilità dei conti sulle finestre)."""
    p = DATI / "run.json"
    r = jload(p)
    if not r:
        r = {"now_ms": int(time.time() * 1000), "date": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())}
        jsave(p, r, 1)
    return r


def cached(api, kind: str, a: str, body: dict, weight: int, gz=False):
    p = CACHE / kind / f"{a}.json{'.gz' if gz else ''}"
    d = jload(p, "MISSING")
    if d == "MISSING":
        d = api.post(body, weight)
        jsave(p, d)
    return d


# ------------------------------------------------------------------ universo e pre-filtro (classifica)
def known_addresses() -> set[str]:
    out = set()
    for f in ("wallet_picks.json", "wallets_watch.json", "scout_track.json"):
        try:
            out |= set(re.findall(r"0x[0-9a-f]{40}", (ROOT / "data" / f).read_text().lower()))
        except OSError:
            pass
    return out


def fetch_static() -> tuple[list[dict], set[str]]:
    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / ".gitignore").write_text("*\n")
    out = []
    for name, url in (("leaderboard", scout.HL_API.replace("api.hyperliquid.xyz/info", "stats-data.hyperliquid.xyz/Mainnet/leaderboard")),
                      ("vaults", scout.VAULTS)):
        p = CACHE / f"{name}.json"
        if not p.exists():
            p.write_bytes(requests.get(url, timeout=120).content)
        out.append(json.loads(p.read_text()))
    rows = out[0].get("leaderboardRows", [])
    vset = {x["summary"]["vaultAddress"].lower() for x in out[1]}
    return rows, vset


def lb_row(r: dict) -> dict:
    w = {k: {kk: float(vv or 0) for kk, vv in d.items()} for k, d in r.get("windowPerformances", [])}
    av = float(r.get("accountValue") or 0)
    al, mo = w.get("allTime", {}), w.get("month", {})
    return {"address": r["ethAddress"].lower(), "display": r.get("displayName") or "", "value_lb": av, "pnl_all_lb": al.get("pnl", 0),
            "roi_all_lb": al.get("roi", 0), "pnl_month_lb": mo.get("pnl", 0), "vlm_month_lb": mo.get("vlm", 0),
            "pnl_week_lb": w.get("week", {}).get("pnl", 0), "pnl_day_lb": w.get("day", {}).get("pnl", 0),
            "turnover_lb": mo.get("vlm", 0) / av if av > 0 else None}


def prefilter(rows: list[dict], vset: set[str]) -> tuple[list[dict], dict]:
    """Condizioni necessarie dei filtri 1, 3, 6, 8 già leggibili dalla classifica."""
    rej = {"righe": len(rows), "f1_valore": 0, "f8_vault": 0, "f3_totale": 0, "f3_mese": 0, "f6_volume": 0}
    out = []
    for r in rows:
        c = lb_row(r)
        if c["address"] == REF:
            continue
        if c["value_lb"] < MIN_VALUE:
            rej["f1_valore"] += 1
        elif c["address"] in vset:
            rej["f8_vault"] += 1
        elif c["pnl_all_lb"] <= 0:
            rej["f3_totale"] += 1
        elif c["pnl_month_lb"] < M30_MIN * c["value_lb"]:
            rej["f3_mese"] += 1
        elif c["turnover_lb"] > TURN_MAX:
            rej["f6_volume"] += 1
        else:
            out.append(c)
    rej["passano"] = len(out)
    return out, rej


def universo() -> dict:
    rows, vset = fetch_static()
    surv, rej = prefilter(rows, vset)
    known = known_addresses()
    by_pnl = {c["address"] for c in sorted(surv, key=lambda c: -c["pnl_all_lb"])[:TOP_PNL]}
    by_ratio = {c["address"] for c in sorted(surv, key=lambda c: -c["pnl_all_lb"] / c["value_lb"])[:TOP_RATIO]}
    lbmap = {r["ethAddress"].lower(): lb_row(r) for r in rows}
    for c in surv:
        c["noto_scout"] = c["address"] in known
        c["priorita"] = "+".join(k for k, s in (("pnl", by_pnl), ("pnl/valore", by_ratio), ("noto", known)) if c["address"] in s)
    # i noti a scout entrano nella fase 1 anche se non passano il pre-filtro (l'esito si vede in profili.csv)
    extra = [dict(lbmap.get(a) or {"address": a, "display": "", "value_lb": None}, noto_scout=True, priorita="noto", fuori_prefiltro=True)
             for a in sorted(known) if a not in {c["address"] for c in surv} and a != REF]
    surv.sort(key=lambda c: -c["pnl_all_lb"])
    cols = ["address", "display", "value_lb", "pnl_all_lb", "roi_all_lb", "pnl_month_lb", "pnl_month_su_valore", "vlm_month_lb", "turnover_lb",
            "noto_scout", "priorita"]
    with open(HERE / "universo.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for c in surv:
            c["pnl_month_su_valore"] = c["pnl_month_lb"] / c["value_lb"]
            w.writerow([_fmt(c.get(k)) for k in cols])
    todo = [c for c in surv if c["priorita"]] + extra
    rej.update(prioritari=len([c for c in surv if c["priorita"]]), noti_fuori_prefiltro=len(extra),
               fuori_budget=len([c for c in surv if not c["priorita"]]))
    jsave(DATI / "universo.json", {"prefiltro": rej, "fase1": todo, "ref_lb": lbmap.get(REF)}, 1)
    print("[universo]", rej)
    return rej


def _fmt(x):
    if isinstance(x, float):
        return f"{x:.4f}" if abs(x) < 1000 else f"{x:.0f}"
    return "" if x is None else x


# ------------------------------------------------------------------ fase 1: portfolio
def dd_usd(series: list[float]) -> float:
    peak, dd = 0.0, 0.0   # la curva del risultato parte da zero
    for x in series:
        peak = max(peak, x)
        dd = max(dd, peak - x)
    return dd


def port_metrics(port, now_ms: int) -> dict:
    P = dict(port or [])
    pts = scout.points(P.get("allTime", {}))
    live = [p for p in pts if abs(p[1]) > 0 or abs(p[2]) > 0]
    if len(live) < 2:
        return {"ok": False}
    value, pnl_all = pts[-1][1], pts[-1][2]
    dds = [scout.max_dd(scout.index_of(pts))]
    ddu = [dd_usd([p[2] for p in pts])]
    wins = {}
    for w in ("month", "week"):
        p2 = scout.points(P.get(w, {}))
        wins[w] = p2
        if len(p2) >= 3:
            dds.append(scout.max_dd(scout.index_of(p2)))
            ddu.append(dd_usd([p[2] - p2[0][2] for p in p2]))
    mo = wins["month"]
    pnl30 = (mo[-1][2] - mo[0][2]) if len(mo) >= 2 else None
    vlm30 = float((P.get("month") or {}).get("vlm") or 0)
    floor = 0.01 * max(value, 0)
    d_usd = max(max(ddu), floor)
    pp = scout.points(P.get("perpAllTime", {}))
    return {"ok": True, "value": value, "pnl_all": pnl_all, "history_days": (now_ms - live[0][0]) / DAY, "pnl_30d": pnl30,
            "pnl_7d": (wins["week"][-1][2] - wins["week"][0][2]) if len(wins["week"]) >= 2 else None,
            "pnl_90d": scout.pnl_between(port, now_ms - 90 * DAY, now_ms), "pnl_365d": scout.pnl_between(port, now_ms - 365 * DAY, now_ms),
            "dd_pct": max(dds), "dd_pct_alltime": dds[0], "dd_usd": d_usd, "dd_usd_floor": max(ddu) < floor, "vlm_30d": vlm30,
            "turnover": vlm30 / value if value > 0 else None, "ratio": pnl_all / d_usd if d_usd > 0 else None,
            "perp_pnl_all": pp[-1][2] if pp else None, "perp_value_port": pp[-1][1] if pp else None, "n_points": len(pts),
            "max_value": max(p[1] for p in pts)}


def f1to6(m: dict) -> dict:
    """Esito dei filtri misurabili dal solo portfolio (True = superato)."""
    if not m.get("ok"):
        return {"f1_valore": False, "f2_storia": False, "f3_risultato": False, "f4_calo": False, "f6_volume": False}
    return {"f1_valore": m["value"] >= MIN_VALUE, "f2_storia": m["history_days"] >= MIN_HIST,
            "f3_risultato": m["pnl_all"] > 0 and m["pnl_30d"] is not None and m["pnl_30d"] >= M30_MIN * m["value"],
            "f4_calo": m["dd_pct"] <= DD_MAX, "f6_volume": m["turnover"] is not None and m["turnover"] <= TURN_MAX}


def fase1(api, tutti: bool = False) -> dict:
    now = run_info()["now_ms"]
    U = jload(DATI / "universo.json")
    out = {}
    todo = [{"address": REF, "priorita": "riferimento", **(U.get("ref_lb") or {})}] + U["fase1"]
    if tutti:   # A0-bis: tutto l'universo del pre-filtro
        have = {c["address"] for c in todo}
        with open(HERE / "universo.csv") as f:
            for r in csv.DictReader(f):
                if r["address"] not in have:
                    todo.append({"address": r["address"], "display": r["display"], "priorita": "estensione",
                                 **{k: float(r[k]) for k in ("value_lb", "pnl_all_lb", "pnl_month_lb", "vlm_month_lb") if r[k]}})
    for i, c in enumerate(todo):
        a = c["address"]
        try:
            port = cached(api, "port", a, {"type": "portfolio", "user": a}, 20)
        except Exception as e:  # noqa: BLE001
            print("[fase1] errore", a, repr(e))
            continue
        m = port_metrics(port, now)
        m.update(address=a, lb=c, esito=f1to6(m))
        out[a] = m
        if i % 50 == 0:
            print(f"[fase1] {i}/{len(todo)} chiamate {api.calls}", flush=True)
    jsave(DATI / "fase1.json", out, 1)
    return out


# ------------------------------------------------------------------ fase 2: esecuzioni, posizioni
def slim_fill(f: dict) -> list:
    return [int(f["time"]), f["coin"], f["side"], float(f["sz"]), float(f["px"]), float(f.get("startPosition") or 0), f.get("dir") or "",
            float(f.get("closedPnl") or 0), float(f.get("fee") or 0), f.get("tid")]


def fetch_fills(api, a: str, now_ms: int) -> dict:
    """A5: ultime 2.000 esecuzioni; se non coprono 90 giorni, pagine in avanti da 90 giorni fa (massimo MAX_PAGES)."""
    p = CACHE / "fills" / f"{a}.json.gz"
    d = jload(p)
    if d:
        return d
    t0 = now_ms - 90 * DAY
    rows = api.post({"type": "userFills", "user": a}, 20) or []
    api.log.append((time.time(), len(rows) // 20))
    last = [slim_fill(f) for f in rows]
    fills, complete, pages = {f[9]: f for f in last}, True, 1
    oldest = min((f[0] for f in last), default=now_ms)
    if len(rows) >= 2000 and oldest > t0:
        start, complete = t0, False
        while pages < 1 + MAX_PAGES:
            rows = api.post({"type": "userFillsByTime", "user": a, "startTime": start, "endTime": now_ms}, 20) or []
            api.log.append((time.time(), len(rows) // 20))
            pages += 1
            for f in rows:
                fills.setdefault(f.get("tid"), slim_fill(f))
            if len(rows) < 2000 or max(int(f["time"]) for f in rows) >= oldest:
                complete = True
                break
            start = max(int(f["time"]) for f in rows)
        if not complete:   # buco fra le pagine in avanti e le ultime 2.000: si tiene solo il tratto recente continuo
            fills = {f[9]: f for f in last}
    d = {"complete_90d": complete, "pages": pages, "fills": sorted(fills.values(), key=lambda f: (f[0], f[9] or 0))}
    jsave(p, d)
    return d


def is_spot(f: list) -> bool:
    return f[1].startswith("@") or "/" in f[1] or f[6] in ("Buy", "Sell", "Spot Dust Conversion")


def chain_order(fills: list[list]) -> list[list]:
    """Esecuzioni perp in ordine di tempo; dentro lo stesso millisecondo e la stessa moneta l'API non dà un ordine
    affidabile (il tid non è progressivo): si ricostruisce la catena con startPosition (ogni esecuzione parte da dove
    finisce la precedente); se la catena non si chiude, ordine per startPosition nel verso dell'esecuzione."""
    groups, pos = {}, {}
    for f in fills:
        if not is_spot(f):
            groups.setdefault((f[0], f[1]), []).append(f)
    out = []
    for (t, coin), g in sorted(groups.items(), key=lambda x: x[0]):
        if len(g) > 1:
            rest, seq, p = list(g), [], pos.get(coin)
            if p is None or not any(abs(f[5] - p) <= 1e-9 * max(abs(p), f[3], 1e-12) for f in rest):
                ends = [f[5] + (f[3] if f[2] == "B" else -f[3]) for f in rest]   # la prima è quella da cui nessun'altra arriva
                firsts = [f for f in rest if not any(abs(f[5] - e) <= 1e-9 * max(abs(e), f[3], 1e-12) for e in ends)]
                p = firsts[0][5] if firsts else None
            while rest and p is not None:
                nxt = next((f for f in rest if abs(f[5] - p) <= 1e-9 * max(abs(p), f[3], 1e-12)), None)
                if nxt is None:
                    break
                rest.remove(nxt)
                seq.append(nxt)
                p = nxt[5] + (nxt[3] if nxt[2] == "B" else -nxt[3])
            g = seq + sorted(rest, key=lambda f: f[5] if f[2] == "B" else -f[5])
        out += g
        pos[coin] = g[-1][5] + (g[-1][3] if g[-1][2] == "B" else -g[-1][3])
    return out


def operations(fills: list[list], now_ms: int) -> list[dict]:
    """Operazioni zero→zero per moneta perp. Ogni voce: coin, side (+1/−1), t_open (None se prima dei dati), t_close (None se aperta),
    ntl (volume in $ dell'operazione), pnl (closedPnl − commissioni)."""
    ops, cur = [], {}
    for f in chain_order(fills):
        t, coin, side, sz, px, start = f[0], f[1], f[2], f[3], f[4], f[5]
        end = start + (sz if side == "B" else -sz)
        eps = 1e-9 * max(abs(start), sz, 1e-12)
        o = cur.get(coin)
        if o is None:
            if abs(start) <= eps:
                o = {"coin": coin, "side": 1 if end > 0 else -1, "t_open": t, "t_close": None, "ntl": 0.0, "pnl": 0.0, "n": 0}
            else:   # aperta prima della prima esecuzione disponibile
                o = {"coin": coin, "side": 1 if start > 0 else -1, "t_open": None, "t_close": None, "ntl": 0.0, "pnl": 0.0, "n": 0}
            cur[coin] = o
            ops.append(o)
        o["ntl"] += sz * px
        o["pnl"] += f[7] - f[8]
        o["n"] += 1
        if abs(end) <= eps:
            o["t_close"] = t
            cur.pop(coin)
        elif abs(start) > eps and (start > 0) != (end > 0):   # inversione: chiude e riapre dall'altra parte
            o["t_close"] = t
            n = {"coin": coin, "side": 1 if end > 0 else -1, "t_open": t, "t_close": None, "ntl": 0.0, "pnl": 0.0, "n": 0}
            cur[coin] = n
            ops.append(n)
    return ops


def fill_metrics(d: dict, now_ms: int, pos_coins: set[str] | None = None) -> dict:
    fills = d["fills"]
    t0 = now_ms - 90 * DAY
    perp = [f for f in fills if not is_spot(f)]
    n_spot90 = sum(1 for f in fills if is_spot(f) and f[0] >= t0)
    t_min = min((f[0] for f in fills), default=None)
    cover_from = t0 if (d["complete_90d"] or (t_min is not None and t_min <= t0)) else t_min
    if t_min is not None and len(fills) < 2000:
        cover_from = t0
    cover_days = max((now_ms - cover_from) / DAY, 1 / 24) if cover_from else 90.0
    ops = operations(fills, now_ms)
    opened = [o for o in ops if o["t_open"] is not None and o["t_open"] >= max(t0, cover_from or t0)]
    ghost = 0
    if pos_coins is not None:   # A5-bis: "ancora aperta" lo decide clearinghouseState, non la sola catena delle esecuzioni
        keep = []
        for o in ops:
            if o["t_close"] is None and o["coin"] not in pos_coins:
                ghost += 1   # chiusura non osservata (mercato chiuso/regolato, esecuzioni mancanti): non è un'operazione attiva
            else:
                keep.append(o)
        ops = keep
        seen_open = {o["coin"] for o in ops if o["t_close"] is None}
        for c in sorted(pos_coins - seen_open):   # posizione aperta senza esecuzioni disponibili: aperta prima dei dati
            ops.append({"coin": c, "side": 0, "t_open": None, "t_close": None, "ntl": 0.0, "pnl": 0.0, "n": 0})
    active = [o for o in ops if o["t_close"] is None or o["t_close"] >= t0]
    durs = []
    t_lb = min(t_min, t0) if t_min is not None else t0   # senza esecuzioni note la posizione è almeno vecchia quanto la finestra
    for o in active:
        a = o["t_open"] if o["t_open"] is not None else (t_min if o["n"] else t_lb)
        b = o["t_close"] if o["t_close"] is not None else now_ms
        durs.append((b - a) / DAY)
    closed = [o for o in active if o["t_close"] is not None]
    p90 = [f for f in perp if f[0] >= t0]
    ntl = {}
    for f in p90:
        ntl[f[1]] = ntl.get(f[1], 0.0) + f[3] * f[4]
    tot = sum(ntl.values())
    be = [o for o in active if o["coin"] in ("BTC", "ETH")]
    open_ntl = {1: 0.0, -1: 0.0}
    for f in p90:
        if f[6].startswith("Open") or ">" in f[6]:
            s = 1 if ("Open Long" in f[6] or f[6].endswith("> Long")) else -1
            open_ntl[s] += f[3] * f[4]
    return {
        "n_fills_avail": len(fills), "n_fills_90d": len(p90), "n_spot_fills_90d": n_spot90, "complete_90d": d["complete_90d"],
        "cover_days": round(min(cover_days, 90.0), 1), "first_fill_avail": t_min,
        "openings_90d": len(opened), "openings_month": len(opened) / (min(cover_days, 90.0) / 30.0),
        "n_ops_active": len(active), "n_ops_closed": len(closed), "n_ops_open_now": len(active) - len(closed),
        "n_ops_open_before_data": sum(1 for o in active if o["t_open"] is None), "n_ops_ghost": ghost,
        "dur_median_days": statistics.median(durs) if durs else None,
        "dur_median_closed_days": statistics.median([(o["t_close"] - (o["t_open"] if o["t_open"] is not None else t_min)) / DAY for o in closed]) if closed else None,
        "win_rate_closed": (sum(1 for o in closed if o["pnl"] > 0) / len(closed)) if closed else None,
        "closed_pnl_90d": sum(f[7] - f[8] for f in p90), "vlm_perp_90d": tot,
        "coins_top": sorted(((c, round(v / tot, 3)) for c, v in ntl.items()), key=lambda x: -x[1])[:6] if tot > 0 else [],
        "n_coins_90d": len(ntl), "btc_eth_share": ((ntl.get("BTC", 0) + ntl.get("ETH", 0)) / tot) if tot > 0 else None,
        "btc_eth_ops_long": sum(1 for o in be if o["side"] > 0), "btc_eth_ops_short": sum(1 for o in be if o["side"] < 0),
        "ops_long": sum(1 for o in active if o["side"] > 0), "ops_short": sum(1 for o in active if o["side"] < 0),
        "open_ntl_long_share": (open_ntl[1] / (open_ntl[1] + open_ntl[-1])) if (open_ntl[1] + open_ntl[-1]) > 0 else None,
    }


def state(api, a: str, dexes: list[str]) -> dict:
    p = CACHE / "ch" / f"{a}.json"
    d = jload(p)
    if d:
        return d
    av, ntl, pos, net = 0.0, 0.0, [], 0.0
    for dx in dexes:
        cs = api.post({"type": "clearinghouseState", "user": a, **({"dex": dx} if dx else {})}, 2)
        if not cs:
            continue
        av += float(cs["marginSummary"]["accountValue"])
        for x in cs.get("assetPositions", []):
            q = x["position"]
            v = abs(float(q["positionValue"]))
            s = 1 if float(q["szi"]) > 0 else -1
            ntl += v
            net += s * v
            pos.append({"coin": q["coin"], "side": "long" if s > 0 else "short", "value": v, "entry": float(q.get("entryPx") or 0),
                        "upnl": float(q.get("unrealizedPnl") or 0), "lev_set": (q.get("leverage") or {}).get("value"),
                        "funding_since_open": -float((q.get("cumFunding") or {}).get("sinceOpen") or 0)})
    d = {"perp_value": av, "exposure": ntl, "net_exposure": net, "positions": sorted(pos, key=lambda x: -x["value"]), "ts": int(time.time() * 1000)}
    jsave(p, d)
    return d


def fase2(api) -> dict:
    now = run_info()["now_ms"]
    F1 = jload(DATI / "fase1.json")
    _, vset = fetch_static()
    ok = [m for m in F1.values() if m["address"] != REF and all(m["esito"].values())]
    ok.sort(key=lambda m: (-m["ratio"], -m["history_days"]))
    todo = [F1[REF]] + ok[:MAX_F2]
    dexes = [""] + [d["name"] for d in (cached(api, "meta", "perpDexs", {"type": "perpDexs"}, 20) or []) if d]
    out = jload(DATI / "fase2.json", {}) or {}
    for i, m in enumerate(todo):
        a = m["address"]
        if a in out:
            continue
        try:
            st = state(api, a, dexes)
            fm = fill_metrics(fetch_fills(api, a, now), now, {q["coin"] for q in st["positions"]})
        except Exception as e:  # noqa: BLE001
            print("[fase2] errore", a, repr(e))
            continue
        lev = st["exposure"] / st["perp_value"] if st["perp_value"] > 0 else (0.0 if st["exposure"] == 0 else float("inf"))
        r = {"address": a, **fm, "perp_value": st["perp_value"], "exposure": st["exposure"], "net_exposure": st["net_exposure"],
             "lev": lev, "lev_total": st["exposure"] / m["value"] if m["value"] > 0 else None, "positions": st["positions"][:12],
             "n_positions": len(st["positions"]), "is_vault": a in vset}
        r["esito"] = {
            "f5_poche_mosse": r["dur_median_days"] is not None and r["openings_month"] <= OPEN_MAX and r["dur_median_days"] >= DUR_MIN,
            "f7_leva": lev <= LEV_MAX, "f8_vault_collegato": not r["is_vault"]}
        out[a] = r
        if i % 10 == 0:
            print(f"[fase2] {i}/{len(todo)} chiamate {api.calls}", flush=True)
            jsave(DATI / "fase2.json", out, 1)
    jsave(DATI / "fase2.json", out, 1)
    jsave(DATI / "fase2_info.json", {"passano_fase1": len(ok), "profilati": len(todo) - 1, "fuori_budget_fase2": max(0, len(ok) - MAX_F2)}, 1)
    return out


# ------------------------------------------------------------------ finali: ruolo e collegamenti (A8)
def counterparties(ledger: list[dict], a: str) -> set[str]:
    out = set()
    for x in ledger or []:
        d = x.get("delta") or {}
        for k in ("user", "destination", "vault"):
            v = d.get(k)
            if isinstance(v, str) and v.startswith("0x") and v.lower() != a:
                out.add(v.lower())
    return out


def ranked(F1: dict, F2: dict) -> list[dict]:
    rows = []
    for a, r in F2.items():
        if a == REF:
            continue
        m = F1[a]
        if all(m["esito"].values()) and all(r["esito"].values()):
            rows.append({**m, **r, "esito": {**m["esito"], **r["esito"]}})
    rows.sort(key=lambda m: (-m["ratio"], -m["history_days"]))
    return rows


def is_system(a: str) -> bool:
    """Indirizzi di sistema di Hyperliquid (ponte HyperCore↔HyperEVM dei token: 0x2000…00xx, HYPE: 0x2222…2222)."""
    return a.startswith("0x20000000000000000000000000000000") or a == "0x" + "2" * 40


def finali(api) -> dict:
    F1, F2 = jload(DATI / "fase1.json"), jload(DATI / "fase2.json")
    led = cached(api, "ledger", REF, {"type": "userNonFundingLedgerUpdates", "user": REF, "startTime": 0}, 20)
    subs = cached(api, "subs", REF, {"type": "subAccounts", "user": REF}, 20) or []
    ref_cp = counterparties(led, REF) | {s.get("subAccountUser", "").lower() for s in subs if isinstance(s, dict)}
    ref_cp.discard("")
    top = ranked(F1, F2)[:N_FINAL]
    cps, roles = {REF: ref_cp}, {}
    for m in top:
        a = m["address"]
        roles[a] = cached(api, "role", a, {"type": "userRole", "user": a}, 60)
        cps[a] = counterparties(cached(api, "ledger", a, {"type": "userNonFundingLedgerUpdates", "user": a, "startTime": 0}, 20), a)
    # A8-bis: infrastruttura = indirizzi di sistema, oppure controparte di almeno HUB_MIN dei registri letti
    seen = {}
    for a, cp in cps.items():
        for v in cp:
            seen[v] = seen.get(v, 0) + 1
    infra = {v for v, n in seen.items() if n >= HUB_MIN or is_system(v)}
    ref_own = ref_cp - infra
    out = {"ref_controparti": sorted(ref_cp), "ref_controparti_proprie": sorted(ref_own),
           "infrastruttura": {v: seen[v] for v in sorted(infra & ref_cp)}, "registri_letti": len(cps), "wallet": {}}
    for m in top:
        a = m["address"]
        role, cp = roles[a], cps[a]
        shared = sorted(cp & (ref_own | {REF}))
        master = ((role or {}).get("data") or {}).get("master", "").lower()
        rl = (role or {}).get("role")
        ok = (rl == "user" or (rl == "subAccount" and master and master != REF and master not in ref_own)) and not shared and a not in ref_cp
        out["wallet"][a] = {"role": rl, "master": master or None, "controparti_comuni": shared,
                            "comuni_infrastruttura": sorted(cp & ref_cp & infra), "n_controparti": len(cp), "ok": ok}
    jsave(DATI / "finali.json", out, 1)
    return out


# ------------------------------------------------------------------ rapporto
def rapporto():
    now = run_info()
    U, F1, F2 = jload(DATI / "universo.json"), jload(DATI / "fase1.json"), jload(DATI / "fase2.json")
    FIN = jload(DATI / "finali.json", {"wallet": {}})
    info2 = jload(DATI / "fase2_info.json", {})
    rows = []
    for a, m in F1.items():
        r = F2.get(a, {})
        e = {**m["esito"], **(r.get("esito") or {})}
        fin = FIN["wallet"].get(a)
        if fin is not None:
            e["f8_vault_collegato"] = e.get("f8_vault_collegato", True) and fin["ok"]
        rows.append({**m, **r, "esito": e, "fin": fin})
    cols = ["address", "ruolo", "priorita", "display", "value", "perp_value", "pnl_all", "pnl_365d", "pnl_90d", "pnl_30d", "pnl_7d", "history_days",
            "dd_pct", "dd_usd", "ratio", "turnover", "openings_month", "dur_median_days", "n_ops_active", "n_fills_90d", "cover_days",
            "btc_eth_share", "btc_eth_ops_long", "btc_eth_ops_short", "ops_long", "ops_short", "lev", "lev_total", "n_positions"] + FILTERS + ["passa_tutti", "non_superati"]
    passing = [x for x in rows if x["address"] != REF and len(x["esito"]) == 8 and all(x["esito"].values())]
    passing.sort(key=lambda m: (-m["ratio"], -m["history_days"]))
    rank = {x["address"]: i + 1 for i, x in enumerate(passing)}
    verified = [x for x in passing if x.get("fin")]
    for x in rows:
        a = x["address"]
        x["ruolo"] = "riferimento" if a == REF else ("scelto" if rank.get(a, 99) <= 2 else "riserva" if rank.get(a, 99) <= 5 else (f"classifica {rank[a]}" if a in rank else ""))
        x["priorita"] = (x.get("lb") or {}).get("priorita", "")
        x["display"] = (x.get("lb") or {}).get("display", "")
        x["passa_tutti"] = a in rank or (a == REF and len(x["esito"]) == 8 and all(x["esito"].values()))
        x["non_superati"] = " ".join(k for k in FILTERS if x["esito"].get(k) is False)
    rows.sort(key=lambda x: (x["address"] != REF, rank.get(x["address"], 10**6), -(x.get("ratio") or 0)))
    with open(HERE / "profili.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for x in rows:
            w.writerow([("" if x["esito"].get(k) is None else ("si" if x["esito"][k] else "no")) if k in FILTERS else _fmt(x.get(k)) for k in cols])
    cand = [x for x in rows if x["address"] != REF]
    cnt = {k: sum(1 for x in cand if x["esito"].get(k) is False) for k in FILTERS}
    meas = {k: sum(1 for x in cand if x["esito"].get(k) is not None) for k in FILTERS}
    first = {k: 0 for k in FILTERS}
    for x in cand:
        for k in FILTERS:
            if x["esito"].get(k) is False:
                first[k] += 1
                break
    f2c = [x for x in cand if x["address"] in F2]
    near = sorted([x for x in f2c if sum(1 for k in FILTERS if x["esito"].get(k) is False) == 1], key=lambda m: -(m.get("ratio") or 0))[:10]
    pref = [x for x in passing if (x.get("btc_eth_share") or 0) > 0 and x["btc_eth_ops_long"] > 0 and x["btc_eth_ops_short"] > 0]
    S = {"run": now, "prefiltro": U["prefiltro"], "fase1_profilati": len(cand), "fase2": info2, "caduti_per_filtro": cnt, "misurati_per_filtro": meas,
         "primo_filtro_non_superato": first, "passano_tutti": len(passing), "verificati_a8": len(verified),
         "scelti": [x["address"] for x in passing[:2]], "riserve": [x["address"] for x in passing[2:5]],
         "primo_con_preferenza": pref[0]["address"] if pref else None, "rank_primo_con_preferenza": rank.get(pref[0]["address"]) if pref else None,
         "n_con_preferenza": len(pref), "ref_controparti": FIN.get("ref_controparti")}
    keep = ("address", "ruolo", "display", "value", "perp_value", "pnl_all", "pnl_365d", "pnl_90d", "pnl_30d", "pnl_7d", "history_days", "dd_pct",
            "dd_pct_alltime", "dd_usd", "dd_usd_floor", "ratio", "turnover", "vlm_30d", "openings_90d", "openings_month", "dur_median_days",
            "dur_median_closed_days", "n_ops_active", "n_ops_closed", "n_ops_open_now", "n_ops_open_before_data", "win_rate_closed", "closed_pnl_90d",
            "n_fills_90d", "n_spot_fills_90d", "cover_days", "complete_90d", "coins_top", "n_coins_90d", "btc_eth_share", "btc_eth_ops_long",
            "btc_eth_ops_short", "ops_long", "ops_short", "open_ntl_long_share", "lev", "lev_total", "exposure", "net_exposure", "positions",
            "n_positions", "esito", "fin", "non_superati", "perp_pnl_all", "max_value", "lb")
    S["schede"] = [{k: x.get(k) for k in keep} for x in [r for r in rows if r["address"] == REF] + passing[:12]]
    S["vicini"] = [{k: x.get(k) for k in keep} for x in near]
    S["preferenza"] = [{k: x.get(k) for k in keep} for x in pref[:5]]
    jsave(DATI / "schede.json", S, 1)
    # dati compatti delle esecuzioni dei primi (versionabili): riferimento + primi 5
    for a in [REF] + [x["address"] for x in passing[:5]]:
        d = jload(CACHE / "fills" / f"{a}.json.gz")
        if d:
            jsave(DATI / "fills" / f"{a}.json.gz", d)
    print(json.dumps({k: v for k, v in S.items() if k not in ("schede", "vicini", "preferenza")}, indent=1))
    return S


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tutto"
    api = scout.Api(1000)
    steps = {"universo": universo, "fase1": lambda: fase1(api, tutti="tutti" in sys.argv[2:] or cmd == "tutto"), "fase2": lambda: fase2(api), "finali": lambda: finali(api), "rapporto": rapporto}
    for k in (steps if cmd == "tutto" else [cmd]):
        steps[k]()
