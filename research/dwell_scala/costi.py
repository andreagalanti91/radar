import ctypes, subprocess, sys, numpy as np, run, ds
D = ds.Dati("BTC"); base = (ds.Q / "ds.c").read_text()
for nm, c, f in (("0,07% per lato (prova)", .0007, .0003), ("ordini limite, 0,02% per lato", .0002, .0003), ("costi zero", 0, 0)):
    s = base.replace(".0007", repr(float(c))).replace(".0003/96", f"{f!r}/96"); p = ds.K / f"c{int(c*1e5)}.c"; p.write_text(s); so = str(p)[:-2] + ".so"; subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", so, str(p), "-lm"], check=True); ds.Z = ctypes.CDLL(so)
    R = [(v, run.riga(D, v, "2018-01-01", "2027-01-01"), run.riga(D, v, "2018-01-01", "2023-01-01")["fine"], run.riga(D, v, "2023-01-01", "2027-01-01")["fine"]) for v in ds.VAR]; print(nm, "| in utile", sum(x[1]["fine"] > 1e4 for x in R), "/216 | nei due periodi", sum(x[2] > 1e4 and x[3] > 1e4 for x in R), "| media per operazione sul prezzo %", round(np.mean([D.opera(v)[:, 3].mean() for v in ds.VAR]) * 100, 3))
    for v, a, b, c2 in sorted(R, key=lambda x: -x[1]["fine"])[:4]: print("   ", ds.nome(v), run.st(a), round(b), "/", round(c2))
