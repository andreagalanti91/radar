"""Diario dei range (02/01/2027): uscite, rientri, esiti e conti dal vivo. Niente rete."""
import json, unittest
import numpy as np
from radar import diario_range as D, mercati as M
from tests.test_mercati import candele, T0

ORA, G = M.ORA, M.G
ONDA = 100 + 5 * np.sin(np.arange(401) / 8)                     # range 95-105, ultima chiusura circa a metà


def storia(*coda): return candele(np.r_[ONDA, coda], amp=.0005)
def scorri(h, dal=390, **k): return D.scorri("A", h, int(h[dal, 0]), None, M.range_, **k)


class Eventi(unittest.TestCase):
    def test_uscita_con_i_bordi_di_un_ora_prima(self):
        h = storia(98, 93); E, ap = scorri(h); self.assertEqual(len(E), 1); e = E[0]; r = M.range_(h[:-1], float(h[-2, 4]))
        self.assertEqual((e["v"], e["alto"], e["basso"], e["t"], e["px"]), ("sotto", r["alto"], r["basso"], int(h[-1, 0]) + ORA, 93.0)); self.assertIs(ap, e)

    def test_rientro_e_bordo_opposto(self):
        E, ap = scorri(storia(98, 93, 91, 97, 100, 106)); e = E[0]; r = e["r"]; self.assertIsNone(ap); self.assertEqual((r["es"], r["px"]), ("bordo", 97.0)); self.assertAlmostEqual(r["stop"], 91 * .9995)
        self.assertAlmostEqual(r["x"], e["alto"] / 97 - 1 - D.COSTI); self.assertAlmostEqual(r["R"], r["x"] / (1 - r["stop"] / 97))

    def test_stop_vince_nella_stessa_candela(self):
        h = storia(98, 93, 97, 99); h[-1, 2], h[-1, 3] = 120, 80; E, _ = scorri(h); r = E[0]["r"]; self.assertEqual(r["es"], "stop"); self.assertLess(r["x"], 0)

    def test_sopra_e_specchio_di_sotto(self):
        E, _ = scorri(storia(102, 107, 109, 103, 100, 94)); e = E[0]; self.assertEqual((e["v"], e["r"]["es"]), ("sopra", "bordo")); self.assertAlmostEqual(e["r"]["x"], 1 - e["basso"] / 103 - D.COSTI)

    def test_senza_rientro_e_a_tempo(self):
        E, ap = scorri(storia(98, 93, *[90.0] * 168)); self.assertIsNone(E[0]["r"]); self.assertEqual(E[0]["fine"], E[0]["t"] + 168 * ORA)
        E, _ = scorri(storia(98, 93, 97, *[98.0] * 168)); self.assertEqual(E[0]["r"]["es"], "tempo")

    def test_dopo_1_e_7_giorni_nel_verso_dell_uscita(self):
        h = storia(98, 93, *[90.0] * 168); e = scorri(h)[0][0]; D.completa(e, h); self.assertAlmostEqual(e["x1"], 1 - 90 / 93); self.assertAlmostEqual(e["x7"], 1 - 90 / 93); e["x7"] = None; D.completa(e, h[:-1]); self.assertIsNone(e["x7"])

    def test_candela_mancante_niente_evento_inventato(self):
        self.assertEqual(scorri(np.delete(storia(98, 99, 93), -2, 0))[0], [])

    def test_lo_scarto_veloce_non_perde_eventi(self):
        r = np.random.default_rng(4); n = 0
        for k in range(12):
            c = 100 + 4 * np.sin(np.arange(900) / 9) + np.cumsum(r.normal(0, .12, 900)); h = candele(c); E, _ = D.scorri("A", h, int(h[349, 0]), None, M.range_); v = D._oltre
            try: D._oltre = lambda w, c: True; E2, _ = D.scorri("A", h, int(h[349, 0]), None, M.range_)
            finally: D._oltre = v
            self.assertEqual(E, E2); n += len(E)
        self.assertGreater(n, 15)


class DalVivo(unittest.TestCase):
    def gira(self, h, a_passi, elenco=("A",), st=None, da=395):
        st = st if st is not None else {}
        for k in range(da, len(h) + 1, a_passi): D.aggiorna(st, {"A": h[:k]}, int(h[k - 1, 0]) + ORA + 60_000, M.range_, elenco)
        return st

    def test_ora_per_ora_come_in_una_volta(self):
        h = storia(98, 93, 91, 97, 100, 106, *[100.0] * 170); a, b = self.gira(h, 1)["eventi"], D.scorri("A", h, int(h[395, 0]), None, M.range_)[0]; vivi = [e for e in a if e["conta"]]
        self.assertEqual([(e["t"], e["r"] and e["r"]["x"]) for e in vivi], [(e["t"], e["r"] and e["r"]["x"]) for e in b]); self.assertIsNotNone(vivi[0]["x7"]); self.assertEqual(json.loads(json.dumps(a)), a)

    def test_non_conta_cio_che_precede_l_avvio_ne_i_ritardi_ne_chi_e_fuori_elenco(self):
        h = storia(98, 93, 92, 92, 92, 92, 92, 92, 92, 92)
        self.assertEqual([e["conta"] for e in self.gira(h, 1, da=404)["eventi"]], [False])                  # già successa all'avvio
        st = self.gira(h[:402], 1, da=402); D.aggiorna(st, {"A": h}, int(h[-1, 0]) + ORA, M.range_, ("A",)); self.assertEqual([e["conta"] for e in st["eventi"]], [False])   # letta 7 ore dopo
        self.assertEqual([e["conta"] for e in self.gira(h, 1, elenco=())["eventi"]], [False]); self.assertEqual([e["conta"] for e in self.gira(h, 1)["eventi"]], [True])

    def test_moneta_uscita_dall_elenco_si_segue_fino_all_esito(self):
        h = storia(98, 93, 91, 97, 100, 106); st = self.gira(h[:404], 1); viste = []
        D.aggiorna(st, {}, int(h[-1, 0]) + ORA, M.range_, (), lambda n: viste.append(n) or {"A": h}); self.assertEqual(viste, [["A"]]); self.assertEqual(st["eventi"][0]["r"]["es"], "bordo")

    def test_conti_e_vista(self):
        h = storia(98, 93, 91, 97, 100, 106, *[100.0] * 170); st = self.gira(h, 1); v = D.vista(st, int(h[-1, 0]) + ORA, None); self.assertEqual((v["vivo"]["bordo"], v["vivo"]["r"]["su"]), (1, 1)); self.assertEqual(v["eventi"]["A"][0]["v"], "sotto"); self.assertEqual(v["min"], [100, 60])
        self.assertEqual(D.conto([])["r"], {"n": 0, "su": 0, "m": None})


if __name__ == "__main__":
    unittest.main()
