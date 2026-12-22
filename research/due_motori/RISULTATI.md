# Due motori · risultati · 22/12/2026 · **IPOTESI** (4 criteri su 5; solo carta, W3.2 invariata)

W3.2 più un libro long/short su altcoin (flusso, 8+8, permanenza, 7 tranche) sul capitale fermo. Rapporto completo: `RAPPORTO.html`. Esecuzione unica dopo il commit 82379ef.

| 10.000 $ dal 2021 al 30/11/2026 | Finale | Calo | Sharpe | Mediana 7 giorni | Calo medio 7 giorni |
|---|---|---|---|---|---|
| W3.2 + titoli di stato (confronto) | 68.494 $ | −19,6% | 1,34 | 49.297 $ | −24,6% |
| Solo motore 2 | 68.038 $ | −22,3% | 1,38 | 62.371 $ | −25,0% |
| Due motori | 188.682 $ | −19,2% | 1,66 | 117.172 $ | −27,2% |

- Alfa netta del libro meno liquidità: +32,4 ± 10,3 punti l'anno (p 0,002); 2021–23 +37,8, 2024–26 +28,7, senza 2021 +22,3; 7 tranche su 7 positive; costi doppi +28,8.
- **Criterio 5 non passato:** Sharpe migliore in 7 giorni su 7, ma calo medio peggiore di 2,6 punti. L'attesa scritta prima era 3–10 punti e PASSA al 10%: il risultato è anomalo, non atteso.
- **Diagnosi dopo l'esito** (`diagnosi.py`): 60 placebo a pari rotazione: media −5,5, massimo +10. Vicini tutti positivi (19–37); con volume ≥ 100 M$ il 2024–26 scende a +4,8.
  Oltre 6 stili noti +16,1 (t 2,1). P3 originale sui 7 giorni: +2,0 (t 0,3). Guadagno da liquidità (P3 a 50 M$: +20,5) e permanenza.
- **Revisione indipendente cieca, codice riscritto:** 68.512 $, nessun errore di calcolo o sguardo al futuro. Ma: senza le 10 settimane migliori 19.901 $; senza le 10 monete migliori
  23.469 $; 2022–metà 2024 +8,9 (t 0,8); da un terzo a metà è momentum e altri stili; EVAA vale 8,9 punti negli ultimi due giorni; giorno peggiore prudente −31%.
  Attesa prudente del revisore: **5–15 punti l'anno**. Con 5–15 punti l'insieme fa 77.552–107.286 $ con calo −32/−26%; con zero 65.933 $ e −35%.
- Dati già usati da P3: serve una prova nuova. Prossimo passo possibile: registro sulla carta dal 01/12/2026 a regola congelata, con tetto al peso della singola moneta da decidere prima.
- Nota: la frase del PREREG su «ipotesi» era imprecisa (parla di 1–4 senza significatività); il codice committato prima assegna IPOTESI anche quando manca solo il criterio 5.
