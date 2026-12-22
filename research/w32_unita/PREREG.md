# PREREG · W3.2 unita: BTC/ETH, opzioni e poche altcoin con requisiti · 22/12/2026

**Richiesta dell'utente:** unire W3.2, le opzioni e, «se funziona», una serie di altcoin con determinati requisiti da comprare o vendere (oggi lo fa a mano con lo Scanner).
**Vincoli suoi:** poche operazioni, poche perdite (ha appena accantonato `due_motori` per la troppa operatività). Committato con motore e test prima dei risultati. W3.2 dal vivo non cambia.

## Tre parti
1. **Nucleo:** W3.2 identica, conti BTC ed ETH in parti uguali.
2. **Opzioni:** le 7 regole in uso (`radar/opzioni.py`): a ogni segnale BTC una call o una put alla pari a circa 30 giorni, premio 5% del conto BTC, mai rinnovata. Per non usare leva W3.2 su BTC
   lavora con il 95% del conto. Risultati finali = prezzi veri Deribit (`storico_prezzi_veri.csv`, n. 10–22); la n. 23 è quella del registro (put 65.000 OKX 11/12, +8.338,62 $ su 1.480,94:
   ingresso ricostruito). Fra ingresso e uscita il valore giornaliero è Black-Scholes a volatilità d'ingresso: vale solo per il calo, non per il guadagno.
3. **Altcoin:** 15% del capitale, conto a parte, **al massimo 3 posizioni**, un terzo del conto ciascuna. Perpetui Binance con le delistate (`research/premi`), non la classifica di oggi.
   Ingresso solo quando la moneta riceve un **ingresso di W3.2** (motore invariato: dimensione con rischio 25% allo stop, stop, uscite). Volume mediano ≥ 50 M$. Nessuna sostituzione.
   Se i candidati superano i posti: prima il flusso più estremo nel verso (punteggio P3 di sabato). Costo aggiuntivo 0,1% per lato sotto 100 M$.

| Variante | Requisiti in più |
|---|---|
| S1 | nessuno (lo Scanner sulle monete liquide) |
| S2 | cancello: W3.2 su BTC in posizione, o in ingresso quel giorno, nello stesso verso |
| S3 | S2 + flusso nel miglior 20% delle monete ammesse per i long, nel peggior 20% per gli short |
| S4 | S3, solo short |

## Criteri delle altcoin (tutti; Holm m = 4) · dal 2021 al 30/11/2026
1. Risultato medio per operazione > 0 e migliore di **monete a caso** fra le ammesse, stesse date e stesso verso (2.000 estrazioni, senza stop, p Holm ≤ 0,05).
2. Conto altcoin in guadagno nel 2021–23, nel 2024–26 e senza le 2 operazioni migliori.
3. **Conviene più che lasciare quei soldi in W3.2:** nucleo 85% + altcoin 15% con Sharpe e CAGR/calo maggiori del nucleo al 100%.
4. Conto altcoin in guadagno in almeno 5 dei 7 giorni di chiusura.
5. Al massimo 15 operazioni l'anno e almeno 50% vincenti (requisito dell'utente).
**PASSA → da presentare all'utente per la carta.** Una sola variante entra nell'unione finale: quella che passa, altrimenti nessuna.

## Opzioni: come si legge
Dati già visti in `opzioni_studio` (niente batte le 7 regole): qui **non è una prova nuova**. Si dice «conviene unirle» se nucleo + opzioni ha CAGR/calo maggiore del nucleo in 2021–23 e 2024–26 (fino al
21/12/2026), e se senza le 2 opzioni migliori il finale resta almeno il 95% di quello del nucleo. Si riportano anche i risultati senza la n. 23, premio 2,5% e 10%, W3.2 con leva a pari calo.

## Già noto e attesa
Lezioni 110, 111, 123, 131, 157: W3.2 non si trasferisce alle altcoin, il cancello riduce i cali, i long sulle piccole perdono. Il flusso fra monete ha informazione (156, 161), ma su questi stessi dati.
S3 e S4 combinano cose già viste: un PASSA sarebbe comunque da confermare. **Probabilità attesa: 10–15% per la migliore altcoin, ~65% che le opzioni convengano.** Le operazioni saranno poche: potenza bassa.

## Deviazione 1 (22/12/2026, dopo la prima esecuzione, prima di rieseguire)
Nella prima esecuzione (nucleo 72.236 $, con opzioni 161.315 $) il conto ingrandiva ogni giorno la posizione di W3.2 con gli utili dell'opzione: nella realtà la quantità è ferma. Ora il capitale di W3.2 si fissa
ai suoi ingressi (test `test_quantita_ferma`). Il finale atteso è **più basso**. Criteri invariati; parte altcoin invariata. Aggiunte due righe descrittive: esiti dal singolo scambio vero (`b0r_prezzi_veri.csv`)
e premi del 15% più cari.

## Deviazione 2 (22/12/2026, dopo la revisione indipendente, prima di rieseguire)
Errore trovato dal revisore: il cancello considerava BTC in posizione anche nel giorno in cui W3.2 esce all'apertura (uscite ema e distribuzione) e ammetteva altcoin fuori regola (5 in S2, 8 in S3). Corretto
con `verso` e `test_verso`. Criteri invariati. Il revisore ha già visto che S2 corretta migliora (38.173 $, p 0,049 prima di Holm): il risultato si legge sapendolo. Limite dichiarato: i long altcoin usano il
motore di W3.2 com'è, cioè senza funding (li favorisce un poco).
