"""Prime 50 altcoin: 13 strategie e la scelta annuale. Come alt50/run.py, con i prezzi d'uscita e i dollari per operazione."""
from comune import *
import inspect
os.chdir(RIC / "alt50"); sys.path[:0] = [str(RIC / "alt50")]
import run as R
A, P, E, K = R.A, R.P, R.E, R.K; src = inspect.getsource(A.operazioni)
for a, z in (("out.append((i0, i, v, np.array(p + [p[-1]])))", "out.append((i0, i, v, np.array(p + [p[-1]]), O[i], O[i0], x, 'segnale contrario' if not (mx and i - i0 >= mx) else 'tempo scaduto'))"), ("out.append((i0, i, v, np.array(p)))", "out.append((i0, i, v, np.array(p), px, O[i0], x, 'stop 2,5 ATR'))"), ("out.append((i0, n - 1, v, np.array(p)))", "out.append((i0, n - 1, v, np.array(p), C[n - 1], O[i0], x, None))")):
    assert src.count(a) == 1, a; src = src.replace(a, z)
ns = dict(A.__dict__); exec(src, ns); OPR = ns["operazioni"]


def _una(s):
    f = R.FR[s]; off = R.CAL.get_loc(f.index[0]); at = A.atr_sett(f).to_numpy(); r = [(s, k, a + off, z + off, *x) for k, seg in A.segnali(f, R.BTC).items() for a, z, *x in OPR(f, seg, at, 0)]
    m = R.A.U.moneta(f, 6); w = A.di_w32(f); return r + [(s, "A1", a + off, z + off, v, q, float(f["close"].iloc[z]) if t["aperta"] else t["exit_px"], t["entry_px"], t["expo"], None if t["aperta"] else MOT.get(t.get("reason"), t.get("reason"))) for (a, z, v, q), t in zip(w, m[0] if m else [])]


def main():
    from multiprocessing import Pool
    pn, *_ = P.carica_ls(); b = pd.read_csv(RIC / "premi/cache/alt_1d.csv.gz", parse_dates=["data"]); b = b[(b["serie"] == "BTCUSDT") & (b["data"] >= "2020-01-01")].set_index("data"); M = E.matrici(pn); R.CAL = CAL = pn["open"].index; pf = E.L.pf14z(pn); R.BTC = b["close"].reindex(CAL).ffill(); ser = list(M["serie"]); ns_ = len(ser)
    i0 = CAL.get_loc(T(R.A0)); T_ = len(CAL)
    with np.errstate(invalid="ignore"): amm = (M["eta"] >= 120) & (M["vol"] > 0) & (M["fok"] >= 6) & np.isfinite(M["liq"])
    top = np.zeros((T_, ns_), bool)
    for i in range(i0 - 1, T_): ok = np.flatnonzero(amm[i]); top[i, ok[np.argsort(-M["liq"][i, ok], kind="stable")][:50]] = True
    R.FR = {}
    usate = set(pd.read_csv(RIC / "alt50/coppie.csv").serie)                                  # le stesse serie dello studio (dipendevano dall'elenco dello scanner di quel giorno)
    for k, s in enumerate(ser):
        if not (top[:, k].any() or s in usate): continue
        f = pd.DataFrame({x: pn[x][s] for x in ("open", "high", "low", "close")} | {"funding": pn["f"][s], "pf14z": pf[s]}); a, z = f["close"].first_valid_index(), f["close"].last_valid_index(); f = f[a:z]
        if len(f) >= 160: f[["open", "high", "low", "close"]] = f[["open", "high", "low", "close"]].ffill(); R.FR[s] = f
    with Pool(4) as po: Z = po.map(_una, list(R.FR), chunksize=8)
    _, lato, _ = R._.nucleo(6); lat = lato.reindex(CAL).fillna(0).to_numpy(); k_ = {s: j for j, s in enumerate(ser)}; tr = {a: [] for a in A.NOMI}
    for r in Z:
        for s, st, a, z, v, q, pu, pe, ex, mot in r:
            t = dict(s=s, st=st, a=a, z=z, v=v, p=q, extra=0.002 if not M["liq"][a - 1, k_[s]] >= 100e6 else 0.0, costo=.003, top=bool(top[a - 1, k_[s]]), pu=pu, pe=pe, ex=ex, mot=mot); tr[st].append(t)
            if st == "A1" and lat[a] == v: tr["A2"].append(dict(t, st="A2"))
    tutte = [t for a in A.NOMI for t in tr[a]]; per = {}; [per.setdefault((t["s"], t["st"]), []).append(t) for t in tutte]; LM = []
    for anno in range(2022, 2027):
        g0 = CAL.get_loc(T(f"{anno}-01-01")); g1 = CAL.get_loc(T(f"{anno + 1}-01-01")) if anno < 2026 else T_; pr = {ser[j] for j in np.flatnonzero(top[g0 - 1])}; s, _c = A.impara(tutte, pr, {x: M["eta"][g0 - 1, k_[x]] for x in ser}, g0); LM += [t for c in s for t in per[c] if g0 <= t["a"] < g1]
    att = pd.read_csv(RIC / "alt50/strategie.csv").set_index("strategia").finale
    D = dict(A1="W3.2 su ciascuna delle 50 altcoin più scambiate.", A2="W3.2 sulle 50 altcoin, solo nel verso di W3.2 su BTC.", A3="La domenica compra le altcoin salite negli ultimi 28 giorni e vende quelle scese.", A4="Compra il massimo a 50 giorni, vende il minimo a 50 giorni; esce sull'estremo opposto a 25 giorni.", A5="Compra se la media a 20 giorni è sopra quella a 100, vende se è sotto.", A6="MACD settimanale: compra se sopra la sua media e positivo, vende nel caso opposto.", A7="Compra sopra la banda alta di Bollinger, vende sotto quella bassa; esce alla media a 20 giorni.",
             A8="Compra con RSI sotto 30, vende con RSI sopra 70.", A9="Segue gli acquisti e le vendite a mercato sui perp.", A10="Flusso, tendenza a 50 giorni e BTC tutti nello stesso verso.", A11="Compra se il prezzo sale mentre il flusso è in vendita, e viceversa; tiene 14 giorni.", A12="Compra con funding negativo e prezzo in tendenza; vende con funding molto alto e prezzo debole.", A13="Compra le altcoin più forti di BTC, vende le più deboli.", M="Ogni anno sceglie le 10 coppie moneta-strategia andate meglio fino a quel momento (dal 2022).")
    for n in [*A.NOMI, "M"]:
        L, posti, da = (LM, 10, CAL.get_loc(T("2022-01-01"))) if n == "M" else ([t for t in tr[n] if t["top"] and t["a"] >= i0], 50, i0); ev = [[] for _ in range(T_)]; usd = [0.] * len(L); imp = [0.] * len(L)
        for j, t in enumerate(L): q = np.diff(t["p"], prepend=0.); q[0] -= t["extra"] / 2; q[-1] -= t["extra"] / 2; ev[t["a"]].append((j, q))
        e, viva, Eq = np.ones(T_), [], 1.
        for i in range(T_):
            w = Eq / posti
            for j, q in ev[i]: viva.append((q, i, w, j)); imp[j] = w * L[j]["ex"]
            for q, a, w_, j in viva: g = w_ * q[i - a]; Eq += g; usd[j] += g
            e[i] = Eq; viva = [x for x in viva if i - x[1] + 1 < len(x[0])]
        c = pd.Series(e, CAL)[CAL[da]:R.A1]; ult = CAL.get_loc(T(R.A1)); nm = lambda s: s.split("#")[0].split("_")[0].replace("USDT", "")  # noqa: E731
        o = [op(nm(t["s"]), t["v"], CAL[t["a"]], None if t["mot"] is None and t["z"] >= ult else CAL[t["z"]], t["pe"], t["pu"], imp[j] * K0, usd[j] * K0, t["mot"] or ("ancora aperta" if t["z"] >= ult else "moneta tolta dalla borsa")) for j, t in enumerate(L)]
        nome = "Prime 50 · " + ("scelta annuale delle migliori" if n == "M" else A.NOMI[n]); salva("alt_" + n, nome, "Altcoin", D[n], c * K0, o, int(att[n]), 3)


if __name__ == "__main__": main()
