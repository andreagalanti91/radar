"""Palestra (R3 e modelli), strappo e balzi, coro, short sulle quotazioni nuove, modelli che imparano, dwell block, opzioni vendute."""
from comune import *
quale = sys.argv[1]
if quale == "coro":
    os.chdir(RIC / "coro"); sys.path[:0] = [str(RIC / "coro")]; C = pd.read_csv("curve_deriva.csv", index_col=0, parse_dates=True); print(list(C.columns))
    for c, n, t, a in (("C3", "W3.2 con conto condiviso", "Le stesse operazioni di W3.2, ma BTC ed ETH usano un conto solo: quando uno è fermo, l'altro può usare tutto il capitale.", 175007), ("C2", "Coro, conto condiviso", "189 varianti di W3.2 votano ogni giorno quanto stare dentro, su un conto solo.", 73697), ("C1", "Coro, conti separati", "Le 189 varianti che votano, metà conto su BTC e metà su ETH.", 44291)):
        salva("coro_" + c, n, "W3.2", t, C[c] * K0, None, a, 2, nota="Stesse date e prezzi della pagina W3.2: cambia l'importo." if c == "C3" else "Entra ed esce a gradi ogni giorno: non ha un elenco di operazioni chiuse.")
elif quale == "varie":
    Q = pd.read_csv(RIC / "quotazioni_nuove/settimane.csv", index_col=0, parse_dates=True)
    for n, a, t in (("N1", 6008, "Vende allo scoperto ogni perp quotato da 15 a 180 giorni, coperto con BTC."), ("N2", 13197, "Come N1, solo le monete sotto il prezzo del primo giorno.")):
        e = Q[f"{n} equity"].dropna(); print(n, e.iloc[0], e.iloc[-1]); salva(n, f"Short sulle monete appena quotate ({n})", "Altcoin", t, e / 1.0 * K0, None, a, 200, nota="Portafoglio ribilanciato ogni settimana: non ha un elenco di operazioni singole. Curva settimanale.")
    m = pd.read_csv(RIC / "modello_apprendimento/curve.csv", index_col=0, parse_dates=True); att = {"G1 parti uguali": 19334, "G1 L1": 17832, "G1 L2": 10162, "G1 L3": 25369, "G1 L4": 11394, "G2 parti uguali": 17507, "G2 L1": 16383, "G2 L2": 16153, "G2 L3": 15167, "G2 L4": 14277}
    nm = {"parti uguali": "parti uguali", "L1": "fiducia progressiva", "L2": "le migliori tre", "L3": "fiducia prudente", "L4": "modello con contesto"}
    for k, a in att.items():
        g, z = k[:2], k[3:]; r = m[k].dropna(); salva("ml_" + k.replace(" ", "_"), f"Modello che impara · {'22 classiche' if g == 'G1' else '27 dell’archivio'} · {nm[z]}", "Modelli che imparano", "Ogni settimana divide il capitale fra molte strategie: " + nm[z] + ".", (1 + r).cumprod() * K0, None, a, 30, nota="Muove quote fra strategie, non apre operazioni proprie. Curva settimanale.")
elif quale == "palestra":
    os.chdir(RIC / "palestra"); sys.path[:0] = [str(RIC / "palestra")]; import pal as P, run as R, run2 as Q2; R.prepara(os.environ["PAL"]); X4 = {a: x for a, x in R.G["X"].items() if a in P.CRY}; Tt, E = Q2.ops(X4, "2022-01-01", "2026-12-21"); r = .01
    cal = X4["BTC"].index[X4["BTC"].index >= "2022-01-01"]; idx = {a: {g: i for i, g in enumerate(x.index)} for a, x in X4.items()}; pg = {g: list(zip(y.a, y.d, y.i)) for g, y in Tt.groupby("g")}; eq = pk = 1.; ap, c, out = {}, [], []
    def reg(a, p, g, aperta=False):
        i, e, noz, old, d = p; x = X4[a]; j = idx[a][g]; pe = float(x.open.iloc[i + 1]); lordo = None; k = e["dur"][i]; sl, tp = e["sl"][i], e["tp"][i]; o, h, l, cl = (d * (float(x[q].iloc[j]) / pe - 1) for q in ("open", "high" if d > 0 else "low", "low" if d > 0 else "high", "close")); g_, m = (cl, "ancora aperta") if aperta else (o, "stop") if o <= -sl else (-sl, "stop") if l <= -sl else (tp, "obiettivo") if h >= tp else (cl, "20 giorni"); out.append(op(a, d, x.index[i + 1], None if aperta else g, pe, pe * (1 + d * g_), noz * K0, old * K0, m))
    for g in cal:                                                                    # come run2.conto, segnando le operazioni
        for a in list(ap):
            i, e, noz, old, d = ap[a]; j = idx[a].get(g)
            if j is None or j <= i: continue
            v = e["per"][i][j - i - 1] * noz; eq += v - old; ap[a][3] = v
            if j - i >= e["dur"][i]: reg(a, ap[a], g); del ap[a]
        pk = max(pk, eq); c.append(eq); cu = max(.25, 1 + (eq / pk - 1) / .10)
        for a, d, i in pg.get(g, ()):
            if a not in ap: ap[a] = [i, E[a][d], r * cu * eq / E[a][d]["sl"][i], 0., d]
    for a, p in ap.items(): reg(a, p, cal[-1], True)
    salva("R3", "Compressione e rottura (R3)", "Palestra", "Su BTC, ETH, SOL e TRX: aspetta che il prezzo si comprima (bande strette) e segue la rottura. Stop 3–10%, obiettivo 5–15%, massimo 20 giorni. Rischia l'1% del conto a operazione.", pd.Series(c, cal) * K0, out, 12483, 2, nota="È la regola titolare della Palestra sul sito (sulla carta). Partenza 2022.")
    CC = pd.read_csv("curve3.csv", index_col=0, parse_dates=True); print(list(CC.columns))
    cv = pd.read_csv("curve.csv", index_col=0, parse_dates=True); print(list(cv.columns))
    for k, n, a in (("crypto A0", "Palestra crypto · tutte le regole", 11478), ("crypto A1", "Palestra crypto · modello 1", 9428), ("crypto A2", "Palestra crypto · modello 2", 11967), ("tradfi A0", "Palestra TradFi · tutte le regole", 10030), ("tradfi A1", "Palestra TradFi · modello 1", 9554), ("tradfi A2", "Palestra TradFi · modello 2", 9341), ("insieme A0", "Palestra crypto + TradFi · tutte le regole", 10002), ("insieme A1", "Palestra crypto + TradFi · modello 1", 10032), ("insieme A2", "Palestra crypto + TradFi · modello 2", 10147)):
        s = cv[k].dropna(); salva("pal_" + k.replace(" ", "_"), n, "Palestra", "Regole giornaliere con obiettivo 5–15% e stop massimo 10%; i modelli scelgono ogni giorno a quali dare fiducia.", s * K0, None, a, 12, nota="Curva settimanale.")
elif quale == "balzo":
    os.chdir(RIC / "balzo"); sys.path[:0] = [str(RIC / "balzo")]; import bal as B
    def conto(Tt, id, nome, testo, atteso, nota=""):
        v = p = 1e4; ap, S, out = [], [], []
        def chiudi(x):
            nonlocal v, p
            v += x[1]; p = max(p, v); S.append((x[0], v)); r = x[2]; out.append(op(r.m, r.d, r.entra, r.esce, r.px if r.px == r.px else None, r.px * (1 + r.d * r.lordo) if r.px == r.px and r.lordo == r.lordo else None, x[3], x[1], {"tempo": "tempo scaduto", "stop": "stop", "obiettivo": "obiettivo"}.get(r.perche, r.perche)))
        for r in Tt.itertuples():
            for x in sorted((x for x in ap if x[0] <= r.entra), key=lambda x: x[:2]): chiudi(x)
            ap = [x for x in ap if x[0] > r.entra]
            if len(ap) >= 3: continue
            ri = v * .01 * max(.25, 1 - (1 - v / p) / .10); ap.append((r.esce, ri * r.R, r, ri / r.sl))
        for x in sorted(ap, key=lambda x: x[:2]): chiudi(x)
        s = pd.Series([a[1] for a in S], [a[0] for a in S]); g = s.groupby(s.index.normalize()).last().reindex(pd.date_range(B.DA.normalize(), B.FINE.normalize() - pd.Timedelta(days=1))).ffill().fillna(1e4); salva(id, nome, "Balzi e strappi", testo, g, out, atteso, 3, nota=nota + " Il saldo si aggiorna all'uscita di ogni operazione; rischio 1%, massimo 3 posizioni insieme.")
    D = dict(B1="Compra subito dopo un balzo di prezzo e volume, su 12 monete.", B2="Come B1, solo se comprano anche sullo spot.", B3="Come B1, solo se si stanno chiudendo gli short.", B4="Dopo il balzo aspetta il ritracciamento a metà e compra lì.", B5="Quando balza un'altra moneta compra BTC.", B6="Quando balzano tre monete insieme compra BTC.", B7="Vende il balzo, sperando che torni indietro.", GIU="Vende allo scoperto dopo un crollo improvviso.")
    N = dict(B1="Rincorri il balzo", B2="Rincorri il balzo se compra lo spot", B3="Rincorri il balzo se chiudono gli short", B4="Compra il ritracciamento del balzo", B5="Balza un'altra moneta, compra BTC", B6="Balzano in tre, compra BTC", B7="Vendi il balzo", GIU="Vendi il crollo"); O = pd.read_csv("operazioni.csv", parse_dates=["g", "entra", "esce"]); F = pd.read_csv("regole.csv").set_index("regola").finale
    for k in D: conto(O[O.regola == k].sort_values(["entra", "m"]), k, N[k], D[k], int(F[k]))
    V = pd.read_csv("ciclo11_operazioni.csv", parse_dates=["t", "entra", "esce"]).assign(d=1, px=np.nan, lordo=np.nan); V["g"] = V.t; V = V[V.gr != "C"].sort_values(["entra", "m"])
    TS = "Compra appena scatta uno strappo in salita (prezzo e volume) ed esce dopo 4 ore, con stop."
    conto(V[(V.gr == "B")], "strappo4", "Strappo in salita, 4 ore (BTC ETH SOL ZEC)", TS, 10484, "Senza stop e senza limite di posizioni il guadagno medio era +0,80% a operazione: gli stop ne tolgono gran parte."); conto(V[(V.gr == "B") & (V.m != "ZEC")], "strappo3", "Strappo in salita, 4 ore (BTC ETH SOL)", TS, 11241); conto(V, "strappo32", "Strappo in salita, 4 ore (32 monete)", TS, 9199)
    C4 = pd.read_csv("crollo_operazioni.csv", parse_dates=["g", "entra", "esce"]); print(C4.groupby(["v", "gr"]).size().to_dict())
elif quale == "dwell":
    O = pd.read_csv(RIC / "dwell_block/operazioni.csv", parse_dates=["entra", "esce"]); F = pd.read_csv(RIC / "dwell_block/varianti.csv").set_index("variante").finale; cal = pd.date_range("2021-01-01", "2026-11-30"); K_ = {a: pd.read_csv(RIC / f"dwell_block/cache/{a.lower()}_15m.csv.gz", index_col=0, parse_dates=True)["open"] for a in ("BTC", "ETH")}
    N = dict(V1="Rottura", V2="Flip", V3="Ritorno al bordo", V4="Falsa rottura", V5="Assorbimento", V6="Nel verso di W3.2", V7="Swing con trailing"); sys.path[:0] = [str(RIC / "dwell_block"), str(RIC / "premi"), str(RIC / "coro"), str(RIC / "w32_unita")]; import db as X
    for v in N:
        eq, out = 0, []
        for a in ("BTC", "ETH"):
            x = O[(O["var"] == v) & (O.asset == a)].copy(); x["g"] = x.esce.dt.normalize(); s = (1 + x.groupby("g").conto.sum()).reindex(cal).fillna(1).cumprod() / 2; eq = eq + s; pr = s.shift(1).fillna(.5)
            for r in x.itertuples(): cap = float(pr[r.g]) * K0; out.append(op(a, r.verso, r.entra, r.esce, float(K_[a].get(r.entra, np.nan)), None, cap * min(X.LEVA, X.RISCHIO / r.rischio), cap * r.conto, "stop, obiettivo o tempo"))
        salva("dwell_" + v, "Dwell block · " + N[v], "Dwell block", "Zone di prezzo a 15 minuti dove BTC ed ETH restano fermi a lungo: " + N[v].lower() + ". Rischio 1% a operazione.", eq * K0, out, int(F[v]), 25)
