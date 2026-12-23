# STATO · Revisione della sezione Opzioni · 23/12/2026
Richiesta: ciclo di revisione, riferimento Deribit metrics/options. **Fase 1 (lettura) finita, nulla modificato. Si attende l'ok per l'anteprima.**

**Difetti, in ordine:** 1) manca il costo delle opzioni (volatilità implicita 67,5, più alta del 95% dei giorni dell'ultimo anno; storica 66,8); 2) «put/call 0,59: prevale chi punta al rialzo» è sbagliato: l'open interest non dice chi compra o vende;
3) testi vecchi: «non rende più di W3.2», «sulla carta», conto da 10.000 $, confronto con «W3.2 a metà»; 4) grafico degli strike solo per la prossima scadenza e solo ±20%: restano fuori massimo dolore (60.000) e muro call (80.000);
5) quando si è fuori non mostra il contratto pronto; 6) dati una volta al giorno (ogni 4 ore sotto scadenza) senza dirlo in alto; 7) nomi grezzi dei contratti, etichette tagliate a destra; 8) il +27,8% è sulla metà BTC, non sul conto da 60.000 $.
**Proposta:** costo delle opzioni; contratto pronto call e put; se BTC fa ±5/10%; strike con scelta della scadenza; scadenze; volumi 24 ore e contratti anomali; ETH solo come dati; aggiornamento a ogni giro. Fuori: GEX, grafici ripetuti di Deribit.
**Decisioni da chiedere:** anteprima sì/no; ETH come dati; borsa usata (OKX o Deribit).
Poi: anteprima → ok → test, suite, render 400/1280 → pubblicazione → verifica.

Collegati: quants.md (Lezione 170, 0/5) e Popeye (Lezione 171, 0/10, ipotesi P5 a 4 ore: sulla carta solo se l'utente lo chiede).

## 23/12/2026 · anteprima della nuova sezione (non pubblicata)
- Fatto sul ramo di lavoro: `radar/opzioni_mercato.py` (Deribit, BTC ed ETH a ogni giro: costo, scambi 24 ore, tutte le scadenze), «contratto
  pronto» call/put con tabella ±5/±10% in `radar/opzioni.py` (`pronto`, `mosse`), pagina rifatta, `tests/test_opzioni_mercato.py` (verdi).
- Scelte dichiarate: ETH solo da leggere, contratti OKX, % sul conto intero (60.000 $). Le 7 regole, il registro e W3.2 non cambiano.
- Ok dell'utente il 23/12 («Pubblica Opzioni»). Mercato in un file a parte (`opzioni.js`, `opzioni.json`), test adeguati, suite completa verde
  (2.043), render 400/1280 px chiaro e scuro senza errori. Pubblicata sul ramo del sito con 4e419ad, giro 51320339127.
- Verificata sul sito il 23/12 alle 11:27 UTC: giro riuscito, dati nuovi, BTC/ETH, scadenze e popup a 400 e 1280 px senza errori. Lavoro chiuso.
