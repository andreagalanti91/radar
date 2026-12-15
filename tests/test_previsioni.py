"""Registro delle previsioni esterne (radar/previsioni.py): dati sintetici, nessuna rete."""
import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from radar import previsioni as P

INIZIO = pd.Timestamp("2026-12-09 16:00")
G1 = {"id": "G1", "autore": "Grains", "data": "2026-12-09", "asset": "BTC", "tesi": "t", "criterio": "c",
      "inizio": "2026-12-09 16:00", "scadenza": "2026-12-16 23:59", "stato": "aperta", "data_esito": "", "nota_esito": ""}
C2 = {**G1, "id": "C2", "autore": "Chento", "scadenza": "2027-01-08 23:59"}
R3 = {**G1, "id": "R3", "autore": "Reaper", "scadenza": "2027-01-31 23:59"}
N_G1 = 7 * 24 + 8          # ore dal 09/12 16:00 al 16/12 23:00 comprese
N_C2 = 30 * 24 + 8         # ore dal 09/12 16:00 all'08/01 23:00 comprese
G1_N, C2_N = 50_500.0, 50_000.0   # candele neutre (nessuna soglia toccata)


def ore(valori, inizio=INIZIO) -> pd.DataFrame:
    """valori = [(massimo, minimo, chiusura), ...] in ore consecutive da `inizio`; apertura = chiusura."""
    idx = pd.date_range(inizio, periods=len(valori), freq="h")
    return pd.DataFrame({"open": [v[2] for v in valori], "high": [v[0] for v in valori], "low": [v[1] for v in valori],
                         "close": [v[2] for v in valori]}, index=idx)


def n(k, v):
    return [(v, v, v)] * k


def muto(fn, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return fn(*a, **k)


def val(riga, h, w=None, now=None):
    righe, esiti = muto(P.valuta, [riga], h, w, now)
    return righe[0], esiti[0]


class TestG1(unittest.TestCase):
    def test_riuscita_tocco_poi_chiusura(self):
        h = ore(n(3, G1_N) + [(51_800, 50_600, 51_000)] + n(2, G1_N) + [(50_400, 49_800, 49_900)])
        r, e = val(G1, h)
        self.assertEqual(r["stato"], "riuscita")
        self.assertEqual(r["data_esito"], "2026-12-09 22:00")
        self.assertTrue(e["cambiato"])

    def test_tocco_e_chiusura_nella_stessa_candela_non_contano(self):
        h = ore(n(3, G1_N) + [(51_800, 49_500, 49_900)] + n(N_G1 - 4, G1_N))
        self.assertEqual(val(G1, h.iloc[:10])[0]["stato"], "aperta")
        r, _ = val(G1, h)
        self.assertEqual(r["stato"], "fallita")      # alla scadenza: la sequenza non c'è
        self.assertIn("tocco", r["nota_esito"])

    def test_chiusura_prima_del_tocco_non_conta(self):
        h = ore([(50_400, 49_000, 49_500), (51_900, 50_500, 50_800)] + n(N_G1 - 2, G1_N))
        self.assertEqual(val(G1, h)[0]["stato"], "fallita")

    def test_fallita_alla_scadenza_solo_con_tutte_le_ore(self):
        h = ore(n(N_G1, G1_N))
        self.assertEqual(val(G1, h.iloc[:-1])[0]["stato"], "aperta")
        r, _ = val(G1, h)
        self.assertEqual((r["stato"], r["data_esito"]), ("fallita", "2026-12-16 23:59"))

    def test_chiusura_dopo_la_scadenza_non_conta(self):
        h = ore(n(5, G1_N) + [(51_800, 50_600, 51_000)] + n(N_G1 - 6, G1_N) + [(50_000, 49_000, 49_100)])
        self.assertEqual(val(G1, h)[0]["stato"], "fallita")

    def test_prima_dell_inizio_non_conta(self):
        h = ore([(52_000, 50_600, 51_000)] + n(N_G1, G1_N) , inizio=INIZIO - pd.Timedelta(hours=1))
        h.iloc[1:3, :] = 49_000       # chiusure basse dopo un tocco avvenuto prima dell'inizio
        self.assertEqual(val(G1, h)[0]["stato"], "fallita")


class TestDatiMancanti(unittest.TestCase):
    def test_buco_ferma_la_lettura(self):
        h = ore(n(3, G1_N) + [(51_800, 50_600, 51_000)] + n(3, G1_N) + [(50_400, 49_800, 49_900)] + n(N_G1 - 8, G1_N))
        h = h.drop(h.index[5])        # buco fra il tocco e la chiusura
        r, e = val(G1, h)
        self.assertEqual(r["stato"], "aperta")       # né riuscita (sequenza oltre il buco) né fallita (scadenza non coperta)
        self.assertIn("buco", e["dettaglio"])

    def test_manca_la_prima_ora(self):
        h = ore(n(N_G1, G1_N)).iloc[1:]
        self.assertEqual(val(G1, h)[0]["stato"], "aperta")

    def test_nessuna_candela(self):
        for h in (None, pd.DataFrame(columns=["open", "high", "low", "close"])):
            self.assertEqual(val(G1, h)[0]["stato"], "aperta")
            self.assertEqual(val(C2, h)[0]["stato"], "aperta")
        self.assertEqual(val(R3, None, pd.Series(dtype=float))[0]["stato"], "aperta")

    def test_candela_non_valida_diventa_buco(self):
        h = ore(n(N_G1, G1_N))
        h.iloc[50, h.columns.get_loc("high")] = 40_000     # massimo < minimo
        c = muto(P.orarie_valide, h, pd.Timestamp("2027-01-01"))
        self.assertEqual(val(G1, c)[0]["stato"], "aperta")

    def test_niente_look_ahead_ora_in_corso_esclusa(self):
        h = ore(n(3, G1_N) + [(51_800, 50_600, 51_000), (50_400, 49_800, 49_900)])
        ora_in_corso = h.index[-1] + pd.Timedelta(minutes=30)
        self.assertEqual(val(G1, muto(P.orarie_valide, h, ora_in_corso))[0]["stato"], "aperta")
        chiusa = h.index[-1] + pd.Timedelta(hours=1)
        self.assertEqual(val(G1, muto(P.orarie_valide, h, chiusa))[0]["stato"], "riuscita")

    def test_fonti_incoerenti_nessuna_decisione(self):
        arch = ore(n(10, G1_N))
        giro = ore(n(10, G1_N * 1.05))
        _, problema = P.unisci_orarie(arch, giro, pd.Timestamp("2027-01-01"))
        self.assertIsNotNone(problema)
        h, problema = P.unisci_orarie(arch.iloc[:5], ore(n(10, G1_N * 1.0005)), pd.Timestamp("2027-01-01"))
        self.assertIsNone(problema)
        self.assertEqual(len(h), 10)


class TestC2(unittest.TestCase):
    def test_parziale(self):
        h = ore(n(2, C2_N) + [(53_000, 50_000, 51_000)] + n(3, C2_N) + [(49_000, 47_000, 47_500)] + n(10, C2_N))
        r, _ = val(C2, h)
        self.assertEqual((r["stato"], r["data_esito"]), ("parziale", "2026-12-09 22:00"))

    def test_parziale_poi_riuscita_in_un_giro_successivo(self):
        base = n(2, C2_N) + [(53_000, 50_000, 51_000)] + n(3, C2_N) + [(49_000, 47_000, 47_500)]
        r, _ = val(C2, ore(base + n(5, 46_000)))
        self.assertEqual(r["stato"], "parziale")
        r2, e = val(r, ore(base + n(5, 46_000) + [(57_500, 40_500, 41_000)]))   # 56.950 dopo la parziale non conta
        self.assertEqual((r2["stato"], r2["data_esito"]), ("riuscita", "2026-12-10 04:00"))
        self.assertIn("chiusura", r2["nota_esito"])
        self.assertTrue(e["cambiato"])

    def test_minimo_nella_candela_della_parziale_non_conta(self):
        h = ore(n(2, C2_N) + [(53_000, 50_000, 51_000)] + n(2, C2_N) + [(49_000, 40_000, 47_000)] + n(3, C2_N))
        self.assertEqual(val(C2, h)[0]["stato"], "parziale")

    def test_riuscita_direttamente(self):
        h = ore(n(2, C2_N) + [(54_500, 50_000, 51_000)] + [(49_000, 47_000, 47_500), (47_000, 40_600, 41_000)])
        self.assertEqual(val(C2, h)[0]["stato"], "riuscita")

    def test_fallita_per_56950_prima(self):
        h = ore(n(2, C2_N) + [(57_000, 50_000, 56_000)] + [(53_000, 50_000, 51_000), (49_000, 47_000, 47_500)])
        r, _ = val(C2, h)
        self.assertEqual((r["stato"], r["data_esito"]), ("fallita", "2026-12-09 18:00"))
        h = ore(n(2, C2_N) + [(53_000, 50_000, 51_000), (57_000, 50_000, 52_000), (49_000, 47_000, 47_500)])
        self.assertEqual(val(C2, h)[0]["stato"], "fallita")

    def test_56950_esatto_non_invalida(self):
        h = ore([(56_950, 50_000, 51_000), (53_000, 50_000, 51_000), (49_000, 47_000, 47_500)])
        self.assertEqual(val(C2, h)[0]["stato"], "parziale")

    def test_tocco_e_chiusura_nella_stessa_candela_non_contano(self):
        h = ore(n(2, C2_N) + [(53_000, 46_000, 47_000)] + n(N_C2 - 3, C2_N))
        self.assertEqual(val(C2, h)[0]["stato"], "fallita")         # alla scadenza, senza sequenza

    def test_massimo_sopra_la_zona_non_e_un_tocco(self):
        h = ore([(55_000, 50_000, 51_000), (49_000, 47_000, 47_500)] + n(N_C2 - 2, C2_N))
        self.assertEqual(val(C2, h)[0]["stato"], "fallita")

    def test_parziale_resta_tale_alla_scadenza(self):
        h = ore([(53_000, 50_000, 51_000), (49_000, 47_000, 47_500)] + n(N_C2 - 2, 45_000))
        r, _ = val(C2, h)
        self.assertEqual(r["stato"], "parziale")
        r2, e = val(r, h)
        self.assertEqual(r2, r)
        self.assertFalse(e["cambiato"])
        self.assertIn("definitiva", e["dettaglio"])

    def test_parziale_con_buco_nessuna_decisione(self):
        base = [(53_000, 50_000, 51_000), (49_000, 47_000, 47_500)]
        h = ore(base + n(3, 46_000) + [(46_000, 40_000, 41_000)])
        r, _ = val(C2, h.iloc[:2])
        h = h.drop(h.index[3])
        self.assertEqual(val(r, h)[0]["stato"], "parziale")


C3 = {**G1, "id": "C3", "autore": "Chento", "data": "2026-12-14", "inizio": "2026-12-14 08:00",
      "scadenza": "2026-12-21 23:59"}
I3 = pd.Timestamp("2026-12-14 08:00")
N_C3 = 7 * 24 + 16         # ore dal 14/12 08:00 al 21/12 23:00 comprese
C3_N = 47_900.0            # candela neutra: né stop (49.568,2) né target (46.361,8)


def ore3(valori):
    return ore(valori, inizio=I3)


class TestC3(unittest.TestCase):
    def test_aperta_senza_tocchi(self):
        r, e = val(C3, ore3(n(10, C3_N)))
        self.assertEqual(r["stato"], "aperta")
        self.assertFalse(e["cambiato"])

    def test_fallita_stop_prima_del_target(self):
        r, _ = val(C3, ore3(n(3, C3_N) + [(49_568.2, 47_800, 49_000), (46_000, 44_000, 44_500)]))
        self.assertEqual((r["stato"], r["data_esito"]), ("fallita", "2026-12-14 11:00"))
        self.assertIn("-3,57%", r["nota_esito"])

    def test_sotto_lo_stop_non_conta(self):
        r, _ = val(C3, ore3([(49_568.1, 47_800, 49_000)]))
        self.assertEqual(r["stato"], "aperta")

    def test_stessa_candela_target_e_stop_fallita(self):
        r, _ = val(C3, ore3(n(2, C3_N) + [(49_600, 46_300, 47_000)]))
        self.assertEqual((r["stato"], r["data_esito"]), ("fallita", "2026-12-14 10:00"))

    def test_parziale(self):
        r, e = val(C3, ore3(n(2, C3_N) + [(47_900, 46_361.8, 46_500)] + n(3, 46_500)))
        self.assertEqual((r["stato"], r["data_esito"]), ("parziale", "2026-12-14 10:00"))
        self.assertIn("+3,13%", r["nota_esito"])
        self.assertTrue(e["cambiato"])

    def test_parziale_poi_riuscita_in_un_giro_successivo(self):
        base = n(2, C3_N) + [(47_900, 46_300, 46_500)] + n(3, 46_000)
        r, _ = val(C3, ore3(base))
        self.assertEqual(r["stato"], "parziale")
        r2, e = val(r, ore3(base + [(45_000, 44_274.8, 44_500)]))
        self.assertEqual((r2["stato"], r2["data_esito"]), ("riuscita", "2026-12-14 14:00"))
        self.assertIn("+7,49%", r2["nota_esito"])
        self.assertIn("target 1", r2["nota_esito"])
        self.assertTrue(e["cambiato"])

    def test_riuscita_nello_stesso_giro(self):
        r, _ = val(C3, ore3([(47_900, 46_300, 46_500), (46_500, 44_000, 44_200)]))
        self.assertEqual((r["stato"], r["data_esito"]), ("riuscita", "2026-12-14 09:00"))

    def test_t1_e_t2_nella_stessa_candela_riuscita(self):
        r, _ = val(C3, ore3([(47_900, 44_200, 44_500)]))
        self.assertEqual((r["stato"], r["data_esito"]), ("riuscita", "2026-12-14 08:00"))

    def test_parziale_poi_stop_resta_parziale(self):
        h = ore3([(47_900, 46_300, 46_500), (49_600, 46_000, 49_000), (46_000, 44_000, 44_100)] + n(N_C3 - 3, 46_000))
        r, e = val(C3, h)
        self.assertEqual((r["stato"], r["data_esito"]), ("parziale", "2026-12-14 08:00"))
        self.assertTrue(e["cambiato"])
        r2, e2 = val(r, h)            # giro successivo: resta parziale, nessuna riscrittura
        self.assertEqual(r2, r)
        self.assertFalse(e2["cambiato"])
        self.assertIn("definitiva: stop", e2["dettaglio"])

    def test_parziale_stessa_candela_t2_e_stop_resta_parziale(self):
        r, _ = val(C3, ore3([(47_900, 46_300, 46_500), (49_600, 44_000, 44_100)]))
        self.assertEqual(r["stato"], "parziale")

    def test_parziale_alla_scadenza_resta_parziale(self):
        h = ore3([(47_900, 46_300, 46_500)] + n(N_C3 - 1, 45_000))
        r, _ = val(C3, h)
        r2, e = val(r, h)
        self.assertEqual(r2["stato"], "parziale")
        self.assertIn("scadenza", e["dettaglio"])

    def test_scaduta_solo_con_tutte_le_ore(self):
        h = ore3(n(N_C3 - 1, C3_N) + [(48_000, 47_500, 47_000)])
        self.assertEqual(val(C3, h.iloc[:-1])[0]["stato"], "aperta")
        r, _ = val(C3, h)
        self.assertEqual((r["stato"], r["data_esito"]), ("scaduta", "2026-12-21 23:59"))
        self.assertIn("+1,80%", r["nota_esito"])

    def test_dopo_la_scadenza_e_prima_dell_inizio_non_contano(self):
        h = ore(n(1, 44_000) + n(N_C3, C3_N) + [(50_000, 44_000, 45_000)], inizio=I3 - pd.Timedelta(hours=1))
        self.assertEqual(val(C3, h)[0]["stato"], "scaduta")

    def test_buco_ferma_la_lettura(self):
        h = ore3(n(3, C3_N) + [(47_900, 46_000, 46_500)] + n(N_C3 - 4, C3_N)).drop(I3 + pd.Timedelta(hours=2))
        r, e = val(C3, h)
        self.assertEqual(r["stato"], "aperta")
        self.assertIn("buco", e["dettaglio"])

    def test_esito_finale_non_cambia(self):
        rf = {**C3, "stato": "fallita", "data_esito": "2026-12-14 11:00", "nota_esito": "x"}
        self.assertEqual(val(rf, ore3([(47_900, 44_000, 44_100)]))[0], rf)
        rr = {**C3, "stato": "riuscita", "data_esito": "2026-12-14 11:00", "nota_esito": "x"}
        self.assertEqual(val(rr, ore3([(50_000, 47_000, 49_000)]))[0], rr)


def domeniche(valori: dict, da="2021-01-03", a="2027-08-01", base=100.0) -> pd.Series:
    idx = pd.date_range(da, a, freq="W-SUN")
    s = pd.Series(base, index=idx)
    for k, v in valori.items():
        s[pd.Timestamp(k)] = v
    return s


PICCO = {"2021-03-07": 150.0, "2021-06-06": 70.0}     # massimo del ciclo e minimo, fuori dalle medie dell'incrocio


class TestR3(unittest.TestCase):
    def test_scaduta_senza_incrocio(self):
        w = domeniche(PICCO, a="2027-01-31")
        self.assertEqual(val(R3, None, w.iloc[:-1])[0]["stato"], "aperta")
        r, _ = val(R3, None, w)
        self.assertEqual((r["stato"], r["data_esito"]), ("scaduta", "2027-01-31"))

    def test_riuscita_dopo_26_settimane(self):
        w = domeniche({**PICCO, **{f"{d:%Y-%m-%d}": 85.0 for d in pd.date_range("2026-12-20", "2027-08-01", freq="W-SUN")}})
        fine = pd.Timestamp("2026-12-20") + pd.Timedelta(weeks=26)
        r, e = val(R3, None, w[w.index < fine])
        self.assertEqual(r["stato"], "aperta")
        self.assertIn("incrocio domenica 2026-12-20", e["dettaglio"])
        self.assertIn("25/26", e["dettaglio"])
        r, _ = val(R3, None, w[w.index <= fine])
        self.assertEqual((r["stato"], r["data_esito"]), ("riuscita", f"{fine:%Y-%m-%d}"))
        self.assertIn("minimo di riferimento 70", r["nota_esito"])

    def test_fallita_alla_prima_chiusura_sotto(self):
        valori = {**PICCO, **{f"{d:%Y-%m-%d}": 85.0 for d in pd.date_range("2026-12-20", "2027-08-01", freq="W-SUN")}}
        valori["2027-02-14"] = 69.0
        r, _ = val(R3, None, domeniche(valori))
        self.assertEqual((r["stato"], r["data_esito"]), ("fallita", "2027-02-14"))

    def test_incrocio_dopo_la_scadenza_e_scaduta(self):
        w = domeniche({**PICCO, "2027-02-07": 50.0}, a="2027-02-07")
        self.assertEqual(val(R3, None, w)[0]["stato"], "scaduta")

    def test_settimana_mancante_nessuna_decisione(self):
        w = domeniche(PICCO, a="2027-01-31").drop(pd.Timestamp("2027-01-10"))
        r, e = val(R3, None, w)
        self.assertEqual(r["stato"], "aperta")
        self.assertIn("2027-01-10", e["dettaglio"])

    def test_domenica_chiusa_che_manca_alla_fine(self):
        w = domeniche(PICCO, a="2027-01-24")
        r, e = val(R3, None, w, now=pd.Timestamp("2027-02-02"))
        self.assertEqual(r["stato"], "aperta")
        self.assertIn("2027-01-31", e["dettaglio"])

    def test_chiusure_domenica_dai_giornalieri(self):
        g = pd.DataFrame({"close": range(1, 22)}, index=pd.date_range("2026-11-30", periods=21, freq="D"))
        w = P.chiusure_domenica(g, pd.Timestamp("2026-12-20 12:00"))   # la domenica 20/12 non è chiusa
        self.assertEqual(list(w.index.strftime("%Y-%m-%d")), ["2026-12-06", "2026-12-13"])
        self.assertEqual(list(w), [7, 14])


# Registro com'era al 14/12/2026 (commit 7dfe754b), congelato: il file vero in data/ cambia quando il giro chiude una previsione
# (15/12/2026: C3 «riuscita» dal vivo faceva fallire questi test, come per le opzioni il 12/12)
REG_CONGELATO = Path(__file__).resolve().parent / "dati_previsioni" / "previsioni_esterne_14dic.csv"


class TestIdempotenza(unittest.TestCase):
    def test_esito_registrato_non_cambia(self):
        h = ore(n(3, G1_N) + [(51_800, 50_600, 51_000), (50_400, 49_800, 49_900)])
        r, _ = val(G1, h)
        self.assertEqual(r["stato"], "riuscita")
        r2, e = val(r, ore(n(N_G1, G1_N)))           # dati diversi dopo: nessun cambio
        self.assertEqual(r2, r)
        self.assertFalse(e["cambiato"])
        rf = {**C2, "stato": "fallita", "data_esito": "2026-12-10 01:00", "nota_esito": "x"}
        self.assertEqual(val(rf, ore([(53_000, 50_000, 51_000), (49_000, 40_000, 41_000)]))[0], rf)
        self.assertEqual(val({**R3, "stato": "scaduta"}, None, domeniche(PICCO))[0]["stato"], "scaduta")

    def test_giro_scrive_solo_se_cambia(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        shutil.copy(REG_CONGELATO, tmp / P.FILE)
        prima = (tmp / P.FILE).read_text()
        daily = pd.DataFrame({"close": 100.0}, index=pd.date_range("2021-01-01", "2026-12-08", freq="D"))
        h = ore(n(3, G1_N))
        now = pd.Timestamp("2026-12-09 20:00")
        with mock.patch.object(P, "scrivi", wraps=P.scrivi) as sc:
            esiti = muto(P.giro, {"spot_1h": h.iloc[:1]}, daily, now=now, data_dir=tmp, giro_orario=h)
            self.assertEqual(sc.call_count, 0)
            self.assertEqual((tmp / P.FILE).read_text(), prima)
            self.assertEqual([e["stato"] for e in esiti], ["aperta"] * 4)
            h2 = ore(n(3, G1_N) + [(51_800, 50_600, 51_000), (50_400, 49_800, 49_900)])
            now2 = pd.Timestamp("2026-12-10 00:00")
            esiti = muto(P.giro, {"spot_1h": h2.iloc[:1]}, daily, now=now2, data_dir=tmp, giro_orario=h2)
            self.assertEqual(sc.call_count, 1)
            self.assertEqual(esiti[0]["stato"], "riuscita")
            muto(P.giro, {"spot_1h": h2.iloc[:1]}, daily, now=now2, data_dir=tmp, giro_orario=h2)
            self.assertEqual(sc.call_count, 1)
        righe = P.leggi(tmp / P.FILE)
        self.assertEqual([r["stato"] for r in righe], ["riuscita", "aperta", "aperta", "aperta"])
        self.assertEqual(righe[0]["data_esito"], "2026-12-09 20:00")
        self.assertEqual(list(righe[0]), P.COLONNE)

    def test_registro_iniziale(self):
        righe = P.leggi(REG_CONGELATO)
        self.assertEqual([r["id"] for r in righe], ["G1", "C2", "R3", "C3"])
        c3 = righe[3]
        self.assertEqual((c3["inizio"], c3["scadenza"], c3["stato"]), ("2026-12-14 08:00", "2026-12-21 23:59", "aperta"))
        self.assertTrue(all(r["stato"] in P.STATI for r in righe))


if __name__ == "__main__":
    unittest.main()
