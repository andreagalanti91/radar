"""Sentinella dei volumi insoliti (radar/sentinella.py): misure, soglie, pause, messaggio, fonti che mancano. Nessuna rete."""
import json
import math
import os
import subprocess
import tempfile
import textwrap
import time
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from radar import sentinella as S

T0 = 1_790_000_040_000 // 60_000 * 60_000
SG = {"su": {"giallo": 24, "rosso": 70}, "giù": {"giallo": 24, "rosso": 70}, "fermo": 10}
STORIA = {"giallo": {"prosegue": 42, "torna": 39, "grande": 25}, "rosso": {"prosegue": 45, "torna": 51, "grande": 46}, "fermo": {"balzo": 9, "norma": 2}}
SIGMA = .025


def serie(n=10_300, spinta=0.0, volte=1.0, su=5, seme=1):
    """Candele calme (0,01% al minuto, 1 M$); negli ultimi `su` minuti `spinta` (log, totale) e volume × `volte`."""
    r = np.random.default_rng(seme).normal(0, 1e-4, n)
    r[-su:] = spinta / su
    v = np.full(n, 1e6)
    v[-su:] *= volte
    return np.column_stack([T0 + np.arange(n) * 60_000 - (n - 1) * 60_000, 45_000 * np.exp(np.cumsum(r)), v]).astype(float)


class Finta:
    """Rete finta: BTC balza, il resto è calmo; `rotte` = funzioni che danno errore."""
    def __init__(self, spinta=.02, volte=30, q=.7, rotte=(), su=5):
        self.k = {"BTC": serie(spinta=spinta, volte=volte, su=su), "ZEC": serie(seme=2)}
        self.q, self.rotte = q, rotte

    def _v(self, n):
        if n in self.rotte:
            raise RuntimeError("giù")

    def candele(self, a, prima=None):
        self._v("candele")
        k = self.k[a]
        return (k[k[:, 0] < prima][-100:] if prima else k[-300:]).tolist()

    def taker(self, a):
        self._v("taker")
        return {int(t): (self.q * 1e6, 1e6) for t in self.k[a][-16:, 0]}

    def sigma(self, a):
        self._v("sigma")
        return SIGMA

    def book(self, a):
        self._v("book")
        return {"mid": 45_000, "bid": 20e6, "ask": 10e6}

    def oi(self, a):
        self._v("oi")
        return 31_000.0

    def liq(self, a, lato, da):
        self._v("liq")
        return 2.5e6


def sentinella(rete, stato=None, risposta=True):
    msg = []
    s = S.Sentinella({"monete": {"BTC": SG, "ZEC": SG}, "storia": STORIA}, rete, stato, lambda t, **k: (msg.append((t, k)), risposta)[1], lambda *a, **k: None)
    s.k = {a: {x[0]: x for x in k.tolist()} for a, k in rete.k.items()}
    return s, msg


class Misure(unittest.TestCase):
    def test_misura_senza_la_finestra_nella_base(self):
        k = serie(spinta=.02, volte=30)
        t = {int(x): (7.0, 10.0) for x in k[-16:, 0]}
        m = S.misura(k, SIGMA, t)
        self.assertAlmostEqual(m["V5"], 30, places=6)
        self.assertAlmostEqual(m["V15"], (10 + 150) / 15, places=6)
        self.assertAlmostEqual(m["q5"], .7)
        self.assertAlmostEqual(m["z5"], .02 / (SIGMA * math.sqrt(5 / 1440)), places=6)
        self.assertAlmostEqual(S.punteggio(m), m["z5"] * math.sqrt(30), places=5)
        self.assertAlmostEqual(m["r60"], math.log(k[-1, 1] / k[-61, 1]))

    def test_buco_storia_corta_o_niente_volatilita(self):
        k = serie(spinta=.02, volte=30)
        self.assertIsNone(S.misura(np.delete(k, -9, 0), SIGMA))
        self.assertIsNone(S.misura(k[-3000:], SIGMA))
        self.assertIsNone(S.misura(k, None))
        self.assertIsNone(S.misura(k, SIGMA)["q5"])                         # senza lo spot l'avviso resta, manca solo chi spinge

    def test_candela_in_corso_non_gonfia_il_volume(self):
        k = serie()
        k[-1, 2] = 1e5
        self.assertLess(S.misura(k, SIGMA)["V5"], 1)

    def test_livelli_e_verso(self):
        def m(**x):
            return {"V5": 1, "z5": 0, "V15": 1, "z15": 0, **x}
        for x, atteso in ((m(V5=25, z5=16), (1, "rosso", 5)), (m(V5=25, z5=-16, V15=30), (-1, "rosso", 5)), (m(V5=16, z5=-6), (-1, "giallo", 5)), (m(V15=10, z15=-.5), (0, "fermo", 15)),
                          (m(V5=16, z5=5.9), None), (m(V5=1.9, z5=40), None), (m(V5=900, z5=1.4), None), (m(V15=30, z15=1.2), None), (None, None)):
            self.assertEqual(S.livello(x, SG), atteso)

    def test_fasce(self):
        f = S.fasce([["100", "1"], ["99.5", "2"], ["90", "9"]], [["100.2", "1"], ["120", "9"]], .5, 1)
        self.assertAlmostEqual(f["bid"], (100 + 199) * .5)
        self.assertAlmostEqual(f["ask"], 50.1)


class Pause(unittest.TestCase):
    def m(self, z=8, V=16):
        return {"V5": V, "z5": z, "V15": 1, "z15": 5}

    def test_una_volta_ogni_quattro_ore_dallultimo_visto(self):
        st, h = {}, 3_600_000
        self.assertTrue(S.decide(st, "BTC", self.m(), SG, 10 * h))
        self.assertIsNone(S.decide(st, "BTC", self.m(), SG, 13 * h))
        self.assertIsNone(S.decide(st, "BTC", self.m(), SG, 16 * h))      # visto alle 13: alle 16 sono 3 ore
        self.assertTrue(S.decide(st, "BTC", self.m(), SG, 20 * h))

    def test_da_giallo_a_rosso_e_verso_opposto(self):
        st, h = {}, 3_600_000
        S.decide(st, "BTC", self.m(), SG, 10 * h)
        self.assertTrue(S.decide(st, "BTC", self.m(30), SG, 10 * h + 60_000)["sale"])
        self.assertIsNone(S.decide(st, "BTC", self.m(30), SG, 10 * h + 120_000))
        self.assertEqual(S.decide(st, "BTC", self.m(-8), SG, 10 * h + 180_000)["d"], -1)
        self.assertTrue(S.decide(st, "ZEC", self.m(), SG, 10 * h + 180_000))

    def test_fermo_tace_dopo_un_movimento(self):
        f, h, st = {"V5": 9, "z5": .2, "V15": 20, "z15": .1}, 3_600_000, {}
        self.assertEqual(S.decide(st, "BTC", f, SG, 10 * h)["liv"], "fermo")
        self.assertTrue(S.decide(st, "BTC", self.m(), SG, 11 * h))        # poi parte: l'avviso con il verso arriva
        self.assertIsNone(S.decide({"episodi": {"BTC-": {"t": 10 * h, "liv": "giallo"}}}, "BTC", f, SG, 13 * h))


class Giro(unittest.TestCase):
    def test_strappo_messaggio_completo(self):
        st = {"book": {"BTC": [[T0 - i * 300_000, 20e6, 30e6] for i in range(50, 0, -1)]}, "oi": {"BTC": [[T0 - 15 * 60_000, 32_000.0]]}, "partenze": {"ZEC+": T0 - 35 * 60_000}}
        s, msg = sentinella(Finta(), st)
        self.assertEqual([(x["a"], x["d"], x["liv"]) for x in s.passo(T0)], [("BTC", 1, "rosso")])
        t, k = msg[0]
        for x in ("🟢 <b>BTC: strappo in salita, volume insolito</b>", "+2,0% in 5 minuti", "30 volte il normale", "comprano nel 70%", "$20,0M in acquisto (nella norma)", "$10,0M in vendita (metà del normale o meno)",
                  "Posizioni aperte: −3,1% in 15 minuti: gli short stanno chiudendo", "Liquidati short: $2,5M", "ZEC 35 minuti prima", "grande movimento nel 46% dei casi; da qui prosegue nel 45%, torna indietro nel 51%", "non un ingresso"):
            self.assertIn(x, t)
        self.assertFalse(k["disable_notification"])
        self.assertEqual(s.passo(T0 + 20_000), [])

    def test_discesa_silenziosa(self):
        s, msg = sentinella(Finta(-.012, 9, .3))
        self.assertEqual(s.passo(T0)[0]["liv"], "giallo")
        self.assertIn("🔴 <b>BTC: movimento improvviso in discesa, volume insolito</b>", msg[0][0])
        self.assertIn("vendono nel 70%", msg[0][0])
        self.assertIn("Liquidati long", msg[0][0])
        self.assertTrue(msg[0][1]["disable_notification"])

    def test_volume_insolito_a_prezzo_fermo(self):
        s, msg = sentinella(Finta(0, 12, .6, su=15))
        e = s.passo(T0)[0]
        self.assertEqual((e["liv"], e["inviato"], msg), ("fermo", False, []))     # si registra, non si manda
        with mock.patch.dict("os.environ", {"RADAR_SENTINELLA_FERMO": "1"}):
            s, msg = sentinella(Finta(0, 12, .6, su=15))
            self.assertTrue(s.passo(T0)[0]["inviato"])
        self.assertIn("🟡 <b>BTC: volume insolito, prezzo ancora fermo</b>", msg[0][0])
        self.assertIn("nel 9% dei casi; con il mercato agitato allo stesso modo nel 2%", msg[0][0])

    def test_avvisa_solo_le_monete_scelte(self):
        with mock.patch.dict("os.environ", {"RADAR_SENTINELLA_MONETE": "zec"}):
            s, msg = sentinella(Finta())
            self.assertEqual((s.passo(T0), msg), ([], []))
            self.assertIn("BTC+", s.st["partenze"])                        # però sa che BTC è partito
            s.k["ZEC"] = s.k["BTC"]
            s.rete.k["ZEC"] = s.rete.k["BTC"]
            s.passo(T0 + 120_000)
            self.assertIn("Già partite: BTC 2 minuti prima", msg[0][0])

    def test_confluenze_nel_messaggio(self):
        s, msg = sentinella(Finta())
        s.conta = lambda a, d, m, k, ora: [True, True, None, True, False, None, True, None, False]
        s.passo(T0)
        self.assertIn("Confluenze: 4 su 6 (2 senza dati) · prezzo, volume a 5 minuti, volume spot, rottura delle 24 ore", msg[0][0])
        s, msg = sentinella(Finta())
        s.conta = lambda *q: 1 / 0                                         # il conteggio non deve mai fermare l'avviso
        s.passo(T0)
        self.assertEqual(len(msg), 1)
        self.assertNotIn("Confluenze", msg[0][0])

    def test_attivo_su_btc_eth_sol(self):
        sg = json.loads(S.SOGLIE_FILE.read_text())                         # scelta dell'utente del 23/12/2026
        with mock.patch.dict("os.environ", {"RADAR_SENTINELLA_MONETE": ""}):
            self.assertEqual(S.Sentinella(sg, Finta()).avvisa, ["BTC", "ETH", "SOL"])

    def test_articolo_davanti_alle_percentuali(self):
        self.assertEqual([S._nel(x) for x in (8, 11, 80.4, 69, 18, 1)], ["nell'8%", "nell'11%", "nell'80%", "nel 69%", "nel 18%", "nel 1%"])

    def test_calma_nessun_avviso(self):
        s, msg = sentinella(Finta(0, 1, .5))
        self.assertEqual((s.passo(T0), msg), ([], []))

    def test_fonti_mancanti(self):
        s, msg = sentinella(Finta(rotte=("book", "oi", "liq", "taker")))
        self.assertEqual(len(s.passo(T0)), 1)                              # avvisa con ciò che ha
        for x in ("Book", "Posizioni", "Liquidati", "A mercato"):
            self.assertNotIn(x, msg[0][0])
        for r in ("candele", "sigma"):                                     # senza prezzi o volatilità: silenzio
            s, msg = sentinella(Finta(rotte=(r,)))
            self.assertEqual((s.passo(T0), msg), ([], []))

    def test_dati_vecchi(self):
        s, _ = sentinella(Finta())
        self.assertEqual(s.passo(T0 + 10 * 60_000), [])

    def test_ciclo_salva_stato_e_registro(self):
        ora = [T0 / 1000]
        with tempfile.TemporaryDirectory() as d:
            sg = Path(d) / "soglie.json"
            sg.write_text(json.dumps({"monete": {"BTC": SG, "ZEC": SG}}))
            with mock.patch.object(S, "SOGLIE_FILE", sg), mock.patch("builtins.print"):
                S.ciclo(1, Path(d) / "s", True, Finta(), lambda x: ora.__setitem__(0, ora[0] + (x if x > 1 else 0)), lambda: ora[0])
            st = json.loads((Path(d) / "s" / "stato.json").read_text())
            self.assertIn("episodi", st)
            self.assertEqual(len(st["attesa"]), 1)                         # si scrive nel registro solo con l'esito, dopo 4 ore
            self.assertFalse((Path(d) / "s" / "eventi.jsonl").exists())

    def test_esito_dopo_quattro_ore(self):
        s, _ = sentinella(Finta())
        e = s.passo(T0)[0]
        self.assertEqual(s.esiti(T0 + 3 * 3_600_000), [])
        for i in range(1, 245):                                            # sale fino a +2% dopo 2 ore, poi scende a −3%
            s.k["BTC"][T0 + i * 60_000] = [T0 + i * 60_000, e["px"] * math.exp(.02 * i / 120 if i <= 120 else .02 - .05 * (i - 120) / 120), 1e6]
        x = s.esiti(T0 + 4 * 3_600_000 + 120_000)
        self.assertEqual((len(x), x[0]["esito"], s.st["attesa"]), (1, 1, []))
        self.assertAlmostEqual(x[0]["r1h"], .01, places=4)
        self.assertAlmostEqual(x[0]["r4h"], -.03, places=4)
        self.assertAlmostEqual(x[0]["max"], .02, places=4)

    def test_registro_aggiunge_solo_i_nuovi(self):
        with tempfile.TemporaryDirectory() as d, mock.patch("builtins.print"):
            d = Path(d)
            r = [{"a": "BTC", "d": 1, "t": i} for i in range(3)]
            (d / "eventi.jsonl").write_text("".join(json.dumps(x) + "\n" for x in r[:2]))
            S.registro(d, d / "reg.jsonl")
            (d / "eventi.jsonl").write_text("".join(json.dumps(x) + "\n" for x in r[1:]))     # cache ripartita: il vecchio resta
            S.registro(d, d / "reg.jsonl")
            self.assertEqual([json.loads(x) for x in (d / "reg.jsonl").read_text().splitlines()], r)

    def test_storia_riprende_dalle_candele_salvate(self):
        r = Finta()
        r.k["BTC"] = serie(10_600)
        r.n, vera = 0, r.candele
        r.candele = lambda a, prima=None: (setattr(r, "n", r.n + 1), vera(a, prima))[1]
        s, _ = sentinella(r)
        k = r.k["BTC"].tolist()
        for prima, massimo in ((None, 200), (k[-S.BASE_MIN - 245:-30], 2), (k[-5000:-30], 200), (k[-S.BASE_MIN - 245:-3000] + k[-2990:-30], 200)):   # corta o con un buco: si rilegge tutto
            r.n = 0
            s.dorme = lambda x: None
            s.storia("BTC", T0, prima)
            self.assertLessEqual(r.n, massimo)
            self.assertTrue(massimo == 2 or r.n > 90)
            q = s._serie("BTC")
            self.assertTrue((np.diff(q[-S.BASE_MIN:, 0]) == 60_000).all())
            self.assertEqual(q[-1].tolist(), k[-1])

    def _avvio(self, guasti, vecchie=None):
        """Avvio con la storia che fallisce `guasti` volte: (messaggi, candele di BTC salvate, testo del log)."""
        r, ora, n, log = Finta(), [T0 / 1000], [0], []
        vera = r.candele

        def candele(a, prima=None):
            if prima:
                n[0] += 1
                if n[0] <= guasti:
                    raise ConnectionError("rete giù")
            return vera(a, prima)
        r.candele = candele
        with tempfile.TemporaryDirectory() as d:
            sg, c = Path(d) / "soglie.json", Path(d) / "s"
            sg.write_text(json.dumps({"monete": {"BTC": SG, "ZEC": SG}}))
            if vecchie:
                S.scrivi(c / "candele.json", vecchie)
            with mock.patch.object(S, "SOGLIE_FILE", sg), mock.patch("builtins.print", lambda *x, **k: log.append(" ".join(map(str, x)))):
                S.ciclo(2.5, c, True, r, lambda x: ora.__setitem__(0, ora[0] + (x if x > 5 else 0)), lambda: ora[0])
            k = json.loads((c / "candele.json").read_text())["BTC"]
        return [x for x in log if x.startswith("--- messaggio")], k, "\n".join(log)

    def test_un_intoppo_durante_la_storia_non_la_fa_ricominciare(self):
        s, _ = sentinella(r := Finta())
        vera, n = r.candele, [0]

        def candele(a, prima=None):
            n[0] += 1
            if n[0] in (40, 80, 81):
                raise ConnectionError("rete giù")
            return vera(a, prima)
        r.candele, s.dorme = candele, lambda x: None
        s.storia("BTC", T0)
        self.assertLess(n[0], 120)
        self.assertGreater(len(s.k["BTC"]), S.BASE_MIN)

    def test_storia_non_riuscita_allavvio_si_riprova_e_si_dice(self):
        msg, _, log = self._avvio(20)                                      # tutti i tentativi dell'avvio falliti, poi la rete torna
        self.assertEqual(len(msg), 1)
        self.assertIn("BTC senza storia", log)
        self.assertIn("BTC di nuovo coperta", log)

    def test_storia_non_riuscita_non_perde_le_candele_salvate(self):
        k = Finta().k["BTC"].tolist()[-S.BASE_MIN - 100:-400]              # corte: va riletta tutta la storia, e la rete non torna
        _, dopo, _ = self._avvio(10 ** 9, {"BTC": k})
        self.assertGreater(len(dopo), len(k))

    def test_interruttore(self):
        with mock.patch.dict("os.environ", {"RADAR_SENTINELLA": "0"}), mock.patch("builtins.print"), tempfile.TemporaryDirectory() as d:
            self.assertEqual(S.ciclo(1, Path(d) / "s", True, None), 0)
            self.assertFalse((Path(d) / "s").exists())


class Catena(unittest.TestCase):
    """Il pezzo di liqsnap.yml: processo a parte, riparte se cade, si chiude con il passo senza cambiarne l'esito."""
    def _corri(self, finto, coda, **env):
        y = (Path(__file__).resolve().parents[1] / ".github/workflows/liqsnap.yml").read_text()
        pezzo = textwrap.dedent(y[y.index("          sentinella() {"):y.index("          # ora dell'ultimo passaggio del diario non bloccato")]).replace("sleep 30", "sleep 0.2")
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "python").write_text("#!/bin/bash\necho giro >> " + d + "/giri\necho $$ > " + d + "/pid\n" + finto + "\n")
            (Path(d) / "python").chmod(0o755)
            r = subprocess.run(["bash", "-e", "-c", "end=$(( $(date +%s) + 9000 ))\n" + pezzo + coda], env={"PATH": d + ":" + os.environ["PATH"], "SENTINELLA_DIR": d, "RADAR_SENTINELLA": "1", "RADAR_CONFLUENZE": "0", **env}, capture_output=True, text=True, timeout=20)
            giri = len((Path(d) / "giri").read_text().split()) if (Path(d) / "giri").exists() else 0
            vivo = 0
            for _ in range(20 if giri else 0):                            # il segnale può arrivare un attimo dopo; uno zombie è già chiuso
                s = subprocess.run(["ps", "-o", "stat=", "-p", (Path(d) / "pid").read_text().strip()], capture_output=True, text=True).stdout.strip()
                vivo = bool(s) and not s.startswith("Z")
                if not vivo:
                    break
                time.sleep(.1)
        return r.returncode, giri, vivo

    def test_si_chiude_con_il_passo(self):
        self.assertEqual(self._corri("exec sleep 60", "sleep 0.5\nexit 0"), (0, 1, False))
        self.assertEqual(self._corri("exec sleep 60", "sleep 0.5\nexit 1"), (1, 1, False))

    def test_riparte_se_cade_e_si_spegne(self):
        c, giri, _ = self._corri("exit 3", "sleep 1.5\nexit 0")
        self.assertEqual(c, 0)
        self.assertGreater(giri, 2)
        self.assertEqual(self._corri("exit 0", "sleep 0.5\nexit 0", RADAR_SENTINELLA="0"), (0, 0, 0))

    def test_lo_scanner_gira_accanto_con_il_suo_interruttore(self):
        self.assertEqual(self._corri('echo "$3 $4 $5 $6 $7" >&2; exec sleep 60', "sleep 0.5\nexit 0", RADAR_CONFLUENZE="1")[:2], (0, 2))
        self.assertEqual(self._corri("exec sleep 60", "sleep 0.5\nexit 0", RADAR_SENTINELLA="0", RADAR_CONFLUENZE="1"), (0, 1, False))


if __name__ == "__main__":
    unittest.main()
