"""Spaziature (03/12/2026, utente: "il testo in bianco è molto vicino, fai un check generale di spaziature").

Scala a token su :root (--s1…--s6 = 4/8/12/16/20/24 px) e ritmo verticale unico dentro le card k-: i blocchi fratelli (intestazione →
pillole → risposta → contenuto → note) stanno a --s4 sia nella card sia nei contenitori di contenuto (div senza classe, .opNow, .psBody),
con gap sul contenitore e non margini caso per caso. Prova nel browser sulla pagina vera (radar.dashboard.render, ?demo=1) a 400 e
1280 px: nessun blocco fratello a meno di 8 px dentro una .k-card di Oggi, Posizioni e Opzioni; etichette della barra k-bar staccate."""
from __future__ import annotations

import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
STYLE = T[T.index("<style>"):T.index("</style>")]

# distanze verticali fra fratelli impilati dentro le card; esclusi gli interni dei componenti con spaziatura propria (righe, barre,
# statistiche, pillole) e le coppie di sole righe di testo (b + small = titolo e sottotitolo). Blocchi senza sfondo né bordo misurati
# senza il padding; la barra k-bar sui suoi elementi (le etichette sopra occupano la parte alta).
RITMO = r"""(sel) => {
  const SKIP = '.k-row, .k-bar, .k-stat, .k-lh, .kXh, .k-lights, .k-legend, svg, button, summary, a, .k-ring, .k-prob, table, .k-pills, .k-pill, .k-side, .kWhen, .k-light, .k-seg, p, small, b, h2, h3, li, dt, dd, .scRowB';
  const LIST = '.k-list, .list, ol, ul, .opS3';
  const TXT = /^(b|small|span|strong|i|em|code|dt|dd)$/;
  const nm = e => e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].slice(0, 2).join('.') : '');
  const vis = e => { if (!e.getClientRects().length) return false; const r = e.getBoundingClientRect(); if (r.height < 1 || r.width < 1) return false;
    const s = getComputedStyle(e); return s.display !== 'none' && !/absolute|fixed/.test(s.position) && !/^inline$|^contents$/.test(s.display) && !e.classList.contains('k-sr'); };
  const deco = e => { const s = getComputedStyle(e); return s.backgroundColor !== 'rgba(0, 0, 0, 0)' || parseFloat(s.borderTopWidth) > 0 || parseFloat(s.borderBottomWidth) > 0 || s.boxShadow !== 'none'; };
  const box = e => { const r = e.getBoundingClientRect();
    if (e.matches('.k-bar')) { const q = [...e.children].map(c => c.getBoundingClientRect()).filter(x => x.height); return { top: Math.min(...q.map(x => x.top)), bottom: Math.max(...q.map(x => x.bottom)), left: r.left, right: r.right }; }
    if (deco(e)) return r;
    if (e.matches('.k-card>header')) { const h = e.querySelector('.k-h'); if (h) { const q = h.getBoundingClientRect(); return { top: q.top, bottom: q.bottom, left: r.left, right: r.right }; } }
    const s = getComputedStyle(e); return { top: r.top + parseFloat(s.paddingTop), bottom: r.bottom - parseFloat(s.paddingBottom), left: r.left, right: r.right }; };
  const out = [];
  const walk = (E, card) => {
    if (E !== card && E.matches(SKIP)) return;
    const s = getComputedStyle(E), kids = [...E.children].filter(vis);
    if (!(/flex/.test(s.display) && !/column/.test(s.flexDirection)) && kids.length > 1 && !E.matches(LIST)) {
      const R = kids.map(k => ({ k, r: box(k) })).sort((x, y) => x.r.top - y.r.top);
      for (let i = 1; i < R.length; i++) { const a = R[i - 1], b = R[i];
        if (b.r.top < a.r.bottom - 2 || Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left) < 8) continue;
        if (TXT.test(a.k.tagName.toLowerCase()) && TXT.test(b.k.tagName.toLowerCase())) continue;
        out.push([nm(card), nm(E), nm(a.k), nm(b.k), Math.round(b.r.top - a.r.bottom)]); } }
    kids.forEach(k => walk(k, card)); };
  [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length).forEach(c => walk(c, c));
  return out; }"""


class Token(unittest.TestCase):
    def test_scala_e_ritmo(self):
        self.assertIn("--s1:4px; --s2:8px; --s3:12px; --s4:16px; --s5:20px; --s6:24px;", STYLE)
        card = re.search(r"\n\.k-card\{[^}]*\}", STYLE).group(0)
        self.assertIn("padding:var(--s5)", card)
        self.assertIn("gap:var(--s4)", card)
        self.assertIn(".k-card>div:not([class]),.k-card>.opNow,.k-card>.psBody{display:grid;grid-template-columns:minmax(0,1fr);gap:var(--s4);", STYLE)
        self.assertIn(".kXs,.kExP,#wkPlan,#ocEpBox{display:grid;gap:var(--s3);", STYLE)
        self.assertIn(".kSheet{display:grid;gap:var(--s5);", STYLE)
        self.assertIn(".k-sec{display:grid;gap:var(--s3);", STYLE)
        for vecchia in (".opNow{display:grid;gap:12px", "#scPosB,#scEvidB,#scIngB,#scSumB,#scRegB{display:grid", ".psBody{display:grid;gap:14px",
                        'id="gxTblSub" style="margin-top:4px"'):
            self.assertNotIn(vecchia, T)                                   # un solo ritmo, niente regole per id o margini in linea

    def test_barra_etichette_staccate(self):
        self.assertIn(".k-bar .trk{position:absolute;left:0;right:0;top:26px;", STYLE)
        self.assertIn(".k-bar .tk{position:absolute;top:22px;width:2px;height:16px;", STYLE)
        self.assertIn(".k-bar .lb.dn{top:44px}", STYLE)


class NelBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise unittest.SkipTest("playwright non installato")
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import test_mercato as TM
        import test_oggi_schede as TO
        import test_pagina_leggera as TL
        import test_posizioni_opzioni as TP
        from radar import mercato as M
        from radar.dashboard import render
        W0 = {k: v for k, v in TL.report()["weekly"].items() if k not in ("status", "side", "entry_px")}
        for t in W0["history"]["trades"]:
            t.update(market="perp", expo=1.0, entry_px=50000.0, exit_px=87000.0)
        rep = TM.report()
        rep["mercato"] = M.build(rep, now=datetime(2026, 11, 26, 12, tzinfo=timezone.utc))
        wb = dict(W0, **TO.pos(TO.BTC))
        wb.update(date="2026-11-25", market="perp", expo=0.972, flow=-1.01, notional=29160.0, stop0=82163.3, btc=0.4467, ema21=74273.45, move_pct=7.4, regime="short")
        we = dict(W0, **TO.pos(TO.ETH, entry="2026-11-09"))
        we.update(date="2026-11-25", market="perp", expo=0.813, notional=24390.0, stop0=2781.4, qty=11.47, ema21=2209.08, move_pct=20.4, regime="short")
        rep.update(date="2026-11-25", price=60458.0, opzioni=TP.OPZ, weekly=wb, weekly_eth=we,
                   livelli={"data": "2026-11-25", "prezzo": 60458.0, "orizzonte": 30, "i80": [52874.0, 75533.0], "i50": [56000.0, 66000.0],
                            "livelli": [{"tipo": "supporto", "prezzo": 57800.0, "cosa": "minimo", "prob": 66},
                                        {"tipo": "resistenza", "prezzo": 63000.0, "cosa": "massimo", "prob": 55}]})
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = render(rep, Path(cls.tmp.name) / "index.html")
        try:
            cls.pw = sync_playwright().start()
            cls.b = cls.pw.chromium.launch()
        except Exception as e:  # noqa: BLE001
            cls.tmp.cleanup()
            raise unittest.SkipTest(f"chromium non disponibile: {e}")

    @classmethod
    def tearDownClass(cls):
        cls.b.close()
        cls.pw.stop()
        cls.tmp.cleanup()

    def test_nessun_blocco_a_meno_di_8_px(self):
        for w in (400, 1280):
            pg = self.b.new_page(viewport={"width": w, "height": 860})
            pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith("file:") else r.abort())
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            for v in ("oggi", "posizioni", "opzioni"):
                pg.goto(self.out.as_uri() + "?demo=1#" + v)
                pg.wait_for_timeout(300)
                pairs = pg.evaluate(RITMO, f"#v-{v} .k-card")
                self.assertGreaterEqual(len(pairs), 3, (w, v))                       # la misura vede davvero i blocchi
                low = [p for p in pairs if p[4] < 8]
                self.assertEqual(low, [], (w, v))
                if v == "oggi":                                                   # frase-risposta della pre-analisi staccata dai riquadri
                    gaps = {(p[2], p[3]): p[4] for p in pairs if p[1] == "div#pvQ"}
                    self.assertGreaterEqual(gaps[("div.kWhen", "p.k-ans")], 12)
                    self.assertGreaterEqual(gaps[("p.k-ans", "div.kXs")], 12)
                # etichette della barra: almeno 5 px dalle tacche e dal pallino
                near = pg.evaluate(f"""[...document.querySelectorAll('#v-{v} .k-bar')].filter(b => b.getClientRects().length).flatMap(b => {{
                    const m = [...b.querySelectorAll('.tk, .dot')].map(e => e.getBoundingClientRect());
                    return [...b.querySelectorAll('.lb')].map(l => {{ const r = l.getBoundingClientRect();
                      return Math.min(...m.filter(t => t.right > r.left && t.left < r.right).map(t => Math.max(t.top - r.bottom, r.top - t.bottom)), 99); }}); }})""")
                self.assertTrue(all(d >= 5 for d in near), (w, v, near))
            self.assertEqual(errs, [])
            pg.close()


if __name__ == "__main__":
    unittest.main()
