"""Diario dei range (02/01/2027, richiesta dell'utente; base: la lettura dei range di Popeye, regole nostre). Scheda «Mercati» dello Scanner.

Annota ogni uscita da un range e ogni rientro alla chiusura dell'ora, PRIMA di sapere com'è andata, poi aggiunge l'esito. I bordi sono quelli di radar/mercati.range_ noti un'ora
prima dell'uscita e da lì non cambiano più. Criteri scritti prima di raccogliere: research/mercati/PREREG-DIARIO.md. Solo osservazione: nessun ordine, nessun avviso.

Un evento: uscita = prima chiusura oraria oltre un bordo, venendo da dentro; rientro = prima chiusura di nuovo dentro entro 7 giorni. Dal rientro si segue un'operazione di prova verso il
bordo opposto, con lo stop all'estremo toccato durante l'uscita; nella stessa candela vince lo stop; dopo 7 giorni si chiude al prezzo. Finché l'evento è aperto il mercato non ne apre altri."""
from __future__ import annotations
import numpy as np

ORA, G = 3_600_000, 86_400_000
ATTESA, COSTI, RITARDO_MAX = 168, .002, 6 * ORA          # ore; costi andata e ritorno (0,1% per lato); oltre 6 ore dall'evento la riga è «tardi» e non si conta
MIN_CASI, MIN_GIORNI = 100, 60                            # sotto questi numeri nessun giudizio


def nuovo(a: str, h, i: int, r: dict, sopra: bool, conta: bool) -> dict:
    return {"a": a, "v": "sopra" if sopra else "sotto", "alto": r["alto"], "basso": r["basso"], "dal": r["dal"], "t": int(h[i, 0]) + ORA, "px": float(h[i, 4]), "est": float(h[i, 2] if sopra else h[i, 3]),
            "x1": None, "x7": None, "r": None, "fine": None, "conta": conta}


def segui(e: dict, h, i: int) -> None:
    """Un'ora in più per un evento aperto."""
    t, ma, mi, c, su = int(h[i, 0]) + ORA, float(h[i, 2]), float(h[i, 3]), float(h[i, 4]), e["v"] == "sopra"
    if e["r"] is None:
        e["est"] = max(e["est"], ma) if su else min(e["est"], mi)
        if e["basso"] <= c <= e["alto"]: e["r"] = {"t": t, "px": c, "stop": e["est"], "ob": e["basso"] if su else e["alto"], "es": None, "tf": None, "x": None, "R": None}
        elif t - e["t"] >= ATTESA * ORA: e["fine"] = t
        return
    r = e["r"]; s = -1 if su else 1; tocca = ma >= r["stop"] if su else mi <= r["stop"]; arriva = mi <= r["ob"] if su else ma >= r["ob"]
    u = r["stop"] if tocca else r["ob"] if arriva else c if t - r["t"] >= ATTESA * ORA else None
    if u is None: return
    r["es"] = "stop" if tocca else "bordo" if arriva else "tempo"; r["tf"] = t; r["x"] = s * (u / r["px"] - 1) - COSTI; d = abs(r["stop"] / r["px"] - 1); r["R"] = r["x"] / d if d > 0 else None; e["fine"] = t


def scorri(a: str, h, dal: int, aperto: dict | None, range_, conta=lambda t: True) -> tuple[list, dict | None]:
    """Ore chiuse da `dal` in poi (inizio della candela, ms). Restituisce (eventi nuovi, evento ancora aperto). `h` ha le colonne di radar/mercati.py."""
    E = []; fermo = h[0, 0] if len(h) else 0
    for i in range(max(int(np.searchsorted(h[:, 0], dal)), 1), len(h)):
        if aperto: segui(aperto, h, i); aperto = None if aperto["fine"] else aperto; continue
        if h[i, 0] - h[i - 1, 0] != ORA: fermo = h[i, 0]; continue            # candela mancante: il range di un'ora fa non è noto
        c = h[i, 4]; w = h[max(0, i - 348):i]
        if not _oltre(w, c): continue
        r = range_(w, float(h[i - 1, 4]))
        if r["v"] in ("alto", "centro", "basso") and not r["basso"] <= c <= r["alto"]:
            aperto = nuovo(a, h, i, r, c > r["alto"], bool(conta(int(h[i, 0]) + ORA))); E.append(aperto)
    return E, aperto


def _oltre(w, c: float) -> bool:
    """Scarto veloce: una chiusura può uscire da un bordo (97° o 3° percentile) solo se è oltre quel percentile di almeno una delle finestre."""
    for n in (336, 240, 168, 120, 72):
        x = w[-n - 12:-12]
        if len(x) >= n and min((x[:, 2] >= c).sum(), (x[:, 3] <= c).sum()) <= .03 * n + 1: return True
    return False


def completa(e: dict, h) -> None:
    """Prezzo 24 ore e 7 giorni dopo l'uscita, nel verso dell'uscita, appena le candele ci sono."""
    for k, n in (("x1", 24), ("x7", 168)):
        if e[k] is None:
            i = int(np.searchsorted(h[:, 0], e["t"] + (n - 1) * ORA))
            if i < len(h) and h[i, 0] == e["t"] + (n - 1) * ORA: e[k] = (1 if e["v"] == "sopra" else -1) * (float(h[i, 4]) / e["px"] - 1)


def conto(E: list) -> dict:
    """Riepilogo di un gruppo di eventi: uscite (quante proseguono dopo 1 e 7 giorni, quanto) e rientri (quanti arrivano al bordo opposto, risultato netto)."""
    def q(v): return {"n": len(v), "su": sum(x > 0 for x in v), "m": sum(v) / len(v) if v else None}
    R = [e["r"] for e in E if e["r"] and e["r"]["es"]]
    return {"uscite": len(E), "x1": q([e["x1"] for e in E if e["x1"] is not None]), "x7": q([e["x7"] for e in E if e["x7"] is not None]), "rientri": sum(1 for e in E if e["r"]), "finiti": len(R),
            "bordo": sum(r["es"] == "bordo" for r in R), "r": q([r["x"] for r in R]), "giorni": len({e["t"] // G for e in E})}


# ---------------------------------------------------------------- dal vivo
def aggiorna(st: dict, H: dict, ora: int, range_, elenco, leggi=lambda nomi: {}) -> dict:
    """Porta il diario all'ultima ora chiusa. st = {avvio, visto: {moneta: inizio dell'ultima candela letta}, eventi}. `leggi` dà le candele delle monete uscite dall'elenco con righe ancora senza esito."""
    st.setdefault("avvio", ora); V, E = st.setdefault("visto", {}), st.setdefault("eventi", [])
    sosp = lambda e: (not e["fine"] or e["x7"] is None) and not e.get("persa")
    manca = sorted({e["a"] for e in E if sosp(e)} - set(H)); X = {**H, **(leggi(manca) if manca else {})}
    for a, h in X.items():
        if not len(h): continue
        aperto = next((e for e in E if e["a"] == a and not e["fine"] and not e.get("persa")), None); dal = V[a] + ORA if a in V else int(h[min(349, len(h) - 1), 0])      # prima volta: si ripassano le ore disponibili, solo per la mappa
        if aperto and h[0, 0] > dal: aperto["persa"] = True; aperto = None           # buco troppo lungo: l'esito non si può ricostruire
        if a not in H and not aperto: nuovi = []
        else: nuovi, _ = scorri(a, h, dal, aperto, range_, lambda t: a in elenco and t > st["avvio"] and ora - t <= RITARDO_MAX)
        E += nuovi; V[a] = int(h[-1, 0])
        for e in E:
            if e["a"] == a and e["x7"] is None: completa(e, h)
    for e in E:
        if sosp(e) and ora - e["t"] > 30 * G: e["persa"] = True
    st["eventi"] = [e for e in E if e["conta"] or ora - e["t"] < 40 * G]           # quelli che non si contano servono solo alla mappa degli ultimi 30 giorni
    st["visto"] = {a: t for a, t in V.items() if ora - t < 40 * G}; return st


def vista(st: dict, ora: int, storia: dict | None) -> dict:
    """Per la pagina: conti dal vivo, storia dello studio, ultimi 30 giorni di ogni mercato."""
    L = [e for e in st["eventi"] if e["t"] >= ora - 30 * G]; C = [e for e in st["eventi"] if e["conta"]]; m = {}
    for e in L: m.setdefault(e["a"], []).append({k: e[k] for k in ("v", "alto", "basso", "dal", "t", "px", "est", "fine")} | {"r": e["r"] and {k: e["r"][k] for k in ("t", "px", "es", "tf", "x")}, "x1": e["x1"], "x7": e["x7"]})
    return {"avvio": st["avvio"], "min": [MIN_CASI, MIN_GIORNI], "vivo": conto(C), "storia": storia, "eventi": m}
