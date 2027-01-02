"""revisione_gen27 · quanto capitale assegnare a W3.2 e dove fermarsi, con 60.000 $ (descrittivo, 02/01/2027).
Serie: BTC + ETH dal 2021 al 24/11/2026, media dei 7 giorni di chiusura, con il taglio «prudente» della revisione (esame_w32/controllo/q4b.py:
0,19 e 0,13 di Sharpe). Scenario «rotta»: stessa serie con rendimento medio zero (W3.2 non vale più nulla, ma oscilla come prima).
Blocchi di 91 giorni, 10.000 estrazioni. Quota assegnata f: il resto resta in contanti, senza riequilibrio. Cali sulle chiusure.
Uso: dalla cartella con base.py/boot.py/q4.py e i .pkl della revisione nel percorso (RE=...)."""
import contextlib, io, os, sys, warnings
warnings.filterwarnings("ignore"); sys.dont_write_bytecode = True
os.chdir(os.environ["RE"]); sys.path.insert(0, os.environ["RE"])
with contextlib.redirect_stdout(io.StringIO()):
    from q4 import *                                     # noqa: F401,F403
pr = [t7(k, t) for k, t in zip(s, (.19, .13))]
ro = [x - x.mean() for x in pr]
def strade(ser, a, B=10000):
    H = round(a * Y); rng = np.random.default_rng(20270102); out = []
    for z in range(0, B, 2000):
        p = idx(len(ser[0]), H, 2000, 91, rng); out.append((sum(np.cumprod(1 + x[p], 1) for x in ser) / len(ser)).astype("f4"))
    return np.concatenate(out)
for nome, ser in (("PRUDENTE", pr), ("ROTTA (media zero)", ro)):
    for a in (1, 3):
        G = strade(ser, a); G = np.c_[np.ones(len(G), "f4"), G]
        print(f"\n## {nome} · {a} ann{'o' if a == 1 else 'i'} · conto 60.000 $")
        print("quota  assegnati | fine anno p10/p50/p90 $ | P(perdita) | calo mediano $ / 1 su 10 $ / 1 su 20 $ | P(calo del conto >10/15/20/25/30%)")
        for f in (.4, .6, .8, 1.):
            K = 1 - f + f * G; pk = np.maximum.accumulate(K, 1); dd = (K / pk - 1).min(1); dol = ((K - pk).min(1)) * 60
            q = np.percentile(K[:, -1], [10, 50, 90]) * 60
            print(f"{f:4.0%} {60*f:6.0f}k | {q[0]:5.1f} {q[1]:5.1f} {q[2]:5.1f} | {(K[:,-1]<1).mean():.2f} | {np.percentile(dol,50):6.1f} {np.percentile(dol,10):6.1f} {np.percentile(dol,5):6.1f} |",
                  [round(float((dd < -x).mean()), 2) for x in (.10, .15, .20, .25, .30)])
        pk = np.maximum.accumulate(G, 1); D = G / pk - 1
        print("arresto definitivo sul capitale assegnato (100%): soglia | P(scatta) | finale p10/p50 in k$ con arresto | senza")
        for x in (.15, .20, .25, .30, .35, .40):
            hit = D < -x; h = hit.any(1); i = hit.argmax(1); F = np.where(h, G[np.arange(len(G)), i], G[:, -1]) * 60
            print(f"  -{x:.0%} | {h.mean():.2f} | {np.percentile(F,10):5.1f} {np.percentile(F,50):5.1f} | {np.percentile(G[:,-1],10)*60:5.1f} {np.percentile(G[:,-1],50)*60:5.1f} | fermati che poi sarebbero risaliti sopra il punto d'arresto: {np.mean(G[h,-1]>G[np.arange(len(G)),i][h]):.2f}")
