"""Sezione A del PIANO: rifà research/revisione_dic22/revisione.py senza modificarlo, due volte:
 1) con i dati tagliati al 21/12/2026 (stessa data del 22/12: serve come prova di riproduzione);
 2) con tutti i dati di oggi. Uscita: aggiornamento.txt (qui; revisione_dic22/revisione.txt non si tocca)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
src = (HERE.parent / "revisione_dic22" / "revisione.py").read_text()
# il testo delle 12 righe «frame» resta identico: cambiano solo il file d'uscita e, nel primo giro, la data di taglio
src = src.replace('(HERE / "revisione.txt").write_text("\\n".join(out) + "\\n")', "")
TAG = 'p("Dati fino al", ft.index[-1].date())'
assert TAG in src
righe = []
for titolo, taglio in (("DATI TAGLIATI AL 21/12/2026 (confronto con revisione_dic22/revisione.txt)", "2026-12-21"), ("DATI DI OGGI", None)):
    s = src
    if taglio:
        s = s.replace(TAG, f'ft = ft[:"{taglio}"]; fl = fl[:"{taglio}"]; fe = fe[:"{taglio}"]\n' + TAG)
    g = {"__name__": "rev", "__file__": str(HERE / "x.py")}
    print("=" * 20, titolo, flush=True)
    exec(compile(s, "revisione_dic22/revisione.py", "exec"), g)
    righe += ["=" * 20 + " " + titolo] + g["out"] + [""]
    if taglio:
        v = (HERE.parent / "revisione_dic22" / "revisione.txt").read_text().splitlines()
        n = "\n".join(g["out"]).splitlines()
        d = [(a, b) for a, b in zip(v, n) if a != b]
        t = [f"CONFRONTO col 22/12: {len(v)} righe contro {len(n)}, diverse {len(d)}"] + [f"  22/12: {a}\n  oggi : {b}" for a, b in d]
        print("\n".join(t)); righe += t + [""]
(HERE / "aggiornamento.txt").write_text("\n".join(righe) + "\n")
