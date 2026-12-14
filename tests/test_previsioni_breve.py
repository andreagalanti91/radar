"""Registro delle previsioni di breve (radar/previsioni_breve.py). Dal 14/12/2026 la fonte "alc" è dismessa (fuori da FONTI,
lezione 147): i test della logica degli esiti la rimettono in FONTI solo per la durata del test (Base); TestFonteAlcDismessa
controlla che il giro vero non registri più previsioni ALC e non le mostri nel riepilogo."""
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from radar import previsioni_breve as pb

T0 = 1_797_000_000 - 1_797_000_000 % 10800      # inizio di una finestra di 3 ore (multiplo di 900)
B = 900


def candele(t_start, n, prezzi=None, alto=0.0, basso=0.0):
    """n candele 15m da t_start: chiusura = prezzi[i] (o 100), massimo/minimo = chiusura ± alto/basso."""
    out = []
    for i in range(n):
        c = prezzi[i] if prezzi else 100.0
        out.append([t_start + i * B, c, c + alto, c - basso, c, 1.0])
    return out


def alc_report(t_last, close=100.0, atr=4.0, bias_dir=1, percorso=True, cand=None, asset="BTC", sweep=None):
    """report["alc"] minimo: ultima candela chiusa aperta a t_last, bias e percorso."""
    X = {"ok": True, "t": t_last, "close": close, "atr": atr, "candele": cand if cand is not None else candele(t_last - 479 * B, 480, alto=.1, basso=.1),
         "bias": {"dir": bias_dir, "score": 40.0 * bias_dir, "forte": False, "p_up": .7 if bias_dir == 1 else .3 if bias_dir == -1 else .55},
         "percorso": {"dir": 1, "target": close + 8.0, "sweep": sweep, "n1": 6 if sweep else 0, "n2": 10, "ore": 4.0} if percorso else None}
    return {"alc": {"cone_k": .5, "asset": {asset: X}}}


class Base(unittest.TestCase):
    """Fonte "alc" rimessa in FONTI per il test: la logica degli esiti (direzione, percorso, cono) resta da provare."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self._fonti = mock.patch.dict(pb.FONTI, {"alc": pb.da_alc})
        self._fonti.start()

    def tearDown(self):
        self._fonti.stop()
        self.tmp.cleanup()

    def reg(self):
        return json.loads((self.d / pb.FILE).read_text())

    def primi(self):
        """Esiti delle previsioni della prima finestra (t0 = T0), per tipo."""
        return {r["tipo"]: r["esito"] for r in self.reg()["previsioni"] if r["t0"] == T0}


class TestRegistrazione(Base):
    def test_una_sola_volta_per_finestra(self):
        rep = alc_report(T0 - B)
        out = pb.giro(rep, self.d, T0 + 60)
        self.assertEqual(out["nuove"], 3)                                  # direzione, percorso, cono
        self.assertEqual({r["tipo"] for r in self.reg()["previsioni"]}, {"direzione", "percorso", "cono"})
        self.assertEqual(pb.giro(rep, self.d, T0 + 300)["nuove"], 0)      # stesso giro ripetuto
        rep2 = alc_report(T0 + 3 * B)                                      # un'ora dopo: stessa finestra di 3 ore
        self.assertEqual(pb.giro(rep2, self.d, T0 + 4 * B + 60)["nuove"], 0)
        rep3 = alc_report(T0 + 11 * B)                                     # 3 ore dopo: finestra nuova
        self.assertEqual(pb.giro(rep3, self.d, T0 + 12 * B + 60)["nuove"], 3)
        ids = [r["id"] for r in self.reg()["previsioni"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_finestra_consumata_anche_se_neutrale(self):
        """Campionamento fisso (PREREG): un Bias neutrale non sposta la previsione all'ora dopo."""
        pb.giro(alc_report(T0 - B, bias_dir=0, percorso=False), self.d, T0 + 60)
        self.assertEqual(pb.giro(alc_report(T0 + 3 * B), self.d, T0 + 4 * B + 60)["nuove"], 0)

    def test_struttura_fonte(self):
        pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        R = self.reg()
        for r in R["previsioni"]:
            self.assertEqual(r["fonte"], "alc")
            self.assertTrue(r["id"].startswith("alc|BTC|"))
            for k in ("asset", "tipo", "oriz", "t0", "prezzo", "scad", "esito"):
                self.assertIn(k, r)
        self.assertIn("alc|BTC", R["finestre"])
        d = next(r for r in R["previsioni"] if r["tipo"] == "direzione")
        self.assertEqual((d["t0"], d["scad"], d["dir"], d["soglia"]), (T0, T0 + 12 * B, 1, 1.0))   # 3 ore, 0,25 ATR

    def test_fonte_nuova_senza_cambi(self):
        """Una fonte in più (FONTI) usa lo stesso registro, gli stessi esiti e lo stesso riepilogo."""
        def nuova(report, now_s):
            return [{"asset": "BTC", "t0": T0, "finestra": 3600, "previsioni": [
                {"tipo": "direzione", "oriz": "1h", "prezzo": 100.0, "scad": T0 + 4 * B, "dir": -1, "soglia": .5},
                {"tipo": "cono", "oriz": "4h", "prezzo": 100.0, "scad": T0 + 16 * B, "lo": 95.0, "hi": 105.0}]}]
        vecchie = dict(pb.FONTI)
        pb.FONTI["nuova"] = nuova
        try:
            pb.giro(alc_report(T0 - B), self.d, T0 + 60)
            prezzi = [100.0] * 3 + [99.0] + [100.0] * 20
            rep = alc_report(T0 + 23 * B, cand=candele(T0, 24, prezzi, alto=.1, basso=.1))
            out = pb.giro(rep, self.d, T0 + 24 * B + 1)
        finally:
            pb.FONTI.clear()
            pb.FONTI.update(vecchie)
        s = out["riepilogo"]["nuova"]["BTC"]
        self.assertEqual(s["direzione"]["1h"]["tot"]["ok"], 1)                 # −1 % in un'ora: giusta (dir −1)
        self.assertEqual(s["cono"]["4h"]["tot"]["ok"], 1)
        self.assertIn("alc", out["riepilogo"])

    def test_dati_mancanti(self):
        for rep in ({}, None, {"alc": None}, {"alc": {"asset": {"BTC": {"ok": False, "note": ["x"]}}}},
                    {"alc": {"asset": {"BTC": {"ok": True, "t": None, "close": 1, "atr": 1}}}}):
            out = pb.giro(rep, self.d, T0)
            self.assertEqual(out["nuove"], 0)
            self.assertEqual(out["riepilogo"], {})
        self.assertFalse((self.d / pb.FILE).exists())                          # niente da scrivere
        pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        out = pb.giro({}, self.d, T0 + 20 * B)                                  # ALC giù: esiti rimandati, nessun errore
        self.assertIn("candele del giro non disponibili: esiti rimandati", out["note"])
        self.assertTrue(all(r["esito"] is None for r in self.reg()["previsioni"]))

    def test_registro_illeggibile_messo_da_parte(self):
        (self.d / pb.FILE).write_text("{tronc")
        pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        self.assertTrue((self.d / (pb.FILE + ".illeggibile")).exists())
        self.assertEqual(len(self.reg()["previsioni"]), 3)

    def test_previsione_vecchia_non_registrata(self):
        self.assertEqual(pb.giro(alc_report(T0 - B), self.d, T0 + pb.MAX_RITARDO + 1)["nuove"], 0)


class TestEsiti(Base):
    def esito(self, prezzi, tipo="direzione", alto=.1, basso=.1, bias_dir=1, sweep=None, n=None, now=None):
        pb.giro(alc_report(T0 - B, bias_dir=bias_dir, sweep=sweep), self.d, T0 + 60)
        n = n or len(prezzi)
        rep = alc_report(T0 + (n - 1) * B, cand=candele(T0, n, prezzi, alto, basso))
        pb.giro(rep, self.d, now or T0 + n * B)
        return next(r for r in self.reg()["previsioni"] if r["tipo"] == tipo and r["t0"] == T0)

    def test_giusta_sbagliata_piatta(self):
        self.assertEqual(self.esito([100.0] * 11 + [102.0])["esito"], "giusta")
        self.tearDown(); self.setUp()
        self.assertEqual(self.esito([100.0] * 11 + [98.0])["esito"], "sbagliata")
        self.tearDown(); self.setUp()
        self.assertEqual(self.esito([100.0] * 11 + [100.9])["esito"], "piatta")      # 0,9 < 0,25 × 4
        self.tearDown(); self.setUp()
        r = self.esito([100.0] * 11 + [98.0], bias_dir=-1)
        self.assertEqual((r["esito"], r["p_esito"], r["t_esito"]), ("giusta", 98.0, T0 + 12 * B))

    def test_nessun_look_ahead(self):
        """La candela della scadenza non ancora chiusa a now non si usa, anche se è nei dati."""
        pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        rep = alc_report(T0 + 11 * B, cand=candele(T0, 12, [100.0] * 11 + [110.0]))
        pb.giro(rep, self.d, T0 + 12 * B - 1)
        self.assertEqual(self.primi(), {"direzione": None, "percorso": None, "cono": None})
        p = next(r for r in self.reg()["previsioni"] if r["tipo"] == "percorso")
        self.assertIsNone(p["esito"])                                            # target 108 toccato solo nella candela aperta
        self.assertEqual(p["fino"], T0 + 10 * B)
        pb.giro(rep, self.d, T0 + 12 * B)
        self.assertEqual(self.primi(), {"direzione": "giusta", "percorso": "toccato", "cono": "dentro"})   # cono 101,1–114,9

    def test_candele_prima_della_previsione_ignorate(self):
        pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        cand = candele(T0 - 20 * B, 20, [120.0] * 20, alto=1, basso=1) + candele(T0, 12, [100.0] * 12, alto=.1, basso=.1)
        pb.giro(alc_report(T0 + 11 * B, cand=cand), self.d, T0 + 12 * B)
        self.assertEqual(self.primi(), {"direzione": "piatta", "percorso": None, "cono": "fuori"})

    def test_target_toccato_invalidato_scaduto(self):
        # target 108, invalidazione 92 (scenario opposto alla stessa distanza), scadenza 1,5 × 10 = 15 candele
        r = self.esito([100.0] * 5 + [108.5] + [100.0] * 6, tipo="percorso")
        self.assertEqual((r["esito"], r["t_esito"], r["p_esito"], r["inv"]), ("toccato", T0 + 6 * B, 108.0, 92.0))
        self.tearDown(); self.setUp()
        r = self.esito([100.0] * 5 + [91.0] + [109.0] * 6, tipo="percorso")
        self.assertEqual(r["esito"], "invalidato")
        self.tearDown(); self.setUp()
        r = self.esito([100.0] * 12, alto=8.5, basso=8.5, tipo="percorso")           # stessa candela: prudente
        self.assertEqual(r["esito"], "invalidato")
        self.tearDown(); self.setUp()
        r = self.esito([100.0] * 15, tipo="percorso")
        self.assertEqual((r["esito"], r["t_esito"], r["p_esito"]), ("scaduto", T0 + 15 * B, 100.0))
        self.tearDown(); self.setUp()
        r = self.esito([100.0] * 14, tipo="percorso")
        self.assertIsNone(r["esito"])

    def test_invalidazione_oltre_lo_sweep(self):
        """Percorso con sweep contrario a 96 (dist 4) e target a 108 (dist 8): l'invalidazione resta lo scenario opposto (92);
        con sweep a 90 diventa mezzo ATR oltre lo sweep (88)."""
        r = self.esito([100.0] * 12, sweep=96.0, tipo="percorso", n=12)
        self.assertEqual(r["inv"], 92.0)
        self.tearDown(); self.setUp()
        r = self.esito([100.0] * 12, sweep=90.0, tipo="percorso", n=12)
        self.assertEqual(r["inv"], 88.0)

    def test_cono(self):
        r = self.esito([100.0] * 12, tipo="cono")
        cen = pb.percorso_a(100.0, 1, 108.0, None, 0, 10, 12)
        mezzo = .5 * 4 * math.sqrt(12)
        self.assertAlmostEqual(r["lo"], round(cen - mezzo, 1))
        self.assertAlmostEqual(r["hi"], round(cen + mezzo, 1))
        self.assertEqual(r["esito"], "fuori")                                   # 100 < 108 − 6,9
        self.tearDown(); self.setUp()
        self.assertEqual(self.esito([100.0] * 11 + [106.0], tipo="cono")["esito"], "dentro")

    def test_percorso_uguale_al_motore(self):
        from radar.alc import path_price_at
        for args in ((100, 1, 108, None, 0, 10), (100, -1, 90, 103, 5, 12), (50, 1, 55, 49, 3, 2)):
            for t in range(0, 30):
                self.assertAlmostEqual(pb.percorso_a(*args, t), path_price_at(*args, t))

    def test_buco_nelle_candele_non_verificabile(self):
        pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        cand = [k for k in candele(T0, 30, [100.0] * 30) if k[0] != T0 + 11 * B]
        pb.giro(alc_report(T0 + 29 * B, cand=cand), self.d, T0 + 30 * B)
        d = self.primi()
        self.assertEqual(d["direzione"], pb.NV)
        self.assertEqual(d["percorso"], pb.NV)

    def test_esito_definitivo(self):
        r = self.esito([100.0] * 11 + [102.0])
        pb.giro(alc_report(T0 + 11 * B, cand=candele(T0, 12, [100.0] * 11 + [90.0])), self.d, T0 + 13 * B)
        self.assertEqual(next(x for x in self.reg()["previsioni"] if x["id"] == r["id"])["esito"], "giusta")


class TestRiepilogo(Base):
    def test_wilson(self):
        lo, hi = pb.wilson(48, 100)
        self.assertAlmostEqual(lo, 38.5, places=1)
        self.assertAlmostEqual(hi, 57.7, places=1)
        self.assertIsNone(pb.wilson(0, 0))
        self.assertEqual(pb.wilson(0, 5)[0], 0.0)
        self.assertEqual(pb.wilson(5, 5)[1], 100.0)

    def finto(self, n_giuste, n_sbagliate, giorni_fa, now, piatte=0):
        prev = []
        for i in range(n_giuste + n_sbagliate + piatte):
            t0 = now - giorni_fa * 86400 - i * 10800
            es = "giusta" if i < n_giuste else "sbagliata" if i < n_giuste + n_sbagliate else "piatta"
            prev.append({"id": f"alc|BTC|direzione|3h|{t0}", "fonte": "alc", "asset": "BTC", "tipo": "direzione", "oriz": "3h", "t0": t0,
                         "prezzo": 100.0, "scad": t0 + 10800, "dir": 1, "soglia": 1.0, "esito": es, "t_esito": t0 + 10800, "p_esito": 101.0})
        return prev

    def test_periodi_e_wilson(self):
        now = T0 + 100 * 86400
        reg = pb._vuoto()
        reg["previsioni"] = self.finto(12, 8, 1, now, piatte=3) + self.finto(5, 15, 20, now)
        s = pb.riepilogo(reg, now)["alc"]["BTC"]["direzione"]["3h"]
        self.assertEqual((s["7g"]["n"], s["7g"]["ok"], s["7g"]["pct"], s["7g"]["piatte"]), (20, 12, 60.0, 3))
        self.assertEqual(s["7g"]["ic"], list(pb.wilson(12, 20)))
        self.assertEqual((s["30g"]["n"], s["30g"]["ok"]), (40, 17))
        self.assertEqual((s["tot"]["n"], s["tot"]["ok"]), (40, 17))

    def test_pulizia_oltre_60_giorni(self):
        now = T0 + 200 * 86400
        reg = pb._vuoto()
        reg["previsioni"] = self.finto(3, 1, 70, now) + self.finto(2, 2, 1, now)
        aperta = dict(reg["previsioni"][0], id="alc|BTC|percorso|stima|1", tipo="percorso", oriz="stima", t0=now - 90 * 86400,
                      esito=None, target=110.0, inv=90.0)
        reg["previsioni"].append(aperta)
        self.assertEqual(pb.pulisci(reg, now), 5)
        self.assertEqual(len(reg["previsioni"]), 4)
        self.assertEqual(reg["archivio"]["alc|BTC|direzione|3h"], {"ok": 3, "ko": 1})
        self.assertEqual(reg["archivio"]["alc|BTC|percorso|stima"], {"nv": 1})
        s = pb.riepilogo(reg, now)["alc"]["BTC"]["direzione"]["3h"]
        self.assertEqual((s["tot"]["n"], s["tot"]["ok"], s["30g"]["n"]), (8, 5, 4))     # il totale tiene l'archivio
        pb.salva(reg, self.d)
        self.assertEqual(pb.carica(self.d)["archivio"], reg["archivio"])

    def test_tetto(self):
        now = T0 + 10 * 86400
        reg = pb._vuoto()
        reg["previsioni"] = self.finto(30, 0, 1, now)
        vecchio = pb.TETTO
        pb.TETTO = 20
        try:
            self.assertEqual(pb.pulisci(reg, now), 10)
        finally:
            pb.TETTO = vecchio
        self.assertEqual(len(reg["previsioni"]), 20)
        self.assertEqual(min(r["t0"] for r in reg["previsioni"]), now - 86400 - 19 * 10800)    # via le più vecchie

    def test_riepilogo_del_giro(self):
        t = T0
        for k in range(4):                                                        # 4 finestre da 3 ore
            pb.giro(alc_report(t - B, cand=[]), self.d, t + 60)                  # senza candele: si decide alla fine
            t += 12 * B
        cand = candele(T0, 48, [100.0 + (2 if (i // 12) % 2 == 0 else -2) * (i % 12 == 11) for i in range(48)])
        out = pb.giro(alc_report(T0 + 47 * B, cand=cand), self.d, T0 + 48 * B + 60)
        s = out["riepilogo"]["alc"]["BTC"]
        self.assertEqual(s["direzione"]["3h"]["tot"]["n"], 4)
        self.assertEqual(s["direzione"]["3h"]["tot"]["ok"], 2)
        self.assertIn("percorso", s)
        self.assertIn("cono", s)
        self.assertNotIn("grafico", out)                                          # segni ALC sul grafico tolti il 14/12/2026
        self.assertLess(len(json.dumps(out)), 20000)


class TestFonteAlcDismessa(unittest.TestCase):
    """14/12/2026: "alc" fuori da FONTI. Nessuna registrazione nuova; lo storico resta nel file, le aperte ricevono ancora l'esito
    (candele da report["grafico_breve"]) ma il riepilogo del giro mostra solo le fonti attive."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_fonti_attive(self):
        self.assertEqual(set(pb.FONTI), {"cono_b2"})
        self.assertTrue(callable(pb.da_alc))                                      # resta per lo storico e i test

    def test_nessuna_registrazione_alc(self):
        out = pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        self.assertEqual(out["nuove"], 0)
        self.assertFalse((self.d / pb.FILE).exists())

    def test_storico_resta_ma_non_si_mostra(self):
        with mock.patch.dict(pb.FONTI, {"alc": pb.da_alc}):                       # registrate prima del 14/12
            pb.giro(alc_report(T0 - B), self.d, T0 + 60)
        cand = candele(T0, 12, [100.0] * 11 + [102.0], alto=.1, basso=.1)
        out = pb.giro({"grafico_breve": {"asset": {"BTC": {"ok": True, "candele": cand}}}}, self.d, T0 + 12 * B)
        R = json.loads((self.d / pb.FILE).read_text())
        self.assertEqual({r["fonte"] for r in R["previsioni"]}, {"alc"})        # storico nel file
        d = next(r for r in R["previsioni"] if r["tipo"] == "direzione")
        self.assertEqual(d["esito"], "giusta")                                    # esito dalle candele del grafico breve
        self.assertNotIn("alc", out["riepilogo"])                                 # fuori dal riepilogo del giro
        self.assertIn("alc", pb.riepilogo(pb.carica(self.d), T0 + 12 * B))       # ma ancora leggibile a mano

    def test_candele_dal_grafico_breve(self):
        k = [[T0, 1.0, 2.0, 0.5, 1.5, 9.0]]
        self.assertEqual(pb.candele_giro({"grafico_breve": {"asset": {"ETH": {"ok": True, "candele": k}}}}), {"ETH": {T0: (1.0, 2.0, 0.5, 1.5)}})
        self.assertEqual(pb.candele_giro({"grafico_breve": {"asset": {"ETH": {"ok": False}}}, "alc": {"asset": {}}}), {})
        self.assertEqual(pb.candele_giro({"alc": {"asset": {"ETH": {"ok": True, "candele": k}}}}), {"ETH": {T0: (1.0, 2.0, 0.5, 1.5)}})   # giri vecchi


if __name__ == "__main__":
    unittest.main()
