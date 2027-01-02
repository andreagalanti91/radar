"""B3 quanta perdita scegliere · B4 esecuzione a mano (ritardi, avviso contro ordine, costi, funding)."""
from rg import *  # noqa: F401,F403


def insieme(a, b):
    """BTC e ETH con 30.000 $ ciascuno, conti separati, nessun ribilanciamento."""
    b = b.reindex(a.index).ffill(); return 30000 * (a / a.iloc[0] + b / b.iloc[0])


def perdite_di_fila(pn):
    peg, n, x, nm = 0.0, 0, 0.0, 0
    for v in pn:
        x, n = (x + np.log1p(v), n + 1) if v < 0 else (0.0, 0)
        if x < peg: peg, nm = x, n
    return 100 * np.expm1(peg), nm


def b3(F):
    p("\n## B3. QUANTA PERDITA SCEGLIERE (rischio allo stop iniziale in % della quota; R_LONG = R_SHORT; 25% = W3.2)")
    p("«due stop» = perdita in $ se scattano insieme i due stop iniziali con 30.000 $ + 30.000 $ (costi inclusi, esecuzione al livello): massimo teorico e, fra parentesi, la mediana delle distanze vere agli ingressi passati")
    p("(l'esposizione non supera 1: se lo stop è più vicino del rischio scelto si perde meno). «calo su 60.000 $» = calo percentuale massimo × 60.000.")
    for tit, c in (("STORIA PIENA", {}), ("SENZA USCITE PER DISTRIBUZIONE (non scattano su nessun long dal 11/03/2024)", SENZA_DIST)):
        rr = []
        for R in (.05, .075, .10, .15, .20, .25):
            with cambia(R_LONG=R, R_SHORT=R, **c):
                r = {k: G(f, s) for k, (f, s) in F.items()}; r["BTC+ETH dal 2021"] = dict(equity=insieme(r["BTC21"]["equity"], r["ETH21"]["equity"]), trades=[])
                per = []
                for k in ("BTC21", "ETH21"):
                    x = []
                    for t in tutte(r[k]):
                        fee = W.FEE_SPOT if t["side"] == "long" else W.FEE_PERP; sg = 1 if t["side"] == "long" else -1
                        x.append(t["expo"] * (abs(t["stop0"] * (1 - W.SLIP * sg) / t["entry_px"] - 1) + 2 * fee))
                    per.append(x)
                due_max, due_med = 30000 * (max(per[0]) + max(per[1])), 30000 * (np.median(per[0]) + np.median(per[1]))
                for k in ("BTC18", "BTC21", "ETH21", "BTC+ETH dal 2021"):
                    y = num(r[k]["equity"]); d = dict(R=f"{100*R:g}%", serie=k, finale=round(y["fin"]), CAGR=round(y["cagr"], 1), calo=round(y["dd"], 1), CAGR_calo=round(y["mar"], 2))
                    if r[k]["trades"]:
                        s, n = perdite_di_fila([t["pnl"] for t in r[k]["trades"]]); d["esposizione media"] = round(float(np.mean([t["expo"] for t in tutte(r[k])])), 2)
                        d["peggior serie perse"] = f"{s:.1f}% ({n})"
                    else:
                        d["esposizione media"] = d["peggior serie perse"] = ""
                    if "+" in k: d["calo su 60.000 $"] = f"{-600*y['dd']:,.0f}"; d["due stop $"] = f"{due_max:,.0f} ({due_med:,.0f})"
                    else: d["calo su 60.000 $"] = d["due stop $"] = ""
                    rr.append(d)
        d = pd.DataFrame(rr).rename(columns={"finale": "finale 10k"}); d["o"] = d["serie"].map({"BTC+ETH dal 2021": 0, "BTC18": 1, "BTC21": 2, "ETH21": 3}); p(f"\n{tit}\n" + d.sort_values(["o"], kind="stable").drop(columns="o").to_string(index=False))


def b4(F):
    p("\n## B4. ESECUZIONE A MANO (BTC ed ETH dal 2021 al 30/11/2026, dove finiscono le candele a 1 minuto; 10.000 $)")
    casi = [("W3.2, tutto puntuale", {})] + [(f"ingressi e uscite del lunedì +{n}", dict(d_in=x, d_out=x)) for n, x in (("6 h", 6), ("12 h", 12), ("24 h", 24), ("48 h", 48), ("7 giorni", 168))]
    casi += [(f"solo ingressi +{n}", dict(d_in=x)) for n, x in (("24 h", 24), ("7 giorni", 168))] + [(f"solo uscite +{n}", dict(d_out=x)) for n, x in (("24 h", 24), ("7 giorni", 168))]
    casi += [(f"stop come ordine, livello nuovo spostato {x} h dopo", dict(L=x)) for x in (1, 8, 24)] + [(f"nessun ordine: avviso letto {x} h dopo il tocco", dict(ordine=False, L=x)) for x in (1, 8, 24)]
    casi += [("realistico: +8 h su tutto, stop come ordine", dict(d_in=8, d_out=8, L=8)), ("peggio: +24 h su tutto, nessun ordine", dict(d_in=24, d_out=24, L=24, ordine=False)), ("short eseguiti sul perpetuo (ordine e prezzi)", dict(hp=True))]
    tab, E = [], {}
    for k, a in (("BTC21", "BTC"), ("ETH21", "ETH")):
        f, s = F[k]; h, hp = orarie(a), orarie(a, "perp"); w = W.weekly_bars(f)
        for n, o in casi:
            o = dict(o)
            if o.get("hp"): o["hp"] = hp
            E[k, n] = (r := HH(f, h, s, w=w, **o)); y = num(r["equity"]); b = num(E[k, casi[0][0]]["equity"])
            pn = [t["pnl"] for t in r["trades"]]
            tab.append({"asset": a, "caso": n, "finale $": round(y["fin"]), "contro W3.2 %": round(100 * (y["fin"] / b["fin"] - 1), 1), "CAGR %": round(y["cagr"], 1), "calo %": round(y["dd"], 1), "chiuse": len(pn), "ingressi annullati": r["annullati"], "peggiore %": round(100 * min(pn), 1)})
    p(pd.DataFrame(tab).to_string(index=False))
    rr = []
    for n, _ in casi:
        y = num(insieme(E["BTC21", n]["equity"], E["ETH21", n]["equity"])); rr.append({"caso": n, "60.000 $ diventano": f"{6*y['fin']:,.0f}", "CAGR %": round(y["cagr"], 1), "calo %": round(y["dd"], 1)})
    p("\nBTC + ETH insieme (30.000 + 30.000 $)\n" + pd.DataFrame(rr).to_string(index=False))
    p("\nPerché l'avviso costa o rende: differenza per operazione uscita dallo stop (punti di quota, avviso letto 1, 8 e 24 ore dopo contro ordine in exchange)")
    for k in ("BTC21", "ETH21"):
        base = {t["signal"]: t for t in E[k, casi[0][0]]["trades"] if t["reason"] == "stop"}; rr = []
        for sg, t in base.items():
            d = dict(segnale=sg, lato=t["side"], uscita=t["exit"], ordine=round(100 * t["pnl"], 1))
            for L in (1, 8, 24):
                x = next((z for z in E[k, f"nessun ordine: avviso letto {L} h dopo il tocco"]["trades"] if z["signal"] == sg), None); d[f"avviso {L} h"] = round(100 * (x["pnl"] - t["pnl"]), 1) if x else None
            rr.append(d)
        p(f"{k}\n" + pd.DataFrame(rr).to_string(index=False))
    p("\nPerché spostare tardi lo stop non cambia nulla, e quanto scivola un ordine vero: ultimo cambio del livello prima del tocco, e prezzi nel MINUTO del tocco (spot per i long, perpetuo per gli short)")
    for k, a in (("BTC21", "BTC"), ("ETH21", "ETH")):
        f, s = F[k]; g = G(f, s); rr = []
        for t in g["trades"]:
            if t["reason"] not in ("stop", "trail"): continue
            lv = g["liv"]; g1 = pd.Timestamp(t["exit"]); z_ = lv[t["entry"]:t["exit"]]; camb = z_[z_.diff().abs() > 1e-9]; sg = 1 if t["side"] == "long" else -1
            mk = "spot" if sg > 0 else "perp"; q = np.load(CACHE / {("BTC", "spot"): "BTCUSDT_abs_spot.npz", ("ETH", "spot"): "ETHUSDT_abs_spot.npz", ("BTC", "perp"): "BTCUSDT_1m.npz", ("ETH", "perp"): "ETHUSDT_1m.npz"}[(a, mk)])
            m0 = int((g1 - pd.Timestamp(0)).total_seconds() // 60); i0, i1 = np.searchsorted(q["t"], [m0, m0 + 1440]); l, h_, c, tt = q["l"][i0:i1], q["h"][i0:i1], q["c"][i0:i1], q["t"][i0:i1]
            j = np.flatnonzero(l <= lv[g1] if sg > 0 else h_ >= lv[g1])
            if not len(j): rr.append({"uscita": t["exit"], "lato": t["side"], "livello": round(lv[g1], 1), "nota": "il perpetuo non tocca"}); continue
            j = j[0]; sl = lambda x: round(100 * sg * (x / lv[g1] - 1), 2)  # noqa: E731
            rr.append({"uscita": t["exit"], "lato": t["side"], "livello": round(lv[g1], 1), "giorni dall'ultimo spostamento": (g1 - camb.index[-1]).days if len(camb) else None, "ora UTC del tocco": str(pd.Timestamp(int(tt[j]), unit="m"))[11:16], "chiusura del minuto contro il livello %": sl(c[j]), "estremo del minuto %": sl(l[j] if sg > 0 else h_[j]), "estremo nei 15 min dopo %": sl(l[j:j+15].min() if sg > 0 else h_[j:j+15].max())})
        p(f"{k}\n" + pd.DataFrame(rr).to_string(index=False))
    p("  (lo storico mette 0,10% di scivolamento; negativo = peggio del livello)")
    p("\nRitardo sugli ingressi/uscite del lunedì: effetto per operazione a +24 h (punti di quota)")
    for k in ("BTC21", "ETH21"):
        b = {t["signal"]: t["pnl"] for t in tutte(E[k, casi[0][0]])}; v = {t["signal"]: t["pnl"] for t in tutte(E[k, "ingressi e uscite del lunedì +24 h"])}
        p(f"  {k}: " + " · ".join(f"{s[2:]} {100*(v[s]-b[s]):+.1f}" if s in v else f"{s[2:]} non entrata" for s in b))

    p("\nCosti e scivolamento (motore giornaliero, tutta la storia fino a oggi)")
    rr = []
    for k, (f, s) in F.items():
        for m in (1, 2, 4):
            for solo in (("commissioni e scivolamento", 1), ("solo scivolamento", 0)):
                if m == 1 and not solo[1]: continue
                c = dict(SLIP=W.SLIP * m) | (dict(FEE_SPOT=W.FEE_SPOT * m, FEE_PERP=W.FEE_PERP * m) if solo[1] else {})
                with cambia(**c): y = num(G(f, s)["equity"])
                rr.append({"serie": k, "costi": f"×{m} {solo[0]}", "finale $": round(y["fin"]), "CAGR %": round(y["cagr"], 1), "calo %": round(y["dd"], 1)})
    p(pd.DataFrame(rr).to_string(index=False))
    p("\nFunding vero (tassi Binance; BTC prima di settembre 2019 non c'è e vale zero; gennaio 2027 è di Coinalyze, non definitivo)")
    for k, (f, s) in F.items():
        r, q = G(f, s), G(f, s, long_perp=True); a, b = num(r["equity"]), num(q["equity"])
        sh = [t for t in tutte(r) if t["side"] == "short"]; lo = [t for t in tutte(q) if t["side"] == "long"]
        p(f"  {k}: short, funding incassato (+) o pagato (−) in punti di quota per operazione: " + ", ".join(f"{t['signal'][2:]} {100*t['fund']:+.1f}" for t in sh) + f" · somma {100*sum(t['fund'] for t in sh):+.1f}")
        p(f"     se i long si facessero sul perpetuo invece che in spot: " + ", ".join(f"{t['signal'][2:]} {100*t['fund']:+.1f}" for t in lo) + f" · finale {b['fin']:,.0f} $ contro {a['fin']:,.0f} $, calo {b['dd']:.1f}% contro {a['dd']:.1f}%")


def main():
    F = frames(); b3(F); b4(F)
if __name__ == "__main__": main()
