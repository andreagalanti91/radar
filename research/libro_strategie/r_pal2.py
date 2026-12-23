"""Le 10 regole crypto della palestra una per una (stesso conto di R3: rischio 1% con freno) e W3.2 + R3 a calo 10%; ciclo 4 «compra il crollo»."""
from comune import *
os.chdir(RIC / "palestra"); sys.path[:0] = [str(RIC / "palestra")]; import pal as P, run as R, run2 as Q; R.prepara(os.environ["PAL"]); X4 = {a: x for a, x in R.G["X"].items() if a in P.CRY}; Tt, E = R.tab(); Tt = Tt[(Tt.cl == "cry") & ~Tt.aperta & (Tt.g >= "2022-01-01") & (Tt.g <= "2026-12-21")]
D = dict(R1="Rottura dei 20 giorni con volume", R2="Rottura dei 55 giorni", R4="Ritracciamento nel trend", R5="Contro l'eccesso di 3 giorni", R6="Segue il flusso forte", R7="Flusso contro prezzo", R8="Funding estremo", R9="Dopo una liquidazione", R12="Ritracciamento nel verso di W3.2"); cal = X4["BTC"].index[X4["BTC"].index >= "2022-01-01"]; idx = {a: {g: i for i, g in enumerate(x.index)} for a, x in X4.items()}
for k, nome in D.items():
    y0 = Tt[Tt.regola == k]; pg = {g: list(zip(y.a, y.d, y.i)) for g, y in y0.groupby("g")}; eq = pk = 1.; ap, c, out = {}, [], []
    def reg(a, p, g, viva=False):
        i, e, noz, old, d = p; x = X4[a]; pe = float(x.open.iloc[i + 1]); sl, tp = e["sl"][i], e["tp"][i]; v = x.iloc[idx[a][g]]; o, h, l, cl = (d * (float(q) / pe - 1) for q in (v.open, v.high if d > 0 else v.low, v.low if d > 0 else v.high, v.close)); g_, m = (cl, "ancora aperta") if viva else (o, "stop") if o <= -sl else (-sl, "stop") if l <= -sl else (tp, "obiettivo") if h >= tp else (cl, "20 giorni"); out.append(op(a, d, x.index[i + 1], None if viva else g, pe, pe * (1 + d * g_), noz * K0, old * K0, m))
    for g in cal:
        for a in list(ap):
            i, e, noz, old, d = ap[a]; j = idx[a].get(g)
            if j is None or j <= i: continue
            v = e["per"][i][j - i - 1] * noz; eq += v - old; ap[a][3] = v
            if j - i >= e["dur"][i]: reg(a, ap[a], g); del ap[a]
        pk = max(pk, eq); c.append(eq); cu = max(.25, 1 + (eq / pk - 1) / .10)
        for a, d, i in pg.get(g, ()):
            if a not in ap: ap[a] = [i, E[a][d], .01 * cu * eq / E[a][d]["sl"][i], 0., d]
    for a, p in ap.items(): reg(a, p, cal[-1], True)
    salva("pal_" + k, f"Palestra crypto · {nome} ({k})", "Palestra", nome + " su BTC, ETH, SOL e TRX, con obiettivo 5–15%, stop 3–10% e massimo 20 giorni. Rischia l'1% a operazione.", pd.Series(c, cal) * K0, out)
T3, E3 = Q.ops(X4, "2022-01-01", "2026-12-21"); w = ((R.G["eq"]["BTC"] + R.G["eq"]["ETH"]) / 2)["2022":]; wr, mw = R.ridotto(w, "2022-01-01", "2026-12-21"); r3 = Q.conto(T3, E3, X4, .01); a = r3.pct_change().fillna(0); lo = R.ridotto(r3, "2022-01-01", "2026-12-21")[1]; z = w.pct_change().reindex(a.index).fillna(0); mm = (1 + .5 * mw * z + .5 * lo * a).cumprod(); mr, kk = R.ridotto(mm, "2022-01-01", "2026-12-21")
salva("w32_r3", "W3.2 al 40% + R3, calo massimo 10%", "Unioni con W3.2", "W3.2 e la regola R3 insieme, con gli importi ridotti finché il calo massimo nel passato è il 10%.", mr * K0, None, 23168, 3, nota="Operazioni: quelle delle pagine W3.2 e R3, con importi ridotti. Le quote sono state fissate guardando tutto il periodo."); salva("w32_rid", "W3.2 al 48%, calo massimo 10%", "Unioni con W3.2", "W3.2 con circa metà degli importi, così il calo massimo nel passato è il 10%.", wr * K0, None, 19570, 3, nota="Operazioni: quelle della pagina W3.2, con importi ridotti.")
