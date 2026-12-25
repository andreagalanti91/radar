"""Excel della strategia Dwell: Dwell_strategia_copertura.xlsx"""
import sys, numpy as np, pandas as pd, h, m
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.chart import LineChart, Reference
from openpyxl.utils import get_column_letter as L
V = (0, 1, 1, 0, 1, 2); B = m.Min("BTC"); E = m.Min("ETH"); w = Workbook(); H = PatternFill("solid", fgColor="1F3A5F"); G = PatternFill("solid", fgColor="FFF2CC")
def foglio(n, tit, col, larg):
    s = w.create_sheet(n); s["A1"] = tit; s["A1"].font = Font(name="Arial", size=14, bold=True); s.sheet_view.showGridLines = False
    for i, (c, l) in enumerate(zip(col, larg), 1): k = s.cell(3, i, c); k.font = Font(name="Arial", bold=True, color="FFFFFF"); k.fill = H; k.alignment = Alignment(wrap_text=True, vertical="center"); s.column_dimensions[L(i)].width = l
    s.freeze_panes = "A4"; s.row_dimensions[3].height = 32; return s
def riga(s, r, vals, fm=None, b=False):
    for i, v in enumerate(vals, 1):
        c = s.cell(r, i, v); c.font = Font(name="Arial", size=10, bold=b)
        if fm and fm[i - 1]: c.number_format = fm[i - 1]
w.remove(w.active); s0 = foglio("Riepilogo", "Strategia Dwell: short o long al tocco, dopo una corsa del 3%", ["Voce", "BTC", "ETH"], [46, 18, 18]); P = "0.0%;-0.0%;0.0%"
s1 = foglio("Regole", "Le regole in parole semplici", ["Passo", "Regola"], [24, 96])
RG = [("1. Livello", "Livello Dwell del giorno: prezzo dove BTC è rimasto più a lungo negli ultimi 10 giorni (tempo e volume)."), ("2. Corsa", "Nelle 24 ore prima il prezzo deve essersi mosso di almeno il 3% verso il livello."), ("3. Ingresso", "Al tocco: SHORT se il prezzo arriva da sotto, LONG se arriva da sopra. Ordine limite lo 0,1% prima del livello."), ("4. Stop", "1,5% dal prezzo d'ingresso. Nessuna copertura."), ("5. Obiettivo", "2% dal prezzo d'ingresso. Se in 10 giorni non succede nulla si chiude."), ("6. Quantità", "Rischio 1% del capitale: posizione circa 63% del capitale, cioè 6,3% di margine a leva 10x."), ("7. A leva 10x", "Obiettivo = +20% del margine, stop = −15% del margine, più i costi. La liquidazione è a circa −9,5% del prezzo: lo stop arriva molto prima."), ("Costi usati", "0,02% ordini limite, 0,07% ordini a mercato, 0,03% al giorno di funding sui long."), ("Limite 1", "Regola scelta dopo aver visto i risultati fra 1.440 combinazioni: i numeri del passato sono ottimisti."), ("Limite 2", "Con costi doppi il guadagno sparisce: 10.000 $ diventano 10.015 $ su BTC."), ("Dati", "Candele al minuto Binance spot, 2018 - 24/12/2026.")]
for i, x in enumerate(RG, 4): riga(s1, i, x); s1.cell(i, 2).alignment = Alignment(wrap_text=True, vertical="top"); s1.cell(i, 1).font = Font(name="Arial", size=10, bold=True)
ops = {}
for sy, X in (("BTC", B), ("ETH", E)):
    t = h.opera(X, V); n = len(t["r"]); s = foglio(f"Operazioni {sy}", f"Operazioni {sy}: conto da 60.000 $, rischio 1%", ["N.", "Ingresso (UTC)", "Uscita (UTC)", "Verso", "Prezzo ingresso", "Uscita per", "Risultato sul prezzo, netto", "Risultato sul margine 10x", "Posizione $", "Margine 10x $", "Guadagno o perdita $", "Conto $", "Calo dal massimo", "Anno"], [6, 18, 18, 8, 13, 12, 14, 14, 13, 13, 14, 13, 12, 8])
    s["P3"], s["Q3"], s["P4"], s["Q4"], s["P5"], s["Q5"], s["P6"], s["Q6"] = "Dati modificabili", "", "Capitale iniziale $ (scelto dall'utente)", 60000, "Rischio per operazione", .01, "Stop più costi", .0159
    for a in "456": s[f"Q{a}"].fill = G; s[f"Q{a}"].font = Font(name="Arial", color="0000FF")
    s.column_dimensions["P"].width = 40; s.column_dimensions["Q"].width = 12; s["Q4"].number_format = "#,##0"; s["Q5"].number_format = "0.0%"; s["Q6"].number_format = "0.00%"
    d = lambda k: (X.g0 + pd.Timedelta(minutes=int(k))).to_pydatetime().replace(tzinfo=None); MO = {1: "stop", 2: "obiettivo", 3: "tempo"}
    for i in range(n):
        r = i + 4; riga(s, r, [i + 1, d(t["e"][i]), d(t["x"][i]), "long" if t["s"][i] > 0 else "short", round(t["p"][i], 2), MO[int(t["mot"][i])], round(t["r"][i], 6), f"=G{r}*10", f"=MIN(1,$Q$5/$Q$6)*" + ("$Q$4" if i == 0 else f"L{r-1}"), f"=I{r}/10", f"=I{r}*G{r}", (f"=$Q$4" if i == 0 else f"=L{r-1}") + f"+K{r}", f"=1-L{r}/MAX($Q$4,L$4:L{r})", int(t["anno"][i])], [None, "dd/mm/yyyy hh:mm", "dd/mm/yyyy hh:mm", None, "#,##0.00", None, "0.00%", "0.0%", "#,##0", "#,##0", "#,##0", "#,##0", "0.0%", "0"])
    ch = LineChart(); ch.title = f"Conto {sy} ($)"; ch.height, ch.width = 9, 20; ch.add_data(Reference(s, min_col=12, min_row=3, max_row=n + 3), titles_from_data=True); ch.legend = None; ch.x_axis.delete = ch.y_axis.delete = False; ch.roundedCorners = False; ch.title.overlay = False; ch.series[0].graphicalProperties.line.width = 19000; ch.series[0].smooth = False; ch.x_axis.title = "Operazione n."; ch.x_axis.tickLblSkip = 50; ch.x_axis.title.overlay = False; s.add_chart(ch, "P9"); ops[sy] = n
q = lambda sy, f: f"='Operazioni {sy}'!" + f; R = lambda sy, c: f"'Operazioni {sy}'!{c}4:{c}{ops[sy]+3}"
RR = [("Capitale iniziale $", lambda y: f"='Operazioni {y}'!Q4", "#,##0"), ("Capitale finale $", lambda y: f"='Operazioni {y}'!L{ops[y]+3}", "#,##0"), ("Performance totale", None, P), ("Performance annua (9 anni)", None, P), ("Calo massimo (a operazione chiusa)", lambda y: f"=MAX({R(y,'M')})", P), ("Operazioni", lambda y: f"=COUNT({R(y,'A')})", "0"), ("Operazioni all'anno", None, "0"), ("Vinte", lambda y: f"=COUNTIF({R(y,'G')},\">0\")/COUNT({R(y,'G')})", P), ("Media per operazione sul margine 10x", lambda y: f"=AVERAGE({R(y,'H')})", "0.00%"), ("Guadagni / perdite (PF)", lambda y: f"=SUMIF({R(y,'K')},\">0\")/-SUMIF({R(y,'K')},\"<0\")", "0.00")]
for i, (n, f, fm) in enumerate(RR, 4):
    for c, y in ((2, "BTC"), (3, "ETH")): k = L(c); v = f(y) if f else {6: f"={k}5/{k}4-1", 7: f"=({k}5/{k}4)^(1/9)-1", 10: f"={k}9/9"}[i]; s0.cell(i, c, v).number_format = fm; s0.cell(i, c).font = Font(name="Arial", size=10, color="008000" if f else "000000")
    s0.cell(i, 1, n).font = Font(name="Arial", size=10)
import json, pathlib; NO = json.loads((pathlib.Path(__file__).parent / "cache" / "note.json").read_text()) if (pathlib.Path(__file__).parent / "cache" / "note.json").exists() else []
for i, x in enumerate(NO, 16): s0.cell(i, 1, x).font = Font(name="Arial", size=10, bold=i == 16)
s = foglio("Anno per anno", "Risultato di ogni anno (sul capitale di inizio anno)", ["Anno", "BTC", "Operazioni BTC", "ETH", "Operazioni ETH"], [10, 14, 16, 14, 16])
for i, y in enumerate(range(2018, 2027), 4):
    riga(s, i, [str(y)] + sum([[f"=SUMIF({R(k,'N')},{y},{R(k,'K')})/" + (f"'Operazioni {k}'!$Q$4" if y == 2018 else f"('Operazioni {k}'!$Q$4+SUMIF({R(k,'N')},\"<{y}\",{R(k,'K')}))"), f"=COUNTIF({R(k,'N')},{y})"] for k in ("BTC", "ETH")], []), [None, P, "0", P, "0"])
s = foglio("Con e senza copertura", "Stessi ingressi, cinque modi di difendersi (BTC 2018-2026, da 60.000 $, rischio 1%)", ["Ingresso", "Obiettivo", "Difesa", "Operazioni", "Vinte", "Capitale finale $", "Performance", "Calo massimo", "PF", "Media sul margine 10x", "ETH: performance"], [36, 14, 34, 12, 9, 14, 13, 12, 8, 14, 13]); r = 4
for f, c, no in ((0, 0, "Ogni tocco, senza filtro"), (0, 1, "Tocco dopo corsa 3%"), (0, 3, "Tocco dopo corsa 3% oltre il VWAP del mese"), (1, 0, "Ogni ritorno su livello in memoria")):
    for t in (0, 1, 2):
        for mo in range(5): v = (mo, 1, t, f, c, 2); o = h.opera(B, v); a = h.conto(o, 9, 2); e = h.conto(h.opera(E, v), 9, 2); riga(s, r, [no, ["1%", "2%", "livello dopo"][t], h.MODI[mo], a["n"], a["wr"], a["fine"] * 6, a["fine"] / 1e4 - 1, a["dd"], round(a["pf"], 2), o["r"].mean() * 10, e["fine"] / 1e4 - 1], [None, None, None, "0", "0%", "#,##0", P, P, "0.00", "0.00%", P], v == V); r += 1
s.auto_filter.ref = f"A3:K{r-1}"; s.cell(r + 1, 1, "In grassetto la strategia proposta. Difesa a −1,5%. Il calo qui conta anche le operazioni ancora aperte.").font = Font(name="Arial", size=9, italic=True)
w.save(sys.argv[1])
