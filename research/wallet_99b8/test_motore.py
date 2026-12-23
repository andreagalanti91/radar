import numpy as np, pandas as pd, motore as M


def _d(r):
    return pd.DataFrame(r, columns=["open", "high", "low", "close"], index=pd.date_range("2024-01-01", periods=len(r), freq="h"))


def _una(r, **k):
    d = _d(r); return M.una(*(d[x].to_numpy(float) for x in ("open", "high", "low", "close")), 0, **k)


def test_utile_un_acquisto():
    u, r, n, m, _ = _una([(100, 100.5, 99, 100), (100, 102, 100, 101)])
    assert (u, n, m) == (1, 1, "utile") and abs(r - (.25 * .01 - .25 * M.FUND - .5 * M.FEE)) < 1e-12


def test_aggiunta_prima_uscita_dopo():
    u, r, n, m, _ = _una([(100, 100, 99, 99), (99, 103, 97, 99), (99, 101, 99, 100)])
    assert (u, n, m) == (2, 2, "utile")


def test_stop_dieci_per_cento_dal_medio():
    u, r, n, m, _ = _una([(100, 100, 100, 100), (100, 100, 70, 70)]); assert (n, m) == (4, "stop") and abs(r + .10 + 2 * M.FEE + .25 * M.FUND) < 1e-9


def test_senza_stop_resta_aperta():
    assert _una([(100, 100, 100, 100), (100, 100, 70, 70)], sl=None)[3] == "aperta"


def test_curva_torna_con_le_operazioni():
    g = np.random.default_rng(1); c = 100 * np.exp(np.cumsum(g.normal(0, .01, 3000))); o = np.r_[100, c[:-1]]; d = _d(np.c_[o, np.maximum(o, c) * 1.004, np.minimum(o, c) * .996, c])
    T = M.opera(d, M.segnale(d)); v, e = M.curva(d, T); assert len(T) > 20 and abs(v.sum() - T.r.sum()) < 1e-9 and e.max() <= 1


def test_segnale_non_guarda_avanti():
    g = np.random.default_rng(2); c = 100 * np.exp(np.cumsum(g.normal(0, .01, 400))); d = _d(np.c_[c, c, c, c]); s = M.segnale(d); f = d.copy(); f.iloc[300:] *= 3; assert (M.segnale(f)[:301] == s[:301]).all()


def test_misura_parte_dal_primo_valore():
    x = pd.Series(np.linspace(5, 10, 366), pd.date_range("2024-01-01", periods=366)); assert abs(M.misura(x)[0] - 100) < 1


def test_conto_dimensiona_all_ingresso():
    ix = pd.date_range("2024-01-01", periods=3, freq="h"); v = pd.Series([0, -.1, -.1], ix); e = pd.Series([1., 1, 1], ix)
    assert abs(M.conto([(v, e)], 4).iloc[-1] - .2) < 1e-12                      # 1 − 4×0,20, non (1−0,4)²


def test_come_lui_si_azzera():
    r = [(100, 100, 100, 100)] * 25 + [(100, 100, 95, 95), (95, 95, 95, 95), (95, 95, 60, 60)]; d = _d(r); f, q = M.come_lui({"A": d, "B": d}, d.index[0], 4); assert f == d.index[27] and q == 0
    f, q = M.come_lui({"A": d, "B": d}, d.index[0], 1); assert f is None and .6 < q < .8
