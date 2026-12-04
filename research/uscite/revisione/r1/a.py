import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from com import *
V = varianti()
print("== FETTA 2023-> della corsa continua (insieme 20k; BTC; ETH)")
mw, pw = ins_fetta(R.W32); mf, pf = ins_fetta(R.F0())
print("W3.2", mw, [(x["fin"], x["dd"], x["cd"]) for x in pw])
for r in (0.225, 0.20, 0.175, 0.15):
    m, _ = ins_fetta(R.W32, r_rischio=r); print("  W3.2 R", r, m["fin"], m["dd"], m["cd"])
for k, v in V.items():
    m, p = ins_fetta(v)
    print(f"{k:8s} fin {m['fin']:6d} rapp {m['fin']/mw['fin']:.3f} (vs F0 {m['fin']/mf['fin']:.3f}) dd {m['dd']:6.1f} (d {m['dd']-mw['dd']:+.1f}) cd {m['cd']:.3f} | BTC rapp {p[0]['fin']/pw[0]['fin']:.3f} dd {p[0]['dd']-pw[0]['dd']:+.1f} | ETH rapp {p[1]['fin']/pw[1]['fin']:.3f} dd {p[1]['dd']-pw[1]['dd']:+.1f}")
def giud(tag):
    out = {}
    for k, v in V.items():
        rows = R.tabella(v, k)
        g = R.giudica(rows)
        x = {(r["asset"], r["periodo"]): r for r in rows}
        o = x[("BTC+ETH", "OOS")]
        out[k] = (g, o)
        print(f"{tag} {k:8s} " + " ".join(f"{c}:{'S' if g[c] else ('-' if g[c] is None else 'N')}" for c in "abcdgh") +
              f" | OOS ins fin {o['fin']} rapp {o['rapporto']} ddgain {o['ddgain']} restgain {o['restgain']} cd {o['cd']} w32fin {o['w32_fin']} w32dd {o['w32_dd']} | BTC {x[('BTC','OOS')]['rapporto']} {x[('BTC','OOS')]['ddgain']} ETH {x[('ETH','OOS')]['rapporto']} {x[('ETH','OOS')]['ddgain']} ridotto {o['ridotto_fin']}")
    return out
print("== PREREG (OOS da flat 01/01/2023)"); giud("orig")
patch(); print("== OOS da flat 17/01/2023 (W3.2 flat nella storia continua)"); print("W32", R.insieme("OOS", R.W32)); giud("17/1")
