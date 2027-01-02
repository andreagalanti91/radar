"""Esegue tutte le sezioni in ordine e scrive risultati.txt (circa 2-3 minuti, al massimo 2 processi)."""
import rg
import prove, b1_b2, b3_b4, b5, b6_b8, b9
if __name__ == "__main__":
    rg.p("REVISIONE W3.2 · GENNAIO 2027 · tabelle (piano: PIANO.md; sezione A: aggiornamento.txt). Solo diagnosi: nessuna riga è una proposta.")
    for m in (prove, b1_b2, b3_b4, b5, b6_b8, b9): m.main()
    (rg.HERE / "risultati.txt").write_text("\n".join(rg.righe) + "\n")
