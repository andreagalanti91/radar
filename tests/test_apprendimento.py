"""Auto-apprendimento controllato (radar/apprendimento.py): registro unico dai registri esistenti, registri mancanti o vuoti,
fuori campione puro, passaggi «in raccolta» → «proposta»/«respinta», idempotenza della revisione settimanale, deriva.
Dati sintetici in una cartella temporanea, nessuna rete."""
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from radar import apprendimento as A

LUN = "2026-12-14T09:00:00"        # lunedì: settimana chiusa = domenica 13/12
LUN2 = "2026-12-21T09:00:00"       # lunedì dopo: domenica 20/12
ECC_COLS = ["asset", "segnale", "ingresso", "evento", "definizione", "chiusura_evento", "atr_w", "ema21_w", "esecuzione",
            "prezzo_apertura", "uscita", "prezzo_uscita", "motivo_uscita", "dlog", "registrato"]


def wcur(eq, trades, status="aperto", signal_date="2026-11-15", start="2026-10-20"):
    dates = [str(d.date()) for d in pd.date_range(start, periods=len(eq))]
    return {"status": status, "signal_date": signal_date,
            "history": {"eq_dates": dates, "eq1": list(eq), "trades": list(trades)}}


def tr(sig, exit_, pnl, reason="trail", side="short"):
    return {"signal": sig, "entry": sig, "exit": exit_, "reason": reason, "pnl_pct": pnl, "side": side}


def ecc_row(evento, dlog, uscita="2026-12-30", ingresso="2026-11-16"):
    r = dict.fromkeys(ECC_COLS, "")
    r.update(asset="BTC", ingresso=ingresso, evento=evento, uscita=uscita if dlog is not None else "",
             dlog="" if dlog is None else str(dlog))
    return r


def write_csv(path, cols, rows):
    b = io.StringIO()
    w = csv.DictWriter(b, fieldnames=cols)
    w.writeheader()
    w.writerows(rows)
    Path(path).write_text(b.getvalue())


CAND = {"candidati": [
    {"id": "eccesso_short", "fonte": "PREREG 6a775ca", "registrato": "2026-12-09", "file": "eccesso_short.csv",
     "metrica": "eccesso_short_dlog", "soglia": {"positivi_num": 2, "positivi_den": 3}, "eventi_minimi": 3, "settimane_minime": 0},
    {"id": "emergenti_v3", "fonte": "PREREG-AVANTI-V3", "registrato": "2026-11-30", "file": "emergenti_carta.json",
     "metrica": "emergenti_v3", "soglia": {"wr_min": 50, "rendimento_min": 0, "dd_min": -25, "fase_btc_long": True},
     "eventi_minimi": 20, "settimane_minime": 0}]}


def emergenti(chiuse, dd=-5.0, rend=3.0, fase=True, posizioni=()):
    return {"inizio": "2026-11-30", "dati_fino": "2026-12-13", "posizioni": list(posizioni), "chiuse": chiuse, "esclusi": [],
            "rendimento": rend, "dd": dd, "soglie": {"dd_min": -25}, "verifica": {"fase_btc_long": {"ok": fase}}}


def chiusa(i, pnl, ing="2026-12-01", usc="2026-12-10"):
    return {"t": f"C{i}", "ing": ing, "usc": usc, "pnl": pnl}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def put(self, name, obj):
        (self.d / name).write_text(json.dumps(obj))


class Aggregazione(Base):
    def setUp(self):
        super().setUp()
        self.put("scanner_registro.json", {"inizio": "2026-11-29", "settimane": [{"settimana": "2026-12-13", "carta": 104.0}],
                                           "operazioni": [
            {"t": "AAA", "lato": "long", "ing": "2026-12-01", "usc": "2026-12-08", "rend": 10.0, "pre": False},
            {"t": "BBB", "lato": "short", "ing": "2026-12-01", "usc": "2026-12-08", "rend": -4.0, "pre": False},
            {"t": "CCC", "lato": "long", "ing": "2026-12-08", "pre": False},
            {"t": "OLD", "lato": "long", "ing": "2026-10-01", "usc": "2026-12-08", "rend": 50.0, "pre": True}]})
        self.put("trx_carta.json", {"inizio": "2026-11-25", "capitale": 10000.0, "capitale_chiuse": 10500.0,
                                    "dati_fino": "2026-12-13", "operazioni": [
            {"ingresso": "2026-11-20", "stato": "chiusa", "pnl_pct": 99.0},          # prima dell'avvio: esclusa
            {"ingresso": "2026-11-30", "stato": "chiusa", "pnl_pct": 5.0},
            {"ingresso": "2026-12-08", "stato": "aperta", "pnl_pct": -2.0}]})
        self.put("emergenti_carta.json", emergenti([chiusa(1, 20.0), chiusa(2, -10.0), chiusa(0, 70.0, ing="2026-11-20")],
                                                   posizioni=[{"t": "X"}]))
        self.put("uscite_carta.json", {"eventi": [
            {"asset": "BTC", "ingresso": "2026-11-16", "regola": "F3-M50", "tipo": "uscita_meta", "quota": 0.5, "movimento_pct": 30.0},
            {"asset": "BTC", "ingresso": "2026-11-16", "regola": "META-30G", "tipo": "attivazione", "movimento_pct": 15.0},
            {"asset": "BTC", "ingresso": "2026-11-16", "regola": "W3.2", "tipo": "chiusura", "movimento_pct": 20.0},
            {"asset": "ETH", "ingresso": "2026-11-09", "regola": "F3-M50", "tipo": "attivazione", "movimento_pct": 16.0}]})
        write_csv(self.d / "previsioni_esterne.csv", ["id", "data", "stato"],
                  [{"id": "G1", "data": "2026-12-09", "stato": "riuscita"}, {"id": "C2", "data": "2026-12-09", "stato": "parziale"},
                   {"id": "R3", "data": "2026-12-09", "stato": "fallita"}, {"id": "X4", "data": "2026-12-10", "stato": "scaduta"}])
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, [ecc_row("2026-12-04", None), ecc_row("2026-12-05", 0.03)])
        self.put("journal.json", {"trades": [
            {"id": "t1", "strategy": "w2", "asset": "BTC", "side": "short", "exit": {"price": 1}, "result_pct": 8.0,
             "compare": {"slip_entry_pct": 0.2, "slip_exit_pct": 0.4, "delay_entry_h": 2.0, "delay_exit_h": 6.0}},
            {"id": "t2", "strategy": "w2", "asset": "BTC", "side": "short",
             "compare": {"slip_entry_pct": 0.0, "delay_entry_h": 4.0}}],
            "ref": {"w2": {"signal_date": "2026-11-15"}}})
        self.report = {"weekly": wcur([1.0, 1.05, 1.02], [tr("2026-10-25", "2026-11-02", 12.0, side="long"),
                                                        tr("2026-11-01", "2026-11-09", -3.0, reason="stop"),
                                                        tr("2026-11-15", None, 6.0, reason="open")])}

    def test_ogni_fonte(self):
        out = A.giro(self.report, self.d, LUN)
        s = out["strumenti"]
        b = s["w32_btc"]   # il trade con segnale prima del 31/10 non conta
        self.assertEqual((b["n_segnali"], b["chiusi"], b["aperti"], b["wr"], b["medio_pct"]), (2, 1, 1, 0.0, -3.0))
        self.assertEqual(b["aperti_pnl_pct"], [6.0])
        self.assertEqual(b["limiti"]["stato"], "dentro")
        self.assertEqual(b["diario"]["slip_ingresso_pct"], 0.1)
        self.assertEqual(b["diario"]["ritardo_ingresso_h"], 3.0)
        self.assertEqual(b["diario"]["slip_uscita_pct"], 0.4)
        sc = s["scanner"]  # le «pre» restano fuori
        self.assertEqual((sc["n_segnali"], sc["chiusi"], sc["aperti"], sc["wr"], sc["medio_pct"], sc["cumulato_pct"]),
                         (3, 2, 1, 50.0, 3.0, 4.0))
        t = s["trx"]
        self.assertEqual((t["n_segnali"], t["chiusi"], t["aperti"], t["medio_pct"], t["cumulato_pct"]), (2, 1, 1, 5.0, 5.0))
        e = s["emergenti"]
        self.assertEqual((e["chiusi"], e["aperti"], e["wr"], e["medio_pct"], e["cumulato_pct"]), (2, 1, 50.0, 5.0, 3.0))
        u = s["uscite_carta"]
        self.assertEqual((u["n_segnali"], u["chiusi"], u["aperti"]), (2, 1, 1))
        self.assertEqual(u["per_regola"]["F3-M50"]["medio_pct"], 25.0)       # metà a +30, metà con W3.2 a +20
        self.assertEqual(u["per_regola"]["F3-M50"]["differenza_media_punti"], 5.0)
        p = s["previsioni"]
        self.assertEqual((p["n_segnali"], p["chiusi"], p["aperti"], p["wr"]), (4, 3, 1, 50.0))
        x = s["eccesso_short"]
        self.assertEqual((x["n_segnali"], x["chiusi"], x["aperti"]), (2, 1, 1))
        self.assertEqual(s["diario"]["n_segnali"], 2)
        self.assertEqual(s["w32_eth"]["stato"], "assente")
        self.assertEqual(out["allarmi"], [])

    def test_fonti_incoerenti_e_vecchie(self):
        j = json.loads((self.d / "journal.json").read_text())
        j["ref"]["w2"]["signal_date"] = "2026-11-08"
        self.put("journal.json", j)
        out = A.giro(self.report, self.d, "2026-12-30T09:00:00")
        txt = " ".join(out["controlli"])
        self.assertIn("incoerenti", txt)
        self.assertIn("TRX sulla carta: dati fermi", txt)


class Mancanti(Base):
    def test_cartella_vuota(self):
        out = A.giro({}, self.d, LUN)
        for sid, s in out["strumenti"].items():
            self.assertIn(s["stato"], ("assente", "vuoto"), sid)
            self.assertIsNone(s.get("wr"))
        self.assertEqual(out["revisione"]["candidati"], [])
        self.assertTrue((self.d / A.FILE).exists())
        self.assertEqual(A.riepilogo(self.d)["strumenti"].keys(), out["strumenti"].keys())

    def test_file_vuoti_o_rotti(self):
        for n in ("scanner_registro.json", "trx_carta.json", "journal.json"):
            (self.d / n).write_text("")
        (self.d / "emergenti_carta.json").write_text("{rotto")
        (self.d / "eccesso_short.csv").write_text(",".join(ECC_COLS) + "\n")
        (self.d / A.CANDIDATI).write_text(json.dumps(CAND))
        out = A.giro(None, self.d, LUN)
        s = out["strumenti"]
        self.assertEqual(s["scanner"]["stato"], "vuoto")
        self.assertEqual(s["emergenti"]["stato"], "illeggibile")
        self.assertEqual(s["eccesso_short"]["stato"], "vuoto")
        es = {c["id"]: c["esito"] for c in out["revisione"]["candidati"]}
        self.assertEqual(es, {"eccesso_short": "in raccolta", "emergenti_v3": "in raccolta"})

    def test_riepilogo_senza_file(self):
        self.assertIsNone(A.riepilogo(self.d))


class Candidati(Base):
    def setUp(self):
        super().setUp()
        self.put(A.CANDIDATI, CAND)

    def esito(self, out, cid):
        return next(c for c in out["revisione"]["candidati"] if c["id"] == cid)

    def test_fuori_campione(self):
        # 3 eventi chiusi positivi PRIMA della registrazione e 2 negativi dopo: contano solo i 2 dopo
        rows = [ecc_row(d, 0.05) for d in ("2026-11-20", "2026-12-01", "2026-12-09")] + \
               [ecc_row("2026-12-10", -0.01, uscita="2026-12-12"), ecc_row("2026-12-11", -0.02, uscita="2026-12-12")]
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        c = self.esito(A.giro({}, self.d, LUN), "eccesso_short")
        self.assertEqual(c["eventi"], 2)
        self.assertEqual(c["numeri"]["positivi"], 0)
        self.assertEqual(c["esito"], "in raccolta")
        # anche emergenti: le chiuse con ingresso prima del 30/11 non contano
        self.put("emergenti_carta.json", emergenti([chiusa(i, 5.0, ing="2026-11-20") for i in range(25)]))
        A_ = A.valuta(CAND["candidati"][1], self.d, "2026-12-13")
        self.assertEqual((A_["eventi"], A_["esito"]), (0, "in raccolta"))

    def test_dati_dopo_la_domenica_non_contano(self):
        rows = [ecc_row(d, 0.02, uscita="2026-12-12") for d in ("2026-12-10", "2026-12-11")] + \
               [ecc_row("2026-12-12", 0.02, uscita="2026-12-15")]   # chiuso dopo la domenica 13/12
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        self.assertEqual(self.esito(A.giro({}, self.d, LUN), "eccesso_short")["eventi"], 2)

    def test_raccolta_poi_proposta(self):
        rows = [ecc_row("2026-12-10", 0.02, uscita="2026-12-12"), ecc_row("2026-12-11", -0.01, uscita="2026-12-12")]
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        self.assertEqual(self.esito(A.giro({}, self.d, LUN), "eccesso_short")["esito"], "in raccolta")
        rows.append(ecc_row("2026-12-15", 0.03, uscita="2026-12-18"))
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        out = A.giro({}, self.d, LUN2)
        c = self.esito(out, "eccesso_short")
        self.assertEqual((c["esito"], c["eventi"], c["numeri"]["positivi"]), ("proposta", 3, 2))
        self.assertEqual(out["proposte"][0]["id"], "eccesso_short")
        self.assertIn("2/3", out["proposte"][0]["motivazione"])

    def test_raccolta_poi_respinta(self):
        rows = [ecc_row(d, v, uscita="2026-12-12") for d, v in (("2026-12-10", 0.02), ("2026-12-11", -0.01), ("2026-12-12", -0.03))]
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        c = self.esito(A.giro({}, self.d, LUN), "eccesso_short")
        self.assertEqual(c["esito"], "respinta")

    def test_emergenti_settimane_e_condizioni(self):
        c = dict(CAND["candidati"][1], settimane_minime=26)
        self.put("emergenti_carta.json", emergenti([chiusa(i, 5.0) for i in range(20)]))
        self.assertEqual(A.valuta(c, self.d, "2026-12-13")["esito"], "in raccolta")   # 20 chiuse ma 1 settimana su 26
        self.assertEqual(A.valuta(c, self.d, "2027-06-06")["esito"], "proposta")
        self.put("emergenti_carta.json", emergenti([chiusa(i, 5.0) for i in range(20)], dd=-30.0))
        r = A.valuta(c, self.d, "2027-06-06")
        self.assertEqual(r["esito"], "respinta")
        self.assertIn("dd", r["motivazione"])

    def test_senza_prereg_non_si_valuta(self):
        r = A.valuta({"id": "x", "fonte": "idea", "registrato": "2026-12-01", "metrica": "emergenti_v3"}, self.d, "2026-12-13")
        self.assertEqual(r["esito"], "non valutabile")

    def test_idempotenza(self):
        rows = [ecc_row(d, 0.02, uscita="2026-12-12") for d in ("2026-12-10", "2026-12-11", "2026-12-12")]
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        A.giro({}, self.d, LUN)
        t1 = (self.d / A.FILE).read_text()
        out = A.giro({}, self.d, "2026-12-15T17:00:00")      # stessa settimana, più tardi
        self.assertEqual((self.d / A.FILE).read_text(), t1)  # nessuna riscrittura
        self.assertEqual(len(A.carica(self.d)["revisioni"]), 1)
        self.assertEqual(self.esito(out, "eccesso_short")["esito"], "proposta")
        # domenica stessa: la settimana non è chiusa, nessuna nuova revisione
        A.giro({}, self.d, "2026-12-20T23:00:00")
        self.assertEqual(len(A.carica(self.d)["revisioni"]), 1)
        # settimana dopo: nuova revisione, la decisione presa resta anche se i dati cambiano
        rows += [ecc_row(d, -0.05, uscita="2026-12-18") for d in ("2026-12-15", "2026-12-16")]
        write_csv(self.d / "eccesso_short.csv", ECC_COLS, rows)
        out = A.giro({}, self.d, LUN2)
        st = A.carica(self.d)
        self.assertEqual([r["settimana"] for r in st["revisioni"]], ["2026-12-13", "2026-12-20"])
        c = self.esito(out, "eccesso_short")
        self.assertEqual((c["esito"], c["decisa_il"], c["numeri"]["positivi"]), ("proposta", "2026-12-13", 3))
        self.assertEqual(c["eventi"], 5)

    def test_ultima_domenica(self):
        self.assertEqual(A.ultima_domenica("2026-12-14T00:05:00"), "2026-12-13")
        self.assertEqual(A.ultima_domenica("2026-12-13T23:59:00"), "2026-12-06")
        self.assertEqual(A.ultima_domenica(pd.Timestamp("2026-12-19 10:00", tz="UTC")), "2026-12-13")


class Deriva(Base):
    def test_w32_fuori_dai_limiti(self):
        rep = {"weekly": wcur([1.0, 1.2, 0.9], [tr("2026-11-15", None, -8.0, reason="open")]),
               "weekly_eth": wcur([1.0, 0.95], [], status="nessuno")}
        out = A.giro(rep, self.d, LUN)
        self.assertEqual(out["strumenti"]["w32_btc"]["limiti"]["stato"], "fuori dai limiti")
        self.assertEqual(out["strumenti"]["w32_eth"]["limiti"]["stato"], "dentro")
        a = out["allarmi"]
        self.assertEqual([x["strumento"] for x in a], ["w32_btc"])
        self.assertIn("−25,0%", a[0]["dato"])
        self.assertEqual(A.riepilogo(self.d)["allarmi"][0]["strumento"], "w32_btc")   # nel file con il dato

    def test_carta_fuori_dai_limiti(self):
        self.put("emergenti_carta.json", emergenti([], dd=-31.0))
        self.put("trx_carta.json", {"inizio": "2026-11-25", "capitale": 10000.0, "dati_fino": "2026-12-13",
                                    "operazioni": [{"ingresso": "2026-11-30", "stato": "chiusa", "pnl_pct": -30.0}]})
        out = A.giro({}, self.d, LUN)
        self.assertEqual(sorted(x["strumento"] for x in out["allarmi"]), ["emergenti", "trx"])

    def test_salva_solo_se_cambia(self):
        rep = {"weekly": wcur([1.0, 1.02], [tr("2026-11-15", None, 2.0, reason="open")])}
        A.giro(rep, self.d, LUN)
        t1 = (self.d / A.FILE).read_text()
        rep["weekly"]["history"]["trades"][0]["pnl_pct"] = 3.5      # cambia solo il risultato aperto
        rep["weekly"]["history"]["eq1"][-1] = 1.03
        out = A.giro(rep, self.d, "2026-12-14T10:00:00")
        self.assertEqual((self.d / A.FILE).read_text(), t1)
        self.assertEqual(out["strumenti"]["w32_btc"]["aperti_pnl_pct"], [3.5])


if __name__ == "__main__":
    unittest.main()
