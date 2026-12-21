"""Eventi e notizie sulle azioni (radar/eventi_azioni.py): parser su campioni salvati in tests/dati_eventi_azioni/ (niente rete),
mappa HIP-3 → ticker, riconoscimento degli eventi d'indice, date, classificazione, doppioni, giro completo con rete finta, avviso
«la sera prima» (finestra, un messaggio al giorno, nessun invio su errore, interruttore) e collegamento al giro orario."""
import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import unquote_plus

from radar import eventi_azioni as ea

D = Path(__file__).parent / "dati_eventi_azioni"
UTC = timezone.utc


def leggi(nome: str) -> bytes:
    return (D / nome).read_bytes()


def rss(nome: str, fonte: str = "Google News"):
    return ea.parse_rss(leggi(nome), fonte)


def info_base():
    seg = [{"nome": "Wallet 2", "aggiornato_il": "2026-12-21T10:00:00Z", "mercati": {"xyz:ANT": "posizione short"}},
           {"nome": "Wallet 3", "aggiornato_il": "2026-12-21T10:00:00Z",
            "mercati": {"xyz:GOOGL": "posizione short", "xyz:HOOD": "posizione long", "xyz:SP500": "posizione short"}}]
    hl = [{"mercato": m, "categoria": "stocks"} for m in ("xyz:CRWV", "xyz:SPCX", "xyz:BE", "xyz:MU", "xyz:ANT", "xyz:GOOGL")]
    return ea.titoli_seguiti(seg, hl)


class Mappa(unittest.TestCase):
    def test_simboli_hip3(self):
        self.assertEqual(ea.mappa("xyz:ANT", "stocks")["ticker"], "ANT")
        self.assertEqual(ea.mappa("para:ANTH", "stocks")["ticker"], "ANT")
        self.assertEqual(ea.mappa("vntl:ANTHROPIC", "preipo")["ticker"], "ANT")
        sp = ea.mappa("xyz:SP500", "indices")
        self.assertEqual((sp["ticker"], sp["classe"], sp["riferimento"], sp["mappa"]), ("SPX", "indice", "^GSPC", "dichiarata"))
        self.assertEqual(ea.mappa("xyz:XYZ100")["ticker"], "NDX")
        self.assertEqual(ea.mappa("km:USTECH", "indices")["ticker"], "NDX")
        self.assertEqual(ea.mappa("xyz:SILVER")["ticker"], "XAG")
        self.assertEqual(ea.mappa("xyz:CL")["ticker"], "WTI")
        self.assertEqual(ea.mappa("xyz:SMSN", "stocks")["ticker"], "005930.KS")
        g = ea.mappa("xyz:GOOGL", "stocks")
        self.assertEqual((g["ticker"], g["nome"], g["classe"], g["mappa"]), ("GOOGL", "Alphabet", "azione USA", "stesso simbolo"))
        self.assertEqual(ea.mappa("xyz:SMH", "stocks")["classe"], "ETF")

    def test_crypto_e_non_mappate(self):
        self.assertIsNone(ea.mappa("para:DRV", "crypto"))
        self.assertIsNone(ea.mappa("para:DRV"))            # anche senza annotazione: DRV è Derive (crypto), mai "azione DRV"
        self.assertIsNone(ea.mappa("para:TOTAL2"))
        self.assertIsNone(ea.mappa("flx:XMR", "crypto"))
        x = ea.mappa("km:GLDMINE", "indices")
        self.assertEqual((x["classe"], x["mappa"], x["riferimento"]), ("indice", "non mappata", None))

    def test_ua_onesto(self):
        self.assertIn("RadarSignal", ea.UA)
        self.assertNotIn("@", ea.UA)
        self.assertNotIn("Mozilla", ea.UA)


class Parser(unittest.TestCase):
    def test_hyperliquid(self):
        dexs = json.loads(leggi("hl_perpDexs.json"))
        metas = {n: json.loads(leggi(f"hl_meta_{n}.json")) for n in ("xyz", "para", "flx")}
        out = ea.parse_hl(dexs, metas, json.loads(leggi("hl_annotazioni.json")))
        nomi = {x["mercato"] for x in out}
        for m in ("xyz:ANT", "xyz:GOOGL", "xyz:HOOD", "xyz:SP500", "xyz:SILVER", "para:ANTH", "para:10Y", "para:AVGO"):
            self.assertIn(m, nomi)
        for m in ("para:DRV", "para:TOTAL2"):
            self.assertNotIn(m, nomi)
        self.assertFalse(any(m.startswith("flx:") for m in nomi))
        self.assertEqual(next(x for x in out if x["mercato"] == "xyz:SP500")["categoria"], "indices")

    def test_rss_google(self):
        v = rss("gnews_nasdaq100.xml")
        self.assertGreater(len(v), 20)
        self.assertTrue(all(x["link"].startswith("https://") for x in v))
        reu = next(x for x in v if x["fonte"] == "Reuters")
        self.assertFalse(reu["titolo"].endswith("Reuters"))          # " - Reuters" tolto dal titolo
        self.assertNotIn("\u200b", reu["titolo"])
        self.assertEqual(datetime.fromisoformat(reu["data"]).tzinfo is not None, True)

    def test_rss_yahoo(self):
        v = rss("yahoo_ANT.xml", "Yahoo Finance")
        self.assertGreater(len(v), 10)
        self.assertTrue(all(x["fonte"] == "Yahoo Finance" for x in v))
        self.assertTrue(any("Nasdaq-100" in x["titolo"] for x in v))
        self.assertTrue(all("<" not in x["titolo"] for x in v))

    def test_trimestrali(self):
        rows = ea.parse_trimestrali((D / "alphavantage_earnings.csv").read_text(), {"GOOGL", "HOOD", "META", "ANT"})
        by = {r["ticker"]: r for r in rows}
        self.assertEqual(by["GOOGL"]["data"], "2027-02-03")
        self.assertEqual(by["GOOGL"]["stima_eps"], 3.11)
        self.assertEqual(by["HOOD"]["data"], "2027-02-09")
        self.assertNotIn("ANT", by)                                  # non in calendario: nessuna data inventata
        self.assertNotIn("AAPL", by)                                 # non richiesto

    def test_sec(self):
        sub = json.loads(leggi("sec_submissions_esempio.json"))
        out = ea.parse_sec(sub, "GOOGL", "2026-12-07")
        self.assertEqual([x["form"] for x in out], ["8-K", "S-3ASR", "8-K"])   # Form 4 escluso, 29/10 troppo vecchio
        self.assertEqual(out[2]["tipo_sec"], "trimestrale")
        self.assertIn("risultati trimestrali", out[2]["titolo"])
        self.assertEqual(out[1]["tipo_sec"], "offerta")
        self.assertTrue(out[0]["link"].startswith("https://www.sec.gov/Archives/edgar/data/1652044/000165204426000101/"))


class Date(unittest.TestCase):
    PUB = datetime(2026, 12, 17, 15, tzinfo=UTC)

    def test_forme(self):
        d = lambda t: ea.data_nel_titolo(t, self.PUB)  # noqa: E731
        self.assertEqual(d("Anthropic to join Nasdaq 100 on December 21"), "2026-12-21")
        self.assertEqual(d("Anthropic Joins the Nasdaq-100 on Dec. 21. Here's the Price"), "2026-12-21")
        self.assertEqual(d("X to Join the Nasdaq-100 Index Beginning December 22, 2026"), "2026-12-22")
        self.assertEqual(d("GM Joins the Nasdaq-100 on Monday."), "2026-12-21")
        self.assertEqual(d("Lockup ends Jan. 5"), "2027-01-05")      # gennaio dopo una pubblicazione di dicembre
        self.assertEqual(d("Anthropic joins today"), "2026-12-17")
        self.assertIsNone(d("Stocks decline 5% after the open"))     # "decline 5" non è "Dec 5"
        self.assertIsNone(d("Gains in June 2026 were strong"))
        self.assertIsNone(d("Nessuna data qui"))

    def test_dopo_la_posizione(self):
        t = "Anthropic Joins the Nasdaq-100 Today With About 1 Billion More Shares Free to Sell by Feb. 2"
        self.assertEqual(ea.data_nel_titolo(t, self.PUB), "2026-12-17")
        self.assertEqual(ea.data_nel_titolo(t, self.PUB, t.index("Free")), "2027-02-02")


class EventiIndice(unittest.TestCase):
    def setUp(self):
        self.info = info_base()
        self.alias = ea.alias_di(self.info)

    def ev(self, titolo, data="2026-12-12T10:00:00+00:00"):
        return ea.eventi_indice({"titolo": titolo, "data": data, "fonte": "Test", "link": "https://x"}, self.alias)

    def test_regole(self):
        e = self.ev("Anthropic to join Nasdaq 100 as CoreWeave drops out in annual reshuffle")
        self.assertEqual({(x["ticker"], x["direzione"]) for x in e}, {("ANT", "ingresso"), ("CRWV", "uscita")})
        e = self.ev("Anthropic Stock Replaces CoreWeave in Nasdaq 100's Ironic Twist")
        self.assertEqual({(x["ticker"], x["direzione"]) for x in e}, {("ANT", "ingresso"), ("CRWV", "uscita")})
        e = self.ev("Anthropic to Enter Nasdaq 100, CoreWeave Exit in Index Reshuffle")
        self.assertEqual({(x["ticker"], x["direzione"]) for x in e}, {("ANT", "ingresso"), ("CRWV", "uscita")})
        e = self.ev("Invesco QQQ Is Set to Add Anthropic on Dec. 21.")
        self.assertEqual([(x["ticker"], x["direzione"], x["indice"], x["data"]) for x in e], [("ANT", "ingresso", "NDX", "2026-12-21")])
        e = self.ev("Bloom Energy replaces Molson Coors in S&P 500; shares jump")
        self.assertEqual([(x["ticker"], x["direzione"], x["indice"], x["data"]) for x in e], [("BE", "ingresso", "SPX", None)])

    def test_niente_falsi(self):
        # verbo prima del titolo seguito: SpaceX non "entra" (lo fa Anthropic)
        e = self.ev("Anthropic Joins the Nasdaq-100 on Dec. 21. Here's What Happened When SpaceX Did the Same Thing.")
        self.assertEqual([x["ticker"] for x in e], ["ANT"])
        self.assertEqual(self.ev("Prediction: Micron could join the Nasdaq-100 next year"), [])
        self.assertEqual(self.ev("Replacing NVIDIA! Micron May Become Top Driver of S&P 500 Earnings Growth"), [])
        e = self.ev("CoreWeave Stock Is Down More Than 50% Since Joining the Nasdaq-100. Index Funds Must Sell It by December 21")
        self.assertEqual(e, [])
        self.assertEqual(self.ev("Anthropic soars 12% to close above $2 trillion"), [])       # nessun indice

    def test_campione_nasdaq(self):
        grezzi = [e for v in rss("gnews_nasdaq100.xml") for e in ea.eventi_indice(v, self.alias)]
        controlli = []
        ev = ea.eventi_da_indici(grezzi, self.info, controlli)
        by = {(e["tickers"][0], e["tipo"]): e for e in ev}
        ant = by[("ANT", "indice_ingresso")]
        self.assertEqual((ant["data"], ant["chiusura_fondi"], ant["impatto"]), ("2026-12-21", "2026-12-18", "alto"))
        self.assertGreaterEqual(ant["n_fonti"], 10)
        self.assertEqual(by[("CRWV", "indice_uscita")]["impatto"], "medio")   # solo mercato HL: non prioritario
        self.assertNotIn(("SPCX", "indice_ingresso"), by)

    def test_date_discordi(self):
        g = [{"indice": "NDX", "direzione": "ingresso", "ticker": "ANT", "data": d, "pub": "2026-12-10T00:00:00+00:00",
              "fonte": f, "link": "https://x", "titolo": "t"}
             for d, f in (("2026-12-21", "Reuters"), ("2026-12-21", "CNBC"), ("2026-12-22", "Blog"), (None, "Altro"))]
        controlli = []
        ev = ea.eventi_da_indici(g, self.info, controlli)
        self.assertEqual(ev[0]["data"], "2026-12-21")
        self.assertEqual(ev[0]["fonte"], "Reuters")
        self.assertEqual(len(controlli), 1)
        self.assertIn("date diverse", controlli[0])


class Classificazione(unittest.TestCase):
    def test_livelli(self):
        c = ea.classifica({"titolo": "Anthropic Sinks 10% on Nasdaq-100 Debut as Index Buying Fades"}, ["ANT", "NDX"])
        self.assertEqual((c["tipo"], c["impatto"]), ("indice", "alto"))
        self.assertEqual(c["punteggio"], 8)
        c = ea.classifica({"titolo": "Should You Buy Anthropic Stock Before It Joins the Nasdaq-100 on Dec. 21?"}, ["ANT"])
        self.assertLess(c["punteggio"], 8)
        self.assertIn("articolo d'opinione −2", c["perche"])
        c = ea.classifica({"titolo": "Anthropic Stock: Why Nasdaq 100 Boost Could Fade As More Shares Unlock"}, ["ANT"])
        self.assertIn(c["tipo"], ("indice", "lockup"))
        c = ea.classifica({"titolo": "Robinhood to report Q4 earnings on Feb. 9"}, ["HOOD"])
        self.assertEqual((c["tipo"], c["impatto"]), ("trimestrale", "medio"))
        c = ea.classifica({"titolo": "Claude AI discovered a possible 23rd amino acid", "ticker_feed": "ANT"}, [])
        self.assertEqual((c["tipo"], c["impatto"], c["punteggio"]), ("notizia", "basso", 1))

    def test_doppioni(self):
        a = ea.classifica({"titolo": "Anthropic to join Nasdaq 100 effective Dec. 21; CoreWeave to exit", "link": "https://a",
                           "data": "2026-12-12T10:00:00+00:00", "fonte": "TradingView"}, ["ANT"])
        b = ea.classifica({"titolo": "Anthropic to join Nasdaq 100 effective Dec. 21; CoreWeave to exit", "link": "https://b",
                           "data": "2026-12-12T09:00:00+00:00", "fonte": "Seeking Alpha"}, ["ANT", "CRWV"])
        c = ea.classifica({"titolo": "Anthropic soars 12% to close above $2 trillion market cap", "link": "https://c",
                           "data": "2026-12-12T08:00:00+00:00", "fonte": "CNBC"}, ["ANT"])
        d = ea.classifica({"titolo": "Anthropic is joining the Nasdaq-100. What it means for index fund investors", "link": "https://d",
                           "data": "2026-12-12T07:00:00+00:00", "fonte": "CNBC"}, ["ANT"])
        out = ea.unisci([dict(x, tickers=x["tickers"]) for x in (a, b, c, d)])
        self.assertEqual(len(out), 3)                                  # a+b uniti; c e d restano distinti
        self.assertEqual(out[0]["anche"], ["Seeking Alpha"])
        self.assertEqual(out[0]["tickers"], ["ANT", "CRWV"])
        self.assertFalse(ea.stessa_notizia("Anthropic joins the Nasdaq-100 today", "Anthropic stock sinks on Nasdaq-100 debut"))


class Calendario(unittest.TestCase):
    def test_ribilanciamenti(self):
        r = ea.ribilanciamenti(date(2026, 12, 14))
        self.assertEqual({(e["data"], e["chiusura_fondi"], e["tickers"][0]) for e in r},
                         {("2026-12-21", "2026-12-18", "SPX"), ("2026-12-21", "2026-12-18", "NDX")})
        self.assertIn("Ricostituzione annuale", next(e for e in r if e["tickers"] == ["NDX"])["titolo"])
        self.assertEqual(ea.ribilanciamenti(date(2026, 12, 22)), [])
        m = ea.ribilanciamenti(date(2027, 3, 10))
        self.assertEqual({e["data"] for e in m}, {"2027-03-22"})
        self.assertIn("trimestrale", next(e for e in m if e["tickers"] == ["NDX"])["titolo"])

    def test_giorno_borsa_prima(self):
        self.assertEqual(ea.giorno_borsa_prima(date(2026, 12, 21)), date(2026, 12, 18))
        self.assertEqual(ea.giorno_borsa_prima(date(2026, 12, 23)), date(2026, 12, 22))


class TitoliSeguiti(unittest.TestCase):
    def test_da_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Path(tmp) / "seguiti"
            s.mkdir()
            (s / "elenco.json").write_text(json.dumps([{"indirizzo": "0xaaa", "nome": "Wallet 3"}, {"indirizzo": "0xmanca", "nome": "W"}]))
            (s / "0xaaa.json").write_text(json.dumps({"aggiornato_il": "2026-12-05T15:20:14Z",
                "posizioni": [{"moneta": "xyz:SP500", "lato": "short"}, {"moneta": "BTC", "lato": "long"}],
                "ordini": [{"moneta": "xyz:GOOGL", "lato": "vende"}, {"moneta": "para:DRV", "lato": "compra"}]}))
            seg = ea.leggi_seguiti(Path(tmp))
        self.assertEqual(seg[0]["mercati"], {"xyz:GOOGL": "ordine", "para:DRV": "ordine", "xyz:SP500": "posizione short"})
        info = ea.titoli_seguiti(seg, [{"mercato": "xyz:HOOD", "categoria": "stocks"}, {"mercato": "para:DRV", "categoria": "crypto"}])
        self.assertIn("Wallet 3: posizione short", info["SPX"]["perche"])
        self.assertIn("lista fissa", info["SPX"]["perche"])
        self.assertEqual(info["SPX"]["mercati_hl"], ["xyz:SP500"])
        self.assertTrue(info["GOOGL"]["priorita"])
        self.assertFalse(info["HOOD"]["priorita"])
        self.assertNotIn("DRV", info)
        self.assertNotIn("BTC", info)


class Rete:
    """Rete finta: risponde con i campioni salvati e conta le chiamate."""
    VUOTO = b'<?xml version="1.0"?><rss version="2.0"><channel><title>x</title></channel></rss>'

    def __init__(self, rotte=None):
        self.chiamate = []
        self.rotte = rotte or {}

    def __call__(self, metodo, url, params=None, body=None, ua=ea.UA):
        self.chiamate.append((metodo, url, params, body, ua))
        for k, f in self.rotte.items():
            if k in url + json.dumps(params or {}) + json.dumps(body or {}):
                return f() if callable(f) else f
        if url == ea.HL_URL:
            t = body["type"]
            if t == "perpDexs":
                return leggi("hl_perpDexs.json")
            if t == "meta":
                return leggi(f"hl_meta_{body['dex']}.json")
            return leggi("hl_annotazioni.json")
        if url == ea.GNEWS:
            q = unquote_plus(params["q"])
            if "Nasdaq-100" in q:
                return leggi("gnews_nasdaq100.xml")
            if "S&P 500" in q:
                return leggi("gnews_sp500.xml")
            if '"Anthropic"' in q:
                return leggi("gnews_ANT.xml")
            return self.VUOTO
        if url == ea.YAHOO:
            f = D / f"yahoo_{params['s']}.xml"
            return f.read_bytes() if f.exists() else self.VUOTO
        if url == ea.AV_URL:
            return leggi("alphavantage_earnings.csv")
        if url == ea.SEC_TICKERS:
            return leggi("sec_company_tickers.json")
        if url.startswith("https://data.sec.gov/submissions/CIK0001652044"):
            return leggi("sec_submissions_esempio.json")
        if url.startswith("https://data.sec.gov/"):
            return b'{"cik": "1", "filings": {"recent": {}}}'
        raise AssertionError(f"rete non prevista: {url}")


def cartella_dati(tmp: str) -> Path:
    d = Path(tmp)
    s = d / "seguiti"
    s.mkdir()
    (s / "elenco.json").write_text(json.dumps([{"indirizzo": "0x2", "nome": "Wallet 2"}, {"indirizzo": "0x3", "nome": "Wallet 3"}]))
    (s / "0x2.json").write_text(json.dumps({"aggiornato_il": "2026-12-21T10:00:00Z", "posizioni": [{"moneta": "xyz:ANT", "lato": "short"}]}))
    (s / "0x3.json").write_text(json.dumps({"aggiornato_il": "2026-12-01T10:00:00Z", "posizioni": [
        {"moneta": "xyz:GOOGL", "lato": "short"}, {"moneta": "xyz:HOOD", "lato": "long"}, {"moneta": "xyz:SP500", "lato": "short"}]}))
    return d


NOW = datetime(2026, 12, 21, 16, 0, tzinfo=UTC)


class Giro(unittest.TestCase):
    def test_completo_senza_rete(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = cartella_dati(tmp)
            rete = Rete()
            r = ea.giro(d, now=NOW, get=rete, env={"ALPHAVANTAGE_API_KEY": "chiave"})
            self.assertTrue((d / ea.NOME_FILE).exists())
            for k in ("aggiornato_il", "titoli", "prossimi", "piu_avanti", "notizie", "fonti", "controlli"):
                self.assertIn(k, r)
            json.dumps(r)                                                     # serializzabile nel report
            t = {x["ticker"]: x for x in r["titoli"]}
            self.assertIn("Wallet 2: posizione short", t["ANT"]["perche"])
            self.assertIn("xyz:ANT", t["ANT"]["mercati_hl"])
            self.assertIn("para:ANTH", t["ANT"]["mercati_hl"])
            ant = [e for e in r["prossimi"] if e["tipo"] == "indice_ingresso" and e["tickers"] == ["ANT"]]
            self.assertEqual(len(ant), 1)
            self.assertEqual((ant[0]["data"], ant[0]["impatto"]), ("2026-12-21", "alto"))
            self.assertTrue(any(e["tipo"] == "ribilanciamento" for e in r["prossimi"]))
            self.assertTrue(all(r["prossimi"][i]["data"] <= r["prossimi"][i + 1]["data"] for i in range(len(r["prossimi"]) - 1)))
            self.assertTrue(any(e["tipo"] == "trimestrale" and e["tickers"] == ["GOOGL"] and e["data"] == "2027-02-03"
                                for e in r["piu_avanti"]))
            self.assertTrue(any(e["tipo"] == "lockup" and e["tickers"] == ["ANT"] and e["data"] == "2027-02-02" for e in r["piu_avanti"]))
            self.assertEqual(r["fonti"]["Alpha Vantage (trimestrali)"]["stato"], "ok")
            self.assertEqual(r["fonti"]["SEC EDGAR"]["stato"], "esclusa")
            self.assertTrue(r["notizie"])
            limite = "2026-12-18T16:00:00+00:00"
            self.assertTrue(all(n["data"] >= limite for n in r["notizie"]))   # ultime 72 ore
            self.assertTrue(any("ANT" in n["tickers"] and n["impatto"] == "alto" for n in r["notizie"]))
            self.assertTrue(any("Wallet 3: posizioni ferme" in c for c in r["controlli"]))
            # secondo giro entro l'ora: nessuna nuova richiesta (frequenze rispettate), stesso risultato dalla cache
            n = len(rete.chiamate)
            r2 = ea.giro(d, now=NOW.replace(minute=40), get=rete, env={"ALPHAVANTAGE_API_KEY": "chiave"})
            self.assertEqual(len(rete.chiamate), n)
            self.assertEqual([e["titolo"] for e in r2["prossimi"]], [e["titolo"] for e in r["prossimi"]])

    def test_fonte_rotta_non_ferma(self):
        def rotta():
            raise ConnectionError("giù")
        with tempfile.TemporaryDirectory() as tmp:
            d = cartella_dati(tmp)
            r = ea.giro(d, now=NOW, get=Rete({"perpDexs": rotta, "S&P": rotta, "Yahoo": rotta, "yahoo": rotta}), env={})
            self.assertEqual(r["fonti"]["Hyperliquid (mercati HIP-3)"]["stato"], "errore")
            self.assertEqual(r["fonti"]["Google News (eventi S&P 500)"]["stato"], "errore")
            self.assertEqual(r["fonti"]["Alpha Vantage (trimestrali)"]["stato"], "esclusa")
            self.assertTrue(any("mercati di Hyperliquid non disponibili" in c for c in r["controlli"]))
            self.assertTrue(any(e["tickers"] == ["ANT"] and e["tipo"] == "indice_ingresso" for e in r["prossimi"]))
            # tutto giù: ultimo dato buono dalla cache (nessuna eccezione)
            r2 = ea.giro(d, now=NOW.replace(hour=20), get=Rete({"": rotta}), env={})
            self.assertTrue(any(e["tickers"] == ["ANT"] for e in r2["prossimi"]))
            self.assertEqual(r2["fonti"]["Google News (eventi Nasdaq-100)"]["stato"], "errore")

    def test_alpha_vantage_risposta_non_csv(self):
        avviso = b'{"Information": "Thank you for using Alpha Vantage! Our standard API rate limit is 25 requests per day."}'
        with tempfile.TemporaryDirectory() as tmp:
            r = ea.giro(cartella_dati(tmp), now=NOW, get=Rete({"EARNINGS_CALENDAR": avviso}), env={"ALPHAVANTAGE_API_KEY": "k"})
        self.assertEqual(r["fonti"]["Alpha Vantage (trimestrali)"]["stato"], "errore")
        self.assertFalse([e for e in r["prossimi"] + r["piu_avanti"] if e["tipo"] == "trimestrale"])   # nessuna data inventata

    def test_log_senza_chiave(self):
        self.assertEqual(ea._senza_chiavi("503 for url: https://x/query?function=E&apikey=SEGRETA&h=3"),
                         "503 for url: https://x/query?function=E&apikey=***&h=3")

    def test_sec_solo_con_ua_dichiarato(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = cartella_dati(tmp)
            rete = Rete()
            ea.SEC_PAUSA, pausa = 0, ea.SEC_PAUSA
            try:
                r = ea.giro(d, now=NOW, get=rete, env={"SEC_EDGAR_UA": "Progetto prova contatto@example.invalid"})
            finally:
                ea.SEC_PAUSA = pausa
            sec = [c for c in rete.chiamate if "sec.gov" in c[1]]
            self.assertTrue(sec)
            self.assertTrue(all(c[4] == "Progetto prova contatto@example.invalid" for c in sec))
            self.assertTrue(all(c[4] == ea.UA for c in rete.chiamate if "sec.gov" not in c[1]))
            self.assertEqual(r["fonti"]["SEC EDGAR (documenti)"]["stato"], "ok")
            self.assertTrue(any(n["fonte"] == "SEC EDGAR" and n["tickers"] == ["GOOGL"] for n in r["notizie"]))
        with tempfile.TemporaryDirectory() as tmp:
            rete = Rete()
            ea.giro(cartella_dati(tmp), now=NOW, get=rete, env={})
            self.assertFalse([c for c in rete.chiamate if "sec.gov" in c[1]])


def blocco(**kw):
    e = {"data": "2026-12-21", "ora": "prima dell'apertura", "tipo": "indice_ingresso", "titolo": "ANT entra nel Nasdaq-100",
         "tickers": ["ANT"], "nome": "Anthropic", "indice": "NDX", "impatto": "alto", "fonte": "Reuters",
         "link": "https://www.reuters.com/x?a=1&b=2", "chiusura_fondi": "2026-12-18", "perche": ["Wallet 2: posizione short"]}
    e.update(kw)
    return {"eventi_azioni": {"prossimi": [e]}}


SERA = datetime(2026, 12, 20, 19, 15, tzinfo=UTC)   # 20:15 a Roma, domenica: domani lun 21/12


class AvvisoSera(unittest.TestCase):
    def test_messaggio_e_un_solo_invio(self):
        st, inviati = {}, []
        ok = ea.avviso_sera(blocco(), SERA, st, send=lambda t: inviati.append(t) or 101, env={})
        self.assertTrue(ok)
        self.assertEqual(st[ea.KEY_STATO]["sera"], "2026-12-20")
        self.assertTrue(inviati[0].startswith("📅 <b>Azioni · domani lun 21/12</b>"))
        self.assertIn("<b>ANT</b> (Anthropic) · ingresso nel Nasdaq-100", inviati[0])
        self.assertIn("Wallet 2: posizione short", inviati[0])
        self.assertIn("&amp;b=2", inviati[0])
        self.assertFalse(ea.avviso_sera(blocco(), SERA.replace(minute=50), st, send=lambda t: self.fail("secondo invio"), env={}))
        self.assertEqual(len(inviati), 1)

    def test_finestra_oraria(self):
        for h, m in ((18, 59), (20, 0)):   # 19:59 e 21:00 a Roma (UTC+1 a dicembre)
            self.assertFalse(ea.avviso_sera(blocco(), SERA.replace(hour=h, minute=m), {}, send=lambda t: self.fail(t), env={}))
        self.assertTrue(ea.avviso_sera(blocco(), SERA.replace(hour=19, minute=0), {}, send=lambda t: 1, env={}))
        # ora legale: 20:30 a Roma = 18:30 UTC
        estate = {"eventi_azioni": {"prossimi": [dict(blocco()["eventi_azioni"]["prossimi"][0], data="2027-06-22")]}}
        self.assertTrue(ea.avviso_sera(estate, datetime(2027, 6, 21, 18, 30, tzinfo=UTC), {}, send=lambda t: 1, env={}))

    def test_chiusura_dei_fondi(self):
        inviati = []
        gio = datetime(2026, 12, 17, 19, 30, tzinfo=UTC)
        self.assertTrue(ea.avviso_sera(blocco(), gio, {}, send=lambda t: inviati.append(t) or 1, env={}))
        self.assertIn("domani ven 18/12", inviati[0])
        self.assertIn("domani alla chiusura i fondi indice comprano", inviati[0])
        # la chiusura dei fondi non vale per una trimestrale
        self.assertFalse(ea.avviso_sera(blocco(tipo="trimestrale"), gio, {}, send=lambda t: self.fail(t), env={}))

    def test_nessun_invio(self):
        no = lambda t: self.fail("non deve inviare")  # noqa: E731
        self.assertFalse(ea.avviso_sera(blocco(), SERA, {}, send=no, env={"RADAR_EVENTI_AVVISI": "0"}))
        self.assertFalse(ea.avviso_sera(blocco(impatto="medio"), SERA, {}, send=no, env={}))
        self.assertFalse(ea.avviso_sera(blocco(tipo="ribilanciamento"), SERA, {}, send=no, env={}))
        self.assertFalse(ea.avviso_sera(blocco(data="2026-12-22", chiusura_fondi="2026-12-21"), SERA.replace(day=19), {}, send=no, env={}))
        self.assertFalse(ea.avviso_sera({"eventi_azioni": None}, SERA, {}, send=no, env={}))
        self.assertFalse(ea.avviso_sera({}, SERA, {}, send=no, env={}))
        self.assertFalse(ea.avviso_sera({"eventi_azioni": {"prossimi": []}}, SERA, {}, send=no, env={}))
        self.assertFalse(ea.avviso_sera(blocco(), SERA, None, send=no, env={}))

    def test_invio_fallito_si_riprova(self):
        st = {}
        self.assertFalse(ea.avviso_sera(blocco(), SERA, st, send=lambda t: False, env={}))
        self.assertNotIn(ea.KEY_STATO, st)
        self.assertTrue(ea.avviso_sera(blocco(), SERA.replace(minute=45), st, send=lambda t: True, env={}))

    def test_interruttore_predefinito(self):
        self.assertTrue(ea.avvisi_attivi({}))
        self.assertTrue(ea.avvisi_attivi({"RADAR_EVENTI_AVVISI": "1"}))
        self.assertFalse(ea.avvisi_attivi({"RADAR_EVENTI_AVVISI": "0"}))


class Collegamento(unittest.TestCase):
    def test_giro_orario_protetto(self):
        import inspect

        from radar import cli
        src = inspect.getsource(cli.daily)
        self.assertIn('report["eventi_azioni"] = _soft("eventi e notizie sulle azioni", lambda: mod("eventi_azioni").giro(DATA_DIR, now=_now()))', src)
        self.assertIn('_soft("avviso Telegram degli eventi sulle azioni", lambda: mod("eventi_azioni").avviso_sera(report, _now(), st))', src)
        self.assertIn('_soft("stato dopo l\'avviso degli eventi sulle azioni", _save_state, st)', src)


if __name__ == "__main__":
    unittest.main()
