"""Excel delle operazioni della regola sopravvissuta: capitale e rischio modificabili, tutto ricalcolato con formule."""
import json, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter as L
OUT = sys.argv[1]; t = pd.read_csv("operazioni.csv", parse_dates=["ingresso", "uscita"]); N = len(t); Z = N + 5
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k); GR = PatternFill("solid", fgColor="E8ECF5"); GI = PatternFill("solid", fgColor="FFF2B3"); B = Border(bottom=Side(style="thin", color="D5D9E3"))
wb = Workbook()
def foglio(n, titolo, sotto, w):
    s = wb.create_sheet(n); s.sheet_view.showGridLines = False; s["A1"] = titolo; s["A1"].font = F(size=15, bold=True); s["A2"] = sotto; s["A2"].font = F(color="5A6275")
    for i, x in enumerate(w, 1): s.column_dimensions[L(i)].width = x
    return s
def testa(s, r, v):
    for i, x in enumerate(v, 1): c = s.cell(r, i, x); c.font = F(bold=True); c.fill = GR; c.alignment = Alignment(wrap_text=True, vertical="center")
def righe(s, r, R, fm={}):
    for q in R:
        for i, x in enumerate(q, 1):
            c = s.cell(r, i, x); c.font = F(bold=i == 1); c.border = B; c.alignment = Alignment(wrap_text=True, vertical="top")
            if i in fm and not isinstance(x, str): c.number_format = fm[i]
        r += 1
    return r
wb.remove(wb.active); a = foglio("Riepilogo", "Range settimanale su BTC: riconquista del mid", "Dal 01/01/2018 al 23/12/2026. Le celle gialle si possono cambiare: tutto si ricalcola.", [38, 18, 18, 18, 44])
o = foglio("Operazioni", "Tutte le operazioni", "Rendimento sul prezzo già al netto di commissioni, scivolamento e funding.", [6, 9, 17, 17, 9, 12, 11, 12, 12, 13, 12, 13, 13, 12])
testa(o, 4, ["N.", "Lato", "Ingresso (UTC)", "Uscita (UTC)", "Ore", "Prezzo ingresso", "Distanza stop", "Distanza obiettivo", "Rendimento netto", "Quota del conto usata", "Guadagno $", "Conto $", "Calo dal massimo", "Anno"]); o.row_dimensions[4].height = 30
for i, x in enumerate(t.itertuples(), 1):
    r = i + 4; v = [i, "Long" if x.lato > 0 else "Short", x.ingresso.to_pydatetime(), x.uscita.to_pydatetime(), f"=(D{r}-C{r})*24", x.p_in, x.sd, x.tp, x.r, f"=MIN(Riepilogo!$B$6,Riepilogo!$B$5/G{r})", f"=J{r}*I{r}*{'Riepilogo!$B$4' if i == 1 else f'L{r-1}'}", f"={'Riepilogo!$B$4' if i == 1 else f'L{r-1}'}+K{r}", f"=1-L{r}/MAX(Riepilogo!$B$4,L$5:L{r})", f"=YEAR(C{r})"]
    for k, y in enumerate(v, 1):
        c = o.cell(r, k, y); c.font = F(); c.border = B; c.number_format = {3: "dd/mm/yyyy hh:mm", 4: "dd/mm/yyyy hh:mm", 5: "0", 6: "#,##0", 7: "0.0%", 8: "0.0%", 9: "0.0%", 10: "0%", 11: "#,##0;[Red]-#,##0", 12: "#,##0", 13: "0.0%", 14: "0"}.get(k, "General")
U = N + 4; o.freeze_panes = "C5"; o.auto_filter.ref = f"A4:N{U}"
for z in (f"I5:I{U}",): o.conditional_formatting.add(z, CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C0392B"))); o.conditional_formatting.add(z, CellIsRule(operator="greaterThan", formula=["0"], font=Font(color="1E8449")))
for r, (n, v, f, no) in enumerate((("Capitale iniziale ($)", 10000, "#,##0", "Valore richiesto: 10.000 $"), ("Rischio per operazione", .02, "0.0%", "Quota del conto persa se scatta lo stop"), ("Quota massima del conto", 1, "0%", "100% = senza leva")), 4):
    a.cell(r, 1, n).font = F(bold=True); c = a.cell(r, 2, v); c.fill = GI; c.number_format = f; c.font = F(color="0000FF"); a.cell(r, 5, no).font = F(color="5A6275")
testa(a, 8, ["", "Tutto", "2018–2022 (scelta)", "2023–2026 (prova)", "Nota"]); op = lambda c: f"Operazioni!${c}$5:${c}${U}"; k = int((t.ingresso < "2023").sum()) + 4; P = ((5, U), (5, k), (k + 1, U)); R = lambda c, p: f"Operazioni!${c}${p[0]}:${c}${p[1]}"
ini = lambda p: "$B$4" if p[0] == 5 else f"Operazioni!$L${p[0]-1}"
M = [("Operazioni", lambda p: f"=COUNT({R('I',p)})", "0", ""), ("Vinte", lambda p: f"=COUNTIF({R('I',p)},\">0\")/COUNT({R('I',p)})", "0.0%", ""), ("Conto finale ($)", lambda p: f"=Operazioni!$L${p[1]}", "#,##0", "La terza colonna parte dal conto di fine 2022"), ("Rendimento del periodo", lambda p: f"=Operazioni!$L${p[1]}/{ini(p)}-1", "0.0%", ""),
     ("Calo massimo (a operazioni chiuse)", lambda p: f"=MAX({R('M',p)})", "0.0%", "Dentro le operazioni, con rischio 2%, arriva a 10,4%"), ("Utili / perdite", lambda p: f"=SUMIF({R('K',p)},\">0\")/-SUMIF({R('K',p)},\"<0\")", "0.00", "Sopra 1 guadagna"), ("Rendimento medio sul prezzo", lambda p: f"=AVERAGE({R('I',p)})", "0.00%", ""), ("Quota media del conto usata", lambda p: f"=AVERAGE({R('J',p)})", "0%", "")]
for r, (n, f, fm, no) in enumerate(M, 9):
    a.cell(r, 1, n).font = F(bold=True); a.cell(r, 5, no).font = F(color="5A6275")
    for j, p in enumerate(P, 2): c = a.cell(r, j, f(p)); c.number_format = fm; c.font = F(); c.border = B
testa(a, 19, ["Anno", "Operazioni", "Vinte", "Rendimento", ""])
for r, y in enumerate(range(2018, 2027), 20):
    i = t.index[t.ingresso.dt.year == y]; p = (i[0] + 5, i[-1] + 5)
    for j, (f, fm) in enumerate(((str(y), "@"), (f"=COUNTIF({op('N')},{y})", "0"), (f"=COUNTIFS({op('N')},{y},{op('I')},\">0\")/B{r}", "0%"), (f"=Operazioni!L{p[1]}/{ini(p)}-1", "0.0%")), 1): c = a.cell(r, j, f); c.number_format = fm; c.font = F(bold=j == 1); c.border = B
g = LineChart(); g.title = "Conto dopo ogni operazione ($)"; g.height, g.width = 8, 22; g.add_data(Reference(o, min_col=12, min_row=5, max_row=U)); g.legend = None; g.roundedCorners = False; g.title.overlay = False; g.x_axis.delete = g.y_axis.delete = False; g.y_axis.number_format = "#,##0"; g.x_axis.tickLblSkip = 20; g.series[0].graphicalProperties.line.solidFill = "2F4BE0"; g.series[0].graphicalProperties.line.width = 22000; g.series[0].smooth = False; a.add_chart(g, "A31")
s = foglio("Regola", "La regola, passo per passo", "Una posizione per volta, orari UTC.", [30, 60, 60]); testa(s, 4, ["", "Long", "Short"])
righe(s, 5, [["Range", "Massimo e minimo della settimana precedente (lunedì–domenica). Mid = metà.", "Uguale."], ["1. Preparazione", "Il prezzo tocca il quarto basso del range.", "Il prezzo tocca il quarto alto del range."], ["2. Segnale", "Una candela da 1 ora chiude sopra il mid.", "Una candela da 1 ora chiude sotto il mid."], ["3. Conferma", "La chiusura è sopra il VWAP mensile.", "La chiusura è sotto il VWAP mensile."], ["Obiettivo", "Range high.", "Range low."], ["Stop", "Minimo delle ultime 5 candele meno 0,25 ATR, distanza raddoppiata. Oltre il 10%: niente operazione.", "Speculare."], ["Scadenza", "14 giorni.", "14 giorni."], ["Quantità", "Se scatta lo stop si perde il 2% del conto; mai più del 100% del conto.", "Uguale."]])
s = foglio("Le 7 finaliste", "Le migliori del 2018–2022 alla prova del 2023–2026", "Scelte fra 146.880 combinazioni. Conto da 10.000 $, rischio 2%.", [74, 11, 10, 12, 10, 11, 12, 12, 12]); testa(s, 4, ["Regola", "Operazioni", "Vinte", "Conto finale", "Calo", "Utili / perdite", "p corretto", "ETH: conto finale", "Esito"])
righe(s, 5, [[x.regola, x.op, x.vinte / 100, x.fine, x.calo / 100, x.pf, x.p_holm, x.eth_fine, "Tiene su BTC, non su ETH" if x.fine > 1e4 else "Non tiene"] for x in pd.read_csv("prova.csv").itertuples()], {3: "0.0%", 4: "#,##0", 5: "0.0%", 6: "0.00", 7: "0.000", 8: "#,##0"})
s = foglio("Timeframe", "Stessa regola su timeframe diversi", "Conto da 10.000 $, rischio 2% per operazione.", [14, 20, 12, 10, 14, 10, 14]); testa(s, 4, ["Timeframe", "Periodo", "Operazioni", "Vinte", "Conto finale", "Calo", "Utili / perdite"]); T = json.load(open("cache/tf.json")); righe(s, 5, T, {4: "0.0%", 5: "#,##0", 6: "0.0%", 7: "0.00"})
s = foglio("Controlli", "Controlli di robustezza", "Fissati prima di eseguirli (PREREG.md, aggiunta 1).", [40, 62, 16]); testa(s, 4, ["Controllo", "Risultato", "Superato"]); righe(s, 5, json.load(open("cache/controlli.json")))
for s in wb: s.page_setup.orientation = "landscape"; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT)
