"""Trader di pump.fun in CopyTrading (23/12/2026, Devetronix): conto delle operazioni, lettura delle sole novità, pubblicazione."""
import json
import tempfile
import unittest
from pathlib import Path

from radar import dashboard
from radar import pumpfun as P

ROOT = Path(__file__).resolve().parents[1]
DATI = ROOT / "data" / "seguiti"
A = "QuANTFune1xdA7BR7Pcfq9HQN7GwRjobHQ51ek8TBcb"
T0 = P._t("2026-12-20T10:00:00.000Z")


def op(i, sec, compra, moneta, q, usd, tx=None):
    return {"tx": tx or f"tx{i}", "isBuy": compra, "timestamp": P._iso(T0 + sec).replace("Z", ".000Z"), "amountUsd": usd, "baseAmount": q,
            "priceUsd": usd / q if q else 0, "mint": moneta, "slotIndexId": f"{i:026d}"}


class Conto(unittest.TestCase):
    def test_guadagno_perdita_e_fasce(self):
        st = P.applica(P.vuoto(), [op(1, 0, True, "A", 100, 100), op(2, 60, False, "A", 50, 150), op(3, 7200, False, "A", 50, 100),
                                   op(4, 10, True, "B", 10, 50), op(5, 70, False, "B", 10, 40)], {"A": "ALFA"})
        att_a, att_b = 250 * (1 - P.C_VEN) - 100 * (1 + P.C_ACQ), 40 * (1 - P.C_VEN) - 50 * (1 + P.C_ACQ)
        self.assertAlmostEqual(st["giorni"]["2026-12-20"][3], att_a + att_b, 6)
        self.assertAlmostEqual(st["giorni"]["2026-12-20"][2], 150 - 10, 6)
        self.assertEqual([st["fasce"][k][0] for k in ("perdita", "sotto_doppio", "doppio")], [1, 0, 1])
        self.assertEqual((st["durate"]["oltre"][0], st["durate"]["3m"][0]), (1, 1))
        self.assertEqual((st["aperte"], st["migliori"][0]["s"], len(st["grandi"])), ({}, "ALFA", 1))

    def test_incasso_in_un_altra_moneta_contato_una_volta(self):
        """Vendita di A da 100 $ pagata metà in SOL e metà in B (acquisto a valore zero nella stessa transazione): B costa 50, non zero."""
        st = P.applica(P.vuoto(), [op(1, 0, True, "A", 10, 80), op(2, 5, False, "A", 10, 100, "x"), op(3, 5, True, "B", 5, 0, "x"), op(4, 60, False, "B", 5, 50)])
        self.assertAlmostEqual(st["giorni"]["2026-12-20"][2], 20, 6)

    def test_vendita_senza_acquisto_fuori_dal_guadagno(self):
        st = P.applica(P.vuoto(), [op(1, 0, False, "A", 10, 500), op(2, 1, True, "B", 10, 10), op(3, 2, False, "B", 20, 40)])
        self.assertAlmostEqual(st["senza"], 520, 6)
        self.assertAlmostEqual(st["giorni"]["2026-12-20"][2], 10, 6)

    def test_a_pezzi_come_tutto_insieme(self):
        import random
        rng, L = random.Random(4), []
        for i in range(600):
            L.append(op(i, i * 40, rng.random() < .5, f"M{rng.randrange(40)}", rng.uniform(1, 90), rng.uniform(1, 90)))
        intero, pezzi = P.applica(P.vuoto(), L), P.vuoto()
        for i in range(0, 600, 37):
            pezzi = json.loads(json.dumps(P.applica(pezzi, L[i:i + 37])))
        self.assertEqual(json.loads(json.dumps(intero)), pezzi)

    def test_moneta_abbandonata_e_una_perdita(self):
        st = P.applica(P.vuoto(), [op(1, 0, True, "A", 10, 60)])
        P.abbandonate(st, T0 + P.ABBANDONO - 5)
        self.assertIn("A", st["aperte"])
        P.abbandonate(st, T0 + P.ABBANDONO + 5)
        self.assertEqual((st["aperte"], st["fasce"]["perdita"][0]), ({}, 1))
        self.assertAlmostEqual(st["giorni"]["2026-12-20"][3], -60 * (1 + P.C_ACQ), 6)


class Lettura(unittest.TestCase):
    def setUp(self):
        self.L = [op(i, i * 10, i % 2 == 0, "A", 10, 10) for i in range(50)]

    def leggi(self, passo=7, taglio=None):
        R = self.L[::-1]

        def f(utente, cur):
            i = int(cur or 0)
            return {"trades": R[i:i + passo], "coins": [{"mint": "A", "symbol": "ALFA"}], "nextCursor": str(i + passo) if i + passo < (taglio or len(R)) else None}
        return f

    def test_solo_le_nuove_in_ordine(self):
        u = self.L[20]
        ops, nomi = P.nuove("u", [u["timestamp"], u["slotIndexId"]], T0 + 10_000, self.leggi())
        self.assertEqual(ops, self.L[21:])
        self.assertEqual(nomi, {"A": "ALFA"})
        u = self.L[-1]
        self.assertEqual(P.nuove("u", [u["timestamp"], u["slotIndexId"]], T0 + 10_000, self.leggi())[0], [])

    def test_le_ultimissime_al_giro_dopo(self):
        u = self.L[20]
        ops, _ = P.nuove("u", [u["timestamp"], u["slotIndexId"]], T0 + 490 + 30, self.leggi())
        self.assertEqual(ops[-1], self.L[46])                          # le altre hanno meno di 60 s

    def test_buco_o_rete_non_toccano_i_file(self):
        with tempfile.TemporaryDirectory() as t:
            d = Path(t)
            (d / "pump.json").write_text(json.dumps([{"indirizzo": "X", "utente": "u", "nome": "N"}]))
            st = P.applica(P.vuoto(), self.L[:21])
            P._scrivi(d / "X_stato.json", st)
            prima = (d / "X_stato.json").read_bytes()

            def rotta(*_):
                raise OSError("rete")
            for f in (self.leggi(taglio=14), rotta, lambda *_: {}):
                self.assertEqual(P.aggiorna(d, T0 + 10_000, f, lambda *_: None), 1)
                self.assertEqual((d / "X_stato.json").read_bytes(), prima)
                self.assertFalse((d / "X.json").exists())
            self.assertEqual(P.aggiorna(d, T0 + 10_000, self.leggi(), lambda *_: None), 0)
            self.assertEqual(json.loads((d / "X.json").read_text())["n_operazioni"], 50)


class Dati(unittest.TestCase):
    def test_file_nel_repository(self):
        v = json.loads((DATI / "pump.json").read_text())
        self.assertEqual([(x["indirizzo"], x["nome"], x["tipo"]) for x in v], [(A, "Devetronix", "pump")])
        d, st = (json.loads((DATI / f"{A}{x}.json").read_text()) for x in ("", "_stato"))
        self.assertGreaterEqual(d["n_operazioni"], 31_971)
        self.assertEqual(st["n"], d["n_operazioni"])
        g = {x[0]: x for x in d["giorni"]}
        dic = sum(g[f"2026-12-{i:02d}"][4] for i in range(1, 23))
        self.assertAlmostEqual(dic, 22_918, delta=400)                # monete abbandonate possono ancora toglierne; calcolo a parte del 23/12; il calendario del sito dice 27.523
        self.assertTrue(dic < 27_523 < sum(g[f"2026-12-{i:02d}"][3] for i in range(1, 23)))

    def test_pubblicazione_senza_stato_ne_utente(self):
        with tempfile.TemporaryDirectory() as t:
            self.assertTrue(dashboard.pubblica_seguiti(Path(t)))
            c = Path(t) / "seguiti"
            v = json.loads((c / "pump.json").read_text())
            self.assertEqual([x["indirizzo"] for x in v], [A])
            self.assertNotIn("utente", v[0])
            self.assertTrue((c / f"{A}.json").is_file())
            self.assertFalse((c / f"{A}_stato.json").exists())

    def test_non_entra_negli_elenchi_di_hyperliquid(self):
        self.assertNotIn(A.lower(), (DATI / "elenco.json").read_text().lower())
        wf = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
        self.assertIn("timeout 45 python -m radar.pumpfun || echo", wf)


if __name__ == "__main__":
    unittest.main()
