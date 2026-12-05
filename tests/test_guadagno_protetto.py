"""B3 (05/12/2026, decisione dell'utente in stato/DECISIONI-05-12.md): «guadagno protetto» in Oggi e in Posizioni = risultato se il
prezzo tocca lo stop attuale, sul movimento dall'ingresso. Short (ingresso − stop)/ingresso, long (stop − ingresso)/ingresso; negativo =
perdita massima (mai «protetto»). Un solo importo per lo stesso scenario: quello del server all'uscita allo stop (uscite.trail.usd, al netto
delle commissioni stimate) × CapU.k, identico alla riga «Stop automatico» con e senza capitale; se il server non lo ha, solo col capitale
impostato % × esposizione × k, dichiarato «commissioni escluse». Solo visualizzazione: W3.2 non cambia.
O1 (stesso giorno): in Opzioni → «L'opzione aperta» la nota del registro, col capitale impostato, usa il capitale e la quota dell'utente."""
import copy
import unittest

from tests import test_capitale as tc

NOTA = ("ricostruita: prezzo d'ingresso dall'apertura del 16/11 del contratto inverso BTC-USD-261211-65000-P su OKX (0,0425 BTC × 65.286 $); "
        "contratti e spesa ricalcolati sul capitale di W3.2 su BTC (30.000 $, quota 5% = 1.500 $)")


def report(btc_trail=63052.38, eth_trail=2104.95, eth=True, btc_side="short", btc_usd=1001.0, eth_usd=232.0):
    """Dati del 05/12/2026: BTC short da 65.285,70 con stop 63.052,38 (+1.001 $ all'uscita); ETH short da 2.125,33 con stop 2.104,95 (+232 $).
    usd None = importo del server assente."""
    r = copy.deepcopy(tc.REPORT)
    W, E = r["weekly"], r["weekly_eth"]
    W["trail"] = W["uscite"]["trail"]["level"] = btc_trail
    if btc_side == "long":
        W["side"] = W["uscite"]["side"] = "long"
    E["entry_px"] = E["uscite"]["entry_px"] = 2125.33
    E["trail"] = E["uscite"]["trail"]["level"] = eth_trail
    for X, u in ((W, btc_usd), (E, eth_usd)):
        T = X["uscite"]["trail"]
        if u is None:
            T.pop("usd", None)
        else:
            T["usd"], T["esito"] = u, "profitto" if u >= 0 else "perdita"
    if not eth:
        del r["weekly_eth"]
    r["opzioni"]["posizione"]["nota"] = NOTA
    return r


class Browser(tc.Browser):
    REP = report()

    @classmethod
    def setUpClass(cls):
        tc.REPORT, old = cls.REP, tc.REPORT
        try:
            super().setUpClass()
        finally:
            tc.REPORT = old

    # i test della classe madre non si ripetono qui
    test_non_impostato_resta_l_esempio = test_10000_con_70_30 = test_quota_eth_zero = None
    test_opzioni_capitale_insufficiente = test_profilo_salva_e_rilegge_in_locale = test_account_salva_e_legge_user_metadata = None

    def leggi(self, pg):
        pg.goto(pg.url.split("#")[0] + "#posizioni")
        pg.wait_for_timeout(300)
        return (pg.inner_text("#posLine .protQ") if pg.locator("#posLine .protQ").count() else "",
                pg.inner_text("#wkHero").replace("\n", " "), pg.inner_text("#ethCard").replace("\n", " "))

    def stop_usd(self, pg, card):   # importo della riga «Stop automatico» della scheda
        return pg.locator(f"#{card} .psExit .k-row").first.locator(".rv b").inner_text()


class ShortInGuadagno(Browser):
    def test_senza_capitale_importo_del_server(self):
        ctx, pg = self.pagina()
        oggi, btc, eth = self.leggi(pg)
        self.assertIn("Guadagno protetto allo stop: BTC +3,4% (+$1.001) · ETH +1,0% (+$232).", oggi)   # (65.285,70 − 63.052,38)/65.285,70 = 3,42%
        self.assertIn("Vale se lo stop scatta al livello, escluso lo slittamento; importo al netto delle commissioni stimate.", oggi)
        self.assertIn("Guadagno protetto allo stop di $63.052: +3,4% (+$1.001) · vale se lo stop scatta al livello, escluso lo slittamento; importo al netto delle commissioni stimate.", btc)
        self.assertIn("Guadagno protetto allo stop di $2.105: +1,0% (+$232) · vale se lo stop scatta al livello, escluso lo slittamento; importo al netto delle commissioni stimate.", eth)
        self.assertEqual((self.stop_usd(pg, "wkHero"), self.stop_usd(pg, "ethCard")), ("+$1.001", "+$232"))   # stesso importo di «Stop automatico»
        self.assertNotIn("Perdita massima", oggi + btc + eth)
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_con_capitale_stesso_importo_di_stop_automatico(self):
        ctx, pg = self.pagina()
        pg.evaluate("v => window.CapU.set(v)", {"cap": 10000, "btc": 70})
        oggi, btc, eth = self.leggi(pg)
        sb, se = tc.usd(1001 * 7000 / 30000), tc.usd(232 * 3000 / 30000)                       # $234, $23: × capitale dell'utente / del report
        self.assertEqual((self.stop_usd(pg, "wkHero"), self.stop_usd(pg, "ethCard")), ("+" + sb, "+" + se))
        self.assertIn(f"BTC +3,4% (+{sb}) · ETH +1,0% (+{se})", oggi)
        self.assertIn(f"+3,4% (+{sb}) · vale se lo stop scatta al livello, escluso lo slittamento; importo al netto delle commissioni stimate", btc)
        self.assertIn(f"+1,0% (+{se}) · vale se lo stop scatta al livello, escluso lo slittamento; importo al netto delle commissioni stimate", eth)
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_opzioni_nota_sul_capitale_dell_utente(self):
        ctx, pg = self.pagina()
        pg.evaluate('$("opPosM").click()')
        self.assertIn("(30.000 $, quota 5% = 1.500 $)", pg.inner_text("#sheet"))           # senza capitale: com'era
        self.assertNotIn("nell'esempio", pg.inner_text("#sheet"))
        pg.evaluate("v => window.CapU.set(v)", {"cap": 10000, "btc": 70})
        pg.evaluate('$("opPosM").click()')
        s = pg.inner_text("#sheet")
        self.assertIn("ricalcolati sul tuo capitale su BTC (7.000 $, quota 5% = 350 $)", s)
        self.assertNotIn("30.000", s)
        self.assertNotIn("1.500", s)
        self.assertEqual(self.errs, [])
        ctx.close()


class SenzaImportoDelServer(Browser):
    REP = report(btc_usd=None, eth_usd=None)

    def test_senza_capitale_solo_percentuale(self):
        ctx, pg = self.pagina()
        oggi, btc, eth = self.leggi(pg)
        self.assertIn("Guadagno protetto allo stop: BTC +3,4% · ETH +1,0%. Vale se lo stop scatta al livello, esclusi slittamento e commissioni.", oggi)
        self.assertNotIn("$", oggi)
        self.assertIn("Guadagno protetto allo stop di $63.052: +3,4% · vale se lo stop scatta al livello, esclusi slittamento e commissioni.", btc)
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_con_capitale_calcolo_commissioni_escluse(self):
        W, E = self.REP["weekly"], self.REP["weekly_eth"]
        ctx, pg = self.pagina()
        pg.evaluate("v => window.CapU.set(v)", {"cap": 10000, "btc": 70})
        oggi, btc, eth = self.leggi(pg)
        ub = W["notional"] * 7000 / 30000 * (65285.7 - 63052.38) / 65285.7                 # % × esposizione × capitale dell'utente / del report
        ue = E["notional"] * 3000 / 30000 * (2125.33 - 2104.95) / 2125.33
        self.assertIn(f"BTC +3,4% (+{tc.usd(ub)}) · ETH +1,0% (+{tc.usd(ue)}). Vale se lo stop scatta al livello, esclusi slittamento e commissioni.", oggi)
        self.assertIn(f"+3,4% (+{tc.usd(ub)}) · vale se lo stop scatta al livello, esclusi slittamento e commissioni.", btc)
        self.assertEqual(self.errs, [])
        ctx.close()


class StopInPerdita(Browser):
    REP = report(btc_trail=70405.54, btc_usd=-2287.0)                                      # short con lo stop sopra l'ingresso

    def test_perdita_massima_non_protetto(self):
        ctx, pg = self.pagina()
        oggi, btc, eth = self.leggi(pg)
        self.assertIn("Guadagno protetto allo stop: ETH +1,0% (+$232) · Perdita massima allo stop: BTC −7,8% (−$2.287).", oggi)   # (65.285,70 − 70.405,54)/65.285,70
        self.assertIn("Perdita massima allo stop di $70.406: −7,8% (−$2.287)", btc)
        self.assertEqual(self.stop_usd(pg, "wkHero"), "−$2.287")
        self.assertNotIn("protetto", btc)
        self.assertEqual(self.errs, [])
        ctx.close()


class Long(Browser):
    REP = report(btc_trail=70405.54, btc_side="long", btc_usd=2287.0)                      # long: stop sopra l'ingresso = guadagno

    def test_long(self):
        ctx, pg = self.pagina()
        oggi, btc, _ = self.leggi(pg)
        self.assertIn("Guadagno protetto allo stop: BTC +7,8% (+$2.287) · ETH +1,0% (+$232).", oggi)
        self.assertIn("Guadagno protetto allo stop di $70.406: +7,8% (+$2.287)", btc)
        self.assertEqual(self.errs, [])
        ctx.close()


class AssetAssente(Browser):
    REP = report(eth=False)

    def test_solo_btc(self):
        ctx, pg = self.pagina()
        oggi, btc, eth = self.leggi(pg)
        self.assertIn("Guadagno protetto allo stop: BTC +3,4% (+$1.001).", oggi)
        self.assertNotIn("ETH", oggi)
        self.assertNotIn("Guadagno protetto", eth)
        self.assertEqual(self.errs, [])
        ctx.close()


del Browser
if __name__ == "__main__":
    unittest.main()
