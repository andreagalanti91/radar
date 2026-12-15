"""Wallet seguiti, ordini in attesa (15/12/2026): l'utente non capiva se un ordine apre un long o uno short o riduce una
posizione. radar.seguiti.azioni_ordini dice per ogni ordine cosa farebbe alla posizione della stessa moneta se eseguito."""
import unittest

from radar import seguiti as S


def o(moneta, lato, q, dist, tipo="limite", rs=False, tutta=False, oid=None):
    x = {"moneta": moneta, "lato": lato, "quantita": q, "distanza_pct": dist, "tipo": tipo, "riduce_solo": rs, "oid": oid}
    if tutta:
        x["su_tutta_la_posizione"] = True
    return x


def pos(moneta, monete):
    return {"moneta": moneta, "monete": monete}


class Azioni(unittest.TestCase):
    def test_senza_posizione_apre(self):
        L = S.azioni_ordini([o("ETH", "compra", 2, -5), o("ETH", "vende", 3, 4)], [])
        self.assertEqual([x["azione"] for x in L], ["apre_long", "apre_short"])
        self.assertNotIn("quota_posizione_pct", L[0])

    def test_stesso_verso_aumenta(self):
        L = S.azioni_ordini([o("WLD", "vende", 1000, 20), o("BTC", "compra", 1, -3)], [pos("WLD", -49500), pos("BTC", 10)])
        self.assertEqual([x["azione"] for x in L], ["aumenta_short", "aumenta_long"])
        self.assertEqual(L[0]["posizione_dopo"], -50500)

    def test_scala_riduce_chiude_inverte(self):
        # long da 10 e tre vendite da 4 sopra il prezzo: si incontrano dalla più vicina
        L = [o("BTC", "vende", 4, 12, oid=3), o("BTC", "vende", 4, 5, oid=1), o("BTC", "vende", 4, 8, oid=2)]
        S.azioni_ordini(L, [pos("BTC", 10)])
        a = {x["oid"]: (x["azione"], x.get("quota_posizione_pct"), x["posizione_dopo"]) for x in L}
        self.assertEqual(a[1], ("riduce_long", 40.0, 6))
        self.assertEqual(a[2], ("riduce_long", 66.7, 2))            # 4 dei 6 rimasti
        self.assertEqual(a[3], ("chiude_long_apre_short", 100.0, -2))

    def test_chiusura_esatta_e_short(self):
        L = S.azioni_ordini([o("LIT", "compra", 21000, -10)], [pos("LIT", -21000)])
        self.assertEqual((L[0]["azione"], L[0]["quota_posizione_pct"], L[0]["posizione_dopo"]), ("chiude_short", 100.0, 0))
        L = S.azioni_ordini([o("LIT", "compra", 30000, -10)], [pos("LIT", -21000)])
        self.assertEqual(L[0]["azione"], "chiude_short_apre_long")

    def test_versi_diversi_letti_dalla_posizione_di_ora(self):
        # stop sotto e presa di profitto sopra sullo stesso long: ognuno chiude, non si sommano
        L = S.azioni_ordini([o("BTC", "vende", 10, -8, "stop", rs=True), o("BTC", "vende", 10, 15, "presa di profitto", rs=True)],
                            [pos("BTC", 10)])
        self.assertEqual([(x["azione"], x.get("ruolo")) for x in L], [("chiude_long", "stop_loss"), ("chiude_long", "take_profit")])

    def test_solo_riduzione_non_inverte(self):
        L = S.azioni_ordini([o("ETH", "vende", 50, 6, rs=True)], [pos("ETH", 20)])
        self.assertEqual((L[0]["azione"], L[0]["posizione_dopo"], L[0]["quota_posizione_pct"]), ("chiude_long", 0, 100.0))
        L = S.azioni_ordini([o("ETH", "vende", 5, 6, rs=True)], [pos("ETH", 20)])
        self.assertEqual((L[0]["azione"], L[0]["quota_posizione_pct"]), ("riduce_long", 25.0))
        L = S.azioni_ordini([o("ETH", "vende", 5, 6, rs=True)], [])                   # niente da ridurre
        self.assertEqual(L[0]["azione"], "nessun_effetto")

    def test_stop_su_tutta_la_posizione_e_stop_d_ingresso(self):
        L = S.azioni_ordini([o("xyz:SILVER", "compra", 0, 9, "stop", rs=True, tutta=True)], [pos("xyz:SILVER", -300)])
        self.assertEqual((L[0]["azione"], L[0]["ruolo"], L[0]["quota_posizione_pct"]), ("chiude_short", "stop_loss", 100.0))
        L = S.azioni_ordini([o("SOL", "compra", 10, 4, "stop")], [])                   # stop che apre: non è uno stop loss
        self.assertEqual(L[0]["azione"], "apre_long")
        self.assertNotIn("ruolo", L[0])

    def test_acquisti_e_vendite_nello_stesso_verso_in_sequenza(self):
        # prezzo che scende: prima l'acquisto più vicino (long da 10 a 14), poi lo stop da 10 riduce, non chiude
        L = S.azioni_ordini([o("BTC", "vende", 10, -8, "stop", rs=True, oid=2), o("BTC", "compra", 4, -6.8, oid=1)], [pos("BTC", 10)])
        a = {x["oid"]: (x["azione"], x.get("quota_posizione_pct"), x["posizione_dopo"], x.get("ruolo")) for x in L}
        self.assertEqual(a[1], ("aumenta_long", None, 14, None))
        self.assertEqual(a[2], ("riduce_long", 71.4, 4, "stop_loss"))

    def test_tutte_le_azioni_note(self):
        L = S.azioni_ordini([o("A", "compra", 1, None), o("A", "compra", 1, None)], [pos("A", -1)])
        self.assertEqual([x["azione"] for x in L], ["chiude_short", "chiude_short"])   # senza prezzo: ognuno dalla posizione di ora
        self.assertTrue(all(x["azione"] in S.AZIONI for x in L))



class Pagina(unittest.TestCase):
    def test_etichette_per_ogni_azione(self):
        from pathlib import Path
        js = (Path(__file__).resolve().parents[1] / "radar" / "pages" / "seguiti.js").read_text()
        for a in S.AZIONI:
            self.assertRegex(js, rf"\b{a}: \[\"", a)                    # ogni azione ha etichetta, freccia e colore
        for k in ("azione", "quota_posizione_pct", "posizione_dopo", "ruolo", "della posizione", "Posizione ora", "Stop loss", "Take profit"):
            self.assertIn(k, js, k)


if __name__ == "__main__":
    unittest.main()
