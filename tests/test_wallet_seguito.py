"""Un solo wallet seguito (22/12/2026, utente: «mantieni solo wallet 3 → rename → Wallet seguito»): Wallet 1 e 2 restano nella raccolta
dei dati ma portano "seguito": false in data/seguiti/elenco.json, quindi niente avvisi, niente proposte, niente Notizie."""
import json
import tempfile
import unittest
from pathlib import Path

from radar import eventi_azioni as ea
from radar import seguiti as SG
from radar import seguiti_avvisi as S
from radar import seguiti_check as C
from tests.test_seguiti_avvisi import A, B, ENV_V, H, T0, FintaApi, Invii, doc, pos
from tests.test_seguiti_check import ORA

RADICE = Path(__file__).resolve().parents[1]
W3 = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352"


class Elenco(unittest.TestCase):
    def test_solo_wallet_3_seguito_e_rinominato(self):
        el = json.loads((RADICE / "data" / "seguiti" / "elenco.json").read_text(encoding="utf-8"))
        self.assertEqual([(v["indirizzo"], v["nome"]) for v in el if SG.seguito(v)], [(W3, "Wallet seguito")])
        self.assertEqual(len(el), 4)                       # gli altri restano raccolti: riattivabili senza buchi nello storico
        # 23/12/2026 («Si seguiamo»): 0x99b8… è solo osservato, cioè mostrato in CopyTrading con una nota, senza avvisi né Notizie
        self.assertEqual([(v["nome"], v["seguito"], bool(v["nota"])) for v in el if v.get("mostra")], [("Wallet osservato", False, True)])

    def test_nome_di_riserva_nella_pagina_e_nel_grafico(self):
        for f in ("seguiti.js", "grafico_famiglie.js"):
            js = (RADICE / "radar" / "pages" / f).read_text(encoding="utf-8")
            self.assertIn('"Wallet seguito"', js)
            self.assertNotIn('"Wallet 3"', js)


class Avvisi(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)
        (self.d / "elenco.json").write_text(json.dumps([{"indirizzo": A, "nome": "Wallet seguito"}, {"indirizzo": B, "nome": "Wallet 1", "seguito": False}]))

    def giro(self, p, ora, inv):
        for a in (A, B):
            (self.d / f"{a}.json").write_text(json.dumps(doc(p, ora)))
        return S.esegui(self.d, ora, inv, env={"RADAR_AVVISI_VELOCI": "0"}, log=lambda *_: None)

    def test_movimenti_orari_solo_del_wallet_seguito(self):
        inv = Invii()
        self.giro([], T0, inv)
        st = self.giro([pos("BTC", 5_000_000)], T0 + H, inv)
        self.assertEqual(len(inv.testi), 1)
        self.assertIn("Wallet seguito · apre LONG BTC", inv.testi[0])
        self.assertIn("BTC", st["wallet"][B]["posizioni"])  # la fotografia va avanti: riattivandolo non arrivano movimenti vecchi

    def test_avvisi_veloci_anche_se_l_indirizzo_e_impostato(self):
        (self.d / "elenco.json").write_text(json.dumps([{"indirizzo": A, "nome": "Wallet 1", "seguito": False}]))
        api, inv = FintaApi(), Invii()
        for t, q in ((T0, 0.0), (T0 + 90_000, 5000.0)):
            api.pos = {"SOL": (q, 120, 125)} if q else {}
            S.esegui_veloce(self.d, t, api, inv, env=ENV_V, log=lambda *_: None)
        self.assertEqual(inv.testi, [])

    def test_controllo_giornaliero_ignora_i_non_seguiti(self):
        w = lambda s: {"stato": C.NON_VALIDO, "motivo": "calo", "nome": "W", "indirizzo": "x", "seguito": s}
        prec = {"telegram": {"stati_avvisati": {"0xa": C.VALIDO, "0xb": C.VALIDO}}}
        d = {"wallet": {"0xa": w(True), "0xb": w(False)}, "proposte": [{"id": "p", "per": "0xb", "candidati": []}]}
        dec = C.da_avvisare(d, prec, ORA)
        self.assertEqual((dec["cambi"], dec["proposte"]), (["0xa"], []))
        self.assertFalse(C.da_avvisare({**d, "wallet": {"0xb": w(False)}}, prec, ORA)["invia"])
        self.assertFalse(C.serve_proposta(w(False), [], "2026-12-22"))
        self.assertTrue(C.serve_proposta(w(True), [], "2026-12-22"))

    def test_notizie_sulle_azioni(self):
        s = self.d / "seguiti"
        s.mkdir()
        (s / "elenco.json").write_text((self.d / "elenco.json").read_text())
        for a in (A, B):
            (s / f"{a}.json").write_text(json.dumps({"posizioni": [{"moneta": "xyz:HOOD", "lato": "long"}], "ordini": []}))
        self.assertEqual([x["nome"] for x in ea.leggi_seguiti(self.d)], ["Wallet seguito"])


if __name__ == "__main__":
    unittest.main()
