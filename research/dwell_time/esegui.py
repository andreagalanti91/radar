"""dwell_time · esecuzione della misura preregistrata (PREREG.md). Ordine fisso:
0. controlli (si ferma se uno fallisce): caso sintetico con esito noto, troncamento anti look-ahead dei livelli (12 giorni a caso
   per asset, tutte le famiglie e l'ATR), placebo a spostamento nullo = eventi reali;
1. misura reale: eventi, classi (C1–C4, Q), esiti -> risultati/eventi_reali.csv.gz, risultati/delta.csv;
2. placebo 1000 ripetizioni per famiglia (seme fisso) -> risultati/placebo.csv, risultati/placebo_distribuzioni.csv.gz;
3. trade di controllo dei costi + buy & hold + W3.2 com'è -> risultati/trade.csv;
4. criteri -> risultati/criteri.csv, risultati/risultati.json (famiglie_promosse: lo legge w32_dwell.py);
5. parte descrittiva (tenute, 200 placebo) -> risultati/descrittiva.csv, affidabilita_famiglie.json;
6. dicembre 2026 (eventi dal 15/11/2026, anche non classificati) -> risultati/dicembre_2026.csv; tabelle -> risultati/tabelle.md.
RISULTATI.md (testo e verdetto) si scrive a mano DOPO, dalle tabelle. Richiede dati/ prodotti da scarica.py e congela.py.
Uso: python3 research/dwell_time/esegui.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

QUI = Path(__file__).resolve().parent
RIS = QUI / "risultati"
sys.path.insert(0, str(QUI))
import livelli_fam as LF  # noqa: E402
import motore as MO  # noqa: E402

ASSET = ("BTC", "ETH")
FAM = tuple(LF.FAMIGLIE)
ALFA = 0.10
DAL_DICEMBRE = "2026-11-15"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ------------------------------------------------------------------------------------------------------------ controlli
def sintetico() -> list[str]:
    """Livello fisso 100, ATR 2: rottura accettata (30 ore oltre) e rottura rifiutata (5 ore). Esiti attesi a mano."""
    n = 600
    C = np.full(n, 99.0)
    C[100:130] = 101.0
    C[230:235] = 101.0
    t = pd.date_range("2020-01-01", periods=n, freq="h")
    S = MO.Serie("SINT", t, C, C.copy(), C.copy(), np.zeros(n + 1), np.zeros(n, dtype=int),
                 pd.DatetimeIndex([t[0].normalize()]), np.array([2.0]))
    lev = np.array([[100.0]])
    err = []
    ev = MO.eventi(S, lev, "rottura")
    if ev["t0"].tolist() != [100, 230] or ev["s"].tolist() != [1, 1]:
        return [f"sintetico: eventi {ev['t0'].tolist()} {ev['s'].tolist()} attesi [100, 230] [1, 1]"]
    cl = MO.classifica(S, ev)
    atteso = {"C1": (["A", ""], [123, -1]), "C2": (["A", "R"], [123, 235]), "C3": (["", ""], [-1, -1]),
              "C4": (["", "R"], [-1, 235]), "Q": (["", "R"], [-1, 302])}
    for c, (k, tc) in atteso.items():
        if list(cl[c][0]) != k or list(cl[c][1]) != tc:
            err.append(f"sintetico {c}: {list(cl[c][0])} {list(cl[c][1])} attesi {k} {tc}")
    M = MO.misura(S, ev, "LX")
    x = M[M["config"] == "C2"].sort_values("t0")
    r7, barr = x["r7"].to_numpy(), x["barr"].to_numpy()
    if not (np.isclose(r7[0], 99 / 101 - 1) and np.isclose(r7[1], 0.0) and barr[0] == 0.0 and barr[1] == -1.0):
        err.append(f"sintetico esiti: r7 {r7} barr {barr}")
    T = MO.tenute(S, lev, "LX")
    if T["esito"].tolist() != ["accettata", "indecisa"]:
        err.append(f"sintetico tenute: {T['esito'].tolist()}")
    return err


def nullo(S: MO.Serie, mat: tuple) -> bool:
    lev, key, aref = mat
    a = MO.eventi(S, lev)
    b = MO.eventi(S, MO.sposta(lev, key, aref, np.random.default_rng(0), k=(0.0, 0.0)))
    return a.equals(b)


def tabella_md(df: pd.DataFrame, cols: list[str] | None = None) -> str:
    df = df if cols is None else df[cols]
    fmt = lambda v: "" if (isinstance(v, float) and not np.isfinite(v)) else (f"{v:.4g}" if isinstance(v, float) else str(v))
    righe = ["| " + " | ".join(df.columns) + " |", "|" + "---|" * len(df.columns)]
    righe += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in df.itertuples(index=False)]
    return "\n".join(righe)


# ------------------------------------------------------------------------------------------------------------ principale
def main() -> None:
    RIS.mkdir(exist_ok=True)
    qual = json.loads((LF.DATI / "qualita.json").read_text())
    log("dati orari", {a: (q["prima"], q["ultima"], q["ore_mancanti"]) for a, q in qual["asset"].items()})
    controlli = sintetico()
    H, G, LV, S, MAT = {}, {}, {}, {}, {}
    for a in ASSET:
        H[a] = LF.carica_orario(a)
        log("livelli", a)
        G[a], LV[a] = LF.costruisci(a, H[a])
        controlli += LF.verifica_troncamento(a, H[a], G[a], LV[a])
        S[a] = MO.serie(a, H[a], G[a])
        for f in FAM:
            MAT[(a, f)] = MO.matrice(LV[a], f, G[a])
            if not nullo(S[a], MAT[(a, f)]):
                controlli.append(f"placebo nullo diverso dal reale: {a} {f}")
    (RIS / "controlli.txt").write_text("Controlli preliminari: " + ("SUPERATI" if not controlli else "FALLITI") + "\n"
                                      + "\n".join(controlli) + "\n")
    if controlli:
        sys.exit("controlli falliti: misura non eseguita (vedi risultati/controlli.txt)")
    log("controlli superati")

    # 1. misura reale
    M = pd.concat([MO.misura(S[a], MO.eventi(S[a], MAT[(a, f)][0]), f) for a in ASSET for f in FAM], ignore_index=True)
    M.to_csv(RIS / "eventi_reali.csv.gz", index=False)
    D = MO.tabella_delta(M)
    D.to_csv(RIS / "delta.csv", index=False)
    log("eventi reali", len(M))

    # 2. placebo
    P, dist = {}, []
    for f in FAM:
        reale = {a: M[(M["asset"] == a) & (M["fam"] == f) & (M["config"] == MO.PRIMARIA)] for a in ASSET}
        s_real, info = MO.stat_celle(reale)
        pl = MO.placebo_famiglia(S, {a: MAT[(a, f)] for a in ASSET}, f, info["n"])
        ge = np.where(np.isfinite(pl), pl >= s_real, True) if np.isfinite(s_real) else np.ones(len(pl), bool)
        P[f] = {"S_reale": s_real, "p": (1 + int(ge.sum())) / (1 + len(pl)), "pl_q05": np.nanquantile(pl, 0.05),
                "pl_mediana": np.nanmedian(pl), "pl_q95": np.nanquantile(pl, 0.95), "pl_nan": int(np.isnan(pl).sum()),
                "celle": {f"{k[0]} {k[1]}": v for k, v in info["delta"].items()},
                "n": {f"{k[0]} {k[1]} {k[2]}": v for k, v in info["n"].items()}}
        dist += [{"fam": f, "rep": i, "stat": v} for i, v in enumerate(pl)]
        log("placebo", f, round(s_real, 5) if np.isfinite(s_real) else s_real, P[f]["p"])
    ph = MO.holm({f: P[f]["p"] for f in FAM})
    for f in FAM:
        P[f]["p_holm"] = ph[f]
    pd.DataFrame([{"fam": f, **{k: v for k, v in P[f].items() if k not in ("celle", "n")}} for f in FAM]).to_csv(
        RIS / "placebo.csv", index=False)
    pd.DataFrame(dist).to_csv(RIS / "placebo_distribuzioni.csv.gz", index=False)

    # 3. trade di controllo, buy & hold, W3.2
    TR = []
    for a in ASSET:
        for w, (da, b) in MO.FINESTRE.items():
            TR.append({"asset": a, "strategia": "buy&hold", "finestra": w, **MO.buy_hold(S[a], da, b)})
            for f in FAM:
                x = M[(M["asset"] == a) & (M["fam"] == f)]
                TR.append({"asset": a, "strategia": f"dwell {f}", "finestra": w, **MO.sim_trade(S[a], x, da, b)})
    TR = pd.DataFrame(TR)
    try:
        import w32_dwell as WD
        TR = pd.concat([TR, WD.riferimento()], ignore_index=True)
    except FileNotFoundError as e:
        log("W3.2 non disponibile (eseguire congela.py):", e)
    TR.to_csv(RIS / "trade.csv", index=False)

    # 4. criteri
    CR = []
    for f in FAM:
        d, n = P[f]["celle"], P[f]["n"]
        c1 = all(np.isfinite(v) and v > 0 for v in d.values()) and all(v >= MO.MIN_CLASSE for v in n.values())
        c2 = P[f]["p_holm"] < ALFA
        c3 = True
        for a in ASSET:
            x = D[(D["asset"] == a) & (D["fam"] == f) & (D["periodo"] == "tutto")]
            pos = int((x[x["config"].isin(list(MO.CONFIG))]["delta7"] > 0).sum())
            pr = x[x["config"] == MO.PRIMARIA]
            c3 &= pos >= 3 and len(pr) == 1 and bool(pr["delta3"].iloc[0] > 0) and bool(pr["delta14"].iloc[0] > 0)
        c4 = all(float(TR[(TR["asset"] == a) & (TR["strategia"] == f"dwell {f}") & (TR["finestra"] == p)]["finale"].iloc[0])
                 > 10000 for a in ASSET for p in ("P1", "P2"))
        CR.append({"fam": f, "C1_verso_4_celle": c1, "C2_placebo_holm": c2, "C3_vicini": c3, "C4_costi": c4,
                   "funziona": c1 and c2 and c3 and c4})
    CR = pd.DataFrame(CR)
    CR.to_csv(RIS / "criteri.csv", index=False)
    prom = CR.loc[CR["funziona"], "fam"].tolist()
    ultima = str(min(H[a].index[-1] for a in ASSET))
    (RIS / "risultati.json").write_text(json.dumps({
        "ultima_ora": ultima, "famiglie_promosse": prom, "alfa": ALFA, "placebo_ripetizioni": MO.N_PLAC,
        "placebo": {f: {k: (round(v, 6) if isinstance(v, float) else v) for k, v in P[f].items()} for f in FAM},
        "criteri": CR.to_dict(orient="records")}, ensure_ascii=False, indent=1, default=float) + "\n")
    log("promosse", prom)

    # 5. parte descrittiva: tenute per famiglia
    DS, AF = [], {"fonte": "research/dwell_time (PREREG.md sez. 11)", "dal": MO.INIZIO, "fino": ultima,
                  "definizione": "test = tocco fresco del livello (72 ore dallo stesso lato); tenuta = il prezzo si allontana "
                                 "di 1 ATR giornaliero dal lato di partenza prima che una rottura sia accettata (24 chiusure "
                                 "orarie consecutive oltre); falsa rottura = tenuta dopo almeno una chiusura oltre; entro 14 "
                                 "giorni; confronto con gli stessi livelli spostati a caso di 0,5–2 ATR (200 ripetizioni).",
                  "famiglie": {}}
    for f in FAM:
        AF["famiglie"][f] = {"nome": LF.FAMIGLIE[f]}
        for a in ASSET:
            T = MO.tenute(S[a], MAT[(a, f)][0], f)
            q = {"tutto": MO.quote_tenute(T)}
            for per in MO.PERIODI:
                q[per] = MO.quote_tenute(T[T["periodo"] == per] if len(T) else T)
            pl = []
            for rep in range(MO.N_PLAC_DESCR):
                rng = np.random.default_rng([MO.SEME, 100 + MO.FAM_ID[f], 0 if a == "BTC" else 1, rep])
                lev, key, aref = MAT[(a, f)]
                pl.append(MO.quote_tenute(MO.tenute(S[a], MO.sposta(lev, key, aref, rng), f)).get("tenute_pct", np.nan))
            pl = np.array(pl, float)
            real = q["tutto"].get("tenute_pct", np.nan)
            ge = np.where(np.isfinite(pl), pl >= real, True) if np.isfinite(real) else np.ones(len(pl), bool)
            q["placebo_tenute_pct_mediana"] = round(float(np.nanmedian(pl)), 1) if np.isfinite(pl).any() else None
            q["p_tenute_sopra_placebo"] = round((1 + int(ge.sum())) / (1 + len(pl)), 4)
            AF["famiglie"][f][a] = q
            DS.append({"fam": f, "asset": a, **{f"{k}": v for k, v in q["tutto"].items()},
                       "P1_tenute_pct": q["P1"].get("tenute_pct"), "P2_tenute_pct": q["P2"].get("tenute_pct"),
                       "placebo_mediana": q["placebo_tenute_pct_mediana"], "p": q["p_tenute_sopra_placebo"]})
        b = AF["famiglie"][f]
        btc = b.get("BTC", {}).get("tutto", {})
        if btc.get("test"):
            b["frase"] = (f"Dal 2018 su BTC: {btc['test']} test, tenuto il {btc['tenute_pct']:.0f}% delle volte, rotto e "
                          f"accettato il {btc['rotture_accettate_pct']:.0f}% (livelli casuali: tenuta "
                          f"{b['BTC']['placebo_tenute_pct_mediana'] or 0:.0f}%).")
    pd.DataFrame(DS).to_csv(RIS / "descrittiva.csv", index=False)
    (QUI / "affidabilita_famiglie.json").write_text(json.dumps(AF, ensure_ascii=False, indent=1, default=float) + "\n")

    # 6. dicembre 2026
    DC = []
    for a in ASSET:
        for f in FAM:
            ev = MO.eventi(S[a], MAT[(a, f)][0])
            if ev.empty:
                continue
            ev = ev[S[a].t[ev["t0"].to_numpy()] >= pd.Timestamp(DAL_DICEMBRE)].reset_index(drop=True)
            if ev.empty:
                continue
            D1, noto, _, _ = MO.permanenza(S[a], ev)
            cl = MO.classifica(S[a], ev)
            DC += [{"asset": a, "fam": f, "ora_t0": S[a].t[int(ev["t0"][i])], "s": int(ev["s"][i]), "L": round(float(ev["L"][i]), 2),
                    "D1_ore": int(D1[i]), "rientro_noto": bool(noto[i]),
                    **{c: cl[c][0][i] for c in cl}} for i in range(len(ev))]
    pd.DataFrame(DC).to_csv(RIS / "dicembre_2026.csv", index=False)

    # tabelle
    pr = D[(D["config"] == MO.PRIMARIA)]
    md = ["# Tabelle (generate da esegui.py; il testo e il verdetto sono in RISULTATI.md)", "",
          f"Ultima ora nei dati: {ultima}. Configurazione primaria {MO.PRIMARIA} = rifiuto <= {MO.CONFIG[MO.PRIMARIA][0]} ore, "
          f"accettazione >= {MO.CONFIG[MO.PRIMARIA][1]} ore. Rendimenti nel verso della rottura, frazioni (0,01 = 1%).", "",
          "## Delta accettazione - rifiuto (primaria)", "",
          tabella_md(pr, ["asset", "fam", "periodo", "nA7", "nR7", "A7", "R7", "delta7", "delta1", "delta3", "delta14",
                          "barr_A", "barr_R", "barr_liv_A"]), "",
          "## Placebo (1000 ripetizioni) e Holm (m = 6)", "",
          tabella_md(pd.read_csv(RIS / "placebo.csv")), "", "## Criteri", "", tabella_md(CR), "",
          "## Trade di controllo dal 2021 (10.000 $, 1x, costi 0,2% per lato) contro buy & hold e W3.2", "",
          tabella_md(TR[TR["finestra"] == "dal2021"]), "", "## Tutte le finestre", "", tabella_md(TR), "",
          "## Tenute per famiglia (parte descrittiva)", "", tabella_md(pd.DataFrame(DS)), ""]
    (RIS / "tabelle.md").write_text("\n".join(md))
    log("fine")


if __name__ == "__main__":
    main()
