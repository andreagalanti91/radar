"""Excel delle operazioni della regola sopravvissuta: capitale e rischio modificabili, tutto ricalcolato con formule."""
import json, sys
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter as L
OUT = sys.argv[1]; TT = {"4h": pd.read_csv("operazioni_4h.csv", parse_dates=["ingresso", "uscita"]), "1h": pd.read_csv("operazioni_1h.csv", parse_dates=["ingresso", "uscita"])}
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
wb.remove(wb.active); a = foglio("Riepilogo", "Range settimanale su BTC: due versioni che guadagnano", "Dal 01/01/2018 al 23/12/2026. Le celle gialle si possono cambiare: tutto si ricalcola.", [38, 17, 17, 17, 4, 17, 17, 17, 46])
def operazioni(tf, t):
    NO = f"Operazioni {tf}"; N = len(t)
    o = foglio(NO, f"Tutte le operazioni, versione {tf}", "Rendimento sul prezzo già al netto di commissioni, scivolamento e funding.", [6, 9, 17, 17, 9, 12, 11, 12, 12, 13, 12, 13, 13, 12])
    testa(o, 4, ["N.", "Lato", "Ingresso (UTC)", "Uscita (UTC)", "Ore", "Prezzo ingresso", "Distanza stop", "Distanza obiettivo", "Rendimento netto", "Quota del conto usata", "Guadagno $", "Conto $", "Calo dal massimo", "Anno"]); o.row_dimensions[4].height = 30
    for i, x in enumerate(t.itertuples(), 1):
        r = i + 4; v = [i, "Long" if x.lato > 0 else "Short", x.ingresso.to_pydatetime(), x.uscita.to_pydatetime(), f"=(D{r}-C{r})*24", x.p_in, x.sd, x.tp, x.r, f"=MIN(Riepilogo!$B$6,Riepilogo!$B$5/G{r})", f"=J{r}*I{r}*{'Riepilogo!$B$4' if i == 1 else f'L{r-1}'}", f"={'Riepilogo!$B$4' if i == 1 else f'L{r-1}'}+K{r}", f"=1-L{r}/MAX(Riepilogo!$B$4,L$5:L{r})", f"=YEAR(C{r})"]
        for k, y in enumerate(v, 1):
            c = o.cell(r, k, y); c.font = F(); c.border = B; c.number_format = {3: "dd/mm/yyyy hh:mm", 4: "dd/mm/yyyy hh:mm", 5: "0", 6: "#,##0", 7: "0.0%", 8: "0.0%", 9: "0.0%", 10: "0%", 11: "#,##0;[Red]-#,##0", 12: "#,##0", 13: "0.0%", 14: "0"}.get(k, "General")
    U = N + 4; o.freeze_panes = "C5"; o.auto_filter.ref = f"A4:N{U}"
    for z in (f"I5:I{U}",): o.conditional_formatting.add(z, CellIsRule(operator="lessThan", formula=["0"], font=Font(color="C0392B"))); o.conditional_formatting.add(z, CellIsRule(operator="greaterThan", formula=["0"], font=Font(color="1E8449")))
    return U
for r, (n, v, f, no) in enumerate((("Capitale iniziale ($)", 10000, "#,##0", "Valore richiesto: 10.000 $"), ("Rischio per operazione", .02, "0.0%", "Quota del conto persa se scatta lo stop"), ("Quota massima del conto", 1, "0%", "100% = senza leva")), 4):
    a.cell(r, 1, n).font = F(bold=True); c = a.cell(r, 2, v); c.fill = GI; c.number_format = f; c.font = F(color="0000FF"); a.cell(r, 9, no).font = F(color="5A6275")

UU = {k: operazioni(k, t) for k, t in TT.items()}
testa(a, 8, ["", "4h: tutto", "4h: 2018–2022", "4h: 2023–2026", "", "1h: tutto", "1h: 2018–2022", "1h: 2023–2026", "Nota"])
for col, (tf, t) in zip((2, 6), TT.items()):
    S = f"'Operazioni {tf}'!"; U = UU[tf]; k = int((t.ingresso < "2023").sum()) + 4; P = ((5, U), (5, k), (k + 1, U)); R = lambda c, p: f"{S}${c}${p[0]}:${c}${p[1]}"; ini = lambda p: "$B$4" if p[0] == 5 else f"{S}$L${p[0]-1}"
    M = [("Operazioni", lambda p: f"=COUNT({R('I',p)})", "0", ""), ("Vinte", lambda p: f"=COUNTIF({R('I',p)},\">0\")/COUNT({R('I',p)})", "0.0%", ""), ("Conto finale ($)", lambda p: f"={S}$L${p[1]}", "#,##0", "2023–2026 parte dal conto di fine 2022"), ("Rendimento del periodo", lambda p: f"={S}$L${p[1]}/{ini(p)}-1", "0%", ""),
         ("Calo massimo (a operazioni chiuse)", lambda p: f"=MAX({R('M',p)})", "0.0%", "Contando anche i minimi dentro le operazioni: 4h 10,4%, 1h 13,6%"), ("Utili / perdite", lambda p: f"=SUMIF({R('K',p)},\">0\")/-SUMIF({R('K',p)},\"<0\")", "0.00", "Sopra 1 guadagna"), ("Rendimento medio sul prezzo", lambda p: f"=AVERAGE({R('I',p)})", "0.00%", "Per operazione, tolti i costi"), ("Quota media del conto usata", lambda p: f"=AVERAGE({R('J',p)})", "0%", "")]
    for r, (n, f, fm, no) in enumerate(M, 9):
        a.cell(r, 1, n).font = F(bold=True); a.cell(r, 9, no).font = F(color="5A6275")
        for j, p in enumerate(P, col): c = a.cell(r, j, f(p)); c.number_format = fm; c.font = F(); c.border = B
    testa_ = ["Operazioni", "Vinte", "Rendimento"]
    for j, x in enumerate(testa_, col): c = a.cell(19, j, f"{tf}: {x.lower()}"); c.font = F(bold=True); c.fill = GR
    c = a.cell(19, 1, "Anno"); c.font = F(bold=True); c.fill = GR
    for r, y in enumerate(range(2018, 2027), 20):
        i = t.index[t.ingresso.dt.year == y]; p = (i[0] + 5, i[-1] + 5); a.cell(r, 1, str(y)).font = F(bold=True)
        for j, (f, fm) in enumerate(((f"=COUNT({R('I',p)})", "0"), (f"=COUNTIF({R('I',p)},\">0\")/COUNT({R('I',p)})", "0%"), (f"={S}L{p[1]}/{ini(p)}-1", "0.0%")), col): c = a.cell(r, j, f); c.number_format = fm; c.font = F(); c.border = B
    g = LineChart(); g.title = f"Versione {tf}: conto dopo ogni operazione ($)"; g.height, g.width = 8, 18; g.add_data(Reference(wb[f"Operazioni {tf}"], min_col=12, min_row=5, max_row=U)); g.legend = None; g.roundedCorners = False; g.title.overlay = False; g.x_axis.delete = g.y_axis.delete = False; g.y_axis.number_format = "#,##0"; g.x_axis.tickLblSkip = 30; g.x_axis.tickMarkSkip = 30; g.series[0].graphicalProperties.line.solidFill = "2F4BE0"; g.series[0].graphicalProperties.line.width = 22000; g.series[0].smooth = False; a.add_chart(g, "A31" if tf == "4h" else "F31")
s = foglio("Regole", "Le due regole, passo per passo", "Orari UTC. Una posizione per volta. Lo short è l'inverso del long.", [24, 62, 62]); testa(s, 4, ["", "Versione 4h (più vincite, meno calo)", "Versione 1h (più guadagno)"])
righe(s, 5, [["Range", "Massimo e minimo della settimana precedente, da lunedì a domenica. Il mid è la metà.", "Uguale."], ["Preparazione", "Il prezzo tocca il quarto basso del range (per il long) o il quarto alto (per lo short).", "Uguale."], ["Segnale", "La candela 4h chiude oltre il mid.", "La candela 1h chiude oltre il mid."],
  ["Conferma", "Chiusura sopra il VWAP mensile per il long, sotto per lo short.", "Almeno 4 su 7: volume sopra 1,5 volte la media; più acquisti aggressivi; lato del VWAP mensile; lato del VWAP giornaliero; POC davanti al prezzo; lato della media a 200 giorni; mercato laterale."],
  ["Obiettivo", "Range high per il long, range low per lo short.", "Due volte la distanza dello stop."], ["Stop", "Oltre il minimo (o massimo) delle ultime 5 candele, più 0,25 ATR. Se supera il 10% non si entra.", "Uguale, su candele 1h."], ["Durata massima", "30 giorni.", "14 giorni."], ["Quantità", "Se scatta lo stop si perde il 2% del conto. Mai più del 100% del conto.", "Uguale."]])
J = json.load(open("cache/altre.json")); C9 = ["Regola", "Operazioni", "Vinte", "Conto finale", "All'anno", "Calo", "Utili / perdite", "Anni in utile (su 9)", "Solo 2018–22", "Solo 2023–26", "Su ETH"]; f9 = {3: "0.0%", 4: "#,##0", 5: "0.0%", 6: "0.0%", 7: "0.00", 9: "#,##0", 10: "#,##0", 11: "#,##0"}; rr = lambda L_: [[x["regola"], x["op"], x["vinte"] / 100, x["conto"], x["annuo"] / 100, x["calo"] / 100, x["pf"], x["anni"], float(x["p1"]), float(x["p2"]), x["eth"]] for x in L_]
s = foglio("Altre in utile", "Le altre combinazioni che guadagnano", "Da 10.000 $, 2018–2026, rischio 2%. Elenco fatto guardando tutto il passato: i risultati futuri vanno attesi più bassi. Sigle dei filtri: V volume alto, D acquisti aggressivi, M VWAP mensile, Y VWAP giornaliero, P POC, T media 200 giorni, L mercato laterale.", [84, 11, 9, 12, 10, 9, 10, 12, 12, 12, 11]); s["A4"] = "Tante vincite e poco calo (vinte almeno 55%, calo fino a 15%)"; s["A4"].font = F(bold=True, size=12); testa(s, 5, C9); q = righe(s, 6, rr(J["A"]), f9); s.cell(q + 1, 1, "Più guadagno (calo fino a 25%)").font = F(bold=True, size=12); testa(s, q + 2, C9); q = righe(s, q + 3, rr(J["D"]), f9); s.cell(q + 1, 1, "Le 7 scelte sul solo 2018–2022").font = F(bold=True, size=12); testa(s, q + 2, C9); righe(s, q + 3, rr(J["F"]), f9)
s = foglio("Timeframe", "Le due regole su timeframe diversi", "Da 10.000 $, rischio 2%.", [22, 14, 12, 10, 14, 10, 14]); q = 4; TFJ = json.load(open("cache/tf.json"))
for k in ("4h", "1h"): s.cell(q, 1, f"Regola della versione {k}").font = F(bold=True, size=12); testa(s, q + 1, ["Timeframe", "Periodo", "Operazioni", "Vinte", "Conto finale", "Calo", "Utili / perdite"]); q = righe(s, q + 2, TFJ[k], {4: "0.0%", 5: "#,##0", 6: "0.0%", 7: "0.00"}) + 1
MJ = json.load(open("cache/monete.json")); s = foglio("Altre monete", "Le stesse regole su monete mai usate per sceglierle", "Da 10.000 $, rischio 2%, dal 2018 o dalla quotazione.", [14, 12, 10, 14, 10, 4, 12, 10, 14, 10]); testa(s, 4, ["Moneta", "4h: op.", "4h: vinte", "4h: conto", "4h: calo", "", "1h: op.", "1h: vinte", "1h: conto", "1h: calo"]); righe(s, 5, [[x[0], *x[1:5], None, *y[1:5]] for x, y in zip(MJ["V4"], MJ["V5"])], {3: "0%", 4: "#,##0", 5: "0%", 8: "0%", 9: "#,##0", 10: "0%"})
s = foglio("Controlli", "Cosa regge e cosa no", "Le due versioni sono state trovate guardando anche gli anni recenti: servono prove nuove prima di usarle con denaro.", [40, 70, 16]); testa(s, 4, ["Controllo", "Risultato", "Superato"]); righe(s, 5, json.load(open("controlli.json")))
for s in wb: s.page_setup.orientation = "landscape"; s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0; s.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(OUT)
