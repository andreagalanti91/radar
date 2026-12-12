# RISULTATI · ALC Ultimate su dati reali (research/alc)

PREREG e codice nel commit 283c8fc. Comandi eseguiti una sola volta, nell'ordine previsto: test (29 ok), onestà (PASSA, solo i
tempi cambiano in `onesta.txt`), backtest (22 minuti), lift (37 s), vicini (nessuna cella da verificare). **Nessuna deviazione.**
Binance perp 5m e 15m, BTC ed ETH; sviluppo 2021–2024, prova dal 01/01/2025 al 30/11/2026; commissioni 0,05% per lato.

## Verdetto

**Nessun blocco passa i criteri del file, su nessun asset e timeframe: 0 celle su 88.** I dati migliorati (OI reale, delta
taker reale, MMR Binance) non cambiano il verdetto. L'ALC resta **contesto visivo, non un segnale**. L'attesa a priori è
confermata, e il risultato è più netto del 46,9% dell'autore: la direzione indicata dal bias è **sbagliata più spesso che
giusta**.

## 1. La «% previsione» (precisione del bias, V0 originale)

Una previsione ogni 12 candele (orizzonte di 1 ora a 5m e di 3 ore a 15m), nessuna sovrapposizione; IC di Wilson al 95%.

| Asset | TF | Sviluppo 2021–24 | Prova 2025–26 |
| --- | --- | --- | --- |
| BTC | 5m | **48,3%** (47,5–49,0) · n 15.397 | **48,3%** (47,2–49,4) · n 7.903 |
| BTC | 15m | **47,7%** (46,3–49,1) · n 4.991 | **48,9%** (47,0–50,9) · n 2.467 |
| ETH | 5m | **47,9%** (47,1–48,7) · n 15.485 | **49,2%** (48,0–50,3) · n 7.623 |
| ETH | 15m | **47,5%** (46,1–48,8) · n 4.978 | **48,4%** (46,4–50,4) · n 2.371 |

- Soglia del file: 53% con almeno 100 previsioni indipendenti. Nessuna cella ci arriva; tutte stanno sotto il 50%.
- In sviluppo l'intervallo esclude il 50% in tutte e 4 le celle; in prova lo esclude solo BTC 5m.
- Invertire il segnale porterebbe al 51–52%: resterebbe sotto il 53%, non era preregistrato e non è proponibile.
- Le altre varianti stanno tutte fra il 46,4% e il 50,0%. La migliore è D2 (delta reale): 50,0% su BTC 5m e 49,8% su ETH 5m
  in sviluppo, ma solo 48,3% e 49,6% in prova.

## 2. Percorso contro scenario opposto (V0)

| Asset | TF | Sviluppo: target / opposto / Δ | Prova: target / opposto / Δ |
| --- | --- | --- | --- |
| BTC | 5m | 18,9% / 18,4% / +0,5 pt | 17,3% / 16,8% / +0,4 pt |
| BTC | 15m | 21,9% / 21,3% / +0,7 pt | 21,0% / 20,7% / +0,2 pt |
| ETH | 5m | 19,7% / 19,7% / 0,0 pt | 19,2% / 19,4% / −0,2 pt |
| ETH | 15m | 21,8% / 21,6% / +0,3 pt | 21,9% / 22,2% / −0,2 pt |

Il criterio chiede almeno +5 punti. Siamo fra 10.900 e 68.000 scenari e nessuna cella è significativa dopo Holm: il percorso
predittivo vale quanto lo scenario opposto.

## 3. Bounce Rate degli sweep contro la base (V0)

| Asset | TF | Sviluppo: BR / base / Δ | Prova: BR / base / Δ |
| --- | --- | --- | --- |
| BTC | 5m | 73,5% / 71,4% / +2,1 pt | 71,7% / 69,4% / +2,4 pt |
| BTC | 15m | 72,7% / 71,5% / +1,2 pt | 71,7% / 70,6% / +1,2 pt |
| ETH | 5m | 71,9% / 70,3% / +1,6 pt | 72,1% / 70,8% / +1,3 pt |
| ETH | 15m | 71,3% / 70,3% / +1,0 pt | 71,0% / 71,0% / 0,0 pt |

- Lo sweep stimato rimbalza un po' più della base: l'effetto è significativo con Holm in 7 celle su 8.
- Resta però a 1–2 punti, contro i ≥ 5 richiesti: non passa.
- Un BOUNCE al 70% è quasi tutto meccanico: 0,5 ATR in 5 candele.
- Il 3–9% degli sweep resta senza tocchi abbinati nella base ed è escluso.

## 4. Proiezioni in R (V0, nette di commissioni)

| Asset | TF | Sviluppo: n / R netto / R lordo | Prova: n / R netto / R lordo |
| --- | --- | --- | --- |
| BTC | 5m | 22.460 / −0,20 / +0,01 | 11.073 / −0,25 / +0,01 |
| BTC | 15m | 8.317 / −0,12 / +0,02 | 3.589 / −0,19 / −0,01 |
| ETH | 5m | 23.112 / −0,17 / +0,02 | 11.077 / −0,19 / +0,02 |
| ETH | 15m | 8.831 / −0,09 / +0,03 | 4.063 / −0,12 / +0,02 |

- Il lordo è circa 0. Lo stop è di almeno 0,5 ATR, molto vicino a 5m e 15m: le commissioni (0,1% fra andata e ritorno)
  costano da sole 0,1–0,25R a proiezione (differenza fra netto e lordo).
- Strategia descrittiva (10.000 $ a 1x, una proiezione alla volta): dal 2021 il conto si azzera in ogni cella (0–25 $),
  con 5.250–14.043 trade, WR 41–43% e DD fino a −100%.
- Buy & hold nello stesso periodo: BTC 20,5k $ (DD −77%), ETH 22,6k $ (DD −79%). Riferimento W3.2: 78,5k $ (DD −21%).

## 5. Lift sulle liquidazioni reali Hyperliquid (solo BTC)

441 fotografie in 21 giorni dall'11/11 al 01/12/2026. Rispetto alle 440 dichiarate c'è anche quella delle 00:20 del 01/12,
che rientra nella regola dei 60 minuti dall'ultima candela.

| Fascia stimata (V0 5m, ±5%) | Lift | IC 95% | Placebo mediano / massimo |
| --- | --- | --- | --- |
| **Tutte le leve, entrambi i lati (principale)** | **0,89** | 0,78–1,01 | 0,89 / 0,95 |
| 25x | 1,48 | 1,25–1,69 | 1,36 / 1,56 |
| 50x | 0,77 | 0,43–1,12 | 0,71 / 0,79 |
| 100x | 0,23 | 0,10–0,38 | 0,50 / 0,75 |

- **Test principale: non passa.** Le fasce stimate non catturano più liquidità reale dello spazio che occupano, e le fasce di
  1–7 giorni prima fanno lo stesso.
- 25x è l'unica sopra 1, ma è sopra 1 anche il suo placebo: conta la distanza dal prezzo (~4%), non la posizione stimata.
- 100x è molto sotto 1: su Hyperliquid quasi nessuno ha la liquidazione a ~0,5% dal prezzo.
- Descrittivi: 9 righe su 432 superano la soglia, quasi tutte «25x entro ±3%» (lift 1,9–2,2 contro un placebo massimo di
  1,7–2,0). È un'ipotesi da riverificare con più settimane, non una calibrazione.
- Lighter è troppo scarso (15 M$): intervalli instabili.
- ETH: nessuna fotografia, non misurabile.

## 6. Ablazioni e dati migliorati contro V0

10 confronti su 144 sono significativi dopo Holm, **nessuno in entrambi i campioni**. Ecco quali:

| Confronto | Dove | Δ | Lettura |
| --- | --- | --- | --- |
| D2 delta reale, precisione | BTC 5m, ETH 5m, solo sviluppo | +1,8 / +1,9 pt | porta verso il 50%, non oltre; in prova Δ ≈ 0 |
| A2 senza CVD, precisione | BTC 5m, ETH 5m, solo sviluppo | −1,2 / −1,5 pt | peggiora ancora: il CVD stimato è l'ingresso che avvicina di più al 50% |
| D1 OI reale, Bounce | BTC 5m sviluppo, ETH 5m prova | +0,5 / +0,7 pt | trascurabile |
| D3 MMR Binance, Bounce | BTC 15m sviluppo | +0,7 pt | trascurabile |
| A4 senza sweep prima, percorso | ETH 5m prova, ETH 15m sviluppo | +0,5 / +0,8 pt | trascurabile |
| D3 MMR Binance, percorso | ETH 5m prova | +0,9 pt | trascurabile |

Verdetti (`verdetti.csv`):
- Magnete, CVD, esito dello sweep e «sweep prima» vanno **scartati come segnale** (restano contesto visivo).
- D1, D2 e D3: **nessuna differenza** che regga in entrambi i campioni.
- MMR Binance: come atteso, cambia poco per costruzione.

## 7. Verdetto con i criteri del file

| Criterio (in sviluppo e in prova) | Risultato migliore | Esito |
| --- | --- | --- |
| Precisione ≥ 53% con ≥ 100 previsioni indipendenti | 50,0% (D2, BTC 5m, solo sviluppo) | no |
| Percorso − opposto ≥ 5 punti con ≥ 100 scenari | +0,7 punti | no |
| Aspettativa > 0 R in entrambe le metà | −0,09 R (lordo ≈ 0) | no |
| Bounce − base ≥ 5 punti | +2,4 punti | no |
| Lift ≥ 1,5 sopra il placebo (principale) | 0,89 | no |

## 8. Frase proposta per la lezione 147

**Lezione 147** (research/alc, PREREG 283c8fc, 8 varianti, Holm m = 8): l'indicatore «ALC Ultimate» (cluster di liquidazione
stimati, bias con Auto-learn, percorso predittivo) non prevede nulla su BTC/ETH perp 5m e 15m dal 2021.
- La «% previsione» del bias è 47,5–49,2%: sotto il 50% in ogni cella, con l'intervallo che esclude il 50% in tutto lo
  sviluppo, ben sotto la soglia del 53%.
- Il percorso vale quanto lo scenario opposto (≤ +0,7 punti).
- Lo sweep rimbalza solo 1–2 punti più di un tocco casuale abbinato.
- Le proiezioni rendono circa 0R lorde e da −0,09 a −0,25R nette: a 1x il conto si azzera.
- Le fasce stimate non catturano le liquidazioni reali di Hyperliquid (lift 0,89 in 3 settimane, uguale al placebo).
- Migliorare i dati (OI reale, delta taker reale, MMR Binance) non cambia nulla che regga in entrambi i campioni.
- Resta contesto visivo. Conferma le lezioni 78, 81, 82, 144 e 145.
- Metodo:
  - il test di onestà va costruito con un percorso continuo (ponte browniano), altrimenti uno stop eseguito al prezzo esatto
    simula un vantaggio che non esiste;
  - la base del Bounce Rate va abbinata nel tempo e sulla chiusura della candela;
  - con l'Auto-learn le ablazioni si fanno azzerando l'ingresso, non il peso.

## File

- `risultati.csv`: ogni cella, con n, stima, IC, p, p Holm, senza i 3 migliori e placebo.
- `confronti.csv`: Δ contro V0.
- `verdetti.csv`
- `equity.csv`
- `lift.csv`: 432 righe.
- `onesta.txt`

I risultati intermedi sono in cache, fuori dal repo (SQ_CACHE/alc_runs).

## Revisione indipendente (12/12/2026)

Esito: «nessun vantaggio» confermato, nessun problema bloccante; precisione, lift, Holm e conteggi riprodotti in modo
indipendente; EngineX identico all'originale salvo le aggiunte marcate [X]. Le correzioni sotto prevalgono sul testo precedente.

1. **Verdetto.** «più netto del 46,9% dell'autore» va letto «più solido del 46,9% dell'autore (circa 15.000 previsioni
   indipendenti per cella invece di ~109)»: la direzione del bias è sbagliata più spesso che giusta per mean reversion a 1–3 ore,
   non per un errore di segno.
2. **Perché sotto il 50%.** A 12 candele il prezzo ritraccia: il momentum ingenuo (segno delle ultime 12 candele) indovina il
   46,0% su BTC 5m in sviluppo e il 48,3% in prova (15m 46,1/48,1%; ETH 5m 46,4/48,5%). Il bias concorda con la mossa appena
   fatta nel 53–59% dei casi (l'Auto-learn aggiorna l'intercetta su quella mossa e il CVD è momentum): quando concorda la
   precisione è 44,3% (n 8.165), quando è discorde 52,7% (n 7.232). Un campione di 8 previsioni controllato a mano sui dati grezzi
   è corretto. Per anno (BTC 5m) la precisione segue la mean reversion (2022 48,0%, 2023 46,7%, 2024 49,7%, 2025 48,7%, 2026
   47,8%). Il «sotto 50%» regge anche con il bootstrap a blocchi settimanali (p bilaterale 0,001–0,002).
3. **Lift.** Il limite superiore dell'IC (1,01) esclude la soglia di 1,5 anche con soli 21 giorni; non esclude un lift modesto
   (1,1–1,3). Allineando le zone sul mid di Hyperliquid (scarto mediano 0,011% dalla chiusura Binance) il lift resta 0,892.
4. **Ablazioni.** In A1–A3 anche il percorso cambia un poco (lo «sweep prima» usa P↑); il percorso non è misurato per queste
   varianti, quindi i verdetti non cambiano.
5. **Frase per l'utente.** Quando l'ALC indica una direzione per l'ora successiva (5m) o le 3 ore successive (15m), ci prende
   circa il 48% delle volte: meno di una moneta. Invertirlo darebbe circa il 52%, sotto la soglia del 53%, e non è verificato come
   strategia.

Lezione registrata in RESEARCH.md: lezione 147.
