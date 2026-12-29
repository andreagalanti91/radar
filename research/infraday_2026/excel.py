import json, pickle, datetime as dt; import numpy as np, b as B, pr as p
from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment, Border, Side; from openpyxl.chart import LineChart, BarChart, Reference; from openpyxl.utils import get_column_letter as L
O = json.load(open("operazioni_2026.json")); PV = json.load(open("prova.json")); SC = json.load(open("scelta.json"))["scelta"]; W = Workbook(); F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k); TE = PatternFill("solid", fgColor="1F3A5F"); IN = PatternFill("solid", fgColor="FFF2CC"); RI = Border(bottom=Side(style="thin", color="D9D9D9"))
PC, US, PZ = '+0.00%;-0.00%;0.00%', '#,##0', '#,##0.0'
def testa(ws, r, v):
    for j, x in enumerate(v, 1): c = ws.cell(r, j, x); c.font = F(bold=True, color="FFFFFF"); c.fill = TE; c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    ws.row_dimensions[r].height = 54
def riga(ws, r, v, fm=()):
    for j, x in enumerate(v, 1):
        c = ws.cell(r, j, x); c.font = F(); c.border = RI
        if j <= len(fm) and fm[j - 1]: c.number_format = fm[j - 1]
def larg(ws, w):
    for j, x in enumerate(w, 1): ws.column_dimensions[L(j)].width = x
R = W.active; R.title = "Riepilogo"; FO = {"forte": "Forti", "medio": "Medi", "debole": "Deboli"}; U = {}
for g, nome in FO.items():
    ws = W.create_sheet(nome); o = O[g]; ws["A1"] = f"Tocchi {nome.lower()} di BTC nel 2026: tutte le operazioni"; ws["A1"].font = F(bold=True, size=13); ws["A2"] = "Ore italiane. Costi compresi. «Risultato %» è sul valore della posizione, senza leva. Conto: 60.000 $, rischio per operazione nel foglio Riepilogo."; ws["A2"].font = F(italic=True, color="666666")
    testa(ws, 4, ["N.", "Apertura", "Verso", "Livello", "Ingresso", "Stop", "Uscita", "Chiusura", "Motivo", "Durata (ore)", "Costi %", "Risultato %", "Totale % (somma)", "Rischio allo stop %", "Conto $", "Calo dal massimo", "Mese"]); n0 = 5; n1 = 4 + len(o)
    for i, x in enumerate(o):
        r = n0 + i; ap, ch = (dt.datetime.strptime(x[k], "%Y-%m-%d %H:%M") for k in ("apre", "chiude")); lordo = (x["uscita"] / x["px"] - 1) * x["d"]
        riga(ws, r, [i + 1, ap, "LONG" if x["d"] > 0 else "SHORT", x["l"], x["px"], x["stop"], x["uscita"], ch, x["esito"], f"=(H{r}-B{r})*24", lordo - x["r"], f'=IF(C{r}="LONG",G{r}/E{r}-1,1-G{r}/E{r})-K{r}', f"=SUM(L${n0}:L{r})", x["per"], f"={'Riepilogo!$B$4' if i == 0 else f'O{r-1}'}*(1+MIN(1,Riepilogo!$B$5/N{r})*L{r})", f"=O{r}/MAX(Riepilogo!$B$4,O${n0}:O{r})-1", f"=MONTH(B{r})"], [None, "dd/mm/yyyy hh:mm", None, PZ, PZ, PZ, PZ, "dd/mm/yyyy hh:mm", None, "0.0", "0.00%", PC, PC, "0.00%", US, PC, "0"])
        ws.cell(r, 12).font = F(bold=True, color="1B7F3B" if x["r"] > 0 else "B3261E")
    larg(ws, [6, 19, 9, 11, 11, 11, 11, 19, 12, 10, 9, 12, 13, 12, 11, 12, 7]); ws.freeze_panes = "D5"; ws.auto_filter.ref = f"A4:Q{n1}"; U[g] = (nome, n0, n1)
    c = LineChart(); c.title = f"{nome}: totale % durante il 2026"; c.add_data(Reference(ws, min_col=13, min_row=n0, max_row=n1), titles_from_data=False); c.legend = None; c.height, c.width = 8, 18; c.y_axis.number_format = "0%"; c.x_axis.title = "Numero dell'operazione"; c.x_axis.delete = c.y_axis.delete = False; c.roundedCorners = False; c.title.overlay = False; c.x_axis.title.overlay = False; c.series[0].smooth = False; c.series[0].graphicalProperties.line.solidFill = "2A78D6"; c.series[0].graphicalProperties.line.width = 25400; c.x_axis.tickLblSkip = max(1, len(o) // 13); ws.add_chart(c, "S4")
R["A1"] = "Infraday (livelli Dwell) nel 2026: BTC, 1 gennaio - 28 dicembre"; R["A1"].font = F(bold=True, size=14); R["A2"] = "Le celle gialle si possono cambiare: il conto si ricalcola."; R["A2"].font = F(italic=True, color="666666")
for r, (a, v, f) in enumerate((("Capitale iniziale $", 60000, US), ("Rischio per operazione", .005, "0.0%"), ("Leva per la colonna «sul margine»", 10, "0")), 4): R.cell(r, 1, a).font = F(); c = R.cell(r, 2, v); c.font = F(color="0000FF"); c.fill = IN; c.number_format = f
testa(R, 8, ["Quali tocchi", "Operazioni", "Vinte", "Vinte %", "Vincita media", "Perdita media", "Totale % (somma)", "Totale % a tutto capitale, senza leva", "Conto finale $", "Conto %", "Calo massimo", "Guadagni / perdite", "Totale % sul margine con la leva"])
for r, (g, d) in enumerate((("forte", "Forti (la strategia Infraday)"), ("medio", "Medi"), ("debole", "Deboli")), 9):
    n, a, b = U[g]; l = f"{n}!L{a}:L{b}"; riga(R, r, [d, f"=COUNT({l})", f'=COUNTIF({l},">0")', f"=C{r}/B{r}", f'=AVERAGEIF({l},">0")', f'=AVERAGEIF({l},"<=0")', f"=SUM({l})", f"=SUMPRODUCT(EXP(SUMPRODUCT(LN(1+{l}))))-1", f"={n}!O{b}", f"=I{r}/$B$4-1", f"=MIN({n}!P{a}:P{b})", f'=SUMIF({l},">0")/-SUMIF({l},"<0")', f"=G{r}*$B$6"], [None, "0", "0", "0%", PC, PC, PC, PC, US, PC, PC, "0.00", PC])
R["A13"] = "Forti, per verso"; R["A13"].font = F(bold=True, size=12); testa(R, 14, ["Verso", "Operazioni", "Vinte", "Vinte %", "Totale % (somma)"]); n, a, b = U["forte"]
for r, v in ((15, "LONG"), (16, "SHORT")): riga(R, r, [v, f'=COUNTIF({n}!C{a}:C{b},A{r})', f'=COUNTIFS({n}!C{a}:C{b},A{r},{n}!L{a}:L{b},">0")', f"=C{r}/B{r}", f"=SUMIF({n}!C{a}:C{b},A{r},{n}!L{a}:L{b})"], [None, "0", "0", "0%", PC])
R["A18"] = "Mese per mese (totale %, somma)"; R["A18"].font = F(bold=True, size=12); testa(R, 19, ["Mese", "Forti: operazioni", "Forti", "Medi: operazioni", "Medi", "Deboli: operazioni", "Deboli"])
for m, nm in enumerate("Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre".split(), 1):
    v = [nm]
    for g in FO: n, a, b = U[g]; v += [f"=COUNTIF({n}!Q{a}:Q{b},{m})", f"=SUMIF({n}!Q{a}:Q{b},{m},{n}!L{a}:L{b})"]
    riga(R, 19 + m, v, [None, "0", PC, "0", PC, "0", PC])
riga(R, 32, ["Totale", *[f"=SUM({L(j)}20:{L(j)}31)" for j in range(2, 8)]], [None, "0", PC, "0", PC, "0", PC])
for c in R[32]: c.font = F(bold=True)
larg(R, [34, 13, 12, 13, 14, 13, 14, 16, 13, 11, 11, 11, 16])
# anni
Y = W.create_sheet("Anni 2018-2026"); Y["A1"] = "La stessa regola anno per anno (BTC, forti; ogni anno riparte da 60.000 $, rischio 0,5%)"; Y["A1"].font = F(bold=True, size=13); testa(Y, 3, ["Anno", "Operazioni", "Vinte %", "Totale % (somma)", "Conto $", "Conto %", "Medi: totale %", "Deboli: totale %"]); T = pickle.load(open(p.K / "TB.pkl", "rb"))["BTC"]; u = {g: p.opera(T, T["grado"] == g) for g in (0, 1, 2)}
for r, y in enumerate(range(2018, 2027), 4):
    q = {g: x["r"][x["y"] == y] for g, x in u.items()}; f = [len(q[2]), float((q[2] > 0).mean()), float(q[2].sum()), p.r.conto(u[2], y, y)["fine"], None, float(q[1].sum()), float(q[0].sum())]; f[4] = f"=E{r}/60000-1"
    if y == 2026: f = ["=Riepilogo!B9", "=Riepilogo!D9", "=Riepilogo!G9", "=Riepilogo!I9", f"=E{r}/60000-1", "=Riepilogo!G10", "=Riepilogo!G11"]
    riga(Y, r, [str(y), *f], [None, "0", "0%", PC, US, PC, PC, PC])
riga(Y, 13, ["Totale", "=SUM(B4:B12)", "=SUMPRODUCT(B4:B12,C4:C12)/B13", "=SUM(D4:D12)", None, None, "=SUM(G4:G12)", "=SUM(H4:H12)"], [None, "0", "0%", PC, US, PC, PC, PC]); [setattr(c, "font", F(bold=True)) for c in Y[13]]; larg(Y, [10, 12, 11, 16, 12, 11, 16, 16])
Y["A15"] = "Fonte: archivio dello studio (candele Binance al minuto) 2018-2025; 2026 dai fogli di questo file."; Y["A15"].font = F(italic=True, color="666666")
c = BarChart(); c.title = "Forti: totale % per anno"; c.add_data(Reference(Y, min_col=4, min_row=4, max_row=12)); c.set_categories(Reference(Y, min_col=1, min_row=4, max_row=12)); c.legend = None; c.height, c.width = 8, 16; c.gapWidth = 80; c.x_axis.delete = c.y_axis.delete = False; c.roundedCorners = False; c.title.overlay = False; c.y_axis.number_format = "0%"; c.x_axis.tickLblPos = "low"; c.series[0].graphicalProperties.solidFill = "2A78D6"; c.series[0].invertIfNegative = False; Y.add_chart(c, "J3")
# modifiche
M = W.create_sheet("Modifiche provate"); M["A1"] = "Sei modifiche: scelte sul 2018-2025, provate sul 2026"; M["A1"].font = F(bold=True, size=13); M["A2"] = "«R» = risultato medio in volte il rischio (+0,10 = si guadagna il 10% di ciò che si rischia). Conto BTC da 60.000 $ a rischio 0,5%."; M["A2"].font = F(italic=True, color="666666"); testa(M, 4, ["Modifica", "BTC 2018-25 R", "Sei monete 2018-25 R", "Finalista", "12 monete 2026: tocchi", "12 monete 2026 R", "BTC 2026: operazioni", "BTC 2026: conto $", "BTC 2026 %", "BTC 2018-26: conto $", "Calo 2018-26", "Esito"])
for r, (s, v) in enumerate(SC.items(), 5): k = "+".join(map(str, v["n"])) or "base"; q = PV[k]; riga(M, r, [s, v["btc"][1], v["sei"][1], "sì" if q["finalista"] else "—", q["casi"], q["media"], q["btc"]["n"], q["btc"]["fine"], f"=H{r}/60000-1", q["tutto"]["fine"], -q["tutto"]["dd"], "—" if k == "base" else "non passa" if q["finalista"] else "non scelta sul passato"], [None, "+0.000;-0.000", "+0.000;-0.000", None, "0", "+0.000;-0.000", "0", US, PC, US, "0.0%", None])
q = PV["1+2"]; riga(M, 12, ["1 e 2 insieme", None, None, "sì", q["casi"], q["media"], q["btc"]["n"], q["btc"]["fine"], "=H12/60000-1", q["tutto"]["fine"], -q["tutto"]["dd"], "non passa"], [None, None, None, None, "0", "+0.000;-0.000", "0", US, PC, US, "0.0%", None]); larg(M, [26, 13, 14, 11, 14, 14, 13, 13, 11, 14, 11, 24])
D = ["1 corsa vera: la corsa di 24 ore supera anche la volatilità tipica della moneta.", "2 mercato mosso: solo quando la volatilità è sopra la mediana dell'ultimo anno.", "3 stop su misura: metà della volatilità giornaliera, fra 0,8% e 3%.", "4 freno agli errori: ci si ferma quando gli ultimi 20 tocchi forti sono in perdita.", "5 niente fine settimana: nessun ingresso sabato e domenica.", "6 autotaratura: ogni mese il piano migliore degli ultimi 3 anni fra 48."]
for i, x in enumerate(D, 14): M.cell(i, 1, x).font = F()
N = W.create_sheet("Come leggere"); larg(N, [130])
for i, x in enumerate(["Regole", "Tocco forte: livello Dwell del giorno, raggiunto con una corsa di almeno il 3% in 24 ore. Da sotto SHORT, da sopra LONG.", "Tocco medio: corsa di almeno il 3% verso un livello dei giorni passati. Tocco debole: senza corsa.", "Ingresso 0,1% prima del livello, stop 1,5% oltre il livello, obiettivo 0,1% prima del livello successivo se dista fra 0,8% e 6%, altrimenti 2%. Massimo 10 giorni.", "Una posizione alla volta per ogni gruppo: un tocco arrivato con la posizione aperta non viene contato.", "Costi: 0,02% per ordine limite, 0,07% allo stop, 0,03% al giorno sui long. Se nello stesso minuto ci sono stop e obiettivo, vale lo stop.", "Dati e limiti", "Candele al minuto Binance fino al 23/12/2026; dal 24 al 28/12 il motore del sito (OKX), stesso calcolo. Prezzi reali di Bitget possono differire di poco.", "È una ricostruzione: non sono operazioni eseguite. Si suppone che ogni ordine limite sia stato preso al tocco.", "Un'operazione su un tocco debole del 28/12 è ancora aperta e non è contata.", "Il totale sul margine moltiplica la somma per la leva: non tiene conto della liquidazione."], 1): N.cell(i, 1, x).font = F(bold=x in ("Regole", "Dati e limiti"), size=12 if x in ("Regole", "Dati e limiti") else 10); N.cell(i, 1).alignment = Alignment(wrap_text=True)
W.save("Infraday_2026_report.xlsx")
