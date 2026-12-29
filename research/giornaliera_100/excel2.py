import json, pickle, numpy as np, pandas as pd, giorno as Z, u as U; from giorno import B; from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment
import __main__; __main__.B = B; b, R, E = pickle.load(open(U.K / "Q.pkl", "rb")); J, V = (json.load(open(U.Q / f"giornaliera_{x}.json")) for x in ("scelta", "prova")); wb = Workbook(); wb.remove(wb.active); A = "Arial"; H = PatternFill("solid", fgColor="1F3A5F")
def foglio(n, t, s, L):
    w = wb.create_sheet(n); w["A1"], w["A2"] = t, s; w["A1"].font = Font(name=A, bold=True, size=15); w["A2"].font = Font(name=A, italic=True, color="667085"); w.sheet_view.showGridLines = False
    for i, l in enumerate(L): w.column_dimensions[chr(65 + i)].width = l
    return w
def riga(w, r, v, f=(), testa=False):
    for i, x in enumerate(v):
        c = w.cell(r, i + 1, x); c.font = Font(name=A, bold=testa, color="FFFFFF" if testa else "000000")
        if testa: c.fill = H; c.alignment = Alignment(wrap_text=True, vertical="center")
        elif i < len(f) and f[i]: c.number_format = f[i]
D = '#,##0;[Red]-#,##0'; D1 = '#,##0.0;[Red]-#,##0.0'; S = foglio("Sintesi", "Un'operazione BTC al giorno, chiusa a +100 $", "10.000 $, prezzi veri al minuto, costi compresi. Le 5 regole migliori scelte sul 2018-22.", [32, 13, 13, 13, 13, 13, 13, 13, 13]); riga(S, 4, ["Regola", "Posizione $", "Perdita max $", "Operazioni 2023-26", "Chiuse a +100", "In utile", "Totale $", "Media al giorno $", "Peggior giorno $"], testa=True)
fin = J["finaliste"]; ff = []
for q, a in enumerate(fin): ff.append(f"Giorni {q+1}")
for q, a in enumerate(fin):
    i, j = J["tab"][a]["cella"]; e, d = R[a]; r, M = E[a][0][:, i, j], E[a][1][:, i, j]; w = foglio(ff[q], a, "Una riga per operazione, 2018 - 24/12/2026 (ore UTC). Il foglio Sintesi conta dal 2023.", [18, 9, 13, 18, 13, 8]); riga(w, 4, ["Ingresso", "Verso", "Prezzo", "Chiusura", "Risultato $", "Anno"], testa=True); g = [x for x in np.flatnonzero(M) if 2018 <= b.y[x] and b.d[x] < pd.Timestamp("2026-12-25")]
    for n, x in enumerate(g, 5): riga(w, n, [(b.d[x] + pd.Timedelta(minutes=int(e[x]))).to_pydatetime(), "LONG" if d[x] > 0 else "SHORT", float(b.O[x, e[x]]), {1: "limite di perdita", 2: "+100 $", 3: "fine giornata"}[M[x]], float(r[x]), f"=YEAR(A{n})"], ("dd/mm/yyyy hh:mm", None, '#,##0', None, D1, '0'))
    w.freeze_panes = "A5"; z = len(g) + 4; w.auto_filter.ref = f"A4:F{z}"; P = f"'{ff[q]}'!"; an = f'{P}$F$5:$F${z},">=2023"'; ri = f"{P}$E$5:$E${z}"; n = 5 + q
    riga(S, n, [a, Z.N_[i], Z.PE[j], f"=COUNTIFS({an})", f'=COUNTIFS({an},{P}$D$5:$D${z},"+100 $")/D{n}', f'=COUNTIFS({an},{ri},">0")/D{n}', f"=SUMIFS({ri},{an})", f"=G{n}/1454", f"=_xlfn.MINIFS({ri},{an})"], (None, '#,##0', '#,##0', '#,##0', '0%', '0%', D, D1, D))
T = foglio("Tutte le regole", "24 regole, 16 combinazioni di posizione e perdita ciascuna", "Mostrata la combinazione scelta sul 2018-22.", [32, 12, 12, 14, 12, 14, 12, 12, 14, 16]); riga(T, 4, ["Regola", "Posizione $", "Perdita max $", "2018-22 $ al giorno", "2023-26 operazioni", "2023-26 $ al giorno", "In utile", "Vinte per il pari", "Calo massimo $", "Combinazioni in utile 2023-26"], testa=True)
for n, (a, x) in enumerate(sorted(V.items(), key=lambda q: -q[1]["al_giorno"]), 5): i, j = J["tab"][a]["cella"]; riga(T, n, [a, Z.N_[i], Z.PE[j], J["tab"][a]["prima"]["al_giorno"], x["op"], x["al_giorno"], x["vinti"], x["pari"], x["calo"], f"{x['positive']} su 16"], (None, '#,##0', '#,##0', D1, '#,##0', D1, '0%', '0%', '#,##0'))
wb._sheets = [S, T] + [w for w in wb._sheets if w not in (S, T)]; wb.save(U.Q / "Operazione_al_giorno_100.xlsx")
