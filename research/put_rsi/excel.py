"""Put_RSI_report.xlsx: riepilogo, operazioni con conto a formule, anni, varianti, regole."""
import numpy as np, pandas as pd, pr, run
from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment; from openpyxl.chart import LineChart, Reference
T = run.tutto(); IX, SG = run.IX, run.SG; F, B, H = Font(name="Arial", size=10), Font(name="Arial", size=10, bold=True), PatternFill("solid", fgColor="E8EEF9"); W = Workbook(); W.remove(W.active)
def foglio(n, l):
    f = W.create_sheet(n); f.sheet_view.showGridLines = False
    for i, w in enumerate(l): f.column_dimensions[chr(65 + i)].width = w
    return f
def riga(f, r, vs, fm=(), b=False):
    for i, y in enumerate(vs):
        c = f.cell(r, 1 + i, y); c.font = B if b else F; c.alignment = Alignment(wrap_text=True, vertical="top")
        if b: c.fill = H
        if i < len(fm) and fm[i]: c.number_format = fm[i]
R = foglio("Riepilogo", [38, 12, 11, 15, 13, 13, 13, 13, 13]); O = foglio("Operazioni", [12, 12, 13, 12, 11, 12, 14, 12, 14, 14, 8]); A = foglio("Anno per anno", [12] + [16] * 5); V = foglio("Varianti", [44, 12, 10, 15, 13, 13, 13]); C = foglio("Conto", [13, 16, 16, 16]); G = foglio("Regole", [28, 100])
si = run.giorni("P"); e, op = pr.conto(T["P"], si, IX); N = len(op); dt = lambda x: x.to_pydatetime()
riga(O, 1, ["Vendita", "BTC", "Prezzo d'esercizio", "Scadenza", "Premio", "Chiusura", "Motivo", "Risultato", "Utile $", "Conto $", "Anno"], b=True); O.freeze_panes = "A2"
for i, o in enumerate(op): r = i + 2; riga(O, r, [dt(o["g"]), o["S"], o["k"], dt(o["sc"]), o["premio"], dt(o["fine"]), o["perche"], o["r"], f"={'J%d' % (r-1) if i else 'Riepilogo!$B$3'}*Riepilogo!$B$4*H{r}", f"={'J%d' % (r-1) if i else 'Riepilogo!$B$3'}+I{r}", f"=YEAR(F{r})"], ["dd/mm/yyyy", "#,##0", "#,##0", "dd/mm/yyyy", "0.0%", "dd/mm/yyyy", None, "0.0%", "#,##0", "#,##0", "0"])
m = N + 1; riga(R, 1, ["Put BTC vendute nei giorni rossi con RSI < 50, 2018 - 24/12/2026"]); R["A1"].font = Font(name="Arial", size=14, bold=True); R["A1"].alignment = Alignment(wrap_text=False)
riga(R, 3, ["Capitale $ (modificabile)", 60000], [None, "#,##0"]); riga(R, 4, ["Quota del conto impegnata (modificabile)", 1.0], [None, "0%"])
for c in ("B3", "B4"): R[c].font = Font(name="Arial", size=10, color="0000FF")
M = pr.misure(e, op); riga(R, 6, ["Regole del post", "Dichiarato", "Nel test"], b=True)
riga(R, 7, ["Operazioni vinte", .95, f"=COUNTIF(Operazioni!H2:H{m},\">0\")/COUNT(Operazioni!H2:H{m})"], [None, "0%", "0%"]); riga(R, 8, ["Durata tipica in giorni", "5-7", float(np.median([(o["fine"] - o["g"]).days for o in op]))], [None, None, "0"]); riga(R, 9, ["Vinte necessarie per il pari", None, "=-B14/(B13-B14)"], [None, None, "0%"])
riga(R, 11, ["Numeri", "Valore"], b=True); K = [("Operazioni", f"=COUNT(Operazioni!H2:H{m})", "0"), ("Guadagno medio quando vince", f"=AVERAGEIF(Operazioni!H2:H{m},\">0\")", "0.0%"), ("Perdita media quando perde", f"=AVERAGEIF(Operazioni!H2:H{m},\"<=0\")", "0.0%"), ("Operazione peggiore", f"=MIN(Operazioni!H2:H{m})", "0.0%"), ("Conto finale $", f"=Operazioni!J{m}", "#,##0"), ("Rendimento totale", "=B16/B3-1", "0.0%"), ("Rendimento all'anno", "=(B16/B3)^(1/8.98)-1", "0.0%"), ("Calo massimo (quota 100%)", M["dd"], "0.0%")]
for i, (a, x, y) in enumerate(K): riga(R, 12 + i, [a, x], [None, y])
for i, y in enumerate(["Il post vince spesso ma perde: ogni perdita cancella in media cinque guadagni.", "Prezzi delle opzioni ricostruiti dalla volatilità degli scambi veri Deribit (errore tipico 5% del premio). Costi compresi; anche a costi zero il conto chiude sotto il capitale.", "Backtest, non operazioni reali. Calo misurato una volta al giorno: durante la giornata può essere stato maggiore."]): riga(R, 22 + i, [y]); R.merge_cells(f"A{22+i}:I{22+i}"); R.row_dimensions[22 + i].height = 30
riga(A, 1, ["Anno", "Operazioni chiuse", "Vinte", "Utile $", "Migliore", "Peggiore"], b=True)
for i, y in enumerate(range(2018, 2027)): r = i + 2; q = [o["r"] for o in op if o["fine"].year == y]; riga(A, r, [y, f"=COUNTIF(Operazioni!K2:K{m},A{r})", f"=COUNTIFS(Operazioni!K2:K{m},A{r},Operazioni!H2:H{m},\">0\")/B{r}", f"=SUMIF(Operazioni!K2:K{m},A{r},Operazioni!I2:I{m})", max(q), min(q)], ["0", "0", "0%", "#,##0", "0.0%", "0.0%"])
riga(V, 1, ["Prova", "Operazioni", "Vinte", "Da 60.000 $", "All'anno", "Calo massimo", "Peggiore"], b=True); LI = [("Regole del post", "P", "P"), ("Solo sopra la media a 200 giorni", "P", "T"), ("Con put di protezione 10% sotto", "S", "P"), ("Senza opzioni: compra BTC, incassa a +5% o esce a 30 giorni", "L", "P"), ("Premio 3%", "3%", "P"), ("Premio 7%", "7%", "P"), ("Tenuta fino a scadenza", "a scadenza", "P"), ("Stop quando la put costa il doppio", "stop 2x", "P"), ("Stop quando la put costa il triplo", "stop 3x", "P"), ("Uscita dopo 7 giorni", "7 giorni", "P"), ("Costi zero", "costi zero", "P"), ("Senza segnale, sempre", "P", "sempre"), ("Al contrario: giorni verdi, RSI ≥ 50", "P", "verdi"), ("RSI < 30", "P", "RSI<30")]
for i, (n, k, s) in enumerate(LI): z = pr.misure(*pr.conto(T[k], run.giorni(s), IX)); riga(V, 2 + i, [n, z["n"], z["vinte"], z["fine"], z["anno"], z["dd"], z["peggio"]], [None, "0", "0%", "#,##0", "0.0%", "0.0%", "0.0%"])
bh = 6e4 * run.D.p12[IX] / run.D.p12[IX[0]]; riga(V, 2 + len(LI), ["Comprare BTC e tenerlo", 1, None, float(bh.iloc[-1]), (float(bh.iloc[-1]) / 6e4) ** (1 / 8.98) - 1, float((1 - bh / bh.cummax()).max())], [None, "0", "0%", "#,##0", "0.0%", "0.0%"])
ev = pr.conto(T["P"], run.giorni("T"), IX)[0]; riga(C, 1, ["Data", "Regole del post", "Con media 200", "BTC tenuto"], b=True); J = [*IX[::14], IX[-1]]
for i, t in enumerate(J): riga(C, 2 + i, [dt(t), float(e[t]), float(ev[t]), float(bh[t])], ["dd/mm/yyyy", "#,##0", "#,##0", "#,##0"])
c = LineChart(); c.add_data(Reference(C, min_col=2, max_col=3, min_row=1, max_row=len(J) + 1), titles_from_data=True); c.set_categories(Reference(C, min_col=1, min_row=2, max_row=len(J) + 1)); c.title = "Conto da 60.000 $"; c.height, c.width = 9, 22; c.roundedCorners = False; c.legend.overlay = False; c.title.overlay = False; c.x_axis.delete = c.y_axis.delete = False; c.x_axis.number_format = "mm/yy"; c.x_axis.tickLblSkip = 26; c.y_axis.number_format = "#,##0"
for s, col in zip(c.series, ("2F5BEA", "E08A1E")): s.graphicalProperties.line.solidFill = col; s.graphicalProperties.line.width = 19000; s.smooth = False
R.add_chart(c, "D5"); X = [("Quando", "Candela giornaliera (UTC) rossa e RSI 14 sotto 50. Si vende alle 12:00 UTC del giorno dopo la chiusura."), ("Che cosa", "Una put BTC con scadenza il venerdì più vicino a 30 giorni (20-50), prezzo d'esercizio non sopra BTC, premio più vicino al 5%."), ("Uscita", "Si ricompra quando costa metà del premio incassato. Altrimenti scadenza. Il post non prevede stop."), ("Quanto", "Una posizione per volta, garantita per intero dal contante, senza leva."), ("Costi", "5% del premio per lato, commissioni Deribit, esercizio 0,02%."), ("Scelte mie", "Il post non indica durata dell'RSI, quale media mobile né il sottostante: ho usato RSI 14, media a 200 giorni e BTC. Regole scritte prima di vedere i risultati.")]
riga(G, 1, ["Regola", "Come l'ho provata"], b=True)
for i, x in enumerate(X): riga(G, 2 + i, x); G.row_dimensions[2 + i].height = 32
W.save("Put_RSI_report.xlsx"); print(N, e.iloc[-1])
