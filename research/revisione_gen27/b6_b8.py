"""B6 quanto manca al bordo · B7 BTC ed ETH insieme · B8 partenza nel 2027."""
from rg import *  # noqa: F401,F403
from b3_b4 import insieme


def margini(w):
    """Margine con segno di ogni condizione (positivo = soddisfatta). Prezzi in % della media, flusso in deviazioni, MACD in % del prezzo."""
    c = w["close"]; L = pd.DataFrame({"sopra SMA40": c / w["sma"] - 1, "EMA20 in salita": w["ema20"] / w["ema20"].shift(1) - 1, "sopra EMA21": c / w["ema21"] - 1, "flusso > 0": w["flow"]})
    L["MACD > segnale"], L["MACD > 0"] = (w["macd"] - w["macd_sig"]) / c, w["macd"] / c
    S = pd.DataFrame({"sotto SMA40": 1 - c / w["sma"], "SMA40 in calo": 1 - w["sma"] / w["sma"].shift(4), "EMA20 in calo": 1 - w["ema20"] / w["ema20"].shift(1), "sotto EMA21": 1 - c / w["ema21"], "flusso < 0": -w["flow"]})
    return L, S


def b6(F):
    p("\n## B6. QUANTO MANCA AL BORDO (a ogni segnale d'ingresso: margine di ogni condizione ÷ deviazione standard storica di quel margine; «per poco» = meno di 0,10)")
    for k in ("BTC18", "ETH21"):
        f, s = F[k]; r = G(f, s); w = r["weekly"]; L, S = margini(w); base = num(r["equity"])["fin"]; rr = []; tot = sum(np.log1p(t["pnl"]) for t in r["trades"])
        sd = {c: x[x.index >= s].std() for c, x in [(c, L[c]) for c in L] + [(c, S[c]) for c in S]}
        for t in tutte(r):
            g = pd.Timestamp(t["signal"]); M = L if t["side"] == "long" else S; cc = list(M)
            if t["side"] == "long" and w.loc[g, "trend_age"] < W.OLD_TREND: cc = cc[:4]
            z = {c: float(M.loc[g, c] / sd[c]) for c in cc}; m = min(z, key=z.get); b = num(G(f, s, blocca={t["signal"]})["equity"])["fin"]
            vicine = [c for c in cc if z[c] < .10]; rr.append({"segnale": t["signal"], "lato": t["side"], "risultato %": round(100*t["pnl"], 1), "condizione più stretta": m, "margine/dev": round(z[m], 2), "2ª": round(sorted(z.values())[1], 2), "flusso/dev": round(z[cc[3] if t["side"] == "long" else "flusso < 0"], 2),
                "età trend": int(w.loc[g, "trend_age"]), "per poco": "; ".join(vicine), "finale se saltata quella domenica, %": round(100*(b/base-1), 1)})
        d = pd.DataFrame(rr); v = d[d["per poco"] != ""]; p(f"\n{k}\n" + d.to_string(index=False))
        lg = sum(np.log1p(t["pnl"]) for t in r["trades"] if t["signal"] in set(v["segnale"]))
        p(f"  operazioni con almeno una condizione superata per poco: {len(v)} su {len(d)} → {100*lg/tot:.0f}% del guadagno logaritmico delle chiuse; fra 0,10 e 0,25: {int(((d['margine/dev'] >= .1) & (d['margine/dev'] < .25)).sum())}")
        p(f"  quale condizione è la più stretta: {d['condizione più stretta'].value_counts().to_dict()} · quale è sotto 0,10: {pd.Series([c for x in v['per poco'] for c in x.split('; ')]).value_counts().to_dict()}")
        b = num(G(f, s, blocca=set(v["segnale"]))["equity"]); p(f"  se TUTTE quelle domeniche fossero andate dall'altra parte (ingresso alla prima domenica utile dopo): {b['fin']:,.0f} $ contro {base:,.0f} $, calo {b['dd']:.1f}%")
        # quasi mancati: domeniche senza posizione e senza segnale, con UNA sola condizione mancante per meno di 0,10 deviazioni
        pos = pd.Series(False, w.index)
        for t in tutte(r): pos[(w.index >= t["entry"]) & (w.index < (t["exit"] or "2100-01-01"))] = True
        q = []
        for g in w.index[(w.index >= s) & ~pos & ~w["long"] & ~w["short"]]:
            for lato, M, cc in (("long", L, list(L) if w.loc[g, "trend_age"] >= W.OLD_TREND else list(L)[:4]), ("short", S, list(S))):
                z = (M.loc[g, cc] / pd.Series({c: sd[c] for c in cc})); ko = z[z <= 0]
                if len(ko) == 1 and ko.iloc[0] > -.10: q.append(f"{g.date()} {lato} ({ko.index[0]} {ko.iloc[0]:+.2f})")
        p(f"  ingressi MANCATI per poco (una sola condizione sotto la soglia di meno di 0,10): {len(q)} → {', '.join(q)}")
        # uscite alla media a 21 settimane decise per poco
        e = [(t["signal"], t["exit"], float(abs(w.loc[pd.Timestamp(t["exit"]) - DAY, "close"] / w.loc[pd.Timestamp(t["exit"]) - DAY, "ema21"] - 1) / sd["sopra EMA21"])) for t in r["trades"] if t["reason"] == "ema"]
        p("  uscite alla EMA21, distanza dalla media in deviazioni: " + ", ".join(f"{b} {z:.2f}" for a, b, z in e))


def stato(r, idx):
    s = pd.Series(0, idx)
    for t in tutte(r): s[(idx >= t["entry"]) & (idx < (t["exit"] or "2100-01-01"))] = 1 if t["side"] == "long" else -1
    return s


def b7(F):
    p("\n## B7. BTC ED ETH INSIEME (dal 2021, 30.000 + 30.000 $, conti separati)")
    for tit, c in (("storia piena", {}), ("senza uscite per distribuzione", SENZA_DIST)):
        with cambia(**c):
            a, b = G(*F["BTC21"]), G(*F["ETH21"]); i = a["equity"].index; sa, sb = stato(a, i), stato(b, i); p(f"\n{tit}")
            if not c:
                n = len(i); p(f"  giorni: {n}. In posizione BTC {100*(sa != 0).mean():.0f}%, ETH {100*(sb != 0).mean():.0f}%; insieme {100*((sa != 0) & (sb != 0)).mean():.0f}%; di questi stesso verso {100*(sa == sb)[(sa != 0) & (sb != 0)].mean():.0f}%, verso opposto {int(((sa * sb) == -1).sum())} giorni; nessuna posizione {100*((sa == 0) & (sb == 0)).mean():.0f}%")
                ra, rb = a["equity"].resample("W-SUN").last().pct_change(), b["equity"].resample("W-SUN").last().pct_change(); q = (ra != 0) & (rb != 0); p(f"  correlazione settimanale dei risultati {ra.corr(rb):.2f}; quando sono entrambi in posizione {ra[q].corr(rb[q]):.2f} ({int(q.sum())} settimane)")
                m = ((sa == sb) & (sa != 0)); ea, eb = a["equity"], b["equity"]; C = {"a": F["BTC21"][0]["close"].reindex(i), "b": F["ETH21"][0]["close"].reindex(i)}
                def perdita(r, e, px, s):   # perdita del conto, in frazione della sua equity del giorno prima, se lo stop scatta al livello del giorno
                    q_ = pd.Series(0.0, i)
                    for t in tutte(r): q_[(i >= t["entry"]) & (i <= (t["exit"] or "2100-01-01"))] = t["expo"] * t["eq0"] / t["entry_px"] * (1 if t["side"] == "long" else -1)
                    return (q_ * (r["liv"] - px.shift(1)) / e.shift(1))
                la, lb = perdita(a, ea, C["a"], sa), perdita(b, eb, C["b"], sb); tot = (30000*ea + 30000*eb).shift(1); z = ((la * ea.shift(1) + lb * eb.shift(1)) * 30000 / tot)[m].dropna()
                p(f"  se scattano insieme i due stop del giorno (giorni con lo stesso verso, {len(z)}): perdita del conto unico dal giorno prima, mediana {100*z.median():.1f}%, 5% peggiore {100*z.quantile(.05):.1f}%, peggiore {100*z.min():.1f}% il {z.idxmin().date()}")
                st = lambda r: {t["exit"]: t for t in r["trades"] if t["reason"] in ("stop", "trail")}  # noqa: E731
                A, B = st(a), st(b); p(f"  stop scattati: BTC {len(A)}, ETH {len(B)}; nello stesso giorno: {sorted(set(A) & set(B))}; entro 3 giorni: " + str([(x, y) for x in A for y in B if 0 < abs((pd.Timestamp(x) - pd.Timestamp(y)).days) <= 3]))
                en = [(x["signal"], y["signal"]) for x in tutte(a) for y in tutte(b) if x["side"] == y["side"] and abs((pd.Timestamp(x["signal"]) - pd.Timestamp(y["signal"])).days) <= 14]; p(f"  ingressi nello stesso verso a meno di 15 giorni l'uno dall'altro: {len(en)} su {len(tutte(a))} di BTC → {en}")
            rr = []
            for per, s, e in (("2021 → oggi", "2021-01-01", None), ("2021–23", "2021-01-01", "2023-12-31"), ("2024 → oggi", "2024-01-01", None)):
                x, y = a["equity"][s:e], b["equity"][s:e]
                for n, v in (("solo BTC (60.000)", x / x.iloc[0]), ("solo ETH (60.000)", y / y.iloc[0]), ("metà e metà", x / x.iloc[0] + y / y.iloc[0])):
                    u = num(v); rr.append({"periodo": per, "conto": n, "60.000 $ diventano": f"{6*u['fin']:,.0f}", "CAGR %": round(u["cagr"], 1), "calo %": round(u["dd"], 1), "calo in $ su 60.000": f"{-600*u['dd']:,.0f}", "CAGR/calo": round(u["mar"], 2)})
            p(pd.DataFrame(rr).to_string(index=False))


def b8(F):
    p("\n## B8. PARTENZA NEL 2027 (60.000 $ = 30.000 + 30.000, si entra solo sui segnali NUOVI del tool, cioè quando W3.2 apre un'operazione dopo l'avvio)")
    for tit, c in (("storia piena", {}), ("senza uscite per distribuzione", SENZA_DIST)):
        with cambia(**c):
            a, b = G(*F["BTC21"]), G(*F["ETH21"]); i = a["equity"].index; n = len(i); sa, sb = stato(a, i).to_numpy(), stato(b, i).to_numpy()
            def prep(r):   # primo ingresso (posizione nell'indice) successivo a ogni giorno d'avvio, ed equity
                en = np.array([i.searchsorted(pd.Timestamp(t["entry"])) for t in tutte(r)]); return en, r["equity"].to_numpy()
            pr = [prep(a), prep(b)]; ini = n
            def conto(d, h):
                v = np.zeros(h + 1)
                for en, e in pr:
                    j = en[en > d]; u = np.ones(h + 1)
                    if len(j) and j[0] <= d + h: u[j[0] - d:] = e[j[0]: d + h + 1] / e[j[0] - 1]
                    v += 30000 * u
                return v
            rr = []; ris = {}
            for nome, h in (("6 mesi", 182), ("12 mesi", 365)):
                V = [conto(d, h) for d in range(0, n - h)]; x = np.array([v[-1] for v in V]) - 60000; w = np.array([(v / np.maximum.accumulate(v) - 1).min() for v in V]); mi = np.array([v.min() for v in V]) - 60000; ris[h] = x
                rr.append({"orizzonte": nome, "avvii": len(x), "finestre indipendenti": round(n / h, 1), "in perdita %": round(100*(x < 0).mean(), 1), "fermi (0 operazioni) %": round(100*(x == 0).mean(), 1), "peggiore $": f"{x.min():,.0f} ({i[int(x.argmin())].date()})", "10° perc.": f"{np.quantile(x, .1):,.0f}", "mediana": f"{np.median(x):,.0f}", "90° perc.": f"{np.quantile(x, .9):,.0f}",
                           "migliore $": f"{x.max():,.0f}", "sotto 60.000 a un certo punto, mediana $": f"{np.median(mi):,.0f}", "minimo assoluto $": f"{mi.min():,.0f}", "calo peggiore %": round(100*w.min(), 1)})
            p(f"\n{tit}\n" + pd.DataFrame(rr).T.rename(columns={0: "A", 1: "B"}).to_string(header=False))
            for per, s, e in (("avvii 2021–23", "2021-01-01", "2023-12-31"), ("avvii 2024–26", "2024-01-01", "2026-12-31")):
                k = np.flatnonzero((i[:n-365] >= s) & (i[:n-365] <= e)); x = ris[365][k]; p(f"  12 mesi, {per}: {len(k)} avvii, in perdita {100*(x < 0).mean():.0f}%, mediana {np.median(x):,.0f} $, peggiore {x.min():,.0f} $")
            att = []
            for d in range(n):
                j = [en[en > d] for en, _ in pr]; att.append([q[0] - d if len(q) else np.nan for q in j])
            att = np.array(att, float); t2 = np.nanmin(np.where(np.isnan(att), np.inf, att), axis=1); t2[np.isinf(t2)] = np.nan
            p(f"  attesa prima del primo ingresso, giorni (mediana / 90° percentile / massimo; avvii con ingresso già avvenuto nei dati): BTC {np.nanmedian(att[:,0]):.0f} / {np.nanquantile(att[:,0], .9):.0f} / {np.nanmax(att[:,0]):.0f} · ETH {np.nanmedian(att[:,1]):.0f} / {np.nanquantile(att[:,1], .9):.0f} / {np.nanmax(att[:,1]):.0f} · il primo dei due {np.nanmedian(t2):.0f} / {np.nanquantile(t2, .9):.0f} / {np.nanmax(t2):.0f}")
            m = (sa != 0) & (sb != 0) & ~np.isnan(t2); p(f"  come oggi (W3.2 già dentro su entrambi): attesa mediana del primo ingresso {np.median(t2[m]):.0f} giorni, 90° percentile {np.quantile(t2[m], .9):.0f} ({int(m.sum())} giorni d'avvio)")
            m0 = m[:n-365]; x = ris[365][m0]; p(f"  come oggi, a 12 mesi: {int(m0.sum())} avvii, in perdita {100*(x < 0).mean():.0f}%, mediana {np.median(x):,.0f} $, peggiore {x.min():,.0f} $")
            m1 = ((sa == -1) & (sb == -1))[:n-365]; x = ris[365][m1]; bl = int((np.diff(np.r_[0, m1.astype(int)]) == 1).sum()); p(f"  come oggi con entrambi SHORT: {int(m1.sum())} avvii in {bl} episodi, in perdita {100*(x < 0).mean():.0f}%, mediana {np.median(x):,.0f} $")
    p("\nAGGIUNTA FUORI PIANO (stessa domanda, settimana che si chiude in un altro giorno: la domenica è il giorno più fortunato, lezioni 94 e 134). Avvii di ogni giorno, 12 mesi, solo segnali nuovi, 60.000 $")
    rr = []
    for tit, c in (("storia piena", {}), ("senza distribuzione", SENZA_DIST)):
        with cambia(**c):
            for dow, nm in enumerate(("lun", "mar", "mer", "gio", "ven", "sab", "dom")):
                u = []
                for k in ("BTC21", "ETH21"):
                    f = F[k][0].copy(); sh = pd.Timedelta(days=6 - dow); f.index = f.index + sh; r = G(f, str((pd.Timestamp("2021-01-01") + sh).date())); e = r["equity"]; en = np.array([e.index.searchsorted(pd.Timestamp(t["entry"])) for t in tutte(r)]); u.append((en, e.to_numpy()))
                n = min(len(u[0][1]), len(u[1][1])); x, mi = [], []
                for d in range(n - 365):
                    v = np.zeros(366)
                    for en, e in u:
                        j = en[en > d]; y = np.ones(366)
                        if len(j) and j[0] <= d + 365: y[j[0] - d:] = e[j[0]: d + 366] / e[j[0] - 1]
                        v += 30000 * y
                    x.append(v[-1] - 60000); mi.append(v.min() - 60000)
                x = np.array(x); rr.append({"storia": tit, "chiusura": nm, "in perdita %": round(100*(x < 0).mean()), "peggiore $": f"{x.min():,.0f}", "10° perc.": f"{np.quantile(x, .1):,.0f}", "mediana $": f"{np.median(x):,.0f}", "minimo toccato $": f"{min(mi):,.0f}"})
    d = pd.DataFrame(rr); p(d.to_string(index=False)); p("  media dei 7 giorni, quota di avvii in perdita: " + " · ".join(f"{a} {z:.0f}%" for a, z in d.groupby("storia")["in perdita %"].mean().items()))
    p("\nALTRA LETTURA: si parte senza posizione e si entra alla prima domenica con le condizioni vere, anche a operazione del modello già iniziata (un avvio a settimana)")
    rr = []
    for tit, c in (("storia piena", {}), ("senza distribuzione", SENZA_DIST)):
        with cambia(**c):
            i = F["BTC21"][0].index; lun = [d for d in i[i >= "2021-01-01"] if d.dayofweek == 0]; E = {}
            for k in ("BTC21", "ETH21"):
                f = F[k][0]; w = W.weekly_bars(f)
                for d in lun: E[k, d] = G(f[f.index <= d + 366*DAY], str(d.date()), w=w)["equity"]
            for nome, h in (("6 mesi", 182), ("12 mesi", 365)):
                x = np.array([30000*(E["BTC21", d].iloc[h] + E["ETH21", d].iloc[h]) - 60000 for d in lun if len(E["BTC21", d]) > h and len(E["ETH21", d]) > h]); rr.append({"storia": tit, "orizzonte": nome, "avvii": len(x), "in perdita %": round(100*(x < 0).mean(), 1), "peggiore $": f"{x.min():,.0f}", "10° perc.": f"{np.quantile(x, .1):,.0f}", "mediana $": f"{np.median(x):,.0f}"})
    p(pd.DataFrame(rr).to_string(index=False))
    for a, k in (("BTC", "BTC21"), ("ETH", "ETH21")):
        r = G(*F[k]); w = r["weekly"].iloc[-1]; p(f"  {a}, ultima domenica {r['weekly'].index[-1].date()}: condizioni d'ingresso short {'VERE' if w['short'] else 'non vere'}, long {'VERE' if w['long'] else 'non vere'} (flusso {w['flow']:+.2f}) → ripartendo da zero oggi {'si entrerebbe' if w['short'] or w['long'] else 'non si entrerebbe'}")


def main():
    F = frames(); b6(F); b7(F); b8(F)
if __name__ == "__main__": main()
