"""Avviso Telegram settimanale dello scanner (radar/scanner_telegram.py, richiesta dell'utente del 09/12/2026). Test puri, senza rete."""
import re
import unittest

from radar import scanner_telegram as S
from radar import telegram as tg


def pos(t, lato, px_in, ult, trail, mv, d, lev=10.0, rk=1):
    return {"t": t, "lato": lato, "evento": None, "ing": "2026-11-16", "px_in": px_in, "ult": ult, "trail": trail, "mv": mv,
            "d_in": d / 100, "d_stop_in": d, "lev_max": lev, "protetto": -d, "rk": rk}


def nuova(t, lato, ult, d0, lev):
    return {"t": t, "lato": lato, "evento": "ingresso", "ult": ult, "d0": d0 / 100, "d_stop_in": d0, "lev_max": lev}


def uscita(t, da, px_in=None, ult=None, motivo="distribuzione", **kw):
    return {"t": t, "lato": "flat", "evento": "uscita", "da": da, "px_in": px_in, "ult": ult, "motivo": motivo, **kw}


def risultato(righe, settimana="2026-12-06", provvisorio=False):
    from radar.scanner_registro import esposizione
    out = {"settimana": settimana, "provvisorio": provvisorio, "righe": righe,
           "nuovi": [r["t"] for r in righe if r.get("evento") == "ingresso"],
           "uscite": [r["t"] for r in righe if r.get("evento") == "uscita"]}
    out["esposizione"] = esposizione(out)
    return out


APERTE = [pos("BTC", "short", 65285.7, 46428.74, 60631.39, 28.9, -7.1),
          pos("ETH", "short", 2125.33, 1431.96, 2020.33, 32.6, -4.9),
          pos("SOL", "short", 86.45, 61.2, 89.19, 29.2, 3.2),
          pos("PEPE", "short", 3.47652e-06, 3.52e-06, 5.03696e-06, -1.3, 44.9, 2.0),
          pos("BEAMX", "long", 0.00406, 0.003448, 0.002528, -15.1, 37.8, 2.0),
          pos("M", "short", 1.4023, 0.5165, 1.493, 63.2, 6.5, 8.5)]
CON_NOVITA = risultato(APERTE + [nuova("ALGO", "long", 0.1236, 44.0, 2.0), nuova("ZRO", "short", 0.696, 146.1, 0.6),
                                 uscita("XLM", "short", 0.177822, 0.1198),
                                 uscita("RUNE", "long", 0.566566, 0.446, motivo="oltre la EMA 21"),
                                 uscita("JST", "long", None, 0.14441, motivo="trailing", uscita="2026-12-03"),
                                 uscita("ADA", "short", 0.2, 0.15, motivo="trailing", uscita="2026-12-02", px_out=0.17)])
SENZA = risultato(APERTE)

MATTINA = "2026-12-07 07:10"     # lunedì 08:10 in Italia
NOTTE = "2026-12-07 00:06"       # lunedì 01:06 in Italia


class Formato(unittest.TestCase):
    def test_titolo_sezioni_e_chiusura(self):
        t = S.testo(CON_NOVITA, "2026-12-07 10:00")
        righe = t.split("\n")
        self.assertEqual(righe[0], "📋 <b>Scanner · settimana del 06/12 · 2 nuove, 4 uscite</b>")
        self.assertEqual(righe[-1], "Solo informativo: non è un segnale per mettere capitale.")
        self.assertEqual(righe[-2], tg.foot("scanner", "Scanner"))
        self.assertIn('href="https://andreagalanti91.github.io/radar/#scanner"', t)
        self.assertIn("ingresso oggi all'apertura (00:00 UTC)", t)   # messaggio di lunedì
        self.assertIn("🟢 <b>ALGO</b> LONG · ~$0,1236 · stop ~$0,06922 (44,0%) · leva max 2x", t)
        self.assertIn("🔴 <b>ZRO</b> SHORT · ~$0,696 · stop ~$1,71 (146,1%) · leva max 0,6x", t)
        self.assertIn("🎯 <b>XLM</b> SHORT · +32,6% (stimato) · distribuzione", t)
        self.assertIn("🛑 <b>RUNE</b> LONG · −21,3% (stimato) · media a 21 settimane", t)
        self.assertIn("⚪ <b>JST</b> LONG · risultato n.d. · uscita automatica 03/12", t)   # nessun dato inventato
        self.assertIn("🎯 <b>ADA</b> SHORT · +15,0% · uscita automatica 02/12", t)        # px_out: non stimato
        self.assertIn("<b>Aperte</b>: 8 (2 long · 6 short), di cui 2 nuove", t)
        self.assertIn("Migliori: M +63,2% · ETH +32,6% · SOL +29,2%", t)
        self.assertIn("Peggiori: BEAMX −15,1% · PEPE −1,3% · BTC +28,9%", t)
        self.assertIn("protette 2 su 6", t)
        self.assertIn("Impatto: mercato +10% →", t)
        self.assertNotIn("provvisorio", righe[0])

    def test_un_messaggio_altro_giorno_dice_la_data(self):
        t = S.testo(CON_NOVITA, "2026-12-08 10:00")
        self.assertIn("ingresso lun 07/12 all'apertura", t)

    def test_tag_ammessi_e_bilanciati(self):
        t = S.testo(CON_NOVITA, MATTINA)
        tags = set(re.findall(r"</?([a-z]+)", t))
        self.assertLessEqual(tags, {"b", "i", "code", "a", "blockquote"})
        for x in ("b", "a", "blockquote"):
            self.assertEqual(len(re.findall(rf"<{x}[ >]", t)), t.count(f"</{x}>"))

    def test_escape_dei_nomi(self):
        out = risultato(APERTE + [nuova("A<B", "long", 1.5, 20.0, 4.0)])
        self.assertIn("<b>A&lt;B</b>", S.testo(out, MATTINA))

    def test_troncamento_e_limite(self):
        molte = [nuova(f"N{i:03d}", "short", 0.5 + i / 1000, 30.0, 3.0) for i in range(300)]
        tante = [uscita(f"U{i:03d}", "long", 1.0, 0.9) for i in range(300)]
        out = risultato(APERTE + molte + tante)
        t = S.testo(out, MATTINA)
        self.assertLessEqual(len(t), S.LIMITE)
        self.assertLess(len(t), 4096)
        self.assertIn(f"e altre {300 - S.MAX_RIGHE}", t)
        self.assertEqual(sum(1 for r in t.split("\n") if r.startswith("🔴 <b>N")), S.MAX_RIGHE)
        self.assertTrue(t.endswith(S.SOLO_INFO))

    def test_troncamento_riduce_le_righe_se_serve(self):
        lunghi = [nuova("X" * 300 + str(i), "long", 2.0, 30.0, 3.0) for i in range(12)]
        t = S.testo(risultato(APERTE + lunghi), MATTINA)
        self.assertLessEqual(len(t), S.LIMITE)
        self.assertIn("e altre", t)

    def test_niente_e_altre_1(self):
        nove = [nuova(f"N{i}", "long", 1.5, 30.0, 3.0) for i in range(S.MAX_RIGHE + 1)]
        t = S.testo(risultato(APERTE + nove), MATTINA)
        self.assertNotIn("e altre 1\n", t)
        self.assertEqual(sum(1 for r in t.split("\n") if r.startswith("🟢 <b>N")), S.MAX_RIGHE + 1)

    def test_prezzi(self):
        self.assertEqual(S.prezzo(46428.74), "$46.429")
        self.assertEqual(S.prezzo(458.57), "$459")
        self.assertEqual(S.prezzo(13.54), "$13,54")
        self.assertEqual(S.prezzo(0.1236), "$0,1236")
        self.assertEqual(S.prezzo(3.52e-06), "$0,00000352")
        self.assertEqual(S.prezzo(0.5), "$0,50")
        self.assertEqual(S.prezzo(None), "n.d.")

    def test_migliori_e_peggiori_senza_doppioni(self):
        out = risultato(APERTE[:4])
        t = S.testo(out, MATTINA)
        self.assertIn("migliore ETH +32,6%", t)
        best, worst = S._top(APERTE[:4])
        self.assertEqual([x[0] for x in best], ["ETH", "SOL", "BTC"])
        self.assertEqual([x[0] for x in worst], ["PEPE"])

    def test_esposizione_assente_si_ricalcola(self):
        out = dict(CON_NOVITA)
        out.pop("esposizione")
        self.assertEqual(S.testo(out, MATTINA), S.testo(CON_NOVITA, MATTINA))


class SenzaNovita(unittest.TestCase):
    def test_riepilogo_breve(self):
        t = S.testo(SENZA, MATTINA)
        righe = t.split("\n")
        self.assertEqual(righe[0], "📋 <b>Scanner · settimana del 06/12 · nessuna novità</b>")
        self.assertEqual(righe[1], "<b>Nuove posizioni</b>: nessuna")
        self.assertEqual(righe[2], "<b>Uscite</b>: nessuna")
        self.assertTrue(righe[3].startswith("<b>Aperte</b>: 6 (1 long · 5 short) · media"))
        self.assertIn("migliore M +63,2%", righe[4])
        self.assertIn("peggiore BEAMX −15,1%", righe[4])
        self.assertTrue(righe[5].startswith("<blockquote expandable>"))
        self.assertEqual(righe[-1], S.SOLO_INFO)
        self.assertNotIn("Migliori:", t)

    def test_si_invia_comunque(self):
        st, inviati = {}, []
        self.assertTrue(S.update(st, SENZA, MATTINA, send=lambda t: inviati.append(t) or 7))
        self.assertEqual(len(inviati), 1)
        self.assertIn("nessuna novità", inviati[0])

    def test_nessuna_aperta(self):
        out = risultato([{"t": "AAA", "lato": "flat", "evento": None}])
        t = S.testo(out, MATTINA)
        self.assertIn("<b>Aperte</b>: nessuna", t)


class Giro(unittest.TestCase):
    def test_notte_silenziosa(self):
        st, inviati = {}, []
        send = lambda t: inviati.append(t) or 1  # noqa: E731
        self.assertTrue(S.notte(NOTTE))
        self.assertFalse(S.update(st, CON_NOVITA, NOTTE, send=send))
        self.assertFalse(S.update(st, CON_NOVITA, "2026-12-07 05:59", send=send))   # 06:59 in Italia
        self.assertEqual(inviati, [])
        self.assertNotIn("2026-12-06", st.get(S.KEY, {}).get("settimane", {}))
        self.assertTrue(S.update(st, CON_NOVITA, "2026-12-07 06:00", send=send))    # 07:00 in Italia
        self.assertEqual(len(inviati), 1)

    def test_notte_ora_legale(self):
        self.assertTrue(S.notte("2026-07-06 04:30"))    # 06:30 in Italia (UTC+2)
        self.assertFalse(S.notte("2026-07-06 05:00"))   # 07:00
        self.assertTrue(S.notte("2026-07-06 21:00"))    # 23:00

    def test_dedupe(self):
        st, inviati = {}, []
        send = lambda t: inviati.append(t) or 1  # noqa: E731
        self.assertTrue(S.update(st, CON_NOVITA, MATTINA, send=send))
        self.assertFalse(S.update(st, CON_NOVITA, MATTINA, send=send))         # giro ripetuto
        self.assertFalse(S.update(st, CON_NOVITA, "2026-12-08 10:00", send=send))
        self.assertEqual(len(inviati), 1)
        m = st[S.KEY]["settimane"]["2026-12-06"]
        self.assertEqual((m["nuove"], m["uscite"], m["provvisorio"]), (2, 4, False))
        nuova_sett = risultato(APERTE, settimana="2026-12-13")
        self.assertTrue(S.update(st, nuova_sett, "2026-12-14 08:00", send=send))
        self.assertEqual(len(inviati), 2)

    def test_stato_tiene_poche_settimane(self):
        st = {S.KEY: {"settimane": {f"2026-{m:02d}-01": {} for m in range(1, 13)}}}
        S.update(st, CON_NOVITA, MATTINA, send=lambda t: 1)
        self.assertEqual(len(st[S.KEY]["settimane"]), S.TENUTE)
        self.assertIn("2026-12-06", st[S.KEY]["settimane"])

    def test_invio_fallito_si_riprova(self):
        st = {}
        self.assertFalse(S.update(st, CON_NOVITA, MATTINA, send=lambda t: False))
        self.assertNotIn("2026-12-06", st.get(S.KEY, {}).get("settimane", {}))

        def boom(t):
            raise RuntimeError("rete")
        self.assertFalse(S.update(st, CON_NOVITA, "2026-12-07 08:10", send=boom))
        self.assertNotIn("2026-12-06", st[S.KEY]["settimane"])
        inviati = []
        self.assertTrue(S.update(st, CON_NOVITA, "2026-12-07 09:10", send=lambda t: inviati.append(t) or 42))
        self.assertEqual(len(inviati), 1)
        self.assertIn("2026-12-06", st[S.KEY]["settimane"])

    def test_provvisorio_dentro_la_finestra_aspetta(self):
        st, inviati = {}, []
        send = lambda t: inviati.append(t) or 1  # noqa: E731
        provv = risultato(APERTE, provvisorio=True)
        for now in (MATTINA, "2026-12-08 12:00", "2026-12-08 21:00"):   # lunedì e martedì (domenica + 2 giorni)
            self.assertFalse(S.update(st, provv, now, send=send))
        self.assertEqual(inviati, [])
        # diventa definitivo entro la finestra: parte senza nota
        self.assertTrue(S.update(st, risultato(APERTE), "2026-12-08 21:00", send=send))   # 22:00 in Italia
        self.assertNotIn("provvisorio", inviati[0])

    def test_provvisorio_oltre_la_finestra_parte_con_la_nota(self):
        st, inviati = {}, []
        provv = risultato(CON_NOVITA["righe"], provvisorio=True)
        self.assertTrue(S.update(st, provv, "2026-12-09 07:10", send=lambda t: inviati.append(t) or 1))   # mercoledì
        t = inviati[0]
        self.assertTrue(t.split("\n")[0].endswith("(provvisorio)</b>"))
        self.assertIn("⏳ Risultato provvisorio", t)
        self.assertTrue(st[S.KEY]["settimane"]["2026-12-06"]["provvisorio"])

    def test_settimana_superata_o_non_chiusa(self):
        st, inviati = {}, []
        send = lambda t: inviati.append(t) or 1  # noqa: E731
        self.assertFalse(S.update(st, CON_NOVITA, "2026-12-14 08:00", send=send))   # 8 giorni dopo
        self.assertFalse(S.update(st, CON_NOVITA, "2026-12-06 20:00", send=send))   # domenica stessa
        self.assertEqual(inviati, [])

    def test_risultato_vuoto_o_assente(self):
        st = {}
        for out in (None, {}, {"settimana": "2026-12-06", "righe": []}, {"settimana": "x", "righe": [{"t": "A"}]}):
            self.assertFalse(S.update(st, out, MATTINA, send=lambda t: self.fail("non deve inviare")))
        self.assertEqual(st.get(S.KEY, {}).get("settimane", {}), {})


class Collegamento(unittest.TestCase):
    def test_giro_orario_protetto(self):
        import inspect

        from radar import cli
        src = inspect.getsource(cli.daily)
        self.assertIn('_soft("avviso Telegram dello scanner", lambda: mod("scanner_telegram").update(st, report["scanner"], _now()))', src)
        self.assertIn('_soft("stato dopo l\'avviso dello scanner", _save_state, st)', src)


if __name__ == "__main__":
    unittest.main()
