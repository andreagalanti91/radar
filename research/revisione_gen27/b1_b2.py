"""B1 guadagno restituito · B2 quando conviene lo stop."""
from rg import *  # noqa: F401,F403
CAP = 30000.0


def op_tab(f, r):
    """Per operazione, in % della QUOTA: massimo guadagno e massima perdita toccata, e quanto resta."""
    idx = f.index; O, H, L, C = (f[k].to_numpy(float) for k in ("open", "high", "low", "close")); e = r["equity"]; out = []
    for t in tutte(r):
        i0, i1 = t["i0"], t["i1"]; sg = 1 if t["side"] == "long" else -1; viva = t["reason"] == "aperta"; apre = t["reason"] in ("ema", "dist")
        g = e.iloc[i0 - r["t0"]: (i1 + 1 if viva else i1) - r["t0"]] / t["eq0"] - 1      # chiusure con posizione aperta
        m = lambda x: sg * (x / t["entry_px"] - 1) * t["expo"]  # noqa: E731
        gi = np.arange(i0, i1 + 1 if viva else i1); adv = (L if sg > 0 else H)[gi]; stop = t["reason"] in ("stop", "trail")
        if stop: adv = np.r_[adv, min(O[i1], t["stop"]) if sg > 0 else max(O[i1], t["stop"])]      # giorno dell'uscita: il prezzo è passato da tutte le soglie fino allo stop
        peg = [m(x) for x in adv] + [m(O[i1]) if apre else m(t["exit_px"]) if not viva else 0.0]
        fav = [m(x) for x in (H if sg > 0 else L)[gi]] + [0.0]
        mx = max(0.0, float(g.max()) if len(g) else 0.0)
        best_mosso = (max(C[gi].max(), O[i0]) > O[i0]) if sg > 0 and len(gi) else (min(C[gi].min(), O[i0]) < O[i0]) if len(gi) else False
        out.append(dict(signal=t["signal"], lato=t["side"], uscita=t["exit"] or "aperta", motivo=t["reason"], gg=i1 - i0, expo=t["expo"], max_ch=100 * mx, max_int=100 * max(0, *fav),
                        finale=100 * t["pnl"], reso=100 * (mx - t["pnl"]), quota_resa=100 * (mx - t["pnl"]) / mx if mx > 0.005 else np.nan, mae=100 * min(0, *peg),
                        stop_dist=100 * abs(t["stop0"] / t["sig_close"] - 1), rischio=100 * t["expo"] * abs(t["stop0"] / t["entry_px"] - 1), mosso=best_mosso, adv=adv, i0=i0, i1=i1, t=t))
    return pd.DataFrame(out)


def b1(F, T):
    p("\n## B1. GUADAGNO RESTITUITO (% della quota = capitale del conto all'ingresso; massimo sulle chiusure giornaliere)")
    col = ["signal", "lato", "uscita", "motivo", "gg", "expo", "max_ch", "max_int", "finale", "reso", "quota_resa"]
    for k in ("BTC18", "ETH21"):
        d = T[k]; p(f"\n{k}\n" + d[col].round(1).assign(expo=d["expo"].round(2)).to_string(index=False))
        c = d[d["motivo"] != "aperta"]
        g = c.groupby(["lato", "motivo"])[["max_ch", "finale", "reso"]].agg(["median", "mean"]).round(1); g.insert(0, "n", c.groupby(["lato", "motivo"]).size())
        p("per lato e motivo d'uscita (chiuse; punti di quota)\n" + g.to_string())
        v = c[c["max_ch"] >= 10]
        p(f"operazioni chiuse arrivate ad almeno +10%: {len(v)} su {len(c)}; parte restituita mediana {v['quota_resa'].median():.0f}% (da {v['quota_resa'].min():.0f} a {v['quota_resa'].max():.0f}%); "
          f"finite sotto zero: {int((v['finale'] < 0).sum())}; finite sotto metà del massimo: {int((v['quota_resa'] > 50).sum())}")
    c = pd.concat([T["BTC18"], T["ETH21"]]); c = c[c["motivo"] != "aperta"]
    x = c.groupby("motivo")[["max_ch", "finale", "reso"]].mean().round(1); x.insert(0, "n", c.groupby("motivo").size()); p("\nBTC dal 2018 + ETH dal 2021, per motivo (medie)\n" + x.to_string())
    d = c[c["motivo"] == "dist"]; n = c[(c["motivo"] != "dist") & (c["max_ch"] >= 10)]
    p(f"con almeno +10% di massimo: uscite per distribuzione restituiscono in mediana {d[d.max_ch >= 10]['quota_resa'].median():.0f}% del massimo ({int((d.max_ch >= 10).sum())} op.), le altre {n['quota_resa'].median():.0f}% ({len(n)} op.)")
    p("\nOPERAZIONI APERTE (modello, al prezzo di chiusura dell'ultimo giorno; importi su 30.000 $ per conto; i prezzi di oggi non sono definitivi)")
    for a, k in (("BTC", "BTC21"), ("ETH", "ETH21")):
        v = W.evaluate(F[k][0], asset=a); u = v["uscite"]; d = T[k].iloc[-1]; t = u["trail"]
        p(f"  {a} {v['side']} dal {v['entry']} a {v['entry_px']:,.2f}; chiusura {v['date']} {v['price']:,.2f}; esposizione {v['expo']}; adesso {v['pnl_pct']:+.1f}% della quota ({v['pnl_pct']*300:+,.0f} $); massimo sulle chiusure {d['max_ch']:+.1f}% ({d['max_ch']*300:+,.0f} $)")
        p(f"     se scatta lo stop di oggi ({t['level']:,.2f}, a {100*abs(t['level']/v['price']-1):.1f}% dal prezzo): {t['pct_cap']:+.1f}% = {t['usd']:+,.0f} $ → si restituiscono {v['pnl_pct']-t['pct_cap']:.1f} punti da oggi ({(v['pnl_pct']-t['pct_cap'])*300:,.0f} $) e {d['max_ch']-t['pct_cap']:.1f} dal massimo"
          f" · se si uscisse alla media a 21 settimane ({u['ema21']['level']:,.2f}): {u['ema21']['pct_cap']:+.1f}%")
    p("  (chi parte nel 2027 NON ha queste due posizioni: il diario delle operazioni vere è vuoto)")


SOGLIE = (3, 5, 8, 10, 15, 20, 25)


def b2a(F, T):
    p("\n## B2a. MASSIMA PERDITA APERTA TOCCATA E COME È FINITA (% della quota; minimi/massimi spot del giorno; costi d'uscita esclusi)")
    p("Quota = capitale del conto dell'asset all'ingresso (30.000 $ all'avvio). Perdita sulla quota = movimento del prezzo contrario × esposizione.")
    p("rischio = perdita sulla quota se scatta lo stop iniziale (prima dei costi). mosso = almeno una chiusura migliore dell'apertura d'ingresso (il trailing si è stretto per merito del prezzo).")
    for k in ("BTC18", "ETH21"):
        d = T[k]; p(f"\n{k}\n" + d[["signal", "lato", "uscita", "motivo", "expo", "stop_dist", "rischio", "mae", "max_ch", "finale", "mosso"]].round(1).assign(expo=d["expo"].round(2)).to_string(index=False))
        c = d[d["motivo"] != "aperta"]
        p(f"stop iniziale (livello mai spostato, motivo «stop»): scattato {int((c['motivo'] == 'stop').sum())} volte su {len(c)}. Uscite per trailing: {int((c['motivo'] == 'trail').sum())}, di cui in perdita {int(((c['motivo'] == 'trail') & (c['finale'] < 0)).sum())}"
          f", di cui con il prezzo mai migliorato in chiusura {int(((c['motivo'] == 'trail') & ~c['mosso'].astype(bool)).sum())}")
        v = c[(c["motivo"] == "trail") & (c["finale"] < 0)]
        for _, x in v.iterrows():
            t = x["t"]; sg = 1 if t["side"] == "long" else -1
            p(f"   trailing in perdita: {x['signal']} {x['lato']} ingresso {t['entry_px']:,.0f}, stop iniziale {t['stop0']:,.0f}, livello scattato {t['stop']:,.0f} (più vicino all'ingresso di {100*sg*(t['stop']-t['stop0'])/t['entry_px']:.1f}% del prezzo), quota {x['finale']:+.1f}% contro {-x['rischio']:.1f}% dello stop iniziale")
    for nome, ks in (("BTC18", ["BTC18"]), ("ETH21", ["ETH21"]), ("BTC18 + ETH21", ["BTC18", "ETH21"])):
        p(f"\n{nome}: operazioni CHIUSE che hanno toccato la soglia, come sono finite, e che cosa sarebbe successo uscendo lì (operazione per operazione, senza rientri)")
        rr = []
        for s in SOGLIE:
            n = g = 0; dl = []; us = []
            for kk in ks:
                f = F[kk][0]; O = f["open"].to_numpy(float)
                for _, x in T[kk].iterrows():
                    t = x["t"]
                    if x["motivo"] == "aperta": continue
                    sg = 1 if t["side"] == "long" else -1; lv = t["entry_px"] * (1 - sg * s / 100 / t["expo"])
                    j = np.flatnonzero(x["adv"] <= lv) if sg > 0 else np.flatnonzero(x["adv"] >= lv)
                    if not len(j): continue
                    px = min(O[x["i0"] + j[0]], lv) if sg > 0 else max(O[x["i0"] + j[0]], lv); px *= 1 - W.SLIP * sg; fee = W.FEE_SPOT if sg > 0 else W.FEE_PERP
                    nuovo = sg * (px / t["entry_px"] - 1) * t["expo"] - 2 * fee * t["expo"]
                    n += 1; g += t["pnl"] > 0; dl.append(np.log1p(nuovo) - np.log1p(t["pnl"])); us.append(100 * (nuovo - t["pnl"]))
            rr.append(dict(soglia=f"-{s}%", toccata=n, finite_in_guadagno=g, pct_recuperate=round(100 * g / n) if n else None, uscire_li_punti_di_quota=round(sum(us), 1), meglio_in=int(sum(u > 0 for u in us)),
                           effetto_sul_finale_pct=round(100 * (np.exp(sum(dl)) - 1), 1)))
        p(pd.DataFrame(rr).to_string(index=False))


def b2b(F):
    p("\n## B2b. STESSA W3.2 CON STOP DIVERSI (stessi segnali e stessa dimensione; dopo lo stop si rientra alla prima domenica con le condizioni vere)")
    p("Tutta la griglia, comprese le righe scomode. Una riga migliore di W3.2 NON è una proposta.")
    V = [("W3.2 com'è", {}), ("senza stop iniziale (trailing dal primo giorno)", dict(iniziale=False)), ("solo trailing in guadagno (nessuno stop in perdita)", dict(iniziale=False, trailing="utile")),
         ("senza trailing (stop iniziale fermo)", dict(trailing="no")), ("senza nessuno dei due", dict(iniziale=False, trailing="no"))]
    V += [(f"stop fisso −{x}% + trailing", dict(iniziale=False, fisso=x / 100)) for x in (5, 8, 10, 15, 20)] + [(f"stop fisso −{x}% senza trailing", dict(iniziale=False, trailing="no", fisso=x / 100)) for x in (5, 8, 10, 15, 20)]
    for tit, c in (("storia piena", {}), ("senza uscite per distribuzione", SENZA_DIST)):
        with cambia(**c):
            for k, (f, s) in F.items():
                rr = []; w = W.weekly_bars(f[f["close"].notna()])
                for n, o in V:
                    r = G(f, s, w=w, **o); y = num(r["equity"]); t = r["trades"]; pn = [x["pnl"] for x in t]
                    rr.append({"regola": n, "finale $": round(y["fin"]), "CAGR %": round(y["cagr"], 1), "calo %": round(y["dd"], 1), "CAGR/calo": round(y["mar"], 2), "chiuse": len(t), "in guad. %": round(100 * np.mean([x > 0 for x in pn])),
                               "peggiore %": round(100 * min(pn), 1), "stop scattati": sum(x["reason"] in ("stop", "trail", "fisso") for x in t), "di cui iniz./fisso": sum(x["reason"] in ("stop", "fisso") for x in t)})
                p(f"\n{k} · {tit} (10.000 $)\n" + pd.DataFrame(rr).to_string(index=False))


def main():
    F = frames(); T = {k: op_tab(f, G(f, s)) for k, (f, s) in F.items()}
    b1(F, T); b2a(F, T); b2b(F)
if __name__ == "__main__": main()
