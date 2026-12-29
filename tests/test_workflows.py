"""Workflow: controllo "ultimo giro" e scelta dello stato di daily.yml (si eseguono gli script veri, senza rete), catena di
liqsnap.yml, niente -X theirs, requirements fissati, YAML valido."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

WF = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "daily.yml"


def step_script(name: str) -> str:
    """Script Python (heredoc PY) del passo `name` di daily.yml."""
    txt = WF.read_text()
    m = re.search(r"- name: " + re.escape(name) + r"\n.*?python3 - <<'PY'\n(.*?)\n\s*PY\n", txt, re.S)
    lines = m.group(1).splitlines()
    ind = min(len(x) - len(x.lstrip()) for x in lines if x.strip())
    return "\n".join(x[ind:] for x in lines)


def gate_script() -> str:
    return step_script("Controllo ultimo giro")


class TestGate(unittest.TestCase):
    def run_gate(self, last_run, event="schedule", gate=None):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "data").mkdir()
            if last_run is not None:
                (Path(d) / "data" / "state.json").write_text(json.dumps({"date": "x", "last_run": last_run}))
            out = Path(d) / "out.txt"
            env = dict(os.environ, EVENT=event, GITHUB_OUTPUT=str(out))
            env.pop("GATE", None)
            if gate is not None:
                env["GATE"] = gate
            subprocess.run([sys.executable, "-I", "-c", gate_script()], cwd=d, env=env, check=True, capture_output=True)
            return out.read_text().strip()

    def test_gate(self):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        recent, old = (now - timedelta(minutes=10)).isoformat(timespec="seconds"), (now - timedelta(minutes=40)).isoformat(timespec="seconds")
        self.assertEqual(self.run_gate(recent), "skip=true")
        self.assertEqual(self.run_gate(old), "skip=false")
        self.assertEqual(self.run_gate(None), "skip=false")             # stato senza last_run: si procede
        self.assertEqual(self.run_gate("non una data"), "skip=false")
        self.assertEqual(self.run_gate(recent, event="workflow_dispatch"), "skip=false")             # manuale: mai saltato
        self.assertEqual(self.run_gate(recent, event="workflow_dispatch", gate="false"), "skip=false")
        self.assertEqual(self.run_gate(recent, event="workflow_dispatch", gate="true"), "skip=true")  # catena liqsnap.yml
        self.assertEqual(self.run_gate(old, event="workflow_dispatch", gate="true"), "skip=false")

    def test_cron_sfalsati(self):
        s = WF.read_text()
        for c in ('"7 * * * *"', '"37 * * * *"'):
            self.assertIn(c, s)
        self.assertNotIn('"30 0 * * *"', s)                       # il riepilogo non dipende più da un cron (M4)
        self.assertIn("RADAR_DAILY_BRIEF: ${{ vars.RADAR_DAILY_BRIEF || '1' }}", s)
        self.assertIn("gate:", s)


class TestStateRestore(unittest.TestCase):
    """Stato salvato in cache dopo un push fallito (M6): si usa solo se più recente (last_run) di quello del repository."""
    def run_choice(self, repo, cache):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "data").mkdir()
            (Path(d) / ".state-cache").mkdir()
            for p, v in ((Path(d) / "data" / "state.json", repo), (Path(d) / ".state-cache" / "state.json", cache)):
                if v is not None:
                    p.write_text(v if isinstance(v, str) else json.dumps(v))
            subprocess.run([sys.executable, "-I", "-c", step_script("Scelta dello stato più recente")], cwd=d, check=True,
                           capture_output=True)
            f = Path(d) / "data" / "state.json"
            return json.loads(f.read_text()) if f.exists() else None

    def test_scelta(self):
        a = {"last_run": "2026-11-13T10:07:00", "weekly": {"x": 1}}
        b = {"last_run": "2026-11-13T11:07:00", "weekly": {"x": 2}}
        self.assertEqual(self.run_choice(a, b), b)          # cache più recente: ripristinata
        self.assertEqual(self.run_choice(b, a), b)          # cache vecchia: resta il repository
        self.assertEqual(self.run_choice(b, b), b)
        self.assertEqual(self.run_choice(a, None), a)       # nessuna cache
        self.assertEqual(self.run_choice(a, "{rotto"), a)   # cache illeggibile: ignorata
        self.assertEqual(self.run_choice(None, b), b)       # repository senza stato: si usa la cache
        self.assertEqual(self.run_choice(a, {"weekly": {}}), a)   # cache senza last_run: ignorata

    def test_passi_push_e_cache(self):
        s = WF.read_text()
        self.assertIn("for i in 1 2 3 4 5", s)
        self.assertIn("key: radar-state-${{ github.run_id }}", s)
        self.assertIn("restore-keys: radar-state-", s)
        self.assertIn("steps.push.outcome == 'failure'", s)
        self.assertIn("Avviso push fallito", s)

    def test_deploy_con_secondo_tentativo(self):
        s = WF.read_text()
        self.assertEqual(s.count("uses: actions/deploy-pages@v4"), 2)
        self.assertIn("steps.deploy.outcome == 'failure'", s)
        self.assertIn("sleep 30", s)
        dep = s[s.index("- id: deploy\n"):s.index("- name: Attesa prima del secondo")]
        self.assertIn("continue-on-error: true", dep)


class TestAllWorkflows(unittest.TestCase):
    def test_niente_theirs_e_requirements(self):
        for f in WF.parent.glob("*.yml"):
            s = f.read_text()
            self.assertFalse("-X theirs" in s, f.name)   # perdeva membri gzip in silenzio (M5)
            if "pip install" in s:
                self.assertIn("pip install -r requirements.txt", s, f.name)
        req = [x for x in (WF.parents[2] / "requirements.txt").read_text().splitlines() if x.strip() and not x.startswith("#")]
        self.assertTrue(req)
        for x in req:
            self.assertRegex(x, r"^[A-Za-z0-9_.-]+==[0-9][0-9.]*$")

    def test_yaml_valido(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML non installato")
        for f in WF.parent.glob("*.yml"):
            d = yaml.safe_load(f.read_text())
            self.assertIn("jobs", d, f.name)


class TestLiqsnapWorkflow(unittest.TestCase):
    """Fotografia on-chain oraria (.github/workflows/liqsnap.yml): catena che si riavvia, una fotografia all'ora."""
    def test_catena(self):
        s = (WF.parent / "liqsnap.yml").read_text()
        for x in ("workflow_dispatch", "actions: write", "contents: write", "python -m radar.liqsnap", "gh workflow run liqsnap.yml",
                  "group: liqsnap", "git add data/liqsnap"):
            self.assertIn(x, s)
        loop = int(re.search(r"RADAR_LIQSNAP_LOOP_MIN \|\| '(\d+)'", s).group(1))
        self.assertLessEqual(loop, 320)
        self.assertIn('[ "$LOOP_MIN" -le 320 ] 2>/dev/null || LOOP_MIN=320', s)   # tetto anche con la variabile più alta
        self.assertIn("gh workflow run daily.yml", s)                              # orologio orario di daily.yml (M4)
        self.assertIn("-f gate=true", s)
        self.assertIn("python -m radar.liqsnap sync", s)
        self.assertIn("if: failure()", s)
        self.assertIn("gh workflow disable", s)
        timeout = int(re.search(r"timeout-minutes: (\d+)", s).group(1))
        self.assertLess(loop + 15, timeout)   # il ciclo finisce prima del timeout: il riavvio parte sempre
        self.assertLessEqual(timeout, 355)    # limite di 6 ore dei job GitHub


class TestWalletsPausa(unittest.TestCase):
    """Sezione Wallet in pausa dal 22/11/2026: wallets.yml senza schedule (solo avvio manuale), avvisi spenti per default."""
    def test_pausa(self):
        s = (WF.parent / "wallets.yml").read_text()
        code = "\n".join(x for x in s.splitlines() if not x.lstrip().startswith("#"))
        self.assertNotIn("schedule:", code)
        self.assertNotIn("cron:", code)
        self.assertIn("workflow_dispatch", code)
        self.assertIn("in pausa dal 22/11/2026", s)
        self.assertIn("RADAR_WALLET_ALERTS: ${{ vars.RADAR_WALLET_ALERTS || '0' }}", s)
        self.assertIn("RADAR_WALLETS: ${{ vars.RADAR_WALLETS || '0' }}", s)
        self.assertIn("RADAR_WALLETS: ${{ vars.RADAR_WALLETS || '0' }}", WF.read_text())


class TestResocontoSettimanale(unittest.TestCase):
    """Promemoria del resoconto del lunedì (deploy/RESOCONTO-SETTIMANALE.md): dal 05/12/2026 nel formato W3.2 composto da
    radar/resoconto.py (tests/test_bot_c.py), senza token né chat_id."""
    def test_testo_w32_senza_segreti(self):
        s = (WF.parents[2] / "deploy" / "RESOCONTO-SETTIMANALE.md").read_text()
        for x in ("W3.2", "python3 -m radar.resoconto", "lunedì 08:41 ora italiana", "GitHub Secrets"):
            self.assertIn(x, s)
        self.assertNotIn("W3.1", s)
        self.assertNotIn("W2 settimanale con filtro MACD", s)            # testo vecchio
        self.assertNotRegex(s, r"\d{8,10}:[A-Za-z0-9_-]{30,}")          # nessun token di bot
        self.assertNotRegex(s, r"chat_id\s*=?\s*\d{6,}")              # nessun chat_id in chiaro


if __name__ == "__main__":
    unittest.main()


class TestCheckoutAllaTestaDelRamo(unittest.TestCase):
    def test_daily_estrae_la_testa_del_ramo(self):
        """Controllo del 04/12/2026 (C5 · M1): senza `ref`, actions/checkout estrae il commit del momento in cui il giro è stato
        creato. Un giro rimasto in coda partiva con lo stato del giro precedente ("last_run" di un'ora prima), passava il cancello
        dei 25 minuti e al salvataggio teneva la propria versione di data/state.json (5 casi in 15 giorni): con un segnale o
        un'uscita appena inviati, il messaggio sarebbe ripartito. Con `ref` = nome del ramo si estrae sempre la testa."""
        txt = WF.read_text()
        m = re.search(r"- uses: actions/checkout@v4\n\s+with:\n(?:\s+#[^\n]*\n)*\s+ref: \$\{\{ github\.ref_name \}\}", txt)
        self.assertIsNotNone(m, "il checkout di daily.yml deve avere ref: ${{ github.ref_name }}")
        self.assertEqual(txt.count("actions/checkout@v4"), 1)


class TestAvvisiTecniciSenzaDoppioni(unittest.TestCase):
    """Controllo del 04/12/2026 (stato/controllo/C5.md · M5 e L2): gli avvisi tecnici di daily.yml e liqsnap.yml partivano a
    ogni giro finché il problema durava (30/11: due «test falliti» in due giri di fila; a regime 24–48 al giorno)."""

    def passi(self, nome):
        import yaml
        d = yaml.safe_load((WF.parent / nome).read_text())
        return [s for j in d["jobs"].values() for s in j["steps"]]

    def test_un_avviso_per_tipo_ogni_sei_ore(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML non installato")
        attesi = {"daily.yml": 3, "liqsnap.yml": 1}
        for nome, n in attesi.items():
            st = self.passi(nome)
            self.assertIn("fascia", [s.get("id") for s in st], nome)
            avvisi = [i for i, s in enumerate(st) if "sendMessage" in str(s.get("run", ""))]
            self.assertEqual(len(avvisi), n, nome)
            for i in avvisi:
                prima, a, dopo = st[i - 1], st[i], st[i + 1]
                tipo = a["id"].removeprefix("avviso_")
                # l'avviso «giro» ha una chiave per causa (ricontrollo del 05/12/2026, R3 · M3: TestRicontrolloR3)
                causa = "-" + TestRicontrolloR3.CAUSA if tipo == "giro" else ""
                chiave = "radar-avviso-" + tipo + causa + "-${{ steps.fascia.outputs.f }}"
                # prima: il marcatore della fascia si cerca soltanto; se la cache non risponde l'avviso parte comunque
                self.assertEqual((prima["id"], prima["uses"]), (f"dup_{tipo}", "actions/cache/restore@v4"), nome)
                self.assertEqual((prima["with"]["key"], prima["with"]["lookup-only"], prima["continue-on-error"]), (chiave, True, True))
                self.assertIn(f"steps.dup_{tipo}.outputs.cache-hit != 'true'", a["if"], a["name"])
                self.assertTrue(a["if"].startswith(prima["if"]), a["name"])       # stessa condizione di prima, più il marcatore
                # dopo: il marcatore si scrive solo se Telegram ha confermato e la fascia è nota
                self.assertIn('[ "$code" = "200" ]', a["run"])
                self.assertIn('echo "inviato=true" >> "$GITHUB_OUTPUT"', a["run"])
                self.assertEqual((dopo["uses"], dopo["with"]["key"], dopo["with"]["path"]), ("actions/cache/save@v4", chiave, prima["with"]["path"]))
                self.assertIn(f"steps.avviso_{tipo}.outputs.inviato == 'true'", dopo["if"])
                self.assertIn("steps.fascia.outputs.f != ''", dopo["if"])
                if "failure()" in a["if"]:
                    self.assertIn("failure()", dopo["if"])   # senza, il passo dopo un giro fallito non parte

    def test_fascia(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML non installato")
        cmd = next(s["run"] for s in self.passi("daily.yml") if s.get("id") == "fascia")
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "out"
            for ora in ("2026-12-04 08:59:00", "2026-12-04 23:10:00", "2026-12-05 00:00:00"):
                finto = f'date() {{ command date -d "{ora} UTC" "$@"; }}; '
                subprocess.run(["bash", "-c", finto + cmd], env=dict(os.environ, GITHUB_OUTPUT=str(out)), check=True)
            self.assertEqual(out.read_text().split(), ["f=2026-12-04-1", "f=2026-12-04-3", "f=2026-12-05-0"])

    def test_attesa_prima_della_pubblicazione(self):
        s = WF.read_text()
        self.assertLess(s.index("run: sleep 10"), s.index("- id: deploy\n"))
        self.assertLess(s.index("actions/upload-pages-artifact@v3"), s.index("run: sleep 10"))


class TestRicontrolloR3(unittest.TestCase):
    """Ricontrollo del 05/12/2026 (stato/controllo/R3.md), voci sui workflow: M3 (anti-doppione dell'avviso «giro» per causa), M4
    (stato salvato anche dopo un giro fallito, mai file a metà), M5 (limite di tempo sul passo lungo) e L6 (fascia con una sola
    chiamata a date)."""
    CAUSA = "${{ steps.giro.outcome == 'failure' && 'python' || 'altro' }}"

    def setUp(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML non installato")
        self.job = {n: next(iter(yaml.safe_load((WF.parent / n).read_text())["jobs"].values())) for n in ("daily.yml", "liqsnap.yml")}
        self.passi = {n: j["steps"] for n, j in self.job.items()}

    def passo(self, nome, wf="daily.yml", **k):
        (campo, valore), = k.items() if k else (("name", nome),)
        return next(s for s in self.passi[wf] if s.get(campo) == valore)

    def test_m3_chiave_dell_avviso_giro_distinta_per_causa(self):
        """Una sola chiave per tutte le cause: un guasto della pubblicazione zittiva per 6 ore quello del passo Python."""
        giro = self.passo("Aggiorna dati, segnale, alert, dashboard")
        self.assertEqual(giro.get("id"), "giro")
        chiave = "radar-avviso-giro-" + self.CAUSA + "-${{ steps.fascia.outputs.f }}"
        dup, avviso = self.passo(None, id="dup_giro"), self.passo(None, id="avviso_giro")
        marc = self.passi["daily.yml"][self.passi["daily.yml"].index(avviso) + 1]
        self.assertEqual((dup["with"]["key"], marc["with"]["key"]), (chiave, chiave))
        # nessun avviso nuovo: sempre tre in daily.yml; quello del giro dice la causa
        self.assertEqual(sum("sendMessage" in str(s.get("run", "")) for s in self.passi["daily.yml"]), 3)
        # testi per l'utente senza nomi tecnici dei job (INCOERENZE.md, voce 11, 07/12/2026)
        self.assertEqual(avviso["env"]["CAUSA"], "${{ steps.giro.outcome == 'failure' && 'calcolo del giro (dati, segnali, avvisi)'"
                                                 " || 'un altro passo (preparazione, salvataggio o pubblicazione)' }}")
        self.assertIn("giro orario non completato</b>\\nPasso fallito: %s.", avviso["run"])
        self.assertNotIn("JOB", avviso["env"])

    def test_m4_salvataggio_anche_dopo_un_giro_fallito(self):
        """Se il passo Python falliva dopo aver inviato messaggi, stato e dati non si salvavano e i messaggi si ripetevano."""
        st = self.passi["daily.yml"]
        integri, push = self.passo("File integri dopo un giro fallito"), self.passo(None, id="push")
        self.assertLess(st.index(self.passo(None, id="giro")), st.index(integri))
        self.assertLess(st.index(integri), st.index(push))
        self.assertEqual(integri["if"], "steps.giro.outcome == 'failure' && !cancelled()")
        self.assertEqual(integri["id"], "integri")
        # salvataggio: giro riuscito, oppure fallito con i file controllati; mai dopo un annullamento né se il giro non è partito
        self.assertEqual(push["if"], "(steps.giro.outcome == 'success' || steps.integri.outcome == 'success') && !cancelled()")
        self.assertTrue(push["continue-on-error"])
        # stato in cache e avviso del push fallito: anche con il job già in errore (senza una funzione di stato varrebbe success())
        for s in st[st.index(push) + 1:]:
            if "steps.push.outcome == 'failure'" in str(s.get("if", "")) or "avviso_push" in str(s.get("if", "")):
                self.assertIn("!cancelled()", s["if"], s.get("name"))
        self.assertGreaterEqual(sum("!cancelled()" in str(s.get("if", "")) for s in st), 7)
        # test e pubblicazione restano solo dopo un giro riuscito
        for nome in ("Test del motore di backtest", "Attesa prima della pubblicazione"):
            self.assertEqual(self.passo(nome)["if"], "steps.gate.outputs.skip != 'true'")

    def controllo(self, prepara):
        """Esegue lo script del passo «File integri dopo un giro fallito» in un repository git di prova."""
        import gzip
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)

            def git(*a):
                subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=d, check=True, capture_output=True)
            (d / "data" / "sub").mkdir(parents=True)
            (d / "data" / "state.json").write_text(json.dumps({"last_run": "2026-12-05T05:03:00", "weekly": {"notified": ["a"]}}))
            (d / "data" / "spot.csv").write_text("date,close\n2026-12-03,1\n")
            (d / "data" / "perp.csv").write_text("date,close\n2026-12-03,1\n")
            (d / "data" / "sub" / "snap.csv.gz").write_bytes(gzip.compress(b"t,px\n1,2\n"))
            (d / "data" / "sub" / "log.jsonl").write_text('{"a":1}\n')
            (d / "data" / "funding.csv").write_text("date,funding\n" + "".join(f"2026-12-0{k},0.0001\n" for k in (1, 2, 3)))
            for nome in ("macro.csv", "context.csv"):      # finestre mobili: perdono righe per progetto
                (d / "data" / nome).write_text("key,date,value\n" + "".join(f"spx,2026-11-{k:02d},1\n" for k in range(1, 11)))
            git("init", "-q")
            git("add", "data")
            git("commit", "-q", "-m", "base")
            prepara(d / "data")
            r = subprocess.run([sys.executable, "-I", "-c", step_script("File integri dopo un giro fallito")], cwd=d,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            return {str(p.relative_to(d / "data")): p.read_bytes() for p in sorted((d / "data").rglob("*")) if p.is_file()}, r.stdout

    def test_m4_file_a_meta_non_si_salvano(self):
        """Giro fermato a metà di una scrittura (limite di tempo): il file troncato torna alla versione del repository, i file
        integri scritti prima del guasto (stato con i marcatori degli avvisi) restano."""
        import gzip
        nuovo = json.dumps({"last_run": "2026-12-05T05:03:00", "weekly": {"notified": ["a", "b"]}, "heartbeat": "2026-12-05"})

        def tutto_integro(data):
            (data / "state.json").write_text(nuovo)
            (data / "spot.csv").write_text("date,close\n2026-12-03,1\n2026-12-04,2\n")
            (data / "sub" / "snap.csv.gz").write_bytes(gzip.compress(b"t,px\n1,2\n") + gzip.compress(b"3,4\n"))   # membri accodati
            (data / "sub" / "log.jsonl").write_text('{"a":1}\n{"a":2}\n')
            (data / "nuovo.json").write_text("[1, 2]")
        f, out = self.controllo(tutto_integro)
        self.assertEqual(f["state.json"].decode(), nuovo)
        self.assertEqual(f["spot.csv"], b"date,close\n2026-12-03,1\n2026-12-04,2\n")
        self.assertEqual((f["sub/log.jsonl"], f["nuovo.json"]), (b'{"a":1}\n{"a":2}\n', b"[1, 2]"))
        self.assertIn("nessun file a metà", out)

        def a_meta(data):
            (data / "state.json").write_text(nuovo[:40])                                    # JSON troncato
            (data / "spot.csv").write_text("date,close\n2026-12-03,1\n2026-12-04,2")         # ultima riga senza fine riga
            (data / "perp.csv").write_text("")                                              # aperto e mai scritto
            z = gzip.compress(b"t,px\n1,2\n" * 50)
            (data / "sub" / "snap.csv.gz").write_bytes(z[: len(z) // 2])
            (data / "sub" / "log.jsonl").write_text('{"a":1}\n{"a":')
            (data / "nuovo.json").write_text("[1, ")                                        # file nuovo, non nel repository
            (data / "nuovo.csv").write_text("a,b\n1,2\n")                                   # file nuovo integro: resta
        f, out = self.controllo(a_meta)
        self.assertEqual(json.loads(f["state.json"]), {"last_run": "2026-12-05T05:03:00", "weekly": {"notified": ["a"]}})
        self.assertEqual((f["spot.csv"], f["perp.csv"]), (b"date,close\n2026-12-03,1\n",) * 2)
        self.assertEqual(gzip.decompress(f["sub/snap.csv.gz"]), b"t,px\n1,2\n")
        self.assertEqual(f["sub/log.jsonl"], b'{"a":1}\n')
        self.assertNotIn("nuovo.json", f)
        self.assertEqual(f["nuovo.csv"], b"a,b\n1,2\n")
        for nome in ("data/state.json", "data/spot.csv", "data/perp.csv", "data/sub/snap.csv.gz", "data/sub/log.jsonl", "data/nuovo.json"):
            self.assertIn(nome, out)

    def test_m4_csv_troncato_a_fine_riga(self):
        """Un CSV fermato proprio a fine riga (solo l'intestazione, o meno righe di prima) passava il controllo: un file già
        nel repository con meno righe della versione salvata torna a quella. I file a finestra mobile (context, macro, dollaro,
        mvrv) perdono righe per progetto: per loro vale solo un calo oltre la metà."""
        riga = "spx,2026-11-{:02d},1\n"

        def troncati(data):
            (data / "funding.csv").write_text("date,funding\n")                                   # solo l'intestazione
            (data / "spot.csv").write_text("date,close\n")                                        # una riga in meno
            (data / "macro.csv").write_text("key,date,value\n" + "".join(riga.format(k) for k in range(2, 11)))   # finestra: −1 riga
            (data / "context.csv").write_text("key,date,value\n" + "".join(riga.format(k) for k in range(1, 4)))  # finestra: 4 righe su 11
            (data / "perp.csv").write_text("date,close\n2026-12-03,1\n2026-12-04,2\n")           # cresce: resta
            (data / "nuovo.csv").write_text("a,b\n")                                              # nuovo: niente con cui confrontare
        f, out = self.controllo(troncati)
        self.assertEqual(f["funding.csv"].count(b"\n"), 4)
        self.assertEqual(f["spot.csv"], b"date,close\n2026-12-03,1\n")
        self.assertEqual(f["macro.csv"].count(b"\n"), 10)                                         # accorciato per progetto: resta
        self.assertEqual(f["context.csv"].count(b"\n"), 11)                                       # più che dimezzato: riportato
        self.assertEqual((f["perp.csv"].count(b"\n"), f["nuovo.csv"]), (3, b"a,b\n"))
        for nome in ("data/funding.csv", "data/spot.csv", "data/context.csv"):
            self.assertIn(nome, out)
        for nome in ("data/macro.csv", "data/perp.csv", "data/nuovo.csv"):
            self.assertNotIn(nome, out)
        # i nomi esclusi sono file veri del repository
        script = step_script("File integri dopo un giro fallito")
        for nome in ("data/context.csv", "data/macro.csv", "data/dollaro.csv", "data/mvrv.csv"):
            self.assertIn(f'"{nome}"', script)
            self.assertTrue((WF.parents[2] / nome).exists(), nome)

    def test_m4_file_provvisori_fuori_da_git(self):
        """radar.data.write_atomic e gli altri moduli scrivono file .tmp anche nelle sottocartelle di data/ (opzioni, liqsnap):
        un giro fermato a metà non deve farli finire nel repository con `git add data/`."""
        radice = WF.parents[2]

        def ignorato(nome):
            return subprocess.run(["git", "check-ignore", "-q", nome], cwd=radice, capture_output=True).returncode
        if ignorato("data/state.json") not in (0, 1):
            self.skipTest("non è un repository git")
        for nome in ("data/x.tmp", "data/state.json.tmp", "data/liqsnap/x.tmp", "data/opzioni/2026-12/catena.json.tmp"):
            self.assertEqual(ignorato(nome), 0, nome)
        for nome in ("data/state.json", "data/liqsnap/x.csv.gz"):
            self.assertEqual(ignorato(nome), 1, nome)

    def test_m5_limite_di_tempo_sul_passo_lungo(self):
        """Un giro oltre il limite del job è annullato, non fallito: nessun avviso e, in liqsnap, nessun riavvio della catena. Con
        un limite più basso sul passo lungo il passo fallisce e i passi `failure()` partono."""
        giro = self.passo(None, id="giro")
        lim, job = giro["timeout-minutes"], self.job["daily.yml"]["timeout-minutes"]
        sg = self.passo("Wallet seguiti (Hyperliquid)")   # passo non bloccante prima del giro (05/12/2026): il suo limite si somma
        sb = self.passo("Registro solo Binance (sola osservazione)")   # passo non bloccante dopo il giro (06/12/2026): idem
        rc = self.passo("Range settimanale sulla carta (sola osservazione)")   # idem (24/12/2026)
        pr = self.passo("Predittore dei setup Dwell (una volta al giorno)")   # idem (27/12/2026)
        po = self.passo("Strategia Popeye sulla carta")   # idem (29/12/2026)
        self.assertEqual(po["continue-on-error"], True)
        mk = self.passo("Mercati (screener orario, sola osservazione)")   # idem (29/12/2026)
        self.assertEqual(mk["continue-on-error"], True)
        self.assertEqual(job, 40)
        self.assertEqual(pr["continue-on-error"], True)
        self.assertEqual(rc["continue-on-error"], True)
        self.assertEqual(sb["continue-on-error"], True)
        self.assertLessEqual(sg["timeout-minutes"] + lim + sb["timeout-minutes"] + rc["timeout-minutes"] + pr["timeout-minutes"] + po["timeout-minutes"] + mk["timeout-minutes"], job - 6)   # restano i minuti per salvare (5 tentativi di push: fino a 4 minuti) e avvisare
        self.assertGreaterEqual(lim, 10)          # un giro normale dura 1–3 minuti: nessun falso allarme
        ciclo = self.passo("Una fotografia all'ora per ~5 ore (e avvio orario di daily.yml)", "liqsnap.yml")
        lim, job = ciclo["timeout-minutes"], self.job["liqsnap.yml"]["timeout-minutes"]
        self.assertGreaterEqual(lim, 320 + 15)    # il ciclo dura al massimo 320 minuti più l'ultima fotografia con il suo push
        self.assertLessEqual(lim, job - 8)        # restano i minuti per il riavvio della catena e l'avviso
        riavvio = self.passo("Riavvio della catena", "liqsnap.yml")
        self.assertEqual(riavvio["if"], "success() || failure()")

    def test_l6_fascia_con_una_sola_chiamata_a_date(self):
        """Due chiamate a date a cavallo della mezzanotte davano «2026-12-04-0»: giorno di prima e ora di dopo."""
        for wf in ("daily.yml", "liqsnap.yml"):
            cmd = self.passo(None, wf, id="fascia")["run"]
            with tempfile.TemporaryDirectory() as d:
                out, cnt = Path(d) / "out", Path(d) / "cnt"
                finto = ('date() { echo x >> "$CNT"; if [ "$(wc -l < "$CNT")" -le 1 ]; then command date -d "2026-12-04 23:59:59 UTC" "$@"; '
                         'else command date -d "2026-12-05 00:00:01 UTC" "$@"; fi; }; ')
                subprocess.run(["bash", "-c", finto + cmd], env=dict(os.environ, GITHUB_OUTPUT=str(out), CNT=str(cnt)), check=True)
                self.assertEqual(out.read_text().split(), ["f=2026-12-04-3"], wf)
                self.assertEqual(len(cnt.read_text().split()), 1, wf)
