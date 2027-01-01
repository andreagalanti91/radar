"""Rottura: quanto conta entrare in ritardo dopo l'avviso (01/01/2027). Stop e obiettivo restano quelli del messaggio; chi arriva a operazione già chiusa non entra.
Solo descrittivo: serve a dire per quanto l'avviso è ancora valido, non cambia la regola. Uso: ritardo.py"""
import numpy as np, unica as U, motore as M
M.estendi(); z = M.h.Mon("BTC"); F = U.sola(z, U.segnali(z, M.eventi(z)), 1); i, d, r, fine = F[:, 0].astype(int), F[:, 1], F[:, 7], F[:, 8].astype(int); y = z.anno[i]; Q = .005 / .0264
print(f"{'entrata':>10} {'periodo':>8}  op  utile   60.000$   calo  saltate  prezzo peggiore di")
for D in (0, 1, 2, 5, 10, 15, 30, 60):
    for nome, m in (("2018-26", y > 0), ("2025", y == 2025), ("2026", y == 2026)):
        a = m & (fine > i + D); p0, p = z.O[i[a]], z.O[i[a] + D]; x = ((1 + d[a] * r[a]) * p0 / p - 1) * d[a]; c = 60000 * np.cumprod(1 + Q * x); pk = np.maximum.accumulate(np.r_[60000, c])[1:]
        print(f"{'+%d min' % D:>10} {nome:>8} {a.sum():>4} {100 * (x > 0).mean():>4.0f}%  {c[-1]:>8.0f}  {100 * (1 - c / pk).max():>4.1f}%  {(m & ~a).sum():>4}   {100 * np.mean((p / p0 - 1) * d[a]):+.3f}%")
