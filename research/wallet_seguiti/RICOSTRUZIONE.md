# Wallet seguiti · ricostruzione delle operazioni · Wallet 1

Indirizzo `0x2fcb6898d5a0623de19c3691904927685014c4d8` · dati raccolti il 04/12/2026 · fonte: API pubblica di Hyperliquid
(`POST https://api.hyperliquid.xyz/info`), nessuna lettura di Hyperdash. Codice: `radar/seguiti.py`; test: `tests/test_seguiti.py`.
Questa nota descrive solo raccolta e ricostruzione: nessuna analisi del comportamento.

## Copertura
- Esecuzioni: **26.682**, dal **19/11/2025 11:58 UTC** al 03/12/2026 08:37 UTC (ultima esecuzione), tutte su contratti perpetui
  (dex principale e dex `xyz`); nessuna esecuzione spot nel periodo.
- Come ci si arriva: `userFills` dà solo le ultime 2.000 (dal 28/08/2026); `userFillsByTime`, sfogliato in avanti da zero a pagine
  di 2.000, ne dà 26.682. Il limite di "10.000 esecuzioni più recenti" quindi non è quello che ferma la raccolta: prima del
  19/11/2025 l'API non restituisce nulla per questo indirizzo (verificato chiedendo l'intervallo precedente). Il motivo non è noto.
- Il conto esiste dal 15/03/2025 (primo deposito). Volume delle esecuzioni raccolte 191,2 M$ contro 286,7 M$ di volume perp
  totale dichiarato da `portfolio`: **circa un terzo dell'attività (95,5 M$, marzo–novembre 2025) non è visibile**.
- Da qui in avanti lo storico cresce: ogni giro unisce le esecuzioni nuove a quelle salvate (chiave `tid`), quindi non dipende più
  da quanto l'API conserva.
- Funding: 15.343 voci dal 19/11/2025; orarie per gli ultimi mesi, già sommate per giorno dall'API per i mesi precedenti.
- Flussi: 25 voci dal 15/03/2025 (tutta la storia). Storia del conto: 117 punti giornalieri, radi oltre l'ultimo mese (uno a settimana).

## Operazioni
- **126 operazioni** su 60 monete: 105 chiuse, 21 aperte.
  - 108 con inizio visibile (96 chiuse, 12 aperte);
  - 15 con inizio non visibile (9 chiuse, 6 aperte): posizione già aperta alla prima esecuzione disponibile; prezzo d'ingresso
    ricavato dal prezzo di carico implicito nella prima riduzione (`px ∓ closedPnl/quantità`) o, se mai ridotte, dallo stato del conto;
  - 3 aperte senza alcuna esecuzione (ICP, STBL, UNI): short aperti prima del 19/11/2025 e mai toccati; quantità e ingresso vengono
    da `clearinghouseState`, la data di apertura è ignota.
- 16 inversioni nella stessa esecuzione (long → short o viceversa), trattate come chiusura + nuova apertura.
- 3 operazioni chiuse d'ufficio per ritiro del contratto (`regolamento`: USTC, ZEREBRO, IP).
- 3 operazioni con esecuzioni in cui l'API indica questo wallet come liquidato (20 esecuzioni in tutto), campo `chiusura_forzata`:
  - `liquidazione` (in perdita): WLFI 24/11/2025 (−565 $ sulle esecuzioni forzate) e xyz:MU 01/06/2026 (−3.820 $);
  - `incerta`: LIT 30/06/2026. Le esecuzioni forzate sono in guadagno (+1.446 $) e cadono il giorno dopo il regolamento di IP:
    non è una liquidazione per margine insufficiente accertabile, il tipo di chiusura non si può stabilire dai dati
    (`liquidazione_incerta: true`; la chiave `liquidazione` resta per compatibilità).
  Altre 138 esecuzioni portano il segno di liquidazione ma il liquidato è la controparte: non segnano l'operazione.
- 2 operazioni-polvere (`polvere: true`, esposizione massima sotto 100 $: due residui su BTC da 15,46 $ e 0,86 $ lasciati da
  inversioni). Restano nell'elenco e nelle somme; senza di esse le chiuse sono 103 (`n_chiuse_senza_polvere`), le aperte 21.
- Tabella completa: `research/wallet_seguiti/operazioni_2fcb.csv` (una riga per operazione; comprende le colonne `regolamento`,
  `liquidazione`, `liquidazione_incerta`, `chiusura_forzata`, `polvere`, `senza_esecuzioni`, `ingresso_stimato`).

## Flussi (tutta la storia, dal 15/03/2025)
| Voce | $ |
|---|---|
| Depositi veri (`depositi_esterni`) | +2.844.601 |
| Ricevuti da altri indirizzi Hyperliquid (`ricevuti_da_indirizzi`) | +2.143.396 |
| Prelievi veri (`prelievi_esterni`) | −4.880.515 |
| Inviati verso HyperEVM (`inviati_hyperevm`) | −3.000.000 |
| Netto esterno | −2.892.519 |

Le chiavi precedenti `depositi` (4.987.997) e `prelievi` (−7.880.515) restano e sommano tutte le entrate e tutte le uscite esterne.

## Controlli di quadratura (giro del 04/12/2026)
| Controllo | Esito |
|---|---|
| Posizione ricostruita = posizione di `clearinghouseState`, moneta per moneta | **Coincide su 18 monete su 18** con esecuzioni. Le altre 3 posizioni dello stato (ICP, STBL, UNI) non hanno esecuzioni disponibili: sono spiegate, non ricostruite. |
| Continuità: la posizione di partenza di ogni esecuzione è quella d'arrivo della precedente | **0 salti** su 26.682 esecuzioni: dal 19/11/2025 non manca nulla. |
| Somma di `closedPnl`: operazioni contro esecuzioni | 3.030.388,69 contro 3.030.388,68: **scarto 0,01 $** (arrotondamenti). |
| Commissioni: operazioni contro esecuzioni | 27.380,39 contro 27.380,39: **scarto 0**. |
| Funding: attribuito alle operazioni contro totale | −107.461,86 contro −107.461,99: **scarto 0,13 $** (arrotondamenti); non attribuito 0. |
| Aggiornamento incrementale: secondo giro subito dopo il primo | Nessuna esecuzione doppia, funding per operazione identico. |

### Confronto con la storia del conto (`portfolio`)
| Voce | $ |
|---|---|
| Risultato chiuso (somma `closedPnl`) | +3.030.389 |
| Commissioni | −27.380 |
| Funding | −107.462 |
| **Ricostruito, netto realizzato** | **+2.895.546** |
| Non realizzato sulle posizioni aperte oggi | +301.450 |
| Ricostruito, con le posizioni aperte | +3.196.996 |
| `portfolio` perp: risultato dal 19/11/2025 a oggi (5.236.174 oggi − 1.929.919 stimato all'inizio) | +3.306.255 |
| **Scarto** | **−109.258** (3,3% del risultato del periodo) |

Lo scarto non è chiuso al dollaro e non può esserlo con questi dati. Le cause, in ordine di peso:
1. **Non realizzato all'inizio della copertura.** La storia del conto comprende il non realizzato; la ricostruzione conosce quello
   di oggi ma non quello delle posizioni già aperte il 19/11/2025. La stima fatta sulle 15 operazioni con inizio non visibile
   (+36.178 $, misurata alla prima esecuzione di ciascuna e non all'istante iniziale) è grossolana e, applicata, porterebbe lo
   scarto a −145.436 $: per questo è riportata a parte e non usata per "far tornare" il conto.
2. **Punto di partenza interpolato.** `portfolio` dà un punto a settimana per quel periodo: 2.300.140 $ il 12/11/2025 e 1.902.557 $
   il 19/11/2025 alle 23:36; il valore alle 11:58 del 19/11 è interpolato. In quella settimana il risultato si è mosso di 400.000 $ e
   fra un punto settimanale e l'altro la differenza fra storia del conto e realizzato (cioè il non realizzato) oscilla spesso di
   ±200.000–500.000 $: un errore di 100.000 $ sul punto di partenza è dentro questa incertezza.
3. Le tre posizioni senza esecuzioni (variazione del loro non realizzato dall'inizio: ignota, importi piccoli).
- Risultato totale del conto secondo `portfolio`: 5.527.962 $ (perp 5.236.174 $); di questi circa 1,93 M$ sono precedenti alla
  copertura e non ricostruibili. La differenza fra totale e perp (circa 292.000 $) è spot/staking, fuori dalla ricostruzione.

## Cosa NON si vede
- Tutto ciò che precede il 19/11/2025 11:58 UTC: esecuzioni, operazioni chiuse, funding (non richiesto prima di quella data).
  Per le 18 operazioni cominciate prima, apertura, durata, numero di aggiunte e dimensione massima valgono solo dal tratto visibile.
- Spot: nel periodo coperto non ci sono compravendite spot; quelle precedenti (es. i 533 UETH ricevuti ad agosto e novembre 2025
  e non più in saldo) non sono visibili. I saldi spot attuali sono nel JSON (`conto.saldi_spot`), senza valore in dollari dei token
  diversi da USDC. Lo staking (10.632,74 HYPE delegati) è riportato come quantità.
- Trasferimenti: si vedono depositi, prelievi e invii da/verso altri indirizzi su Hyperliquid, compresi 3 invii da 1.000.000 USDC
  verso HyperEVM (07/08/2026 due volte, 03/12/2026). Che cosa succede a quei fondi fuori da Hyperliquid non si vede, né se gli
  indirizzi di provenienza (`0x8daf…35c0`, `0x3671…e963`, `0x2077…e06a`) sono dello stesso proprietario.
- Sub-account e vault: `subAccounts` risponde vuoto e `userVaultEquities` vuoto per questo indirizzo; conti collegati non dichiarati
  non sono individuabili dall'API.
- Ordini: si vedono quelli in attesa adesso, non la storia di quelli inseriti e cancellati.

## Convenzioni e limiti della ricostruzione
- Operazione = da posizione zero a posizione zero sulla stessa moneta; si usa `startPosition` e il lato, non il testo di `dir`.
  `xyz:SILVER` e un'eventuale `SILVER` del dex principale sono monete diverse.
- `realizzato` = `closedPnl` (lordo commissioni); `netto` = realizzato − commissioni + funding; per le aperte il non realizzato è
  a parte (`non_realizzato`, `netto_con_aperto`). `netto_pct` = netto / `max_usd`.
- `max_usd` = massimo di (posizione dopo l'esecuzione × prezzo dell'esecuzione); per gli inizi non visibili anche quantità iniziale ×
  prezzo di carico ricavato. Non è il margine: il conto usa leva bassa e margine incrociato.
- `n_aggiunte` e `n_riduzioni` contano gli ordini (esecuzioni consecutive dello stesso ordine = un evento), non le singole esecuzioni.
- Eventi nel JSON: al massimo 24 per operazione; oltre, gli eventi vicini dello stesso verso sono fusi (`eventi_fusi`, 18 operazioni).
  I conteggi restano quelli veri; il dettaglio completo è nel file delle esecuzioni.
- Funding dei mesi passati: l'API lo dà sommato per giorno; la voce va all'operazione che copre la parte più lunga del giorno. Se
  nello stesso giorno si chiude un'operazione e se ne apre un'altra sulla stessa moneta, la ripartizione fra le due è approssimata
  (il totale non cambia).
- Conto unificato (`userAbstraction` = `unifiedAccount`): la garanzia dei perp è il saldo USDC spot. Osservato: la parte "impegnata"
  del saldo spot (851.000 $) coincide con il valore registrato sui dex perp (850.000 $), quindi le due cifre non si sommano. La leva
  effettiva è calcolata sul valore totale di `portfolio`; è riportata anche quella sul solo valore perp.
- File delle esecuzioni: 741 KB compresso (identificativi `tid` e `oid` non comprimibili). Viene riscritto solo quando arrivano
  esecuzioni nuove (stessi dati = stesso file, byte per byte).

## Aggiunte per l'interfaccia (secondo giro del 04/12/2026)
- `prezzi`: prezzo corrente (`allMids` del dex giusto, richiesta senza indirizzo) di ogni moneta in posizione o con ordini in attesa
  (33 monete); ogni ordine porta anche `prezzo_ora` e `distanza_pct` (positiva = ordine sopra il prezzo).
- `data/seguiti/elenco.json`: per ogni wallet un `riepilogo` (circa 1,2 KB) riscritto a ogni giro: valore del conto, esposizione,
  risultato visibile (realizzato netto + non realizzato), posizioni, ordini, copertura, serie corta del valore (30 punti).
- Le quadrature non cambiano: nessuna differenza di posizione, closedPnl e commissioni identici; funding e non realizzato si
  muovono solo perché è passata un'ora (funding −107.462,82 $, scarto con la storia del conto −109.258 $).

## Test
`python3 -m unittest tests.test_seguiti -q` → 28 test, OK (04/12/2026). Senza rete: apertura + aggiunte + chiusura, riduzione
parziale, inversione, inizio non visibile, posizione senza esecuzioni, salto per esecuzioni mancanti, stesso millisecondo, monete di
altri dex e spot, liquidazione propria/altrui, chiusura forzata incerta e regolamento (anche nel CSV), polvere, flussi separati, riepilogo
dell'elenco, prezzo corrente sugli ordini, funding (orario, giornaliero, incrementale), unione senza duplicati, file andata e
ritorno, ordini, flussi, serie giornaliera.
