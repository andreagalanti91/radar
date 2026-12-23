"""Operazioni delle strategie che negli studi avevano solo la curva: due motori sui 7 giorni, W3.2 a conto condiviso, unioni con gli sblocchi, modelli della palestra, curve giornaliere delle quotazioni nuove, riferimenti."""
from comune import *
import inspect
quale = sys.argv[1]


def ops_motore1(R, W, ix, dol_di, imp_di):
    out = []
    for a, c in ((a, W.simulate(R.FF[a], R.A0)) for a in ("BTC", "ETH")):
        d = dol_di(a, c)
        for t in c["trades"] + ([c["open"]] if c["open"] else []): ap = not t.get("exit"); z = ix[-1] if ap else T(t["exit"]); out.append(op(a, t["side"], t["entry"], None if ap else z, t["entry_px"], float(R.FF[a]["close"].asof(z)) if ap else t["exit_px"], t["expo"] * imp_di(a, c, T(t["entry"])), float(d[T(t["entry"]):z].sum()), MOT.get(None if ap else t["reason"], t.get("reason"))))
    return out


if quale == "due7":
    os.chdir(RIC / "due_motori"); sys.path[:0] = [str(RIC / "due_motori")]; import rapporto_dati as R, dm as E; from concurrent.futures import ThreadPoolExecutor
    M, cal = R.M, R.M["cal"]; ix = cal[(cal >= R.A0) & (cal <= R.A1)]; i0 = cal.get_loc(ix[0]); BB = [E.libro(M, g, E.D(), storia=True) for g in range(7)]; W = R.K.fase(6); rW, fermo, _ = R.w32(6); rW, fermo = rW.reindex(ix).fillna(0), fermo.reindex(ix).ffill()
    L = pd.concat([b["eq"].pct_change().reindex(ix) for b in BB], axis=1).mean(axis=1); spost = fermo.diff().abs().fillna(0) * .001; r = rW + fermo * L - spost; eq = 1e4 * (1 + r).cumprod(); prima = eq.shift(1).fillna(1e4); eL = 1e4 * (1 + L).cumprod(); col = {s: k for k, s in enumerate(M["serie"])}
    def tranche(b, scala, cap):
        gio = np.diff(b["pl"], axis=0, prepend=0)[i0:]; righe, resto = [], {}; reg = b["reg"][b["reg"]["al"] >= ix[0]]
        for t in pd.concat([reg.assign(aperta=False), b["aperte"].assign(al=ix[-1], aperta=True)]).sort_values(["serie", "dal"]).itertuples():
            k = col[t.serie]; a, z = (ix.get_loc(t.dal) if t.dal >= ix[0] else 0), ix.get_loc(t.al); g = gio[a:z + 1, k].copy()
            if (t.serie, a) in resto: g[0] = resto.pop((t.serie, a))
            if not t.aperta:
                fine = (t.usd - g[:-1].sum()) if t.dal >= ix[0] else g[-1]; resto[(t.serie, z)] = g[-1] - fine; g[-1] = fine
            pe = M["O"][cal.get_loc(t.dal), k]; pu = (M["C"] if t.aperta or not np.isfinite(M["O"][i0 + z, k]) else M["O"])[i0 + z, k]
            if not np.isfinite(pu): pu = pd.Series(M["C"][:i0 + z, k]).ffill().iloc[-1]
            righe.append(op(t.serie.split("#")[0].replace("USDT", ""), t.lato, t.dal, None if t.aperta else t.al, pe, pu, t.val * float(cap.iloc[a]), float((g * scala[a:z + 1]).sum()), "ancora aperta" if t.aperta else "uscita di classifica"))
        return righe
    o7, oL = [], []
    for b in BB: p = b["eq"].shift(1).reindex(ix); o7 += tranche(b, (fermo * prima / 7 / p).to_numpy(), fermo * prima / 7); oL += tranche(b, (eL.shift(1).fillna(1e4) / 7 / p).to_numpy(), eL.shift(1).fillna(1e4) / 7)
    e = {}
    def dol(a, c): e[a] = (c["equity"] / c["equity"].iloc[0]).reindex(ix); return e[a].diff().fillna(e[a].iloc[0] - 1) / tot.shift(1).fillna(2.) * prima
    tot = sum((W.simulate(R.FF[a], R.A0)["equity"].pipe(lambda x: x / x.iloc[0])).reindex(ix) for a in ("BTC", "ETH"))
    o7 += ops_motore1(R, W, ix, dol, lambda a, c, g: float(e[a].shift(1).fillna(1)[g] / tot.shift(1).fillna(2.)[g] * prima[g])); o7.append(op("(costi di spostamento fra i due motori)", "—", ix[-1], ix[-1], None, None, 0., -float((spost * prima).sum()), "costo totale del periodo"))
    G = "Altcoin"; TD = "W3.2 su BTC ed ETH, e con i soldi che W3.2 non usa un secondo libro: compra le 8 altcoin con il flusso d'acquisto più forte e vende allo scoperto le 8 più deboli. Diviso in sette parti, una per giorno della settimana."
    salva("due_7", "Due motori, diviso sui 7 giorni", G, TD, eq, o7, 188682, 2, nota="Senza le 10 settimane migliori il rendimento totale scende a +99%. Accantonata dall'utente il 22/12."); salva("libro", "Solo il libro di altcoin (senza W3.2)", G, "Solo il secondo motore: 8 altcoin comprate e 8 vendute, diviso sui 7 giorni.", eL, oL, 68038, 2)
elif quale == "coro":
    os.chdir(RIC / "coro"); sys.path[:0] = [str(RIC / "coro")]; import coro as K, run as R; s = inspect.getsource(K.conto)
    for a, b in (("    def scambia(k, j, dq, px):\n        nonlocal ordini\n", "    flu, VAL = np.zeros(len(A)), np.zeros((len(idx), len(A)))\n\n    def scambia(k, j, dq, px):\n        nonlocal ordini\n        c_ = cassa[k]\n"), ("        q[j] = nuovo; ordini += 1\n", "        flu[j] += cassa[k] - c_; q[j] = nuovo; ordini += 1\n"), ('                if q[j] < 0: cassa[k] -= q[j] * P[A[j]]["close"][i] * FU[A[j]][i]\n', '                if q[j] < 0: cassa[k] -= q[j] * P[A[j]]["close"][i] * FU[A[j]][i]; flu[j] -= q[j] * P[A[j]]["close"][i] * FU[A[j]][i]\n                VAL[i, j] = flu[j] + q[j] * P[A[j]]["close"][i]\n'), ("return dict(eq=pd.Series(eq, idx)", "return dict(VAL=pd.DataFrame(VAL, idx, A), eq=pd.Series(eq, idx)")): assert s.count(a) == 1, a; s = s.replace(a, b)
    K.DERIVA = True; ns = dict(K.__dict__); exec(s, ns); f = {a: x[x["close"].notna()] for a, x in {"BTC": R.build_features(R.load_all()), "ETH": R.build_features(R.load_asset("ETH"))}.items()}; f = {a: x[:"2026-12-21"] for a, x in f.items()}; t3, z3 = R.da_operazioni(f, R.W0); c = ns["conto"](t3, f, True, forzate=z3); V = c["VAL"]; D = V.diff().fillna(V.iloc[0]); out = []; ix = V.index; pr = c["eq"].shift(1).fillna(1.)
    for a, x in f.items():
        r = K.W.simulate(x, R.W0)
        for t in r["trades"] + ([r["open"]] if r["open"] else []): ap = not t.get("exit"); z = ix[-1] if ap else T(t["exit"]); out.append(op(a, t["side"], t["entry"], None if ap else z, t["entry_px"], float(x["close"][z]) if ap else t["exit_px"], t["expo"] * float(pr[T(t["entry"])]) * K0, float(D[a][T(t["entry"]):z].sum()) * K0, MOT.get(None if ap else t["reason"], t.get("reason"))))
    salva("coro_C3", "W3.2 con conto condiviso", "W3.2", "Le stesse operazioni di W3.2, ma BTC ed ETH usano un conto solo: quando uno è fermo, l'altro può usare tutto il capitale.", c["eq"] * K0, out, 175007, 2, nota="Più guadagno perché usa più capitale (in media 59% contro 45%). Giorno peggiore −15,7%. Importo: quello chiesto da W3.2; quando BTC ed ETH insieme superano il conto viene ridotto.")
elif quale == "unioni":
    os.environ["SOLO_C"] = "1"; os.chdir(RIC / "tre_nuove"); sys.path[:0] = [str(RIC / "tre_nuove")]; import json, tn as N, run as R
    s = inspect.getsource(N.short_sblocchi)
    for a, b in (('peso=(u - p["c0"]) / p["cap"], motivo=mot)', 'peso=(u - p["c0"]) / p["cap"], motivo=mot, n=p["n"], pin=p["px"], pout=px, h={**p["h"], i: u - p["c0"]})'), ("q=q, c0=c0, cap=val)", "q=q, c0=c0, cap=val, h={})"), ("        eq[i] = cassa", '        for p in pos: p["h"][i] = p["m"] - p["c0"]\n        eq[i] = cassa'), ("return pd.Series(eq, ix)[da:a], es", 'return pd.Series(eq, ix)[da:a], es + [dict(serie=p["s"], entra=ix[p["i"]], esce=None, motivo=None, n=p["n"], pin=p["px"], pout=C[i1, p["j"]], h=p["h"]) for p in pos]')): assert s.count(a) == 1, a; s = s.replace(a, b)
    ns = dict(N.__dict__); exec(s, ns); d = pd.read_csv(RIC / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); d = d[~d.serie.str.contains("#|SETTLED|BTCUSDT|USDCUSDT")]; cal = pd.date_range(d.data.min(), R.A1); MM = {k: d.pivot(index="data", columns="serie", values=v).reindex(cal) for k, v in (("open", "open"), ("high", "high"), ("close", "close"), ("f", "f"), ("vm", "quote_volume"))}
    MM["vm"] = MM["vm"].rolling(30, min_periods=20).mean().shift(1); BT = R.FF["BTC"][["open", "close", "funding"]].reindex(cal); BT["funding"] = BT.funding.fillna(0); c = R.FF["BTC"].close; sotto = (c < c.ewm(span=50, adjust=False).mean()).shift(1).reindex(cal).fillna(False).to_numpy(bool); EV = N.eventi(pd.read_csv("dati/sblocchi.csv.gz"), pd.read_csv("dati/mappa.csv")); ES = json.loads(Path("esiti_C.json").read_text()); w = R.W32
    for n, kw in (("C1", dict(prima=30, dopo=0)), ("C2", dict(prima=30, dopo=0, coperta=True)), ("C3", dict(prima=14, dopo=14, coperta=True)), ("C4", dict(prima=30, dopo=0, filtro=sotto))):
        e, es = ns["short_sblocchi"](EV, MM, BT, R.DA, R.A1, **kw); u = N.insieme(w, e, "sopra"); pu, pe, pw = u.shift(1).fillna(1.), e.shift(1).fillna(1.), w.shift(1).fillna(1.); fc, out = .5 * pu / pe, []
        for x in es: h = pd.Series({cal[i]: v for i, v in x["h"].items()}).sort_index(); g = h.diff().fillna(h.iloc[0]); out.append(op(x["serie"].replace("USDT", ""), -1, x["entra"], x["esce"], x["pin"], x["pout"], x["n"] * float(fc[x["entra"]]) * K0, float((g * fc.reindex(g.index)).sum()) * K0, "stop 30%" if x["motivo"] == "stop" else "data prevista" if x["motivo"] else "ancora aperta"))
        for a, r in R.RR.items():
            q = R.EQ[a].diff().fillna(0) / 2 / pw * pu
            for t in r["trades"] + ([r["open"]] if r["open"] else []): ap = not t.get("exit"); z = u.index[-1] if ap else T(t["exit"]); out.append(op(a, t["side"], t["entry"], None if ap else z, t["entry_px"], float(R.FF[a].close[z]) if ap else t["exit_px"], t["expo"] * float((R.EQ[a].shift(1).fillna(1) / 2 / pw * pu)[T(t["entry"])]) * K0, float(q[T(t["entry"]):z].sum()) * K0, MOT.get(None if ap else t["reason"], t.get("reason"))))
        nome = {"C1": "short sblocchi", "C2": "short sblocchi coperto con BTC", "C3": "short sblocchi −14/+14", "C4": "short sblocchi con BTC debole"}[n]
        salva(n + "_w32", "W3.2 + " + nome, "Unioni con W3.2", f"W3.2 intera e, sullo stesso conto, la strategia «{nome}» con metà dell'importo.", u * K0, out, ES[n]["insieme"]["finale"], 2, nota="Usa più capitale di W3.2 da sola: serve leva quando tutte e due sono dentro.")
elif quale.startswith("pal"):
    os.chdir(RIC / "palestra"); sys.path[:0] = [str(RIC / "palestra")]; import pal as P, run as R; s = inspect.getsource(P.conto); a = "    return pd.Series(curva, date_), fatte"; assert s.count(a) == 1; ns = dict(P.__dict__); exec(s.replace(a, "    fatte += [(q[6], None, a, q[1], q[4], 0., q[3]) for a, q in ap.items()]\n" + a), ns); P.conto = ns["conto"]; R.prepara(os.environ["PAL"]); X = R.G["X"]; u = quale[4:]
    att = {("crypto", "A0"): 11478, ("crypto", "A1"): 9428, ("crypto", "A2"): 11967, ("tradfi", "A0"): 10030, ("tradfi", "A1"): 9554, ("tradfi", "A2"): 9341, ("insieme", "A0"): 10002, ("insieme", "A1"): 10032, ("insieme", "A2"): 10147}; NU = dict(crypto="crypto", tradfi="TradFi", insieme="crypto + TradFi"); NM = dict(A0="tutte le regole", A1="modello prudente", A2="modello che prevede")
    for m in ("A0", "A1", "A2"):
        c, f, E, cal = R.prova(u, m); out = []
        for g, fine, a, d, ut, res, noz in f.itertuples(index=False): x = X[a]; i = x.index.get_loc(g); pe = float(x.open.iloc[i + 1]); viva = fine is None or pd.isna(fine); out.append(op(a, d, x.index[i + 1], None if viva else fine, pe, float(x.close.iloc[-1]) if viva else None, noz * K0, ut * K0, "ancora aperta" if viva else "stop, obiettivo o 20 giorni"))
        salva(f"pal_{u}_{m}", f"Palestra {NU[u]} · {NM[m]}", "Palestra", "Regole giornaliere con obiettivo 5–15% e stop massimo 10%; rischio 1% a operazione. " + dict(A0="Prende tutti i segnali.", A1="Un modello che impara ogni giorno tiene solo i segnali con buona probabilità.", A2="Un modello che impara ogni giorno tiene solo i segnali con guadagno previsto più alto.")[m], c * K0, out, att[u, m], 2)
elif quale == "varie":
    os.chdir(RIC / "quotazioni_nuove"); sys.path[:0] = [str(RIC / "quotazioni_nuove")]; import qn_run as Q; pn, SS = Q.carica(); L = Q.L
    for n, a, t in (("N1", 6008, "Vende allo scoperto ogni perp quotato da 15 a 180 giorni, coperto con BTC."), ("N2", 13197, "Come N1, solo le monete sotto il prezzo del primo giorno.")):
        q = Q.M.corri(SS, Q.REGOLE[n]); y = q["netto"][q["attive"]]; es = []
        for W, S, k in zip(q["W"], SS, range(7)): pk = {c: v.set_axis(v.index - pd.Timedelta(days=k)) for c, v in pn.items()}; e, _ = L.giornaliera(W, S, pk, L.corri(W, S)["costi"]); es.append(e.set_axis(e.index + pd.Timedelta(days=k)))
        e = pd.concat(es, axis=1, sort=True).ffill().mean(axis=1)[y.index[0]:]; salva(n, f"Short sulle monete appena quotate ({'tutte' if n == 'N1' else 'sotto il primo giorno'})", "Altcoin", t, e / e.iloc[0] * K0, None, a, 2, nota="Portafoglio ribilanciato ogni settimana su decine di monete: non ha un elenco di operazioni singole.")
    from radar.data import load_all, load_asset
    from radar.features import build_features
    for k, d in (("BTC", build_features(load_all())), ("ETH", build_features(load_asset("ETH")))): c = d["close"].dropna()["2021-01-01":"2026-12-21"]; o0 = float(d["open"]["2021-01-01"]); salva("rif_" + k.lower(), f"Comprare e tenere {k}", "Riferimento", f"Nessuna strategia: 10.000 $ di {k} comprati il 1° gennaio 2021 e mai venduti.", c / o0 * K0, [op(k, 1, "2021-01-01", None, o0, float(c.iloc[-1]), K0, float(c.iloc[-1] / o0 - 1) * K0, "ancora aperta")])
