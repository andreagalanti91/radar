# PREREG · avvisi Telegram informativi (06/12/2026)

Scritto PRIMA di eseguire `misura.py` e prima di guardare qualsiasi frequenza. Nessun commit (istruzione del coordinatore):
l'ordine si documenta con l'hash SHA256 di questo file riportato in RISULTATI.md e con l'ora di modifica.

Scopo: misurare FREQUENZA e utilità descrittiva di 4 avvisi informativi (non segnali, nessun effetto su W3.2). Nessuna metrica
di profitto, nessuna ottimizzazione sul rendimento.

## Dati e convenzioni
- BTC ed ETH separati, stessi parametri. Periodo principale 01/01/2021 → ultima candela comune dei dati locali (02/12/2026);
  secondo periodo: ultimi 12 mesi (03/12/2025 → 02/12/2026).
- Orari: Binance spot 1h (data/spot_1h.csv dal 02/2022; BTC 2021-01→2022-01 ed ETH intero da data.binance.vision, cartella
  research/avvisi/dati/, ignorata da git). Giornaliero e W3.2: caricatori e feature del tool (radar.data, radar.features).
- Un avviso ha l'ora di CHIUSURA della candela oraria che lo genera (T = apertura + 1h). Dati noti a T: candele orarie chiuse fino a
  T, candele giornaliere complete fino al giorno (T − 1h) escluso quello in corso.
- Funzioni del tool importate, non riscritte: weekly.simulate / weekly_bars / _decide (stato e livelli W3.2), preview.project /
  current_flow / thresholds / scenarios (proiezione della settimana in corso), livelli.struttura / livelli.atr (S/R e ATR).
- Notte = 23:00–07:00 Europe/Rome (ora legale inclusa).

## Avviso 1 · "Segnale W3.2 in formazione" (≤ 6 varianti)
Stato a T: se W3.2 è flat (né aperto né con uscita/ingresso in sospeso), si proietta la settimana con chiusura = ultima chiusura
oraria C e flusso = flusso attuale (preview.project con flow=None) e si valuta weekly._decide. Condizione vera = esito "long" o
"short". Per efficienza le fasce di esito si calcolano una volta al giorno con preview.scenarios (stesso motore) e ogni ora si
legge la fascia che contiene C (verifica a campione con preview.outcome: discrepanze dichiarate).
Varianti (massimo 1 avviso per asset per settimana W-SUN, lato incluso):
- F0 prima ora vera; F6 / F12 / F24 vera per ≥ 6 / 12 / 24 ore consecutive;
- FV vera da venerdì 20:00 UTC in poi con ≥ 6 ore consecutive; FD vera alle domenica 20:00 UTC (singolo controllo, "conferma").
Metriche: avvisi/mese, precisione (settimane con avviso in cui la chiusura vera dà l'ingresso dello stesso lato), copertura
(ingressi veri di W3.2 dal 2021 anticipati da un avviso dello stesso lato), anticipo medio in ore rispetto a domenica 24:00 UTC.
Scelta preregistrata: la variante con la copertura più alta fra quelle con precisione ≥ 70% e ≤ 2 avvisi/mese per asset;
parità → la più tardiva. Se nessuna: FD se precisione ≥ 80%; altrimenti l'avviso NON si attiva.

## Avviso 2 · "Stop vicino" (4 varianti)
Livello sorvegliato = quello del controllo orario del tool (weekly.check_intraday): trailing/stop di simulate sui dati giornalieri
fino a ieri; con ingresso in sospeso lo stop del piano corretto con l'apertura − 2,5 ATRw. Condizione: chiusura oraria dal lato
giusto e a distanza ≤ X% dal livello, X ∈ {0,5; 1; 1,5; 2}%. Pausa 12 ore per (posizione, livello arrotondato al dollaro).
Metriche: avvisi/mese (sul periodo intero e sui soli mesi con posizione), quota con stop toccato (minimo/massimo orario oltre il
livello valido in quell'ora) entro 24 e 72 ore.
Scelta: la X più grande con ≤ 4 avvisi/mese per asset sul periodo intero; se la quota toccata entro 72h è < 20% si dichiara
"poco informativo".

## Avviso 3 · "Movimento forte" (4 varianti + estensione dichiarata)
σ = deviazione standard dei rendimenti orari logaritmici delle 720 ore precedenti (30 giorni, candela corrente esclusa).
Evento 1h: |r1h| > k·σ; evento 4h: |r4h| > k·σ·√4 (finestra mobile di 4 candele). k ∈ {2; 2,5; 3; 3,5}. Pausa 6 ore per
asset/direzione, comune a 1h e 4h. Metriche: avvisi/mese (1h, 4h, unione), quota notturna.
Scelta: la k (unica per 1h e 4h, conteggio dell'unione) con media 2–6 avvisi/mese per asset su entrambi gli asset, più vicina a 4;
deve restare fra 1 e 8 negli ultimi 12 mesi. Se nessuna k della griglia scende a ≤ 6, estensione preregistrata k ∈ {4; 5; 6} con
la stessa regola (dichiarata come estensione).

## Avviso 4 · "Rottura di livello" (3 varianti)
Livelli: livelli.struttura sui dati giornalieri fino a ieri (le settimane incomplete sono escluse dalla funzione: niente dato
futuro), ricalcolati una volta al giorno; si guardano la resistenza più vicina sopra e il supporto più vicino sotto la chiusura
oraria precedente. Rottura confermata: C2 = due chiusure orarie consecutive oltre il livello; M03 = una chiusura oltre il livello
± 0,3 × ATR giornaliero (livelli.atr, dati fino a ieri); C2oM = la prima delle due. Pausa 120 ore per (livello, direzione).
Metriche: avvisi/mese, quota di rientri (una chiusura oraria di nuovo dal lato di partenza entro 5 giorni = 120 ore).
Scelta: la variante con la quota di rientri più bassa fra quelle con ≤ 4 avvisi/mese per asset; se tutte hanno rientri > 50%
l'avviso si dichiara "solo contesto" (nessun valore di conferma).

## Regola anti-rumore globale
Con le soglie scelte: avvisi per giorno di calendario italiano (per asset e totali), giorni con > 4 avvisi, effetto della notte
silenziosa (avvisi 23–07 posticipati alle 07:00 in un solo messaggio raggruppato): messaggi prima/dopo e giorni con > 4 messaggi.

## Robustezza descrittiva
Tutte le metriche anche per 2021–23 e 2024–oggi e per gli ultimi 12 mesi; stessi parametri su BTC ed ETH.
Nessun placebo sul profitto (non si misura profitto); come termine di paragone per "stop vicino" e "rottura" si riporta anche la
quota base (ora casuale con posizione aperta: stop toccato entro 24/72h; tocco casuale di un livello: rientro) quando calcolabile.
