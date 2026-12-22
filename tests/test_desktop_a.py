"""Layout desktop, variante A (scelta dell'utente il 27/11/2026; anteprima in stato/ux-varianti/desktop): da 1100 px regole per le
pagine Posizioni, Movimenti, Scanner, Opzioni e Notizie. Oggi dal 03/12/2026 è una dashboard a bento su due colonne da 900 px
(blocco "SISTEMA DI COMPONENTI k-", tests/test_kokonut.py): a sinistra posizioni e mercato, a destra la pre-analisi, sotto 30 giorni
e oggi. Telefono: una colonna."""
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
STYLE = T[T.index("<style>"):T.index("</style>")]


def block_a() -> str:
    i = STYLE.index("/* ---------- Layout desktop A")
    j = STYLE.index("@media (min-width:1100px){", i)
    depth, k = 0, STYLE.index("{", j)
    for k in range(k, len(STYLE)):
        depth += {"{": 1, "}": -1}.get(STYLE[k], 0)
        if depth == 0:
            break
    return STYLE[j:k + 1]


class Regole(unittest.TestCase):
    def test_media_query_1100(self):
        b = block_a()
        for r in (".nwGrid>.nwGrp:last-child:nth-child(odd){grid-column:1/-1}",
                  ".qOp .opSc{display:none}"):
            self.assertIn(r, b)
        # Posizioni e Opzioni (03/12/2026): bento a due colonne da 900 px nel blocco "POSIZIONI/OPZIONI pulite", non più regole qui
        for r in ("#wkHero{grid-template-columns", ".sxGrid"):
            self.assertNotIn(r, STYLE)
        self.assertIn("@media (min-width:900px){#wkSec>.psGrid{grid-template-columns:repeat(2,minmax(0,1fr))", STYLE)
        self.assertIn("@media (min-width:900px){.opGrid{grid-template-columns:minmax(0,7fr) minmax(0,5fr);align-items:start} .opCol{display:grid", STYLE)
        self.assertNotIn("grid-template-areas:\"now sx\"", STYLE)          # colonne indipendenti: niente vuoti fra le card (03/12/2026)
        # nessuna regola della variante fuori dal blocco ≥ 1100 px (sotto, telefono e tablet restano come prima)
        fuori = STYLE.replace(b, "")
        self.assertNotIn("repeat(12,", fuori)
        self.assertNotIn("nwGrp:last-child:nth-child(odd)", fuori)
        self.assertNotIn("#posLine{display:contents}", T)                            # vecchia Oggi a colonne interne: tolta
        self.assertNotIn("#qExitB", T)
        self.assertIn(".qOp .opCt2{display:none;white-space:nowrap}", fuori)          # "· su carta" solo su desktop

    def test_etichette_opex_colonna_stretta(self):   # termometro OPEX solo nel pannello (03/12/2026): soglia fissa per unire le etichette
        js = T[T.index("(function renderOpex() {"):T.index("// ---- pannello", T.index("(function renderOpex() {"))]
        self.assertIn("const TH = 34;", js)
        self.assertIn("Math.abs(xn - xm) < TH", js)
        self.assertIn('escS(st.slice(cut + 3)).replace(/(\\d) (?=\\S)/g, "$1&nbsp;")', js)   # "tra 27 g": numero e unità insieme

    def test_scanner_bento(self):   # SCANNER pulito (03/12/2026): bento da 900 px, fuori dal blocco ≥ 1100 px
        self.assertNotIn("#scSec>#scIng", STYLE)
        # Scanner a schede (21/12/2026): un bento per scheda da 900 px
        self.assertIn('#scP-settimana{grid-template-areas:"sum sum" "flu flu" "ent ing" "ent esp" "ent ."}', STYLE)
        self.assertIn('#scP-risultati{grid-template-areas:"seg seg" "ric reg" "ric ."}', STYLE)
        self.assertIn('#scP-guida{grid-template-areas:"how leg" "app app" "fon fon"}', STYLE)

    def test_oggi_bento(self):
        self.assertIn('grid-template-areas:"pos pre" "mp pre" "cone today"', STYLE)
        self.assertIn("@media (min-width:900px){#v-oggi .kGrid{grid-template-columns:repeat(2,minmax(0,1fr))", STYLE)

    def test_nel_browser(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright non installato")
        i = T.index('<div class="view" id="v-oggi">')
        oggi = T[i:T.index('<div class="view"', i + 10)].replace(' hidden></a>', '></a>')
        row = '<div class="qP"><span class="ic"></span><div><b>{}</b><small>dal 16/11, ingresso $65.286</small></div><div class="rv"><b>+$1.653</b></div></div>'
        posl = '<p class="qA">Bene.</p>' + row.format("Bitcoin · short") + row.format("Ethereum · short")
        opl = ('<span class="ic"></span><div><b>Opzioni · <span class="opTag tieni">TIENI</span> <span class="opCt">su carta</span></b>'
               '<small>Put $65.000 · <span class="opSc">scadenza </span>11/12<span class="opCt2"> · su carta</span></small></div><div class="rv"><b>+$774</b></div>')
        js = ("const $ = id => document.getElementById(id);"
              f"$('posLine').innerHTML = {posl!r}; $('opLine').innerHTML = {opl!r};"
              "const r = id => $(id).getBoundingClientRect();"
              "window.__r = { q: getComputedStyle(document.querySelector('.kGrid')).gridTemplateColumns.split(' ').length,"
              " preRight: r('qPre').left > r('qPos').right, mpUnderPos: r('qMp').top >= r('qPos').bottom - 1 && Math.abs(r('qMp').left - r('qPos').left) < 2,"
              " opH: $('opLine').querySelector('div').getBoundingClientRect().height, sw: document.documentElement.scrollWidth };")
        with tempfile.TemporaryDirectory() as t:
            page = Path(t) / "a.html"
            page.write_text(f'<!doctype html><html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                            f'{STYLE}</style></head><body><main style="padding:16px;max-width:984px">{oggi}</main><script>{js}</script></body></html>')
            try:
                p = sync_playwright().start()
                b = p.chromium.launch()
            except Exception as e:  # noqa: BLE001
                self.skipTest(f"chromium non disponibile: {e}")
            self.addCleanup(p.stop)
            self.addCleanup(b.close)
            res = {}
            for w in (400, 1099, 1280):
                pg = b.new_page(viewport={"width": w, "height": 900})
                pg.goto(page.as_uri())
                res[w] = pg.evaluate("window.__r")
                pg.close()
        self.assertEqual((res[400]["q"], res[1099]["q"], res[1280]["q"]), (1, 2, 2))   # telefono una colonna; da 900 px bento a due
        self.assertFalse(res[400]["preRight"])
        self.assertTrue(res[1280]["preRight"] and res[1280]["mpUnderPos"])         # pre-analisi a destra, mercato sotto le posizioni
        self.assertLess(res[1280]["opH"], 70)                                # testo della riga Opzioni su 3 righe, non 4
        for w in res:
            self.assertLessEqual(res[w]["sw"], w)


if __name__ == "__main__":
    unittest.main()
