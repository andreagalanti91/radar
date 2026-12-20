# Order book e liquidazioni come supporto a W3.2 · RIFACIMENTO 20/12/2026 · INDICATIVO, nessuna regola

ADDENDUM e codice nel commit b08f4129, prima del lancio; lancio eseguito una volta (a86e219d), uscite in `rifacimento_2026-12/`.
Dati dal ramo di deploy (commit 807567b0) tagliati al 20/12/2026 08:00 UTC: 988 foto del book in 44 giorni (07/11 → 20/12), di cui
714 nel periodo nuovo (dopo il 22/11, mai viste dallo studio del 22/11). Non regressione: sui dati del 22/11 il codice aggiornato
riproduce `risultati.txt` e i 6 CSV byte per byte (verificato anche dalla revisione indipendente).

## Verdetto: né il book né le liquidazioni danno supporto misurabile, a W3.2 né all'esecuzione
- **H1 squilibrio**: nessuna cella regge, né sui 44 giorni né sul periodo nuovo. Il ±0,5% a 1 ora (ρ +0,09–0,10) è descrittivo e il
  divario fra quintili (0,17–0,19%) è sotto i costi (0,30%).
- **H2 muro vicino**: il rimbalzo non è mai diverso dal caso (+3,5 punti; periodo nuovo +2,5). Il «raggiunto» dà INDIZIO formale
  (85,1% contro 74,5%, +10,6; periodo nuovo 87,8% contro 75,3%) e soddisfa la regola «confermato fuori campione» dell'ADDENDUM, ma
  **non è robusto a una base presa nello stesso periodo**: i muri ≥ 3× compaiono in fasi più mosse (volatilità a 1 minuto +18%, book
  ±1% più sottile). Con base a parità di volatilità +7,0 punti, foto entro ±36 ore +6,9 (periodo nuovo +9,4), foto entro ±12 ore +2,6.
  **Nessuna evidenza che il muro attiri il prezzo**: un muro compare quando il prezzo si muove e viene raggiunto come un livello
  qualsiasi alla stessa distanza in quelle ore. I muri non sono supporti né resistenze misurabili.
- **H3 confluenza** (fascia stimata, on-chain, S/R): nessun rimbalzo in più; i «raggiunto» seguono H2 e hanno lo stesso limite.
- **Muro ask/bid a 24 ore** (non preregistrato, descrittivo): circa 28 osservazioni indipendenti nel periodo nuovo, il divario viene
  tutto dal quintile più basso e correla +0,28 con il rendimento delle 24 ore precedenti: è momentum, nessun valore.
- **H4 descrittivo**: lo short di W3.2 dal 16/11 a 65.286 (+40% di movimento al 20/12) non è stato anticipato né protetto da muri o
  liquidazioni; il dettaglio giorno per giorno è in `rifacimento_2026-12/h4_giorni.csv`.

## Correzioni e dichiarazioni della revisione indipendente
1. Sono stampati circa 160 esiti (H1 30 righe; H2 e H3 36 nel periodo intero e 36 nel nuovo, molto correlati fra loro): la correzione
   per test multipli dello studio (Bonferroni informale) vale solo per H1. Il bid/ask separato, il «superato» e i risultati del solo
   periodo nuovo sono esplorativi, fuori dalle 8 celle principali. Il «superato» nel periodo intero non passa (+8,4, p 0,051).
2. Il p da permutazione estrae foto indipendenti, mentre gli episodi sono raggruppati (38 giorni con episodi, fino a 14 nello stesso
   giorno, finestre di 24 ore sovrapposte): è sottostimato. Il bootstrap per giorni dà IC95 della differenza 3,4–16,4 rispetto alla base
   dello studio; il problema decisivo resta la base nello stesso periodo.
3. La robustezza «senza l'episodio migliore» del PREREG non è implementata (né il 22/11 né ora); su un esito binario è minima
   (85,1 → 84,2). I parametri vicini non reggono in modo uniforme (R 2,5: +6,0; R 4: +7,7; d 0,2%: +4,5).
4. Prezzo a t = chiusura del minuto della foto (fino a 59 s dopo): ininfluente, stessa regola per la base. Ritmo delle foto diverso
   (8 al giorno fino al 13/11, poi 24): poco effetto su H2 grazie alla deduplicazione, minor peso della prima settimana in H1.
5. `bl_prepara.py` si ferma con un commit senza `data/book_walls.csv` (es. eb35f396): la non regressione richiede la copia manuale.

## Cosa resta
- W3.2 non cambia; nessuna regola d'esecuzione nuova: un muro non protegge uno stop e non va trattato come livello.
- Eventuale studio futuro, bassa priorità e solo su richiesta dell'utente: `data/book_walls.csv` (muri per exchange con esito eseguito /
  ritirato / presente, dal 22/11), preregistrato non prima del 20/03/2027 (circa 4 mesi, oltre 300 episodi), base casuale nelle ±12 ore,
  p e IC per giorni, Bonferroni sulle celle dichiarate, solo per l'esecuzione e mai per il segnale settimanale.
