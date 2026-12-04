import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from com import *
from dataclasses import replace
a, per, n, sl = sys.argv[1], sys.argv[2], int(sys.argv[3]), (None if sys.argv[4] == "no" else 0.2)
rng = np.random.default_rng(7)
cx = R.contesto(a, per); reg = R.F4("FLOW", sl=sl)
w = R.metriche_eq(R.simula(cx, R.W32)["equity"]); b = R.simula(cx, replace(reg, dati=None)); f0 = R.metriche_eq(b["equity"])
C = cx["C"]; lista = []
for t in R._tutte(b):
    sg = 1 if t["side"] == "long" else -1; best = cx["O"][t["i_entry"]]; gg = []
    for i in range(t["i_entry"], t["i_exit"]):
        best = max(best, C[i]) if sg > 0 else min(best, C[i])
        if (best / t["px0"] - 1) * sg >= 0.15: gg.append(i)
    if gg: lista.append(gg)
vera = R.metriche_eq(R.simula(cx, reg)["equity"])
out = []
for frac in (0.5, 1.0):
    k = max(1, int(round(len(lista) * frac))); res = []
    for _ in range(n):
        s = np.zeros(len(cx["idx"]), bool)
        for j in rng.choice(len(lista), size=k, replace=False): s[int(rng.choice(lista[j]))] = True
        m = R.metriche_eq(R.simula(cx, reg, sig=(s, s))["equity"]); res.append((m["fin"], m["dd"], m["cd"]))
    r = np.array(res)
    print(f"{a} {per} F0={'si' if sl else 'no'} W3.2 fin {w['fin']} dd {w['dd']} cd {w['cd']} | rif(F0) fin {f0['fin']} | FLOW vera fin {vera['fin']} dd {vera['dd']} | operazioni utili {len(lista)} k {k}: placebo fin med {np.median(r[:,0]):.0f} = {np.median(r[:,0])/w['fin']:.3f} W3.2 (q10 {np.quantile(r[:,0],.1)/w['fin']:.2f} q90 {np.quantile(r[:,0],.9)/w['fin']:.2f}) quota fin>W3.2 {np.mean(r[:,0]>w['fin']):.2f} dd med {np.median(r[:,1]):.1f} cd med {np.median(r[:,2]):.3f} quota cd>W3.2 {np.mean(r[:,2]>w['cd']):.2f}", flush=True)
