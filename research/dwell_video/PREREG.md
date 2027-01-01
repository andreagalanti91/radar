# Il metodo del video «Dwell Blocks Explained», solo BTC (01/01/2027, scritto prima dei risultati)

Fonte: video di Chento Trades (diretta del 18/12/2026, 4 min 20 s), file dato dall'utente, trascritto e guardato fotogramma per fotogramma.

Cosa dice, in regole: (1) i livelli sono i prezzi dove il mercato è stato più a lungo **negli anni**, con molte ombre e molto consolidamento; a schermo le linee stanno sui bordi dei consolidamenti
(massimo e minimo del range di dicembre 2023), non al centro. (2) «Se non scende sotto il minimo precedente, risale; per continuare a scendere serve un nuovo minimo». (3) Le liquidazioni stimate entro il
5% fanno da calamita (dato FlowX: nessuno storico disponibile, **non verificabile qui**; la nostra mappa delle liquidazioni è già stata bocciata in studi precedenti).

Già provati e non ripetuti: livelli a 10 giorni e a 30-90 giorni, falsa rottura, rientro entro 4 ore, coperture.

## Livelli, ricalcolati ogni lunedì con le sole candele chiuse
- `10g`: quelli del tool (ogni giorno). `anni`: stesso profilo TPO+volumi su tutta la storia fino a 3 anni, picco su ±1%, distanza 1,5%, percentile 30.
- `ombre`: numero di massimi e minimi delle candele a 4 ore nella stessa storia, per prezzo (finestra ±0,25%), picco su ±1%, distanza 1,5%, percentile 50.

## Segnali (candele da 15 minuti o da 1 ora; minimo/massimo = estremo di 3 candele per lato, noto solo 3 candele dopo)
- `tiene`: il primo minimo L1 è a un livello (fra 1,5% sotto e 0,2% sopra) e 24 ore prima il prezzo era sopra il livello; il minimo dopo L2 è più alto di L1 → long all'apertura del minuto dopo la conferma, stop 0,1% sotto L1.
- `cede`: stesso L1, L2 più basso di L1 → short, stop 0,1% sopra il massimo fra i due. Tutto speculare dall'altro lato.
- stop fra 0,4% e 4% dall'ingresso, se no niente; obiettivo: livello seguente meno 0,1% (fra 0,8% e 6%, se no due volte lo stop) oppure due volte lo stop; al massimo 10 giorni; costi 0,07% per lato a
  mercato, 0,02% all'obiettivo, finanziamento 0,03% al giorno sui long; una posizione alla volta; 60.000 $, rischio 0,5%.

24 varianti = 3 livelli × 2 segnali × 2 candele × 2 obiettivi. Scelta sul 2018-23 (conto più alto, almeno 100 operazioni); prova unica sul 2024-26.
**Passa** se nel 2024-26 il conto supera 60.000 $ e, nel 2018-26, batte almeno il 95% di 40 serie con gli stessi livelli spostati a caso (±0,5-3%). Altrimenti è informazione, non una strategia.

Misure descrittive: quante volte dopo `tiene` il prezzo tocca il massimo precedente prima di rompere L1, contro la probabilità data dalle sole distanze; quanto i tre tipi di livello cadono vicino alle linee a schermo;
che cosa ha fatto BTC dopo la diretta.

## Aggiunta tecnica (prima dei risultati)

Il primo avvio si è fermato per memoria senza produrre numeri. Il profilo `anni` ora somma 156 settimane intere invece di 1.095 giorni: stessa definizione. Su richiesta dell'utente («backtesta sempre i risultati del 2026») il 2026 si riporta a parte per ogni variante.

## Aggiunta 2 (dopo i primi risultati: esplorativa, non decide)

La finestra di 3 anni lascia fuori di pochi giorni il range di dicembre 2023 che il video guarda. Si rifanno `anni` e `ombre` con tutta la storia disponibile: `tutta_storia.py`, stesse 16 regole e 2026 a parte.
