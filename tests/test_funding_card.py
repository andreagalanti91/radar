"""E2 variante A (05/12/2026): card «Funding e flussi dei futures» in Posizioni da report["funding_ctx"] (radar/funding_ctx.py).
Solo contesto: dice quanto è lontana, domenica, la regola di distribuzione del lato aperto; non cambia W3.2, nessun avviso.
Sei stati + «non disponibile» con il motivo; campo assente (report vecchi) = nessuna card e nessun errore; ETH senza campione
orario né flusso di oggi = «–». Dati: funding_ctx.build sui file congelati di tests/dati_funding_ctx/ (03/12/2026 08:03 UTC) e
funding_ctx.compute sui dati sintetici di tests/test_funding_ctx.py per gli altri stati."""
import copy
import json
import unittest

from radar import funding_ctx as F
from tests import test_capitale as tc
from tests import test_funding_ctx as tf

ROOT = tf.ROOT
FC = F.build(tf.FIX, now="2026-12-03 08:03", verbose=False)
ARGS = {"attiva": ("short", -0.00012, -0.00012, 0.5), "vicina": ("short", -0.00009, -0.00009, 0.5), "lontana": ("short", 0.00005, 0.00005, 0.5),
        "si avvicina": ("short", -0.00004, -0.00008, -0.5), "si allontana": ("short", -0.000085, -0.00005, -0.5),
        "stabile": ("short", -0.00006, -0.00006, -0.5)}
FRASI = {"attiva": "La regola di distribuzione scatterebbe domenica.", "vicina": "La regola di distribuzione è vicina.",
         "lontana": "La regola di distribuzione è lontana.", "si avvicina": "La regola di distribuzione si sta avvicinando.",
         "si allontana": "La regola di distribuzione si sta allontanando.", "stabile": "La regola di distribuzione è a metà strada, ferma."}


def stato(nome):
    side, a, b, pf = ARGS[nome]
    r = F.compute("BTC", side, tf.NOW, **tf.dati(a, b, pf))
    assert r["stato"] == nome, r["stato"]
    return json.loads(json.dumps(r, default=str))


class Browser(tc.Browser):
    REP = dict(copy.deepcopy(tc.REPORT), funding_ctx=json.loads(json.dumps(FC, default=str)))

    @classmethod
    def setUpClass(cls):
        tc.REPORT, old = cls.REP, tc.REPORT
        try:
            super().setUpClass()
        finally:
            tc.REPORT = old

    test_non_impostato_resta_l_esempio = test_10000_con_70_30 = test_quota_eth_zero = None
    test_opzioni_capitale_insufficiente = test_profilo_salva_e_rilegge_in_locale = test_account_salva_e_legge_user_metadata = None

    def apri(self):
        ctx, pg = self.pagina("on/index.html?demo=1#posizioni")
        pg.wait_for_timeout(200)
        return ctx, pg

    def card(self, pg):
        return pg.inner_text("#fsCard").replace("\n", " ")


class ConDati(Browser):
    def test_btc_dati_congelati(self):
        ctx, pg = self.apri()
        self.assertTrue(pg.is_visible("#fsCard"))
        t = self.card(pg)
        for s in ("Funding e flussi dei futures", "dati alle 08:03 UTC del 03/12", "la regola legge domenica 06/12 a fine giornata",
                  "La regola di distribuzione è lontana.", "Per uscire dallo short servono funding medio 7 giorni sotto −0,030% al giorno e flussi in acquisto.",
                  "al giorno · ora +0,018%", "soglia −0,030%", "domenica ≈ +0,016%", "domenica ≈ −0,05σ", "+0,0049%", "47% acquisti", "53% vendite a mercato",
                  "Ultime 24 ore: stima del funding di domenica +0,015% → +0,016% al giorno; stima del flusso −0,10σ → −0,05σ.",
                  "solo contesto: non cambia le regole di W3.2",
                  "Stima per domenica: funding lontano dalla soglia, flussi non dal lato della regola."):
            self.assertIn(s, t)
        self.assertNotIn("Ora: funding", t)          # verifica del sito 05/12: l'esito è sulla stima per domenica, non sul valore di ora
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_eth_valori_mancanti_con_trattino(self):
        ctx, pg = self.apri()
        pg.click('#fsCard .seg button[data-k="ETH"]')
        t = self.card(pg)
        self.assertIn("domenica ≈ +0,021%", t)
        self.assertIn("ultimo orario –", t)                       # ultimo_campione_orario None
        self.assertIn("Futures oggi finora – dato non disponibile", t)   # oggi_parziale_coinalyze None
        self.assertNotIn("NaN", t)
        self.assertNotIn("null", t)
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_sei_stati(self):
        ctx, pg = self.apri()
        for nome, frase in FRASI.items():
            pg.evaluate("x => { R.funding_ctx = { BTC: x }; window.fsDraw(); }", stato(nome))
            t = self.card(pg)
            self.assertIn(frase, t, nome)
            self.assertNotIn("ETH", pg.inner_text("#fsCard header"))
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_non_disponibile_con_motivo(self):
        ctx, pg = self.apri()
        nd = F.non_disponibile("BTC", "funding fermo (ultimo pagamento 8h: 01/12 16:00 UTC)", "short", "2026-12-02 12:00")
        pg.evaluate("x => { R.funding_ctx.BTC = x; window.fsDraw(); }", nd)
        t = self.card(pg)
        self.assertIn("Non disponibile", t)
        self.assertIn("BTC: funding fermo (ultimo pagamento 8h: 01/12 16:00 UTC).", t)
        self.assertNotIn("La regola di distribuzione", t)
        self.assertEqual(self.errs, [])
        ctx.close()


class CampoAssente(Browser):
    REP = copy.deepcopy(tc.REPORT)                                # report vecchio, senza funding_ctx

    def test_nessuna_card(self):
        self.assertNotIn("funding_ctx", self.REP)
        ctx, pg = self.apri()
        self.assertTrue(pg.is_hidden("#fsCard"))
        self.assertEqual(pg.inner_text("#fsCard"), "")
        self.assertTrue(pg.is_visible("#wkHero"))
        self.assertEqual(self.errs, [])
        ctx.close()


class Codice(unittest.TestCase):
    def test_solo_contesto_nessun_avviso(self):
        tpl = (ROOT / "radar" / "dashboard_template.html").read_text()
        self.assertIn('id="fsCard"', tpl)
        self.assertIn("solo contesto: non cambia le regole di W3.2", tpl)
        self.assertNotIn("funding_ctx", (ROOT / "radar" / "telegram.py").read_text())


del Browser
if __name__ == "__main__":
    unittest.main()
