# Stato — Revisione di W3.2 e strategia nuova (22/12/2026)

**Stato:** COMPLETATO (A3–A5 pubblicati il 22/12, 07:32 UTC; il seguito è in STATO-due-motori.md)
**Ramo:** claude/amazing-clarke-owc0va (non pubblicato sul sito)

## Prompt originale
> Ho bisogno di fare un altro branch su repository radar. Devo avviare un ciclo di revisione della strategia con analisi per trovare difetti.
> Studiare nuova strategia che non sia già stata studiata e backtestata, voglio provare Opus 5.6 e la sua forza.
> (poi) Non applicare skill gengar. Utilizza Opus 5.6 alto.

## Risultati
- [x] Revisione: `research/revisione_dic22/REVISIONE.md` (difetti A1–A7).
- [x] A3, A4 e A5 corretti sul ramo (REVISIONE.md, sezione D; `tests/test_avvisi_dal_vivo.py`). W3.2 invariata, suite completa verde. **Pubblicati** (066ed6b).
- [x] Strategia nuova: `research/quotazioni_nuove/` (PREREG, RISULTATI.md). 0/2, respinta. Lezioni 158 e 159.

## Da decidere con l'utente
2. Mostrare nel tool, accanto al numero ufficiale, l'attesa senza distribuzione (A1) e la mediana dei 7 giorni (A2).
3. Prossimo studio possibile: vendita di volatilità con perdita limitata (in coda in STATO-premi.md; servono prezzi veri delle due gambe).

**Prossima azione:** punto 2, se l'utente lo vuole.
I dati di research/premi/cache si rigenerano con pr_scarica.py e pr_pannelli.py (circa 10 minuti, impronta in MANIFEST.txt).
