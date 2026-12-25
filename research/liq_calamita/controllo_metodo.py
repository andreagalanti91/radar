"""Controllo del metodo di studio.py (dopo i risultati, dichiarato): livelli finti → effetto zero; attrazione inserita → trovata.

Uso: python research/liq_calamita/controllo_metodo.py CARTELLA"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import studio as s  # noqa: E402


def prova(a):
    asset, M = a
    rng = np.random.default_rng(5)
    M = sorted(M); h = pd.read_pickle(s.S / f"{asset}.pkl").dropna(); i0 = np.array([m[0] for m in M]); px = np.array([m[1] for m in M]); t = h.index[i0]
    lr = np.log(h["close"]).diff(); v24, v7 = (lr.rolling(k).std().to_numpy()[i0 - 1] for k in (24, 168))
    F = np.column_stack([np.log(v24), np.log(v7), lr.rolling(24).sum().to_numpy()[i0 - 1] / (v7 * np.sqrt(24))]); F = (F - F.mean(0)) / F.std(0)
    j = i0[:, None] + np.arange(24); X = (h["high"].to_numpy()[j].max(1) / px - 1, 1 - h["low"].to_numpy()[j].min(1) / px)
    j4 = j[:, :4]; X4 = (h["high"].to_numpy()[j4].max(1) / px - 1, 1 - h["low"].to_numpy()[j4].min(1) / px)
    big = [[max(c, key=lambda q: q[1])[0] if c else None for c in (m[2], m[3])] for m in M]
    week = t.to_period("W").astype(str).to_numpy(); R = {k: [] for k in ("vero", "finto", "inserita")}; W = {k: [] for k in R}
    for a in range(len(M)):
        d = ((F - F[a]) ** 2).sum(1); d[max(0, a - s.GAP):a + s.GAP + 1] = np.inf; nn = np.argpartition(d, s.K)[:s.K]
        b = big[rng.choice(nn)]
        for side in (0, 1):
            for nome, q in (("vero", big[a][side]), ("finto", b[side]), ("inserita", big[a][side])):
                if q is None or not 0.005 <= q <= 0.08:
                    continue
                e = [float(Y[side][a] >= q) for Y in (X4, X)]; c = [(Y[side][nn] >= q).mean() for Y in (X4, X)]
                if nome == "inserita" and rng.random() < 0.05:      # 5 mappe su 100: il prezzo va a toccare il livello
                    e = [1.0, 1.0]
                R[nome].append([e[0] - c[0], e[1] - c[1]]); W[nome].append(week[a])
    out = [asset]
    for k in R:
        r = np.array(R[k])
        out.append(f"  {k:9s}" + "  ".join("%s ore %+.2f pt [%+.2f; %+.2f]" % (H, *(100 * np.array(s.boot(r[:, i], np.array(W[k]), rng, 1000)))) for i, H in enumerate((4, 24))))
    return "\n".join(out)


if __name__ == "__main__":
    with ProcessPoolExecutor(4) as ex:
        maps = [(a, sum(ex.map(s._maps, [(a, p, 4) for p in range(4)]), [])) for a in ("BTCUSDT", "ETHUSDT")]
        txt = "\n".join(ex.map(prova, maps)) + "\n"
    print(txt); Path(__file__).with_name("controllo_metodo.txt").write_text(txt)
