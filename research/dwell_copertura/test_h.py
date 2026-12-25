import unittest, numpy as np, h, m
B = m.Min("BTC")
def rifai(e, s, P, ce, S, T, X, mo):
    """Riscrittura indipendente: due gambe con quantità e prezzi, cassa in frazione del nozionale iniziale."""
    cassa, hq, hp, n, inc = -ce, 0.0, 0.0, 0, False; pr = lambda x: P * (1 + s * x); val = lambda px: (px / P - 1) * s + hq * (hp / P - px / P) * s
    for y in range(e, min(e + 14400, B.n)):
        av, co = (B.H[y], B.L[y]) if s > 0 else (B.L[y], B.H[y]); cassa -= (1 if s > 0 else hq) * .0003 / 1440
        giu = lambda x: (co - pr(x)) * s <= 0; su = lambda x: (av - pr(x)) * s >= 0; ap = lambda x: pr(x) if y == e or (B.O[y] - pr(x)) * s >= 0 else B.O[y]
        ch = lambda px, c: (cassa + val(px) - c - hq * .0007, y)
        if giu(-S):
            if mo == 0: return ch(ap(-S), .0007)
            if hq == 0 and not inc:
                if n >= {1: 3, 2: 1, 3: 99, 4: 9}[mo]: return ch(ap(-S), .0007)
                hq = {1: 1, 2: 1, 3: .5, 4: 2}[mo]; hp = ap(-S); cassa -= hq * .0007; n += 1
            if mo == 3 and giu(-2 * S): return ch(ap(-2 * S), .0007)
            if mo == 4 and giu(-2 * S - T): return ch(pr(-2 * S - T), .0002)
            if mo == 2:
                if inc and giu(-X - .01): return ch(ap(-X - .01), .0007)
                if not inc and giu(-X):
                    cassa += (hp / P - pr(-X) / P) * s - .0002; hq = 0; inc = True
                    if giu(-X - .01): return ch(pr(-X - .01), .0007)
            continue
        if y == e: continue
        if mo == 1 and hq and su(-S / 2): cassa += (hp / P - pr(-S / 2) / P) * s - .0007; hq = 0
        if mo == 2 and inc:
            x = .001 - cassa + .0002
            if su(x): return ch(pr(x), .0002)
        elif mo in (2, 3) and hq and su(0): cassa += hq * (hp / P - 1) * s - hq * .0007; hq = 0
        if mo == 4 and hq and su(0): return ch(P, .0007)
        if hq == 0 and su(T): return ch(pr(T), .0002)
    y = min(e + 14400, B.n - 1); return ch(B.C[y], .0007)
class T(unittest.TestCase):
    def test_due_motori_uguali(self):
        for f in (0, 1):
            E = B.eventi(0, f)
            for mo in range(5):
                for S, t in ((.01, .01), (.015, "livello dopo"), (.025, .02)):
                    r = h.esiti(B, E, mo, S, t)
                    for i in range(3, len(E["e"]), 173):
                        a = rifai(int(E["e"][i]), int(E["s"][i]), E["p"][i], E["ce"], S, E["T"][i] if t == "livello dopo" else t, r[i, 6], mo); self.assertEqual(a[1], r[i, 1], (mo, S, t, i)); self.assertAlmostEqual(a[0], r[i, 0], places=8, msg=str((mo, S, t, i)))
    def test_blocco_ferma_la_perdita(self): E = B.eventi(0, 0); r = h.esiti(B, E, 1, .01, .01); q = r[:, 4] == 1; self.assertGreater(np.percentile(r[q, 0], 1), -.03)
if __name__ == "__main__": unittest.main()
