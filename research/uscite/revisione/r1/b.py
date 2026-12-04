import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
from com import *
nome, n = sys.argv[1], int(sys.argv[2])
patch()
V = varianti(); reg = V[nome]
rec = []
_ins = R._insieme
def cd(rb, re_):
    m = _ins(rb, re_, "", "OOS"); rec.append((m["fin"], m["dd"], m["cd"])); return m["cd"]
R._cd_insieme_oos = cd
p = R.placebo(reg, n=n)
a = np.array(rec[1:-1])   # 0 = variante, ultimo = W3.2
w = R.insieme("OOS", R.W32); f0 = R.insieme("OOS", R.F0())
print(f"{nome:8s} n {n} var cd {p['t_variante']:.3f} W3.2 cd {w['cd']:.3f} fin {w['fin']} dd {w['dd']} | F0 cd {f0['cd']:.3f} fin {f0['fin']} dd {f0['dd']} | placebo cd med {np.median(a[:,2]):.3f} q10 {np.quantile(a[:,2],.1):.3f} q90 {np.quantile(a[:,2],.9):.3f} p {p['p']:.3f} | "
      f"placebo fin med {np.median(a[:,0]):.0f} ({np.median(a[:,0])/w['fin']:.3f} W3.2) dd med {np.median(a[:,1]):.1f} | quota placebo cd>W3.2 {np.mean(a[:,2]>w['cd']):.2f} cd>F0 {np.mean(a[:,2]>f0['cd']):.2f} fin>W3.2 {np.mean(a[:,0]>w['fin']):.2f} ddmigliore>=3 {np.mean(a[:,1]>=w['dd']+3):.2f}", flush=True)
