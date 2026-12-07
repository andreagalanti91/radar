"""dwell_time · integrazione descrittiva di affidabilita_famiglie.json (Deviazione 3, RISULTATI.md): richiesta del coordinatore
DOPO il PREREG, solo descrittiva, nessun criterio. Per famiglia e asset, configurazione primaria C2, dal 01/02/2018:
- rotture = eventi di rottura classificati (accettate + rifiutate), quota rifiutate (rientro entro 12 ore);
- prosegue_1atr = quota delle rotture ACCETTATE che toccano L + 1 ATR nel verso della rottura prima di richiudere dal lato di
  partenza (barr_liv di motore.esiti), contro la mediana di 200 placebo (stessi spostamenti di motore.sposta, seme diverso) e p;
- testo breve per la legenda del Grafico.
Legge i livelli ricostruiti come esegui.py (stesse funzioni, stessi dati). Uso: python3 research/dwell_time/affidabilita.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

QUI = Path(__file__).resolve().parent
sys.path.insert(0, str(QUI))
import livelli_fam as LF  # noqa: E402
import motore as MO  # noqa: E402

N = MO.N_PLAC_DESCR


def quote(M):
    if M is None or len(M) == 0:
        return 0, np.nan, 0, np.nan
    M = M[M["config"] == MO.PRIMARIA]
    A = M[M["cls"] == "A"]["barr_liv"].dropna()
    n = int((M["cls"] != "").sum())
    rif = float((M["cls"] == "R").mean()) if n else np.nan
    return n, rif, len(A), (float((A == 1).mean()) if len(A) else np.nan)


def main() -> None:
    p = QUI / "affidabilita_famiglie.json"
    AF = json.loads(p.read_text())
    AF["definizione_rotture"] = ("rottura = chiusura oraria oltre il livello dopo 72 ore dallo stesso lato; rifiutata = rientro "
                                 "entro 12 ore; accettata = 24 ore consecutive oltre; prosegue = tocca il livello + 1 ATR "
                                 "giornaliero nel verso della rottura prima di richiudere dal lato di partenza (Deviazione 3).")
    for a in ("BTC", "ETH"):
        h = LF.carica_orario(a)
        G, Lv = LF.costruisci(a, h, salva=False)
        S = MO.serie(a, h, G)
        for f in LF.FAMIGLIE:
            lev, key, aref = MO.matrice(Lv, f, G)
            n, rif, nA, pr = quote(MO.misura(S, MO.eventi(S, lev), f, configs=(MO.PRIMARIA,)))
            pl = []
            for rep in range(N):
                rng = np.random.default_rng([MO.SEME, 200 + MO.FAM_ID[f], 0 if a == "BTC" else 1, rep])
                pl.append(quote(MO.misura(S, MO.eventi(S, MO.sposta(lev, key, aref, rng)), f, configs=(MO.PRIMARIA,)))[3])
            pl = np.array(pl, float)
            ge = np.where(np.isfinite(pl), pl >= pr, True) if np.isfinite(pr) else np.ones(N, bool)
            AF["famiglie"][f][a]["rotture"] = {
                "eventi_classificati": n, "rifiutate_pct": round(100 * rif, 1) if np.isfinite(rif) else None,
                "accettate": nA, "accettate_prosegue_1atr_pct": round(100 * pr, 1) if np.isfinite(pr) else None,
                "placebo_prosegue_1atr_pct_mediana": round(100 * float(np.nanmedian(pl)), 1),
                "p_prosegue_sopra_placebo": round((1 + int(ge.sum())) / (1 + N), 4)}
            print(a, f, AF["famiglie"][f][a]["rotture"], flush=True)
    ps = {(f, a, k): (b[a]["p_tenute_sopra_placebo"] if k == "tenute" else b[a]["rotture"]["p_prosegue_sopra_placebo"])
          for f, b in AF["famiglie"].items() for a in ("BTC", "ETH") for k in ("tenute", "prosegue")}
    h = MO.holm(ps)
    AF["nota_p"] = ("p grezzi per confronto (24 confronti descrittivi: 6 famiglie x 2 asset x tenute/proseguimento); p_holm "
                    "corretti su tutti e 24. 'meglio_del_caso' usa p_holm < 0,10 (regola fissata dopo aver visto i p grezzi: "
                    "Deviazione 3).")
    for f, b in AF["famiglie"].items():
        parti = []
        for a in ("BTC", "ETH"):
            t, r = b[a]["tutto"], b[a]["rotture"]
            b[a]["p_holm_tenute"], r["p_holm_prosegue"] = round(h[(f, a, "tenute")], 4), round(h[(f, a, "prosegue")], 4)
            parti.append(f"{a}: tiene {t['tenute_pct']:.0f}% (casuali {b[a]['placebo_tenute_pct_mediana']:.0f}%), "
                         f"rotture accettate che proseguono di 1 ATR {r['accettate_prosegue_1atr_pct']:.0f}% "
                         f"(casuali {r['placebo_prosegue_1atr_pct_mediana']:.0f}%)")
        meglio = any(h[(f, a, k)] < 0.10 for a in ("BTC", "ETH") for k in ("tenute", "prosegue"))
        b["meglio_del_caso"] = bool(meglio)
        b["frase"] = (f"{b['nome'][0].upper() + b['nome'][1:]}, dal 2018 · " + "; ".join(parti) + (
            ". In parte meglio di livelli casuali: resta una mappa, non un segnale." if meglio
            else ". Non più affidabile di un livello qualsiasi: è una mappa, non un segnale."))
    p.write_text(json.dumps(AF, ensure_ascii=False, indent=1, default=float) + "\n")


if __name__ == "__main__":
    main()
