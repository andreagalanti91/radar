"""Il mercato delle opzioni nella pagina Opzioni (23/12/2026): radar/opzioni_mercato.py e la tabella «se BTC fa ±5% o ±10%». Rete finta."""
from __future__ import annotations

import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from radar import opzioni as O
from radar import opzioni_mercato as M

NOW = datetime(2026, 12, 23, 10, 0, tzinfo=timezone.utc)
T = (Path(M.__file__).with_name("dashboard_template.html")).read_text()


def rete(giu=(), vol=None):
    def riga(n, oi, v, iv=60.0):
        return {"instrument_name": n, "open_interest": oi, "volume": v, "volume_usd": v * 100, "mark_iv": iv, "underlying_price": 50000.0,
                "estimated_delivery_price": 50000.0}

    def get(url, p=None):
        c = p["currency"]
        if c in giu:
            raise RuntimeError("giù")
        if "book_summary" in url:
            return {"result": [riga(f"{c}-25DEC26-40000-P", 300, 0), riga(f"{c}-25DEC26-50000-C", 100, 5), riga(f"{c}-25DEC26-80000-C", 900, 10),
                               riga(f"{c}-29JAN27-50000-C", 20, 200), riga(f"{c}-29JAN27-50000-P", 80, 40), riga(f"{c}-22DEC26-50000-C", 999, 999)]}
        if "volatility_index" in url:
            t0 = int((NOW - timedelta(days=299)).timestamp() * 1000)
            return {"result": {"data": [[t0 + i * 86400000, 0, 0, 0, x] for i, x in enumerate(vol or [40.0] * 299 + [70.0])]}}
        return {"result": [[0, 55.0]]}
    return get


class Mercato(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = Path(t.name)

    def test_tutte_le_scadenze_e_strike_lontani(self):
        b = M.giro(self.d, NOW, rete())["BTC"]
        self.assertEqual([s["exp"][:10] for s in b["scadenze"]], ["2026-12-25", "2027-01-29"])          # la scadenza passata non c'è
        s = b["scadenze"][0]
        self.assertEqual([r[0] for r in s["strike"]], [40000, 50000, 80000])                            # prima ±20%: 40.000 e 80.000 mancavano
        self.assertEqual((s["muro_put"], s["muro_call"], s["vol_call"]), (40000, 80000, 15))
        self.assertEqual((b["put_call"], b["oi_call"], b["vol_call"], b["vol_put"]), (round(380 / 1020, 2), 1020, 215, 40))

    def test_scambi_insoliti(self):
        a = M.giro(self.d, NOW, rete())["BTC"]["attivi"]
        self.assertEqual((a[0]["tipo"], a[0]["vol"], a[0]["aperti"], a[0]["nuovo"]), ("call", 200, 20, True))
        self.assertFalse(a[1]["nuovo"])

    def test_costo(self):
        c = M.giro(self.d, NOW, rete())["BTC"]["costo"]
        self.assertEqual((c["ora"], c["pctl"], c["stato"], c["reale"]), (70.0, 100, "care", 55.0))
        self.assertEqual(M.giro(self.d, NOW, rete(vol=[70.0] * 299 + [40.0]))["BTC"]["costo"]["stato"], "economiche")
        self.assertAlmostEqual(M.costo_pct(70), 100 * O.black(1, 1, 30 / 365, .7, 1), 1)               # lo stesso prezzo di Black
        self.assertEqual(c["serie"][-1][1], 70.0)

    def test_fonte_giu(self):
        self.assertIsNone(M.giro(self.d, NOW, rete(giu=("BTC", "ETH"))))
        M.giro(self.d, NOW, rete())
        r = M.giro(self.d, NOW + timedelta(days=3), rete(giu=("BTC",)))
        self.assertTrue(r["BTC"]["vecchio"]); self.assertFalse(r["ETH"]["vecchio"])
        self.assertEqual(r["BTC"]["ts"][:10], "2026-12-23")                                             # l'ora resta quella del dato
        self.assertEqual(len(r["BTC"]["scadenze"]), 1)                                                  # il 25/12 è passato
        self.assertIsNotNone(r["BTC"]["costo"])

    def test_file_non_riscritto_a_ogni_giro(self):
        f = self.d / "opex" / M.FILE
        M.giro(self.d, NOW, rete()); a = f.read_text()
        M.giro(self.d, NOW + timedelta(hours=1), rete()); self.assertEqual(f.read_text(), a)
        M.giro(self.d, NOW + timedelta(hours=13), rete()); self.assertNotEqual(json.loads(f.read_text())["BTC"]["ts"], json.loads(a)["BTC"]["ts"])


class ContrattoPronto(unittest.TestCase):
    def catena(self):
        e = (NOW + timedelta(days=30)).isoformat()
        return [{"id": f"BTC-USD_UM-X-50000-{t}", "tipo": t, "strike": 50000.0, "famiglia": "linear", "scadenza": e, "denaro": 3350.0, "lettera": 3450.0,
                 "ultimo": None, "vol": .6, "delta": None, "termine": 50000.0} for t in "CP"]

    def test_mosse(self):
        w3 = {"status": "aperto", "side": "short", "signal_date": "2026-11-15", "entry": "2026-11-16", "entry_px": 65000.0, "price": 50000.0, "capital": 30000.0}
        chiusa = {"chiave": "2026-11-15|short", "stato": "scaduta"}
        o = O.build(w3, self.catena(), [chiusa], NOW)
        self.assertEqual(o["azione"], "fuori")                      # il contratto pronto non cambia cosa fare
        call, put = o["pronto"]["long"], o["pronto"]["short"]
        spesa = call["quantita"]["spesa"]
        self.assertLessEqual(spesa, 1500)
        m = {x["mossa_pct"]: x for x in call["mosse"]}
        self.assertEqual(sorted(m), [-10, -5, 0, 5, 10])
        self.assertEqual(m[-10]["scadenza"], -round(spesa))         # sotto il prezzo d'esercizio si perde tutta la spesa
        self.assertTrue(-spesa < m[0]["presto"] < 0)                # ferma: una settimana costa, ma non tutto
        self.assertTrue(m[-10]["presto"] < m[-5]["presto"] < m[0]["presto"] < m[5]["presto"] < m[10]["presto"])
        p = {x["mossa_pct"]: x for x in put["mosse"]}
        self.assertTrue(p[-10]["presto"] > 0 > p[10]["presto"])
        self.assertNotIn("pronto", O.build(w3, [], [chiusa], NOW))


class Pagina(unittest.TestCase):
    def test_niente_direzione_dal_put_call(self):
        self.assertNotIn("prevale chi punta al rialzo", T.replace("«prevale chi punta al rialzo»", ""))
        self.assertNotIn("non rende più di W3.2", T)
        self.assertNotIn("W3.2 a metà", T)


if __name__ == "__main__":
    unittest.main()
