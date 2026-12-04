"""Correzioni dello Scanner dopo il controllo C3 del 04/12/2026 (stato/controllo/C3.md). Niente rete: serie sintetiche, la rete
finta di tests/test_scanner.py e i file dello studio già nel repository.
G1: prezzi sotto 0,0001 $ a cifre significative, distanza dello stop e leva calcolate prima di arrotondare.
G2: perp senza spot con l'archivio fermo al sabato: candela della domenica da OKX o Bitget, risultato provvisorio, ricalcolo quando
    l'archivio pubblica la domenica.
M1: fonte del funding sulla riga, uscite per distribuzione provvisorie, funding mancante = None."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from radar import scanner as SC
from radar import weekly as W
from tests.test_scanner import FakeNet, feats_finte, seed_feats, serie, universo_finto

UTC = timezone.utc
DOM, SAB = pd.Timestamp("2026-11-29"), pd.Timestamp("2026-11-28")
LUN_0006 = datetime(2026, 11, 30, 0, 6, tzinfo=UTC)


def _sim(f):
    w = W.weekly_bars(f)
    ok = w[w["sma"].notna() & w["flow"].notna()]
    with np.errstate(divide="ignore", invalid="ignore"):
        return W.simulate(f, start=str((ok.index[0] + pd.Timedelta(days=1)).date()))


# ------------------------------------------------------------------ G1
class PrezziPiccoli(unittest.TestCase):
    def test_px_cifre_significative(self):
        self.assertEqual(SC._px(4.8351600000000005e-06), 4.83516e-06)        # SHIB: non 5e-06
        self.assertEqual(SC._px(3.4712345e-06), 3.47123e-06)
        self.assertEqual(SC._px(2.33766e-05), 2.33766e-05)                   # FLOKI: non 2.3e-05
        self.assertEqual(SC._px(0.0123456789), 0.0123457)
        self.assertEqual(SC._px(75764.1234567), 75764.123457)                # sopra 1 $ restano i 6 decimali di prima
        self.assertEqual(SC._px(0.283), 0.283)
        self.assertEqual(SC._px(0.0), 0.0)
        self.assertIsNone(SC._px(None))
        self.assertIsNone(SC._px(float("nan")))
        json.dumps(SC._px(np.float64(4.84e-06)))                             # tipo pubblicabile

    def test_stato_e_leva_su_prezzi_sotto_un_decimillesimo(self):
        f = feats_finte(serie(drift=-1.0, seed=3, p0=5e-5))                  # short, chiusura attorno a 7e-06
        op = _sim(f)["open"]
        px0 = float(f.loc[pd.Timestamp(op["entry"]), "open"]) * (1 - W.SLIP)
        d = (float(op["trail"]) - px0) / px0                                 # short: stop sopra l'ingresso = distanza positiva
        r = SC.campi_posizione(SC.stato_moneta(f, date(2026, 11, 22)))
        self.assertEqual(r["lato"], "short")
        for k, v in (("px_in", px0), ("trail", float(op["trail"])), ("ult", float(f["close"].iloc[-1]))):
            self.assertLess(abs(r[k] / v - 1), 1e-5, k)                      # prima: 4e-05, 8e-06, 7e-06 (una cifra)
        self.assertEqual(r["d_stop_in"], round(d * 100, 1))
        self.assertEqual(r["lev_max"], SC.lev_max(d))
        self.assertNotEqual(r["d_stop_in"], round((8e-06 - 4e-05) / 4e-05 * 100, 1))   # il valore che usciva dai prezzi a una cifra
        json.dumps(r)

    def test_estratto_reale_shib(self):
        # file dello studio: SHIB short dal 26/10/2026, apertura 4,84e-06 -> ingresso 4,83516e-06 (slittamento 0,1%)
        f = seed_feats("SHIB")
        op = _sim(f[f.index <= pd.Timestamp("2026-11-22")])["open"]
        r = SC.campi_posizione(SC.stato_moneta(f, date(2026, 11, 22)))
        self.assertEqual((r["lato"], r["ing"]), ("short", "2026-10-26"))
        self.assertAlmostEqual(r["px_in"], 4.83516e-06, delta=1e-11)         # prima: 5e-06
        self.assertAlmostEqual(r["trail"], float(op["trail"]), delta=1e-11)  # prima: 6e-06
        self.assertAlmostEqual(r["ult"], 3.62e-06, delta=1e-11)              # prima: 4e-06
        d = (float(op["trail"]) - 4.83516e-06) / 4.83516e-06
        self.assertEqual((r["d_stop_in"], r["lev_max"]), (round(d * 100, 1), SC.lev_max(d)))
        self.assertEqual((r["d_stop_in"], r["lev_max"]), (14.2, 5.0))        # prima: 20,0% e 4,0x dai prezzi a una cifra

    def test_distanza_prima_dell_arrotondamento(self):
        # la riga porta la distanza calcolata sui valori non arrotondati (d_in): campi_posizione usa quella
        r = SC.campi_posizione({"lato": "short", "px_in": 5e-06, "trail": 5e-06, "d_in": 0.123061, "rk": 41})
        self.assertEqual((r["d_stop_in"], r["lev_max"]), (12.3, 5.5))        # SHIB al 29/11: non 0,0% e 10,0x
        old = SC.campi_posizione({"lato": "long", "px_in": 100.0, "trail": 80.0})   # righe salvate prima: come prima
        self.assertEqual((old["d_stop_in"], old["lev_max"]), (20.0, 4.0))
        f = feats_finte(serie(drift=1.0, seed=2))
        st = SC.stato_moneta(f, date(2026, 11, 22))
        op = _sim(f)["open"]
        px0 = float(f.loc[pd.Timestamp(op["entry"]), "open"]) * (1 + W.SLIP)
        self.assertAlmostEqual(st["d_in"], (px0 - float(op["trail"])) / px0, places=6)


# ------------------------------------------------------------------ G2
class ReteLunedi(FakeNet):
    """Lunedì 00:06 UTC: nell'archivio i file giornalieri del perp dopo `fino` non ci sono ancora (404). Candele vive del perp da
    tabelle {instId o simbolo: df}: OKX (righe dalla più recente, la candela del giorno in corso non confermata) e Bitget (righe
    dalla più vecchia, compresa quella in corso). Funding OKX e Bitget da tabelle {instId o simbolo: df} con una riga per
    pagamento, serviti come le API vere: 100 righe dalla più recente, pagine con `after` (OKX) o `pageNo` (Bitget)."""

    def __init__(self, spot, perp, fund, fino, okx=None, bitget=None, okx_fund=None, bitget_fund=None, oggi="2026-11-30"):
        super().__init__(spot, perp, fund)
        self.fino, self.okx, self.bitget, self.okx_fund, self.oggi = pd.Timestamp(fino), okx or {}, bitget or {}, okx_fund or {}, pd.Timestamp(oggi)
        self.bitget_fund = bitget_fund or {}

    def __call__(self, url, params=None):
        if url == SC.OKX_CANDLES:
            self.calls.append(url)
            df = self.okx.get(params["instId"])
            if df is None:
                return json.dumps({"code": "51001", "msg": "Instrument ID doesn't exist", "data": []}).encode()
            cur = params.get("after")
            x = df[df.index < (pd.Timestamp(int(cur), unit="ms") if cur else self.oggi + pd.Timedelta(days=1))].iloc[::-1].iloc[:100]
            ms = x.index.as_unit("ms").astype("int64")
            return json.dumps({"code": "0", "data": [
                [str(m), str(r.open), str(r.high), str(r.low), str(r.close), str(r.volume / 10), str(r.volume), "0", "0" if d >= self.oggi else "1"]
                for m, r, d in zip(ms, x.itertuples(), x.index)]}).encode()
        if url == SC.BITGET_CANDLES:
            self.calls.append(url)
            df = self.bitget.get(params["symbol"])
            if df is None:
                return json.dumps({"code": "40034", "msg": "Parameter does not exist", "data": None}).encode()
            x = df[df.index <= self.oggi].iloc[-int(params.get("limit", 100)):]
            ms = x.index.as_unit("ms").astype("int64")
            return json.dumps({"code": "00000", "msg": "success", "data": [
                [str(m), str(r.open), str(r.high), str(r.low), str(r.close), str(r.volume), str(r.volume * r.close)] for m, r in zip(ms, x.itertuples())]}).encode()
        if url == SC.OKX_FUND and params["instId"] in self.okx_fund:
            self.calls.append(url)
            x = self.okx_fund[params["instId"]]
            x = x[x.index < pd.Timestamp(int(params["after"]), unit="ms")] if params.get("after") else x
            x = x.iloc[::-1].iloc[:int(params.get("limit", 100))]
            return json.dumps({"code": "0", "data": [{"fundingTime": str(m), "realizedRate": str(v), "fundingRate": str(v)}
                                                     for m, v in zip(x.index.as_unit("ms").astype("int64"), x["funding"])]}).encode()
        if url == SC.BITGET_FUND and params["symbol"] in self.bitget_fund:
            self.calls.append(url)
            n, pg = int(params.get("pageSize", 20)), int(params.get("pageNo", 1))
            x = self.bitget_fund[params["symbol"]].iloc[::-1].iloc[(pg - 1) * n: pg * n]
            return json.dumps({"code": "00000", "msg": "success", "data": [
                {"symbol": params["symbol"], "fundingRate": str(v), "fundingTime": str(m)} for m, v in zip(x.index.as_unit("ms").astype("int64"), x["funding"])]}).encode()
        if "/daily/klines/" in url and pd.Timestamp(url[-14:-4]) > self.fino:
            self.calls.append(url)
            return None
        return super().__call__(url, params)


def viva(df, scarto=1.0005, oggi="2026-11-30"):
    """Stesso perp su un altro exchange: prezzi a pochi punti base di distanza, più la candela del giorno in corso."""
    x = df.copy()
    x[["open", "high", "low", "close"]] *= scarto
    oggi = pd.Timestamp(oggi)
    if x.index[-1] < oggi:
        x.loc[oggi] = x.iloc[-1]
    return x


def rete_lunedi(fino="2026-11-28", okx=True, bitget=False, scarto=1.0005, **kw):
    """Universo finto (BTC e UPX con lo spot, DNX solo perp) con l'archivio perp fermo a `fino`."""
    up, dn, btc = serie(end="2026-11-29", drift=1.0, seed=2, p0=0.01), serie(end="2026-11-29", drift=-1.0, seed=3, p0=50.0), serie(end="2026-11-29", drift=1.0, seed=4, p0=20000)
    perp_up = up.copy()
    perp_up[["open", "high", "low", "close"]] *= 1000
    fund = {s: pd.DataFrame({"funding": 0.0001}, index=x.index) for s, x in (("BTCUSDT", btc), ("1000UPXUSDT", up), ("DNXUSDT", dn))}
    net = ReteLunedi({"BTCUSDT": btc, "UPXUSDT": up}, {"BTCUSDT": btc, "1000UPXUSDT": perp_up, "DNXUSDT": dn}, fund, fino,
                     okx={"DNX-USDT-SWAP": viva(dn, scarto)} if okx else None, bitget={"DNXUSDT": viva(dn, scarto)} if bitget else None, **kw)
    return net, dn


def universo_dnx(okx="DNX-USDT-SWAP", bitget=None):
    u = universo_finto()
    u[2].update(okx=okx, bitget=bitget)
    return u


class ArchivioFermoAlSabato(unittest.TestCase):
    def test_feats_con_riserva(self):
        dn = serie(end="2026-11-29", drift=-1.0, seed=3, p0=50.0)
        perp, ris = dn[dn.index <= SAB], viva(dn).loc[SAB:DOM]
        fu = pd.DataFrame({"funding": 0.0001}, index=dn.index)
        f0 = SC.feats(None, perp, fu)
        self.assertEqual(f0.index[-1], SAB)                                  # il difetto: serie ferma al sabato
        f = SC.feats(None, perp, fu, riserva=ris)
        self.assertEqual(f.index[-1], DOM)
        self.assertAlmostEqual(float(f.loc[DOM, "close"]), float(ris.loc[DOM, "close"]))
        self.assertAlmostEqual(float(f.loc[SAB, "close"]), float(perp.loc[SAB, "close"]))   # dove c'è l'archivio vale l'archivio
        self.assertTrue(np.isnan(f.loc[DOM, "pf14z"]))                      # nessun flusso inventato: resta quello fino al sabato
        pd.testing.assert_frame_equal(f[f.index <= SAB], f0)
        # con lo spot la riserva non serve e non entra
        pd.testing.assert_frame_equal(SC.feats(dn, perp, fu, riserva=ris), SC.feats(dn, perp, fu))

    def test_candela_di_domenica_da_okx_e_ricalcolo(self):
        net, dn = rete_lunedi()
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a = dict(cache=d / "c", universo=universo_dnx(), seed_dir=None)
            out = SC.giro(None, d / "data", LUN_0006, net=SC.Rete(net, pausa=0), **a)
            rows = {r["t"]: r for r in out["righe"]}
            self.assertEqual(rows["DNX"]["lato"], "short")                   # prima: "dati fermi al 2026-11-28"
            self.assertEqual(rows["DNX"]["ris"], "okx")
            self.assertAlmostEqual(rows["DNX"]["ult"], float(dn["close"].iloc[-1]) * 1.0005, places=5)
            self.assertNotIn("ris", rows["UPX"])                             # con lo spot la domenica c'è già
            self.assertEqual(out["conteggi"]["nd"], 0)
            self.assertTrue(out["provvisorio"])
            self.assertEqual(out["dati"]["attesa"], ["DNXUSDT"])
            self.assertIn("provvisorio", out["dati"]["nota"])
            pc = pd.read_csv(d / "c" / "DNX_perp.csv.gz", index_col=0, parse_dates=True)
            self.assertEqual(pc.index[-1], SAB)                              # la riserva non entra nella cache dell'archivio
            # un'ora dopo l'archivio non ha ancora la domenica: solo la sonda (poche richieste), risultato com'è
            n0 = len(net.calls)
            again = SC.giro(None, d / "data", datetime(2026, 11, 30, 1, 6, tzinfo=UTC), net=SC.Rete(net, pausa=0), **a)
            self.assertLessEqual(len(net.calls) - n0, 3)
            self.assertEqual(again["calcolato"], out["calcolato"])
            self.assertTrue(again["provvisorio"])
            # sonda con la rete giù: nessuna eccezione, resta il risultato salvato
            net.fino, net.fail = DOM, True
            giu = SC.giro(None, d / "data", datetime(2026, 11, 30, 2, 6, tzinfo=UTC), net=SC.Rete(net, pausa=0), **a)
            self.assertEqual((giu["calcolato"], giu["provvisorio"]), (out["calcolato"], True))
            net.fail = False
            # alle 09:06 l'archivio ha pubblicato la domenica: ricalcolo, niente più riserva né provvisorio
            net.fino = DOM
            fin = SC.giro(None, d / "data", datetime(2026, 11, 30, 9, 6, tzinfo=UTC), net=SC.Rete(net, pausa=0), **a)
            r = {x["t"]: x for x in fin["righe"]}["DNX"]
            self.assertNotEqual(fin["calcolato"], out["calcolato"])
            self.assertFalse(fin["provvisorio"])
            self.assertEqual(fin["dati"]["attesa"], [])
            self.assertNotIn("ris", r)
            self.assertEqual(r["lato"], "short")
            self.assertAlmostEqual(r["ult"], float(dn["close"].iloc[-1]), places=5)   # chiusura dell'archivio, non più OKX
            # poi basta: nessuna richiesta fino alla settimana nuova
            n1 = len(net.calls)
            SC.giro(None, d / "data", datetime(2026, 11, 30, 10, 6, tzinfo=UTC), net=SC.Rete(net, pausa=0), **a)
            self.assertEqual(len(net.calls), n1)

    def test_riserva_bitget_se_okx_manca(self):
        net, dn = rete_lunedi(okx=False, bitget=True)
        with tempfile.TemporaryDirectory() as d:
            out = SC.calcola_scanner(universo_dnx(okx=None, bitget="DNXUSDT"), SC.Rete(net, pausa=0), LUN_0006, Path(d), None)
        r = {x["t"]: x for x in out["righe"]}["DNX"]
        self.assertEqual((r["lato"], r["ris"]), ("short", "bitget"))
        self.assertAlmostEqual(r["ult"], float(dn["close"].iloc[-1]) * 1.0005, places=5)
        self.assertTrue(out["provvisorio"])

    def test_riserva_incoerente_scartata(self):
        # stessa sigla, altra moneta o altra scala: la chiusura del sabato non torna con l'archivio -> niente prezzi inventati
        net, _ = rete_lunedi(scarto=1.08)
        with tempfile.TemporaryDirectory() as d:
            out = SC.calcola_scanner(universo_dnx(), SC.Rete(net, pausa=0), LUN_0006, Path(d), None)
        r = {x["t"]: x for x in out["righe"]}["DNX"]
        self.assertIsNone(r["lato"])
        self.assertIn("fermi al 2026-11-28", r["nd"])
        self.assertIn("scartata", r["nd"])
        self.assertNotIn("ris", r)
        self.assertTrue(out["provvisorio"])
        self.assertEqual(out["dati"]["attesa"], ["DNXUSDT"])

    def test_senza_riserva_provvisorio_poi_stato(self):
        # nessuna fonte viva (né OKX né Bitget): la moneta resta ferma al sabato, ma il risultato è provvisorio e al giro dopo
        # la pubblicazione dell'archivio prende lo stato (prima: non provvisorio, ferma tutta la settimana)
        net, _ = rete_lunedi(okx=False)
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            a = dict(cache=d / "c", universo=universo_dnx(okx=None), seed_dir=None)
            out = SC.giro(None, d / "data", LUN_0006, net=SC.Rete(net, pausa=0), **a)
            r = {x["t"]: x for x in out["righe"]}["DNX"]
            self.assertIsNone(r["lato"])
            self.assertIn("fermi al 2026-11-28", r["nd"])
            self.assertTrue(out["provvisorio"])
            self.assertEqual(out["dati"]["attesa"], ["DNXUSDT"])
            net.fino = DOM
            fin = SC.giro(None, d / "data", datetime(2026, 11, 30, 9, 6, tzinfo=UTC), net=SC.Rete(net, pausa=0), **a)
            self.assertEqual({x["t"]: x for x in fin["righe"]}["DNX"]["lato"], "short")
            self.assertFalse(fin["provvisorio"])

    def test_riserva_solo_giorni_chiusi_e_contigui(self):
        net, dn = rete_lunedi()
        perp = dn[dn.index <= SAB]
        c = universo_dnx()[2]
        x, fonte, nota = SC.scarica_riserva(SC.Rete(net, pausa=0), c, perp, DOM.date(), date(2026, 11, 30))
        self.assertEqual((list(x.index), fonte, nota), ([DOM], "okx", None))     # non il sabato (già in archivio) né il giorno in corso
        # perp fermo da troppi giorni (delistato): nessuna riserva, nessuna richiesta
        n0 = len(net.calls)
        x, fonte, nota = SC.scarica_riserva(SC.Rete(net, pausa=0), c, dn[dn.index <= "2026-11-20"], DOM.date(), date(2026, 11, 30))
        self.assertIsNone(x)
        self.assertEqual(len(net.calls), n0)
        # archivio già alla domenica: niente da fare
        self.assertIsNone(SC.scarica_riserva(SC.Rete(net, pausa=0), c, dn, DOM.date(), date(2026, 11, 30))[0])
        self.assertEqual(len(net.calls), n0)


# ------------------------------------------------------------------ M1
def short_con_flusso_positivo(end="2026-11-22"):
    """Short aperto da tempo con il flusso perp tornato positivo nelle ultime settimane: basta un funding medio sotto −0,03% al
    giorno per l'uscita per distribuzione."""
    df = serie(end=end, drift=-1.0, seed=3, p0=50.0)
    df.loc[df.index[-25:], "tbv"] = df["volume"].iloc[-25:] * 0.56
    return df


def funding(idx, provv=None, dal="2026-11-01", fonte="okx", ultimi=7):
    """Archivio Binance (+0,01% al giorno) fino al giorno prima di `dal`; da `dal` la fonte provvisoria, con `provv` negli ultimi giorni."""
    fu = pd.DataFrame({"funding": 0.0001, "source": "binance"}, index=idx)
    if provv is not None:
        fu.loc[fu.index >= dal, "source"] = fonte
        fu.loc[fu.index[-ultimi:], "funding"] = provv
    return fu


class FundingProvvisorio(unittest.TestCase):
    def test_fonte_funding(self):
        idx = pd.date_range("2026-08-01", "2026-11-22")
        dom = date(2026, 11, 22)
        self.assertEqual(SC.fonte_funding(funding(idx), dom), {"ff": "binance"})
        self.assertEqual(SC.fonte_funding(funding(idx, -0.001), dom), {"ff": "okx", "ff_dal": "2026-11-01"})
        self.assertEqual(SC.fonte_funding(funding(idx, -0.001, fonte="bitget"), dom), {"ff": "bitget", "ff_dal": "2026-11-01"})
        # mese appena archiviato, giorni nuovi provvisori: fonti miste nei 7 giorni
        self.assertEqual(SC.fonte_funding(funding(idx, -0.001, dal="2026-11-19"), dom), {"ff": "binance+okx", "ff_dal": "2026-11-19"})
        # moneta su fonte OKX: il funding OKX è il suo dato, non un provvisorio
        okx = pd.DataFrame({"funding": 0.0001, "source": "okx"}, index=idx)
        self.assertEqual(SC.fonte_funding(okx, dom, okx=True), {"ff": "okx"})
        # archivio fermo a fine ottobre e nessun'altra fonte: nei 7 giorni non c'è niente
        self.assertIsNone(SC.fonte_funding(funding(idx)[:"2026-10-31"], dom)["ff"])
        self.assertEqual(SC.fonte_funding(None, dom), {"ff": None})
        # file dello studio e cache vecchie senza la colonna source: archivio
        self.assertEqual(SC.fonte_funding(funding(idx)[["funding"]], dom), {"ff": "binance"})

    def test_uscita_per_distribuzione_provvisoria(self):
        # stessa moneta, stessi prezzi: con il funding provvisorio (OKX, −0,10% al giorno nell'ultima settimana) esce per
        # distribuzione; con quello che poi arriva dall'archivio (+0,01%) resta short. L'uscita va segnata come provvisoria
        df, dom = short_con_flusso_positivo(), date(2026, 11, 22)
        fp, fa = funding(df.index, -0.001), funding(df.index)
        sp = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, fp), dom), fp, dom)
        sa = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, fa), dom), fa, dom)
        self.assertEqual((sp["lato"], sp["evento"], sp["motivo"]), ("flat", "uscita", "distribuzione"))
        self.assertEqual((sp["ff"], sp["ff_dal"]), ("okx", "2026-11-01"))
        self.assertEqual((sp["usc_provv"], sp["usc_dist"]), (True, "2026-11-23"))   # si esce il lunedì
        self.assertEqual((sa["lato"], sa["evento"], sa["ff"]), ("short", None, "binance"))
        for k in ("usc_provv", "usc_dist", "ff_dal"):
            self.assertNotIn(k, sa)
        # la stessa uscita con il funding dell'archivio non è provvisoria
        fb = funding(df.index, -0.001).assign(source="binance")
        sb = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, fb), dom), fb, dom)
        self.assertEqual((sb["evento"], sb["motivo"], sb["ff"]), ("uscita", "distribuzione", "binance"))
        self.assertNotIn("usc_provv", sb)
        self.assertNotIn("usc_dist", sb)
        # uscita per distribuzione di due domeniche fa, sempre nel mese non archiviato: la riga è flat senza evento, ma lo
        # stato dipende ancora dal funding provvisorio (TRUMP: uscita mostrata il 29/11, con l'archivio era del 16/11)
        f3 = funding(df.index, -0.001, ultimi=21)
        s3 = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, f3), dom), f3, dom)
        self.assertEqual((s3["lato"], s3["evento"]), ("flat", None))
        self.assertEqual((s3["usc_provv"], s3["usc_dist"]), (True, "2026-11-09"))
        # la stessa uscita decisa prima del periodo provvisorio (funding d'archivio fino al 14/11) non è segnata
        f4 = funding(df.index, -0.001, dal="2026-11-15", ultimi=21)
        s4 = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, f4), dom), f4, dom)
        self.assertEqual((s4["lato"], s4["ff"], s4["ff_dal"]), ("flat", "okx", "2026-11-15"))
        self.assertNotIn("usc_provv", s4)
        self.assertNotIn("usc_dist", s4)
        # anche l'ingresso nuovo o la posizione riaperta dopo un'uscita provvisoria dipendono da quel funding
        r = SC.campi_funding({"lato": "short", "evento": "ingresso", "usc_dist": "2026-11-16"}, fp, dom)
        self.assertEqual((r["usc_provv"], r["usc_dist"]), (True, "2026-11-16"))
        r = SC.campi_funding({"lato": "short", "evento": None, "usc_dist": "2026-10-19"}, fp, dom)   # uscita di ottobre: archivio
        self.assertNotIn("usc_provv", r)
        self.assertNotIn("usc_dist", r)
        json.dumps(sp)

    def test_funding_mancante_nd(self):
        # archivio fermo al 31/10 e nessuna fonte per novembre (BEAMX): prima "0,000% al giorno · nessuna distribuzione"
        df, dom = short_con_flusso_positivo(), date(2026, 11, 22)
        fu = funding(df.index)[:"2026-10-31"]
        st = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, fu), dom), fu, dom)
        self.assertIsNone(st["cond"]["fund7"])                               # n.d., non zero
        self.assertEqual((st["ffg"], st["ff"]), (0, None))
        self.assertEqual(st["lato"], "short")
        # funding presente solo in parte dei 7 giorni: il valore resta quello del motore, con i giorni validi dichiarati
        fu = funding(df.index)[:"2026-11-15"]                                # + 3 giorni portati avanti (come feats): 16-18/11
        st = SC.campi_funding(SC.stato_moneta(SC.feats(df, df, fu), dom), fu, dom)
        self.assertEqual(st["ffg"], 3)
        self.assertAlmostEqual(st["cond"]["fund7"], round(0.0001 * 3 / 7, 6))
        # funding completo: nessun campo in più
        st = SC.stato_moneta(SC.feats(df, df, funding(df.index)), dom)
        self.assertNotIn("ffg", st)
        self.assertEqual(st["cond"]["fund7"], 0.0001)

    def test_funding_provvisorio_copre_tutto_il_mese(self):
        # funding ogni 4 ore: 100 righe sono 16,7 giorni. Prima si leggeva una sola pagina e il mese non archiviato restava senza
        # funding dal 1° al 12 (OKX) o al 17 (Bitget): zero in silenzio per il motore (47 monete su 106 il 30/11/2026)
        idx = pd.date_range("2026-08-01", "2026-11-29")
        arch = {"DNXUSDT": pd.DataFrame({"funding": 0.0001}, index=idx)}
        q4 = pd.DataFrame({"funding": -0.0001}, index=pd.date_range("2026-10-20", "2026-11-30 12:00", freq="4h"))
        nov = pd.date_range("2026-11-01", "2026-11-29")
        for k, c in (("okx", {"ticker": "DNX", "perp": "DNXUSDT", "okx": "DNX-USDT-SWAP", "bitget": None}),
                     ("bitget", {"ticker": "DNX", "perp": "DNXUSDT", "okx": None, "bitget": "DNXUSDT"})):
            net = ReteLunedi({}, {}, arch, "2026-11-29", okx_fund={"DNX-USDT-SWAP": q4}, bitget_fund={"DNXUSDT": q4})
            fu = SC.scarica_funding(SC.Rete(net, pausa=0), c, date(2026, 9, 1), date(2026, 11, 30))
            pr = fu[fu["source"] == k]
            self.assertEqual(list(pr.index), list(nov), k)                   # tutti i giorni dopo l'archivio, nessuno di oggi
            self.assertTrue(np.allclose(pr["funding"], -0.0006), k)          # 6 pagamenti al giorno, giorni interi
            self.assertEqual(fu[fu["source"] == "binance"].index[-1], pd.Timestamp("2026-10-31"))
            self.assertLessEqual(sum(u in (SC.OKX_FUND, SC.BITGET_FUND) for u in net.calls), 3)   # due pagine, non di più

    def test_provvisori_in_cache_non_si_perdono(self):
        # la fonte viva oggi risponde solo dal 13/11: i giorni provvisori già in cache (1-12/11) restano finché l'archivio non
        # li sostituisce (prima si buttavano tutti i provvisori vecchi a ogni download)
        idx = pd.date_range("2026-08-01", "2026-11-29")
        arch = {"DNXUSDT": pd.DataFrame({"funding": 0.0001}, index=idx)}
        dn = serie(end="2026-11-29", drift=-1.0, seed=3, p0=50.0)
        c = {"ticker": "DNX", "perp": "DNXUSDT", "spot": None, "div": 1, "okx": "DNX-USDT-SWAP", "bitget": None}
        gg = pd.DataFrame({"funding": -0.0001}, index=pd.date_range("2026-10-20", "2026-11-30 12:00", freq="8h"))
        with tempfile.TemporaryDirectory() as d:
            net = ReteLunedi({}, {"DNXUSDT": dn}, arch, "2026-11-29", okx_fund={"DNX-USDT-SWAP": gg[:"2026-11-24 23:00"]}, oggi="2026-11-25")
            SC.aggiorna_moneta(SC.Rete(net, pausa=0), c, Path(d), date(2026, 11, 25), date(2026, 9, 1), None)
            net = ReteLunedi({}, {"DNXUSDT": dn}, arch, "2026-11-29", okx_fund={"DNX-USDT-SWAP": gg["2026-11-13":]})
            fu = SC.aggiorna_moneta(SC.Rete(net, pausa=0), c, Path(d), date(2026, 11, 30), date(2026, 9, 1), None)["funding"]
            pr = fu[fu["source"] == "okx"]
            self.assertEqual(list(pr.index), list(pd.date_range("2026-11-01", "2026-11-29")))
            # a dicembre l'archivio pubblica novembre: i provvisori di novembre spariscono tutti
            net = ReteLunedi({}, {"DNXUSDT": dn}, arch, "2026-12-06", okx_fund={"DNX-USDT-SWAP": gg["2026-11-13":]}, oggi="2026-12-01")
            fu = SC.aggiorna_moneta(SC.Rete(net, pausa=0), c, Path(d), date(2026, 12, 1), date(2026, 9, 1), None)["funding"]
            self.assertEqual(fu[fu["source"] != "binance"].index.min(), pd.Timestamp("2026-11-30"))
            self.assertTrue((fu.loc["2026-11-01":"2026-11-29", "source"] == "binance").all())

    def test_giorni_senza_funding_dichiarati(self):
        idx = pd.date_range("2026-08-01", "2026-11-22")
        dom = date(2026, 11, 22)
        fu = funding(idx, -0.001)
        self.assertNotIn("ff_manc", SC.fonte_funding(fu, dom))
        buco = fu.drop(pd.date_range("2026-11-01", "2026-11-12"))              # provvisorio solo dal 13/11
        self.assertEqual(SC.fonte_funding(buco, dom), {"ff": "okx", "ff_dal": "2026-11-13", "ff_manc": 12})
        self.assertEqual(SC.fonte_funding(funding(idx)[:"2026-10-31"], dom), {"ff": None, "ff_manc": 22})   # BEAMX: niente dopo l'archivio
        okx = pd.DataFrame({"funding": 0.0001, "source": "okx"}, index=idx[30:])
        self.assertNotIn("ff_manc", SC.fonte_funding(okx, dom, okx=True))      # fonte OKX: l'inizio della storia è già in fq

    def test_nel_giro(self):
        # DNX: archivio Binance fino a ottobre, novembre da OKX (provvisorio) molto negativo -> uscita per distribuzione
        # provvisoria; UPX senza OKX né Bitget che rispondono -> funding n.d.
        dn = short_con_flusso_positivo(end="2026-11-29")
        up, btc = serie(end="2026-11-29", drift=1.0, seed=2, p0=0.01), serie(end="2026-11-29", drift=1.0, seed=4, p0=20000)
        perp_up = up.copy()
        perp_up[["open", "high", "low", "close"]] *= 1000
        fund = {s: pd.DataFrame({"funding": 0.0001}, index=x.index) for s, x in (("BTCUSDT", btc), ("1000UPXUSDT", up), ("DNXUSDT", dn))}
        nov = pd.DataFrame({"funding": 0.0001}, index=pd.date_range("2026-11-01", "2026-11-29"))
        nov.loc[nov.index[-7:], "funding"] = -0.001
        net = ReteLunedi({"BTCUSDT": btc, "UPXUSDT": up}, {"BTCUSDT": btc, "1000UPXUSDT": perp_up, "DNXUSDT": dn}, fund, "2026-11-29",
                         okx_fund={"DNX-USDT-SWAP": nov})
        with tempfile.TemporaryDirectory() as d:
            out = SC.calcola_scanner(universo_finto(), SC.Rete(net, pausa=0), datetime(2026, 11, 30, 9, 6, tzinfo=UTC), Path(d), None)
        rows = {r["t"]: r for r in out["righe"]}
        r = rows["DNX"]
        self.assertEqual((r["evento"], r["motivo"], r["ff"], r["ff_dal"]), ("uscita", "distribuzione", "okx", "2026-11-01"))
        self.assertEqual((r["usc_provv"], r["usc_dist"]), (True, "2026-11-30"))
        self.assertEqual(r["cond"]["fund7"], -0.001)
        self.assertEqual(out["dati"]["funding"], {"provv": 1, "provv_dal": "2026-11-01", "nd": ["BTC", "UPX"], "parziale": [],
                                                  "buchi": ["BTC", "UPX"], "usc_provv": ["DNX"]})
        self.assertEqual((rows["UPX"]["ff_manc"], rows["BTC"]["ff_manc"]), (29, 29))
        self.assertNotIn("ff_manc", r)
        self.assertIsNone(rows["UPX"]["cond"]["fund7"])
        self.assertEqual((rows["UPX"]["ff"], rows["UPX"]["ffg"]), (None, 0))
        self.assertFalse(out["provvisorio"])                                 # il funding provvisorio non rende provvisorio il giro
        json.dumps(out)

    def test_risultato_di_un_altra_versione_si_ricalcola_una_volta(self):
        """Il risultato del 30/11 è stato calcolato prima delle correzioni del 04/12: senza questo resterebbe in pagina fino a lunedì."""
        up, btc = serie(end="2026-11-29", drift=1.0, seed=2, p0=0.01), serie(end="2026-11-29", drift=1.0, seed=4, p0=20000)
        fund = {"BTCUSDT": pd.DataFrame({"funding": 0.0001}, index=btc.index)}
        net = ReteLunedi({"BTCUSDT": btc, "UPXUSDT": up}, {"BTCUSDT": btc}, fund, "2026-11-29")
        uni = [c for c in universo_finto() if c["ticker"] in ("BTC", "UPX")]
        now = datetime(2026, 12, 4, 23, 6, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as d:
            dd, cache = Path(d) / "data", Path(d) / "cache"
            dd.mkdir()
            vecchio = {"settimana": "2026-11-29", "provvisorio": False, "righe": [{"t": "VECCHIA", "lato": "flat"}], "dati": {}}
            (dd / "scanner.json").write_text(json.dumps(vecchio))
            out = SC.giro(None, dd, now, SC.Rete(net, pausa=0), cache, uni, None)
            self.assertEqual(out["regole"], SC.REGOLE)
            self.assertNotIn("VECCHIA", [r["t"] for r in out["righe"]])
            self.assertEqual(json.loads((dd / "scanner.json").read_text())["regole"], SC.REGOLE)

            class Muta:   # nessuna richiesta: il risultato con la versione corrente resta quello salvato
                def __getattr__(self, n):
                    raise AssertionError(f"richiesta non attesa: {n}")
            again = SC.giro(None, dd, now + timedelta(hours=1), Muta(), cache, uni, None)
            self.assertEqual(again["calcolato"], out["calcolato"])


if __name__ == "__main__":
    unittest.main()
