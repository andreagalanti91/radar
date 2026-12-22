# Revisione critica di W3.2 · 22/12/2026
Dati al 21/12/2026. Diagnosi con `revisione.py` (uscita: `revisione.txt`); percorso dal vivo esaminato da un revisore separato, punti A3–A5 ricontrollati dalla sessione.
**A3, A4 e A5 corretti sul ramo il 22/12/2026** su richiesta dell'utente (sezione D), non ancora pubblicati. Il resto è da decidere con l'utente.

## A. Difetti
| # | Difetto | Gravità | Prova |
|---|---|---|---|
| A1 | **L'uscita che ha fatto il 74% del guadagno è inattiva.** 8 uscite per distribuzione valgono il 74% del rendimento logaritmico dal 2018; l'ultima è dell'11/03/2024. La soglia è funding a 7 giorni > 0,0009; il massimo del 2025 è 0,00030 e del 2026 0,00028. | alta: aspettative | senza quell'uscita, dal 2021: **60.182 $** invece di 102.310, calo −24,6% invece di −21,1%; dal 2018: 153.563 $ invece di 292.812, calo −45,4% |
| A2 | **Il numero ufficiale è il giorno più fortunato.** La domenica è la migliore dei 7 giorni di chiusura (già noto, lezioni 94 e 134; qui aggiornato). | alta: aspettative | dal 2021: mediana dei 7 giorni 81.488 $, minimo 49.377 $, calo peggiore −39,4% |
| A3 | **Uno stop può restare senza sorveglianza con «Sistema ok».** Un errore dentro `weekly_alerts` si scrive solo nel log (`radar/cli.py:109`, `:389`). | alta: esecuzione | guasto simulato: con lo stop di ETH toccato arriva «nessuna azione» |
| A4 | **Short: il modello guarda lo spot, l'ordine sta sul perp.** | media | 14/01/2023, stop 21.332,5: massimo spot 21.258, perp 21.544. L'ordine reale sarebbe scattato, il modello no (circa 490 $ su 30.000 $). 1 caso su 10 short |
| A5 | **Un'uscita retroattiva di oltre 7 giorni non viene comunicata** (`radar/weekly.py:513-522`), e il rientro arriva come nuovo ingresso. | media, rara | funding di ETH alterato: chi è già short rischia di raddoppiare |
| A6 | Un flusso vuoto spegne i segnali in silenzio (i controlli guardano le date, non i valori). | bassa, rara | buco simulato al 04/11: lo short BTC del 15/11 sparisce senza avviso |
| A7 | `provlog` tratta il funding Coinalyze come provvisorio (righe aperte fino a gennaio); trade annullato dopo l'ingresso senza messaggio di ritiro. | bassa | simulati |

## B. Che cosa regge
- L'alfa rispetto a BTC è +38 ± 12 punti l'anno dal 2018 (t 3,3) e regge anche nel 2024–26 (+41 ± 18, t 2,3). Non è corretta per le molte versioni provate negli anni: è una stima generosa.
- Le stesse posizioni spostate nel tempo fanno altrettanto solo nello 0,7% dei casi.
- Dal 12/03/2024, quindi **senza** uscite per distribuzione: W3.2 +31,8% l'anno, calo −21,1%; BTC −15,3% l'anno, calo −65,4%. 5 operazioni chiuse.
- La soglia di distribuzione è stabile fra 0,0005 e 0,0010: il problema è il livello del mercato, non la taratura.
- Decisioni dal vivo e backtest usano gli stessi dati; nessun dato riscritto dopo il 24/11.

## C. Attesa onesta
Finché il funding resta ai livelli del 2025–26, il riferimento per W3.2 su BTC dal 2021 è circa **60.000 $** su 10.000 $, non 102.000 $; il calo da mettere in conto è −25%, fino a −39% nel
giorno di chiusura peggiore. Abbassare la soglia per farla scattare di nuovo **non è verificabile**: dopo marzo 2024 ci sono 3 long chiusi.

## D. Correzioni A3, A4, A5 (22/12/2026, pubblicate alle 07:32 UTC)
Segnali, uscite, stop e storico di W3.2 **non cambiano**: `evaluate` e curva del capitale di BTC ed ETH identici prima e dopo (impronta uguale). Test: `tests/test_avvisi_dal_vivo.py`,
rossi prima e verdi dopo; suite completa verde. I numeri di riga citati nella tabella A sono quelli di prima della correzione.

- **A3.** Invio degli avvisi e controllo dello stop sono isolati: se uno si rompe l'altro gira. L'errore si dice subito su Telegram, una volta al giorno, e toglie «Sistema ok»; vale anche per
  un singolo messaggio che non si compone. Allarme strategia e controlli di coerenza rotti compaiono nella riga di salute del riepilogo, senza messaggi in più.
- **A4.** Per gli short il controllo orario legge anche il perpetuo OKX. Se il livello lo tocca solo il perpetuo arriva «Stop toccato sul perpetuo: controlla l'ordine»: l'ordine può essere
  scattato, ma per W3.2 la posizione resta aperta. Dal 2021, sui massimi giornalieri dei futures Binance: 1 caso su 10 short (BTC 1 su 5, ETH 0 su 5). OKX non raggiungibile = solo spot,
  detto nel riepilogo. Il messaggio d'ingresso short consiglia di attivare lo stop sul prezzo indice o mark: è un ragionamento (più vicini allo spot), non un risultato misurato; il 14/01/2023
  anche il mark (21.361) superò lo stop.
- **A5.** L'uscita retroattiva della posizione che l'utente aveva in corso si comunica anche oltre i 7 giorni, e resta in sospeso finché Telegram non conferma. Il messaggio della posizione
  nuova avverte di non raddoppiare, o di chiudere prima quella vecchia se il lato è opposto. Primo avvio, stato perso e uscite già annunciate restano silenziosi.
- **Limite noto.** «Stop vicino» (`radar/avvisi_mercato.py`) guarda ancora il solo spot: può arrivare anche dopo un tocco del solo perpetuo.
- **Pubblicazione.** Commit 066ed6b sul ramo del sito, giro 51000305263 riuscito: stop di BTC ed ETH controllati, nessun invio fallito; sito aggiornato (giro 07:29 UTC),
  0 errori JS e 0 sforo a 400 e 1280 px sulla schermata d'accesso (le pagine interne richiedono l'accesso e il loro codice non è cambiato).
