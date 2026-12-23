"""Opzioni BTC vendute a rischio fisso (B1–B4)."""
from comune import *
import json
os.chdir(RIC / "tre_nuove"); sys.path[:0] = [str(RIC / "tre_nuove"), str(RIC / "opzioni_studio")]
import tn as N, run as R
from multiprocessing import Pool


def uno(a):
    import op_engine as eng, superficie as sup
    g, S = a; k = pd.read_csv(RIC / "opzioni_studio/cache/btc_0800.csv", index_col=0, parse_dates=True); s = {t: N.spread_lunedi(g, S, t, sup, eng, .2, .1) for t in "PC"}; r = {}
    for c in ("P", "C", "PC"):
        if all(s[t] for t in c):
            x = N.percorso([s[t] for t in c], k.open_1200, k.open_0800, sup)
            if x: r[c] = dict(x, det=" e ".join(f"{'put' if t == 'P' else 'call'} {s[t]['k1']:.0f}/{s[t]['k2']:.0f}" for t in c), S0=S, S1=float(k.open_0800[x["sc"]]))
    sc = sup.scadenza_vicina(g, 30); return g, r, sup.iv(g, sc, S, "C", F=S)[0] if sc else float("nan")


def main():
    k = pd.read_csv(RIC / "opzioni_studio/cache/btc_0800.csv", index_col=0, parse_dates=True); FI = "2026-11-23"; lun = [g for g in pd.date_range("2020-09-01", FI, freq="W-MON") if g in k.index]
    with Pool(4) as po: Z = po.map(uno, [(g, float(k.open_1200[g])) for g in lun], chunksize=20)
    TT = {g: r for g, r, _ in Z}; iv = pd.Series({g: v for g, _, v in Z}).sort_index(); alta = iv > iv.rolling(13, min_periods=8).mean(); b = R.RR["BTC"]; lato = R.U.verso(b["trades"] + ([b["open"]] if b["open"] else []), R.EQ["BTC"].index); ix = pd.date_range(R.DA, FI)
    ES = json.loads((RIC / "tre_nuove/esiti_B.json").read_text()); D = dict(B1=("Opzioni vendute, sempre (condor)", "Ogni mese vende una put e una call BTC lontane dal prezzo, con la perdita massima fissata al 10% del conto."), B2=("Opzioni vendute dal lato di W3.2", "Vende put se W3.2 è long, call se è short; perdita massima 10% del conto."), B3=("Condor solo con volatilità alta", "Come il condor, solo quando la volatilità è sopra la media di 90 giorni."), B4=("Opzioni dal lato di W3.2, volatilità alta", "Dal lato di W3.2, solo quando la volatilità è sopra la media di 90 giorni."))
    for n, (nome, testo) in D.items():
        o = []
        for g in lun:
            if g < T(R.DA) or (n in ("B3", "B4") and not alta[g]): continue
            v = lato.get(g, 0); t = "PC" if n in ("B1", "B3") else "P" if v > 0 else "C" if v < 0 else None
            if t and TT[g].get(t): o.append(TT[g][t])
        e, z = N.conto_opz(o, ix); base, lib, out = 1., ix[0], []
        for x in o:
            if x["g"] < lib or x["sc"] > ix[-1]: continue
            u = base * .1 * x["esito"]; out.append(op("BTC " + x["det"], "Vende opzioni", x["g"], x["sc"], x["S0"], x["S1"], base * .1 * K0, u * K0, "scadenza")); base += u; lib = x["sc"] + N.G
        salva("opz_" + n, nome, "Oro, opzioni vendute, sblocchi", testo, e * K0, out, ES[n]["sola"]["finale"], 40, nota="Importo = perdita massima possibile. Prezzo entrata e uscita: BTC.")


if __name__ == "__main__": main()
