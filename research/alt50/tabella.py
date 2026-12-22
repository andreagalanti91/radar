"""Prime 50 di oggi, moneta per moneta → PRIME_50.xlsx (descrittivo) e riepilogo a schermo."""
from pathlib import Path
import numpy as np, pandas as pd
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as cl
H = Path(__file__).resolve().parent; import sys; sys.path.insert(0, str(H))
from a50 import NOMI  # noqa: E402
C = pd.read_csv(H / "coppie.csv"); C = C[C.rango.notna()].copy(); S = pd.read_csv(H / "strategie.csv"); C["tot"] = 100 * ((1 + C.e1.fillna(0) / 100) * (1 + C.e2.fillna(0) / 100) - 1)
ok = C[(C.n1 >= 5) & (C.n2 >= 5)]; due = ok[(ok.m1 > 0) & (ok.m2 > 0) & (ok.e1 > 0) & (ok.e2 > 0)]; righe = []
for (r, m), g in C.groupby(["rango", "moneta"]):
    o = ok[ok.moneta == m]; b = o.loc[o.m1.idxmax()] if len(o) else None; a = g[g.strategia == "A1"]; d = due[due.moneta == m]
    righe.append([int(r), m, "sì" if len(o) else "no", *( [a.n1.iloc[0] + a.n2.iloc[0], a.e1.iloc[0], a.e2.iloc[0]] if len(a) else [0, None, None]), NOMI[b.strategia] if b is not None else "", b.e1 if b is not None else None, b.e2 if b is not None else None, len(d), ", ".join(NOMI[x] for x in d.strategia)])
M = pd.DataFrame(righe, columns=["Rango", "Moneta", "Storia sufficiente", "Operazioni W3.2", "W3.2 2021–23 %", "W3.2 2024–26 %", "Migliore 2021–23", "Esito 2021–23 %", "La stessa nel 2024–26 %", "Strategie positive in entrambi", "Quali"])
v = M[M["Storia sufficiente"] == "sì"]; print(len(M), "monete,", len(v), "con storia sufficiente; migliore 2021–23 ancora positiva dopo:", (v["La stessa nel 2024–26 %"] > 0).sum()); print("coppie valide", len(ok), "positive in entrambi (somma e media)", len(due))
w = M.dropna(subset=["W3.2 2021–23 %", "W3.2 2024–26 %"]); print("W3.2 positiva in entrambi:", w[(w["W3.2 2021–23 %"] > 0) & (w["W3.2 2024–26 %"] > 0)].iloc[:, [1, 3, 4, 5]].values.tolist())
print(due.assign(x=due[["m1", "m2"]].min(axis=1)).nlargest(12, "x")[["moneta", "strategia", "n1", "e1", "n2", "e2", "vinte"]].to_string(index=False)); print(C[(C.moneta == "TRX") & C.strategia.isin(["A1", "A2", "A3", "A4"])].to_string(index=False)); g = due[due.vinte >= 50]; print("anche ≥50% vinte:", g[["moneta", "strategia", "n1", "e1", "n2", "e2", "vinte"]].to_string(index=False))
wb = Workbook(); F, B, X = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F3A5F"); V, R = PatternFill("solid", bgColor="C6EFCE"), PatternFill("solid", bgColor="FFC7CE")


def foglio(ws, nota, df, larg, col=()):
    ws["A1"] = nota; ws["A1"].font = Font(name="Arial", size=10, italic=True); ws["A1"].alignment = Alignment(wrap_text=True, vertical="top"); ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=min(len(df.columns), 11)); ws.row_dimensions[1].height = 62
    for j, c in enumerate(df.columns, 1): x = ws.cell(2, j, c); x.font, x.fill, x.alignment = B, X, Alignment(wrap_text=True, vertical="center"); ws.column_dimensions[cl(j)].width = larg[min(j - 1, len(larg) - 1)]
    for i, r in enumerate(df.itertuples(index=False), 3):
        for j, z in enumerate(r, 1):
            z = None if isinstance(z, float) and np.isnan(z) else z.item() if hasattr(z, "item") else z; y = ws.cell(i, j, z); y.font = F
            if isinstance(z, float): y.number_format = "0.0"
    n = len(df) + 2; ws.freeze_panes = "C3"; ws.auto_filter.ref = f"A2:{cl(len(df.columns))}{n}"
    for j in col: a = f"{cl(j)}3:{cl(j)}{n}"; ws.conditional_formatting.add(a, CellIsRule(operator="greaterThan", formula=["0"], fill=V)); ws.conditional_formatting.add(a, CellIsRule(operator="lessThan", formula=["0"], fill=R))


ws = wb.active; ws.title = "Monete"; foglio(ws, "Prime 50 altcoin di oggi. Rendimento composto delle operazioni sul capitale della singola moneta, costi e funding inclusi, 2021 → 30/11/2026. «Storia sufficiente» = una strategia con almeno 5 operazioni in ciascun periodo. ATTENZIONE: con così tante prove, circa un quarto delle combinazioni è positivo in entrambi i periodi per puro caso.", M, [8, 10, 12, 12, 12, 12, 22, 12, 14, 14, 60], (5, 6, 8, 9))
P = C.pivot_table(index=["rango", "moneta"], columns="strategia", values="tot")[list(NOMI)].rename(columns=NOMI).reset_index().rename(columns={"rango": "Rango", "moneta": "Moneta"}); foglio(wb.create_sheet("Matrice"), "Rendimento composto 2021 → 30/11/2026 in % per moneta e strategia (tutte le operazioni, stop iniziale con rischio 25%). Verde = guadagno, rosso = perdita. Descrittivo: non è una lista di acquisti.", P, [8, 10, 13], range(3, 16))
S["strategia"] = S["strategia"].map(lambda k: NOMI.get(k, "Impara ogni anno")); S = S[["strategia", "finale", "calo", "operazioni", "anno", "vinte", "media", "long", "short", "alfa", "es", "holm", "r2123", "r2426", "senza5", "doppi", "esito"]]; S.columns = ["Strategia", "Finale da 10.000 $", "Calo massimo %", "Operazioni", "Operazioni l'anno", "Vinte %", "Media per operazione %", "Media long %", "Media short %", "Vantaggio sul mercato, punti l'anno", "Errore standard", "p corretto (Holm)", "2021–23 %", "2024–26 %", "Senza le 5 migliori %", "Costi doppi %", "Esito"]
foglio(wb.create_sheet("Strategie"), "Strategie applicate alle 50 altcoin più scambiate del momento, comprese le monete poi ritirate. 1/50 del conto per moneta. «Impara ogni anno» parte dal 2022.", S, [24, 13], (13, 14)); wb.save(H / "PRIME_50.xlsx")
