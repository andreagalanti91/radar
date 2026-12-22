"""Flussi e deflussi spot delle crypto dello Scanner (richiesta dell'utente del 22/12/2026). SOLO CONTESTO.

Cosa misura: acquisti a mercato meno vendite a mercato su Binance spot, coppie USDT, in dollari. Non sono depositi e prelievi dagli exchange
e non coprono gli altri exchange. Nello studio research/flussi_spot (lezione 157) il flusso non ha dimostrato valore, né come strategia fra
monete né come filtro dei segnali: nessun effetto su W3.2, nessun avviso.

Monete: quelle dello Scanner quotate su Binance, completate fino a 200 con le più scambiate. Fuori stablecoin, oro e azioni tokenizzate (su
Binance finiscono con «B»: NVDAB, TSLAB…; le crypto con quella finale sono in CRYPTO_B).

Basso impatto: una lettura al giorno, dopo la mezzanotte UTC, dentro il giro orario esistente. Una richiesta per moneta (peso 2 su 6.000 al
minuto), solo giorni chiusi; gli altri giri usano data/flussi.json. Fonte: data-api.binance.vision (pubblica, senza chiave).
"""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://data-api.binance.vision/api/v3"
UA = {"User-Agent": "RadarSignal/1.0 (+https://github.com/andreagalanti91/radar)"}
FILE = "flussi.json"
GIORNI = 7
MASSIMO = 200
FUORI = frozenset("USDC FDUSD TUSD USDP DAI EUR AEUR EURI USDE USD1 XUSD BFUSD RLUSD USDS U PYUSD RWUSD GBP TRY PAXG XAUT WBTC WBETH BNSOL".split())
CRYPTO_B = frozenset("ARB BB BNB CKB DGB SHIB TRB YB".split())
MIN_COPERTURA = 0.8        # sotto l'80% delle monete lette la fotografia non si salva: resta quella di ieri
RIPROVA_S = 3 * 3600       # dopo un giro fallito si aspetta: niente richieste a ogni ora
NOTA = ("Acquisti meno vendite a mercato su Binance spot. Contesto, non segnale: nei test le vendite forti accompagnano la discesa, "
        "non la annunciano (lezione 157).")


def _get(path: str, params: dict | None = None):
    import requests
    r = requests.get(API + path, params=params, headers=UA, timeout=15)
    r.raise_for_status()
    return r.json()


def scegli(scanner: list[str], ticker: list[dict], massimo: int = MASSIMO) -> list[str]:
    """Monete dello Scanner con coppia USDT viva, poi le più scambiate nelle 24 ore fino a `massimo`."""
    # le coppie ritirate restano nell'elenco con l'ultimo volume: conta solo chi ha scambiato nelle ultime 24 ore
    vive = max((x.get("closeTime") or 0 for x in ticker), default=0) - 86_400_000
    vol = {x["symbol"][:-4]: float(x.get("quoteVolume") or 0) for x in ticker
           if str(x.get("symbol", "")).endswith("USDT") and (x.get("closeTime") or 0) >= vive}
    ci = [t for t in dict.fromkeys(scanner) if vol.get(t, 0) > 0]
    altre = [t for t in sorted(vol, key=vol.get, reverse=True) if vol[t] > 0 and t not in ci and t not in FUORI
             and (not t.endswith("B") or t in CRYPTO_B)]
    return ci + altre[:max(0, massimo - len(ci))]


def riga(t: str, k: list, fino: str) -> dict | None:
    """Da candele giornaliere Binance a flusso dell'ultimo giorno chiuso (`fino`) e dei 7 giorni; None se mancano giorni."""
    g = [(datetime.fromtimestamp(x[0] / 1000, timezone.utc).strftime("%Y-%m-%d"), float(x[1]), float(x[4]), float(x[7]), float(x[10])) for x in k]
    g = [x for x in g if x[0] <= fino][-GIORNI:]
    if len(g) < GIORNI or g[-1][0] != fino or g[-1][3] <= 0 or g[0][1] <= 0:
        return None
    netto = lambda r: sum(2 * x[4] - x[3] for x in r)
    vol = lambda r: sum(x[3] for x in r)
    return {"t": t, "n1": round(netto(g[-1:])), "v1": round(vol(g[-1:])), "p1": round((g[-1][2] / g[-1][1] - 1) * 100, 2),
            "n7": round(netto(g)), "v7": round(vol(g)), "p7": round((g[-1][2] / g[0][1] - 1) * 100, 2)}


def componi(righe: list[dict], attese: int, fino: str, ora: datetime) -> dict:
    tot = lambda c: sum(r[c] for r in righe)
    return {"giorno": fino, "calcolato": ora.strftime("%Y-%m-%dT%H:%MZ"), "n": len(righe), "attese": attese, "nota": NOTA,
            "tot": {f"n{k}": tot(f"n{k}") for k in (1, 7)} | {f"v{k}": tot(f"v{k}") for k in (1, 7)}
            | {f"fuori{k}": sum(r[f"n{k}"] < 0 for r in righe) for k in (1, 7)},
            "righe": sorted(righe, key=lambda r: r["n1"])}


def _leggi(p: Path) -> dict | None:
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else None
    except (OSError, ValueError):
        return None


def giro(scanner: dict | None, data_dir: Path, now: datetime | None = None, get=None, log=print) -> dict | None:
    """Fotografia del giorno chiuso ieri (UTC). Scarica al massimo una volta al giorno; se la rete non va resta l'ultima salvata."""
    get, now, p = get or _get, now or datetime.now(timezone.utc), Path(data_dir) / FILE
    fino, vecchio = (now - timedelta(days=1)).strftime("%Y-%m-%d"), _leggi(p)
    pub = lambda d: {k: v for k, v in d.items() if k != "tentativo"} if d and d.get("righe") else None
    if vecchio and (vecchio.get("giorno") == fino or now.timestamp() - (vecchio.get("tentativo") or 0) < RIPROVA_S):
        return pub(vecchio)
    monete = [r["t"] for r in (scanner or {}).get("righe") or [] if isinstance(r, dict) and r.get("t")]
    if not monete:
        return pub(vecchio)
    try:
        ci = scegli(monete, get("/ticker/24hr"))

        def una(t: str) -> dict | None:
            for i in range(2):
                try:
                    return riga(t, get("/klines", {"symbol": f"{t}USDT", "interval": "1d", "limit": GIORNI + 2}), fino)
                except Exception:  # noqa: BLE001 - una moneta non ferma le altre
                    if i == 0:
                        time.sleep(0.5)
            return None
        with ThreadPoolExecutor(6) as ex:
            righe = [r for r in ex.map(una, ci) if r]
        if not ci or len(righe) < MIN_COPERTURA * len(ci):
            raise RuntimeError(f"lette {len(righe)} monete su {len(ci)}")
        out = componi(righe, len(ci), fino, now)
        log(f"[flussi] {fino}: {len(righe)} monete su {len(ci)}")
    except Exception as e:  # noqa: BLE001 - fonte accessoria: mai un errore al giro
        log(f"[flussi] non aggiornati ({type(e).__name__}): resta {(vecchio or {}).get('giorno') or 'nessun dato'}")
        out = dict(vecchio or {}, tentativo=int(now.timestamp()))
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(p)
    return pub(out)
