"""esame_w32 · CONTEGGIO DELLE PROVE (Q1). Legge es_conteggio.csv, controlla che ogni fonte esista davvero (testo in RESEARCH.md o
righe del file) e somma le fasce. Uso: python3 -I research/esame_w32/es_conteggio.py  (scrive conteggio_prove.txt)
Basso = Σ n_min della catena diretta (A) · Centrale = Σ n_min di A + B · Alto = Σ n_max di A + B + C. D = dopo W3.2, non conta."""
from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def leggi() -> list:
    with open(HERE / "es_conteggio.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh, delimiter=";"))
    for r in rows:
        r["n_min"], r["n_max"] = int(r["n_min"]), int(r["n_max"])
        p = ROOT / r["fonte"]
        testo = p.read_text(encoding="utf-8")
        if r["cerca"].startswith("righe="):
            with open(p, encoding="utf-8", newline="") as fh:
                n = sum(1 for _ in csv.reader(fh)) - 1
            r["trovato"] = n == int(r["cerca"][6:])
            r["dove"] = f"{n} righe"
        else:
            c, linee = _norm(r["cerca"]), testo.split("\n")
            r["trovato"], r["dove"] = c in _norm(testo), "?"
            for passo in (1, 2):
                hit = [i for i in range(len(linee)) if c in _norm(" ".join(linee[i:i + passo]))]
                if hit:
                    r["dove"] = f"riga {hit[0] + 1}" + ("" if passo == 1 else f"–{hit[0] + 2}")
                    break
    return rows


def totali(rows: list) -> dict:
    s = lambda f, c: sum(r[c] for r in rows if r["fascia"] in f)  # noqa: E731
    return dict(basso=s("A", "n_min"), centrale=s("AB", "n_min"), alto=s("ABC", "n_max"), dopo=s("D", "n_min"),
                A=(s("A", "n_min"), s("A", "n_max")), B=(s("B", "n_min"), s("B", "n_max")), C=(s("C", "n_min"), s("C", "n_max")))


if __name__ == "__main__":
    rows = leggi()
    t = totali(rows)
    out = ["esame_w32 · configurazioni provate prima di W3.2 (commit 50c4a050, 22/11/2026 14:48 UTC), con la fonte di ogni conteggio", ""]
    for r in rows:
        out.append(f"{r['id']} {r['data']:<11} {r['studio'][:74]:<74} {r['n_min']:>5} {r['n_max']:>5}  {r['fonte']} {r['dove']}"
                   + ("" if r["trovato"] else "  *** FONTE NON TROVATA ***") + (f" · {r['nota']}" if r["nota"] else ""))
    out += ["", f"A catena diretta {t['A'][0]}–{t['A'][1]} · B regole e varianti su BTC a orizzonte settimanale/giornaliero {t['B'][0]}–{t['B'][1]} · "
            f"C altre regole, altri asset, statistiche {t['C'][0]}–{t['C'][1]}",
            f"BASSO {t['basso']} · CENTRALE {t['centrale']} · ALTO {t['alto']} (dopo W3.2, non contate: circa {t['dopo']})",
            f"fonti non trovate: {sum(not r['trovato'] for r in rows)} su {len(rows)}"]
    (HERE / "conteggio_prove.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
