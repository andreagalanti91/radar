"""Diario Telegram in tempo reale (12/12/2026, radar/journal.py «Diario in tempo reale»): un solo lettore di Telegram alla volta,
stato di getUpdates in data/tg_state.json con migrazione da data/state.json, ciclo di liqsnap.yml ogni ~90 s con commit solo se
cambia, nessun messaggio letto due volte, nessun comando perso dopo un push fallito, unione dei due rami in sync_repo.
Tutto senza rete: Telegram finto (con la regola vera dell'offset: getUpdates con offset N conferma e toglie gli aggiornamenti < N)
e repository git locali (remoto «bare» in una cartella temporanea)."""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from radar import cli, journal, liqsnap  # noqa: E402

CHAT = "12345"
WF = ROOT / ".github" / "workflows"


def _upd(uid: int, text: str, chat: str = CHAT) -> dict:
    return {"update_id": uid, "message": {"message_id": 1000 + uid, "date": 1798700000 + uid, "chat": {"id": chat}, "text": text}}


class FintoTelegram:
    """API di Telegram finta: getUpdates con offset N conferma (toglie) gli aggiornamenti con update_id < N, come quella vera."""

    def __init__(self, ups=(), invio_ok=True):
        self.ups, self.invio_ok, self.calls = list(ups), invio_ok, []

    def __call__(self, method, **kw):
        self.calls.append((method, kw))
        if method == "getUpdates":
            off = kw.get("offset") or 0
            if off:
                self.ups = [u for u in self.ups if u["update_id"] >= off]
            return {"ok": True, "result": list(self.ups)}
        return {"ok": bool(self.invio_ok), "description": "" if self.invio_ok else "rete"}

    def letture(self):
        return [kw for m, kw in self.calls if m == "getUpdates"]

    def risposte(self):
        return [kw for m, kw in self.calls if m == "sendMessage"]


class _Base(unittest.TestCase):
    """Diario, stato e stato di getUpdates in una cartella temporanea (data/), token e chat finti."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.usa(self.tmp)
        env = mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "finto", "TELEGRAM_CHAT_ID": CHAT})
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("GITHUB_REF_NAME", None)

    def usa(self, root: Path):
        d = root / "data"
        (d / "liqsnap").mkdir(parents=True, exist_ok=True)
        for nome, val in (("JOURNAL_FILE", d / "journal.json"), ("STATE_FILE", d / "state.json"),
                          ("TG_STATE_FILE", d / "tg_state.json"), ("CHAIN_DIR", d / "liqsnap")):
            p = mock.patch.object(journal, nome, val)
            p.start()
            self.addCleanup(p.stop)
        self.d = d

    def catena(self, viva=True, d=None):
        t = int(time.time()) - (0 if viva else 3 * 3600)
        ((d or self.d) / "liqsnap" / "hl_state.json").write_text(json.dumps({"chain_at": t}))

    def poll(self, tg, **kw):
        with mock.patch.object(journal, "_api", side_effect=tg), mock.patch("builtins.print"):
            return journal.poll(**kw)

    def j(self, d=None):
        return json.loads(((d or self.d) / "journal.json").read_text())

    def tg(self, d=None):
        return json.loads(((d or self.d) / "tg_state.json").read_text())


# ---------------------------------------------------------------- migrazione dello stato

class TestMigrazione(_Base):
    def test_prima_volta_dalle_chiavi_di_state_json(self):
        pend = [{"text": "risposta", "to": 7, "since": "2099-01-01T00:00:00", "tries": 1}]
        (self.d / "state.json").write_text(json.dumps({"tg_offset": 50, "tg_pending": pend, "weekly": {"status": "nessuno"}}))
        prima = (self.d / "state.json").read_bytes()
        self.assertEqual(journal.load_tg_state(), {"tg_offset": 50, "tg_pending": pend})
        self.assertFalse((self.d / "tg_state.json").exists())          # leggere non scrive nulla
        tg = FintoTelegram()
        self.poll(tg)
        self.assertEqual(tg.letture()[0]["offset"], 50)                 # l'offset vecchio vale
        self.assertEqual(self.tg()["tg_offset"], 50)                    # migrato nel file proprio
        self.assertEqual(self.tg()["tg_pending"], [])                   # la risposta in sospeso è partita
        self.assertEqual((self.d / "state.json").read_bytes(), prima)   # state.json mai scritto

    def test_dopo_la_migrazione_state_json_non_conta_piu(self):
        (self.d / "state.json").write_text(json.dumps({"tg_offset": 999}))
        (self.d / "tg_state.json").write_text(json.dumps({"tg_offset": 60, "tg_pending": []}))
        tg = FintoTelegram()
        self.poll(tg)
        self.assertEqual(tg.letture()[0]["offset"], 60)

    def test_file_illeggibile_riparte_da_state_json(self):
        (self.d / "state.json").write_text(json.dumps({"tg_offset": 40}))
        (self.d / "tg_state.json").write_text("{rotto")
        with mock.patch("builtins.print"):
            self.assertEqual(journal.load_tg_state()["tg_offset"], 40)

    def test_il_giro_completo_non_scrive_piu_le_chiavi(self):
        f = self.d / "state.json"
        st = {"tg_offset": 50, "tg_pending": [], "last_run": "x"}
        with mock.patch.object(cli, "STATE_FILE", f):
            cli._save_state(dict(st))                                     # tg_state.json assente: le chiavi restano (migrazione)
            self.assertEqual(json.loads(f.read_text())["tg_offset"], 50)
            (self.d / "tg_state.json").write_text(json.dumps({"tg_offset": 50, "tg_pending": []}))
            cli._save_state(dict(st))                                     # migrato: le chiavi spariscono da state.json
        self.assertEqual(json.loads(f.read_text()), {"last_run": "x"})


# ---------------------------------------------------------------- un solo lettore

class TestUnSoloLettore(_Base):
    def test_catena_viva_il_giro_completo_non_legge(self):
        self.catena(True)
        self.assertTrue(journal.catena_viva())
        with mock.patch.object(journal, "poll") as poll, mock.patch("builtins.print"):
            self.assertIsNone(cli.diario_giro())
        poll.assert_not_called()

    def test_catena_ferma_legge_il_giro_completo(self):
        self.catena(False)
        self.assertFalse(journal.catena_viva())
        with mock.patch.object(journal, "poll", return_value=2) as poll:
            self.assertEqual(cli.diario_giro(), 2)
        poll.assert_called_once_with()

    def test_stato_della_catena_non_noto_nessuno_legge(self):
        with mock.patch.object(journal, "catena_viva", return_value=None), mock.patch.object(journal, "poll") as poll, \
                mock.patch("builtins.print"):
            self.assertIsNone(cli.diario_giro())
        poll.assert_not_called()
        with mock.patch.object(liqsnap, "chain_alive", side_effect=OSError("x")), mock.patch("builtins.print"):
            self.assertIsNone(journal.catena_viva())

    def test_daily_passa_da_diario_giro(self):
        src = (ROOT / "radar" / "cli.py").read_text()
        corpo = src[src.index("def daily() -> None:"):]
        corpo = corpo[:corpo.index("\ndef ", 10)]
        self.assertIn("n = diario_giro()", corpo)
        self.assertNotIn("journal.poll()", corpo)

    def test_il_ciclo_non_legge_se_la_catena_e_ferma(self):
        g = _Git(self)
        a = g.clone("a")
        self.usa(a)
        self.catena(False)
        tg = FintoTelegram([_upd(1, "/registro")])
        with mock.patch.object(journal, "_api", side_effect=tg), mock.patch("builtins.print"):
            self.assertEqual(journal.ciclo(str(a), "main"), journal.NON_LETTORE)
        self.assertEqual(tg.calls, [])


# ---------------------------------------------------------------- nessun messaggio letto due volte

class TestNessunaDoppiaLettura(_Base):
    def test_due_poll_consecutivi(self):
        tg = FintoTelegram([_upd(1, "/entrato 67000 0,01 btc long"), _upd(2, "/registro")])
        self.assertEqual(self.poll(tg), 2)
        self.assertEqual(self.poll(tg), 0)
        self.assertEqual(len(self.j()["trades"]), 1)
        self.assertEqual(len(tg.risposte()), 2)
        self.assertEqual([x["offset"] for x in tg.letture()], [0, 3])
        self.assertEqual(self.j()["tg_last_update"], 2)

    def test_offset_perso_il_diario_non_registra_due_volte(self):
        """tg_state.json perso o vecchio (push fallito, cache): Telegram ripropone l'aggiornamento non confermato."""
        tg = FintoTelegram([_upd(5, "/entrato 67000 0,01 btc long")])
        self.poll(tg)
        (self.d / "tg_state.json").unlink()
        tg.ups = [_upd(5, "/entrato 67000 0,01 btc long")]            # di nuovo lo stesso, come se non fosse confermato
        self.assertEqual(self.poll(tg), 0)
        self.assertEqual(tg.letture()[-1]["offset"], 6)                # l'offset riparte dal diario
        self.assertEqual(len(self.j()["trades"]), 1)
        tg2 = FintoTelegram([_upd(5, "/entrato 67000 0,01 btc long")])
        with mock.patch.object(journal, "load_tg_state", return_value={"tg_offset": 0, "tg_pending": []}):
            self.poll(tg2)                                             # anche se Telegram lo rimanda comunque
        self.assertEqual(len(self.j()["trades"]), 1)
        self.assertEqual(tg2.risposte(), [])

    def test_nessun_file_scritto_senza_messaggi(self):
        (self.d / "tg_state.json").write_text(json.dumps({"tg_offset": 3, "tg_pending": []}))
        prima = (self.d / "tg_state.json").read_bytes()
        with mock.patch.object(journal, "write_atomic") as w:
            self.poll(FintoTelegram())
        w.assert_not_called()
        self.assertEqual((self.d / "tg_state.json").read_bytes(), prima)
        self.assertFalse((self.d / "journal.json").exists())

    def test_risposta_in_sospeso_nel_ciclo_ogni_dieci_minuti(self):
        now = journal.pd.Timestamp.now("UTC").tz_localize(None).isoformat(timespec="seconds")
        (self.d / "tg_state.json").write_text(json.dumps({"tg_offset": 3, "tg_pending": [
            {"text": "r", "to": 1, "since": now, "tries": 1}]}))
        tg = FintoTelegram(invio_ok=False)
        self.poll(tg, pending_gap_s=journal.PENDING_GAP_S)
        self.assertEqual(tg.risposte(), [])                            # appena fallita: non si ritenta ogni 90 s
        self.poll(tg)                                                  # giro completo (gap 0): si ritenta come prima
        self.assertEqual(len(tg.risposte()), 1)


# ---------------------------------------------------------------- git: commit solo se cambia, push fallito, unione dei rami

class _Git:
    def __init__(self, tc: unittest.TestCase):
        if not shutil.which("git"):
            tc.skipTest("git assente")
        self.t = Path(tempfile.mkdtemp())
        tc.addCleanup(shutil.rmtree, self.t, True)
        self.remote = self.t / "remote.git"
        self.git(self.t, "init", "-q", "--bare", "-b", "main", str(self.remote))
        a = self.clone("seme")
        self.git(a, "checkout", "-q", "-b", "main")
        (a / "data" / "liqsnap").mkdir(parents=True)
        (a / "data" / "state.json").write_text(json.dumps({"weekly": {"status": "nessuno"}}))
        (a / "data" / "journal.json").write_text(json.dumps({"exchange": "bybit/okx", "trades": [], "ref": {}}, indent=1))
        (a / "data" / "tg_state.json").write_text(json.dumps({"tg_offset": 0, "tg_pending": []}, indent=2))
        (a / "data" / "liqsnap" / "hl_state.json").write_text(json.dumps({"chain_at": int(time.time())}))
        self.git(a, "add", "-A")
        self.git(a, "commit", "-q", "-m", "base")
        self.git(a, "push", "-q", "-u", "origin", "main")

    @staticmethod
    def git(cwd, *a) -> str:
        return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    def clone(self, name) -> Path:
        dst = self.t / name
        self.git(self.t, "clone", "-q", str(self.remote), name)
        for k, v in (("user.name", "t"), ("user.email", "t@example.invalid"), ("commit.gpgsign", "false")):
            self.git(dst, "config", k, v)
        return dst

    def log(self, repo, rev="HEAD") -> list[str]:
        return self.git(repo, "log", "--format=%s", rev).splitlines()

    def remoto(self, path) -> dict:
        return json.loads(self.git(self.t, "--git-dir", str(self.remote), "show", f"main:{path}"))


class TestCiclo(_Base):
    def setUp(self):
        super().setUp()
        self.g = _Git(self)
        self.a = self.g.clone("a")
        self.usa(self.a)

    def ciclo(self, tg, repo=None):
        with mock.patch.object(journal, "_api", side_effect=tg), mock.patch("builtins.print"):
            return journal.ciclo(str(repo or self.a), "main")

    def test_commit_solo_se_cambia(self):
        tg = FintoTelegram()
        for _ in range(3):
            self.assertEqual(self.ciclo(tg), journal.OK)
        self.assertEqual(self.g.log(self.a), ["base"])                 # nessun messaggio: nessun commit
        self.assertEqual(len(tg.letture()), 3)
        self.assertEqual(tg.letture()[0]["timeout"], 2)                # attesa breve a vuoto
        tg.ups = [_upd(1, "/entrato 67000 0,01 btc long")]
        self.assertEqual(self.ciclo(tg), journal.OK)
        self.assertEqual(self.g.log(self.a)[0][:12], "data: diario")
        files = self.g.git(self.a, "show", "--name-only", "--format=", "HEAD").split()
        self.assertEqual(sorted(files), ["data/journal.json", "data/tg_state.json"])   # solo i due file del diario
        self.assertEqual(len(self.g.remoto("data/journal.json")["trades"]), 1)          # già sul ramo remoto
        self.assertEqual(self.g.remoto("data/tg_state.json")["tg_offset"], 2)
        self.assertEqual(self.ciclo(tg), journal.OK)
        self.assertEqual(len(self.g.log(self.a)), 2)                   # nessun altro commit

    def test_nessuna_scrittura_di_state_json(self):
        prima = (self.d / "state.json").read_bytes()
        scritti = []
        vera = journal.write_atomic

        def spia(path, text):
            scritti.append(Path(path).name)
            vera(path, text)
        with mock.patch.object(journal, "write_atomic", side_effect=spia):
            self.ciclo(FintoTelegram([_upd(1, "/entrato 67000 0,01 btc long"), _upd(2, "/nonentro btc")]))
        self.assertNotIn("state.json", scritti)
        self.assertEqual(set(scritti), {"journal.json", "tg_state.json"})
        self.assertEqual((self.d / "state.json").read_bytes(), prima)
        self.assertEqual(self.g.git(self.a, "status", "--porcelain"), "")

    def test_persistenza_dopo_push_fallito(self):
        self.g.git(self.a, "remote", "set-url", "origin", str(self.g.t / "non-esiste.git"))
        tg = FintoTelegram([_upd(1, "/entrato 67000 0,01 btc long")])
        self.assertEqual(self.ciclo(tg), journal.BLOCCATO)   # comando registrato, push fallito
        self.assertEqual(self.g.log(self.a)[0][:12], "data: diario")  # salvato in un commit locale
        self.assertEqual(journal.non_spinti(str(self.a), "main"), 1)
        tg.ups.append(_upd(2, "/entrato 2100 1 eth long"))
        n_letture = len(tg.letture())
        for _ in range(2):                                             # push ancora fallito: nessun comando nuovo letto
            self.assertEqual(self.ciclo(tg), journal.BLOCCATO)
        self.assertEqual(len(tg.letture()), n_letture)
        self.assertEqual([u["update_id"] for u in tg.ups], [1, 2])    # il messaggio letto resta non confermato su Telegram
        self.assertEqual(len(self.j()["trades"]), 1)
        self.g.git(self.a, "remote", "set-url", "origin", str(self.g.remote))
        self.assertEqual(self.ciclo(tg), journal.OK)                            # prima il diario indietro, poi il comando nuovo
        self.assertEqual(journal.non_spinti(str(self.a), "main"), 0)
        self.assertEqual(len(self.g.remoto("data/journal.json")["trades"]), 2)
        self.assertEqual(len(tg.risposte()), 2)

    def test_job_finito_con_push_fallito_nessun_comando_perso(self):
        """Il runner sparisce con il commit del diario mai spinto: il lettore dopo riparte dal ramo remoto e rilegge da Telegram
        il messaggio non confermato. Il comando è registrato una volta sola."""
        self.g.git(self.a, "remote", "set-url", "origin", str(self.g.t / "non-esiste.git"))
        tg = FintoTelegram([_upd(1, "/entrato 67000 0,01 btc long")])
        self.ciclo(tg)
        b = self.g.clone("b")                                          # nuovo giro della catena
        self.usa(b)
        self.assertEqual(self.ciclo(tg, b), journal.OK)
        self.assertEqual(len(self.g.remoto("data/journal.json")["trades"]), 1)
        self.assertEqual(self.g.remoto("data/journal.json")["tg_last_update"], 1)

    def test_diario_fuori_da_un_commit_salvato_prima_del_sync(self):
        (self.d / "journal.json").write_text(json.dumps({"exchange": "okx", "trades": [], "ref": {}}))   # passaggio interrotto
        with mock.patch("builtins.print"):
            self.assertTrue(journal.diario_commit(str(self.a)))
            self.assertFalse(journal.diario_commit(str(self.a)))
        self.assertEqual(self.g.git(self.a, "status", "--porcelain"), "")

    def test_unione_col_giro_completo(self):
        """Il giro completo (b) parte prima del comando, ricalcola il collegamento al modello (ref) e spinge dopo il ciclo (a):
        con la vecchia regola teneva la sua versione intera e il comando spariva."""
        b = self.g.clone("b")
        tg = FintoTelegram([_upd(1, "/entrato 67000 0,01 btc long")])
        self.assertEqual(self.ciclo(tg), journal.OK)                            # a: comando registrato e spinto
        jb = json.loads((b / "data/journal.json").read_text())
        jb["ref"] = {"w2": {"signal_date": "2026-12-06", "side": "long", "entry": 66000.0}}
        (b / "data/journal.json").write_text(json.dumps(jb, indent=1))
        (b / "data/state.json").write_text(json.dumps({"last_run": "b"}))
        self.g.git(b, "commit", "-q", "-am", "data: aggiornamento")
        with mock.patch("builtins.print"):
            self.assertEqual(liqsnap.sync_repo(b), "merged")
        self.g.git(b, "push", "-q")
        j = self.g.remoto("data/journal.json")
        self.assertEqual(len(j["trades"]), 1)                          # il comando resta
        self.assertEqual(j["ref"]["w2"]["entry"], 66000.0)             # e il collegamento del giro completo pure
        self.assertEqual(self.g.remoto("data/tg_state.json")["tg_offset"], 2)
        tg = FintoTelegram()
        self.assertEqual(self.ciclo(tg), journal.OK)                   # a vuoto: nessun allineamento, nessun commit
        self.assertNotIn("w2", self.j()["ref"])
        tg.ups = [_upd(2, "/registro")]
        self.assertEqual(self.ciclo(tg), journal.OK)                   # con un comando: allineamento PRIMA di eseguirlo
        self.assertEqual(self.j()["ref"]["w2"]["entry"], 66000.0)
        self.assertEqual(len(self.j()["trades"]), 1)
        self.assertEqual(json.loads((self.a / "data/state.json").read_text()), {"last_run": "b"})


class TestRevisione(TestCiclo):
    """Correzioni della revisione indipendente (12/12/2026)."""

    # 1. lettore bloccato in silenzio
    def test_ora_dell_ultimo_passaggio_riuscito_con_orologio_finto(self):
        ok = self.g.t / "diario_ok"
        orologio = [1_800_000_000.0]
        (self.d / "liqsnap" / "hl_state.json").write_text(json.dumps({"chain_at": 1_800_000_000}))   # catena viva per l'orologio finto
        with mock.patch.object(journal.time, "time", side_effect=lambda: orologio[0]):
            tg = FintoTelegram()
            self.assertEqual(self.ciclo_ok(tg, ok), journal.OK)
            self.assertEqual(ok.read_text(), "1800000000")
            self.g.git(self.a, "remote", "set-url", "origin", str(self.g.t / "non-esiste.git"))
            tg.ups = [_upd(1, "/entrato 67000 0,01 btc long")]
            for minuti in (2, 30, 61):                                 # push fallito: bloccato, l'ora non avanza
                orologio[0] = 1_800_000_000 + minuti * 60
                self.assertEqual(self.ciclo_ok(tg, ok), journal.BLOCCATO)
            self.assertEqual(ok.read_text(), "1800000000")
            with mock.patch("builtins.print"):
                self.assertFalse(journal.controllo(ok, now=orologio[0]))          # 61 minuti con la catena viva: allarme
                self.assertTrue(journal.controllo(ok, now=1_800_000_000 + 59 * 60))
            self.g.git(self.a, "remote", "set-url", "origin", str(self.g.remote))
            orologio[0] = 1_800_000_000 + 62 * 60
            self.assertEqual(self.ciclo_ok(tg, ok), journal.OK)        # si sblocca: l'ora riparte
            self.assertEqual(ok.read_text(), str(1_800_000_000 + 62 * 60))

    def ciclo_ok(self, tg, ok):
        with mock.patch.object(journal, "_api", side_effect=tg), mock.patch("builtins.print"):
            return journal.ciclo(str(self.a), "main", ok_file=ok)

    def test_getupdates_non_riuscito_e_bloccato(self):
        ok = self.g.t / "diario_ok"
        rotto = mock.Mock(return_value={"ok": False, "description": "Conflict"})
        with mock.patch.object(journal, "_api", rotto), mock.patch("builtins.print"):
            self.assertEqual(journal.ciclo(str(self.a), "main", ok_file=ok), journal.BLOCCATO)
        self.assertFalse(ok.exists())

    def test_controllo_senza_allarmi_falsi(self):
        ok = self.g.t / "diario_ok"
        ok.write_text("1000")
        with mock.patch("builtins.print"):
            self.assertFalse(journal.controllo(ok, now=1000 + 3601))
            self.catena(False)                                         # catena ferma: legge il giro completo, nessun allarme
            self.assertTrue(journal.controllo(ok, now=1000 + 99999))
            self.catena(True)
            with mock.patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": ""}):
                self.assertTrue(journal.controllo(ok, now=1000 + 99999))   # segreti assenti
            self.assertTrue(journal.controllo(self.g.t / "manca", now=1000 + 99999))
        self.catena(False)
        with mock.patch.object(journal, "_api") as api, mock.patch("builtins.print"):
            self.assertEqual(journal.ciclo(str(self.a), "main", ok_file=ok), journal.NON_LETTORE)
        api.assert_not_called()
        self.assertGreater(int(ok.read_text()), 1000)                  # non lettore non vuol dire bloccato

    # 3. stato fresco prima dei comandi
    def test_sync_prima_dei_comandi(self):
        b = self.g.clone("b")                                          # il giro completo annuncia il segnale W3.2 BTC
        (b / "data/state.json").write_text(json.dumps({"weekly": {"status": "segnale", "side": "short",
                                                                  "signal_date": "2026-12-13"}}))
        self.g.git(b, "commit", "-q", "-am", "data: aggiornamento")
        self.g.git(b, "push", "-q")
        with mock.patch.object(journal, "_allinea", wraps=journal._allinea) as al:
            self.assertEqual(self.ciclo(FintoTelegram()), journal.OK)
            al.assert_not_called()                                     # a vuoto nessun allineamento
            self.assertEqual(self.ciclo(FintoTelegram([_upd(1, "/entrato 67000 0,01")])), journal.OK)
            al.assert_called_once()
        t = self.j()["trades"][0]
        self.assertEqual((t["side"], t["signal_date"]), ("short", "2026-12-13"))   # lato e segnale dallo stato fresco

    def test_sync_fallito_si_procede_senza_perdere_nulla(self):
        tg = FintoTelegram([_upd(1, "/entrato 67000 0,01 btc long")])
        with mock.patch.object(liqsnap, "sync_repo", side_effect=RuntimeError("rete")):
            self.assertEqual(self.ciclo(tg), journal.BLOCCATO)        # registrato con lo stato locale, push al passaggio dopo
        self.assertEqual(len(self.j()["trades"]), 1)
        self.assertEqual(journal.non_spinti(str(self.a), "main"), 1)
        self.assertEqual(self.ciclo(tg), journal.OK)
        self.assertEqual(len(self.g.remoto("data/journal.json")["trades"]), 1)
        self.assertEqual(len(tg.risposte()), 1)

    # 6. corsa fra giro completo e ciclo su tg_state.json
    def test_corsa_su_tg_state(self):
        b = self.g.clone("b")                                          # giro completo partito con l'offset 0
        self.assertEqual(self.ciclo(FintoTelegram([_upd(6, "testo libero")])), journal.OK)   # a: offset 7, spinto
        (b / "data/tg_state.json").write_text(json.dumps({"tg_offset": 3, "tg_pending": []}, indent=2))   # b: offset 3
        self.g.git(b, "commit", "-q", "-am", "data: aggiornamento")
        with mock.patch("builtins.print"):
            self.assertEqual(liqsnap.sync_repo(b), "merged")
        self.g.git(b, "push", "-q")
        self.assertEqual(self.g.remoto("data/tg_state.json")["tg_offset"], 7)   # mai più basso
        (b / "data/tg_state.json").write_text(json.dumps({"tg_offset": 9, "tg_pending": []}, indent=2))   # ora b più avanti
        self.g.git(b, "commit", "-q", "-am", "data: aggiornamento")
        self.g.git(b, "push", "-q")
        (self.d / "tg_state.json").write_text(json.dumps({"tg_offset": 8, "tg_pending": []}, indent=2))
        self.g.git(self.a, "commit", "-q", "-am", "data: diario")
        with mock.patch("builtins.print"):
            self.assertEqual(liqsnap.sync_repo(self.a), "merged")
        self.assertEqual(self.tg()["tg_offset"], 9)

    # 4. testo di aiuto
    def test_testo_di_aiuto(self):
        self.assertIn("circa ogni 2 minuti (fino a ~10 a cavallo dei giri orari); se la catena è ferma, entro un'ora", journal.HELP)


class TestUnione(unittest.TestCase):
    T1 = {"id": "2026-12-08-1", "strategy": "w2", "asset": "BTC", "side": "long", "exchange": "bybit",
          "entries": [{"price": 67000.0, "qty": 0.1, "time": "2026-12-08 08:00:00"}], "exits": [], "exit": None, "signal": {}}

    def test_comandi_e_collegamento(self):
        base = {"exchange": "bybit", "trades": [self.T1], "ref": {}, "tg_last_update": 4}
        lnk = json.loads(json.dumps(base))
        lnk["trades"][0]["signal"] = {"entry": 66900.0}
        lnk["ref"] = {"w2": {"entry": 66900.0}}
        cmd = json.loads(json.dumps(base))
        cmd["trades"].append(dict(self.T1, id="2026-12-12-1"))
        cmd["tg_last_update"] = 7
        for mine, theirs in ((cmd, lnk), (lnk, cmd)):
            out, note = journal.merge_journal(base, mine, theirs)
            self.assertEqual(out["tg_last_update"], 7, note)
            self.assertEqual(len(out["trades"]), 2)
            self.assertEqual(out["trades"][0]["signal"], {"entry": 66900.0})   # operazione non toccata: versione collegata
            self.assertEqual(out["ref"], {"w2": {"entry": 66900.0}})
        cmd2 = json.loads(json.dumps(base))
        cmd2["trades"][0]["exits"] = [{"price": 70000.0}]
        cmd2["tg_last_update"] = 5
        out, _ = journal.merge_journal(base, lnk, cmd2)
        self.assertEqual(out["trades"][0]["exits"], [{"price": 70000.0}])      # cambiata da un comando: vince il comando

    def test_due_lettori_versione_con_l_ultimo_comando(self):
        base = {"trades": [], "tg_last_update": 1}
        m, t = dict(base, tg_last_update=3), dict(base, tg_last_update=5)
        out, note = journal.merge_journal(base, m, t)
        self.assertIs(out, t)
        self.assertIn("ATTENZIONE", note)

    def test_tg_state_offset_piu_alto(self):
        b = json.dumps({"tg_offset": 1}).encode()
        m, t = json.dumps({"tg_offset": 9, "tg_pending": []}).encode(), json.dumps({"tg_offset": 4, "tg_pending": []}).encode()
        self.assertEqual(liqsnap.merge_file("data/tg_state.json", b, m, t)[0], m)
        self.assertEqual(liqsnap.merge_file("data/tg_state.json", b, t, m)[0], m)
        self.assertEqual(liqsnap.merge_file("data/tg_state.json", None, t, m)[0], m)   # creato da entrambi (migrazione)

    def test_json_rotto_regola_generale(self):
        with mock.patch("builtins.print"):
            out, note = liqsnap.merge_file("data/journal.json", b"{}", b"{rotto", b'{"a": 1}')
        self.assertEqual(out, b"{rotto")
        self.assertIn("ATTENZIONE", note)


# ---------------------------------------------------------------- workflow

def _passo(nome_file: str, nome: str) -> dict:
    import yaml
    job = next(iter(yaml.safe_load((WF / nome_file).read_text())["jobs"].values()))
    return next(s for s in job["steps"] if s.get("name") == nome)


class TestWorkflowCiclo(unittest.TestCase):
    PASSO = "Una fotografia all'ora per ~5 ore (e avvio orario di daily.yml)"

    def setUp(self):
        try:
            self.passo = _passo("liqsnap.yml", self.PASSO)
        except ImportError:
            self.skipTest("yaml assente")
        self.run_ = self.passo["run"]

    def test_segreti_e_comandi(self):
        env = self.passo["env"]
        self.assertEqual(env["TELEGRAM_BOT_TOKEN"], "${{ secrets.TELEGRAM_BOT_TOKEN }}")
        self.assertEqual(env["TELEGRAM_CHAT_ID"], "${{ secrets.TELEGRAM_CHAT_ID }}")
        self.assertNotRegex((WF / "liqsnap.yml").read_text(), r"\d{8,10}:[A-Za-z0-9_-]{30,}")   # nessun token in chiaro
        self.assertIn("python -m radar.journal poll", self.run_)
        r = self.run_
        # :02 e :20 come prima, ora con le attese del diario
        self.assertIn("disp=$(( (now / 3600 + 1) * 3600 + 2 * 60 ))", r)
        self.assertIn("next=$(( now / 3600 * 3600 + 20 * 60 ))", r)
        self.assertLess(r.index('attendi "$disp"'), r.index("gh workflow run daily.yml"))
        self.assertLess(r.index("gh workflow run daily.yml"), r.index('attendi "$next"'))
        # il diario in un commit prima del sync che apre ogni ora (sync_repo può fare reset --hard)
        loop = r[r.index("while :; do"):]
        self.assertLess(loop.index("python -m radar.journal commit"), loop.index("python -m radar.liqsnap sync"))

    def _attendi(self) -> str:
        m = re.search(r"\n(\s*attendi\(\) \{\n.*?\n\s*\})\n", self.run_, re.S)
        self.assertIsNotNone(m)
        return m.group(1)

    def test_budget_del_passaggio_sotto_il_margine(self):
        f = self._attendi()
        marg = int(re.search(r"-gt (\d+) \]", f).group(1))
        k, lim = map(int, re.search(r"timeout -k (\d+) (\d+) python -m radar.journal poll", f).groups())
        self.assertGreaterEqual(marg, lim + k)                         # un passaggio bloccato non arriva oltre l'evento
        self.assertLessEqual(int(re.search(r"t0 \+ (\d+) -", f).group(1)), 120)   # uno ogni 60–120 s

    def simula(self, resto: int, durata: int) -> tuple[int, list[int]]:
        """Esegue attendi() con un orologio finto: ogni passaggio del diario dura `durata` s. Ritorna (ritardo sull'evento, inizi)."""
        with tempfile.TemporaryDirectory() as t:
            clock, log = Path(t) / "clock", Path(t) / "log"
            t0 = 1_800_000_000
            clock.write_text(str(t0))
            script = ('date() { cat "$CLOCK"; }\n'
                      'sleep() { echo $(( $(cat "$CLOCK") + $1 )) > "$CLOCK"; }\n'
                      'timeout() { echo "$(cat "$CLOCK")" >> "$LOG"; echo $(( $(cat "$CLOCK") + DUR )) > "$CLOCK"; }\n'
                      + self._attendi() + '\nattendi "$TARGET"\n')
            subprocess.run(["bash", "-e", "-c", script], check=True, env=dict(
                os.environ, CLOCK=str(clock), LOG=str(log), DUR=str(durata), TARGET=str(t0 + resto)))
            inizi = [int(x) - t0 for x in log.read_text().split()] if log.exists() else []
            return int(clock.read_text()) - (t0 + resto), inizi

    def test_02_e_20_non_slittano(self):
        for resto in (18 * 60, 58 * 60, 200, 161, 100, 0):
            for durata in (2, 60, 160):
                ritardo, inizi = self.simula(resto, durata)
                self.assertEqual(ritardo, 0 if resto >= 0 else ritardo, (resto, durata))
                self.assertTrue(all(resto - s > 160 for s in inizi), (resto, durata, inizi))
        _, inizi = self.simula(18 * 60, 2)                             # fra :02 e :20: un passaggio ogni 90 s
        self.assertEqual([b - a for a, b in zip(inizi, inizi[1:])], [90] * (len(inizi) - 1))
        self.assertGreaterEqual(len(inizi), 10)

    def test_lettore_bloccato_fa_fallire_il_passo(self):
        m = re.search(r"\n(\s*if ! python -m radar\.journal controllo; then\n.*?\n\s*fi)\n", self.run_, re.S)
        self.assertIsNotNone(m)
        blocco = m.group(1)
        self.assertIn("exit 1", blocco)
        self.assertLess(self.run_.index("timeout 600 python -m radar.liqsnap"), self.run_.index(blocco))   # dopo la fotografia
        self.assertIn('export RADAR_DIARIO_OK=', self.run_)
        for esito, atteso in ((0, 0), (1, 1)):
            finto = f'python() {{ return {esito}; }}\nspingi_finale() {{ echo flush; }}\n' + blocco + "\necho continua\n"
            r = subprocess.run(["bash", "-e", "-c", finto], capture_output=True, text=True)
            self.assertEqual(r.returncode, atteso)
            self.assertEqual("flush" in r.stdout, esito == 1)               # prima di uscire si prova a spingere il diario

    def test_daily_non_ripristina_un_diario_piu_vecchio(self):
        try:
            run = _passo("daily.yml", "Scelta dello stato più recente")["run"]
        except ImportError:
            self.skipTest("yaml assente")
        for cache_id, repo_id, atteso in ((3, 5, "repo"), (5, 3, "cache"), (5, 5, "cache")):
            with tempfile.TemporaryDirectory() as t:
                t = Path(t)
                (t / "data").mkdir()
                (t / ".state-cache").mkdir()
                (t / "data/state.json").write_text(json.dumps({"last_run": "2026-12-12T08:00"}))
                (t / ".state-cache/state.json").write_text(json.dumps({"last_run": "2026-12-12T09:00"}))
                (t / "data/journal.json").write_text(json.dumps({"trades": [], "tg_last_update": repo_id, "v": "repo"}))
                (t / ".state-cache/journal.json").write_text(json.dumps({"trades": [], "tg_last_update": cache_id, "v": "cache"}))
                (t / "data/tg_state.json").write_text(json.dumps({"tg_offset": repo_id + 1, "v": "repo"}))
                (t / ".state-cache/tg_state.json").write_text(json.dumps({"tg_offset": cache_id + 1, "v": "cache"}))
                subprocess.run(["bash", "-e", "-c", run], cwd=t, check=True, capture_output=True)
                self.assertEqual(json.loads((t / "data/journal.json").read_text())["v"], atteso, (cache_id, repo_id))
                self.assertEqual(json.loads((t / "data/tg_state.json").read_text())["v"], atteso, (cache_id, repo_id))
                self.assertEqual(json.loads((t / "data/state.json").read_text())["last_run"], "2026-12-12T09:00")

    def test_daily_mette_in_cache_anche_tg_state(self):
        try:
            run = _passo("daily.yml", "Stato in cache (push fallito)")["run"]
        except ImportError:
            self.skipTest("yaml assente")
        for con_tg in (True, False):
            with tempfile.TemporaryDirectory() as t:
                t = Path(t)
                (t / "data").mkdir()
                for f in ("state.json", "journal.json") + (("tg_state.json",) if con_tg else ()):
                    (t / "data" / f).write_text("{}")
                subprocess.run(["bash", "-e", "-c", run], cwd=t, check=True, capture_output=True)
                self.assertEqual(sorted(x.name for x in (t / ".state-cache").iterdir()),
                                 sorted(["state.json", "journal.json"] + (["tg_state.json"] if con_tg else [])))


if __name__ == "__main__":
    unittest.main()
