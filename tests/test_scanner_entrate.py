"""Entrate dello scanner con prezzo e stop appena noti (radar/scanner.py prezzi_ingressi, richiesta dell'utente del 14/12/2026).

Problema: per un ingresso deciso alla chiusura della domenica la scheda diceva «prezzo d'ingresso nel prossimo aggiornamento
settimanale» e «stop da fissare all'ingresso», anche se l'apertura del lunedì 00:00 UTC esiste da subito. Coperti: px_in e stop
riempiti alla prima apertura disponibile con le funzioni di radar.weekly (stesso risultato del ricalcolo della settimana dopo),
righe già aperte invariate, una richiesta per moneta nuova, ripiego sulla chiusura della domenica, dati mancanti, long e short,
solo percentuali (nessun importo in $ dal 14/12/2026: «andrei solo a %»), testo Telegram del lunedì. Niente rete: serie sintetiche."""
import re
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from radar import scanner as SC
from radar import scanner_registro as SR
from radar import scanner_telegram as ST
from radar import weekly as W

UTC = timezone.utc


def serie(n=1100, end="2026-12-27", drift=1.0, seed=1, p0=10.0):
    """Come tests/test_scanner.serie: trend con poco rumore e taker buy nel verso del trend."""
    idx = pd.date_range(end=end, periods=n, freq="D")
    t = np.arange(n) / n
    rng = np.random.default_rng(seed)
    lp = np.log(p0) + drift * (0.4 * t + 1.6 * t ** 2) + rng.normal(0, 0.004, n).cumsum() * 0.2
    c = np.exp(lp)
    o = np.r_[c[0], c[:-1]] * (1 + rng.normal(0, 0.0005, n))   # apertura vicina, non uguale, alla chiusura del giorno prima
    h, lo = np.maximum(o, c) * 1.01, np.minimum(o, c) * 0.99
    vol = np.full(n, 1000.0)
    share = 0.5 + 0.08 * drift * t + rng.normal(0, 0.003, n)
    return pd.DataFrame({"open": o, "high": h, "low": lo, "close": c, "volume": vol, "tbv": vol * share}, index=idx)


def feats(df):
    return SC.feats(df, df, pd.DataFrame({"funding": 0.0001}, index=df.index))


def domenica_con_ingresso(f, lato):
    """Domenica del segnale dell'ultima operazione `lato` di radar.weekly.simulate sulla serie (come stato_moneta): lì
    stato_moneta dà un ingresso nel verso `lato`."""
    w = W.weekly_bars(f)
    ok = w[w["sma"].notna() & w["flow"].notna()]
    o = W.simulate(f, start=str((ok.index[0] + pd.Timedelta(days=1)).date()))
    ops = [t for t in o["trades"] + ([o["open"]] if o["open"] else []) if t["side"] == lato]
    for t in reversed(ops):
        d = date.fromisoformat(t["signal"])
        st = SC.stato_moneta(f, d)
        if st.get("evento") == "ingresso" and st["lato"] == lato:
            return d, st
    raise AssertionError(f"nessun ingresso {lato} nella serie sintetica")


class Rete1h:
    """Rete finta: candela di 1 ora del lunedì (spot Binance, OKX, Bitget) dalla serie giornaliera (apertura del giorno)."""

    def __init__(self, df, fail=False, scala=1.0):
        self.df, self.fail, self.scala, self.calls = df, fail, scala, []

    def __call__(self, url, params=None):
        self.calls.append((url, dict(params or {})))
        if self.fail:
            raise ConnectionError("rete giù")
        if url == SC.SPOT_API:
            assert params["interval"] == "1h" and params["limit"] == 1
            t = pd.Timestamp(params["startTime"], unit="ms")
            if t not in self.df.index:
                return json.dumps([]).encode()
            o = float(self.df.loc[t, "open"]) * self.scala
            return json.dumps([[params["startTime"], str(o), str(o), str(o), str(o), "1", 0, "0", 1, "0", "0", "0"]]).encode()
        if url == SC.OKX_CANDLES:
            t = pd.Timestamp(params["after"] - 3_600_000, unit="ms")
            o = float(self.df.loc[t, "open"]) * self.scala
            return json.dumps({"code": "0", "data": [[str(params["after"] - 3_600_000), str(o), str(o), str(o), str(o), "1", "1", "1", "0"]]}).encode()
        if url == SC.BITGET_CANDLES:
            o = float(self.df.loc[pd.Timestamp(params["startTime"], unit="ms"), "open"]) * self.scala
            return json.dumps({"code": "00000", "data": [[str(params["startTime"]), str(o), str(o), str(o), str(o), "1", "1"]]}).encode()
        raise AssertionError(f"url inatteso {url}")


MONETA = {"ticker": "UPX", "nome": "Su", "spot": "UPXUSDT", "perp": "UPXUSDT", "div": 1, "okx": "UPX-USDT-SWAP", "bitget": "UPXUSDT"}


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.up = serie(drift=1.0, seed=2, p0=0.5)
        cls.dn = serie(drift=-1.0, seed=3, p0=50.0)
        cls.f_up, cls.f_dn = feats(cls.up), feats(cls.dn)
        cls.dom_l, cls.st_l = domenica_con_ingresso(cls.f_up, "long")
        cls.dom_s, cls.st_s = domenica_con_ingresso(cls.f_dn, "short")

    def riga(self, st, t="UPX"):
        r = {"t": t, "n": "Su", "bg": True, "ok": True, **st}
        SC.campi_posizione(r)
        return r


class TestPrezzoEStop(Base):
    def atteso(self, f, dom, lato, apertura):
        """Regola di W3.2 (radar.weekly.simulate) scritta per il controllo: stop iniziale 2,5 ATRw dalla chiusura della domenica,
        a cricchetto con il trailing 2,5 ATRw dall'apertura del lunedì; ingresso con lo 0,1% di slittamento."""
        wk = W.weekly_bars(f[f.index <= pd.Timestamp(dom)]).iloc[-1]
        sg = 1 if lato == "long" else -1
        stop0 = wk["close"] - sg * W.STOP_K * wk["atr"]
        tl = apertura - sg * W.TRAIL_K * wk["atr"]
        return apertura * (1 + W.SLIP * sg), (max(stop0, tl) if sg > 0 else min(stop0, tl))

    def test_long_e_short_alla_prima_apertura(self):
        for f, df, dom, st, lato in ((self.f_up, self.up, self.dom_l, self.st_l, "long"), (self.f_dn, self.dn, self.dom_s, self.st_s, "short")):
            with self.subTest(lato=lato):
                lun = pd.Timestamp(dom) + pd.Timedelta(days=1)
                r = self.riga(st)
                self.assertNotIn("px_in", r)                                  # prima: solo la stima d0
                net = Rete1h(df)
                ris = SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), f[f.index <= pd.Timestamp(dom)])}, SC.Rete(net, pausa=0), dom)
                self.assertEqual(len(net.calls), 1)                           # una richiesta per moneta nuova
                self.assertEqual(net.calls[0][1]["startTime"], SC._ms(lun.date()))
                self.assertEqual(ris["fonti"], {SC.FONTE_APERTURA: 1})
                apertura = float(df.loc[lun, "open"])
                px, stop = self.atteso(f, dom, lato, apertura)
                self.assertEqual(r["px_fonte"], "apertura lunedì")
                self.assertAlmostEqual(r["px_ap"], SC._px(apertura))
                self.assertAlmostEqual(r["px_in"], SC._px(px))
                self.assertAlmostEqual(r["trail"], SC._px(stop))
                sg = 1 if lato == "long" else -1
                self.assertAlmostEqual(r["d_in"], (px - stop) / px * sg, places=5)
                self.assertGreater(r["d_in"], 0)                              # stop dalla parte della perdita
                self.assertEqual(r["d_stop_in"], round(r["d_in"] * 100, 1))
                self.assertEqual(r["lev_max"], SC.lev_max(r["d_in"]))
                self.assertEqual((r["evento"], r["lato"], r["sett"]), ("ingresso", lato, 0))   # resta un ingresso della settimana

    def test_come_il_ricalcolo_della_settimana_dopo(self):
        """Il prezzo d'ingresso è lo stesso che il ricalcolo settimanale scriverà dall'archivio (apertura vera del lunedì)."""
        dom = self.dom_s
        r = self.riga(self.st_s)
        SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), self.f_dn[self.f_dn.index <= pd.Timestamp(dom)])}, SC.Rete(Rete1h(self.dn), pausa=0), dom)
        dopo = SC.stato_moneta(self.f_dn, dom + timedelta(days=7))
        if dopo.get("ing") == str(dom + timedelta(days=1)):                   # ancora la stessa posizione una settimana dopo
            self.assertEqual(dopo["px_in"], r["px_in"])
        lun = SC.stato_moneta(self.f_dn[self.f_dn.index <= pd.Timestamp(dom) + pd.Timedelta(days=1)], dom + timedelta(days=1))
        self.assertEqual(lun["px_in"], r["px_in"])

    def test_righe_gia_aperte_invariate(self):
        aperta = {"t": "UPX", "lato": "long", "evento": None, "ing": "2026-11-02", "px_in": 1.23, "trail": 1.0, "d_in": 0.187}
        uscita = {"t": "UPX", "lato": "flat", "evento": "uscita", "da": "long", "px_in": 1.23, "ult": 1.1}
        prima = [dict(aperta), dict(uscita)]
        net = Rete1h(self.up)
        ris = SC.prezzi_ingressi([aperta, uscita], {"UPX": (dict(MONETA), self.f_up)}, SC.Rete(net, pausa=0), self.dom_l)
        self.assertEqual([aperta, uscita], prima)
        self.assertEqual(net.calls, [])
        self.assertEqual(ris["fonti"], {})
        # ingresso già con l'apertura vera: niente richieste ai giri dopo
        r = self.riga(self.st_l)
        dati = {"UPX": (dict(MONETA), self.f_up[self.f_up.index <= pd.Timestamp(self.dom_l)])}
        SC.prezzi_ingressi([r], dati, SC.Rete(Rete1h(self.up), pausa=0), self.dom_l)
        net = Rete1h(self.up)
        fermo = dict(r)
        SC.prezzi_ingressi([r], dati, SC.Rete(net, pausa=0), self.dom_l)
        self.assertEqual((net.calls, r), ([], fermo))

    def test_fonti_okx_e_bitget(self):
        for c, url in (({"ticker": "UPX", "perp": "UPXUSDT", "okx": "UPX-USDT-SWAP", "bitget": "UPXUSDT"}, SC.OKX_CANDLES),
                       ({"ticker": "UPX", "perp": "UPXUSDT", "okx": None, "bitget": "UPXUSDT"}, SC.BITGET_CANDLES),
                       ({"ticker": "UPX", "perp": "UPX-USDT-SWAP", "fonte": "okx"}, SC.OKX_CANDLES)):
            with self.subTest(url=url, c=c):
                net = Rete1h(self.dn)
                px, nota = SC.prezzo_apertura(SC.Rete(net, pausa=0), c, self.dom_s + timedelta(days=1), float(self.dn.loc[pd.Timestamp(self.dom_s), "close"]))
                self.assertIsNone(nota)
                self.assertEqual([u for u, _ in net.calls], [url])
                self.assertAlmostEqual(px, float(self.dn.loc[pd.Timestamp(self.dom_s) + pd.Timedelta(days=1), "open"]))
        px, nota = SC.prezzo_apertura(SC.Rete(Rete1h(self.dn), pausa=0), {"ticker": "X", "perp": "XUSDT"}, self.dom_s + timedelta(days=1), 1.0)
        self.assertEqual((px, nota), (None, "nessuna fonte dell'apertura"))


class TestDatiMancanti(Base):
    def test_rete_giu_ripiego_sulla_chiusura_della_domenica(self):
        dom = self.dom_s
        r = self.riga(self.st_s)
        ris = SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), self.f_dn[self.f_dn.index <= pd.Timestamp(dom)])}, SC.Rete(Rete1h(self.dn, fail=True), pausa=0), dom)
        self.assertEqual(r["px_fonte"], "chiusura domenica")
        chiusa = float(self.dn.loc[pd.Timestamp(dom), "close"])
        self.assertAlmostEqual(r["px_ap"], SC._px(chiusa))
        self.assertAlmostEqual(r["px_in"], SC._px(chiusa * (1 - W.SLIP)))
        self.assertIn("UPX", ris["note"])
        # giro dopo, rete tornata: apertura vera al posto della chiusura
        net = Rete1h(self.dn)
        SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), self.f_dn[self.f_dn.index <= pd.Timestamp(dom)])}, SC.Rete(net, pausa=0), dom)
        self.assertEqual((len(net.calls), r["px_fonte"]), (1, "apertura lunedì"))

    def test_apertura_assente_o_fuori_scala(self):
        dom = self.dom_l
        corta = self.up[self.up.index <= pd.Timestamp(dom)]            # la candela del lunedì non c'è ancora
        r = self.riga(self.st_l)
        SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), self.f_up[self.f_up.index <= pd.Timestamp(dom)])}, SC.Rete(Rete1h(corta), pausa=0), dom)
        self.assertEqual(r["px_fonte"], "chiusura domenica")
        px, nota = SC.prezzo_apertura(SC.Rete(Rete1h(self.up, scala=1000), pausa=0), dict(MONETA), dom + timedelta(days=1),
                                      float(self.up.loc[pd.Timestamp(dom), "close"]))
        self.assertIsNone(px)
        self.assertIn("scartata", nota)                                  # 1000UPX contro UPX: scala diversa

    def test_senza_dati(self):
        r = self.riga(self.st_l)
        fermo = dict(r)
        net = Rete1h(self.up)
        SC.prezzi_ingressi([r], {}, SC.Rete(net, pausa=0), self.dom_l)                                    # moneta senza dati
        SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), None)}, SC.Rete(net, pausa=0), self.dom_l)          # giornaliero assente
        vecchi = self.f_up[self.f_up.index < pd.Timestamp(self.dom_l)]                                       # dati fermi al sabato
        SC.prezzi_ingressi([r], {"UPX": (dict(MONETA), vecchi)}, SC.Rete(net, pausa=0), self.dom_l)
        self.assertEqual((r, net.calls), (fermo, []))
        self.assertIsNone(SC.ingresso_noto(None, self.dom_l, 1.0))
        self.assertIsNone(SC.ingresso_noto(self.f_up, self.dom_l, float("nan")))
        # lato diverso da quello calcolato (dati cambiati): la riga resta com'è
        r2 = dict(self.riga(self.st_l), lato="short")
        fermo2 = dict(r2)
        px = float(self.up.loc[pd.Timestamp(self.dom_l) + pd.Timedelta(days=1), "open"])
        self.assertFalse(SC.completa_ingresso(r2, self.f_up[self.f_up.index <= pd.Timestamp(self.dom_l)], self.dom_l, px, SC.FONTE_APERTURA))
        self.assertEqual(r2, fermo2)


class TestGiroOrario(Base):
    def test_risultato_salvato_completato_al_primo_giro_del_lunedi(self):
        """Risultato salvato senza prezzo d'ingresso (calcolo di prima): il giro orario lo completa con una richiesta per moneta
        nuova, dai dati in cache; i giri dopo non chiedono più niente. REGOLE invariato."""
        dom = self.dom_s
        df = self.dn[self.dn.index <= pd.Timestamp(dom)]
        r = self.riga(self.st_s)
        aperta = {"t": "BTC", "lato": "long", "evento": None, "ing": "2026-11-02", "px_in": 1.0, "trail": 0.9, "d_in": 0.1, "ult": 1.2}
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "c").mkdir()
            for k, x in (("spot", df), ("perp", df), ("funding", pd.DataFrame({"funding": 0.0001, "source": "binance"}, index=df.index))):
                x.to_csv(d / "c" / f"UPX_{k}.csv.gz")
            (d / "data").mkdir()
            prev = {"settimana": str(dom), "calcolato": "x", "regole": SC.REGOLE, "provvisorio": False, "righe": [r, dict(aperta)],
                    "nuovi": ["UPX"], "uscite": []}
            (d / "data" / "scanner.json").write_text(json.dumps(prev))
            now = datetime.combine(dom + timedelta(days=1), datetime.min.time(), UTC) + timedelta(hours=9)
            net = Rete1h(self.dn)
            out = SC.giro(None, d / "data", now, net=SC.Rete(net, pausa=0), cache=d / "c", universo=[dict(MONETA)], seed_dir=None)
            self.assertEqual(len(net.calls), 1)
            u = next(x for x in out["righe"] if x["t"] == "UPX")
            self.assertEqual(u["px_fonte"], "apertura lunedì")
            self.assertIsNotNone(u["trail"])
            self.assertEqual(u["protetto"], SR.protetto(u))                  # perdita allo stop in % (registro)
            self.assertLess(u["protetto"], 0)
            self.assertNotIn("importo", out)                                    # solo %: nessun importo per posizione
            self.assertEqual(out["regole"], SC.REGOLE)
            b = next(x for x in out["righe"] if x["t"] == "BTC")
            self.assertEqual({k: b[k] for k in aperta}, aperta)                 # riga già aperta invariata
            saved = json.loads((d / "data" / "scanner.json").read_text())
            self.assertEqual(next(x for x in saved["righe"] if x["t"] == "UPX")["px_in"], u["px_in"])
            net2 = Rete1h(self.dn)
            SC.giro(None, d / "data", now + timedelta(hours=1), net=SC.Rete(net2, pausa=0), cache=d / "c", universo=[dict(MONETA)], seed_dir=None)
            self.assertEqual(net2.calls, [])
            # oltre la finestra (mercoledì) un ingresso senza apertura non si cerca più
            prev["righe"] = [self.riga(self.st_s)]
            (d / "data" / "scanner.json").write_text(json.dumps(prev))
            net3 = Rete1h(self.dn)
            tardi = SC.giro(None, d / "data", now + timedelta(days=2), net=SC.Rete(net3, pausa=0), cache=d / "c", universo=[dict(MONETA)], seed_dir=None)
            self.assertEqual(net3.calls, [])
            self.assertNotIn("px_in", tardi["righe"][0])


# importi in $ legati al capitale: «500 $», «X unità», «−336 $» (i prezzi delle monete sono «$0,976», col simbolo davanti)
CAPITALE = re.compile(r"\d[\d.,]*\s?\$|\bunità\b|importo per posizione|a leva 1x:")


class TestSoloPercentuali(unittest.TestCase):
    R = {"t": "ATOM", "lato": "short", "evento": "ingresso", "sig": "2026-12-13", "ult": 0.976, "px_ap": 0.977, "px_in": 0.976023,
         "px_fonte": "apertura lunedì", "trail": 1.631334, "d_in": 0.67141, "d_stop_in": 67.1, "lev_max": 1.0}

    def test_nessun_importo(self):
        self.assertFalse(hasattr(SC, "IMPORTO_POSIZIONE"))
        for f in ("quantita", "dollari", "_importo"):
            self.assertFalse(hasattr(ST, f), f)
        tpl = (Path(SC.__file__).parent / "dashboard_template.html").read_text()
        sc = tpl[tpl.index("/*@parte:scanner*/"):tpl.index("/*@fine:scanner*/")]
        for x in ("S.importo", "IMP", "unità", "Quantità", "a leva 1x`"):
            self.assertFalse(x in sc, x)
        # un risultato salvato con l'importo lo perde al primo giro
        prev = {"settimana": "2026-12-06", "importo": 500.0, "righe": []}
        self.assertTrue(SC.completa_salvato(prev, datetime(2026, 12, 14, 9, tzinfo=UTC), universo=[]))
        self.assertNotIn("importo", prev)

    def test_riga_short_con_apertura_vera(self):
        t = ST.riga_nuova(dict(self.R))
        self.assertNotIn("~", t)
        self.assertIn("ATOM</b> SHORT · $0,976 · stop $1,63 (67,1%) · leva max 1x", t)   # perdita allo stop = 67,1% del prezzo
        self.assertIsNone(CAPITALE.search(t))
        self.assertNotIn("liquidato", t)
        t = ST.riga_nuova(dict(self.R, lev_max=0.8, d_stop_in=120.0))        # leva massima sotto 1x: avviso di liquidazione
        self.assertIn("a 1x lo short viene liquidato (+100%) prima dello stop", t)

    def test_riga_long_e_stime(self):
        r = dict(self.R, t="SOL", lato="long", px_in=150.15, px_ap=150.0, trail=120.0, d_in=0.2008, d_stop_in=20.1, lev_max=4.0)
        t = ST.riga_nuova(r)
        self.assertIn("SOL</b> LONG · $150 · stop $120 (20,1%)", t)
        stima = ST.riga_nuova(dict(r, px_fonte="chiusura domenica"))         # apertura non ancora disponibile: «~»
        self.assertIn("LONG · ~$150 · stop ~$120 (20,1%)", stima)
        vecchia = {"t": "SOL", "lato": "long", "evento": "ingresso", "ult": 150.0, "d0": 0.2, "d_stop_in": 20.0, "lev_max": 4.0}
        self.assertIn("~$150 · stop ~$120 (20,0%)", ST.riga_nuova(vecchia))  # riga di prima: stima dalla chiusura
        nd = ST.riga_nuova({"t": "X", "lato": "short", "evento": "ingresso"})
        self.assertIn("ingresso n.d. · stop n.d.", nd)
        for x in (t, stima, nd):
            self.assertIsNone(CAPITALE.search(x))

    def test_messaggio_del_lunedi(self):
        out = {"settimana": "2026-12-13", "importo": 500.0, "provvisorio": False, "nuovi": ["ATOM"], "uscite": ["DOT"],
               "righe": [dict(self.R), {"t": "DOT", "lato": "flat", "evento": "uscita", "da": "short", "px_in": 0.862137, "ult": 0.556,
                                        "motivo": "distribuzione"}],
               "esposizione": {"n": 1, "long": 0, "short": 1, "nuove": 1, "media_aperte": 3.2, "n_aperte": 1}}
        t = ST.testo(out, pd.Timestamp("2026-12-14 07:05"))
        self.assertIn("ingresso oggi all'apertura (00:00 UTC)", t)
        self.assertIn("SHORT · $0,976 · stop $1,63 (67,1%)", t)
        self.assertIn("+35,5% (stimato)", t)                                  # risultato dell'uscita in %
        self.assertNotIn("~", t.split("<blockquote")[0])
        self.assertIn("perdita allo stop in % del prezzo d'ingresso", t)
        self.assertIsNone(CAPITALE.search(t), CAPITALE.search(t))             # nessun $ di capitale (anche con un vecchio "importo")


if __name__ == "__main__":
    unittest.main()
