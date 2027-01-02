"""Sezione 0: i due motori di rg.py contro radar.weekly.simulate. Se uno scarto supera la tolleranza lo script si ferma."""
from rg import *  # noqa: F401,F403

def main():
    F = frames(); p("## 0. RIPRODUZIONE"); p("Dati fino al", F["BTC21"][0].index[-1].date())
    for k, (f, s) in F.items():
        a, b = W.simulate(f, s), G(f, s); x = (a["equity"] / 10000 - b["equity"]).abs().max(); y = num(a["equity"])
        assert x < 1e-9 and [t["entry"] for t in tutte(a)] == [t["entry"] for t in tutte(b)], x
        p(f"  {k}: radar.weekly {y['fin']:,.0f} $ calo {y['dd']:.1f}% · motore giornaliero G: scarto massimo dell'equity {10000*x:.1e} $ su 10.000, stesse operazioni")
    for k, a in (("BTC21", "BTC"), ("ETH21", "ETH")):
        f, s = F[k]; h = orarie(a); r = HH(f, h, s); z = W.simulate(f[f.index <= h.index[-1]], s)["equity"] / 10000
        d = (r["equity"] / z - 1).abs().max()
        p(f"  {k} fino al {r['equity'].index[-1].date()}: motore orario HH senza ritardi {10000*r['equity'].iloc[-1]:,.0f} $ contro {10000*z.iloc[-1]:,.0f} $, scarto massimo {100*d:.3f}% · ore mancanti nelle candele a 1 minuto: {h.attrs['buchi']}")
        assert d < .005, d
if __name__ == "__main__": main()
