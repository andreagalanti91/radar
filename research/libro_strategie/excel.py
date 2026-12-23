"""Excel del confronto: Confronto_strategie.xlsx (cruscotto con menu, tabella ordinabile, una pagina per strategia) e Operazioni_complete.xlsx (elenchi oltre MAXR righe).
Uso: LIBRO=<pkl> python excel.py <cartella> [1|2|12]. Poi ricalcolare con LibreOffice. I riferimenti ad altri fogli sono assoluti: ordinare una tabella non sposta i numeri."""
from dati import *
import xlsxwriter
from xlsxwriter.utility import xl_rowcol_to_cell as xc, xl_col_to_name as cn
DEST = Path(sys.argv[1]); QUALI = sys.argv[2] if len(sys.argv) > 2 else "12"; MAXR = 600; Q = ["#2F4CF0", "#C96A00", "#0EA47E", "#A3195B"]; NF = len(ORDINE)
TABC = {"W3.2 e varianti": "#2F4CF0", "Altcoin": "#0EA47E", "Opzioni": "#C96A00", "Oro": "#B8860B", "Sblocchi di token": "#A3195B", "Palestra": "#5B4DFF", "Modelli che imparano": "#0B8FB0", "Balzi e strappi": "#D6342A", "Dwell block": "#878E99", "Riferimento": "#555C68"}
NOMI_F = {"w32": "W3.2", "w32_opzioni": "W3.2 + opzioni", "conto_unico": "Conto unico", "due_7": "Due motori 7 giorni", "due_lun": "Due motori lunedì", "coro_C3": "W3.2 conto condiviso", "trx": "TRX", "w32_trx": "W3.2 + TRX", "w32_btc": "W3.2 solo BTC", "w32_eth": "W3.2 solo ETH", "solo_opzioni": "Solo opzioni", "libro": "Libro altcoin", "coro_C2": "Coro condiviso", "coro_C1": "Coro separati", "A1": "BTC-oro 8 sett", "A2": "BTC-oro 4-8-12", "A3": "BTC-oro vol", "A4": "W3.2 + oro", "C1": "Sblocchi short", "C2": "Sblocchi coperto", "C3": "Sblocchi -14+14", "C4": "Sblocchi BTC debole", "C1_w32": "W3.2 + sblocchi short", "C2_w32": "W3.2 + sblocchi coperto", "C3_w32": "W3.2 + sblocchi -14+14", "C4_w32": "W3.2 + sblocchi deb.", "S1": "Alt W3.2", "S2": "Alt W3.2 verso BTC", "S3": "Alt W3.2 flusso", "S4": "Alt W3.2 solo short", "R3": "Palestra R3", "w32_r3": "W3.2 40% + R3", "w32_rid": "W3.2 al 48%", "strappo4": "Strappo 4 monete", "strappo3": "Strappo 3 monete", "strappo32": "Strappo 32 monete", "rif_btc": "Tenere BTC", "rif_eth": "Tenere ETH"}
FOGLI = {}
for d in ORDINE:
    n = NOMI_F.get(d["id"]) or "".join(c for c in d["nome"].replace("Palestra crypto · ", "Pal ").replace("Palestra crypto + TradFi · ", "Pal cr+tf ").replace("Palestra TradFi · ", "Pal tradfi ").replace("Prime 50 · ", "Top50 ").replace("Modello che impara · ", "").replace("Dwell block · ", "Dwell ") if c not in "[]:*?/\\'’")[:27].strip(); m = n; i = 2
    while m.lower() in {x.lower() for x in FOGLI.values()}: m = f"{n[:25]} {i}"; i += 1
    FOGLI[d["id"]] = m
USD, PC = '$#,##0;[Red]-$#,##0', '0.0%;[Red]-0.0%'; TOP = ["Moneta", "Lato", "Entrata", "Uscita", "Giorni", "Prezzo entrata $", "Prezzo uscita $", "Importo $", "Guadagno $", "Guadagno %", "Motivo dell'uscita"]


class Libro:
    def __init__(s, nome):
        s.W = xlsxwriter.Workbook(str(DEST / nome)); s._f = {}; s.nt = 0; s.W.set_calc_mode("auto")
    def f(s, **k):
        c = tuple(sorted(k.items())); s._f[c] = s._f.get(c) or s.W.add_format({"font_name": "Arial", "font_size": 10, "valign": "vcenter", **k}); return s._f[c]
    def h(s, **k): return s.f(bold=True, bg_color="#EEF1FF", font_color="#1B2559", text_wrap=True, bottom=1, bottom_color="#C5CCE8", **k)
    def tabella(s, w, r, c, righe, testate, nome=None, allinea=()):
        """Tabella vera di Excel (frecce per ordinare e filtrare) sulle celle scritte dal chiamante."""
        s.nt += 1; esito = w.add_table(r, c, r + righe, c + len(testate) - 1, {"name": nome or f"Elenco_{s.nt}", "style": "Table Style Light 1", "columns": [{"header": t, "header_format": s.h(align="right" if i in allinea else "left")} for i, t in enumerate(testate)]}); w.set_row(r, 32); assert not esito, f"tabella non creata: {esito}"   # «Tab3» sarebbe letto come una cella
    def operazioni(s, w, r, o):
        ore = bool(((o["Entrata"].dt.hour + o["Entrata"].dt.minute) > 0).any()); fd = s.f(num_format="dd/mm/yyyy hh:mm" if ore else "dd/mm/yyyy", align="left"); n, u, p, g, x, m = s.f(), s.f(num_format=USD), s.f(num_format="#,##0.00####"), s.f(num_format="0.0" if ore else "0"), s.f(num_format=PC), s.f(indent=1)
        s.tabella(w, r, 0, len(o), TOP, allinea=range(4, 10))
        for i, q in enumerate(o.itertuples(index=False)):
            y = r + 1 + i; e = y + 1; w.write_string(y, 0, str(q[0]), n); w.write_string(y, 1, str(q[1]), n); w.write_datetime(y, 2, q[2].to_pydatetime(), fd); viva = pd.isna(q[3])
            if not viva: w.write_datetime(y, 3, q[3].to_pydatetime(), fd); w.write_formula(y, 4, f"=D{e}-C{e}", g)
            for c, v in ((5, q[4]), (6, q[5])):
                if v is not None and v == v: w.write_number(y, c, float(f"{float(v):.6g}"), p)
            w.write_number(y, 7, round(float(q[6]), 2), u); w.write_number(y, 8, round(float(q[7]), 6), u)
            if round(float(q[6]), 2): w.write_formula(y, 9, f"=I{e}/H{e}", x)
            w.write_string(y, 10, str(q[8]), m)
        w.conditional_format(r + 1, 8, r + len(o), 8, {"type": "data_bar", "bar_solid": True, "bar_color": "#BFE5CF", "bar_negative_color": "#F6C9C5", "bar_axis_color": "#C5CCD6"})
    def larghezze(s, w): [w.set_column(i, i, x) for i, x in enumerate([30, 13, 17, 17, 11, 15, 15, 14, 14, 13, 38])]


def misure_op(o, a, z, fg=""):
    """Formule delle operazioni su righe a..z del foglio fg."""
    G, U = f"{fg}$I${a}:$I${z}", f"{fg}$D${a}:$D${z}"; return G, U, f"{fg}$A${a}:$A${z}", f"{fg}$B${a}:$B${z}", f"{fg}$E${a}:$E${z}"


def principale():
    L = Libro("Confronto_strategie.xlsx"); W, f, h = L.W, L.f, L.h; cr, tb = W.add_worksheet("A confronto"), W.add_worksheet("Classifica"); an, no = W.add_worksheet("Anno per anno"), W.add_worksheet("Come leggere"); PG = {d["id"]: W.add_worksheet(FOGLI[d["id"]]) for d in ORDINE}; el, sm, sg, ca = (W.add_worksheet(n) for n in ("Elenco", "Saldi mensili", "Saldi giornalieri", "Cali"))
    for w, c in ((cr, "#2F4CF0"), (tb, "#2F4CF0"), (an, "#2F4CF0"), (no, "#2F4CF0"), (el, "#D5D9E0"), (sm, "#D5D9E0"), (sg, "#D5D9E0"), (ca, "#D5D9E0")): w.set_tab_color(c)
    tit, gr, nn, ln = f(bold=True, font_size=16), f(font_color="#555C68"), f(), f(font_color="#2F4CF0", underline=1); u, ub, p, pb, x, i_, dt = f(num_format=USD), f(num_format=USD, bold=True), f(num_format=PC), f(num_format=PC, bold=True), f(num_format="0.00"), f(num_format="#,##0"), f(num_format="dd/mm/yyyy", align="left")
    # ---- saldi giornalieri e cali
    base = min(d["giorni"].index[0] for d in ORDINE); fine = max(d["giorni"].index[-1] for d in ORDINE); cal = pd.date_range(base, fine); pos = {}; A = "'Saldi giornalieri'!"; RD = 2 + len(cal)
    for w, t in ((sg, "Saldo a fine giornata, in $. Partenza $10.000."), (ca, "Distanza dal massimo precedente: il valore più basso è il calo massimo.")):
        w.write(0, 0, t, gr); w.write(1, 0, "Data", h()); w.set_row(1, 45); w.set_column(0, 0, 12); w.set_column(1, NF, 15); w.freeze_panes(2, 1)
        for i, g in enumerate(cal): w.write_datetime(2 + i, 0, g.to_pydatetime(), dt)
    for j, d in enumerate(ORDINE, 1):
        c = d["giorni"]; r0 = 2 + (c.index[0] - base).days; r1 = r0 + len(c) - 1; pos[d["id"]] = (j, r0, r1); K = cn(j); v = c.to_numpy(); dd = v / np.maximum(np.maximum.accumulate(v), K0) - 1; sg.write(1, j, d["nome"], h()); ca.write(1, j, d["nome"], h())
        for i, y in enumerate(v): sg.write_number(r0 + i, j, round(float(y), 2), u)
        ca.write_formula(r0, j, f"=MIN(0,{A}{K}{r0 + 1}/10000-1)", p, float(dd[0]))
        for i in range(1, len(v)): r = r0 + i + 1; ca.write_formula(r - 1, j, f"={A}{K}{r}/MAX({A}{K}{r},{A}{K}{r - 1}/(1+{K}{r - 1}))-1", p, float(dd[i]))
    # ---- saldi di fine mese, per il grafico del cruscotto
    mesi = list(pd.date_range("2020-12-31", fine, freq="ME")); mesi += [fine] if mesi[-1] != fine else []; RM = 2 + len(mesi); sm.write(0, 0, "Saldo a fine mese. Prima dell'inizio vale $10.000, dopo la fine resta l'ultimo saldo.", gr); sm.write(1, 0, "Data", h()); sm.set_row(1, 45); sm.set_column(0, 0, 12); sm.set_column(1, NF, 15); sm.freeze_panes(2, 1)
    for i, m in enumerate(mesi): sm.write_datetime(2 + i, 0, m.to_pydatetime(), dt)
    for d in ORDINE:
        j, r0, r1 = pos[d["id"]]; K = cn(j); sm.write(1, j, d["nome"], h())
        for i, m in enumerate(mesi): r = 2 + (m - base).days; sm.write_number(2 + i, j, 10000, u) if r < r0 else sm.write_formula(2 + i, j, f"={A}${K}${min(r, r1) + 1}", u)
    # ---- pagine
    cella = {}
    def pagina(d):
        w = PG[d["id"]]; w.set_tab_color(TABC[d["fam"]]); w.hide_gridlines(2); L.larghezze(w); j, r0, r1 = pos[d["id"]]; K = cn(j); col = f"{A}${K}$3:${K}${RD}"; dat = f"{A}$A$3:$A${RD}"; o = d["ops"]; da, al = d["giorni"].index[0], d["giorni"].index[-1]
        w.write(0, 0, d["nome"], tit); w.write_url(1, 0, "internal:'A confronto'!A1", ln, "← A confronto"); w.write_url(1, 2, "internal:'Classifica'!A1", ln, "← Classifica"); w.write(1, 4, f"{d['fam']} · {d['giud']}", gr)
        w.merge_range(2, 0, 2, 10, d["regole"], f(text_wrap=True, valign="top")); w.set_row(2, 32); w.merge_range(3, 0, 3, 10, f"Che cosa dicono le prove: {d['prova']}. {d['nota']} Simulazione sul passato, costi compresi.".replace("  ", " "), f(text_wrap=True, valign="top", font_color="#555C68")); w.set_row(3, 32)
        w.write(5, 0, "Rendimento", h()); w.write(5, 1, "", h()); w.write(5, 3, "Operazioni", h()); w.write(5, 4, "", h()); w.write(5, 5, "", h()); w.write(5, 7, "Anno", h(align="left")); w.write(5, 8, "Rendimento", h(align="right"))
        ra, rp = f"{A}${K}${r0 + 2}:${K}${r1 + 1}", f"{A}${K}${r0 + 1}:${K}${r1}"; q0 = f"({A}${K}${r0 + 1}/10000-1)"; nn_ = r1 - r0 + 1; me = f"((SUMPRODUCT({ra}/{rp}-1)+{q0})/{nn_})"; SH = f"={me}/SQRT((SUMPRODUCT(({ra}/{rp}-1)^2)+{q0}^2-{nn_}*{me}^2)/{nn_ - 1})*SQRT(365.25)"
        for i, (a, v, k) in enumerate([("Dal", f"={A}$A${r0 + 1}", dt), ("Al", f"={A}$A${r1 + 1}", dt), ("Saldo iniziale", 10000, f(num_format=USD, font_color="#0000FF")), ("Saldo finale", f"={A}${K}${r1 + 1}", ub), ("Profitto", "=B10-B9", ub), ("Profitto %", "=B10/B9-1", p), ("Rendimento l'anno", "=(B10/B9)^(365.25/(B8-B7+1))-1", pb), ("Calo massimo (drawdown)", f"=MIN(0,Cali!${K}${r0 + 1}:${K}${r1 + 1})", pb), ("Rendimento / calo", "=IF(B14=0,0,B13/-B14)", x), ("Regolarità (Sharpe)", SH, x)]): w.write(6 + i, 0, a, nn); (w.write_formula if isinstance(v, str) else w.write_number)(6 + i, 1, v, k)
        anni = list(range(da.year, al.year + 1)); ce = {}
        for i, y in enumerate(anni): ce[y] = f"$I${7 + i}"; w.write_number(6 + i, 7, y, f(num_format="0", align="left")); fi = f"INDEX({col},MATCH(MIN(DATE({y},12,31),$B$8),{dat},0))"; ini = "10000" if y == da.year else f"INDEX({col},MATCH(DATE({y - 1},12,31),{dat},0))"; w.write_formula(6 + i, 8, f"={fi}/{ini}-1", p)
        w.conditional_format(6, 8, 5 + len(anni), 8, {"type": "data_bar", "bar_solid": True, "bar_color": "#BFE5CF", "bar_negative_color": "#F6C9C5", "bar_axis_color": "#C5CCD6"})
        rg = max(24, 8 + len(anni)); rt = rg + 19
        if o is not None:
            lungo = len(o) > MAXR; k = o[o["Uscita"].notna()]["Guadagno $"]; pe = -float(k[k <= 0].sum()); a, z = rt + 2, rt + 1 + len(o); G, U, M, LA, GG = misure_op(o, a, z); du = (pd.to_datetime(o["Uscita"]) - pd.to_datetime(o["Entrata"])).dt.total_seconds() / 86400
            V = [("Totale", f"=COUNTA({M})", len(o), i_), ("Ancora aperte", f"=COUNTBLANK({U})", int(o["Uscita"].isna().sum()), i_), ("Chiuse in utile", f'=COUNTIFS({G},">0",{U},">0")', int((k > 0).sum()), i_), ("Chiuse in perdita", "=F7-F8-F9", None, i_), ("Chiuse in utile, %", "=IF(F7-F8=0,0,F9/(F7-F8))", None, pb), ("Guadagno medio di chi vince", f'=IF(F9=0,0,SUMIFS({G},{G},">0",{U},">0")/F9)', float(k[k > 0].mean()) if (k > 0).any() else 0, u), ("Perdita media di chi perde", f'=IF(F10=0,0,SUMIFS({G},{G},"<=0",{U},">0")/F10)', float(k[k <= 0].mean()) if pe else 0, u), ("Vinti per $1 perso", '=IF(F13=0,"solo utili",F12*F9/-(F13*F10))', None, f(num_format="0.00", align="right")), ("Migliore", f"=MAX({G})", float(o["Guadagno $"].max()), u), ("Peggiore", f"=MIN({G})", float(o["Guadagno $"].min()), u), ("Durata media, giorni", f"=IF(F7-F8=0,0,AVERAGE({GG}))", float(du.mean()) if len(k) else 0, f(num_format="0.0")), ("Operazioni l'anno", "=F7/((B8-B7+1)/365.25)", None, f(num_format="0.0")),
                 ("Dalle posizioni long", f'=SUMIFS({G},{LA},"Long")', float(o.loc[o["Lato"] == "Long", "Guadagno $"].sum()), u), ("Dalle posizioni short", f'=SUMIFS({G},{LA},"Short")', float(o.loc[o["Lato"] == "Short", "Guadagno $"].sum()), u), ("Dalle opzioni", f"=SUM({G})-F19-F20", float(o.loc[~o["Lato"].isin(["Long", "Short"]), "Guadagno $"].sum()), u), ("Costi fuori dalle operazioni", None, round(d["costi"], 2), u), ("Somma = profitto?", '=IF(ABS(SUM(F19:F22)-B11)<=MAX(2,B10*0.001),"quadra","NON quadra")', None, f(bold=True, align="right"))]
            for i, (t, fo, v, k_) in enumerate(V): w.write(6 + i, 3, t, nn); w.write_number(6 + i, 5, v, k_) if fo is None or (lungo and v is not None) else w.write_formula(6 + i, 5, fo, k_)
            if lungo:
                w.write_string(rt, 0, f"Le {len(o):,} operazioni sono nel file Operazioni_complete.xlsx, foglio «{FOGLI[d['id']]}».".replace(",", ".", 1), f(bold=True)); w.write_string(rt + 1, 0, "Qui sopra le misure sono calcolate su quell'elenco.", gr)
            else: L.operazioni(w, rt, o)
        else: w.write(6, 3, "Nessun elenco di operazioni singole.", gr); w.write(7, 3, "Sposta le quote a gradi o usa quelle di altre pagine.", gr)
        ch = W.add_chart({"type": "line"}); S_ = lambda k, t, c, q: ch.add_series({"name": t, "categories": ["Saldi giornalieri", r0, 0, r1, 0], "values": ["Saldi giornalieri", r0, pos[k][0], r1, pos[k][0]], "line": {"color": c, "width": q}})  # noqa: E731
        S_(d["id"], d["nome"], Q[0], 2)
        if d["id"] != "w32" and da == T("2021-01-01"): S_("w32", "W3.2", "#878E99", 1.25)
        assi(ch, "Saldo del conto", 1); ch.set_size({"width": 1150, "height": 350}); w.insert_chart(rg, 0, ch, {"x_offset": 4, "y_offset": 2}); w.set_landscape(); w.fit_to_pages(1, 0); cella[d["id"]] = ce
    fo = {"name": "Arial", "size": 9, "color": "#555C68"}
    def assi(ch, t, anno=0): ch.set_title({"name": t, "name_font": {"name": "Arial", "size": 11, "bold": True}, "overlay": False}); ch.set_x_axis({"date_axis": True, "num_format": "yyyy", "major_unit": 1, "major_unit_type": "years", "num_font": fo, "line": {"color": "#C5CCD6"}}); ch.set_y_axis({"num_format": "$#,##0", "num_font": fo, "major_gridlines": {"visible": True, "line": {"color": "#E6E8EC", "width": .5}}, "line": {"none": True}}); ch.set_legend({"position": "bottom", "font": fo})
    for d in ORDINE: pagina(d)
    # ---- Confronto
    tb.hide_gridlines(2); tb.write(0, 0, "Classifica", tit); tb.write_url(0, 2, "internal:'A confronto'!A1", ln, "← A confronto"); tb.write(1, 0, "Freccia nell'intestazione: ordina o filtra. Clic sul nome: apre la pagina. Le barre e i colori seguono l'ordine scelto.", gr)
    TT = ["Strategia", "Famiglia", "Giudizio", "Saldo finale", "Profitto", "Rendimento l'anno", "Calo massimo", "Contro W3.2, punti l'anno", "Rendimento / calo", "Operazioni", "Operazioni l'anno", "Chiuse in utile", "Vinti per $1 perso", "Calo entro il 10%", "Dal", "Al", "Regolarità (Sharpe)", "Che cosa dicono le prove"]; r = 3; R0, R1 = r + 2, r + 1 + NF; j, w0, w1 = pos["w32"]; KW = f"{A}${cn(j)}$"; W_ = f"{A}$A$3:$A${RD}"; CW = f"{KW}3:${cn(j)}${RD}"
    L.tabella(tb, r, 0, NF, TT, "Classifica", allinea=[*range(3, 13), 16]); tb.set_row(r, 46)
    for i, d in enumerate(ORDINE):
        y = r + 1 + i; e = y + 1; q = f"'{FOGLI[d['id']]}'!"; o = d["ops"]; tb.write_formula(y, 0, f'=HYPERLINK("#{q}A1","{d["nome"]}")', ln, d["nome"]); tb.write(y, 1, d["fam"], nn); tb.write(y, 2, d["giud"], nn)
        for c, ce, k in ((3, "$B$10", ub), (4, "$B$11", u), (5, "$B$13", pb), (6, "$B$14", pb), (8, "$B$15", x), (14, "$B$7", dt), (15, "$B$8", dt), (16, "$B$16", x)): tb.write_formula(y, c, f"={q}{ce}", k)
        if o is not None:
            for c, ce, k in ((9, "$F$7", i_), (10, "$F$18", f(num_format="#,##0.0")), (11, "$F$11", f(num_format="0%")), (12, "$F$14", f(num_format="0.00", align="right"))): tb.write_formula(y, c, f"={q}{ce}", k)
        g = d["giorni"]; a, b = g.index[0], g.index[-1]
        if a >= T("2021-01-01") and d["id"] != "w32": ini = "10000" if a == T("2021-01-01") else f"{KW}{2 + (a - base).days}"; tb.write_formula(y, 7, f"=100*({q}$B$13-(({KW}{3 + (b - base).days}/{ini})^(365.25/{(b - a).days + 1})-1))", f(num_format="+0.0;[Red]-0.0;0.0"))
        tb.write_formula(y, 13, f'=IF(ROUND({q}$B$14,3)>=-0.1,"sì","no")', f(align="center")); tb.write(y, 17, d["prova"], f(indent=1))
    for c, a in enumerate([58, 22, 19, 14, 14, 15, 13, 15, 15, 13, 13, 12, 14, 13, 12, 12, 14, 64]): tb.set_column(c, c, a)
    tb.conditional_format(R0 - 1, 3, R1 - 1, 3, {"type": "data_bar", "bar_solid": True, "bar_color": "#D5DCFF"}); tb.conditional_format(R0 - 1, 5, R1 - 1, 5, {"type": "3_color_scale", "min_color": "#F6C9C5", "mid_color": "#FFFFFF", "max_color": "#BFE5CF", "mid_type": "num", "mid_value": 0}); tb.conditional_format(R0 - 1, 6, R1 - 1, 6, {"type": "2_color_scale", "min_color": "#F6C9C5", "max_color": "#FFFFFF"}); tb.conditional_format(R0 - 1, 13, R1 - 1, 13, {"type": "cell", "criteria": "==", "value": '"sì"', "format": W.add_format({"bg_color": "#E8F6EE", "font_color": "#0B7A41"})}); tb.freeze_panes(r + 1, 1); tb.set_landscape(); tb.fit_to_pages(1, 0); tb.repeat_rows(r)
    # ---- Anno per anno
    an.hide_gridlines(2); an.write(0, 0, "Anno per anno", tit); an.write_url(0, 2, "internal:'A confronto'!A1", ln, "← A confronto"); an.write(1, 0, "Rendimento di ogni anno. Vuoto = la strategia non copre l'anno. 2026 fino all'ultimo giorno della strategia.", gr); AA = list(range(2021, 2027)); L.tabella(an, 3, 0, NF, ["Strategia", "Famiglia"] + [str(y) for y in AA] + ["Anno migliore", "Anno peggiore", "Anni in utile", "Anni"], "Anni", allinea=range(2, 12))
    for i, d in enumerate(ORDINE):
        y = 4 + i; q = f"'{FOGLI[d['id']]}'!"; an.write_formula(y, 0, f'=HYPERLINK("#{q}A1","{d["nome"]}")', ln, d["nome"]); an.write(y, 1, d["fam"], nn)
        for c, a in enumerate(AA):
            if a in cella[d["id"]]: an.write_formula(y, 2 + c, f"={q}{cella[d['id']][a]}", p)
        z = f"$C{y + 1}:$H{y + 1}"; an.write_formula(y, 8, f"=MAX({z})", p); an.write_formula(y, 9, f"=MIN({z})", p); an.write_formula(y, 10, f'=COUNTIF({z},">0")', i_); an.write_formula(y, 11, f"=COUNT({z})", i_)
    an.conditional_format(4, 2, 3 + NF, 7, {"type": "3_color_scale", "min_type": "num", "min_value": -.5, "min_color": "#F2A9A3", "mid_type": "num", "mid_value": 0, "mid_color": "#FFFFFF", "max_type": "num", "max_value": 1, "max_color": "#8FD0AA"}); an.set_column(0, 0, 58); an.set_column(1, 1, 21); an.set_column(2, 11, 11); an.freeze_panes(4, 1); an.set_landscape(); an.fit_to_pages(1, 0)
    # ---- Elenco (menu e classifiche)
    C = lambda c: f"Classifica!${c}${R0}:${c}${R1}"  # noqa: E731
    el.write(0, 0, "Foglio di servizio per i menu e le classifiche di «A confronto».", gr); [el.write(1, c, t, h()) for c, t in enumerate(["Strategia", "Riga in Classifica", "Rendimento l'anno", "Calo (positivo)", "Rendimento / calo", "Rendimento con calo entro il 10%"])]; el.set_column(0, 0, 46); el.set_column(1, 5, 16)
    for i, d in enumerate(ORDINE):
        y = 2 + i; e = y + 1; rif = d["fam"] == "Riferimento"; el.write_string(y, 0, d["nome"], nn); el.write_formula(y, 1, f"=MATCH(A{e},{C('A')},0)", i_)
        for c, k in ((2, "F"), (3, "G"), (4, "I")): el.write_formula(y, c, f"={'-' if k == 'G' else ''}INDEX({C(k)},B{e})", p if k != "I" else x)
        el.write_formula(y, 5, f"=IF(ROUND(D{e},3)<=0.1,C{e},-9)" if not rif else "=-9", p)
    E0, E1 = 3, 2 + NF; EL = lambda c: f"Elenco!${c}${E0}:${c}${E1}"  # noqa: E731
    # ---- Cruscotto
    cr.hide_gridlines(2); cr.set_column(0, 0, 32); cr.set_column(1, 4, 25); cr.set_column(5, 5, 3); cr.set_column(6, 6, 56); cr.set_column(7, 9, 19); cr.write(0, 0, "Confronto strategie", tit); vv = [d for d in ORDINE if d["fam"] != "Riferimento"]; su = sum(d["curva"].iloc[-1] > K0 for d in vv)
    cr.write(1, 0, f"{len(vv)} strategie e varianti: {su} chiudono in utile, {len(vv) - su} in perdita. $10.000 di partenza, costi compresi. Simulazioni sul passato, non soldi incassati: solo W3.2 è in uso.", gr); cr.write_url(2, 0, "internal:'Classifica'!A1", ln, "Classifica →"); cr.write_url(2, 1, "internal:'Anno per anno'!A1", ln, "Anno per anno →"); cr.write_url(2, 2, "internal:'Come leggere'!A1", ln, "Come leggere →")
    cr.write(4, 0, "Scegli dal menu ↓ (caselle gialle)", h()); INI = ["w32", "w32_opzioni", "conto_unico", "C2_w32"]
    for c, k in enumerate(INI): cr.write(4, 1 + c, f"Strategia {c + 1}", f(bold=True, font_color="#FFFFFF", bg_color=Q[c], align="center")); cr.write_string(5, 1 + c, S[k]["nome"], f(bold=True, bg_color="#FFF6CC", font_color="#0000FF", text_wrap=True, align="center", border=1, border_color="#E5D48A")); cr.data_validation(5, 1 + c, 5, 1 + c, {"validate": "list", "source": f"=Elenco!$A${E0}:$A${E1}", "input_title": "Scegli una strategia", "input_message": "Apri il menu con la freccia a destra.", "error_title": "Nome non in elenco", "error_message": "Scegli una voce dal menu."})
    cr.set_row(5, 46); righe = [("Famiglia", "B", f(align="right")), ("Giudizio", "C", f(align="right")), ("Saldo finale", "D", ub), ("Profitto", "E", u), ("Rendimento l'anno", "F", pb), ("Calo massimo", "G", pb), ("Rendimento / calo", "I", x), ("Operazioni", "J", i_), ("Operazioni l'anno", "K", f(num_format="#,##0.0")), ("Chiuse in utile", "L", f(num_format="0%")), ("Vinti per $1 perso", "M", f(num_format="0.00", align="right")), ("Dal", "O", f(num_format="dd/mm/yyyy", align="right")), ("Al", "P", f(num_format="dd/mm/yyyy", align="right"))]
    vuote = {"J", "K", "L", "M"}
    for i, (t, k, fm) in enumerate(righe):
        cr.write(6 + i, 0, t, nn)
        for c in range(4): m = f"MATCH({cn(1 + c)}$6,{C('A')},0)"; b = f"INDEX({C(k)},{m})"; cr.write_formula(6 + i, 1 + c, f'=IF({b}="","–",{b})' if k in vuote else f"={b}", f(num_format=fm.num_format, align="right", bold=bool(fm.bold)))
    r = 6 + len(righe); cr.write(r, 0, "Anno per anno", h()); [cr.write(r, 1 + c, "", h()) for c in range(4)]
    for i, a in enumerate(AA):
        cr.write(r + 1 + i, 0, str(a), nn)
        for c in range(4): k = cn(2 + i); b = f"INDEX('Anno per anno'!${k}$5:${k}${4 + NF},MATCH({cn(1 + c)}$6,'Anno per anno'!$A$5:$A${4 + NF},0))"; cr.write_formula(r + 1 + i, 1 + c, f'=IF({b}="","–",{b})', f(num_format=PC, align="right"))
    s = r + 2 + len(AA); cr.write(s, 0, "Negli stessi giorni", h()); [cr.write(s, 1 + c, "", h()) for c in range(4)]; cr.write(s + 1, 0, "Inizio comune (fine mese)", nn); cr.write(s + 2, 0, "Fine comune (fine mese)", nn); cr.write(s + 3, 0, "$10.000 sono diventati", nn); cr.write(s + 4, 0, "Rendimento l'anno", nn); MD = f"'Saldi mensili'!$A$3:$A${RM}"
    cr.write_formula(s + 1, 1, f"=INDEX({MD},MATCH(MAX(DATE(2020,12,31),MAX($B$18:$E$18)-1),{MD},1))", f(num_format="dd/mm/yyyy", align="right")); cr.write_formula(s + 2, 1, f"=INDEX({MD},MATCH(MIN($B$19:$E$19),{MD},1))", f(num_format="dd/mm/yyyy", align="right")); SM = f"'Saldi mensili'!$B$3:${cn(NF)}${RM}"
    for c in range(4): k = cn(1 + c); m = f"MATCH({k}$6,{EL('A')},0)"; v = lambda q: f"INDEX({SM},MATCH($B${q},{MD},0),{m})"; cr.write_formula(s + 3, 1 + c, f"=10000*{v(s + 3)}/{v(s + 2)}", ub); cr.write_formula(s + 4, 1 + c, f"=({k}{s + 4}/10000)^(365.25/($B${s + 3}-$B${s + 2}))-1", pb)  # noqa: E731
    assert (righe[11][0], righe[12][0]) == ("Dal", "Al") and 6 + 11 + 1 == 18
    # serie del grafico, a destra (colonne Z..AD)
    for c, t in enumerate(["Data"] + [f"Strategia {i}" for i in range(1, 5)]): cr.write(4, 25 + c, t, h())
    for i in range(len(mesi)):
        y = 5 + i; cr.write_formula(y, 25, f"='Saldi mensili'!$A${3 + i}", dt)
        for c in range(4): k = cn(1 + c); m = f"MATCH({k}$6,{EL('A')},0)"; cr.write_formula(y, 26 + c, f"=IF($Z{y + 1}<$B${s + 2},10000,10000*INDEX({SM},{1 + i},{m})/INDEX({SM},MATCH($B${s + 2},{MD},0),{m}))", u)
    for c in range(4): cr.write_formula(3, 26 + c, f"={cn(1 + c)}6", gr)
    ch = W.add_chart({"type": "line"}); [ch.add_series({"name": f"='A confronto'!${cn(1 + c)}$6", "categories": ["A confronto", 5, 25, 4 + len(mesi), 25], "values": ["A confronto", 5, 26 + c, 4 + len(mesi), 26 + c], "line": {"color": Q[c], "width": 2.25}}) for c in range(4)]; assi(ch, "$10.000 dall'inizio comune"); ch.set_x_axis({"date_axis": True, "num_format": "mm/yyyy", "major_unit": 12, "major_unit_type": "months", "num_font": fo, "line": {"color": "#C5CCD6"}}); ch.set_size({"width": 968, "height": 360}); cr.insert_chart(s + 6, 0, ch, {"x_offset": 4, "y_offset": 4})
    y = 4; cr.write(y, 6, "Fra le strategie scelte", h()); cr.write(y, 7, "", h()); cr.write(y, 8, "", h())
    for i, (tt, rr, fm) in enumerate([("Rende di più", 11, pb), ("Scende di meno", 12, pb), ("Paga meglio il rischio", 13, f(num_format="0.00", bold=True))]): z = f"$B${rr}:$E${rr}"; cr.write_formula(y + 1 + i, 6, f'="{tt}: "&INDEX($B$6:$E$6,MATCH(MAX({z}),{z},0))', nn); cr.write_formula(y + 1 + i, 7, f"=MAX({z})", fm)
    y = 9
    for tt, k, fm, un in (("Rendono di più, in media l'anno", "C", pb, "Rendimento l'anno"), ("Meglio pagato il rischio (rendimento / calo)", "E", f(num_format="0.00", bold=True), "Rend./calo"), ("Rendono di più con calo entro il 10%", "F", pb, "Rendimento l'anno")):
        cr.write(y, 6, tt, h()); cr.write(y, 7, un, h(align="right")); cr.write(y, 8, "Calo", h(align="right")); col = EL(k) if k == "F" else f"Elenco!${k}${E0}:${k}${E1}"
        for i in range(5): e = y + 2 + i; m = f"MATCH(LARGE({col},{i + 1}),{col},0)"; cr.write_formula(e - 1, 6, f"=INDEX({EL('A')},{m})", nn); cr.write_formula(e - 1, 7, f"=LARGE({col},{i + 1})", fm); cr.write_formula(e - 1, 8, f"=-INDEX({EL('D')},{m})", p)
        y += 7
    cr.write(y, 6, "Primo in classifica non vuol dire da usare: guarda il giudizio.", gr)
    sc = W.add_chart({"type": "scatter"}); sc.add_series({"name": "Tutte", "categories": f"={EL('D')}", "values": f"={EL('C')}", "marker": {"type": "circle", "size": 6, "fill": {"color": "#B4BAC4"}, "border": {"color": "#FFFFFF"}}})
    for c in range(4): cr.write_formula(3, 20 + c, f"=-{cn(1 + c)}12", gr); sc.add_series({"name": f"='A confronto'!${cn(1 + c)}$6", "categories": ["A confronto", 3, 20 + c, 3, 20 + c], "values": ["A confronto", 10, 1 + c, 10, 1 + c], "marker": {"type": "circle", "size": 10, "fill": {"color": Q[c]}, "border": {"color": "#FFFFFF"}}})
    assert righe[4][0] == "Rendimento l'anno" and righe[5][0] == "Calo massimo"
    sc.set_title({"name": "Rendimento e calo: meglio in alto a sinistra", "name_font": {"name": "Arial", "size": 11, "bold": True}, "overlay": False}); gl = {"visible": True, "line": {"color": "#E6E8EC", "width": .5}}; sc.set_x_axis({"name": "Calo massimo", "name_font": fo, "num_format": "0%", "num_font": fo, "min": 0, "max": 1, "major_unit": .1, "label_position": "low", "major_gridlines": gl}); sc.set_y_axis({"name": "Rendimento l'anno", "name_font": fo, "num_format": "0%", "num_font": fo, "label_position": "low", "major_gridlines": gl, "line": {"none": True}}); sc.set_legend({"position": "bottom", "font": fo}); sc.set_size({"width": 600, "height": 360}); cr.insert_chart(s + 6, 6, sc, {"x_offset": 4, "y_offset": 4}); cr.set_column(19, 29, 13, None, {"level": 1, "hidden": False}); cr.set_landscape(); cr.fit_to_pages(1, 1); cr.print_area(0, 0, s + 26, 9)
    # ---- Come leggere
    no.hide_gridlines(2); no.set_column(0, 0, 34); no.set_column(1, 1, 110); no.write(0, 0, "Come leggere", tit)
    for i, (a, b) in enumerate([("A confronto", "Scegli fino a quattro strategie dalle caselle gialle: tabella e grafico si aggiornano da soli."), ("Classifica", "Tutte le strategie in una tabella: ordina e filtra dalle frecce, apri la pagina dal nome."), ("Pagine", "Una per strategia, colorate per famiglia: regole, misure, anni, grafico e operazioni ordinabili."), ("Operazioni_complete.xlsx", f"Gli elenchi con più di {MAXR} operazioni, per tenere leggero questo file."), ("Calo massimo", "La discesa più profonda dal punto più alto del conto, a fine giornata. Durante la giornata può essere stata peggiore."), ("Regolarità (Sharpe)", "Quanto il guadagno è costante rispetto agli alti e bassi. Più è alto, meglio è."), ("Contro W3.2", "Punti l'anno in più o in meno di W3.2, contati negli stessi giorni."), ("Vinti per $1 perso", "È il profit factor: dollari guadagnati per ogni dollaro perso, sulle operazioni chiuse. Sopra 1 è in utile."), ("Importo", "Valore della posizione all'ingresso. Opzioni comprate: premio pagato. Opzioni vendute: perdita massima possibile."), ("Non confermata", "Ha guadagnato, ma scelte a caso con lo stesso rischio darebbero spesso un risultato simile. Non vuol dire che ha perso."), ("Da approfondire", "Ha superato quasi tutte le prove, oppure dipende da pochi casi."), ("Sulla carta", "Seguita ogni giorno senza soldi veri."), ("Negli stessi giorni", "In «A confronto» le strategie scelte ripartono da $10.000 dal primo mese che hanno in comune."), ("Modelli e balzi", "Saldi misurati a fine settimana o alla chiusura delle operazioni: il calo vero può essere un po' più profondo."), ("Studi inclusi", "W3.2 e le strategie studiate dal 22 dicembre 2026. Gli studi più vecchi non ci sono.")]): no.write(2 + i, 0, a, f(bold=True, valign="top")); no.write(2 + i, 1, b, f(text_wrap=True, valign="top")); no.set_row(2 + i, 20)
    cr.activate(); W.close()


def complete():
    L = Libro("Operazioni_complete.xlsx"); W, f, h = L.W, L.f, L.h; V = [d for d in ORDINE if d["ops"] is not None and len(d["ops"]) > MAXR]; ix = W.add_worksheet("Indice"); ix.hide_gridlines(2); ix.write(0, 0, "Operazioni complete", f(bold=True, font_size=16)); ix.write(1, 0, f"Gli elenchi con più di {MAXR} operazioni. Le altre sono nelle pagine di Confronto_strategie.xlsx.", f(font_color="#555C68")); L.tabella(ix, 3, 0, len(V), ["Strategia", "Famiglia", "Operazioni", "Somma dei guadagni", "Chiuse in utile"], allinea=(2, 3, 4)); ix.set_column(0, 0, 46); ix.set_column(1, 4, 20); ix.freeze_panes(4, 1); ln = f(font_color="#2F4CF0", underline=1)
    for i, d in enumerate(V):
        n = FOGLI[d["id"]]; o = d["ops"]; w = W.add_worksheet(n); w.set_tab_color(TABC[d["fam"]]); w.hide_gridlines(2); L.larghezze(w); w.write(0, 0, d["nome"], f(bold=True, font_size=16)); w.write_url(1, 0, "internal:'Indice'!A1", ln, "← Indice"); L.operazioni(w, 3, o); w.freeze_panes(4, 1); y = 4 + i; q = f"'{n}'!"; G, U, M, _, _ = misure_op(o, 5, 4 + len(o), q)
        ix.write_formula(y, 0, f'=HYPERLINK("#{q}A1","{d["nome"]}")', ln, d["nome"]); ix.write(y, 1, d["fam"], f()); ix.write_formula(y, 2, f"=COUNTA({M})", f(num_format="#,##0")); ix.write_formula(y, 3, f"=SUM({G})", f(num_format=USD)); ix.write_formula(y, 4, f'=COUNTIFS({G},">0",{U},">0")/COUNT({U})', f(num_format="0%"))
    ix.activate(); W.close()


if "1" in QUALI: principale()
if "2" in QUALI: complete()
