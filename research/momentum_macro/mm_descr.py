"""momentum_macro · parte descrittiva e risultati.txt (nessuna prova: niente p). Da lanciare dopo mm_prove.py e mm_w32.py prove."""
from __future__ import annotations

import numpy as np
import pandas as pd

import mm_dati as M
import mm_prove as P

CAP, FINE = 60_000, pd.Timestamp("2026-12-31")
COSTO = dict(SPX=0.0005, ORO=0.0005, BTC=0.0015)
MERC = dict(SPX="S&P 500", ORO="Oro", BTC="BTC")
FASCE = ("≤ −0,33", "in mezzo", "≥ 0,33")
out: list[str] = []


def w(*a) -> None:
    x = " ".join(str(y) for y in a); out.append(x); print(x)


def tab(d: pd.DataFrame, **k) -> None:
    w(d.to_string(**k)); w("")


def fascia(x: pd.Series) -> pd.Series:
    return pd.Series(np.where(x <= -0.33, FASCE[0], np.where(x >= 0.33, FASCE[2], FASCE[1])), x.index)


def traversate(s: pd.Series) -> list:
    """Date in cui il punteggio passa da ≤ −0,33 a ≥ +0,33 o viceversa (mezzi cicli)."""
    o, st = [], 0
    for t, v in s.dropna().items():
        n = 1 if v >= 0.33 else -1 if v <= -0.33 else st
        if st and n != st:
            o.append((t, n))
        st = n
    return o


def episodi(f: pd.Series, q: str) -> int:
    a = (f == q).to_numpy()
    return int((a & ~np.r_[False, a[:-1]]).sum())


def finestre(t: pd.DatetimeIndex, h: int) -> int:
    n, u = 0, None
    for x in t:
        k = x.year * 12 + x.month
        if u is None or k - u >= h:
            n, u = n + 1, k
    return n


def conto(p: pd.Series, pos: pd.Series, c: pd.Series | None, costo: float) -> tuple[pd.Series, list]:
    """Conto giornaliero: la posizione decisa a fine mese vale dalla prima chiusura successiva. Ritorna (equity, operazioni)."""
    r = p.pct_change().fillna(0).to_numpy()
    q = np.zeros(len(p))
    for t, v in pos.items():
        q[p.index.searchsorted(t, side="right"):] = v
    ten = np.r_[0.0, q[:-1]]                                     # posizione tenuta durante il giorno
    cs = np.zeros(len(p)) if c is None else c.reindex(p.index).pct_change().fillna(0).to_numpy()
    e = np.cumprod((1 + np.where(ten > 0, r, cs)) * (1 - costo * np.abs(np.diff(np.r_[0.0, q]))))
    op, i0 = [], None
    for i in range(len(q)):
        if q[i] > 0 and i0 is None:
            i0 = i
        elif q[i] == 0 and i0 is not None:
            op.append((p.index[i0], p.index[i], p.iloc[i] / p.iloc[i0] * (1 - costo) ** 2 - 1, False)); i0 = None
    if i0 is not None:
        op.append((p.index[i0], p.index[-1], p.iloc[-1] / p.iloc[i0] * (1 - costo) - 1, True))
    return pd.Series(e, p.index), op


def sintesi(e: pd.Series, op: list | None) -> dict:
    y = (e.index[-1] - e.index[0]).days / 365.25
    c, d = e.iloc[-1] ** (1 / y) - 1, float((e / np.maximum(e.cummax(), 1.0) - 1).min())
    ch = [x for x in (op or []) if not x[3]]
    return {"da 60.000 $": round(CAP * e.iloc[-1]), "CAGR %": round(100 * c, 1), "calo %": round(100 * d, 1), "CAGR/calo": round(c / -d, 2) if d else np.nan,
            "chiuse": len(ch), "in utile %": round(100 * np.mean([x[2] > 0 for x in ch])) if ch else np.nan, "aperta": "" if op is None else "sì" if any(x[3] for x in op) else "no"}


def anni(e: pd.Series, op: list | None, dal: int) -> pd.DataFrame:
    """Conto da 60.000 $ ricominciato ogni anno."""
    o = []
    for a in range(dal, 2027):
        x = e[:f"{a}"]; i = x[:f"{a - 1}"]; b = i.iloc[-1] if len(i) else 1.0
        g = x[f"{a}"] / b
        ch = [z for z in (op or []) if not z[3] and z[1].year == a]
        o.append({"anno": a, "chiuse": len(ch), "in utile %": round(100 * np.mean([z[2] > 0 for z in ch])) if ch else "-",
                  "finale $": round(CAP * g.iloc[-1]), "rend. %": round(100 * (g.iloc[-1] - 1), 1), "calo %": round(100 * float((g / np.maximum(g.cummax(), 1)).min() - 1), 1)})
    return pd.DataFrame(o)


def main() -> None:
    r = M.leggi()
    S = pd.read_csv(M.HERE / "voci_segni.csv", index_col=0, parse_dates=True)
    s = M.punteggio(S)
    sr, c = P.serie(), M.cassa()
    import sys
    sys.path.insert(0, str(M.ROOT / "research" / "esame_w32"))
    import es_stat as ES
    pm, pw = pd.read_csv(M.HERE / "p_mercati.csv"), pd.read_csv(M.HERE / "p_w32.csv")
    ps = dict(zip(pm["prova"], pm["p"])) | dict(zip(pw["prova"], pw["p"]))
    ho = ES.holm(ps, 14)
    w("MOMENTUM MACRO · risultati completi · dati al 31/12/2026\n")
    w("0. W3.2 riprodotta"); w((M.HERE / "verifica.txt").read_text())
    w("1. LE 14 PROVE (una coda, Holm su 14, α 0,05)")
    a = pm[["prova", "mercato", "mesi", "tendenza", "dal", "al", "n", "n_sp", "b", "p", "meta1", "meta2"]].copy()
    a["p_Holm"] = [ho[x]["p_holm"] for x in a["prova"]]
    w("b = punti log (1 = 100%) di rendimento in eccesso per +1 di punteggio; n_sp = spostamenti; p minimo possibile = 1/(1+n_sp)")
    tab(a.round(4), index=False)
    b = pw[["prova", "fin", "cagr", "dd", "sharpe", "delta", "ic_b", "ic_a", "w", "p", "meta1", "meta2"]].copy()
    b["p_Holm"] = [ho[x]["p_holm"] for x in b["prova"]]
    w("fin da 10.000 $; delta = CAGR della variante meno CAGR di W3.2 portata allo stesso calo (1 = 100 punti)")
    tab(b.round(4), index=False)
    w("Prove passate:", [k for k, v in ho.items() if v["passa"]] or "NESSUNA")
    w("M14 è identica a W3.2: a nessun ingresso il punteggio era contrario oltre 0,5. Non è una conferma né una smentita: la regola non è mai scattata."); w("")
    w("2. TOGLIENDO UNA VOCE ALLA VOLTA (descrittivo; pendenze M1–M11, delta M12–M14)")
    k = [f"senza_{v}" for v in M.VOCI]
    z = pd.concat([pm.set_index("prova")[["b"] + k], pw.set_index("prova")[["delta"] + k].rename(columns={"delta": "b"})])
    z.columns = ["tutte"] + [v[:9] for v in M.VOCI]; z["positive/9"] = (z.iloc[:, 1:] > 0).sum(axis=1)
    tab(z.round(3))
    w("3. QUANTI CICLI INDIPENDENTI")
    o = []
    for mk in MERC:
        x = s[P.INIZIO[mk]:]; tr = traversate(x); f = fascia(x)
        o.append({"mercato": MERC[mk], "mesi": len(x), "traversate": len(tr), "cicli completi": len(tr) // 2, "a 3 mesi": finestre(P.campione(s, mk, 3, sr, c).index, 3),
                  "a 6": finestre(P.campione(s, mk, 6, sr, c).index, 6), "a 12": finestre(P.campione(s, mk, 12, sr, c).index, 12), "episodi ≤−0,33": episodi(f, FASCE[0]), "episodi ≥0,33": episodi(f, FASCE[2])})
    tab(pd.DataFrame(o), index=False)
    w("   traversate dal 1986:", ", ".join(f"{t:%m/%Y} {'su' if n > 0 else 'giù'}" for t, n in traversate(s))); w("")
    w("4. RENDIMENTO IN ECCESSO (log, %) DOPO OGNI FASCIA · finestre = non sovrapposte")
    o = []
    for mk in MERC:
        for h in (3, 6, 12):
            d = P.campione(s, mk, h, sr, c); f = fascia(d["x"])
            for q in FASCE:
                y = 100 * d["y"][f == q]
                o.append({"mercato": MERC[mk], "mesi": h, "fascia": q, "n mesi": len(y), "episodi": episodi(f, q), "finestre": finestre(y.index, h), "media": round(y.mean(), 1),
                          "mediana": round(y.median(), 1), "positivi %": round(100 * (y > 0).mean()) if len(y) else np.nan, "peggiore": round(y.min(), 1), "migliore": round(y.max(), 1)})
    fa = pd.DataFrame(o); fa.to_csv(M.HERE / "fasce.csv", index=False); tab(fa, index=False)
    w("5. VARIAZIONE DEL PUNTEGGIO IN 3 MESI, SINGOLE VOCI, CONTROLLI SUI DATI (pendenza; fra parentesi la correlazione) · solo descrittivo, niente scelta")
    o = {}
    righe = {"punteggio": s, "punteggio, var. 3 mesi": s - s.shift(3)} | {M.NOMI[v]: S[v] for v in M.VOCI}
    for n, x in righe.items():
        o[n] = {}
        for mk in MERC:
            for h in (3, 6, 12):
                d = P.campione(x, mk, h, sr, c)
                o[n][f"{mk}{h}"] = f"{P._b(d['x'].to_numpy()[None], d['y'].to_numpy(), None)[0]:+.3f} ({d['x'].corr(d['y']):+.2f})"
    d = {h: P.campione(s["2000-08-31":], "ORO", h, sr, c) for h in (3, 6, 12)}
    o["oro dal 2000, solo future"] = {f"ORO{h}": f"{P._b(x['x'].to_numpy()[None], x['y'].to_numpy(), None)[0]:+.3f} ({x['x'].corr(x['y']):+.2f})" for h, x in d.items()}
    tab(pd.DataFrame(o).T.fillna(""))
    w("6. STRATEGIE SEMPLICI: dentro se punteggio > 0, contro tendenza (media a 10 mesi) e compra-e-tieni")
    conti = {}
    for n, mk, da in (("S&P 500 dal 1986", "SPX", "1986-01-31"), ("Oro dal 2000 (future)", "ORO", "2000-08-31"), ("BTC dal 2014", "BTC", "2013-12-31"), ("BTC dal 2018", "BTC", "2017-12-31")):
        p = sr[mk][0]; t = s.index[s.index >= da]
        x = p[p.index > da][:FINE]; cs = None if mk == "BTC" else c
        reg = {"punteggio > 0": (s.reindex(t) > 0).astype(float), "tendenza": M.sopra_media(p, t).fillna(0), "compra e tieni": pd.Series(1.0, t)}
        righe = {}
        for k_, pos in reg.items():
            e, op = conto(x, pos, cs, COSTO[mk]); righe[k_] = sintesi(e, op); conti[n, k_] = (e, op)
        w(n); tab(pd.DataFrame(righe).T)
    w("7. CONTO DA 60.000 $ SU BTC, RICOMINCIATO OGNI ANNO (operazioni contate nell'anno di uscita)")
    cw = pd.read_csv(M.HERE / "conti_w32.csv.gz", index_col=0, parse_dates=True)[:FINE]
    ow = pd.read_csv(M.HERE / "operazioni_w32.csv", parse_dates=["entrata", "uscita"])
    tot, a26 = {}, {}
    for n in cw:
        op = [(x.entrata, x.uscita, x.pnl, x.motivo == "aperta") for x in ow[ow["conto"] == n].itertuples()]
        conti["BTC dal 2018", n] = (cw[n], op)
    for (g, n), (e, op) in conti.items():
        if g != "BTC dal 2018":
            continue
        y = anni(e, op, 2018); tot[n] = sintesi(e, op); a26[n] = y.iloc[-1]
        w("  " + n); tab(y, index=False)
    w("   Totale 2018–2026 (60.000 $ una volta sola)"); tab(pd.DataFrame(tot).T)
    w("   SOLO 2026"); tab(pd.DataFrame(a26).T.drop(columns="anno"))
    for g in ("S&P 500 dal 1986", "Oro dal 2000 (future)"):
        w("   2026 ·", g); tab(pd.DataFrame({n: anni(e, op, 2026).iloc[0] for (q, n), (e, op) in conti.items() if q == g}).T.drop(columns="anno"))
    w("   Operazioni di W3.2 e punteggio noto all'ingresso (lato 1 = long, −1 = short; quella aperta è valutata al 01/01/2027)"); tab(ow[ow["conto"] == "W3.2"].drop(columns="conto"), index=False, float_format="%.3f")
    for n in ("M12", "M13", "M14"):
        a_ = set(zip(ow[ow["conto"] == "W3.2"]["entrata"], ow[ow["conto"] == "W3.2"]["quota"].round(4))); b_ = ow[ow["conto"] == n]
        w(f"   {n}: operazioni {len(b_)}, diverse da W3.2:"); tab(b_[[x not in a_ for x in zip(b_["entrata"], b_["quota"].round(4))]].drop(columns="conto"), index=False, float_format="%.3f")
    w("8. FOTOGRAFIA AL 31/12/2026")
    v = M.voci(r, M.MESI[-1])
    f = pd.DataFrame([{"voce": M.NOMI[k_], "oggi": round(x[1], 2), "confronto": round(x[2], 2), "dato del": x[3].date(), "segno": int(x[0])} for k_, x in v.items()])
    f.to_csv(M.HERE / "fotografia.csv", index=False); tab(f, index=False)
    w(f"   punteggio {s.iloc[-1]:+.2f}"); w("")
    u = S.iloc[-13:].copy(); u.index = u.index.strftime("%m/%Y"); u.columns = [x[:9] for x in u]; u["punteggio"] = s.iloc[-13:].round(2).to_numpy()
    tab(u)
    w("9. TERMINE DI CONFRONTO: rendimento in eccesso (log, %) di tutti i mesi, senza guardare il punteggio")
    for mk in MERC:
        for h in (3, 6, 12):
            y = 100 * P.campione(s, mk, h, sr, c)["y"]
            w(f"   {MERC[mk]} {h} mesi: media {y.mean():.1f} · mediana {y.median():.1f} · positivi {100 * (y > 0).mean():.0f}%")
    (M.HERE / "risultati.txt").write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
