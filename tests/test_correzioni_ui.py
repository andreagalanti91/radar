"""Correzioni dell'interfaccia dopo il controllo indipendente (03/12/2026): un test per ogni difetto corretto.

Popup che si aprono già scorsi, "con/contro BTC" dello Scanner, prezzo delle scadenze etichettato con l'ora del dato, stato unico
del semaforo "Scadenza opzioni", popup unico (X tonda), tocchi ≥ 44 px, nomi, scadenze diverse fra le pagine, riepilogo di Oggi,
Opzioni fuori dal totale, registro delle opzioni a righe, plurali e numeri dello Scanner, pillola unica long/short, "Dettagli" e
token comuni (raggio delle card)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from radar import mercato as M
from radar import opex as OX

ROOT = Path(__file__).resolve().parents[1]
T = (ROOT / "radar" / "dashboard_template.html").read_text()
WAL = (ROOT / "radar" / "pages" / "wallet.html").read_text()
PRO = (ROOT / "radar" / "pages" / "profilo.html").read_text()
STYLE = T[T.index("<style>"):T.index("</style>")]
NODE = shutil.which("node")


def cut(a: str, b: str) -> str:
    i = T.index(a)
    return T[i:T.index(b, i)]


SCAN = cut("function renderScanner()", '// ---- "Come leggere"')
HELP = cut("// R.opex.price è il prezzo all'ora di R.opex.ts", "// operazioni CHIUSE contate")


class Popup(unittest.TestCase):
    """1 e 5: a ogni apertura torna in cima il contenitore che scorre davvero (il dialog); #wkDlg con la stessa X tonda di kSheet."""

    def test_reset_dello_scroll(self):
        js = cut("window.openSheet = (title, content, onClose) => {", "window.kSheet = ")
        self.assertIn("d.scrollTop = 0; b.scrollTop = 0;", js)
        dlg = cut("const openDlg = () => {", "$(\"wkDlgX\").onclick")
        self.assertIn("dlg.scrollTop = 0", dlg)

    def test_wkdlg_con_la_x_tonda(self):
        head = next(l for l in T.splitlines() if 'id="wkDlgT"' in l and "dlgHead" in l)
        self.assertIn('id="wkDlgX" class="k-x" aria-label="Chiudi"', head)
        self.assertNotIn(">Chiudi</button>", head)
        self.assertIn('<dialog class="dlg" id="wkDlg" aria-labelledby="wkDlgT" aria-modal="true">', T)
        self.assertIn("dialog#sheet,dialog#wkDlg{border-radius:24px}", STYLE)
        self.assertIn(".dlgHead .k-x{flex:none}", STYLE)          # 44×44 anche con un titolo lungo

    def test_nel_browser_il_popup_riparte_dall_alto(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest("playwright non installato")
        sheet = next(l for l in T.splitlines() if '<dialog class="dlg" id="sheet"' in l)
        js = "const $ = id => document.getElementById(id);\n" + cut("// Pannello generico: openSheet", "// telefono: sposta blocchi")
        with tempfile.TemporaryDirectory() as t:
            page = Path(t) / "s.html"
            page.write_text(f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">{STYLE}</style></head>'
                            f'<body>{sheet}<script>{js}</script></body></html>')
            try:
                p = sync_playwright().start()
                b = p.chromium.launch()
            except Exception as e:  # noqa: BLE001
                self.skipTest(f"chromium non disponibile: {e}")
            try:
                pg = b.new_page(viewport={"width": 400, "height": 700})
                pg.goto(page.as_uri()); pg.wait_for_timeout(100)
                tall = "<p style='height:3000px'>lungo</p>"
                pg.evaluate(f"openSheet('A', {json.dumps(tall)})")
                pg.evaluate("document.getElementById('sheet').scrollTop = 900")
                self.assertGreater(pg.evaluate("document.getElementById('sheet').scrollTop"), 0)   # a scorrere è il dialog
                pg.evaluate("closeSheet()")
                pg.evaluate(f"openSheet('B', {json.dumps(tall)})")
                self.assertEqual(pg.evaluate("document.getElementById('sheet').scrollTop"), 0)
                pg.evaluate("document.getElementById('sheet').scrollTop = 900")
                pg.evaluate(f"openSheet('C', {json.dumps(tall)})")                                  # già aperto, contenuto nuovo
                self.assertEqual(pg.evaluate("document.getElementById('sheet').scrollTop"), 0)
            finally:
                b.close(); p.stop()


class Scanner(unittest.TestCase):
    """2, 12, 13, 15."""

    def test_con_contro_btc_con_lo_stesso_criterio(self):
        self.assertIn('bv = r => r.t === "BTC" ? null : bS(r) ? r.btc_sig : r.btc', SCAN)   # ricontrollo R2 · L7: BTC non è «con BTC»
        self.assertIn('bS(r) ? "alla data del segnale" : "oggi"', SCAN)   # ripiego su btc dichiarato (popup della moneta)
        self.assertNotRegex(SCAN, r"r\.btc === \"(stesso|opposto)\"")    # nessun uso diretto del verso di oggi
        self.assertIn('f === "btc" ? inPos(r) && bv(r) === "stesso"', SCAN)
        self.assertIn("alla data del segnale", SCAN)

    def test_plurali(self):
        self.assertIn('const pl = (n, s1, sN) => `${nfIT(n, 0)} ${n === 1 ? s1 : sN}`;', SCAN)
        for bad in ("${F.n} operazioni", "${N.n} operazioni", 'nfIT(nCh, 0)} operazioni', 'nfIT(g, 0) + " giorni"', "${n} ${what} chiuse"):
            self.assertNotIn(bad, SCAN)
        for good in ('pl(g, "giorno", "giorni")', 'pl(r.sett, "chiusura settimanale", "chiusure settimanali")', '["operazione chiusa", "operazioni chiuse"]',
                     '["scommessa chiusa", "scommesse chiuse"]', 'pl(F.aperte, "aperta", "aperte")'):
            self.assertIn(good, SCAN)

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_numeri_come_nel_resto_del_sito(self):
        fx = "\n".join(l for l in SCAN.splitlines() if re.match(r"\s*const (p5|u2|usd\$) = ", l))
        js = ("const window = {};\n" + cut("const nfIT = window.nfIT", "// R.opex.price") + fx +
              "\nconsole.log(JSON.stringify([usd$(75764.25), usd$(1.84201), usd$(0.12663), u2(238.4), u2(3.44), u2(-1234.5), p5(75764.25)]));")
        out = self._node(js)
        self.assertEqual(out, ["$75.764", "$1,8420", "$0,12663", "+$238", "+$3,44", "−$1.235", "75.764"])
        self.assertNotRegex(SCAN, r"\d \$[ ,.;]")                     # niente "12.386 $": "$12.386"

    def test_dettagli_e_azione_k(self):
        self.assertIn('<input id="scQ" type="search"', SCAN)            # ricerca nella lista unica delle monete (21/12/2026; prima k-act «Cerca fra tutte»)
        self.assertIn('<button type="button" class="k-more" id="simDetOpen" aria-haspopup="dialog">Dettagli', T)
        self.assertNotIn('class="wkMore" id="simDetOpen"', T)

    def _node(self, js):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.js"; p.write_text(js)
            r = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)


class Scadenze(unittest.TestCase):
    """3, 4, 7, 8."""

    def test_le_due_regole_e_lo_stato_unico(self):
        # report del 03/12/2026: scadenza del 25/12 fra 527 ore, massimo dolore +18,7% sopra il prezzo, short aperto
        now = datetime(2026, 12, 3, 0, 3, tzinfo=timezone.utc)
        r = {"max_pain": 70000.0, "dist_pct": 18.73, "exp": "2026-12-25T08:00:00+00:00", "hours": 526.9, "status": "Scadenza venerdì 25/12 · tra 21 g"}
        r["frase"] = OX.frase("short", r, now)
        self.assertIn("(contro lo short)", r["frase"])                 # opex.py: giudizio su ogni scadenza oltre l'1%
        it = M.s_opex(r, "short")
        self.assertEqual(it["stato"], "neutro")                        # mercato.py: conta solo entro 7 giorni e oltre il 3%
        self.assertIn("(contro lo short)", it["perche"])               # il motivo copia la frase: nel tool si toglie la parentesi
        self.assertIn('if (MP) Object.values(MP.assets).forEach(A => (A && A.items || []).forEach(i => { if (i && i.key === "opex") i.perche = opexWhy(i.perche); }));', T)
        self.assertIn('const riga = opexWhy(String(O.frase || "")', T)
        self.assertIn("semaforo del mercato", T)                       # il pannello di Posizioni mostra lo stato del semaforo
        if NODE:
            js = "const window = globalThis;\n" + HELP + f"\nconsole.log(JSON.stringify(opexWhy({json.dumps(r['frase'])})));"
            with tempfile.TemporaryDirectory() as t:
                p = Path(t) / "x.js"; p.write_text(js)
                out = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
            self.assertEqual(out.returncode, 0, out.stderr)
            txt = json.loads(out.stdout)
            self.assertNotIn("contro", txt)
            self.assertNotIn("a favore", txt)
            self.assertTrue(txt.startswith("Massimo dolore 70.000 $: sopra il prezzo"))

    @unittest.skipUnless(NODE, "node non disponibile")
    def test_ora_del_dato_e_scadenza(self):
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        O = {"ts": f"{today}T00:03:08+00:00", "exp": "2026-12-25T08:00:00+00:00", "notional": 10e9, "kind": "trimestrale",
             "calendar": [{"notional": 1.7e9}, {"notional": 10e9}, {"notional": 2e9}]}
        O2 = dict(O, ts="2026-11-02T04:00:00+00:00", calendar=[{"notional": 12e9}, {"notional": 10e9}])
        js = ("const window = globalThis;\n" + HELP + f"\nconst O = {json.dumps(O)}, O2 = {json.dumps(O2)};\n"
              "console.log(JSON.stringify([opexHm(O), opexAt(O), opexAt(O2), opexBig(O), opexBig(O2), opexAt({})]));")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "x.js"; p.write_text(js)
            out = subprocess.run([NODE, str(p)], capture_output=True, text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(json.loads(out.stdout), ["00:03 UTC", "alle 00:03 UTC",   # ricontrollo R1 · L2: l'ora del dato porta sempre «UTC»
                                                  "al dato del 02/11 04:00 UTC", "scadenza più grande: 25/12",
                                                  "scadenza trimestrale: 25/12", "al dato delle opzioni"])

    def test_mai_oggi_per_il_prezzo_delle_opzioni(self):
        sx = cut("(function renderScadenze() {", "// ---- Scanner (pagina a sé)")
        ox = cut("(function renderOpex() {", "function ctxTap(")
        mp = cut("    opex: () => { const O = R.opex;", "    vix: () =>")
        self.assertNotIn("prezzo di adesso", sx)                                    # 22/12/2026: l'ora è quella del dato, anche nel grafico per prezzo d'esercizio
        for js in (sx, ox, mp):
            self.assertNotRegex(js, r"</b> oggi|\"<b>oggi</b>\"|oggi <b>\$\{n0\(px\)\}")
            self.assertIn({id(ox): 'class="nw"', id(sx): '"now"'}.get(id(js), 'cls: "now"'), js)        # tacca "ora" col prezzo della pagina
        self.assertIn("dal prezzo delle ${hm}", sx)
        self.assertIn("dal prezzo delle ${hm}", ox)
        self.assertIn("la più vicina", sx)                             # Opzioni: la più vicina; Oggi: la più grande
        self.assertIn('ctxTap("oxOpen", "opex", "Scadenza opzioni"', ox)

    def test_nomi(self):
        self.assertIn('opex: "Scadenza opzioni", vix: "Paura sulle borse"', T)      # nome intero nel popup, corto nelle tessere di Oggi
        self.assertIn('kSheet((NOME[key] || i.nome) + (key === "opex" ? " · OPEX" : ""), html)', T)
        self.assertIn('openSheet("Il mercato è con noi? · perché ogni semaforo", body)', T)
        self.assertNotIn("Mercato power ·", T)
        self.assertNotIn("Pannello OPEX completo", T)


class Oggi(unittest.TestCase):
    """9, 10."""

    def test_riepilogo_corto(self):
        js = cut("(function renderSum() {", "// Oggi: riassunto coerente")
        self.assertIn('String(REF.lab).replace(" 1h", "")', js)                    # "chiusura delle 19:00", con il giorno se non è oggi (revisione · L7)
        self.assertIn('kStat("Mercato · contesto", c && sd ? `${c.favore || 0} <small>a favore</small>`', js)
        self.assertIn("@media (max-width:420px){#qPos .k-row .k-spark{display:none}}", STYLE)

    def test_opzioni_non_nel_totale(self):
        self.assertIn('<small class="opNT">su carta · non nel totale</small>', T)


class Opzioni(unittest.TestCase):
    """11: registro a righe, l'aperta col risultato non realizzato."""

    def test_registro_a_righe(self):
        js = cut("  const regRow = r => {", "  $(\"opRegM\").hidden = false;")
        self.assertNotIn('tbl(["Segnale", "Verso", "Stato"', js)
        self.assertIn('<div class="k-list opRegL">', js)
        self.assertIn('op ? "aperta"', js)
        self.assertIn("const v = op ? op.risultato : r.risultato", js)


class Stile(unittest.TestCase):
    """6, 14, 16."""

    def test_pillola_unica_del_verso(self):
        # 03/12/2026 (utente): "Short sempre badge rosso, Long sempre badge verde" in tutto il sito; le altre pillole di stato restano neutre
        self.assertIn('const kSide = window.kSide = (sd, txt) =>', T)
        side = re.search(r"\.k-side,\.scTag\.long,\.scTag\.short\{[^}]*\}", STYLE).group(0)
        self.assertIn("background:var(--green-bg);color:var(--green-ink)", side)
        self.assertIn(".k-side.short,.scTag.short{background:var(--red-bg);color:var(--red-ink)}", STYLE)
        self.assertIn(".status.long{color:var(--green-ink);background:var(--green-bg)", STYLE)        # pillola di stato in testata
        self.assertIn(".status.short{color:var(--red-ink);background:var(--red-bg)", STYLE)
        self.assertIn("--green-ink:#0b7a41; --red-ink:#c22b22;", STYLE)                               # chiaro: testo più scuro per l'AA
        self.assertIn(".opTag.tieni{--c:var(--tint)}", STYLE)          # TIENI non verde
        self.assertIn(".scTag.flat,.scTag.nd{--c:var(--label2)}", STYLE)  # flat neutro
        self.assertIn(".scTag.carta,.scTag.oss{--c:var(--orange)}", STYLE)
        self.assertIn(".waTag.k-side{border:0;background:var(--green-bg);color:var(--green-ink)} .waTag.k-side.short{background:var(--red-bg);color:var(--red-ink)}", WAL)
        self.assertIn('class="waTag k-side', WAL)
        self.assertIn("${kSide(t.side)}", T)                            # Simulatore
        self.assertIn("o ? `${name}${kSide(sd)}`", T)                   # Oggi
        self.assertIn('kSide(X.side, `${Sd(X.side)} aperto', T)        # Posizioni
        self.assertIn("${kSide(r.lato, LATO(r.lato))}", T)              # Scanner: nuovi ingressi e uscite

    def test_contrasto_aa_del_verso(self):
        def lum(h):
            c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
            return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

        def mix(fg, bg, a):
            return "#" + "".join("%02x" % round(a * int(fg[i:i + 2], 16) + (1 - a) * int(bg[i:i + 2], 16)) for i in (1, 3, 5))

        def cr(a, b):
            x, y = sorted((lum(a), lum(b)))
            return (y + .05) / (x + .05)
        self.assertGreaterEqual(cr("#0b7a41", "#e8f6ee"), 4.5)                        # chiaro: Long
        self.assertGreaterEqual(cr("#c22b22", "#fdecea"), 4.5)                        # chiaro: Short
        for card in ("#15171c", "#1a1d23", "#0c0d10"):                                 # scuro: sfondo al 12% sulle superfici
            self.assertGreaterEqual(cr("#3fd185", mix("#3fd185", card, .12)), 4.5)
            self.assertGreaterEqual(cr("#ff6b5f", mix("#ff6b5f", card, .12)), 4.5)

    def test_tocchi(self):
        for sel in ("#gxLast::after", "#gxFull::after", "#gxLegBtn::after", "#waCap::after"):
            self.assertIn(sel, STYLE)
        self.assertIn("width:max(100%,44px);height:44px", STYLE)
        self.assertIn("summary{min-height:44px", STYLE)
        self.assertIn("#wkRules{display:flex;align-items:center;min-height:44px}", STYLE)
        self.assertIn("#v-metodo a.more{display:inline-flex;align-items:center;min-height:44px}", STYLE)
        self.assertIn(".seg>button{min-height:44px", STYLE)                       # selettore a schede unico, anche nel Profilo

    def test_raggio_comune(self):
        self.assertIn("--r-card:24px;", STYLE)
        self.assertIn(".k-card{background:var(--card);border:1px solid var(--line);border-radius:var(--r-card);", STYLE)


if __name__ == "__main__":
    unittest.main()
