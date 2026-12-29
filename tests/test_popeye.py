"""Strategia Popeye dal vivo sulla carta (radar/popeye.py), dati delle operazioni e pagina «Popeye» in Altro (29/12/2026). Niente rete."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import dashboard as D, popeye as P, popeye_motore as M
from tests.test_popeye_motore import BASE, CODA, candele, scenario
from tests.test_scanner_ux import NelBrowser as _Base

ROOT = Path(__file__).resolve().parents[1]
OPS = json.loads((ROOT / "radar" / "popeye_dati" / "operazioni.json").read_text())["operazioni"]


def mercato():
    """Scenario short del motore con volume sull'uscita; chiusure giornaliere in discesa, così il trend di fondo è a favore."""
    p, i0 = scenario(CODA); d = candele(p, (i0 + 150, i0 + 175, 5.0)) * [10, 10, 10, 10, 1]
    g = pd.Series(range(3000, 2700, -1), index=pd.date_range(end=d.index[-1].normalize(), periods=300, freq="D"), dtype=float)
    return d, g, i0


def giri(d, g, da, a, S=None, ritardo=5):
    """Il modulo ora per ora fra le candele da e a, come nel giro orario."""
    t = d.index[da].ceil("h"); testi = []
    while t <= d.index[a]:
        ora = t + pd.Timedelta(minutes=ritardo); S = P.giro(S, ora, lambda x: (d[d.index < t], g[g.index < ora.normalize()])); testi += [x["testo"] for x in S["avvisi"]]; S["avvisi"] = []
        S = json.loads(json.dumps(S, default=float)); t += pd.Timedelta(hours=1)
    return S, testi


@mock.patch.object(P, "ASSET", ("BTC",))
@mock.patch.object(P, "ORE", (4,))
class DalVivo(unittest.TestCase):
    def test_uguale_al_test_storico(self):
        d, g, i0 = mercato(); S, testi = giri(d, g, i0, len(d) - 1); att = M.simula([M.Serie(M.griglia(d), s, 4, g) for s in (-1, 1)], "V5")
        self.assertEqual(len(att), 1); self.assertEqual(len(S["chiuse"]), 1); c, x = S["chiuse"][0], att[0]
        self.assertEqual((c["ingresso"], c["uscita"], c["motivo"], c["lato"]), (str(x["ingresso"]), str(x["uscita"]), "obiettivo", "short")); self.assertAlmostEqual(c["r"], x["r"], places=3)
        self.assertEqual(S["riepilogo"]["operazioni"], 1); self.assertAlmostEqual(S["riepilogo"]["conto"], 10000 * (1 + .01 * c["r"]), delta=.5)
        self.assertIn("ordine a", testi[0]); self.assertIn("chiusa +", testi[-1])
        for t in testi:
            self.assertRegex(t.split("\n")[0], r"<b>Strategia Popeye · BTC SHORT · "); self.assertIn("nessun ordine reale", t); self.assertNotIn("$-", t)

    def test_ripetere_il_giro_non_ripete_nulla(self):
        d, g, i0 = mercato(); S, testi = giri(d, g, i0, len(d) - 1); prima = json.dumps(S["flussi"]) + json.dumps(S["chiuse"]); ora = d.index[-1].floor("h") + pd.Timedelta(minutes=7)
        S = P.giro(S, ora, lambda x: (d[d.index < ora.floor("h")], g)); self.assertEqual(json.dumps(S["flussi"]) + json.dumps(S["chiuse"]), prima); self.assertEqual(S["avvisi"], [])

    def test_segnale_vecchio_perso_e_niente_ingressi_retrodatati(self):
        d, g, i0 = mercato(); x = M.simula([M.Serie(M.griglia(d), s, 4, g) for s in (-1, 1)], "V5")[0]; avvio = P.giro(None, x["t"] - pd.Timedelta(hours=2), lambda a: (d[d.index < x["t"] - pd.Timedelta(hours=2)], g))
        S = P.giro(json.loads(json.dumps(avvio, default=float)), x["t"] + pd.Timedelta(hours=5), lambda a: (d[d.index < x["t"] + pd.Timedelta(hours=5)], g)); f = S["flussi"]["BTC|4"]
        self.assertEqual((f["ordine"], f["persi"], S["avvisi"]), (None, 1, []))
        S = P.giro(json.loads(json.dumps(avvio, default=float)), x["t"] + pd.Timedelta(minutes=80), lambda a: (d[d.index < x["t"] + pd.Timedelta(minutes=75)], g)); o = S["flussi"]["BTC|4"]["ordine"]
        self.assertGreaterEqual(pd.Timestamp(o["attiva"]), x["t"] + pd.Timedelta(minutes=80))

    def test_dati_non_arrivati(self):
        def ko(a): raise ValueError("rete")
        S = P.giro(None, BASE, ko); self.assertEqual((S["livelli"], S["errori"]), ({}, ["BTC: ValueError"]))

    def test_avvisi_in_coda(self):
        ora = pd.Timestamp("2026-12-29 12:05"); S = dict(avvisi=[dict(t=str(ora - pd.Timedelta(hours=4)), testo="vecchio"), dict(t=str(ora), testo="a"), dict(t=str(ora), testo="b")]); visti = []
        P.invia(S, ora, lambda t, disable_notification: visti.append((t, disable_notification)) or t == "a"); self.assertEqual(visti, [("a", False), ("b", False)]); self.assertEqual([a["testo"] for a in S["avvisi"]], ["b"])
        P.invia(S, pd.Timestamp("2026-12-29 14:05"), lambda t, disable_notification: 7); self.assertEqual(S["avvisi"], [])
        visti.clear(); S["avvisi"] = [dict(t="2026-12-29 23:05:00", testo="n")]; P.invia(S, pd.Timestamp("2026-12-29 23:05"), lambda t, disable_notification: visti.append(disable_notification) or 1); self.assertEqual(visti, [True])

    def test_avviso_long_con_prezzi_veri(self):
        o = dict(lato=1, stato="attesa", entra=-48000.0, stop0=-47000.0, stop=-47000.0, meta=-50000.0, basso=-52000.0, alto=-47800.0, rr=4.0, quota=1.0, scade=pd.Timestamp("2026-12-30 12:15")); t = P.avviso(o, "BTC", 4, ["ordine"], None)
        self.assertIn("BTC LONG · ordine a $48.000", t); self.assertIn("Stop: $47.000", t); self.assertIn("range 4h $47.800–$52.000", t); self.assertIn("1:4,0", t); self.assertIn("30/12 13:15", t)


class Operazioni(unittest.TestCase):
    def test_diario_di_settembre(self):
        s = [o for o in OPS if o["fonte"].endswith("2099159905026396524") and o["r"] is not None]; self.assertEqual(len(s), 14); self.assertAlmostEqual(sum(o["r"] for o in s), 16.05)

    def test_forma(self):
        self.assertEqual(len({o["id"] for o in OPS}), len(OPS))
        for o in OPS:
            self.assertIn(o["lato"], ("long", "short")); self.assertIn(o["stato"], ("attesa", "aperta", "chiusa", "annullata")); self.assertEqual(o["stato"] == "chiusa", o["r"] is not None, o["id"]); self.assertTrue(o["fonte"].startswith("https://x.com/SailorManCrypto/"))
            self.assertRegex(o["pubblicata"], r"^\d{4}-\d\d-\d\d$"); self.assertIsInstance(o["dal_vivo"], bool)

    def test_riservate_solo_dopo_la_chiusura_e_senza_livelli(self):
        """Il repository è pubblico: di un post per abbonati si registrano solo mercato, lato e R, e solo a operazione chiusa."""
        for o in OPS:
            if o["riservata"]: self.assertEqual((o["stato"], o["ingresso"], o["stop"], o["obiettivi"], o["nota"]), ("chiusa", None, None, [], None), o["id"])


    def test_annunciate_prima_dell_esito(self):
        """Il diario di settembre è uscito a operazioni finite: non può contare come dal vivo. Le riservate dichiarano sempre quando sono uscite."""
        for o in OPS:
            if o["dal_vivo"]: self.assertLessEqual(o["pubblicata"], o["al"] or o["pubblicata"], o["id"])
            if o["fonte"].endswith("2099159905026396524"): self.assertFalse(o["dal_vivo"], o["id"])


class Pubblicazione(unittest.TestCase):
    def test_file_e_assenze(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); (t / "data").mkdir()
            with mock.patch.object(D, "ROOT", t):
                js, d = D.pubblica_popeye(t / "site"); self.assertRegex(js, r"^popeye\.js\?v=\w{10}$"); self.assertFalse(d["carta"])
                (t / "data" / "popeye_carta.json").write_text(json.dumps(dict(avvio="a", aggiornato="b", flussi={}, livelli={}, chiuse=[], riepilogo={}, avvisi=[dict(testo="x")])))
                js, d2 = D.pubblica_popeye(t / "site"); self.assertTrue(d2["carta"]); self.assertNotEqual(d["v"], d2["v"]); self.assertNotIn("avvisi", (t / "site" / "popeye" / "carta.json").read_text())
            with mock.patch.object(D, "POPEYE_DATI", t / "assente"): self.assertIsNone(D.pubblica_popeye(t / "site"))


def carta():
    v = dict(visto=None, persi=0, ignorati=0); lv = dict(prezzo=48307.2, trend=-1, alto=50700.0, basso=45000.0)
    short = dict(lato=-1, stato="aperta", prezzo=50400.0, entra=50400.0, stop=50400.0, meta=47850.0, basso=45000.0, quota=.5, ingresso="2026-12-29 09:15:00", scade="2026-12-30 09:15:00")
    lng = dict(lato=1, stato="attesa", entra=-1510.5, stop=-1498.2, meta=-1550.0, basso=-1590.0, quota=1.0, scade="2026-12-30 09:15:00")
    c = dict(asset="BTC", ore=1, lato="short", uscita="2026-12-29 11:00:00", ingresso="2026-12-29 02:15:00", motivo="stop", r=-1.08)
    return dict(avvio="2026-12-29 12:05:00", aggiornato="2026-12-29 14:05:00", flussi={"BTC|4": {**v, "ordine": short}, "BTC|1": {**v, "ordine": None}, "ETH|4": {**v, "ordine": lng}, "ETH|1": {**v, "ordine": None}},
                livelli={"BTC|4": lv, "BTC|1": lv, "ETH|4": dict(prezzo=1549.1, trend=1, alto=None, basso=None), "ETH|1": dict(prezzo=1549.1, trend=1, alto=None, basso=None)}, chiuse=[c], riepilogo=P.riassunto([c]))


class NelBrowser(_Base):
    for _n in [n for n in dir(_Base) if n.startswith("test_")]:
        locals()[_n] = None
    del _n

    def apri(self, w=400, h="#popeye", dati=True, tema=None):
        pg = self.b.new_context(viewport={"width": w, "height": 860}).new_page(); self.errs, self.rete = [], []
        pg.on("pageerror", lambda e: self.errs.append(str(e))); pg.on("request", lambda r: self.rete.append(r.url))
        if tema: pg.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.dataset.theme='{tema}')")
        def via(r):
            u = r.request.url
            if "popeye/carta.json" in u: return r.fulfill(status=200, content_type="application/json", body=json.dumps(carta())) if dati else r.abort()
            if not dati and "popeye/" in u: return r.abort()
            return r.continue_() if "127.0.0.1" in u else r.abort()
        pg.route("**/*", via)
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/index.html?demo=1{h}", wait_until="load"); return pg

    def con_carta(self, pg):
        """Il sito di prova può non avere lo stato dal vivo: lo si dichiara presente e si ricarica la pagina Popeye."""
        pg.wait_for_selector("#poB [data-tab], #poB button"); pg.evaluate("() => { R._popeye_dati.carta = true; }"); pg.evaluate("() => { document.getElementById('poB').textContent = ''; const s = document.createElement('script'); s.src = R._popeye + '&x=1'; document.head.appendChild(s); }"); pg.wait_for_selector(".poC dl")

    def test_schede_e_contenuti(self):
        for w in (360, 400, 1280):
            pg = self.apri(w); self.con_carta(pg); t = pg.inner_text("#poB")
            for x in ("BTC · range 4h", "SHORT · aperta", "$50.400 (in pari)", "LONG · ordine in attesa", "$1.510,5", "58% del range", "Nessun range valido", "ETH LONG", "Esito non ricevuto", "+23,45R", "$9.892", "Popeye, dichiarato"): self.assertIn(x, t, w)
            for k in ("ora", "ops", "cfr", "reg"):
                pg.click(f'#poB [data-tab="{k}"]'); self.assertLessEqual(pg.evaluate("document.documentElement.scrollWidth"), w, (w, k))
            self.assertIn("non ha retto", pg.inner_text("#poB")); self.assertEqual(pg.locator("#poTe tbody tr").count(), 6); self.assertEqual(pg.locator("#poT2 tbody tr").count(), 2); self.assertEqual(self.errs, []); pg.close()

    def test_operazioni_filtro_e_grafico(self):
        pg = self.apri(); self.con_carta(pg); pg.click('[data-tab="ops"]'); self.assertEqual(pg.locator("#poOp tbody tr").count(), 27); self.assertEqual(pg.locator("#poG [data-i]").count(), 25)
        pg.click('[data-chi="algoritmo"]'); self.assertEqual(pg.locator("#poOp tbody tr").count(), 1); self.assertIn("−1,08R", pg.inner_text("#poOp"))
        pg.locator("#poG [data-i]").nth(3).dispatch_event("click"); self.assertIn("BTC long +4,60R", pg.inner_text(".poT")); self.assertIn("Totale fin qui +10,40R", pg.inner_text(".poT")); self.assertEqual(self.errs, []); pg.close()

    def test_confronto_senza_operazioni_a_posteriori(self):
        pg = self.apri(); self.con_carta(pg); pg.click('[data-tab="cfr"]'); r = pg.locator("#poCf tbody tr").first.locator("td").all_inner_texts(); self.assertEqual(r, ["0", "1"]); t = pg.inner_text("#poB"); self.assertIn("almeno 30", t); self.assertRegex(t, r"(?is:prima dell.esito\s+\+0,10R\s+8 operazioni.*visibile\s+\+23,35R\s+17 operazioni)"); pg.close()

    def test_menu_e_dati_assenti(self):
        pg = self.apri(400, "#altro"); self.assertFalse([u for u in self.rete if "popeye" in u]); pg.click('#v-altro a[href="#popeye"]'); pg.wait_for_selector("#poB [data-tab]"); self.assertEqual(self.errs, []); pg.close()
        pg = self.apri(dati=False); pg.wait_for_selector("#poB button"); self.assertIn("Riprova", pg.inner_text("#poB")); pg.close()


if __name__ == "__main__":
    unittest.main()
