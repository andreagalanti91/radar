"""«Strategia Popeye» sulla carta (29/12/2026): la range deviation di @SailorManCrypto, regola completa V5, su BTC ed ETH, range a 4h e 1h.
Regole, test e verdetto (respinta): research/popeye/. Richiesta dell'utente: girarla lo stesso, con avvisi Telegram «Strategia Popeye», e confrontarla con le
operazioni di Popeye (radar/popeye_dati/operazioni.json). Nessun ordine, nessun effetto su W3.2.

Ogni giro: candele spot da 15 minuti CHIUSE → avanza ordini e operazioni → cerca segnali nuovi → salva → invia gli avvisi. Un segnale visto al giro delle hh:mm
vale dalla candela da 15 minuti successiva; visto dopo 3 ore è perso. Ciò che è scritto non si ricalcola. Stato: data/popeye_carta.json (scrittura atomica).

Uso: python -m radar.popeye"""
from __future__ import annotations
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
from . import popeye_motore as M
from .range_carta import candele
from .telegram import esc, foot, head, msg, num, send, usd

FILE = Path(__file__).resolve().parents[1] / "data" / "popeye_carta.json"
ASSET, ORE, VAR = ("BTC", "ETH"), (4, 1), "V5"
CAP, RISCHIO, GIORNI = 10000.0, .01, 120
ETA_MAX, AVVISO_MAX = pd.Timedelta(hours=3), pd.Timedelta(hours=3)
TEMPI = ("t", "rientro", "attiva", "scade", "ingresso", "uscita", "letta")
NOTA = "Prova sulla carta, nessun ordine reale. Nel test 2025–26 la regola ha perso: −0,12R in media a operazione."


def prezzo(x):
    """Livelli di un ordine: sotto i 10.000 $ serve un decimale (lo stop può stare a pochi dollari)."""
    x = abs(x); return usd(x) if x >= 1e4 else "$" + f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")


def leggi(o): return None if o is None else {k: pd.Timestamp(v) if k in TEMPI and v else v for k, v in o.items()}


def scrivi(o): return None if o is None else {k: str(v) if k in TEMPI and v is not None else [[a, str(b)] for a, b in v] if k == "eventi" else v for k, v in o.items()}


def roma(t): return pd.Timestamp(t).tz_localize("UTC").tz_convert("Europe/Rome")


def quando(t): return f"{roma(t):%d/%m %H:%M}"


def rr(x): return f"{x:+.2f}R".replace(".", ",").replace("-", "−")


def avviso(o, asset, ore, eventi, ora):
    """Un messaggio per ordine e per giro: la prima riga è l'ultimo fatto, sotto i livelli che servono adesso."""
    lato = "LONG" if o["lato"] > 0 else "SHORT"; u = eventi[-1]; aperta = o["stato"] == "aperta"; ingresso = prezzo(o.get("prezzo", o["entra"]))
    fatto = {"ordine": f"ordine a {prezzo(o['entra'])}", "aperta": f"ingresso a {ingresso}", "meta": "metà range, metà posizione chiusa", "annullata": "ordine annullato"}
    if u == "chiusa": fatto["chiusa"] = f"chiusa {rr(o['r'])}"
    icona = ("🟢" if o["lato"] > 0 else "🔴") if u != "annullata" else "⚪"
    righe = [head(icona, "Strategia Popeye", f"{asset} {lato} · {fatto[u]}")]
    if len(eventi) > 1: righe.append("Nell'ultimo giro: " + ", ".join({"ordine": "ordine", "aperta": "ingresso", "meta": "metà range", "chiusa": "chiusura", "annullata": "annullamento"}[e] for e in eventi))
    if u == "ordine":
        righe += [f"Limite: <b>{prezzo(o['entra'])}</b>, valido fino al {quando(o['scade'])}", f"Stop: {prezzo(o['stop0'])}", f"Obiettivi: {prezzo(o['meta'])} (metà posizione, poi stop in pari) e {prezzo(o['basso'])}",
                  f"Rapporto: 1:{num(o['rr'], 1)} · range {ore}h {prezzo(min(abs(o['alto']), abs(o['basso'])))}–{prezzo(max(abs(o['alto']), abs(o['basso'])))}"]
    elif aperta: righe += [f"Stop: {prezzo(o['stop'])}" + (" (in pari)" if o["quota"] < 1 else ""), f"Obiettivo: {prezzo(o['basso'])}" + ("" if o["quota"] < 1 else f", prima {prezzo(o['meta'])}")]
    elif u == "chiusa": righe += [f"Motivo: {esc(o['motivo'])} a {prezzo(o['prezzo_uscita'])}", f"Ingresso: {ingresso} · {quando(o['ingresso'])}"]
    else: righe.append(f"Motivo: {esc(o['motivo'].removeprefix('annullato: '))}")
    return msg(*righe, f"<i>{NOTA}</i>", foot("popeye", "Popeye"))


def vuoto(): return dict(visto=None, ordine=None, persi=0, ignorati=0)


def pubblica(o, asset, ore):
    """Operazione finita, con i prezzi veri (nel motore il long è specchiato)."""
    c = dict(asset=asset, ore=ore, lato="long" if o["lato"] > 0 else "short", segnale=str(o["t"]), entra=abs(o.get("prezzo", o["entra"])), stop=abs(o["stop0"]), meta=abs(o["meta"]), obiettivo=abs(o["basso"]), rr=o["rr"], uscita=str(o["uscita"]), motivo=o["motivo"])
    if o["stato"] == "chiusa": c.update(ingresso=str(o["ingresso"]), prezzo_uscita=abs(o["prezzo_uscita"]), r=round(o["r"], 4), r_lordo=round(o["r_lordo"], 4))
    return c


def passo(st, S, d, asset, ore, ora, avvio):
    """Un giro su un asset e un timeframe. S = [short, long]; d = 15 minuti chiusi. Ritorna (operazioni finite, avvisi)."""
    finite, avvisi, libero = [], [], pd.Timestamp(st.get("libero") or avvio); o = leggi(st["ordine"])
    if o:
        prima = len(o["eventi"]); z = S[0] if o["lato"] < 0 else S[1]; i = z.t15.searchsorted(o["letta"]); fin = False
        while i < len(z.t15) and not fin: fin = M.passo(o, z.t15[i], z.o[i], z.h[i], z.l[i], z.c[i], ore); i += 1
        o["letta"] = z.t15[i - 1] + M.Q15 if i else o["letta"]; ev = [e[0] for e in o["eventi"][prima:]]
        if ev: avvisi.append(avviso(o, asset, ore, ev, ora))
        if fin: finite.append(o); libero = o["uscita"]; st["libero"] = str(libero); o = None
    visto = pd.Timestamp(st["visto"] or avvio); nuovi = sorted(((x["t"], k, x) for k, z in enumerate(S) for x in z.ordini(VAR, max(1, len(z.C) - 200))), key=lambda x: (x[0], x[1]))
    for t, k, x in nuovi:
        if t <= visto: continue
        st["visto"] = str(t)
        if o or M.attivo(t) < libero: st["ignorati"] += 1; continue
        if ora - t > ETA_MAX: st["persi"] += 1; continue
        o = M.nuovo(x); o["lato"] = S[k].s; o["attiva"] = max(o["attiva"], pd.Timestamp(ora).ceil(M.Q15)); o["scade"] = o["attiva"] + pd.Timedelta(hours=M.RETEST_ORE); o["letta"] = o["attiva"]
        avvisi.append(avviso(o, asset, ore, ["ordine"], ora))
    st["ordine"] = scrivi(o); return finite, avvisi


def livelli(S, ore):
    """Fotografia per la pagina: range di adesso, prezzo, trend di fondo, uscita in corso."""
    z = S[0]; r = z.range(len(z.C)); c = float(z.c[-1]); g = z.trend; out = dict(prezzo=c, trend=int(g.iloc[-1]) if len(g) else 0, alto=None, basso=None)
    if r: out.update(alto=r[0], basso=r[1])
    return out


def riassunto(C):
    v = [c["r"] for c in C]; e = p = CAP; calo = 0.0
    for x in v: e *= 1 + RISCHIO * x; p = max(p, e); calo = max(calo, 1 - e / p)
    return dict(operazioni=len(v), vinte=sum(x > 0 for x in v), r=round(sum(v), 2), conto=round(e, 2), calo=round(calo, 4))


def giro(S, ora, leggi_dati=None):
    ora = pd.Timestamp(ora); S = S or dict(versione=1, avvio=str(ora.floor("s")), variante=VAR, flussi={}, chiuse=[], annullate=[], avvisi=[], livelli={}); errori = []
    def rete(a): return candele(a, "15m", GIORNI * 96 + int((ora - ora.normalize()) / M.Q15), ora), candele(a, "1d", 260, ora).close
    def uno(a):
        try: d, g = (leggi_dati or rete)(a); return a, M.griglia(d[["open", "high", "low", "close", "q"]]), g
        except Exception as e: return a, e, None   # noqa: BLE001 - un asset che non risponde non ferma l'altro
    with ThreadPoolExecutor(2) as ex: dati = list(ex.map(uno, ASSET))
    for a, d, g in dati:
        if isinstance(d, Exception): errori.append(f"{a}: {type(d).__name__}"); continue
        for ore in ORE:
            k = f"{a}|{ore}"; z = [M.Serie(d, s, ore, g) for s in (-1, 1)]; f, av = passo(S["flussi"].setdefault(k, vuoto()), z, d, a, ore, ora, S["avvio"])
            for o in f: S["chiuse" if o["stato"] == "chiusa" else "annullate"].append(pubblica(o, a, ore))
            S["avvisi"] += [dict(t=str(ora), testo=x) for x in av]; S["livelli"][k] = livelli(z, ore)
    S["chiuse"].sort(key=lambda c: c["uscita"]); S["annullate"] = S["annullate"][-40:]; S["riepilogo"] = riassunto(S["chiuse"]); S["aggiornato"] = str(ora.floor("s")); S["errori"] = errori
    return S


def invia(S, ora, manda=send):
    """Avvisi in coda: chi non parte si riprova al giro dopo, oltre 3 ore si lascia cadere. Di notte (23–07) senza suono."""
    ora = pd.Timestamp(ora); resta = []; notte = not 7 <= roma(ora).hour < 23
    for a in S["avvisi"]:
        if ora - pd.Timestamp(a["t"]) > AVVISO_MAX: print("[popeye] avviso scaduto, non inviato"); continue
        if not manda(a["testo"], disable_notification=notte): resta.append(a)
    S["avvisi"] = resta


def salva(S, file):
    tmp = file.with_suffix(".tmp"); tmp.write_text(json.dumps(S, ensure_ascii=False, separators=(",", ":"), default=float), encoding="utf-8"); os.replace(tmp, file)


def main(file=FILE):
    t0 = time.time(); ora = pd.Timestamp.now("UTC").tz_localize(None); S = giro(json.loads(file.read_text(encoding="utf-8")) if file.exists() else None, ora)
    if not S["livelli"]: print("[popeye] nessun dato: stato non scritto", S["errori"]); return 1
    salva(S, file); invia(S, ora); salva(S, file); r = S["riepilogo"]
    print(f"[popeye] {r['operazioni']} chiuse, {rr(r['r'])}, conto {r['conto']:.0f} $ · " + " · ".join(f"{k}: {v['ordine']['stato'] if v['ordine'] else 'nessun ordine'}" for k, v in S["flussi"].items()))
    if S["errori"]: print("[popeye] non letti:", ", ".join(S["errori"]))
    print(f"[popeye] {time.time() - t0:.0f} s"); return 0


if __name__ == "__main__": sys.exit(main())
