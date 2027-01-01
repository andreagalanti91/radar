"""Infraday (radar/infraday.py, 25/12/2026): Dwell da livello a livello su BTC sulla carta e con avvisi. Tutto senza rete."""
import json, re, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
import numpy as np
from radar import infraday as I, setup_dwell as SD, sentinella as S
ROOT = Path(__file__).resolve().parents[1]; T = (ROOT / "radar" / "dashboard_template.html").read_text(encoding="utf-8"); M, G = I.M, I.G
T0 = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp() * 1000); LV = [47000.0, 48000.0, 50000.0, 52000.0]


def candele(prezzi, t0=T0 - 2000 * M):
    """Un prezzo di chiusura al minuto; apertura = chiusura prima, massimo e minimo i due estremi."""
    c = np.array(prezzi, float); o = np.r_[c[0], c[:-1]]; return np.c_[t0 + np.arange(len(c)) * M, o, np.maximum(o, c), np.minimum(o, c), c]


def salita(poi=(), arrivo=49960.0, da=48300.0):
    """2.000 minuti fermi, 180 minuti di salita fino al livello 50.000, poi `poi`."""
    return candele([da] * 2000 + list(np.linspace(da, 49930, 180)) + [arrivo] + list(poi))


def stato(k=None): s = I.vuoto(); s["visto"] = T0 - M; s["avvio"] = T0; return s


SL = 50750 / 49950 - 1      # stop: 1,5% oltre il livello 50.000, misurato dall'ingresso a 49.950


class Regola(unittest.TestCase):
    def test_stesse_uscite_degli_avvisi(self):
        """01/01/2027: il conto su carta chiudeva a prezzi diversi dagli avvisi (stop dall'ingresso, obiettivo sul livello). Ora stop, obiettivo e posizione sono quelli di setup_dwell.piano."""
        r = np.random.default_rng(7)
        for _ in range(300):
            lv = sorted(float(x) for x in 50000 * np.exp(np.cumsum(r.uniform(.002, .05, 6)))); j = int(r.integers(0, 6)); d = int(r.choice([-1, 1])); l = lv[j]; p = l * (1 + d * I.ANTICIPO)
            P = SD.piano({"prezzo": l, "giorno": True}, d, [{"prezzo": x, "giorno": True} for x in lv], False); sl = I.distanza_stop(l, d, p)
            self.assertAlmostEqual(p * (1 - d * sl), P["sl"]); self.assertAlmostEqual(p * (1 + d * I.obiettivo(lv, j, -d, p)), P["tp"]); self.assertAlmostEqual(I.quota(sl), .005 / P["perdita"])

    def test_operazione_aperta_con_le_regole_di_prima(self):
        """Il LONG vero aperto il 01/01/2027 a 48.733: passa a stop e obiettivo dell'avviso, una volta sola; conto e operazioni chiuse non cambiano."""
        o = {"d": 1, "entrata": 20819 * I.G + 52440000, "px": 48732.5839, "livello": 48683.9, "ob": .014091518344464538, "corsa": -.041, "quota": .31446540880503143, "cassa": -.0002, "peggio": -.0027, "ora": 49066.0}
        s = I.vuoto() | {"versione": 1, "aperta": o, "chiuse": [{"r": .01}], "livelli": {"20819": [47245.8, 48683.9, 49419.3]}}; I.migra(s); a = json.loads(json.dumps(s))
        self.assertEqual((round(o["px"] * (1 + o["ob"]), 1), round(o["px"] * (1 - o["stop"]), 1)), (49369.9, 47953.6)); self.assertAlmostEqual(o["quota"] * (o["stop"] + .0009), .005); self.assertEqual((s["versione"], s["conto"], s["chiuse"]), (2, 60000, [{"r": .01}]))
        I.migra(s); self.assertEqual(s, a); v = I.vuoto() | {"versione": 1}; I.migra(v); self.assertEqual(v, I.vuoto()); b = I.build(s | {"chiuse": []}, 49066.0, 0.0, 20819 * I.G + 60000000); self.assertEqual((round(b["aperta"]["sl"], 1), round(b["aperta"]["tp"], 1)), (47953.6, 49369.9))

    def test_short_al_livello_dopo_la_corsa(self):
        s = stato(); ev = I.avanza(s, salita(), lambda g: LV); self.assertEqual([e["tipo"] for e in ev], ["ingresso"]); o = s["aperta"]
        self.assertEqual((o["d"], o["px"], o["entrata"]), (-1, 50000 * .999, T0 + 180 * M)); self.assertAlmostEqual(o["px"] * (1 - o["ob"]), 48048); self.assertAlmostEqual(o["px"] * (1 + o["stop"]), 50750); self.assertAlmostEqual(o["quota"], .005 / (SL + .0009))

    def test_senza_corsa_non_entra_ma_il_livello_riposa(self):
        s = stato(); self.assertEqual(I.avanza(s, salita(da=49000.0), lambda g: LV), []); self.assertEqual(len(s["tocchi"]), 1); self.assertTrue(I.riposa(s, 50010.0, T0 + 1000 * M)); self.assertFalse(I.riposa(s, 50010.0, T0 + 1700 * M))

    def test_obiettivo_stop_e_conto(self):
        s = stato(); ev = I.avanza(s, salita(list(np.linspace(49900, 47990, 60))), lambda g: LV); e = ev[-1]; self.assertEqual((e["tipo"], e["perche"]), ("uscita", "obiettivo")); ob = 1 - 48048 / 49950
        self.assertAlmostEqual(e["r"], ob - .0004); self.assertAlmostEqual(s["conto"], 60000 * (1 + .005 / (SL + .0009) * (ob - .0004)))
        s = stato(); e = I.avanza(s, salita([50300, 50760]), lambda g: LV)[-1]; self.assertEqual(e["perche"], "stop"); self.assertAlmostEqual(e["r"], -SL - .0009); self.assertAlmostEqual(s["conto"], 60000 * .995); self.assertGreaterEqual(s["calo"], .005 - 1e-9)

    def test_apertura_oltre_lo_stop(self):
        k = salita([50300, 51500]); k[-1, 1] = 51400; s = stato(); e = I.avanza(s, k, lambda g: LV)[-1]; self.assertAlmostEqual(e["r"], -(51400 / 49950 - 1) - .0009)

    def test_stop_e_obiettivo_nello_stesso_minuto_vale_lo_stop(self):
        k = salita([49900]); k[-1, 2:4] = 51000, 47000; s = stato(); self.assertEqual(I.avanza(s, k, lambda g: LV)[-1]["perche"], "stop")

    def test_a_pezzi_come_tutto_insieme(self):
        """Il giro orario e la sentinella, che leggono a passi diversi, devono arrivare agli stessi numeri."""
        r = np.random.default_rng(3); k = candele(48300 * np.exp(np.cumsum(r.normal(0, .0011, 9000)))); a, b = stato(), stato(); I.avanza(a, k, lambda g: LV); n = 2000
        while n < len(k): p = int(r.integers(1, 90)); I.avanza(b, k[max(0, n - 1441):n + p], lambda g: LV); b = json.loads(json.dumps(b)); n += p
        self.assertGreater(len(a["chiuse"]), 1); self.assertEqual(json.loads(json.dumps(a)), b)

    def test_long_scendendo_e_obiettivo_senza_livello(self):
        k = candele([49500] * 2000 + list(np.linspace(49500, 47060, 180)) + [47020]); s = stato(); I.avanza(s, k, lambda g: [47000.0, 47100.0]); self.assertEqual((s["aperta"]["d"], s["aperta"]["ob"]), (1, .02))

    def test_buco_nelle_candele_ferma_il_motore(self):
        with self.assertRaises(ValueError): I.avanza(stato(), np.delete(salita(), 1500, 0), lambda g: LV)

    def test_pronto(self):
        k = salita()[:-1]; s = stato(); p = I.pronto(s, k, 49930.0, LV, T0 + 180 * M); self.assertEqual((p["d"], p["livello"]), (-1, 50000.0)); self.assertIsNone(I.pronto(s, k, 49300.0, LV, T0)); s["tocchi"] = [[T0, 50000.0]]; self.assertIsNone(I.pronto(s, k, 49930.0, LV, T0 + 180 * M))


I_usd = SD.tg.usd


class Finta:
    """Binance finto: candele al minuto da K; quelle da 15 minuti non servono, i livelli sono già nello stato."""
    def __init__(self, K, ora=None): self.K, self.n, self.ora = K, 0, ora
    def __call__(self, u, params, timeout):
        self.n += 1; assert params["interval"] == "1m"; x = self.K[(self.K[:, 0] >= params["startTime"]) & (self.K[:, 0] <= (self.ora or 1e18))][:1000]; return mock.Mock(json=lambda: [[int(r[0]), *map(str, r[1:]), "1"] for r in x], raise_for_status=lambda: None)


class Dal_vivo(unittest.TestCase):
    def vivi(self, K, ok=True):
        m = []; a = I.Avvisi(Finta(K), lambda t: m.append(t) or ok, log=lambda *_: None); s = stato(); s["livelli"] = {str(T0 // G): LV}; return a, {"infraday": {"s": s, "pronti": []}}, m

    def test_un_solo_messaggio_per_operazione(self):
        """29/12/2026: prima un'operazione poteva mandarne quattro (prepara, tocco, aperta, chiusa). Ne resta uno; la prova su carta si registra in silenzio."""
        K = salita(list(np.linspace(49900, 47990, 60)) + [48000] * 30); a, st, m = self.vivi(K); e = []
        for t in range(T0 + M, T0 + 260 * M, 20_000): a.get.ora = t; e += a.passo(st, t); st = json.loads(json.dumps(st))
        self.assertEqual([x.split("\n")[0] for x in m], ["🔴 <b>BTC · VAI SHORT a $49.950</b>"]); self.assertEqual([x["tipo"] for x in e], ["pronto", "ingresso", "uscita"]); self.assertEqual(len(st["infraday"]["s"]["chiuse"]), 1)
        P = SD.piano({"prezzo": 50000.0, "giorno": True}, -1, [{"prezzo": x, "giorno": True} for x in LV], False); [self.assertIn(I_usd(x), m[0]) for x in (P["medio"], P["sl"], P["tp"])]      # stesso piano della pagina e dell'avviso al tocco

    def test_gia_avvisato_al_tocco(self):
        K = salita(); a, st, m = self.vivi(K); st["infraday"]["pronti"] = [[T0, 50000.0]]
        for t in range(T0 + M, T0 + 182 * M, 60_000): a.get.ora = t; a.passo(st, t)
        self.assertEqual(m, [])

    def test_ripetizione(self):
        m = []; a = I.Avvisi(None, lambda t: m.append(t) or False, log=lambda *_: None); a._manda("x"); a._ripeti(); a._ripeti(); self.assertEqual(m, ["x", "x"]); self.assertEqual(a.coda, [])

    def test_giro_orario_e_sentinella_uguali(self):
        K = salita(list(np.linspace(49900, 47990, 60)) + [48000] * 30); a, st, _ = self.vivi(K); fine = T0 + 250 * M
        for t in range(T0 + M, fine + 1, 60_000): a.get.ora = t; a.passo(st, t)
        with tempfile.TemporaryDirectory() as d:
            s = stato(); s["livelli"] = {str(T0 // G): LV}; (Path(d) / I.FILE).write_text(json.dumps(s)); r = I.giro(d, datetime.fromtimestamp(fine / 1000, timezone.utc), Finta(K)); z = I.leggi(d); z.pop("px")
        self.assertEqual(z, st["infraday"]["s"]); self.assertEqual((r["n"], r["vinte"], r["aperta"]), (1, 1, None)); self.assertGreater(r["valore"], 60000)

    def test_rete_ferma_non_perde_lo_stato(self):
        a, st, m = self.vivi(salita()); prima = json.dumps(st); a.get = mock.Mock(side_effect=OSError); self.assertEqual(a.passo(st, T0 + 5 * M), []); self.assertEqual(json.dumps(st), prima)

    def test_eventi_vecchi_non_si_annunciano_come_nuovi(self):
        a, st, m = self.vivi(salita([49900] * 200)); a.passo(st, T0 + 380 * M); self.assertEqual(m, []); self.assertIsNotNone(st["infraday"]["s"]["aperta"])

    def test_invio_non_riuscito_una_ripetizione(self):
        a, st, m = self.vivi(salita([49900] * 20), ok=False); a.K = None
        for t in range(T0 + 170 * M, T0 + 185 * M, 20_000): a.get.ora = t; a.passo(st, t)
        self.assertEqual(len([x for x in m if "VAI SHORT a" in x]), 2); self.assertEqual(len(m), 2)

    def test_prima_dell_avvio_silenzio(self):
        m = []; g = mock.Mock(); a = I.Avvisi(g, lambda t, **k: m.append(t)); a.passo({}, I.vuoto()["avvio"] - M); g.assert_not_called()

    def test_livelli_mai_da_candele_incomplete(self):
        c = np.zeros((50, 5)); c[:, 0] = T0 - 60 * 15 * M + np.arange(50) * 15 * M
        with mock.patch.object(I, "candele", return_value=c), self.assertRaises(ValueError): I._livelli(stato(), None, T0 + M)(T0 // G)

    def test_sentinella_la_chiama(self):
        f = mock.Mock(); ore = iter(range(0, 10_000, 20))
        with tempfile.TemporaryDirectory() as d, mock.patch.object(S, "Sentinella") as X, mock.patch("builtins.print"):
            x = X.return_value; x.k, x.eventi, x.err, x.sg = {}, [], {}, {"monete": []}; x.esiti.return_value = []; x._prova.side_effect = lambda n, g, *a: f.chiamata(n)
            self.assertEqual(S.ciclo(2, Path(d), rete=mock.Mock(), dorme=lambda *_: None, adesso=lambda: next(ore), infraday=f), 0)
        self.assertIn(mock.call("Infraday"), f.chiamata.mock_calls)


class Pagina(unittest.TestCase):
    def test_nome_e_pagina(self):       # richiesta dell'utente (25/12/2026): in Infraday solo i prossimi setup e i livelli
        self.assertIn('<use href="#i-pal"/></svg>Infraday</a>', T); self.assertNotRegex(T, r">Palestra<|Palestra giornaliera"); [self.assertNotIn(x, T) for x in ('id="inCard"', 'id="paCard"', "renderInfraday", "function renderPalestra", 'id="sdPos"')]

    def test_agganci(self):
        c = (ROOT / "radar" / "cli.py").read_text(encoding="utf-8"); self.assertIn('mod("infraday").giro(DATA_DIR, now)', c); self.assertIn('"infraday", "rottura", "diario_dwell", "mappa_dwell", "palestra"', c); self.assertIn("RADAR_INFRADAY_AVVISI", (ROOT / ".github/workflows/liqsnap.yml").read_text(encoding="utf-8"))

    def test_riferimento(self): self.assertEqual((I.RIF["n"], I.RIF["fine"], I.RIF["calo"]), (528, 85532, -7.0)); self.assertEqual(sum(a[1] for a in I.RIF["anni"]), 528); self.assertLessEqual(abs(sum(a[3] for a in I.RIF["anni"]) - 25532), 5)


if __name__ == "__main__": unittest.main()
