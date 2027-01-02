# Revisione di W3.2 · gennaio 2027 · risultati
02/01/2027 · dati fino all'01/01/2027 (candele a 1 minuto fino al 30/11/2026) · piano: `PIANO.md` · tabelle complete: `risultati.txt`, `aggiornamento.txt`.
Solo diagnosi. Nessuna riga di queste griglie è una proposta: le operazioni chiuse sono 22 (BTC dal 2018) e 14 (ETH dal 2021).

## Conclusione
1. **Con 60.000 $ veri il primo problema è pratico.** I messaggi calcolano sempre gli importi su 30.000 $ per conto, qualunque cosa sia successa prima. Dopo uno stop pieno il rischio
   dell'operazione dopo è il 34% di quello che resta, non il 25%; dopo due è il 51%.
2. **L'attesa mostrata è troppo alta.** Senza l'uscita per distribuzione, ferma sui long da marzo 2024, 10.000 $ su BTC dal 2021 diventano 58.645 $, non 99.698 $. E la domenica resta il giorno
   di chiusura più fortunato.
3. **W3.2 restituisce molto guadagno.** Quando non esce per distribuzione, le operazioni arrivate ad almeno +10% restituiscono in mediana il 70% del massimo raggiunto.
4. **Uno stop stretto costa più di quanto protegge.** A −5, −8 o −10% della quota il risultato dal 2021 scende del 32–54% su BTC e del 18–41% su ETH. A −15 e −20% lo storico non decide.
5. **Basta un giorno di dati vuoto per spegnere i segnali** per due settimane, con «Sistema ok» nel riepilogo. Nei dati salvati non è mai successo, ma niente lo segnalerebbe.

## Parole usate
- **Quota**: il capitale del conto di quell'asset nel momento dell'ingresso (30.000 $ all'avvio). Perdita sulla quota = movimento contrario del prezzo × esposizione.
- **Stop iniziale**: livello fisso a 2,5 ATR settimanali dalla chiusura del segnale. **Trailing**: stessa distanza dalla miglior chiusura giornaliera; si sposta solo a favore.
- **Calo**: massima discesa del conto dal suo punto più alto, sulle chiusure giornaliere.

## A. Che cosa è cambiato dal 22/12
Riproduzione esatta: con i dati tagliati al 21/12 escono le stesse 54 righe del 22/12, zero differenze. Con i dati di oggi nessuna operazione nuova; cambia solo il prezzo.

| 10.000 $ | al 21/12 | oggi |
|---|---|---|
| BTC dal 2018 | 292.812 | 285.335 (calo −37,3%) |
| BTC dal 2021 | 102.310 | 99.698 (calo −21,1%) |
| BTC dal 2021 senza distribuzione sui long | 60.182 | 58.645 (calo −24,6%) |
| BTC dal 2021, mediana dei 7 giorni di chiusura | 81.488 | 79.383 |
| ETH dal 2021 | 42.162 | 41.381 (calo −27,5%) |

## B1. Guadagno restituito
| Motivo d'uscita (BTC dal 2018 + ETH dal 2021) | Operazioni | Massimo medio | Finale medio | Restituito |
|---|---|---|---|---|
| distribuzione | 13 | +39,9% | +35,0% | 4,9 punti |
| trailing | 12 | +32,4% | +8,8% | 23,6 punti |
| chiusura oltre la media a 21 settimane | 11 | +12,6% | −1,2% | 13,8 punti |

- Tre operazioni arrivate oltre +10% sono finite in perdita: BTC 08/2026 (da +11,2 a −4,1), ETH 11/2024 (da +20,4 a −5,7), ETH 08/2026 (da +11,5 a −7,4).
- **Posizioni aperte del modello** (importi su 30.000 $; chi parte ora non le ha): se scattasse lo stop di oggi, lo short BTC passerebbe da +27,1% a +7,2% (−5.958 $) e quello ETH da +22,3% a +4,5% (−5.343 $).
- **Si può dire:** quasi tutto il guadagno tenuto veniva dalla distribuzione. **Non si può dire** che una presa di profitto risolva: le lezioni 73, 139 e 141 l'hanno già respinta sui long.

## B2. Quando conviene lo stop
**Lo stop iniziale, fermo al suo livello, non è mai scattato**: 0 volte su 36. Toglierlo lascia i numeri identici, perché dal primo giorno il trailing sta quasi nello stesso punto. Le uscite per
trailing sono 12, di cui 3 in perdita: BTC 01/2018 (−25,1%, in pratica uno stop pieno), ETH 06/2024 (−21,4%), ETH 11/2024 (−5,7%). Dal 2021 nessuno stop pieno.

Operazioni chiuse che hanno toccato una perdita, e come sono finite (BTC dal 2018 + ETH dal 2021):

| Perdita toccata | Quante | Finite in guadagno | Uscire lì, senza rientri: effetto sul finale |
|---|---|---|---|
| −3% | 20 | 9 | −77% |
| −5% | 18 | 8 | −83% |
| −8% | 10 | 4 | −53% |
| −10% | 8 | 4 | −57% |
| −15% | 3 | 0 | +26% |
| −20% | 2 | 0 | +8% |
| −25% | 0 | – | – |

Soglie misurate sul prezzo, prima dei costi: l'operazione del 2018 finisce a −25,1% con i costi ma sul prezzo si ferma appena sopra −25%. Strategia intera, con i rientri (finale e calo):

| Regola | BTC dal 2018 | BTC dal 2021 | ETH dal 2021 |
|---|---|---|---|
| **W3.2** | 285.335 · −37,3% | 99.698 · −21,1% | 41.381 · −27,5% |
| senza stop iniziale | 285.335 · −37,3% | 99.698 · −21,1% | 41.381 · −27,5% |
| nessuno stop finché è in perdita | 263.940 · −37,3% | 99.698 · −21,1% | 38.362 · −31,9% |
| senza trailing | 192.665 · −52,3% | 93.485 · −22,8% | 35.243 · −31,9% |
| senza nessuno dei due | 178.841 · −52,3% | 93.485 · −22,8% | 35.243 · −31,9% |
| fisso −5% + trailing | 140.259 · −39,8% | 45.902 · −31,0% | 24.455 · −30,8% |
| fisso −8% + trailing | 179.778 · −44,8% | 67.921 · −30,2% | 29.832 · −39,4% |
| fisso −10% + trailing | 165.189 · −42,2% | 63.583 · −34,6% | 33.860 · −26,5% |
| fisso −15% + trailing | 265.501 · −39,3% | 99.698 · −21,1% | 44.627 · −23,4% |
| fisso −20% + trailing | 304.072 · −37,3% | 99.698 · −21,1% | 42.000 · −26,4% |

Le righe «fisso senza trailing» e la storia senza distribuzione sono in `risultati.txt`: i fissi senza trailing sono peggiori quasi ovunque.
- **Si può dire:** sotto −10% lo stop taglia operazioni che poi si riprendono (4 su 8) e di solito aumenta anche il calo del conto. Il trailing invece serve.
- **Non si può dire** che −15 o −20% siano meglio: la differenza viene da un'operazione su ETH e da una o tre su BTC, tutte prima del 2021.

## B3. Quanta perdita scegliere
Conto unico 60.000 $ (BTC + ETH dal 2021). La terza e la quarta colonna sono la storia piena, le ultime due quella senza distribuzione, oggi più vicina alla realtà.

| Rischio allo stop | Persi se scattano insieme i due stop iniziali | CAGR | Calo massimo | CAGR senza distr. | Calo senza distr. (in $ su 60.000) |
|---|---|---|---|---|---|
| 5% | 3.056 $ | 8,2% | −5,0% | 6,4% | −9,0% (5.418 $) |
| 7,5% | 4.584 $ | 12,4% | −7,3% | 9,6% | −12,6% (7.575 $) |
| 10% | 6.112 $ | 16,6% | −9,4% | 12,7% | −15,8% (9.476 $) |
| 15% | 9.168 $ | 25,1% | −13,4% | 18,9% | −21,2% (12.711 $) |
| 20% | 12.203 $ | 32,8% | −16,9% | 24,5% | −25,4% (15.237 $) |
| **25% (W3.2)** | **15.202 $** | 38,5% | −20,2% | 28,4% | −27,8% (16.657 $) |

- Serie peggiore di perdite di fila al 25%: BTC −27,5% (2 operazioni del 2018), ETH −25,9% (2 operazioni, 2024).
- **Si può dire:** rendimento e calo salgono insieme; il loro rapporto cambia poco (da 1,65 a 1,91; senza distribuzione da 0,71 a 1,02). È una scelta di quanto si sopporta, non di efficienza.
- **Non si può dire** che −28% sia il fondo: il calo dello storico è misurato senza nemmeno uno stop pieno dal 2021, e negli altri giorni di chiusura su BTC arriva a −39,4%.

## B4. Esecuzione a mano (fino al 30/11/2026)
| Caso | BTC | ETH | Insieme, 60.000 $ diventano |
|---|---|---|---|
| tutto puntuale | 85.186 | 39.813 | 374.998 |
| ingressi e uscite del lunedì +6 h | −6,6% | −15,1% | 340.075 |
| +12 h | −7,2% | −14,0% | 339.849 |
| +24 h | −14,2% | −5,9% | 331.665 |
| +48 h | −27,8% | −13,5% | 287.866 |
| +7 giorni | −60,4% | −46,6% | 165.006 |
| +8 h su tutto, stop come ordine (caso realistico) | −3,1% | −9,2% | 356.089 |
| nessun ordine, avviso letto dopo 1 / 8 / 24 h | +9,2 / +3,6 / −1,4% | +5,6 / +8,2 / +7,1% | 405.133 / 394.090 / 379.964 |

- Un ritardo di ore costa qualche punto con segno irregolare (rumore, lezione 141: ±15%); un ritardo di giorni distrugge il risultato.
- L'avviso al posto dell'ordine appare migliore soprattutto per il rimbalzo del 10/10/2025 (+9,4 punti su BTC, +5,7 su ETH). Il caso peggiore è −6,6 punti (BTC 08/2026). **Non è un motivo per togliere l'ordine.**
- Spostare lo stop fino a 24 ore dopo non ha mai cambiato un'uscita: al tocco il livello era fermo da almeno 2 giorni in tutti i 9 casi.
- **Scivolamento vero:** lo storico mette 0,10%. Nel minuto del tocco il prezzo ha chiuso fino a 3,1% oltre il livello (BTC 17/08/2023) e 1,0% (ETH 19/08/2026).
- Costi e scivolamento ×2: −4% (BTC e ETH dal 2021); ×4: −11%. Funding: gli short hanno incassato 3,3 punti di quota in tutto su BTC e 1,3 su ETH. Con i long sul perpetuo invece che in spot il finale
  BTC scenderebbe da 99.698 a 77.749 $, ETH da 41.381 a 33.985 $.

## B5. Dipendenza dai dati
W3.2 usa **una sola borsa** per il flusso, Binance: non c'è un insieme da cui togliere qualcosa. Domeniche dal 2021: 313 per asset.

| Guasto | BTC: ingressi persi / falsi / uscite perse | ETH |
|---|---|---|
| perpetuo fermo da 3 giorni | 0 di 14 / 3 / 0 | 1 di 15 / 2 / 0 |
| fermo da 7 giorni | 4 / 3 / 2 | 7 / 2 / 2 |
| fermo da 30 giorni | 14 / 0 / 4 | 15 / 0 / 5 |
| **un solo giorno vuoto, 8–15 giorni prima** | **14 / 0 / 4** | **15 / 0 / 5** |
| funding fermo da 7 giorni | 0 / 0 / 3 | 0 / 0 / 5 |

- Che cosa fa il codice: il flusso è una somma a 14 giorni, quindi un giorno vuoto lo annulla per due settimane. Se nella settimana resta un valore valido, `weekly_bars` lo riusa anche se ha 6–7 giorni.
- Altra borsa dal 07/2021: con Bybit ETH scende da 22.819 a 16.595 $, con OKX a 10.457 $ (calo −58,8%). BTC regge (49.721–61.094 contro 55.971 $). Coinalyze/Binance dà lo stesso identico risultato.
- Prezzo di un'altra fonte (Coinbase, perpetuo Binance): zero decisioni diverse.
- **Non si può dire** quanto spesso capiterà: nei file salvati non manca nessun giorno.

## B6. Quanto manca al bordo
- Operazioni entrate con almeno una condizione superata per meno di 0,10 deviazioni: **8 su 23 su BTC, 7 su 15 su ETH**, pari al 27% e al 25% del guadagno.
- Se quelle domeniche fossero andate dall'altra parte, con ingresso alla prima domenica utile dopo: BTC 159.261 invece di 285.335 $, ETH 24.981 invece di 41.381 $.
- Specchio: 15 ingressi mancati per altrettanto poco su BTC, 12 su ETH. Il bordo toglie e aggiunge.
- La condizione più stretta è di solito la media a 40 settimane, non il flusso. La soglia 0,10 è arbitraria.

## B7. BTC ed ETH insieme
- Insieme in posizione il 36% dei giorni; di questi il 96% nello stesso verso. Correlazione 0,37, che sale a 0,58 quando sono entrambi dentro.
- Se i due stop del giorno scattano insieme: perdita mediana 16,1% del conto unico, peggiore 25,0%. È successo una volta nello stesso giorno (10/10/2025) e una a un giorno di distanza (agosto 2026), sempre in guadagno.
- Dal 2021: solo BTC 46,7% l'anno con calo −21,1%; metà e metà 38,5% con −20,2%. Senza distribuzione: 34,3% con −24,6% contro 28,4% con −27,8%. **ETH ha tolto rendimento e non ha ridotto il calo in modo utile.**
  È uno storico solo: non prova che continui.

## B8. Partenza nel 2027
Entrando solo quando W3.2 apre un'operazione nuova. Finestre indipendenti: circa 12 a 6 mesi, **6 a 12 mesi**; le percentuali valgono poco.

| | 6 mesi | 12 mesi | 12 mesi senza distribuzione |
|---|---|---|---|
| avvii in perdita | 13,6% | 3,2% | 7,8% |
| peggiore | −7.878 $ | −7.003 $ | −4.317 $ |
| mediana | +7.169 $ | +12.412 $ | +12.945 $ |

- **Quel 3% è della domenica.** Fuori piano, stessa prova con la settimana chiusa in ognuno dei 7 giorni: avvii in perdita a 12 mesi in media 14% (19% senza distribuzione), fino al 26%; minimo toccato −14.598 $.
- Attesa del primo ingresso: mediana 51 giorni, 90° percentile 127. Partendo come oggi, con W3.2 già dentro su entrambi: 70 e 198 giorni.
- Entrare oggi a operazione iniziata non è un segnale: domenica 27/12 le condizioni d'ingresso erano false su entrambi.

## B9. Difetti riproducibili (`b9.py`, codice vero, Telegram finto)
A3, A4 e A5 del 22/12 sono corretti. **A6 e A7 sono ancora aperti.**

| # | Difetto | Dove | Prova |
|---|---|---|---|
| N1 | Importi sempre su 30.000 $, mai sul conto vero | `radar/weekly.py` `asset_capital`; `radar/journal.py` `capital_of` | dopo −7.500 $ nel diario il piano resta 29.153 $ su un conto di 22.500 $: lo short a margine pieno non è nemmeno possibile. Dal 2021: 423.237 $ reinvestendo, 194.937 $ seguendo i messaggi |
| A6 | Riga vuota del perpetuo o del funding: segnale perso in silenzio | `radar/weekly.py` `weekly_bars`; `radar/coherence.py` `gaps`; `radar/data.py` `stale_sources` | short BTC del 15/11/2026: sparisce, zero messaggi, «✅ Sistema ok»; la pagina mostra −0,928 mentre la decisione usa «mancante». Uscita del 10/03/2024 persa con il funding vuoto |
| A6-bis | Archivio Binance fermo: la riserva OKX non basta, perché la stima degli acquisti sta sullo stesso archivio | `radar/features.py` `build_features` | si decide con un flusso di giorni prima; il messaggio parla di «decisioni possibili in ritardo», ma la decisione viene presa |
| N2 | «Chiudi lunedì» e «Stop toccato» partono una volta sola; promemoria d'uscita spenti | `radar/conferme.py` `USCITE = False` | 12 ore senza conferma: 0 promemoria. Uscite in ritardo di 7 giorni: −11% su BTC, −26% su ETH |
| N3 | Se il radar si ferma, nessun avviso | `.github/workflows/daily.yml`, `liqsnap.yml` | 4 avvisi tecnici su 4 spenti (scelta dell'utente del 12/12); resta solo il riepilogo «Oggi» che non arriva. Finora: 296 giri, intervallo massimo 2 ore |
| A7 | Operazione cancellata dai dati rivisti dopo l'ingresso: nessun «annullata», e lo stop non è più sorvegliato | `radar/weekly.py` `pending_events`, `check_intraday` | arriva solo «storico W3.2 riscritto · Nessuna azione automatica» |
| N4 | Uno stop pieno previsto dalle regole (25,2%) fa scattare «fuori dal backtest» | `radar/limiti.py` `LIMITS` | limiti: −25,1% BTC, −21,4% ETH. Gli allarmi seguono il modello anche per chi non è in posizione |
| N5 | «Lunedì ti confermo il prezzo»: arriva martedì | `radar/weekly.py` `format_event` | testo |
| N6 | Domenica mancante nei prezzi: la decisione salta | `radar/weekly.py` `simulate` | l'avviso del buco c'è, ma non dice che la decisione è saltata |

## Limiti di questo lavoro
- Poche operazioni, un solo percorso storico, regole scelte in anni di prove sugli stessi dati: tutti i numeri sono ottimisti.
- Imposte e interessi sulla liquidità non sono nei conti. Il funding di BTC prima di settembre 2019 manca e vale zero.
- B4 usa candele orarie: si entra e si esce all'apertura dell'ora. I ritardi sono uguali per tutte le operazioni, cosa che nella realtà non accade.
- B5 simula guasti mai avvenuti nei dati salvati: misura il danno, non la probabilità.
- Il funding del 01/01/2027 è di Coinalyze e non definitivo.
- L'aggiunta di B8 sui 7 giorni non era nel piano. Ho visto un riassunto di tre righe dell'altro esame in `stato/STATO-revisione-gen27.md`; non l'ho usato e non ho aperto i suoi file di esito.

## Testo proposto per RESEARCH.md
**Lezione (02/01/2027, research/revisione_gen27):** con l'uscita per distribuzione inattiva W3.2 tiene poco del guadagno (operazioni oltre +10%: restituito il 70% in mediana, contro il 6%). Lo stop iniziale non è mai
scattato su 36 operazioni; stop fissi a −5/−10% della quota tolgono il 32–54% del finale su BTC dal 2021, a −15/−20% decidono 1–3 operazioni. Gli importi dei messaggi non seguono il conto: dopo uno stop il rischio è il
34% del residuo. Un solo giorno vuoto nel perp spegne i segnali per due settimane senza avviso: controllare i valori, non solo le date.

## Rifare i conti
`python aggiornamento.py` (5 secondi) · `python tutto.py` (circa 2 minuti, 2 processi) con le librerie fissate e `ES_CACHE` sulle candele a 1 minuto.
