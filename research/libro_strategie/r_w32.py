"""W3.2, opzioni, TRX, conto unico, altcoin S1–S4."""
from comune import *
sys.path[:0] = [str(RIC / "w32_unita")]
import importlib.util
import wu as U
from radar import scanner as S, weekly as W
from radar.data import load_all, load_asset
from radar.features import build_features
from datetime import date
F = "2026-12-21"; fb, fe = (x[x["close"].notna()][:F] for x in (build_features(load_all()), build_features(load_asset("ETH"))))
rb, re_ = W.simulate(fb), W.simulate(fe); E1 = {"BTC": rb["equity"].dropna() / 1e4, "ETH": re_["equity"].dropna() / 1e4}; ix = E1["BTC"].index; E1["ETH"] = E1["ETH"].reindex(ix); FF = {"BTC": fb, "ETH": fe}


def ops_w32(a, r, eq, quota, close):
    """Guadagno = variazione del conto della moneta fra il giorno prima dell'ingresso e l'uscita."""
    out = []; e = eq * quota
    for t in r["trades"] + ([r["open"]] if r["open"] else []):
        i = e.index.get_loc(T(t["entry"])); p0 = float(e.iloc[i - 1]) if i else quota; ap = not t.get("exit"); z = e.index[-1] if ap else T(t["exit"])
        out.append(op(a, t["side"], t["entry"], None if ap else z, t["entry_px"], float(close[z]) if ap else t["exit_px"], t["expo"] * p0 * K0, (float(e[z]) - p0) * K0, MOT.get(None if ap else t["reason"], t.get("reason"))))
    return out


q = ops_w32("BTC", rb, E1["BTC"], .5, fb.close) + ops_w32("ETH", re_, E1["ETH"], .5, fe.close)
RW = "Una decisione a settimana, la domenica. Compra quando il prezzo è sopra la media a 40 settimane, la tendenza sale e il flusso è positivo; vende allo scoperto nel caso opposto. Esce se rompe la media a 21 settimane, se scatta lo stop a 2,5 ATR che segue il prezzo o se il mercato è surriscaldato. Metà conto su BTC, metà su ETH."
salva("w32", "W3.2 (in uso sul sito)", "W3.2", RW, (E1["BTC"] + E1["ETH"]) / 2 * K0, q, 72236)
for a, r in (("BTC", rb), ("ETH", re_)): salva(f"w32_{a.lower()}", f"W3.2 solo {a}", "W3.2", f"La stessa W3.2 con tutto il conto su {a}.", E1[a] * K0, ops_w32(a, r, E1[a], 1., FF[a].close))
# opzioni: come wu.conto_opzioni, tenendo separati i pezzi
RO = "W3.2 com'è, più un'opzione BTC comprata a ogni segnale di W3.2 su BTC (call se compra, put se vende). Si spende il 5% del conto BTC: è il massimo che si può perdere su quell'opzione."
OPZ = U.operazioni_opzioni(); ing = [x["entry"] for x in rb["trades"] + ([rb["open"]] if rb["open"] else [])]; r0 = E1["BTC"] / E1["BTC"].shift(1).fillna(1) - 1


def con_opzioni(rw, quota=.05):
    b, es = U.conto_opzioni(rw, fb["close"], OPZ, quota, ing); w, fermo, prima = 1 - quota, quota, 1.0; W_ = []; val = 0.0; da = {T(g) for g in ing}
    for g in rw.index:                                                               # sola parte W3.2, con il capitale rifissato agli ingressi
        if g in da: w = (1 - quota) * prima
        v0 = w; w *= 1 + rw[g]; W_.append(w - v0); prima = float(b[g])
    return b, es, pd.Series(W_, rw.index)


bO, es, dW = con_opzioni(r0); info = {o["n"]: o for o in OPZ}


def ops_btc_opz(quota):
    out = []
    for t in rb["trades"] + ([rb["open"]] if rb["open"] else []):
        ap = not t.get("exit"); z = ix[-1] if ap else T(t["exit"]); i = ix.get_loc(T(t["entry"])); cap = (float(bO.iloc[i - 1]) if i else 1.) * .95
        out.append(op("BTC", t["side"], t["entry"], None if ap else z, t["entry_px"], float(fb.close[z]) if ap else t["exit_px"], t["expo"] * cap * quota * K0, float(dW[T(t["entry"]):z].sum()) * quota * K0, MOT.get(None if ap else t["reason"], t.get("reason"))))
    return out + ops_opz(es, quota)


def ops_opz(es, quota):
    out = []
    for x in es:
        o = info[x["n"]]; nome = f"BTC opzione {'call' if o['tipo'] == 'C' else 'put'} {o['k']:,.0f}".replace(",", ".") + f" scad. {o['scad']:%d/%m/%y}"
        out.append(op(nome, "Compra call" if o["tipo"] == "C" else "Compra put", x["entra"], x["fine"], None, None, x["premio"] * quota * K0, x["utile"] * quota * K0, "chiusa o scaduta"))
    return out


salva("w32_opzioni", "W3.2 + opzioni BTC 5%", "W3.2", RO, (bO + E1["ETH"]) / 2 * K0, ops_btc_opz(.5) + ops_w32("ETH", re_, E1["ETH"], .5, fe.close), 158644, nota="14 opzioni in tutto; due sole operazioni fanno 40.800 $ dei 55.400 $ guadagnati con le opzioni.")
so, eso = U.conto_opzioni(r0 * 0, fb["close"], OPZ, .05)
salva("solo_opzioni", "Solo opzioni BTC, 5% per volta", "W3.2", "Solo le opzioni BTC sui segnali di W3.2, senza la posizione sul prezzo. Premio pari al 5% del conto ogni volta.", so * K0, ops_opz(eso, 1.), 37792)
# TRX e conto unico
s = S.cache_moneta(S.TRX, Path(os.environ["TRXC"]), date.fromisoformat(S.TRX_SINCE), S.SEED_DIR); ft = S.feats(s["spot"], s["perp"], s["funding"], fine=date(2026, 12, 21)); rt = S.simula_con_cancello(ft, S.cancello(fb), start="2021-01-01"); X = (rt["equity"].dropna() / 1e4).reindex(ix)
RT = "W3.2 applicata a TRX, solo quando W3.2 su BTC è nello stesso verso (il «filtro BTC»)."
qt = lambda k: ops_w32("TRX", rt, X, k, ft.close)  # noqa: E731
salva("trx", "TRX con filtro BTC", "W3.2", RT, X * K0, qt(1.))
salva("w32_trx", "W3.2 + un sesto a TRX", "W3.2", "Cinque sesti a W3.2 su BTC ed ETH, un sesto a TRX con filtro BTC.", (5 / 12 * (E1["BTC"] + E1["ETH"]) + X / 6) * K0, ops_w32("BTC", rb, E1["BTC"], 5 / 12, fb.close) + ops_w32("ETH", re_, E1["ETH"], 5 / 12, fe.close) + qt(1 / 6), 74009)
import json
att = json.loads((RIC / "conto_unico/riferimento.json").read_text())["Conto unico"]["finale"]
salva("conto_unico", "Conto unico (W3.2 + opzioni + TRX)", "W3.2", "Cinque dodicesimi a BTC con le opzioni, cinque dodicesimi a ETH, un sesto a TRX. È quello pubblicato in Posizioni, sulla carta.", (5 / 12 * (bO + E1["ETH"]) + X / 6) * K0, ops_btc_opz(5 / 12) + ops_w32("ETH", re_, E1["ETH"], 5 / 12, fe.close) + qt(1 / 6), att)
