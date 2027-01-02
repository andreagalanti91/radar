"""Opzioni su BTC "sulla carta" con i segnali di W3.2 (radar/opzioni.py). I 6 test dell'utente (research/opzioni_import/test_opzioni.py)
sulla catena vera di OKX del 24/11/2026, più: errore di rete di OKX (la sezione degrada, il giro e W3.2 restano intatti), tetto della
quota, archivio giornaliero, registro iniziale con il capitale vero, pagina e menu della dashboard. Niente rete."""
import copy
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from radar import opzioni as O

UTC = timezone.utc
ROOT = Path(__file__).resolve().parents[1]
CATENA = ROOT / "data" / "opzioni" / "catena_2026-11-24.csv.gz"
# copia congelata del registro sulla carta: quello vivo (data/opzioni_carta.json) cambia nel tempo (put 11/12 scaduta) e
# rompeva questi test sul ramo pubblicato (12/12/2026)
REG_CONGELATO = ROOT / "tests" / "dati_opzioni" / "opzioni_carta.json"
CAT = O.carica_catena(str(CATENA))
ORA = datetime(2026, 11, 24, 17, 40, tzinfo=UTC)
W3 = {"status": "aperto", "side": "short", "signal_date": "2026-11-22", "entry": "2026-11-24", "entry_px": 61271.0, "price": 60144.0, "capital": 45000.0}


class TestOpzioniUtente(unittest.TestCase):
    """I 6 test dell'utente, invariati nei numeri (capitale d'esempio 45.000 $)."""

    def test_scelta_del_contratto(self):
        c = O.scegli(CAT, "short", 60144.0, ORA)
        self.assertEqual(c["id"], "BTC-USD_UM-261225-60000-P")       # put, venerdì più vicino a 30 giorni, strike più vicino al prezzo
        self.assertEqual(O.scegli(CAT, "long", 60144.0, ORA)["id"], "BTC-USD_UM-261225-60000-C")
        self.assertIsNone(O.scegli([], "long", 60144.0, ORA))

    def test_quantita_e_perdita_massima(self):
        c = O.scegli(CAT, "short", 60144.0, ORA)
        d = O.dimensiona(c, 45000.0)
        self.assertEqual(d["contratti"], 66)
        self.assertLess(abs(d["spesa"] - 2236), 2)                    # 5% di 45.000 $ = 2.250 $: mai sopra il budget
        self.assertLessEqual(d["spesa"], 45000.0 * O.QUOTA)
        self.assertEqual(d["perdita_massima"], d["spesa"])
        s = {x["mossa_pct"]: x for x in O.scenari(c, d, 45000.0)}
        self.assertLess(s[0]["risultato"], 0)
        self.assertEqual(s[10]["risultato"], -round(d["spesa"]))     # BTC sale: si perde solo il premio
        self.assertGreater(s[-20]["risultato"], 0)

    def test_registro_ingresso_recente_e_tardivo(self):
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        self.assertEqual((reg[0]["stato"], reg[0]["prezzo_in"], reg[0]["contratti"]), ("aperta", 3370.0, 66))   # comprata alla lettera
        self.assertEqual(O.aggiorna_registro(reg, W3, CAT, ORA), reg)                                            # idempotente
        vecchio = W3 | {"signal_date": "2026-11-08", "entry": "2026-11-09"}
        self.assertEqual(O.aggiorna_registro([], vecchio, CAT, ORA)[0]["stato"], "non registrata")              # niente prezzi inventati

    def test_registro_uscita_di_w32_vende_al_denaro(self):
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        reg = O.aggiorna_registro(reg, {"status": "nessuno", "price": 60144.0, "capital": 45000.0}, CAT, ORA + timedelta(days=7))
        r = reg[0]
        self.assertEqual((r["stato"], r["prezzo_out"]), ("venduta", 3340.0))
        self.assertLess(r["risultato"], 0)                             # denaro < lettera: stesso giorno = piccola perdita

    def test_registro_scadenza_e_nessun_rinnovo(self):
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        dopo = datetime(2026, 12, 25, 9, 0, tzinfo=UTC)
        reg = O.aggiorna_registro(reg, W3 | {"price": 52000.0}, CAT, dopo, regolamento=lambda iso: 52000.0)
        r = reg[0]
        self.assertEqual(r["stato"], "scaduta")
        self.assertLess(abs(r["incasso"] - 0.66 * (8000 - 0.0002 * 52000)), 1)
        self.assertEqual(len(reg), 1)
        self.assertEqual(O.build(W3 | {"price": 52000.0}, CAT, reg, dopo)["azione"], "fuori")   # W3.2 ancora aperta: non si rinnova

    def test_build_stati(self):
        self.assertEqual(O.build({"status": "nessuno", "price": 60144.0, "capital": 45000.0}, CAT, [], ORA)["azione"], "attesa")
        seg = O.build({"status": "segnale", "side": "long", "signal_date": "2026-11-22", "price": 60144.0, "capital": 45000.0}, CAT, [], ORA)
        self.assertEqual((seg["azione"], seg["proposta"]["contratto"]["tipo"]), ("compra", "call"))
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        self.assertEqual(O.build(W3, CAT, reg, ORA)["azione"], "tieni")
        self.assertEqual(O.build(W3 | {"status": "uscita"}, CAT, reg, ORA)["azione"], "vendi")


def _get_da(catena):
    """Finta API OKX che restituisce la catena salvata nelle tre forme di scarica_catena."""
    def get(path):
        if path.startswith("public/instruments"):
            return [{"instId": c["id"], "optType": c["tipo"], "stk": str(c["strike"]), "ctType": c["famiglia"],
                     "expTime": str(int(datetime.fromisoformat(c["scadenza"]).timestamp() * 1000))} for c in catena]
        if path.startswith("market/tickers"):
            return [{"instId": c["id"], "bidPx": c["denaro"] or "", "askPx": c["lettera"] or "", "last": c["ultimo"] or ""} for c in catena]
        if path.startswith("public/opt-summary"):
            return [{"instId": c["id"], "markVol": c["vol"], "delta": c["delta"], "fwdPx": c["termine"]} for c in catena]
        if path.startswith("public/delivery-exercise-history"):
            return []
        raise AssertionError(path)
    return get


def _rete_giu(path):
    raise ConnectionError("OKX non raggiungibile")


W3_OGGI = {"status": "aperto", "side": "short", "signal_date": "2026-11-15", "entry": "2026-11-16", "entry_px": 65285.7, "price": 60144.0, "capital": 30000.0}


class TestGiro(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "opzioni").mkdir()
        (self.d / "opzioni_carta.json").write_text((REG_CONGELATO).read_text())

    def test_errore_di_rete_degrada_e_non_tocca_registro_ne_w32(self):
        prima = (self.d / "opzioni_carta.json").read_bytes()
        w3 = copy.deepcopy(W3_OGGI)
        # nessuna catena salvata: la sezione resta in piedi senza prezzi
        out = O.giro(w3, self.d, ORA, get=_rete_giu, quota=0.05)
        self.assertEqual(out["azione"], "tieni")
        self.assertTrue(out["dati"]["ritardo"])
        self.assertIn("OKX non raggiungibile", out["dati"]["nota"])
        self.assertIsNone(out["posizione"]["prezzo_ora"])
        self.assertEqual((self.d / "opzioni_carta.json").read_bytes(), prima)          # registro intatto
        self.assertEqual(w3, W3_OGGI)                                                   # W3.2 non modificato
        # con un'ultima catena archiviata: ultimo dato, con l'avviso
        (self.d / "opzioni" / CATENA.name).write_bytes(CATENA.read_bytes())
        out = O.giro(w3, self.d, ORA + timedelta(hours=1), get=_rete_giu, quota=0.05)
        self.assertEqual(out["dati"]["aggiornati"], "2026-11-24")
        self.assertEqual(out["posizione"]["prezzo_ora"], 5700.0)
        # segnale nuovo con OKX giù: nessuna riga "non registrata" scritta per sempre
        nuovo = {"status": "aperto", "side": "long", "signal_date": "2026-11-22", "entry": "2026-11-24", "entry_px": 61000.0, "price": 60144.0, "capital": 30000.0}
        O.giro(nuovo, self.d, ORA, get=_rete_giu, quota=0.05)
        self.assertEqual((self.d / "opzioni_carta.json").read_bytes(), prima)

    def test_errore_di_okx_non_ferma_il_giro(self):
        # aggancio in radar/cli.py: _soft registra l'errore e il report prosegue senza la chiave (nessuna eccezione)
        from radar.cli import _soft
        with mock.patch.object(O, "build", side_effect=RuntimeError("guasto")):
            self.assertIsNone(_soft("opzioni su carta", lambda: O.giro(W3_OGGI, self.d, ORA, get=_rete_giu)))
        src = (ROOT / "radar" / "cli.py").read_text()
        self.assertIn('report["opzioni"] = _soft("opzioni su carta", lambda: mod("opzioni").giro(wcur, DATA_DIR)) if wcur else None', src)
        self.assertLess(src.index('wcur = arresto.evaluate(f, "BTC"'), src.index('report["opzioni"]'))   # dopo W3.2 e i suoi avvisi

    def test_api_okx_con_errore_solleva(self):
        # risposta OKX con codice d'errore: eccezione (non una catena vuota che farebbe nascere righe "non registrate")
        resp = mock.Mock(); resp.json.return_value = {"code": "50011", "msg": "Too Many Requests", "data": []}
        with mock.patch("radar.data._get", return_value=resp):
            with self.assertRaises(RuntimeError):
                O._get("public/opt-summary?uly=BTC-USD")

    def test_giro_con_okx_ok_archivia_e_registra(self):
        out = O.giro(W3_OGGI, self.d, ORA, get=_get_da(CAT), quota=0.05)
        self.assertEqual(out["azione"], "tieni")
        self.assertFalse(out["dati"]["ritardo"])
        p = out["posizione"]
        self.assertEqual((p["id"], p["contratti"], p["spesa"], p["prezzo_ora"]), ("BTC-USD_UM-261211-65000-P", 53, 1480.94, 5700.0))
        self.assertEqual(len(out["storico"]), 23)
        arch = self.d / "opzioni" / "catena_2026-11-24.csv.gz"
        self.assertTrue(arch.exists())
        a = O.carica_catena(str(arch))
        self.assertTrue(0 < len(a) < len(CAT))                                              # solo ±20% e ≥ 7 giorni
        self.assertTrue(all(abs(c["strike"] / 60000 - 1) <= 0.21 for c in a))
        self.assertTrue(all((datetime.fromisoformat(c["scadenza"]) - ORA).days >= 7 for c in a))
        self.assertEqual(O.scegli(a, "short", 60144.0, ORA)["id"], "BTC-USD_UM-261225-60000-P")   # l'archivio si rilegge
        m = arch.stat().st_mtime
        O.giro(W3_OGGI, self.d, ORA + timedelta(hours=1), get=_get_da(CAT), quota=0.05)
        self.assertEqual(arch.stat().st_mtime, m)                                            # una volta al giorno

    def test_registro_scritto_solo_se_cambia(self):
        f = self.d / "opzioni_carta.json"
        self.assertFalse(O.salva_registro(f, json.loads(f.read_text())))
        self.assertTrue(O.salva_registro(f, []))

    def test_prezzo_indicativo_dal_contratto_inverso(self):
        reg = json.loads((self.d / "opzioni_carta.json").read_text())
        senza = [c | {"denaro": None} if c["id"] == "BTC-USD_UM-261211-65000-P" else c for c in CAT]
        p = O.build(W3_OGGI, senza, reg, ORA)["posizione"]
        self.assertTrue(p["prezzo_indicativo"])
        self.assertAlmostEqual(p["prezzo_ora"], 0.095 * 60050.72048733233, places=2)

    def test_denaro_segnaposto_non_e_un_prezzo(self):
        """04/12/2026: la put 65.000 molto dentro al denaro (BTC a 51.800 $) aveva sul contratto lineare un denaro segnaposto di 5 $
        (valore vero ≈ 13.200 $): la pagina mostrava −1.478 $ invece di circa +5.500 $. Un denaro sotto l'80% del gemello inverso o
        del valore intrinseco non è un prezzo: si usa il gemello (o l'intrinseco) e lo si dichiara indicativo."""
        reg = json.loads((self.d / "opzioni_carta.json").read_text())
        ID, F = "BTC-USD_UM-261211-65000-P", 51800.0
        def cat(lin, inv):
            out = []
            for c in CAT:
                if c["id"] == ID:
                    c = c | {"denaro": lin, "termine": F}
                elif c["id"] == ID.replace("_UM", ""):
                    c = c | {"denaro": inv, "termine": F}
                out.append(c)
            return out
        w3 = W3_OGGI | {"price": F}
        p = O.build(w3, cat(5.0, 0.254), reg, ORA)["posizione"]                       # segnaposto → gemello inverso
        self.assertTrue(p["prezzo_indicativo"])
        self.assertAlmostEqual(p["prezzo_ora"], 0.254 * F, places=2)
        self.assertGreater(p["risultato"], 5000)
        p = O.build(w3, cat(5.0, None), reg, ORA)["posizione"]                        # senza gemello → valore intrinseco
        self.assertTrue(p["prezzo_indicativo"])
        self.assertAlmostEqual(p["prezzo_ora"], 65000.0 - F, places=2)
        p = O.build(w3, cat(12900.0, 0.254), reg, ORA)["posizione"]                   # denaro vero (≥ 80% del riferimento): resta il denaro
        self.assertFalse(p["prezzo_indicativo"])
        self.assertEqual(p["prezzo_ora"], 12900.0)
        # W3.2 esce con il denaro segnaposto: la vendita sulla carta non si registra a 5 $
        r = O.aggiorna_registro(reg, {"status": "nessuno", "price": F, "capital": 30000.0}, cat(5.0, 0.254), ORA)[0]
        self.assertEqual(r["stato"], "venduta")
        self.assertAlmostEqual(r["prezzo_out"], 0.254 * F, places=2)
        self.assertTrue(r["prezzo_indicativo"])
        self.assertGreater(r["risultato"], 5000)

    def test_scadenza_attende_il_regolamento_okx(self):
        dopo = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
        O.giro(W3_OGGI, self.d, dopo, get=_get_da(CAT), quota=0.05)                           # regolamento non pubblicato: si aspetta
        self.assertEqual(json.loads((self.d / "opzioni_carta.json").read_text())[0]["stato"], "aperta")
        ts = str(int(datetime(2026, 12, 11, 8, tzinfo=UTC).timestamp() * 1000))
        base = _get_da(CAT)
        get = lambda p: [{"ts": ts, "details": [{"insId": "x", "px": "58000"}]}] if "delivery" in p else base(p)
        out = O.giro(W3_OGGI, self.d, dopo, get=get, quota=0.05)
        r = json.loads((self.d / "opzioni_carta.json").read_text())[0]
        self.assertEqual((r["stato"], r["prezzo_btc_out"]), ("scaduta", 58000.0))
        self.assertAlmostEqual(r["incasso"], 0.53 * (7000 - 0.0002 * 58000), places=1)
        self.assertEqual(out["azione"], "fuori")                                                # non si rinnova


class TestQuotaECapitale(unittest.TestCase):
    def test_tetto_della_quota(self):
        for v, q in (("", 0.05), ("0.05", 0.05), ("0.0667", 0.0667), ("0.10", 0.10), ("0.25", 0.10), ("5", 0.10),
                     ("-0.1", 0.05), ("0", 0.05), ("abc", 0.05), ("nan", 0.05)):
            with mock.patch.dict(os.environ, {"RADAR_OPZIONI_QUOTA": v}):
                self.assertEqual(O.quota_env(), q, v)
        c = O.scegli(CAT, "short", 60144.0, ORA)
        self.assertLessEqual(O.dimensiona(c, 30000.0, O.QUOTA)["spesa"], 1500)
        with mock.patch.dict(os.environ, {"RADAR_OPZIONI_QUOTA": "0.5"}):
            self.assertLessEqual(O.dimensiona(c, 30000.0, O.quota_env())["spesa"], 3000)      # mai oltre il 10% di 30.000 $

    def test_capitale_vero_di_w32(self):
        from radar import weekly
        self.assertEqual(weekly.asset_capital("BTC", 30000.0, 1.0), 30000.0)
        reg = json.loads((REG_CONGELATO).read_text())
        self.assertEqual(len(reg), 1)
        r = reg[0]
        self.assertEqual((r["chiave"], r["id"], r["capitale"], r["quota"], r["contratti"], r["spesa"]),
                         ("2026-11-15|short", "BTC-USD_UM-261211-65000-P", 30000.0, 0.05, 53, 1480.94))
        self.assertIn("ricostruita", r["nota"])
        self.assertLessEqual(r["spesa"], 1500)
        c = O.scegli(CAT, "long", 60144.0, ORA)
        self.assertEqual(O.dimensiona(c, 30000.0, 0.05)["contratti"], 42)

    def test_workflow(self):
        s = (ROOT / ".github" / "workflows" / "daily.yml").read_text()
        self.assertIn("RADAR_OPZIONI_QUOTA: ${{ vars.RADAR_OPZIONI_QUOTA || '0.05' }}", s)
        self.assertIn("git add data/", s)                                                   # registro e archivio salvati con il resto
        ign = (ROOT / ".gitignore").read_text()
        self.assertNotIn("opzioni", ign)


class TestPagina(unittest.TestCase):
    T = (ROOT / "radar" / "dashboard_template.html").read_text()

    def test_pagina_e_riga_in_oggi(self):
        T = self.T
        self.assertIn('<div class="view" id="v-opzioni" hidden>', T)
        self.assertIn("Radar non invia ordini: compri e vendi tu", T)
        self.assertIn('<details class="opMore"><summary>Dal 2018 con i prezzi veri', T)   # chiuso di default
        self.assertNotIn("non rende più di W3.2", T)                                         # 23/12/2026: falso per W3.2 + opzioni BTC
        self.assertIn("si può perdere tutta la spesa", T)
        for a in ("COMPRA", "TIENI", "VENDI", "FUORI", "ATTESA"):
            self.assertIn(f'"{a}"', T)
        i = T.index('<div class="view" id="v-oggi">')
        oggi = T[i:T.index('<div class="view"', i + 10)]
        self.assertLess(oggi.index('id="posLine"'), oggi.index('id="opLine" href="#opzioni"'))
        self.assertNotIn('id="opBody"', oggi)

    def test_render(self):
        from radar.dashboard import render
        reg = json.loads((REG_CONGELATO).read_text())
        op = O.build(W3_OGGI, CAT, reg, ORA, storico=O.carica_storico())
        html = render({"date": "2026-11-24", "price": 60144.0, "opzioni": op}, Path(tempfile.mkdtemp()) / "index.html", standalone=False).read_text()
        self.assertIn('"azione": "tieni"', html)
        self.assertIn("BTC-USD_UM-261211-65000-P", html)


if __name__ == "__main__":
    unittest.main()


class TestControllo0412(unittest.TestCase):
    """Difetti trovati dal controllo del 04/12/2026 (stato/controllo/C2.md): stessa famiglia del denaro segnaposto. Il riferimento di
    ogni prezzo è il valore teorico (Black con volatilità e prezzo a termine pubblicati da OKX: entro lo 0,7% dal mark di OKX su 568
    contratti il 04/12); denaro e lettera del contratto lineare valgono solo entro il 10% da quel riferimento."""

    def setUp(self):
        self.c = O.scegli(CAT, "short", 60144.0, ORA)                 # BTC-USD_UM-261225-60000-P: denaro 3.340, lettera 3.370
        self.teo = O.teorico(self.c, ORA)

    def _cat(self, ident, **campi):
        return [c | campi if c["id"] == ident else c for c in CAT]

    def test_teorico_vicino_ai_prezzi_veri(self):
        self.assertLess(abs(self.teo / 3355.0 - 1), 0.03)             # fra denaro e lettera di un contratto ben quotato

    def test_acquisto_con_lettera_larga_usa_il_gemello(self):
        """D1: lettera del lineare +20% sul valore teorico (dal vivo il 04/12: 4.475 $ contro 3.772 $). Il registro non nasce a quel
        prezzo: si usa la lettera del gemello inverso e lo si dichiara."""
        gem = next(c for c in CAT if c["id"] == self.c["id"].replace("_UM", ""))
        larga = self._cat(self.c["id"], lettera=round(self.teo * 1.2))
        r = O.aggiorna_registro([], W3, larga, ORA)[0]
        self.assertEqual(r["stato"], "aperta")
        self.assertAlmostEqual(r["prezzo_in"], gem["lettera"] * gem["termine"], places=2)
        self.assertEqual(r["prezzo_in_origine"], "gemello")
        self.assertLessEqual(r["spesa"], 45000.0 * O.QUOTA)
        p = O.build(W3, larga, [r], ORA)["posizione"]                 # al primo giro il risultato non crolla senza che BTC si muova
        self.assertGreater(p["risultato"], -0.10 * r["spesa"])
        senza = [c | {"lettera": None} if c["id"] == gem["id"] else c for c in larga]     # senza gemello: valore teorico + 3%
        r = O.aggiorna_registro([], W3, senza, ORA)[0]
        self.assertAlmostEqual(r["prezzo_in"], self.teo * 1.03, places=2)
        self.assertEqual(r["prezzo_in_origine"], "teorico")
        prop = O.build(W3 | {"status": "segnale"}, larga, [], ORA)["proposta"]            # la proposta mostra lo stesso prezzo del registro
        self.assertAlmostEqual(prop["contratto"]["lettera"], gem["lettera"] * gem["termine"], places=2)
        self.assertEqual(prop["contratto"]["lettera_origine"], "gemello")
        self.assertNotIn("prezzo_in_origine", O.aggiorna_registro([], W3, CAT, ORA)[0])   # lettera vera: nessuna dichiarazione

    def test_denaro_fuori_dal_denaro_e_soglia(self):
        """R1 e D3: fuori dal denaro l'intrinseco è zero e senza gemello il segnaposto da 5 $ passava per prezzo vero; un denaro
        all'81% del riferimento era "credibile" e al 79% no (salto del 20%). Ora la soglia è il 10% dal valore teorico."""
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        gid = self.c["id"].replace("_UM", "")
        vuota = [c | {"denaro": None} if c["id"] == gid else c for c in self._cat(self.c["id"], denaro=5.0)]
        p = O.build(W3, vuota, reg, ORA)["posizione"]
        self.assertTrue(p["prezzo_indicativo"])
        self.assertEqual(p["prezzo_origine"], "teorico")
        self.assertAlmostEqual(p["prezzo_ora"], self.teo * 0.97, places=2)
        p = O.build(W3, self._cat(self.c["id"], denaro=round(self.teo * 0.85)), reg, ORA)["posizione"]   # 85%: non è un prezzo
        self.assertEqual(p["prezzo_origine"], "gemello")
        p = O.build(W3, CAT, reg, ORA)["posizione"]                                                       # denaro vero
        self.assertEqual((p["prezzo_ora"], p["prezzo_indicativo"], p["prezzo_origine"]), (3340.0, False, "denaro"))

    def test_gemello_senza_prezzo_a_termine(self):
        """R2: lineare senza denaro e gemello senza prezzo a termine dava prezzo 0,0 e risultato −100%."""
        gid = self.c["id"].replace("_UM", "")
        cat = [c | {"termine": None} if c["id"] == gid else c for c in self._cat(self.c["id"], denaro=None)]
        self.assertIsNone(O._usd(next(c for c in cat if c["id"] == gid), "denaro"))
        p = O.build(W3, cat, O.aggiorna_registro([], W3, CAT, ORA), ORA)["posizione"]
        self.assertGreater(p["prezzo_ora"], 3000)
        self.assertGreater(p["risultato_pct"], -1)

    def test_valore_al_netto_della_commissione_di_vendita(self):
        """L7: il valore dell'opzione aperta è quello che la vendita registrerebbe adesso."""
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        p = O.build(W3, CAT, reg, ORA)["posizione"]
        v = O.aggiorna_registro(reg, {"status": "nessuno", "price": 60144.0, "capital": 45000.0}, CAT, ORA)[0]
        self.assertEqual(p["valore"], v["incasso"])
        self.assertEqual(p["risultato"], v["risultato"])

    def test_scadenza_senza_alcun_prezzo_non_chiude(self):
        """R3: scadenza passata, regolamento non pubblicato e prezzo di W3.2 assente: la put si chiudeva con BTC a 0 $ (+109,9%)."""
        reg = O.aggiorna_registro([], W3, CAT, ORA)
        dopo = datetime(2026, 12, 26, 9, 0, tzinfo=UTC)
        r = O.aggiorna_registro(reg, W3 | {"price": None}, CAT, dopo, regolamento=lambda iso: None)[0]
        self.assertEqual(r["stato"], "aperta")
        r = O.aggiorna_registro(reg, W3 | {"price": 52000.0}, CAT, dopo, regolamento=lambda iso: None)[0]   # ripiego: dichiarato
        self.assertEqual((r["stato"], r["regolamento_indicativo"]), ("scaduta", True))
        r = O.aggiorna_registro(reg, W3 | {"price": 52000.0}, CAT, dopo, regolamento=lambda iso: 52100.0)[0]
        self.assertNotIn("regolamento_indicativo", r)

    def test_indice_okx_alla_scadenza(self):
        """Regolamento non pubblicato dopo 24 ore: media dell'indice OKX nei 30 minuti prima della scadenza (04/12: 50.929,61 contro
        il regolamento vero 50.946,89), non il prezzo di W3.2 di un giorno dopo."""
        ts = int(datetime(2026, 12, 11, 8, tzinfo=UTC).timestamp() * 1000)
        visti = []
        def get(path):
            visti.append(path)
            return [[str(ts - 60000 * (i + 1)), "0", "0", "0", str(58000 + i), "1"] for i in range(30)]
        self.assertAlmostEqual(O.indice_okx("2026-12-11T08:00:00+00:00", get), 58014.5)
        self.assertIn(f"after={ts}", visti[0])
        self.assertIsNone(O.indice_okx("2026-12-11T08:00:00+00:00", lambda p: []))
        d = Path(tempfile.mkdtemp())
        (d / "opzioni").mkdir()
        (d / "opzioni_carta.json").write_text((REG_CONGELATO).read_text())
        base = _get_da(CAT)
        O.giro(W3_OGGI, d, datetime(2026, 12, 12, 9, 0, tzinfo=UTC), get=lambda p: get(p) if "index-candles" in p else base(p), quota=0.05)
        r = json.loads((d / "opzioni_carta.json").read_text())[0]
        self.assertEqual((r["stato"], r["prezzo_btc_out"], r["regolamento_indicativo"]), ("scaduta", 58014.5, True))

    def test_capitale_sotto_il_costo_di_un_contratto(self):
        """R4: con un capitale piccolo nasceva una riga "aperta" con 0 contratti e spesa 0."""
        r = O.aggiorna_registro([], W3 | {"capital": 500.0}, CAT, ORA)[0]
        self.assertEqual(r["stato"], "non registrata")
        self.assertIn("un contratto", r["nota"])

    def test_archivio_tiene_il_contratto_aperto(self):
        """D5: con OKX fermo la pagina legge l'ultima catena salvata, ma il contratto aperto ne usciva (fuori dal ±20% o sotto i 7
        giorni) e valore e risultato sparivano."""
        d = Path(tempfile.mkdtemp())
        ID = "BTC-USD_UM-261211-65000-P"
        f = O.archivia(CAT, d, datetime(2026, 12, 6, 0, 5, tzinfo=UTC), 50000.0, sempre=(ID, ID.replace("_UM", "")))
        ids = {c["id"] for c in O.carica_catena(str(f))}
        self.assertTrue({ID, ID.replace("_UM", "")} <= ids)
        d2 = Path(tempfile.mkdtemp())
        (d2 / "opzioni").mkdir()
        (d2 / "opzioni_carta.json").write_text((REG_CONGELATO).read_text())
        O.giro(W3_OGGI | {"price": 50000.0}, d2, datetime(2026, 12, 6, 0, 5, tzinfo=UTC), get=_get_da([c | {"termine": 50000.0} for c in CAT]), quota=0.05)
        self.assertIn(ID, {c["id"] for c in O.carica_catena(str(d2 / "opzioni" / "catena_2026-12-06.csv.gz"))})
