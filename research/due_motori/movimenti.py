"""due_motori · elenco di tutti i movimenti della versione «solo lunedì» in dollari sul conto da 10.000 $ (descrittivo) → movimenti_lunedi.xlsx"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import rapporto_dati as R  # noqa: E402
import dm as E  # noqa: E402

M, A0, A1 = R.M, R.A0, R.A1


def calcola():
    b = E.libro(M, 0, E.D(), storia=True); W = R.K.fase(6); cal = M["cal"]; ix = cal[(cal >= A0) & (cal <= A1)]; i0 = cal.get_loc(ix[0])
    rW, fermo, _ = R.w32(6); rW, fermo = rW.reindex(ix).fillna(0), fermo.reindex(ix).ffill()
    rS = b["eq"].pct_change().reindex(ix); spost = fermo.diff().abs().fillna(0) * .001
    r = rW + fermo * rS - spost; eq = 1e4 * (1 + r).cumprod(); prima = eq.shift(1).fillna(1e4)
    # motore 2: guadagno di ogni moneta ogni giorno, in frazione del libro e poi in dollari del conto
    gio = np.diff(b["pl"], axis=0, prepend=0)[i0:]; scala = (fermo * prima / b["eq"].shift(1).reindex(ix)).to_numpy()
    col = {s: k for k, s in enumerate(M["serie"])}; righe, resto = [], {}
    tutte = pd.concat([b["reg"].assign(aperta=False), b["aperte"].assign(al=ix[-1], aperta=True)]).sort_values(["serie", "dal"])
    for t in tutte.itertuples():
        k = col[t.serie]; a, z = ix.get_loc(t.dal), ix.get_loc(t.al); g = gio[a:z + 1, k].copy()
        if (t.serie, a) in resto: g[0] = resto.pop((t.serie, a))
        if not t.aperta: fine = t.usd - g[:-1].sum(); resto[(t.serie, z)] = g[-1] - fine; g[-1] = fine                # il giorno d'uscita può contenere l'ingresso opposto
        pe, pu = M["O"][i0 + a, k], (M["C"] if t.aperta or not np.isfinite(M["O"][i0 + z, k]) else M["O"])[i0 + z, k]
        if not np.isfinite(pu): pu = pd.Series(M["C"][:i0 + z, k]).ffill().iloc[-1]
        righe.append(dict(Motore="2 · altcoin", Moneta=t.serie.split("#")[0].replace("USDT", ""), Lato="Long" if t.lato > 0 else "Short", Entrata=t.dal, **{"Prezzo entrata": pe}, Uscita=None if t.aperta else t.al, **{"Prezzo uscita": pu},
                          Giorni=(t.al - t.dal).days, **{"Importo $": t.val * fermo.iloc[a] * prima.iloc[a], "Importo medio $": t.val * float((fermo * prima).iloc[a:max(z, a + 1)].mean()), "Risultato $": float((g * scala[a:z + 1]).sum()), "Movimento prezzo %": 100 * t.lato * (pu / pe - 1), "Motivo": "aperta al 30/11/2026" if t.aperta else "uscita di classifica"}))
    # motore 1
    conti = {a: W.simulate(R.FF[a], A0) for a in ("BTC", "ETH")}; e = {a: (c["equity"] / c["equity"].iloc[0]).reindex(ix) for a, c in conti.items()}; tot = sum(e.values())
    for a, c in conti.items():
        dol = (e[a].diff().fillna(0) / tot.shift(1).fillna(2.0) * prima); dol.iloc[0] = (e[a].iloc[0] - 1) / 2 * 1e4
        for t in c["trades"] + ([c["open"]] if c["open"] else []):
            ap = not t.get("exit"); d1 = str(ix[-1].date()) if ap else t["exit"]; p0 = pd.Timestamp(t["entry"]); s = 1 if t["side"] == "long" else -1; pu = float(R.FF[a]["close"].iloc[-1]) if ap else t["exit_px"]
            peso = t["expo"] * e[a].shift(1).fillna(1)[p0] / tot.shift(1).fillna(2.0)[p0]
            righe.append(dict(Motore="1 · W3.2", Moneta=a, Lato=t["side"].capitalize(), Entrata=p0, **{"Prezzo entrata": t["entry_px"]}, Uscita=None if ap else pd.Timestamp(d1), **{"Prezzo uscita": pu}, Giorni=(pd.Timestamp(d1) - p0).days,
                              **{"Importo $": peso * prima[p0], "Importo medio $": peso * prima[p0], "Risultato $": float(dol[t["entry"]:d1].sum()), "Movimento prezzo %": 100 * s * (pu / t["entry_px"] - 1), "Motivo": "aperta al 30/11/2026" if ap else {"ema": "chiusura oltre EMA21", "dist": "distribuzione", "trail": "stop che segue il prezzo", "stop": "stop iniziale"}[t["reason"]]}))
    return pd.DataFrame(righe).sort_values(["Entrata", "Motore", "Lato", "Moneta"]).reset_index(drop=True), eq, float((spost * prima).sum()), fermo, b


def excel(T, costo, eq):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter as cl
    F, B, H = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True), PatternFill("solid", fgColor="E7E7E7")
    wb = Workbook(); wr = wb.active; wr.title = "Riassunto"; mv = wb.create_sheet("Movimenti"); ap = wb.create_sheet("Aperte al 30-11-2026"); lu = wb.create_sheet("Lunedì per lunedì"); no = wb.create_sheet("Note")
    fmt = {"Entrata": "dd/mm/yyyy", "Uscita": "dd/mm/yyyy", "Prezzo entrata": "#,##0.00####", "Prezzo uscita": "#,##0.00####", "Importo $": "#,##0", "Importo medio $": "#,##0", "Risultato $": "#,##0;[Red]-#,##0", "Movimento prezzo %": "0.0%;[Red]-0.0%"}
    lar = {"Motivo": 26, "Movimento prezzo %": 13, "Motore": 13}

    def foglio(w, d):
        w.append(list(d.columns))
        for t in d.itertuples(index=False): w.append([None if x is None or x is pd.NaT or (isinstance(x, float) and np.isnan(x)) else x.to_pydatetime() if isinstance(x, pd.Timestamp) else x.item() if isinstance(x, np.generic) else x for x in t])
        for j, c in enumerate(d.columns, 1):
            w.column_dimensions[cl(j)].width = lar.get(c, 14); w.cell(1, j).fill = H
            for i in range(1, len(d) + 2): w.cell(i, j).font = B if i == 1 else F; w.cell(i, j).number_format = fmt.get(c, "General") if i > 1 else "General"
            w.cell(1, j).alignment = Alignment(wrap_text=True, vertical="center")
        w.freeze_panes = "D2"; w.auto_filter.ref = f"A1:{cl(len(d.columns))}{len(d) + 1}"
    X = T.copy(); X["Movimento prezzo %"] /= 100; foglio(mv, X); foglio(ap, X[X["Uscita"].isna()].drop(columns=["Uscita", "Motivo"]).rename(columns={"Prezzo uscita": "Prezzo al 30/11"}))
    n = len(X) + 1; k = {c: f"Movimenti!${cl(j)}$2:${cl(j)}${n}" for j, c in enumerate(X.columns, 1)}
    # un lunedì per riga
    m2 = T[T["Motore"].str[0] == "2"]; nomi = lambda d: ", ".join(sorted(d["Moneta"])); giorni = sorted(set(m2["Entrata"]) | set(m2["Uscita"].dropna())); rig = []  # noqa: E731
    for g in giorni:
        e, u = m2[m2["Entrata"] == g], m2[m2["Uscita"] == g]; lg = lambda d, l_: nomi(d[d["Lato"] == l_])  # noqa: E731
        rig.append({"Data": g, "Compra (nuovi long)": lg(e, "Long"), "Vende allo scoperto (nuovi short)": lg(e, "Short"), "Chiude i long": lg(u, "Long"), "Chiude gli short": lg(u, "Short"), "Entrate e uscite": len(e) + len(u), "Risultato delle chiuse $": float(u["Risultato $"].sum())})
    foglio(lu, pd.DataFrame(rig)); lu.freeze_panes = "B2"
    for c, w in zip("ABCDEFG", (12, 42, 42, 42, 42, 11, 15)): lu.column_dimensions[c].width = w
    for i in range(2, len(rig) + 2):
        lu.cell(i, 1).number_format = "dd/mm/yyyy"; lu.cell(i, 7).number_format = "#,##0;[Red]-#,##0"
        for j in range(2, 6): lu.cell(i, j).alignment = Alignment(wrap_text=True, vertical="top")
    # riassunto con formule
    wr.append(["Due motori, solo lunedì · 10.000 $ dal 01/01/2021 al 30/11/2026"]); wr.append([]); wr.append(["Motore", "Lato", "Posizioni", "In guadagno", "% in guadagno", "Risultato $"]); r0 = 4
    for mo in ("1 · W3.2", "2 · altcoin"):
        for la in ("Long", "Short"):
            i = wr.max_row + 1; c = f'{k["Motore"]},A{i},{k["Lato"]},B{i}'
            wr.append([mo, la, f"=COUNTIFS({c})", f'=COUNTIFS({c},{k["Risultato $"]},">0")', f"=IF(C{i}=0,0,D{i}/C{i})", f'=SUMIFS({k["Risultato $"]},{c})'])
    wr.append(["Totale", "", "=SUM(C4:C7)", "=SUM(D4:D7)", "=D8/C8", "=SUM(F4:F7)"]); wr.append([]); wr.append(["Capitale iniziale $", "", "", "", "", 10000]); wr.append(["Costi per spostare il capitale fra i motori $", "", "", "", "", -costo]); wr.append(["Capitale finale $", "", "", "", "", "=F8+F10+F11"]); wr.append([])
    wr.append(["Risultato $ per anno di entrata", "W3.2 long", "W3.2 short", "Altcoin long", "Altcoin short", "Totale"]); t0 = wr.max_row
    for a in range(2021, 2027):
        i = wr.max_row + 1; f = lambda mo, la: f'=SUMIFS({k["Risultato $"]},{k["Motore"]},"{mo}",{k["Lato"]},"{la}",{k["Entrata"]},">="&DATE({a},1,1),{k["Entrata"]},"<="&DATE({a},12,31))'  # noqa: E731
        wr.append([str(a), f("1 · W3.2", "Long"), f("1 · W3.2", "Short"), f("2 · altcoin", "Long"), f("2 · altcoin", "Short"), f"=SUM(B{i}:E{i})"])
    for row in wr.iter_rows():
        for c in row: c.font = B if c.row in (1, 3, 8, 12, t0) else F; c.number_format = "0%" if c.column == 5 and 4 <= c.row <= 8 else "#,##0;[Red]-#,##0"
    for c in range(1, 7): wr.cell(3, c).fill = wr.cell(t0, c).fill = H; wr.column_dimensions[cl(c)].width = 44 if c == 1 else 15
    for x in ("Simulazione sul passato: non sono operazioni eseguite. Stato della regola: ipotesi, non da usare con soldi veri.", "Dati Binance fino al 30/11/2026: le posizioni «aperte» sono quelle di quel giorno, non di oggi.",
              "Risultato $: comprende costi, slittamento e funding, sul conto che cresce nel tempo. Per questo gli importi del 2026 sono molto più grandi di quelli del 2021.",
              "Importo $: valore all'ingresso. Importo medio $: tiene conto che le 16 posizioni si ingrandiscono o riducono quando W3.2 libera o usa capitale. Il risultato può superare l'importo d'ingresso.",
              "Quando W3.2 usa quasi tutto il capitale, gli importi del motore 2 sono vicini a zero.", "Movimento prezzo %: variazione del prezzo a favore (+) o contro (−) la posizione, senza costi e funding.",
              "Prezzi del motore 2: apertura delle 00:00 UTC, prima dello slittamento. Prezzi di W3.2: slittamento compreso.", "Gli aggiustamenti di importo dentro una posizione non sono righe separate.",
              "Il foglio «Lunedì per lunedì» riguarda solo il motore 2; le chiusure per moneta rimossa dal listino possono cadere in altri giorni.", "Costi per spostare il capitale: calcolati dallo script research/due_motori/movimenti.py (0,10% dell'importo spostato)."): no.append([x]); no.cell(no.max_row, 1).font = F; no.cell(no.max_row, 1).alignment = Alignment(wrap_text=True)
    no.column_dimensions["A"].width = 110; wb.save(HERE / "movimenti_lunedi.xlsx"); ult = [x for x in rig if x["Data"] >= pd.Timestamp("2026-11-02")]
    for x in ult: print({**x, "Data": str(x["Data"].date())})


if __name__ == "__main__":
    T, eq, costo, fermo, b = calcola(); q = T["Risultato $"]
    print("finale", round(eq.iloc[-1], 2), "somma", round(1e4 + q.sum() - costo, 2), "costi di spostamento", round(costo), "righe", len(T))
    print(T.groupby(["Motore", "Lato"]).agg(n=("Moneta", "size"), usd=("Risultato $", "sum"), vinc=("Risultato $", lambda x: round(100 * (x > 0).mean()))).round(0))
    print(T.assign(anno=T["Entrata"].dt.year).pivot_table(index="anno", columns=["Motore", "Lato"], values="Risultato $", aggfunc="sum").round(0))
    print("capitale fermo: media %.0f%%, minimo %.0f%%, giorni sotto il 5%%: %.0f%%" % (100 * fermo.mean(), 100 * fermo.min(), 100 * (fermo < .05).mean()), "| ultimo", round(fermo.iloc[-1], 2))
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_rows", 200); c = ["Motore", "Moneta", "Lato", "Entrata", "Prezzo entrata", "Uscita", "Prezzo uscita", "Giorni", "Importo $", "Importo medio $", "Risultato $", "Movimento prezzo %", "Motivo"]
    print(T[T["Uscita"].isna()][c]); print(T.nlargest(8, "Risultato $")[c]); print(T.nsmallest(8, "Risultato $")[c]); print(T[T["Motore"].str[0] == "1"][c])
    excel(T, costo, eq)
