"""Notizie che pesano (29/12/2026, richiesta dell'utente: «vanno tenute conto anche di queste notizie»): riquadro della pagina Infraday con l'ultima notizia di guerra o crisi, l'indice di
rischio geopolitico e il VIX. SOLO un avviso: nello studio (research/notizie_macro, ramo di ricerca, lezione 191) ridurre o fermare W3.2 e saltare i tocchi Dwell dopo uno shock non passa.

Indice: Caldara e Iacoviello, Geopolitical Risk (matteoiacoviello.com/gpr.htm), dagli articoli di giornale; esce il lunedì. Si scarica solo quando il dato salvato ha più di sette giorni, al
massimo una volta al giorno. Allarme = oltre media + 3 deviazioni dei 90 giorni prima, la soglia dello studio. xlrd serve solo al passo quotidiano."""
from __future__ import annotations
import io, json, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

URL, FILE, G, ORE_NOTIZIE, MAX_NOTIZIE = "https://www.matteoiacoviello.com/gpr_files/data_gpr_daily_recent.xls", "geopolitica.json", 86_400_000, 72, 2


def _leggi(data_dir) -> dict:
    try: return json.loads((Path(data_dir) / FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError): return {}


def soglia(v: list[float]) -> float:
    """Allarme per il giorno dopo l'ultimo di v: media + 3 deviazioni degli ultimi 90 giorni."""
    x = v[-90:]; m = sum(x) / len(x); return m + 3 * (sum((y - m) ** 2 for y in x) / (len(x) - 1)) ** .5


def serve(data_dir, ora: int) -> bool:
    s = _leggi(data_dir); g = lambda k: datetime.fromisoformat(s[k]).replace(tzinfo=timezone.utc).timestamp() * 1000 if s.get(k) else 0
    return ora - g("data") > 7 * G and ora - g("provato") >= G


def giro(data_dir, ora: int | None = None, get=None, leggi=None) -> dict | None:
    ora = ora or int(time.time() * 1000)
    if not serve(data_dir, ora): return None
    from .data import write_atomic
    f, s, oggi = Path(data_dir) / FILE, _leggi(data_dir), datetime.fromtimestamp(ora / 1000, timezone.utc).date().isoformat()
    try:
        if get is None:
            import requests
            get = requests.get
        if leggi is None:
            import pandas as pd
            leggi = lambda b: [(str(d.date()), float(v)) for d, v in pd.read_excel(io.BytesIO(b), engine="xlrd")[["date", "GPRD"]].dropna().itertuples(index=False)]
        r = get(URL, timeout=40); r.raise_for_status(); R = leggi(r.content)
        if len(R) < 91 or not 0 < R[-1][1] < 5000: raise ValueError("indice incompleto")
        s = {"data": R[-1][0], "indice": round(R[-1][1], 1), "soglia": round(soglia([v for _, v in R[:-1]]), 1)}
    except Exception as e:      # noqa: BLE001 - resta il dato di prima, con la sua data; si riprova domani
        print(f"[geopolitica] indice non aggiornato ({type(e).__name__})")
    write_atomic(f, json.dumps({**s, "provato": oggi}, ensure_ascii=False)); return s


def pesano(notizie: list[dict] | None, macro: dict | None, data_dir, ora: int) -> dict:
    """Blocco report["setup_dwell"]["pesano"]. Notizie di guerra o crisi delle ultime 72 ore, le più rilevanti; indice e VIX con la loro data, None se mancano."""
    da = datetime.fromtimestamp(ora / 1000, timezone.utc) - timedelta(hours=ORE_NOTIZIE); N = [n for n in notizie or [] if n.get("theme") == "geo" and datetime.fromisoformat(n["date"]) >= da]
    s = _leggi(data_dir); v = next((a for a in (macro or {}).get("assets") or [] if a.get("key") == "vix" and a.get("close") is not None), None)
    return {"notizie": [{k: n.get(k) for k in ("title", "link", "source", "date")} for n in sorted(N, key=lambda n: (-n.get("rel", 0), -datetime.fromisoformat(n["date"]).timestamp()))[:MAX_NOTIZIE]], "feed": bool(notizie),
            "indice": {k: s[k] for k in ("data", "indice", "soglia")} if s.get("data") else None, "vix": {"data": v.get("date"), "valore": v["close"]} if v else None}


if __name__ == "__main__":
    from .data import DATA_DIR
    if sys.argv[1:] == ["serve"]: sys.exit(0 if serve(DATA_DIR, int(time.time() * 1000)) else 1)
    giro(DATA_DIR)
