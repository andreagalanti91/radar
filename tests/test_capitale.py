"""Capitale dell'utente per W3.2 (04/12/2026): in Profilo → Il mio capitale si imposta il capitale della strategia e la quota su BTC
(ETH = resto); Oggi, Posizioni e Opzioni riscalano gli importi in dollari per asset (importo × capitale dell'utente sull'asset /
capitale del report), le percentuali non cambiano. Non impostato: resta l'esempio del report, dichiarato. Salvataggio in
user_metadata.strategia (window.CapU nel template), con copia locale usata anche senza sessione (anteprima demo).
Niente rete esterna: finto client Supabase come in tests/test_profilo.py."""
import functools
import http.server
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from radar import dashboard

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
PROF = (ROOT / "radar" / "pages" / "profilo.html").read_text()
FINTO = {"url": "https://finto.supabase.co", "anon": "sb_publishable_finto"}
# report pubblicato del 04/12/2026 ridotto alle chiavi lette da Oggi, Posizioni e Opzioni: BTC ed ETH short aperti su 30.000 $ ciascuno
REPORT = {'date': '2026-12-03',
 'price': 52853.16,
 'weekly': {'date': '2026-12-03',
            'week': '2026-11-29',
            'price': 52853.16,
            'atr_d': 3190.6717,
            'atr_w': 7020.9503,
            'ema21': 72977.0447,
            'sma40': 71779.9555,
            'ema20': 72882.6208,
            'flow': -0.0508,
            'fund7': 0.0002,
            'regime': 'short',
            'trend_age': 0,
            'macd': -3149.7977,
            'macd_sig': -448.6508,
            'f1_ok': True,
            'old_trend': 16,
            'ema20_up': False,
            'sma40_dn': True,
            'sma40_4w': 72337.155,
            'chart': {'o': [80154.09, 78354.01, 74851.44, 65351.05, 61271.09],
                      'h': [81971.0, 81196.01, 75599.22, 65696.16, 64603.12],
                      'l': [76325.98, 73510.0, 62006.0, 55130.0, 57300.38],
                      'c': [78354.0, 74851.44, 65351.05, 61271.08, 60013.02],
                      'ema21': [76770.4, 76595.95, 75573.68, 74273.45, 72977.04],
                      'sma40': [72337.15, 72284.24, 72159.75, 71970.71, 71779.96],
                      'macd': [3266.45, 2288.59, 303.41, -1642.14, -3149.8],
                      'sig': [3519.54, 3109.22, 2173.95, 901.92, -448.65],
                      'd': ['2026-11-01', '2026-11-08', '2026-11-15', '2026-11-22', '2026-11-29']},
            'capital': 30000.0,
            'share': 1.0,
            'asset': 'BTC',
            'asset_share': 1.0,
            'status': 'aperto',
            'side': 'short',
            'signal_date': '2026-11-15',
            'entry': '2026-11-16',
            'entry_px': 65285.7,
            'market': 'perp',
            'expo': 0.972,
            'stop0': 82163.3,
            'trail': 70405.54,
            'best': 52853.16,
            'move_pct': 19.04,
            'pnl_pct': 18.66,
            'notional': 29160.0,
            'qty': 0.4467,
            'dist_now': False,
            'trail_usd': -2287.0,
            'btc': 0.4467,
            'uscite': {'side': 'short',
                       'entry_px': 65285.7,
                       'price': 52853.16,
                       'trail': {'level': 70405.54,
                                 'check': 'ogni ora',
                                 'atr_w': 7020.95,
                                 'best': 52853.16,
                                 'soglia': 47733.32,
                                 'soglia_dist_pct': -9.69,
                                 'soglia_ok': False,
                                 'pct_price': -7.84,
                                 'pct_cap': -7.63,
                                 'usd': -2289.0,
                                 'esito': 'perdita'},
                       'ema21': {'level': 72977.04,
                                 'check': 'chiusura settimanale',
                                 'soglia': 65285.7,
                                 'soglia_dist_pct': -10.54,
                                 'soglia_ok': False,
                                 'settimane': 6,
                                 'pct_price': -11.78,
                                 'pct_cap': -11.46,
                                 'usd': -3439.0,
                                 'esito': 'perdita'},
                       'dist': {'check': 'chiusura della domenica',
                                'fund7': 0.00016323999999999988,
                                'fund_soglia': -0.0003,
                                'fund_ok': False,
                                'flow': -0.05076557337389879,
                                'flow_ok': False,
                                'attiva': False,
                                'pct_price': 19.04,
                                'pct_cap': 18.54,
                                'usd': 5563.0,
                                'esito': 'profitto'},
                       'calc': {'sg': -1, 'expo': 0.972, 'fee': 0.0005, 'slip': 0.001, 'pnl_pct': 18.66, 'px0': 52853.16, 'capital': 30000.0}},
            'history': {'start': '2021-01-01',
                        'trades': [{'signal': '2026-05-24',
                                    'entry': '2026-05-25',
                                    'side': 'short',
                                    'market': 'perp',
                                    'expo': 1.0,
                                    'entry_px': 76987.9,
                                    'exit': '2026-08-20',
                                    'exit_px': 73286.56,
                                    'reason': 'trail',
                                    'move_pct': 4.81,
                                    'pnl_pct': 5.73,
                                    'pnl2_pct': 11.46},
                                   {'signal': '2026-08-23',
                                    'entry': '2026-08-24',
                                    'side': 'long',
                                    'market': 'spot',
                                    'expo': 1.0,
                                    'entry_px': 77811.73,
                                    'exit': '2026-11-09',
                                    'exit_px': 74776.59,
                                    'reason': 'ema',
                                    'move_pct': -3.9,
                                    'pnl_pct': -4.1,
                                    'pnl2_pct': -9.38},
                                   {'signal': '2026-11-15',
                                    'entry': '2026-11-16',
                                    'side': 'short',
                                    'market': 'perp',
                                    'expo': 0.972,
                                    'entry_px': 65285.7,
                                    'exit': None,
                                    'exit_px': None,
                                    'reason': 'open',
                                    'move_pct': 19.04,
                                    'pnl_pct': 18.66,
                                    'pnl2_pct': 37.31}],
                        'm1': {'n': 14,
                               'per_year': 2.37,
                               'win_rate': 92.9,
                               'avg_pct': 18.35,
                               'worst_pct': -4.1,
                               'best_pct': 52.2,
                               'total_pct': 831.1,
                               'max_dd_pct': -21.1,
                               'mar': 39.33,
                               'years': {'2021': 91.9, '2022': 19.4, '2023': 46.1, '2024': 102.7, '2025': 4.9, '2026': 30.8}},
                        'm2': {'n': 14,
                               'per_year': 2.37,
                               'win_rate': 92.9,
                               'avg_pct': 34.87,
                               'worst_pct': -9.38,
                               'best_pct': 100.44,
                               'total_pct': 4492.8,
                               'max_dd_pct': -35.2,
                               'mar': 127.5,
                               'years': {'2021': 205.2, '2022': 39.2, '2023': 85.8, '2024': 229.4, '2025': 8.9, '2026': 62.2}},
                        'final_10k_1x': 93114.0,
                        'final_10k_2x': 459279.0}},
 'weekly_eth': {'date': '2026-12-03',
                'week': '2026-11-29',
                'price': 1614.46,
                'atr_d': 101.0199,
                'atr_w': 276.2087,
                'ema21': 2158.8168,
                'sma40': 2114.371,
                'ema20': 2154.0614,
                'flow': 0.3531,
                'fund7': 0.0002,
                'regime': 'short',
                'trend_age': 0,
                'macd': -142.4655,
                'macd_sig': -41.9733,
                'f1_ok': True,
                'old_trend': 16,
                'ema20_up': False,
                'sma40_dn': True,
                'sma40_4w': 2137.8945,
                'chart': {'o': [2329.86, 2275.3, 2127.46, 1835.35, 1724.34],
                          'h': [2391.55, 2450.0, 2160.5, 1866.89, 1845.07],
                          'l': [2174.08, 2060.0, 1711.08, 1538.0, 1603.23],
                          'c': [2275.31, 2127.46, 1835.35, 1724.33, 1656.21],
                          'ema21': [2317.0, 2299.77, 2257.55, 2209.08, 2158.82],
                          'sma40': [2137.89, 2134.33, 2127.97, 2121.91, 2114.37],
                          'macd': [90.71, 45.66, -25.47, -89.83, -142.47],
                          'sig': [125.25, 98.72, 57.32, 8.27, -41.97],
                          'd': ['2026-11-01', '2026-11-08', '2026-11-15', '2026-11-22', '2026-11-29']},
                'capital': 30000.0,
                'share': 1.0,
                'asset': 'ETH',
                'asset_share': None,
                'status': 'aperto',
                'side': 'short',
                'signal_date': '2026-11-08',
                'entry': '2026-11-09',
                'entry_px': 2125.33,
                'market': 'perp',
                'expo': 0.813,
                'stop0': 2781.43,
                'trail': 2304.98,
                'best': 1614.46,
                'move_pct': 24.04,
                'pnl_pct': 19.64,
                'notional': 24390.0,
                'qty': 11.4759,
                'dist_now': False,
                'trail_usd': -2062.0,
                'uscite': {'side': 'short',
                           'entry_px': 2125.33,
                           'price': 1614.46,
                           'trail': {'level': 2304.98,
                                     'check': 'ogni ora',
                                     'atr_w': 276.21,
                                     'best': 1614.46,
                                     'soglia': 1434.81,
                                     'soglia_dist_pct': -11.13,
                                     'soglia_ok': False,
                                     'pct_price': -8.45,
                                     'pct_cap': -6.91,
                                     'usd': -2072.0,
                                     'esito': 'perdita'},
                           'ema21': {'level': 2158.82,
                                     'check': 'chiusura settimanale',
                                     'soglia': 2125.33,
                                     'soglia_dist_pct': -1.55,
                                     'soglia_ok': False,
                                     'settimane': 1,
                                     'pct_price': -1.58,
                                     'pct_cap': -1.31,
                                     'usd': -392.0,
                                     'esito': 'perdita'},
                           'dist': {'check': 'chiusura della domenica',
                                    'fund7': 0.00017023999999999997,
                                    'fund_soglia': -0.0003,
                                    'fund_ok': False,
                                    'flow': 0.3531196202306115,
                                    'flow_ok': True,
                                    'attiva': False,
                                    'pct_price': 24.04,
                                    'pct_cap': 19.55,
                                    'usd': 5864.0,
                                    'esito': 'profitto'},
                           'calc': {'sg': -1, 'expo': 0.813, 'fee': 0.0005, 'slip': 0.001, 'pnl_pct': 19.64, 'px0': 1614.46, 'capital': 30000.0}},
                'history': {'start': '2021-01-01',
                            'trades': [{'signal': '2026-05-03',
                                        'entry': '2026-05-04',
                                        'side': 'short',
                                        'market': 'perp',
                                        'expo': 0.656,
                                        'entry_px': 2320.33,
                                        'exit': '2026-08-19',
                                        'exit_px': 2162.46,
                                        'reason': 'trail',
                                        'move_pct': 6.8,
                                        'pnl_pct': 4.9,
                                        'pnl2_pct': 9.8},
                                       {'signal': '2026-08-23',
                                        'entry': '2026-08-24',
                                        'side': 'long',
                                        'market': 'spot',
                                        'expo': 0.918,
                                        'entry_px': 2465.88,
                                        'exit': '2026-11-02',
                                        'exit_px': 2273.02,
                                        'reason': 'ema',
                                        'move_pct': -7.82,
                                        'pnl_pct': -7.36,
                                        'pnl2_pct': -15.34},
                                       {'signal': '2026-11-08',
                                        'entry': '2026-11-09',
                                        'side': 'short',
                                        'market': 'perp',
                                        'expo': 0.813,
                                        'entry_px': 2125.33,
                                        'exit': None,
                                        'exit_px': None,
                                        'reason': 'open',
                                        'move_pct': 24.04,
                                        'pnl_pct': 19.64,
                                        'pnl2_pct': 39.28}],
                            'm1': {'n': 15,
                                   'per_year': 2.53,
                                   'win_rate': 60.0,
                                   'avg_pct': 12.12,
                                   'worst_pct': -21.42,
                                   'best_pct': 74.47,
                                   'total_pct': 304.9,
                                   'max_dd_pct': -27.5,
                                   'mar': 11.08,
                                   'years': {'2021': 104.3, '2022': -3.9, '2023': 21.7, '2024': 27.9, '2025': 14.0, '2026': 16.3}},
                            'm2': {'n': 15,
                                   'per_year': 2.53,
                                   'win_rate': 60.0,
                                   'avg_pct': 23.01,
                                   'worst_pct': -43.53,
                                   'best_pct': 143.1,
                                   'total_pct': 728.1,
                                   'max_dd_pct': -53.0,
                                   'mar': 13.73,
                                   'years': {'2021': 225.6, '2022': -8.2, '2023': 36.2, '2024': 25.7, '2025': 25.0, '2026': 29.5}},
                            'final_10k_1x': 40486.0,
                            'final_10k_2x': 82815.0}},
 'opzioni': {'aggiornato': '2026-12-04T14:03+00:00',
             'capitale': 30000,
             'quota_pct': 5.0,
             'budget': 1500,
             'azione': 'tieni',
             'titolo': 'Opzione aperta: tenere (7 giorni alla scadenza)',
             'testo': "Si vende quando W3.2 esce. Se arriva alla scadenza l'incasso è automatico e non si rinnova.",
             'regole': [],
             'registro': [{'chiave': '2026-11-15|short',
                           'verso': 'short',
                           'segnale': '2026-11-15',
                           'entra': '2026-11-16',
                           'prezzo_btc_in': 65285.7,
                           'capitale': 30000.0,
                           'quota': 0.05,
                           'stato': 'aperta',
                           'id': 'BTC-USD_UM-261211-65000-P',
                           'tipo': 'put',
                           'strike': 65000.0,
                           'scadenza': '2026-12-11',
                           'scadenza_iso': '2026-12-11T08:00:00+00:00',
                           'registrata': '2026-11-16T00:00+00:00',
                           'prezzo_in': 2774.64,
                           'vol_in_pct': None,
                           'contratti': 53,
                           'btc': 0.53,
                           'spesa': 1480.94,
                           'nota': None}],
             'storico': [],
             'posizione': {'chiave': '2026-11-15|short',
                           'verso': 'short',
                           'segnale': '2026-11-15',
                           'entra': '2026-11-16',
                           'prezzo_btc_in': 65285.7,
                           'capitale': 30000.0,
                           'quota': 0.05,
                           'stato': 'aperta',
                           'id': 'BTC-USD_UM-261211-65000-P',
                           'tipo': 'put',
                           'strike': 65000.0,
                           'scadenza': '2026-12-11',
                           'scadenza_iso': '2026-12-11T08:00:00+00:00',
                           'registrata': '2026-11-16T00:00+00:00',
                           'prezzo_in': 2774.64,
                           'vol_in_pct': None,
                           'contratti': 53,
                           'btc': 0.53,
                           'spesa': 1480.94,
                           'nota': None,
                           'giorni': 6.7,
                           'prezzo_ora': 5.0,
                           'prezzo_indicativo': False,
                           'valore': 2.65,
                           'risultato': -1478.29,
                           'risultato_pct': -4.93,
                           'vol_ora_pct': 83},
             'dati': {'fonte': 'OKX', 'aggiornati': '2026-12-04T14:03+00:00', 'ritardo': False, 'nota': None}}}
# finto supabase-js con una sessione già attiva: updateUser unisce i metadati, li registra in window.__meta e avvisa (USER_UPDATED)
STUB = """window.__meta = null; window.supabase = { createClient: () => { const subs = [];
  const sess = { user: { email: "mario.rossi@example.com", user_metadata: window.__meta0 || {} } };
  const auth = {
    onAuthStateChange(f) { subs.push(f); return { data: { subscription: { unsubscribe() {} } } }; },
    async getSession() { return { data: { session: sess } }; },
    async signOut() { subs.forEach(f => f("SIGNED_OUT", null)); return { error: null }; },
    async updateUser(x) { window.__meta = x.data; sess.user = { email: sess.user.email, user_metadata: Object.assign({}, sess.user.user_metadata, x.data) };
      subs.forEach(f => f("USER_UPDATED", sess)); return { data: { user: sess.user }, error: null }; } };
  return { auth, from() { return { select() { return { order: async () => ({ data: [], error: null }) }; } }; } }; } };"""
PX_B, PX_E = REPORT["weekly"]["price"], REPORT["weekly_eth"]["price"]
# importi letti dalla pagina al prezzo del report: risultato sul capitale per asset, totale, uscite e testo delle schede
LEGGI = f"""(() => {{ const b = capAt(R.weekly, {PX_B}), e = capAt(R.weekly_eth, {PX_E}), t = posTotQ();
  return {{ b, e, t, oggi: $("posLine").innerText, btc: $("wkHero").innerText, eth: $("ethCard").innerText, cap: $("psCap").innerText,
    op: $("opPosB").innerText, opLine: $("opLine").innerText, reg: $("opRegB").innerText }}; }})()"""


def usd(x):
    return ("−" if round(x) < 0 else "") + "$" + f"{abs(round(x)):,}".replace(",", ".")


class Codice(unittest.TestCase):
    def test_capitale_letto_dal_report_e_salvato_nel_profilo(self):
        cu = T[T.index("const CapU = window.CapU = {"):T.index("const capAt = ")]
        self.assertNotRegex(cu, r"30[._]?000|60[._]?000")                       # capitale d'esempio letto dai dati, mai scritto fisso
        self.assertIn("A.updateMeta({ strategia: s })", cu)                      # stesso meccanismo dell'aliquota: user_metadata
        self.assertIn('localStorage.getItem("radarCapS")', cu)                   # ripiego locale
        self.assertIn("Capitale della strategia", PROF)
        self.assertIn("Capitale di partenza del Wallet", PROF)                   # i due capitali restano distinti
        self.assertIn("[100, 70, 50, 30, 0]", PROF)                              # scorciatoie 100/0 · 70/30 · 50/50 · 30/70 · 0/100

    def test_simulatore_non_toccato(self):
        sim = T[T.index("// ---- simulatore: trade di W3.2 dal 2021"):T.index("// obiettivo: di default capitale")]
        self.assertNotIn("CapU", sim)
        self.assertIn('<input id="simCap" type="number" inputmode="decimal" min="100" step="1000" value="10000"', T)   # il suo importo, scelto lì


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        with mock.patch.object(dashboard, "supabase_config", return_value=FINTO):
            dashboard.render(REPORT, d / "on" / "index.html")

        class Q(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=cls.tmp.name))
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        try:
            cls.p = sync_playwright().start()
            cls.b = cls.p.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.srv.shutdown()
            cls.srv.server_close()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.p.stop()
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.tmp.cleanup()

    def pagina(self, path="on/index.html?demo=1#oggi", w=400, init=""):
        ctx = self.b.new_context(viewport={"width": w, "height": 860})
        ctx.add_init_script(STUB)
        if init:
            ctx.add_init_script(init)
        pg = ctx.new_page()
        self.errs = []
        pg.on("pageerror", lambda e: self.errs.append(str(e)))
        pg.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        pg.goto(f"http://127.0.0.1:{self.srv.server_port}/{path}")
        pg.wait_for_selector("#posLine .k-list", state="attached")
        return ctx, pg

    def imposta(self, pg, val):
        pg.evaluate("v => window.CapU.set(v)", val)
        return pg.evaluate(LEGGI)

    def test_non_impostato_resta_l_esempio(self):
        W, E = REPORT["weekly"], REPORT["weekly_eth"]
        ctx, pg = self.pagina()
        self.assertIsNone(pg.evaluate("window.CapU.get()"))
        A = pg.evaluate(LEGGI)
        self.assertAlmostEqual(A["b"]["usd"], 30000 * W["pnl_pct"] / 100, places=6)       # importi identici a prima: capitale del report
        self.assertAlmostEqual(A["e"]["usd"], 30000 * E["pnl_pct"] / 100, places=6)
        self.assertEqual((A["b"]["cap"], A["e"]["cap"]), (30000, 30000))
        self.assertAlmostEqual(A["t"]["pct"], (A["b"]["usd"] + A["e"]["usd"]) / 60000 * 100, places=6)
        self.assertIn("Esempio su $60.000 · Imposta il tuo capitale", A["oggi"])          # esempio dichiarato, in Oggi e in Posizioni
        self.assertIn("Esempio su $60.000 · Imposta il tuo capitale", A["cap"])
        self.assertEqual(pg.get_attribute("#posLine .capL a", "href"), "#profilo")
        self.assertIn(usd(W["uscite"]["trail"]["usd"]), A["btc"])                         # uscite: importi del report
        self.assertIn(usd(E["uscite"]["ema21"]["usd"]), A["eth"])
        self.assertIn("sul capitale · prezzo: ", A["eth"])
        self.assertIn("53 contratti", A["op"])
        self.assertIn("−$1.478", A["op"])
        self.assertIn("$1.481", A["op"])
        self.assertIn("−$1.478", A["opLine"])
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_10000_con_70_30(self):
        W, E = REPORT["weekly"], REPORT["weekly_eth"]
        ctx, pg = self.pagina()
        A = pg.evaluate(LEGGI)
        B = self.imposta(pg, {"cap": 10000, "btc": 70})
        self.assertAlmostEqual(B["b"]["usd"], A["b"]["usd"] * 7000 / 30000, places=6)     # BTC × 7.000/30.000, ETH × 3.000/30.000
        self.assertAlmostEqual(B["e"]["usd"], A["e"]["usd"] * 3000 / 30000, places=6)
        self.assertEqual((B["b"]["pct"], B["e"]["pct"]), (A["b"]["pct"], A["e"]["pct"]))  # le percentuali non cambiano
        self.assertAlmostEqual(B["t"]["usd"], B["b"]["usd"] + B["e"]["usd"], places=6)    # totale = somma dei due riscalati
        self.assertAlmostEqual(B["t"]["pct"], B["t"]["usd"] / 10000 * 100, places=6)      # % del totale sui pesi dell'utente
        for k in ("oggi", "cap"):
            self.assertIn("Sul tuo capitale: $10.000 (BTC $7.000 · ETH $3.000) · Modifica", B[k].replace("\n", " "))
        self.assertIn(usd(W["uscite"]["trail"]["usd"] * 7 / 30), B["btc"])                # uscite riscalate
        self.assertIn(usd(E["uscite"]["ema21"]["usd"] * 3 / 30), B["eth"])
        self.assertNotIn(usd(W["uscite"]["trail"]["usd"]), B["btc"])
        mv = (1 - PX_E / E["entry_px"]) * 100                                            # short: movimento dall'ingresso
        self.assertGreater(mv, 0)
        # 05/12/2026: in Posizioni l'importo è quello di Oggi (capAt, stesso prezzo), non più esposizione × movimento
        self.assertIn("Dall'ingresso a " + usd(E["entry_px"]) + f"{B['e']['pct']:+.1f}%".replace(".", ",") + "+" + usd(B["e"]["usd"]), B["eth"])   # numero grande = Oggi: la % (23/12/2026), sotto i $
        self.assertIn("Dall'ingresso a " + usd(W["entry_px"]) + f"{B['b']['pct']:+.1f}%".replace(".", ",") + "+" + usd(B["b"]["usd"]), B["btc"])
        self.assertIn("+" + usd(B["b"]["usd"]), B["oggi"])                                # stesso numero nelle due schede
        self.assertNotIn("sull'esposizione", B["eth"] + B["btc"])
        # Opzioni sul capitale BTC (7.000 $): contratti per difetto (53 × 7/30 = 12,4 → 12) e importi = 12 × importo per contratto
        # del report (A21: prima erano il report × 7/30, cioè 12,4 contratti); la % è il risultato sui 7.000 $
        self.assertIn("12 contratti", B["op"])
        self.assertIn("−$335", B["op"])                                                   # −1.478,29 × 12/53
        self.assertIn("$335la spesa", B["op"].replace("\n", ""))                          # 1.480,94 × 12/53
        self.assertIn("−4,8% del capitale", B["op"])                                      # −334,71 / 7.000
        self.assertIn("−$335", B["opLine"])
        self.assertIn("−$335", B["reg"])
        self.assertNotIn("345", B["op"] + B["opLine"] + B["reg"])
        self.assertNotIn("1.478", B["op"] + B["opLine"] + B["reg"])
        pg.evaluate("window.wkDlgOpen(R.weekly_eth, 'ETH', false)")                       # popup Dettagli: capitale ed esposizione dell'utente
        self.assertIn("Su $3.000", pg.inner_text("#wkPlan"))
        self.assertIn(usd(E["notional"] * 0.1), pg.inner_text("#wkPlan"))
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_quota_eth_zero(self):
        ctx, pg = self.pagina()
        A = pg.evaluate(LEGGI)
        B = self.imposta(pg, {"cap": 10000, "btc": 100})
        self.assertEqual((B["e"]["usd"], B["e"]["cap"]), (0, 0))
        self.assertEqual(B["t"]["n"], 1)                                                  # nel totale solo BTC
        self.assertAlmostEqual(B["t"]["usd"], A["b"]["usd"] / 3, places=6)
        self.assertAlmostEqual(B["t"]["pct"], A["b"]["pct"], places=6)
        riga = pg.locator("#posLine .k-row").nth(1).inner_text()
        self.assertIn("Ethereum", riga)
        self.assertIn("non nel tuo capitale", riga)
        self.assertNotIn("$", pg.locator("#posLine .k-row").nth(1).locator(".rv").inner_text())   # nessun importo ETH in Oggi
        self.assertIn("non nel tuo capitale", B["eth"])                                   # la scheda resta: posizione e movimento %
        self.assertIn("Short aperto", B["eth"])
        self.assertIn("+24,0%", B["eth"])
        self.assertNotIn("sul capitale", B["eth"])
        self.assertNotIn("$", " ".join(pg.locator("#ethCard .psExit .rv").all_inner_texts()))     # uscite senza importi
        self.assertIn("sul capitale · prezzo: ", B["btc"])
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_stesso_numero_grande_in_oggi_e_posizioni(self):
        """05/12/2026 (utente): il numero grande di Posizioni è quello di Oggi (capAt, stesso prezzo), con e senza capitale."""
        Q = """(() => { const r = [...document.querySelectorAll('#posLine .k-row .rv b')].map(e => e.textContent.trim());
          const S = ['#wkHero', '#ethCard'].map(c => document.querySelector(c + ' .k-stat.xl')).filter(e => e);
          return { o: r, p: S.map(e => e.querySelector('.v').textContent.trim()), d: S.map(e => e.querySelector('.d').textContent) }; })()"""
        ctx, pg = self.pagina()
        casi = [("esempio", None), ("10000 70/30", {"cap": 10000, "btc": 70}), ("ETH fuori", {"cap": 10000, "btc": 100})]
        for nome, cap in casi:
            if cap:
                pg.evaluate("v => window.CapU.set(v)", cap)
            for live in (False, True):
                if live:
                    pg.evaluate("setLive(52083.26, 0, 'coinbase'); setLiveE(1588.98, 0, 'coinbase')")
                    pg.wait_for_function("!R.weekly_eth || document.getElementById('ethCard').innerText.includes('1.589')")
                A = pg.evaluate(Q)
                self.assertEqual(A["o"], A["p"], f"{nome}, live={live}")
                for d in A["d"]:
                    self.assertIn("prezzo: ", d)
                    self.assertIn("dall'ingresso", d)
            if nome == "ETH fuori" and len(A["d"]) == 2:
                self.assertIn("non nel tuo capitale", A["d"][1])
                self.assertNotIn("$", A["p"][1])
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_opzioni_capitale_insufficiente(self):
        ctx, pg = self.pagina()
        B = self.imposta(pg, {"cap": 500, "btc": 70})                                     # 350 $ su BTC: budget 5% = 17,5 $, meno di un contratto
        self.assertIn("0 contratti", B["op"])
        self.assertIn("Capitale insufficiente per un contratto", B["op"])
        self.assertIn("$18", B["op"])
        self.assertNotIn("−$", B["op"])                                                   # niente importi inventati per zero contratti
        C = self.imposta(pg, {"cap": 10000, "btc": 0})
        self.assertIn("non nel tuo capitale", C["op"])
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_profilo_salva_e_rilegge_in_locale(self):
        ctx, pg = self.pagina("on/index.html?demo=1#profilo")
        pg.wait_for_selector("#prStrE")
        self.assertIn("non impostato", pg.inner_text("#prStrV"))
        pg.click("#prStrE")
        pg.fill("form.waForm input[name=cap]", "10.000")
        pg.click("form.waForm label:has(input[name=cap]) [data-rd=m]")                    # "10.000" si legge in due modi (B2): si conferma la lettura a migliaia
        self.assertEqual(pg.input_value("form.waForm input[name=btc]"), "50")             # predefinita 50/50
        self.assertEqual(pg.locator("#prSplit button").all_inner_texts(), ["100/0", "70/30", "50/50", "30/70", "0/100"])
        pg.click("#prSplit button[data-v='70']")
        self.assertEqual(pg.inner_text("#prSplitV"), "BTC $7.000 · ETH $3.000")           # mostrato subito
        pg.click("form.waForm button[type=submit]")
        pg.wait_for_function("document.getElementById('prStrV').textContent === '$10.000'")
        self.assertIn("BTC $7.000 · ETH $3.000", pg.inner_text("#prCapB"))
        self.assertEqual(json.loads(pg.evaluate("localStorage.getItem('radarCapS')")), {"cap": 10000, "btc": 70})
        self.assertIsNone(pg.evaluate("window.__meta"))                                   # anteprima demo: solo locale, niente account
        self.assertIn("Sul tuo capitale: $10.000", pg.inner_text("#posLine"))             # Oggi ridisegnata senza ricaricare
        pg.reload()
        pg.wait_for_selector("#prStrE")
        self.assertEqual(pg.inner_text("#prStrV"), "$10.000")                             # riletta dopo il ricaricamento
        pg.click("#prStrE")
        pg.click("#prStrX")                                                               # "Torna all'esempio"
        pg.wait_for_function("document.getElementById('prStrV').textContent === 'non impostato'")
        self.assertIsNone(pg.evaluate("localStorage.getItem('radarCapS')"))
        self.assertIn("Esempio su $60.000", pg.inner_text("#posLine"))
        sw, cw = pg.evaluate("[document.documentElement.scrollWidth, document.documentElement.clientWidth]")
        self.assertLessEqual(sw, cw)
        self.assertEqual(self.errs, [])
        ctx.close()

    def test_account_salva_e_legge_user_metadata(self):
        ctx, pg = self.pagina("on/index.html#oggi")                                       # sessione vera (finta): niente demo
        pg.wait_for_function("window.RadarAuth.user() && !window.RadarAuth.isDemo()")
        self.assertIsNone(pg.evaluate("window.CapU.get()"))
        pg.evaluate("window.CapU.set({ cap: 20000, btc: 30 })")
        self.assertEqual(pg.evaluate("window.__meta"), {"strategia": {"cap": 20000, "btc": 30}})   # salvato nell'account
        self.assertIn("Sul tuo capitale: $20.000 (BTC $6.000 · ETH $14.000)", pg.inner_text("#posLine"))
        ctx.close()
        # un altro dispositivo: nessuna copia locale, l'impostazione arriva dall'account
        ctx, pg = self.pagina("on/index.html#oggi", init='window.__meta0 = { strategia: { cap: 20000, btc: 30 }, capitale: 5000 };')
        pg.wait_for_function("window.CapU.get() && window.CapU.get().cap === 20000")
        pg.wait_for_function("document.getElementById('posLine').innerText.includes('Sul tuo capitale: $20.000')")
        self.assertEqual(pg.evaluate("window.CapU.of('ETH')"), 14000)
        pg.evaluate("window.RadarAuth.signOut()")                                         # uscita: la copia locale non resta al prossimo account
        pg.wait_for_function("localStorage.getItem('radarCapS') === null")
        self.assertEqual(self.errs, [])
        ctx.close()


if __name__ == "__main__":
    unittest.main()
