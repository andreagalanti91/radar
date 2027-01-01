"""Diario Dwell BTC: tutte le operazioni 2018-2026 di Infraday e Rottura (stesse serie di excel.py), in Excel con formule e, per il sito, il 2026 in json.
Uso: diario.py <file excel> <json per il sito> [<json privato con le operazioni dell'utente, mai nel repository>]"""
import sys, re; src = open("excel.py", encoding="utf-8").read(); exec(src[:src.index("RI = {k:")])
RO = ZoneInfo("Europe/Rome"); ora = lambda m: D.datetime.fromtimestamp((t0 + int(m)) * 60, D.timezone.utc).astimezone(RO).replace(tzinfo=None); MOT = lambda i: {1: "stop", 2: "obiettivo", 3: "pari", 4: "aperta al 31/12" if un["fine"][i] >= z.n - 1 else "tempo scaduto"}[int(un["mot"][i])]
T = ["Infraday" if t == "rimbalzo" else "Rottura" for t in np.asarray(tipo)[oo]] if len(set(tipo)) == 2 and not np.array_equal(tipo, np.asarray(tipo)[oo]) and len(a_["e"]) == list(tipo[:len(a_["e"])]).count(tipo[0]) else ["Infraday" if t == "rimbalzo" else "Rottura" for t in tipo]
assert T.count("Infraday") == 528 and T.count("Rottura") == 343, (T.count("Infraday"), T.count("Rottura"))
ei = {(int(e), int(d)) for e, d in zip(a_["e"], a_["d"])}; assert all((int(un["e"][i]), int(un["d"][i])) in ei for i in range(len(T)) if T[i] == "Infraday")
O = [dict(a=ora(un["e"][i]), b=ora(un["fine"][i]), ms=int((t0 + un["e"][i]) * 60000), fs=int((t0 + un["fine"][i]) * 60000), regola=T[i], d=int(un["d"][i]), px=float(un["px"][i]), r=float(un["r"][i]), R=float(un["R"][i]), m=MOT(i), y=int(un["y"][i])) for i in range(len(T))]; O26 = [o for o in O if o["y"] == 2026]
json.dump([[o["ms"], o["fs"], 0 if o["regola"] == "Infraday" else 1, o["d"], round(o["px"]), round(100 * o["r"], 2), round(100 * o["R"], 2), o["m"][0]] for o in O26], open(sys.argv[2], "w"), separators=(",", ":"))
print(len(O), len(O26), {k: sum(o["r"] > 0 for o in O26 if o["regola"] == k) for k in ("Infraday", "Rottura")}, "chiuse in un anno diverso", sum(o["b"].year != o["y"] for o in O))
from openpyxl import Workbook; from openpyxl.styles import Font, PatternFill, Alignment; from openpyxl.utils import get_column_letter as L; from openpyxl.chart import LineChart, Reference
W = Workbook(); F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k); TE, IN = PatternFill("solid", fgColor="1F3A5F"), PatternFill("solid", fgColor="FFF2CC"); PC, US, DT = '+0.00%;-0.00%;0.00%', '#,##0', 'dd/mm/yyyy hh:mm'
def testa(w, r, v):
    for j, x in enumerate(v, 1): c = w.cell(r, j, x); c.font = F(bold=True, color="FFFFFF"); c.fill = TE; c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
    w.row_dimensions[r].height = 34
def riga(w, r, v, fm=(), giallo=False):
    for j, x in enumerate(v, 1):
        c = w.cell(r, j, x); c.font = F(color="0000FF") if giallo else F()
        if giallo: c.fill = IN
        if j <= len(fm) and fm[j - 1]: c.number_format = fm[j - 1]
def titolo(w, t, s, larg):
    w["A1"] = t; w["A1"].font = F(bold=True, size=14); w["A2"] = s; w["A2"].font = F(italic=True, color="666666")
    for j, x in enumerate(larg, 1): w.column_dimensions[L(j)].width = x
P_ = W.active; P_.title = "Performance"; titolo(P_, "Diario Dwell BTC: performance", "Le celle gialle si possono cambiare: tutti i conti si ricalcolano. Costi compresi, senza leva.", [30, 13, 11, 12, 16, 15, 17, 17])
riga(P_, 4, ["Capitale iniziale $", 60000], [None, US]); riga(P_, 5, ["Rischio per operazione", .005], [None, "0.0%"])
for r in (4, 5): P_.cell(r, 2).fill = IN; P_.cell(r, 2).font = F(color="0000FF")
H = ["N.", "Regola", "Verso", "Apertura", "Ingresso $", "Chiusura", "Motivo", "Risultato %", "Rischio allo stop %", "Conto insieme $", "Conto Infraday $", "Conto Rottura $", "Calo insieme", "Calo Infraday", "Calo Rottura", "Anno", "Mese"]
def foglio(nome, Q_, t):
    w = W.create_sheet(nome); titolo(w, t, "Ore italiane, in ordine di chiusura. Risultato sul valore della posizione, senza leva, costi compresi. Anno e mese di apertura.", [6, 11, 9, 17, 12, 17, 15, 12, 12, 14, 14, 14, 11, 11, 11, 8, 8]); testa(w, 4, H); n = 4 + len(Q_)
    for q, o in enumerate(Q_):
        r = 5 + q; p = lambda c: "Performance!$B$4" if not q else f"{c}{r-1}"; k = f"(1+Performance!$B$5/I{r}*H{r})"
        riga(w, r, [q + 1, o["regola"], "LONG" if o["d"] > 0 else "SHORT", o["a"], o["px"], o["b"], o["m"], o["r"], o["R"], f"={p('J')}*{k}", f'=IF(B{r}="Infraday",{p("K")}*{k},{p("K")})', f'=IF(B{r}="Rottura",{p("L")}*{k},{p("L")})'] + [f"={c}{r}/MAX(Performance!$B$4,{c}$5:{c}{r})-1" for c in "JKL"] + [o["y"], o["a"].month], ["0", None, None, DT, US, DT, None, PC, "0.00%", US, US, US, "0.0%", "0.0%", "0.0%", "0", "0"]); w.cell(r, 8).font = F(color="008000" if o["r"] > 0 else "C00000")
    w.freeze_panes = "D5"; w.auto_filter.ref = f"A4:{L(len(H))}{n}"; c = LineChart(); c.title = "Conto insieme"; c.add_data(Reference(w, min_col=10, min_row=5, max_row=n)); c.legend = None; c.title.overlay = False; c.roundedCorners = False; c.x_axis.delete = c.y_axis.delete = False; c.height, c.width = 8, 20; c.y_axis.scaling.min = 50000 if len(Q_) < 100 else None; c.y_axis.number_format = US; c.series[0].graphicalProperties.line.width = 16000; c.series[0].smooth = False; w.add_chart(c, "S4"); return n
n26, nT = foglio("Operazioni 2026", O26, "Tutte le operazioni del 2026 (backtest)"), foglio("Tutte dal 2018", O, "Tutte le operazioni 2018-2026 (backtest)")
testa(P_, 7, ["Backtest", "Operazioni", "In utile", "In utile %", "Somma risultati %", "Conto finale $", "Calo massimo alle chiusure", "Calo massimo con le perdite aperte"]); UF = {("Operazioni 2026", "Infraday"): .033, ("Operazioni 2026", "Rottura"): .025, ("Operazioni 2026", "Insieme"): .034, ("Tutte dal 2018", "Infraday"): .077, ("Tutte dal 2018", "Rottura"): .054, ("Tutte dal 2018", "Insieme"): .053}; r = 8
for s, n, t in (("Operazioni 2026", n26, "2026"), ("Tutte dal 2018", nT, "2018-2026")):
    for k, c, g in (("Infraday", "K", "N"), ("Rottura", "L", "O"), ("Insieme", "J", "M")):
        R_ = lambda x: f"'{s}'!${x}$5:${x}${n}"; u = "" if k == "Insieme" else f',{R_("B")},"{k}"'
        riga(P_, r, [f"{k}, {t}", f"=COUNTIFS({R_('H')},\"<>\"{u})", f"=COUNTIFS({R_('H')},\">0\"{u})", f"=C{r}/B{r}", f"=SUMIFS({R_('H')},{R_('H')},\"<>\"{u})", f"='{s}'!{c}{n}", f"=MIN({R_(g)})", UF[s, k]], [None, "0", "0", "0.0%", PC, US, "0.0%", "0.0%"]); r += 1
P_.cell(r, 1, "L'ultima colonna viene dallo studio (research/dwell_2026), minuto per minuto, e non si ricalcola. Nello studio il conto «Insieme» misura la posizione all'entrata: 60.254 $ nel 2026 e 101.925 $ dal 2018; qui alla chiusura, da cui la piccola differenza.").font = F(italic=True, color="666666"); r += 2
testa(P_, r, ["Anno (backtest)", "Operazioni", "In utile", "In utile %", "Somma risultati %", "Infraday: somma %", "Rottura: somma %", ""]); r += 1; a0 = r; X = lambda x: f"'Tutte dal 2018'!${x}$5:${x}${nT}"
for a in range(2018, 2027): riga(P_, r, [str(a), f"=COUNTIFS({X('P')},{a})", f"=COUNTIFS({X('P')},{a},{X('H')},\">0\")", f"=C{r}/B{r}", f"=SUMIFS({X('H')},{X('P')},{a})"] + [f'=SUMIFS({X("H")},{X("P")},{a},{X("B")},"{k}")' for k in ("Infraday", "Rottura")], [None, "0", "0", "0.0%", PC, PC, PC]); r += 1
r += 1; testa(P_, r, ["Mese del 2026 (backtest)", "Operazioni", "In utile", "In utile %", "Somma risultati %", "Infraday: somma %", "Rottura: somma %", ""]); r += 1; X = lambda x: f"'Operazioni 2026'!${x}$5:${x}${n26}"
for m_, a in enumerate("gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split(), 1): riga(P_, r, [a, f"=COUNTIFS({X('Q')},{m_})", f"=COUNTIFS({X('Q')},{m_},{X('H')},\">0\")", f'=IF(B{r}=0,"",C{r}/B{r})', f"=SUMIFS({X('H')},{X('Q')},{m_})"] + [f'=SUMIFS({X("H")},{X("Q")},{m_},{X("B")},"{k}")' for k in ("Infraday", "Rottura")], [None, "0", "0", "0.0%", PC, PC, PC]); r += 1
V = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {"sistema": [], "mie": []}; dt = lambda s: D.datetime.fromisoformat(s) if s and "T" in s else s
w = W.create_sheet("Diario dal vivo", 1); titolo(w, "Diario dal vivo: avvisi e operazioni del sistema", "Infraday conta dal 26/12/2026, Rottura dal 02/01/2027. Sulla carta: nessun ordine reale.", [17, 12, 9, 13, 13, 17, 13, 22, 60]); testa(w, 4, ["Apertura o avviso", "Regola", "Verso", "Ingresso $", "Obiettivo $", "Chiusura", "Risultato %", "Esito", "Nota"])
for q, x in enumerate(V["sistema"], 5): riga(w, q, [dt(x[0])] + x[1:5] + [dt(x[5])] + x[6:], [DT, None, None, US, US, DT, PC])
w.freeze_panes = "A5"
w = W.create_sheet("Le tue operazioni", 2); titolo(w, "Le tue operazioni su Bitget", "Scrivi nelle celle gialle; il totale e la percentuale si calcolano da soli. La prima riga è la tua operazione in corso.", [17, 9, 12, 9, 13, 14, 14, 14, 14, 12, 50]); testa(w, 4, ["Apertura", "Verso", "Ingresso $", "Leva", "Margine $", "Incassato $", "Ancora aperto $", "Totale $", "Totale % sul margine", "Stato", "Nota"])
for q in range(40):
    r = 5 + q; x = V["mie"][q] if q < len(V["mie"]) else [None] * 9; riga(w, r, [dt(x[0])] + x[1:7] + [None, None] + x[7:], [DT, None, "#,##0.0", "0", "#,##0.00", "#,##0.00", "#,##0.00"], True)
    for j, f, m in ((8, f'=IF(COUNT(F{r}:G{r})=0,"",SUM(F{r}:G{r}))', "#,##0.00"), (9, f'=IF(OR(H{r}="",N(E{r})=0),"",H{r}/E{r})', PC)): c = w.cell(r, j, f); c.font = F(); c.number_format = m; c.fill = PatternFill()
w.freeze_panes = "A5"; P_.freeze_panes = "B4"; W.save(sys.argv[1])
