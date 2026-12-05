"""deploy/backup.sh: copia completa verificata, manifesto, conservazione delle ultime copie, ripristino (BACKUP.md)."""
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "deploy" / "backup.sh"
RAMI = ("claude/vibrant-brahmagupta-fvv2gh", "claude/swing-strategy-review-5g3jul")


def git(*a, cwd):
    return subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout


@unittest.skipUnless(shutil.which("git") and shutil.which("bash"), "git o bash assenti")
class Backup(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.src = self.tmp / "src"
        self.src.mkdir()
        env = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
        self.env = {**os.environ, **env}
        run = lambda *a: subprocess.run(["git", *a], cwd=self.src, check=True, capture_output=True, env=self.env)   # noqa: E731
        run("init", "-q", "-b", RAMI[0])
        (self.src / "data").mkdir()
        (self.src / "data" / "state.json").write_text('{"last_run": "2026-12-05T14:16:49"}')
        run("add", ".")
        run("commit", "-q", "-m", "uno")
        run("checkout", "-q", "-b", RAMI[1])
        (self.src / "b.txt").write_text("b")
        run("add", ".")
        run("commit", "-q", "-m", "due")
        self.out = self.tmp / "Radar backup"

    def backup(self, **extra):
        env = {**self.env, "RADAR_REMOTE": str(self.src), **extra}
        return subprocess.run(["bash", str(SCRIPT), str(self.out)], env=env, capture_output=True, text=True, timeout=120)

    def test_copia_verificata_e_ripristinabile(self):
        r = self.backup()
        self.assertEqual(r.returncode, 0, r.stderr)
        b = sorted(self.out.glob("radar-*.bundle"))
        self.assertEqual(len(b), 1)
        m = b[0].with_suffix(".manifest.txt").read_text()
        for s in ("sha256: ", "commit totali: 2", "last_run): 2026-12-05T14:16:49", RAMI[0], RAMI[1]):
            self.assertIn(s, m)
        self.assertFalse(list(self.out.glob(".*.tmp")))                             # nessun file temporaneo lasciato
        dest = self.tmp / "ripristino"
        git("clone", "-q", str(b[0]), str(dest), cwd=self.tmp)
        git("checkout", "-q", RAMI[1], cwd=dest)
        self.assertEqual((dest / "b.txt").read_text(), "b")
        self.assertEqual(git("rev-parse", RAMI[1], cwd=dest), git("rev-parse", RAMI[1], cwd=self.src))

    def test_tiene_solo_le_ultime_copie(self):
        self.out.mkdir()
        for g in range(1, 10):                                                     # 9 copie vecchie di novembre
            (self.out / f"radar-2026-11-0{g}.bundle").write_text("x")
            (self.out / f"radar-2026-11-0{g}.manifest.txt").write_text("x")
        (self.out / "altro.txt").write_text("non toccare")
        r = self.backup(RADAR_BACKUP_TIENI="3")
        self.assertEqual(r.returncode, 0, r.stderr)
        rimasti = sorted(p.name for p in self.out.glob("radar-*.bundle"))
        self.assertEqual(len(rimasti), 3)
        self.assertEqual(rimasti[:2], ["radar-2026-11-08.bundle", "radar-2026-11-09.bundle"])
        self.assertEqual(len(list(self.out.glob("radar-*.manifest.txt"))), 3)
        self.assertTrue((self.out / "altro.txt").exists())

    def test_ramo_mancante_nessuna_copia_e_nessuna_cancellazione(self):
        subprocess.run(["git", "branch", "-q", "-D", RAMI[0]], cwd=self.src, check=True, capture_output=True)
        self.out.mkdir()
        (self.out / "radar-2026-11-01.bundle").write_text("vecchia")
        r = self.backup(RADAR_BACKUP_TIENI="0")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ramo mancante", r.stderr)
        self.assertEqual([p.name for p in self.out.glob("radar-*.bundle")], ["radar-2026-11-01.bundle"])


if __name__ == "__main__":
    unittest.main()
