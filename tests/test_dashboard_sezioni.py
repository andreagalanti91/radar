"""Struttura delle sezioni (radar/dashboard_template.html): menu a 5 voci (29/12/2026: Oggi, Posizioni, Scanner, Grafico, Altro; in Altro Notizie, Opzioni, Wallet, CopyTrading, Simulatore, Infraday, Confronto strategie e Popeye; Mercati è nello Scanner) uguale su telefono e desktop, Book e "Come funziona"
fuori dal menu, vecchi indirizzi reindirizzati, Liquidazioni pagina a sé, card di Oggi con le diciture obbligatorie. Niente rete."""
import re
import tempfile
import unittest
from pathlib import Path

from radar.dashboard import render

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
MENU = [("oggi", "Oggi"), ("posizioni", "Posizioni"), ("scanner", "Scanner"), ("grafico", "Grafico"), ("altro", "Altro")]   # 29/12/2026 (utente)
ALTRO = [("notizie", "Notizie"), ("opzioni", "Opzioni"), ("wallet", "Wallet"), ("seguiti", "CopyTrading"), ("simulatore", "Simulatore"), ("palestra", "Infraday"), ("confronto", "Confronto strategie"), ("popeye", "Popeye")]   # dentro Altro (Palestra dal 22/12/2026, «Infraday» dal 25/12/2026); «CopyTrading» era «Wallet seguiti»
CORTE = {"Liquidazioni": "Liquid."}   # etichette accorciate nella barra in basso del telefono


def _nav(src, pat):
    box = re.search(pat, src, re.S).group(1)
    return box, re.findall(r'<a href="#(\w+)" data-v="(\w+)"(?: draggable="false")?><svg(?: aria-hidden="true")?><use href="#[\w-]+"/></svg>(?:<span>)?([^<]+)(?:</span>)?</a>', box)


class TestMenu(unittest.TestCase):
    def test_cinque_voci_stesso_ordine(self):
        for pat, short, extra, menu in ((r'<aside class="side">.*?<nav aria-label="Sezioni">(.*?)</nav>', {}, ALTRO, MENU[:-1]), (r'<nav class="tabbar" aria-label="Sezioni">(.*?)</nav>', CORTE, [], MENU)):
            box, links = _nav(T, pat)
            self.assertEqual([(h, t) for h, v, t in links], [(h, short.get(t, t)) for h, t in menu + extra])   # sul desktop «Altro» è una voce richiudibile (summary), non un link
            self.assertTrue(all(h == v for h, v, _ in links))
            self.assertEqual(box.count("<a "), len(menu + extra))
            for w in ("Book", "Come funziona", "Storico", "#book", "#metodo", "Liquid", "#liquidazioni", "Wallet seguiti"):
                self.assertNotIn(w, box)
        self.assertNotIn("Navigazione", T)
        # barra in basso a scorrimento (27/11/2026): voci a larghezza naturale, etichette intere, scroll-snap, nessuna colonna fissa
        self.assertNotIn("repeat(7,1fr)", T)
        self.assertNotIn('querySelector(".tabbar").style.gridTemplateColumns', T)
        tbs = re.search(r"\.tabbar \.tbs\{[^}]*\}", T).group(0)
        for w in ("display:flex", "overflow-x:auto", "scroll-snap-type:x", "scrollbar-width:none", "mask-image"):
            self.assertIn(w, tbs)
        a = re.search(r"\.tabbar a\{[^}]*\}", T).group(0)
        self.assertIn("min-width:44px", a)                                       # 22/12/2026: sette voci tutte in vista anche a 360 px
        self.assertIn("min-height:52px", a)
        self.assertIn("white-space:nowrap", a)
        self.assertNotIn("font-size:.62rem", T)                                  # niente etichette rimpicciolite
        self.assertIn('<nav class="tabbar" aria-label="Sezioni"><div class="tbs">', T)
        self.assertIn("tabCenter(route._n++ > 0);", T)                            # voce attiva al centro a ogni cambio di vista
        self.assertNotIn('href="#profilo"', re.search(r'<nav class="tabbar" aria-label="Sezioni">(.*?)</nav>', T, re.S).group(1))

    def test_altro(self):   # 22/12/2026: quattro schede; dentro le sezioni la voce Altro resta accesa e c'è il ritorno
        v = T[T.index('<div class="view" id="v-altro"'):]
        v = v[:v.index('<div class="view"', 10)]
        self.assertEqual(re.findall(r'<a class="k-card altC" href="#(\w+)">.*?<b>([^<]+)</b>', v), ALTRO)
        self.assertNotIn("Wallet seguiti", T)

    def test_ogni_voce_ha_la_sua_pagina_e_icona(self):
        pages = "".join(f.read_text() for f in (ROOT / "radar" / "pages").glob("*.html"))
        for v, _ in MENU + ALTRO + [("liquidazioni", "")]:
            self.assertIn(f'<div class="view" id="v-{v}"', T + pages)
        for ico in re.findall(r'<use href="#([\w-]+)"/>', T):
            self.assertIn(f'<symbol id="{ico}"', T)

    def test_vecchi_indirizzi(self):
        alias = re.search(r"const ALIAS = \{([^}]*)\}", T).group(1)
        for old, new in (("movimenti", "simulatore"), ("storico", "simulatore"), ("statistiche", "simulatore")):   # #movimenti → #simulatore dal 03/12/2026
            self.assertRegex(alias, rf'\b{old}: "{new}"')
        self.assertNotRegex(alias, r'\bsimulatore:')                            # #simulatore è la sezione, non un alias
        self.assertNotIn("Movimenti", T.split("<script")[0].replace("ex Movimenti", ""))   # nessuna voce o titolo "Movimenti" nel markup
        self.assertNotIn("wallet:", alias)   # dal 27/11/2026 #wallet è il Wallet reale (prima portava a Oggi)
        self.assertIn('book: BOOK_ON ? "book" : "oggi"', alias)
        self.assertIn('liquidazioni: LIQ_ON ? "liquidazioni" : "grafico"', alias)   # #liquidazioni porta a Grafico finché LIQ_ON = false
        self.assertIn('history.replaceState(null, "", "#" + ok)', T)            # l'indirizzo vecchio viene riscritto
        views = re.search(r"const VIEWS = \[([^\]]*)\]", T).group(1)
        self.assertEqual(re.findall(r'"(\w+)"', views), ["oggi", "posizioni", "wallet", "scanner", "grafico", "simulatore", "notizie", "altro", "palestra", "metodo", "profilo"])   # Profilo dal 27/11/2026: dall'avatar, fuori dalla barra
        self.assertIn('.concat(OPZIONI_ON ? ["opzioni"] : [], LIQ_ON ? ["liquidazioni"] : [], BOOK_ON ? ["book"] : [], SEG_ON ? ["seguiti"] : [], R._confronto ? ["confronto"] : [], R._popeye ? ["popeye"] : [])', T)   # Wallet seguiti dal 05/12/2026; Breve tolta il 14/12/2026
        self.assertIn('breve: "posizioni"', alias)                               # #breve: registro delle operazioni brevi in Posizioni
        self.assertIn('opzioni: OPZIONI_ON ? "opzioni" : "oggi"', alias)            # #opzioni porta a Oggi finché OPZIONI_ON = false

    def test_opzioni_attiva(self):   # nascosta dal 25/11, riattivata il 27/11/2026 su richiesta dell'utente
        self.assertIn("const OPZIONI_ON = true;", T)
        self.assertLess(T.index("const OPZIONI_ON = true;"), T.index("(function renderOpzioni()"))   # dichiarata prima dell'uso
        self.assertIn('const L = $("opLine"); if (!L || !OPZIONI_ON) return;', T)  # riga in Oggi solo con il flag
        self.assertIn('<div class="view" id="v-opzioni" hidden>', T)
        self.assertEqual(T.count('<a href="#opzioni" data-v="opzioni">'), 1)   # dal 29/12/2026 nel menu laterale, dentro Altro (sul telefono: scheda di Altro)

    def test_book_spento_ma_presente(self):
        self.assertIn("const BOOK_ON = false;", T)                              # una riga per riaccenderlo
        self.assertTrue((ROOT / "radar" / "pages" / "book.html").exists())
        self.assertNotIn('href="#book"', T.split("<script")[0])                 # nessun link nel markup
        # la pagina Book parte solo dal router, e solo se la sezione è tra quelle raggiungibili
        self.assertIn('const PAGE_OF = Object.assign({ wallet: "wallet", profilo: "profilo" }, LIQ_ON ? { liquidazioni: "liquidazioni" } : {}, BOOK_ON ? { book: "book" } : {})', T)
        self.assertIn("const LIQ_ON = false;", T)
        self.assertIn("const pk = PAGE_OF[ok], PG = pk && (window.PAGES || {})[pk]", T)
        B = (ROOT / "radar" / "pages" / "book.html").read_text()
        reg = B[B.index("window.PAGES.book = {"):]
        self.assertIn("show() { if (!document.hidden) start();", reg)           # le connessioni partono da show(), mai al caricamento
        self.assertNotIn("start()", reg[reg.index("hide()"):])

    def test_come_funziona_solo_da_regole_complete(self):
        self.assertEqual(T.count('href="#metodo"'), 1)
        self.assertIn('<a class="more" href="#metodo" id="wkRules"', T)
        self.assertIn('<div class="view" id="v-metodo" hidden>', T)


class TestStruttura(unittest.TestCase):
    def _view(self, v):
        i = T.index(f'<div class="view" id="v-{v}"')
        j = T.find('<div class="view" id="v-', i + 10)
        return T[i:j if j > 0 else None]

    def test_oggi(self):
        o = self._view("oggi")
        # dashboard (22/12): riepilogo · posizioni · mercato · notizie; pre-analisi e 30 giorni solo in Posizioni (tests/test_oggi_schede.py)
        ids = ('id="kSum"', 'id="posLine"', 'id="cxCard"', 'id="todayN"')
        for i in ids:
            self.assertIn(i, o)
        for a, b in zip(ids, ids[1:]):
            self.assertLess(o.index(a), o.index(b))
        for i in ('id="wkHero"', 'id="pvQ"', 'id="cnCard"', 'id="wkChart"', 'id="lvCard"'):
            self.assertNotIn(i, o)

    def test_posizioni_grafico_simulatore(self):
        p, g, m = self._view("posizioni"), self._view("grafico"), self._view("simulatore")
        for i in ('id="wkHero"', 'id="ethCard"', 'id="fsCard"', 'id="pvQ"', 'id="cnCard"', 'id="wkDlg"'):
            self.assertIn(i, p)
        for i in ('id="gxCard"', 'id="gxTf"', 'id="gxSw"', 'id="gxChart"', 'id="gxTbl"'):
            self.assertIn(i, g)
        self.assertLess(g.index('id="gxChart"'), g.index('id="gxTbl"'))                 # tabella completa sotto il grafico
        for i in ('id="wkMacd"', 'id="lvCard"', 'id="srCard"', 'id="lqCard"', "#liquidazioni"):
            self.assertNotIn(i, g)
        self.assertNotIn("v-liquidazioni", T)                                   # Liquidazioni resta nel suo file, pagina a sé
        for i in ('id="wkStatSec"', 'id="ethStatSec"', 'id="simPanel"', 'id="simTrades"'):
            self.assertIn(i, m)
        self.assertNotIn("v-storico", T)
        self.assertNotIn("v-movimenti", T)

    def test_simulatore_selettore_btc_eth(self):
        # dal 03/12/2026: uno storico alla volta (BTC | ETH) col selettore a schede unico (.seg, binario e voce attiva sollevata), il resto dietro "Dettagli ›"
        m = self._view("simulatore")
        sw = '<div class="seg" id="simAsset" role="radiogroup" aria-label="Storico da mostrare"><button type="button" role="radio" data-a="btc" aria-checked="true">BTC</button><button type="button" role="radio" data-a="eth" aria-checked="false">ETH</button></div>'
        self.assertIn(sw, m)
        self.assertLess(m.index('id="simAsset"'), m.index('id="wkStatSec"'))
        self.assertIn('id="wkStatSec" data-a="btc"', m)
        self.assertIn('id="ethStatSec" data-a="eth"', m)
        self.assertIn('#v-simulatore:not([data-a="eth"]) #ethStatSec,#v-simulatore[data-a="eth"] #wkStatSec{display:none!important}', T)
        self.assertNotIn("seg flat", T)
        self.assertRegex(T, r"\.seg>button\{[^}]*min-height:44px")                    # area di tocco
        js = T[T.index("(function simAsset()"):T.index("(function renderRvm()")]
        for w in ('V.dataset.a = a', 'localStorage.setItem("radarSimAsset", a)', '$("simSw").hidden = !R.weekly_eth', 'if (a !== "eth" || !R.weekly_eth) a = "btc"'):
            self.assertIn(w, js)
        # Dettagli in fondo: simulatore a importo, metriche, reale contro modello (pannelli già esistenti, nulla perso)
        self.assertLess(m.index('id="ethStatSec"'), m.index('id="simDetOpen"'))
        for h in ('<div id="rvmHold" hidden>', '<div id="stoHold" hidden>'):
            self.assertIn(h, m)
        self.assertLess(m.index('<div id="rvmHold" hidden>'), m.index('id="rvmSec"'))
        for w in ('$("simDetOpen").onclick', '"Simulatore a importo"', '"Metriche e anno per anno"', '"Reale contro modello"',
                  'sheetNodes("Simulatore a importo · W3.2 BTC", [$("simPanel")])', '[$("detPanel")]', 'sheetNodes("Reale contro modello", [$("rvmSec")])'):
            self.assertIn(w, T)
        for w in ('id="wkSimOpen"', 'id="wkSumMore"'):
            self.assertNotIn(w, T)

    def test_card_di_oggi(self):
        # frase con l'intervallo, barra 80/50% con il prezzo, livelli ordinati per prezzo, tre tessere di contesto (senza Mercato power)
        for w in ('cls: "cone"', 'cls: "b80"', 'cls: "b50"', 'class="k-list kLv"', ".sort((a, b) => b[0].prezzo - a[0].prezzo)",
                  'class="cxTiles"', 'class="cxT"', "Dettagli ›"):
            self.assertIn(w, T)
        # le diciture arrivano dal report e restano in pagina, testuali
        self.assertIn('<p class="cxNote">${esc(C.note)}</p>', T)
        # con report.mercato la scheda diventa "Mercato power" (tests/test_mercato.py) e il Contesto passa nel suo pannello
        self.assertIn("if (!rows.length || MP) return;", T)
        self.assertIn('<summary>Contesto di mercato e politica economica: dettagli e fonti</summary><div class="k-detB">${ctxPanel(ctxC)}</div>', T)
        from radar import cone, context
        self.assertTrue(context.NOTE.startswith("Contesto, non segnale"))
        self.assertIn("Probabilità calcolate dalla volatilità attuale, non dalla direzione", Path(cone.__file__).read_text())

    def test_render(self):
        rep = {"date": "2026-11-22", "price": 61271.08,
               "cone": {"price": 61271.08, "i80": [52874.0, 75533.0], "i50": [57803.0, 69035.0], "note": "Probabilità calcolate dalla volatilità attuale, non dalla direzione: prova."},
               "context": {"rows": [{"label": "Mercato", "text": "ribasso"}], "note": "Contesto, non segnale: prova."}}
        html = render(rep, Path(tempfile.mkdtemp()) / "index.html", standalone=False).read_text()
        import json
        self.assertIn(json.dumps("Probabilità calcolate dalla volatilità attuale, non dalla direzione: prova."), html)
        self.assertIn(json.dumps("Contesto, non segnale: prova."), html)
        # E1 (05/12/2026): le pagine spente restano in radar/pages ma non entrano nella pagina finché l'interruttore è spento
        self.assertNotIn('id="v-liquidazioni"', html)
        self.assertNotIn('id="v-book"', html)
        self.assertIn('<div class="view" id="v-liquidazioni" hidden>', (ROOT / "radar" / "pages" / "liquidazioni.html").read_text())
        self.assertIn('id="v-book"', (ROOT / "radar" / "pages" / "book.html").read_text())
        self.assertEqual(html.count('href="#book"'), 0)


if __name__ == "__main__":
    unittest.main()
