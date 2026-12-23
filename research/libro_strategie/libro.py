"""Libro delle strategie → due file Excel: strategie in utile (con il riepilogo di tutte) e in perdita. Uso: LIBRO=<pkl> python libro.py <cartella>"""
from comune import *
import xlsxwriter, glob
from xlsxwriter.utility import xl_rowcol_to_cell as xc, xl_col_to_name as cn
DEST = Path(sys.argv[1]); S = {d["id"]: d for d in (pickle.load(open(p, "rb")) for p in glob.glob(str(FUORI / "*.pkl")))}; assert all(d["ok"] for d in S.values())

REG = {"C2": "Vende allo scoperto una moneta 30 giorni prima che si sblocchi almeno il 5% dei suoi token e compra BTC per lo stesso importo: guadagna se la moneta fa peggio di BTC, anche in un mercato che sale. Chiude il giorno dello sblocco. Stop 30%, massimo 4 posizioni.", "S2": "W3.2 applicata alle altcoin liquide (almeno 50 M$ al giorno), massimo 3 posizioni, solo quando W3.2 su BTC è nello stesso verso.", "S3": "W3.2 sulle altcoin liquide nel verso di W3.2 su BTC, solo se il flusso della moneta è nel 20% più forte.", "S4": "W3.2 sulle altcoin liquide nel verso di W3.2 su BTC e con flusso forte, solo vendite allo scoperto.", "N2": "Vende allo scoperto i perp quotati da 15 a 180 giorni che stanno sotto il prezzo del primo giorno, coperti con BTC."}
for k, d in S.items():
    d["regole"] = REG.get(k, d["regole"]).replace("Come B1,", "Compra subito dopo un balzo di prezzo e volume, su 12 monete,").replace("w3.2", "W3.2").replace("Come la rotazione a 8 settimane,", "Ogni mercoledì tiene fra BTC e oro quello salito di più, o dollari se scendono entrambi,").replace("Come la 4/8/12, ma riduce", "Rotazione BTC-oro su 4, 8 e 12 settimane, che riduce").replace("Come il condor, solo", "Vende una put e una call BTC lontane dal prezzo, solo"); d["nota"] = d["nota"].strip().replace("55.400", "56.100").replace("chiesto dall'utente", "che hai chiesto").replace("Accantonata dall'utente", "Accantonata da te")
    if k == "pal_insieme_A0": d["nota"] += " Dopo il calo del 10% il conto quasi si ferma: 706 operazioni su 1.060 valgono meno di 1 $."
BASE = T("2013-01-01"); _ = 0                                                        # righe della pagina: vedi pagina()
PROVA = {"w32": "in uso sul sito", "w32_btc": "metà BTC di W3.2", "w32_eth": "metà ETH di W3.2", "w32_opzioni": "le opzioni restano in utile anche senza le 2 migliori; solo 14 casi", "conto_unico": "seguita sulla carta sul sito", "solo_opzioni": "solo 14 opzioni", "trx": "in osservazione; 2 operazioni fanno gran parte dell'utile", "w32_trx": "in osservazione sulla carta",
         "due_7": "4 prove su 5; dipende da poche settimane", "due_lun": "accantonata da te; dipende da poche settimane", "libro": "4 prove su 5; dipende da poche settimane", "coro_C3": "stesse operazioni di W3.2 con più capitale: più rischio", "coro_C2": "meno regolare di W3.2", "coro_C1": "peggio di W3.2",
         "A1": "batte il caso, ma il calo è doppio", "A2": "non distinguibile dal caso; calo troppo alto", "A3": "non distinguibile dal caso; calo troppo alto", "A4": "utile, ma dipende dalla salita dell'oro", "C1": "non distinguibile dal caso; calo troppo alto", "C2": "la più interessante sulle altcoin; non confermata", "C3": "non distinguibile dal caso", "C4": "non distinguibile dal caso",
         "C1_w32": "meglio di W3.2 nel passato; sblocchi non confermati", "C2_w32": "meglio di W3.2 nel passato; sblocchi non confermati", "C3_w32": "meglio di W3.2 nel passato; sblocchi non confermati", "C4_w32": "meglio di W3.2 nel passato; sblocchi non confermati", "S1": "non distinguibile dal caso; calo troppo alto", "S2": "non distinguibile dal caso; calo troppo alto", "S3": "non distinguibile dal caso; calo troppo alto", "S4": "solo 24 operazioni",
         "alt_A3": "3 prove su 4; 2021 decisivo", "R3": "confermata in parte; in osservazione sul sito", "w32_r3": "rispetta il calo del 10%; unione non confermata", "w32_rid": "W3.2 con meno capitale", "B1": "con costi doppi va a zero", "strappo4": "con gli stop resta poco", "strappo3": "con gli stop resta poco", "opz_B4": "utile piccolo, 22 operazioni", "N2": "non distinguibile dal caso; calo troppo alto", "rif_btc": "riferimento", "rif_eth": "riferimento"}
def prova(d):
    if d["id"] in PROVA: return PROVA[d["id"]]
    if d["id"].startswith("ml_"): return "in utile, ma rende meno di W3.2" if d["curva"].iloc[-1] > K0 else "in perdita"
    return "non distinguibile dal caso" if d["curva"].iloc[-1] > K0 else "in perdita"


NOMI_F = {"w32": "W3.2", "w32_opzioni": "W3.2 + opzioni", "conto_unico": "Conto unico", "due_7": "Due motori 7 giorni", "due_lun": "Due motori lunedì", "coro_C3": "W3.2 conto condiviso", "trx": "TRX", "w32_trx": "W3.2 + TRX", "w32_btc": "W3.2 solo BTC", "w32_eth": "W3.2 solo ETH", "solo_opzioni": "Solo opzioni", "libro": "Libro altcoin", "coro_C2": "Coro condiviso", "coro_C1": "Coro separati", "A1": "BTC-oro 8 sett", "A2": "BTC-oro 4-8-12", "A3": "BTC-oro vol", "A4": "W3.2 + oro", "C1": "Sblocchi short", "C2": "Sblocchi coperto", "C3": "Sblocchi -14+14", "C4": "Sblocchi BTC debole", "C1_w32": "W3.2 + sblocchi short", "C2_w32": "W3.2 + sblocchi coperto", "C3_w32": "W3.2 + sblocchi -14+14", "C4_w32": "W3.2 + sblocchi deb.", "S1": "Alt W3.2", "S2": "Alt W3.2 verso BTC", "S3": "Alt W3.2 flusso", "S4": "Alt W3.2 solo short", "R3": "Palestra R3", "w32_r3": "W3.2 40% + R3", "w32_rid": "W3.2 al 48%", "strappo4": "Strappo 4 monete", "strappo3": "Strappo 3 monete", "strappo32": "Strappo 32 monete", "rif_btc": "Tenere BTC", "rif_eth": "Tenere ETH"}
def foglio(d):
    if d["id"] in NOMI_F: return NOMI_F[d["id"]]
    n = d["nome"].replace("Palestra crypto · ", "Pal ").replace("Prime 50 · ", "Top50 ").replace("Modello che impara · ", "").replace("Dwell block · ", "Dwell ").replace("’", "'"); return "".join(c for c in n if c not in "[]:*?/\\'")[:27].strip()


def crea(file, lista, tutte=None):
    W = xlsxwriter.Workbook(str(file), {"constant_memory": False, "nan_inf_to_errors": False}); W.set_calc_mode("auto")
    f = lambda **k: W.add_format({"font_name": "Arial", "font_size": 10, "valign": "vcenter", **k})  # noqa: E731
    ROSSO = ";[Red]-"; usd, pc = "#,##0" + ROSSO + "#,##0", "0.0%" + ROSSO + "0.0%"; H = dict(bold=True, bg_color="#E8ECF1", text_wrap=True, border=0, bottom=1, bottom_color="#9AA5B1")
    F = dict(t=f(bold=True, font_size=16), n=f(), g=f(font_color="#52606D"), w=f(text_wrap=True, valign="top"), wg=f(text_wrap=True, valign="top", font_color="#52606D"), h=f(**H), hr=f(**H, align="right"), l=f(font_color="#0B57D0", underline=1), b=f(bold=True), u=f(num_format=usd), ub=f(num_format=usd, bold=True), p=f(num_format=pc), pb=f(num_format=pc, bold=True), i=f(num_format="#,##0"), x=f(num_format="0.00"), d=f(num_format="dd/mm/yyyy", align="left"), dh=f(num_format="dd/mm/yyyy hh:mm", align="left"), pr=f(num_format="#,##0.00####"), k=f(num_format="0"), kl=f(num_format="0", align="left"), m=f(indent=1), hm=f(**H, indent=1), br=f(bold=True, align="right"), inp=f(num_format=usd, font_color="#0000FF"), ok=f(num_format='"✓";"✗";"✓"'))
    ri = W.add_worksheet("Riepilogo"); fogli = {}; usati = set()
    for d in lista:
        n = foglio(d); m = n; q = 2
        while m.lower() in usati: m = f"{n[:25]} {q}"; q += 1
        usati.add(m.lower()); fogli[d["id"]] = (m, W.add_worksheet(m))
    an, ca = W.add_worksheet("Saldi giornalieri"), W.add_worksheet("Cali"); ids = [d["id"] for d in lista]; serie = list(lista); base = BASE if any(d["curva"].index[0] < T("2020-01-01") for d in lista) else T("2020-01-01"); fine = max(d["curva"].index[-1] for d in S.values()); cal = pd.date_range(base, fine)
    if "w32" not in ids: serie.append(S["w32"])
    for w, tx in ((an, "Saldo del conto a fine giornata, in $. Partenza 10.000 $."), (ca, "Distanza dal massimo precedente. Il valore più basso è il calo massimo.")):
        w.write(0, 0, tx, F["g"]); w.write(1, 0, "Data", F["h"]); w.freeze_panes(2, 1); w.set_column(0, 0, 12); w.set_column(1, len(serie), 15); w.set_row(1, 45); w.write_column(2, 0, [], F["d"])
        for i, g in enumerate(cal): w.write_datetime(2 + i, 0, g.to_pydatetime(), F["d"])
    pos = {}
    for j, d in enumerate(serie, 1):
        c = d["curva"]; c = c[~c.index.duplicated(keep="last")]; c = c.reindex(pd.date_range(c.index[0], c.index[-1])).ffill(); r0 = 2 + (c.index[0] - base).days; r1 = r0 + len(c) - 1; pos[d["id"]] = (j, r0, r1, c.index[0], c.index[-1]); an.write(1, j, d["nome"], F["h"]); ca.write(1, j, d["nome"], F["h"]); L = cn(j)
        for i, v in enumerate(c.to_numpy()): an.write_number(r0 + i, j, round(float(v), 2), F["u"])
        dd = (c / np.maximum(c.cummax(), K0) - 1).to_numpy(); ca.write_formula(r0, j, f"=MIN(0,'Saldi giornalieri'!{L}{r0 + 1}/10000-1)", F["p"], float(dd[0]))
        for i in range(1, len(c)): r = r0 + i + 1; ca.write_formula(r0 + i, j, f"='Saldi giornalieri'!{L}{r}/MAX('Saldi giornalieri'!{L}{r},'Saldi giornalieri'!{L}{r - 1}/(1+{L}{r - 1}))-1", F["p"], float(dd[i]))
    A = "'Saldi giornalieri'!"; date_ = f"{A}$A$3:$A${2 + len(cal)}"
    def pagina(d):
        nome, w = fogli[d["id"]]; j, r0, r1, da, al = pos[d["id"]]; L = cn(j); col = f"{A}${L}$3:${L}${2 + len(cal)}"; o = d["ops"]; costi = 0.
        if o is not None: m = o["Lato"] == "—"; costi = float(o.loc[m, "Guadagno $"].sum()); o = o[~m].reset_index(drop=True)
        w.hide_gridlines(2); w.set_column(0, 0, 32); w.set_column(1, 1, 25); w.set_column(2, 2, 17); w.set_column(3, 4, 16); w.set_column(5, 5, 9); w.set_column(6, 7, 14); w.set_column(8, 10, 13); w.set_column(11, 11, 36)
        w.write(0, 0, d["nome"], F["t"]); w.write_url(1, 0, "internal:'Riepilogo'!A1", F["l"], "← Riepilogo"); w.merge_range(2, 0, 2, 11, d["regole"], F["w"]); w.set_row(2, 44); w.merge_range(3, 0, 3, 11, " ".join(x for x in (d["nota"], "Simulazione sul passato, costi compresi.") if x), F["wg"]); w.set_row(3, 30)
        w.write(5, 0, "Rendimento", F["h"]); w.write(5, 1, "", F["h"]); R = [("Dal", "=" + f"{A}$A${r0 + 1}", "d"), ("Al", "=" + f"{A}$A${r1 + 1}", "d"), ("Saldo iniziale $", 10000, "inp"), ("Saldo finale $", f"={A}{L}{r1 + 1}", "ub"), ("Profitto $", "=B10-B9", "ub"), ("Profitto %", "=B10/B9-1", "p"), ("Rendimento medio l'anno", "=(B10/B9)^(365.25/(B8-B7+1))-1", "pb"), ("Calo massimo (drawdown)", f"=MIN(Cali!{L}{r0 + 1}:{L}{r1 + 1})", "pb"), ("Rendimento annuo / calo", "=IF(B14=0,0,B13/-B14)", "x")]
        for i, (a, v, k) in enumerate(R): w.write(6 + i, 0, a, F["n"]); (w.write_formula if isinstance(v, str) else w.write_number)(6 + i, 1, v, F[k])
        # anno per anno
        w.write(5, 6, "Anno", F["h"]); w.write(5, 7, "Rendimento", F["hr"]); anni = list(range(da.year, al.year + 1)); cella = {}
        for i, y in enumerate(anni):
            rr = 6 + i; w.write_number(rr, 6, y, F["k"]); fin = f"INDEX({col},MATCH(MIN(DATE({y},12,31),$B$8),{date_},0))"; ini = "10000" if y == da.year else f"INDEX({col},MATCH(DATE({y - 1},12,31),{date_},0))"; w.write_formula(rr, 7, f"={fin}/{ini}-1", F["p"]); cella[y] = xc(rr, 7)
        rt = max(22, 6 + len(anni) + 2, 22); info = dict(anni=cella, ops=o is not None)
        w.write(5, 3, "Operazioni", F["h"]); w.write(5, 4, "", F["h"])
        if o is not None:
            a, z = rt + 2, rt + 1 + len(o); G, E, C, I = (f"${x}${a}:${x}${z}" for x in "JECI"); D_ = f"$F${a}:$F${z}"
            Q = [("Totale", f"=COUNTA($B${a}:$B${z})", "i"), ("Ancora aperte", f"=COUNTBLANK({E})", "i"), ("Chiuse in utile", f'=COUNTIFS({G},">0",{E},">0")', "i"), ("Chiuse in perdita", "=E7-E8-E9", "i"), ("% in utile (chiuse)", "=IF(E7-E8=0,0,E9/(E7-E8))", "pb"), ("Guadagno medio di chi vince $", f'=IF(E9=0,0,SUMIFS({G},{G},">0",{E},">0")/E9)', "u"), ("Perdita media di chi perde $", f'=IF(E10=0,0,SUMIFS({G},{G},"<=0",{E},">0")/E10)', "u"), ("Profit factor (utili / perdite)", f'=IF(E10=0,"solo utili",IF(E13=0,"solo utili",E12*E9/-(E13*E10)))', "x"), ("Migliore $", f"=MAX({G})", "u"), ("Peggiore $", f"=MIN({G})", "u"), ("Durata media, giorni", f"=IF(E7-E8=0,0,AVERAGE({D_}))", "x"), ("Operazioni l'anno", "=E7/((B8-B7+1)/365.25)", "x"), ("Somma dei guadagni $", f"=SUM({G})", "u"), ("Costi fuori dalle operazioni $", round(costi, 2), "u"), ("Controllo: somma = profitto", "=IF(ABS(E19+E20-B11)<=MAX(2,B10*0.001),\"quadra\",\"NON quadra\")", "br")]
            for i, (t, v, k) in enumerate(Q): w.write(6 + i, 3, t, F["n"]); (w.write_formula if isinstance(v, str) else w.write_number)(6 + i, 4, v, F[k])
            w.set_column(3, 3, 28); lc = o["Lato"].astype(str)
            w.write(16, 0, "Guadagno dalle posizioni long $", F["n"]); w.write_formula(16, 1, f'=SUMIFS({G},{C},"Long")', F["u"]); w.write(17, 0, "Guadagno dalle posizioni short $", F["n"]); w.write_formula(17, 1, f'=SUMIFS({G},{C},"Short")', F["u"])
            if o["Moneta"].astype(str).str.contains("scad.", regex=False).any(): w.write(18, 0, "Guadagno dalle opzioni $", F["n"]); w.write_formula(18, 1, "=E19-B17-B18", F["u"])
            ore = bool(((o["Entrata"].dt.hour + o["Entrata"].dt.minute) > 0).any())
            for c_, t in enumerate(["N.", "Moneta", "Lato", "Entrata", "Uscita", "Giorni", "Prezzo entrata $", "Prezzo uscita $", "Importo $", "Guadagno $", "Guadagno % sull'importo", "Motivo dell'uscita"]): w.write(rt, c_, t, F["hr" if 5 <= c_ <= 10 else "hm" if c_ == 11 else "h"])
            w.set_row(rt, 30); w.autofilter(rt, 0, rt + len(o), 11); fd = F["dh" if ore else "d"]
            for i, r in enumerate(o.itertuples(index=False)):
                y = rt + 1 + i; w.write_number(y, 0, i + 1, F["kl"]); w.write_string(y, 1, str(r[0]).replace("BTC opzione ", "BTC "), F["n"]); w.write_string(y, 2, str(r[1]), F["n"]); w.write_datetime(y, 3, r[2].to_pydatetime(), fd); w.write_blank(y, 4, None, fd) if pd.isna(r[3]) else w.write_datetime(y, 4, r[3].to_pydatetime(), fd); w.write_formula(y, 5, f'=IF(E{y + 1}="","",E{y + 1}-D{y + 1})', F["x"] if ore else F["i"])
                for c_, v in ((6, r[4]), (7, r[5])):
                    if v is not None and v == v: w.write_number(y, c_, float(f"{float(v):.6g}"), F["pr"])
                w.write_number(y, 8, round(float(r[6]), 2), F["u"]); w.write_number(y, 9, round(float(r[7]), 6), F["u"]); w.write_formula(y, 10, f'=IF(I{y + 1}=0,"",J{y + 1}/I{y + 1})', F["p"]); w.write_string(y, 11, str(r[8]), F["m"])
        else: w.write(6, 3, "Nessun elenco: cambia le quote a gradi, non apre e chiude singole operazioni.", F["g"]); w.write(rt, 0, "Questa strategia non ha un elenco di operazioni singole.", F["g"])
        ch = W.add_chart({"type": "line"}); cat = ["Saldi giornalieri", r0, 0, r1, 0]; ch.add_series({"name": d["nome"], "categories": cat, "values": ["Saldi giornalieri", r0, j, r1, j], "line": {"color": "#2A78D6", "width": 1.75}})
        if d["id"] != "w32" and da == T("2021-01-01"): ch.add_series({"name": "W3.2", "categories": cat, "values": ["Saldi giornalieri", r0, pos["w32"][0], r1, pos["w32"][0]], "line": {"color": "#8A94A0", "width": 1.25}})
        fo = {"name": "Arial", "size": 9}; ch.set_title({"name": "Saldo del conto, $", "name_font": {"name": "Arial", "size": 11, "bold": True}, "overlay": False}); ch.set_x_axis({"date_axis": True, "num_format": "yyyy", "major_unit": 1, "major_unit_type": "years", "num_font": fo}); ch.set_y_axis({"num_format": "#,##0", "num_font": fo, "major_gridlines": {"visible": True, "line": {"color": "#E3E7EB", "width": .5}}, "line": {"none": True}}); ch.set_legend({"position": "bottom", "font": fo}); ch.set_size({"width": 560, "height": 330}); w.insert_chart(5, 8, ch, {"x_offset": 12, "y_offset": 0}); return info
    inf = {d["id"]: pagina(d) for d in lista}
    # riepilogo
    ri.hide_gridlines(2); ri.write(0, 0, "Libro delle strategie" if tutte else "Strategie in perdita", F["t"]); nu = sum(d["curva"].iloc[-1] > K0 for d in S.values() if d["gruppo"] != "Riferimento"); nt = sum(d["gruppo"] != "Riferimento" for d in S.values())
    ri.write(1, 0, f"{nt} strategie e varianti ricalcolate: {nu} chiudono in utile, {nt - nu} in perdita. Conto di partenza 10.000 $, costi compresi. Clic sul nome per aprire la pagina." if tutte else "Le strategie che nel periodo di prova hanno perso soldi. Stessi conti del file principale.", F["n"])
    ri.write(2, 0, "Sono simulazioni sul passato, non soldi incassati. Con quasi cento prove, qualcuna guadagna anche per fortuna: guarda sempre la colonna «Che cosa dicono le prove».", F["g"])
    TT = ["Strategia", "Famiglia", "Dal", "Al", "Saldo finale $", "Profitto $", "Profitto %", "Medio l'anno", "Calo massimo", "Rendimento / calo", "Operazioni", "Operazioni l'anno", "% in utile", "Profit factor", "W3.2 nello stesso periodo, l'anno"] + [str(y) for y in range(2021, 2027)] + ["Calo entro il 10%?", "Che cosa dicono le prove"]
    for c_, t in enumerate(TT): ri.write(4, c_, t, F["hr" if 4 <= c_ <= 20 else "hm" if c_ >= 21 else "h"])
    ri.set_row(4, 45); ri.freeze_panes(5, 1); jw, wr0, wr1, wd, wa = pos["w32"]; Lw = cn(jw); cw = f"{A}${Lw}$3:${Lw}${2 + len(cal)}"
    for i, d in enumerate(lista):
        y = 5 + i; n = fogli[d["id"]][0]; q = f"'{n}'!"; ri.write_url(y, 0, f"internal:'{n}'!A1", F["l"], d["nome"]); ri.write(y, 1, d["gruppo"], F["n"]); o = inf[d["id"]]["ops"]
        for c_, ce, k in ((2, "B7", "d"), (3, "B8", "d"), (4, "B10", "ub"), (5, "B11", "u"), (6, "B12", "p"), (7, "B13", "pb"), (8, "B14", "pb"), (9, "B15", "x")): ri.write_formula(y, c_, f"={q}{ce}", F[k])
        for c_, ce, k in ((10, "E7", "i"), (11, "E18", "i"), (12, "E11", "p"), (13, "E14", "x")): ri.write_formula(y, c_, f"={q}{ce}", F[k]) if o else ri.write(y, c_, "–", F["g"])
        _, _, _, da, al = pos[d["id"]]
        if da >= T("2021-01-01"): ini = "10000" if da == T("2021-01-01") else f"INDEX({cw},MATCH(C{y + 1}-1,{date_},0))"; ri.write_formula(y, 14, f"=(INDEX({cw},MATCH(MIN(D{y + 1},{A}$A${wr1 + 1}),{date_},0))/{ini})^(365.25/(D{y + 1}-C{y + 1}+1))-1", F["p"])
        else: ri.write(y, 14, "–", F["g"])
        for h, yy in enumerate(range(2021, 2027)): ce = inf[d["id"]]["anni"].get(yy); ri.write_formula(y, 15 + h, f"={q}{ce}", F["p"]) if ce else ri.write(y, 15 + h, "–", F["g"])
        ri.write_formula(y, 21, f'=IF(ROUND(I{y + 1},3)>=-0.1,"sì","no")', F["m"]); ri.write(y, 22, prova(d), F["m"])
    ri.autofilter(4, 0, 4 + len(lista), 22); ri.set_column(0, 0, 46); ri.set_column(1, 1, 29); ri.set_column(2, 3, 11); ri.set_column(4, 5, 12); ri.set_column(6, 14, 11.5); ri.set_column(15, 20, 9); ri.set_column(21, 21, 11); ri.set_column(22, 22, 58)
    if tutte:
        pe = W.add_worksheet("In perdita"); pe.hide_gridlines(2); pe.write(0, 0, "Strategie in perdita", F["t"]); pe.write(1, 0, "Le operazioni una per una sono nel secondo file, «Strategie in perdita».", F["n"])
        for c_, t in enumerate(["Strategia", "Famiglia", "Dal", "Al", "Saldo finale $", "Profitto $", "Medio l'anno", "Calo massimo", "Operazioni"]): pe.write(3, c_, t, F["hr" if c_ >= 4 else "h"])
        for i, d in enumerate(tutte):
            y = 4 + i; c = d["curva"]; pe.write(y, 0, d["nome"], F["n"]); pe.write(y, 1, d["gruppo"], F["n"]); pe.write_datetime(y, 2, c.index[0].to_pydatetime(), F["d"]); pe.write_datetime(y, 3, c.index[-1].to_pydatetime(), F["d"]); pe.write_number(y, 4, round(float(c.iloc[-1]), 2), F["u"]); pe.write_formula(y, 5, f"=E{y + 1}-10000", F["u"]); pe.write_formula(y, 6, f"=(E{y + 1}/10000)^(365.25/(D{y + 1}-C{y + 1}+1))-1", F["p"]); pe.write_number(y, 7, float((c / np.maximum(c.cummax(), K0) - 1).min()), F["p"]); pe.write_number(y, 8, 0 if d["ops"] is None else int((d["ops"]["Lato"] != "—").sum()), F["i"])
        pe.set_column(0, 0, 50); pe.set_column(1, 1, 29); pe.set_column(2, 8, 13); pe.freeze_panes(4, 1)
    no = W.add_worksheet("Come leggere"); no.hide_gridlines(2); no.set_column(0, 0, 120); no.write(0, 0, "Come leggere questo libro", F["t"])
    for i, t in enumerate(["Saldo finale: quanto diventano 10.000 $ seguendo la strategia per tutto il periodo, reinvestendo i guadagni e pagando commissioni, slittamento e funding.", "Calo massimo (drawdown): la discesa più profonda dal punto più alto del conto, misurata a fine giornata. Nella giornata può essere stata peggiore.", "Profit factor: dollari guadagnati per ogni dollaro perso, sulle operazioni chiuse. Sopra 1 è in utile.", "Guadagno $: comprende i costi. Le posizioni «ancora aperte» sono contate al prezzo dell'ultimo giorno del periodo.", "Importo $: valore della posizione all'ingresso. Per le opzioni comprate è il premio pagato, per quelle vendute la perdita massima possibile.",
                           "Per ogni strategia con operazioni la somma dei guadagni è confrontata con il profitto del conto: la riga «Controllo» dice se quadra.", "«Non distinguibile dal caso»: la strategia ha guadagnato, ma scelte casuali con la stessa frequenza e lo stesso rischio darebbero spesso un risultato simile. Non vuol dire che ha perso.", "Rotazioni BTC-oro: i saldi sono poco più alti di quelli riferiti il 22/12, che saltavano il guadagno del primo giorno.", "Modelli che imparano: i saldi sono misurati a fine settimana, quindi il calo vero può essere un po' più profondo.", "Balzi e strappi: il saldo si aggiorna quando un'operazione si chiude, quindi il calo vero può essere un po' più profondo.",
                           "Dal 2018 al 2020 W3.2 su BTC ha avuto più perdite che dopo: qui si parte dal 2021 perché è il periodo comune a quasi tutte le strategie."]): no.write(2 + i, 0, t, F["w"]); no.set_row(2 + i, 32)
    ri.activate(); W.close()


ordine = lambda L: sorted(L, key=lambda d: -d["curva"].iloc[-1])  # noqa: E731
v = [d for d in S.values()]; su, giu = ordine([d for d in v if d["curva"].iloc[-1] > K0]), ordine([d for d in v if d["curva"].iloc[-1] <= K0]); print(len(su), len(giu)); q = sys.argv[2] if len(sys.argv) > 2 else "12"
if "1" in q: crea(DEST / "Libro_strategie_in_utile.xlsx", su, giu)
if "2" in q: crea(DEST / "Strategie_in_perdita.xlsx", giu)
