# Conti con la strategia di Wallet 3 · esito della ricerca · 21/12/2026 (dati alle 14:56–15:48 UTC)

Riferimento: Wallet 3 `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352`. Criteri: `CRITERI_W3.md`, scritti prima di scaricare
la classifica, con un'aggiunta dichiarata (estensione della fase B a tutti i 775 conti, soglie invariate).
Fonte: solo API pubblica di Hyperliquid (classifica pubblica e `POST /info`), budget 600 di peso al minuto.

## Conclusione

1. **Nessun conto supera tutti i filtri**: fra 48.391 conti della classifica, 775 passano il pre-filtro, 58 la fase economica
   (storia, rendimento in entrambe le metà, calo ≤ 35%), 12 il pre-esame di stile e 0 tutti i 7 filtri di stile.
2. Tre conti mancano un solo filtro e sono riportati come riserve (non scelti): due operano soprattutto su altcoin e azioni
   HIP-3 (BTC+ETH 31% e 24% del volume), uno ha solo 9 operazioni chiuse in 12 mesi (una posizione BTC long da 10,6 M$).
3. Nessuno ha l'economia di Wallet 3: 92% di operazioni vinte con profit factor 11,7. Le riserve stanno a 52%/1,4, 89%/2.106
   (9 operazioni, una sola fa il 38% del risultato) e 75%/2,6; correlazione settimanale con Wallet 3 fra −0,16 e +0,28.
4. **Nessuna copia né sub-account di Wallet 3**: la sovrapposizione massima nello stesso minuto (moneta e lato) è 2,5%;
   le controparti in comune sono infrastruttura (distributore del token MAX; un indirizzo che invia USDC a ~800 conti).
5. Wallet 3 stesso supera tutti i filtri: è un profilo raro nella classifica, non un tipo diffuso. Uso: contesto, mai segnale.

## Tabella (Wallet 3 e le 3 riserve; nessun "scelto")

Rendimento ponderato = Δrisultato / valore precedente su `portfolio.allTime`; operazioni = 12 mesi (`radar/seguiti.py`).

| # | Indirizzo | Conto $ | Rend. pond. totale | annuo | Calo max | Rapporto | Op. chiuse | Vinte | PF | BTC+ETH vol | Short | Maker | Aggiunte medie | Durata mediana | Corr. sett. W3 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| W3 | `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352` | 1.773.057 | 149% | 125% | 25,0% | 5,01 | 72 | 92% | 11,7 | 70% | 58% | 93% | 5,4 | 25 h | – |
| R1 | `0xa1d4fc32f21d9d77a4c20a6ac4b748815912c07c` | 665.289 | 1168% | 788% | 21,0% | 37,58 | 58 | 52% | 1,4 | 31% | 60% | 75% | 15,7 | 47 h | 0,28 |
| R2 | `0x015354106478dda69c4aae3c0cf801290b738052` | 11.409.903 | 442% | 156% | 32,8% | 4,76 | 9 | 89% | 2106,2 | 56% | 56% | 66% | 31,3 | 13 h | -0,16 |
| R3 | `0x2ac4880624dae9e823874d65e43bfeba97fc61b5` | 347.804 | 443% | 129% | 32,8% | 3,93 | 134 | 75% | 2,6 | 24% | 42% | 83% | 2,0 | 41 h | -0,10 |

## Conteggi per filtro

Fase A, classifica (48.391 righe; ogni conto cade sul primo filtro non superato; esclusi i 3 wallet seguiti):

| Passo | Cadono | Restano |
|---|---|---|
| P1 valore < 300.000 $ | 42.898 | 5.490 |
| Vault | 37 | 5.453 |
| P2 risultato totale ≤ 0 o < 20% del conto | 2.512 | 2.941 |
| P3 volume del mese fuori da 0,3–20 volte il conto | 2.092 | 849 |
| P4 risultato del mese < −10% del conto | 74 | 775 |

Fase B, `portfolio` per tutti i 775 (primi 150 per risultato / conto, poi estensione ai 625 fuori budget):

| Filtro | Non lo superano (anche più d'uno) | Primo non superato |
|---|---|---|
| B1 valore ≥ 300.000 $ | 38 | 38 |
| B2 storia ≥ 270 giorni | 136 | 128 |
| B3 rendimento positivo in entrambe le metà | 398 | 308 |
| B4 calo massimo ≤ 35% | 627 | 243 |
| **Superano B1–B4** | | **58** |

Sui soli primi 150 (prima dell'estensione) passavano 6; l'estensione ne ha aggiunti 52.

Fase C0, ultime 2.000 esecuzioni dei 58: E1 BTC+ETH ≥ 30% non superato da 34, E2 maker ≥ 40% da 27; passano 12.

Fase C, 12 mesi di esecuzioni dei 12 (nessuno fuori tempo):

| Filtro | Non lo superano | Primo non superato |
|---|---|---|
| S1 operazioni chiuse 30–600 | 5 | 5 |
| S2 BTC+ETH ≥ 50% del volume | 6 | 5 |
| S3 short ≥ 40% e long ≥ 15% | 6 | 2 |
| S4 maker ≥ 60% | 3 | 0 |
| S5 aggiunte medie ≥ 2 | 3 | 0 |
| S6 durata mediana 6 h – 10 g | 3 | 0 |
| S7 leva ≤ 5 | 0 | 0 |
| **Superano tutti** | | **0** |

Wallet 3 sugli stessi filtri: tutti superati (B: conto 1,77 M$, 411 giorni, metà +62% e +54%, calo 25,0%; S: 72 chiuse,
BTC+ETH 70%, short 58%, maker 93%, aggiunte medie 5,4, durata mediana 25 h, leva 1,50).

## Controllo della firma di Wallet 3 (ricalcolata)

Conto 1.773.057 $; storia dal 05/11/2025; rendimento ponderato +149% (annuo +125%); calo massimo 25,0%: coincide con la
firma. Operazioni chiuse in 12 mesi (dal 21/12/2025): 72 (la firma ne conta 74 su 13 mesi), 92% vinte, profit factor 11,7,
short 42 (95% vinti) e long 30; BTC+ETH 70% del volume e 74% del risultato; maker 93% del volume; durata mediana 25 h,
media 11,6 giorni; oggi 9 posizioni, 53 ordini limite tutti su BTC (43 in acquisto, 10 in vendita), leva 1,50 sul conto
intero. Differenza di misura: le "aggiunte" qui sono eventi di `ricostruisci` (esecuzioni dello stesso ordine raggruppate),
massimo 81 per operazione contro le 19 della firma, che contava diversamente; la media (5,4) è comunque sopra la soglia.

## Copie e sub-account

- Sovrapposizione nello stesso minuto (moneta, lato) con le esecuzioni di Wallet 3, calcolata per tutti i 58 della fase C0
  e sui 12 mesi per i 12 della fase C: massimo 2,5% (`0x03ef8f736498047c3349bb2c18311d1bb4a79054`, sul tratto di 47 giorni;
  23% sulle sole ultime due settimane, ma su 60 esecuzioni di Wallet 3 e con 4 operazioni chiuse: coincidenze su BTC).
  Soglia di copia 30%: nessuno.
- `userRole` delle riserve: tutti "user" (nessun sub-account). Wallet 3 non ha sub-account.
- Controparti comuni nel registro dei movimenti: `0x207700bd…` (distributore del token MAX, 13/06/2026, presente in tutti
  i registri letti: infrastruttura, come in `../simili/SIMILI.md`) e, per R2, `0x6b9e7731…`, che invia USDC sia a Wallet 3
  (3 invii, 1,73 M$) sia a R2 (5 invii, 12,7 M$): nelle sue ultime 2.000 voci invia a circa 800 indirizzi diversi, quindi è
  un servizio di pagamento o un exchange, non un legame fra le due persone. Non verificabile oltre con l'API pubblica.

## Schede
### Wallet 3 (riferimento) · `0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352`
- Conto 1.773.057 $ (conto perp 1.058.922; massimo 2.461.584). Storia dal 2025-11-05 (411 giorni). Risultato totale 1.494.616 $, perp 1.629.458 $; 365 g 1.417.934; 30 g 403.916.
- Rendimento ponderato 149% totale, 125% annuo (prima metà 62%, seconda 54%). Calo massimo 25,0%. Rapporto 5,01. Mesi positivi 9, negativi 4: 2026-01 1%, 2026-02 31%, 2026-03 17%, 2026-04 -0%, 2026-05 -7%, 2026-06 -18%, 2026-07 10%, 2026-08 17%, 2026-09 -5%, 2026-10 11%, 2026-11 5%, 2026-12 30%.
- Operazioni chiuse in 12 mesi 72 (42 short, 30 long), vinte 92% (short 95%), profit factor 11,7, risultato delle chiuse 1.449.478 $, quota delle 3 migliori 31%; migliore 184.688, peggiore -52.780.
- Volume perp 12 m 108.631.699 $: BTC+ETH 70% del volume, 74% del risultato. Monete per risultato: ETH 594.673, BTC 480.582, ENA 119.164, HYPE 84.889, LIT 63.493, SOL 50.058, ZEC 37.311, xyz:GOLD 13.338. Operazioni HIP-3: 8.
- Stile: maker 93% del volume; aggiunte medie 5,4 (massimo 81); durata mediana 25 h, media 11,6 giorni. Esecuzioni lette 11221 dal 2025-12-21.
- Oggi: 9 posizioni, leva sul conto intero 1,50; perdenti aperte 6 per -114.948 $. Posizioni: xyz:SP500 short 881.736 (+17.154); BTC short 735.451 (+44.750); ZEC long 349.065 (-28.935); xyz:GOOGL short 251.464 (-4.326); GRASS long 149.819 (-39.579); xyz:HOOD long 111.114 (-21.876); para:DRV short 72.904 (+4.146); ENA short 59.172 (-15.072). Ordini aperti 53 (limite 53, valore 4.222.567 $): BTC compra ×43, BTC vende ×10.

### R1 · riserva · `0xa1d4fc32f21d9d77a4c20a6ac4b748815912c07c`
- Conto 665.289 $ (conto perp 41.150; massimo 682.143). Storia dal 2025-10-22 (425 giorni). Risultato totale 616.968 $, perp 581.151 $; 365 g 581.339; 30 g 127.142.
- Rendimento ponderato 1168% totale, 788% annuo (prima metà 271%, seconda 242%). Calo massimo 21,0%. Rapporto 37,58. Mesi positivi 12, negativi 2: 2026-01 4%, 2026-02 95%, 2026-03 7%, 2026-04 1%, 2026-05 11%, 2026-06 14%, 2026-07 -12%, 2026-08 108%, 2026-09 -18%, 2026-10 11%, 2026-11 61%, 2026-12 8%.
- Operazioni chiuse in 12 mesi 58 (35 short, 23 long), vinte 52% (short 54%), profit factor 1,4, risultato delle chiuse 46.198 $, quota delle 3 migliori 119%; migliore 24.974, peggiore -25.372.
- Volume perp 12 m 19.667.776 $: BTC+ETH 31% del volume, 29% del risultato. Monete per risultato: SOL 28.036, ADA 24.974, SUI 16.577, ETH 11.440, xyz:SKHX 5.644, xyz:KIOXIA 3.318, xyz:NBIS 3.140, BTC 1.944. Operazioni HIP-3: 17.
- Stile: maker 75% del volume; aggiunte medie 15,7 (massimo 115); durata mediana 47 h, media 4,1 giorni. Esecuzioni lette 11994 dal 2026-08-23 (tratto parziale).
- Oggi: 5 posizioni, leva sul conto intero 0,68; perdenti aperte 1 per -1.066 $. Posizioni: xyz:DRAM short 281.676 (+616); XRP short 65.836 (+3.898); ADA short 47.677 (+1.200); xyz:XYZ100 short 43.760 (-1.080); SUI short 10.699 (+547). Ordini aperti 7 (limite 7, valore 5.092 $): SUI compra ×7.
- Somiglianza con Wallet 3: coincide su S1_operazioni, S3_long_short, S4_maker, S5_aggiunte, S6_durata, S7_leva; non coincide su S2_btc_eth. Correlazione dei rendimenti settimanali con Wallet 3 0,28 su 58 settimane. Esecuzioni di Wallet 3 nello stesso minuto (moneta e lato): 0,0%. Ruolo: user; controparti comuni con Wallet 3: 0x207700bd207df757825f9193ef9c648c1c65e06a.

### R2 · riserva · `0x015354106478dda69c4aae3c0cf801290b738052`
- Conto 11.409.903 $ (conto perp 6.897.630; massimo 13.913.025). Storia dal 2025-03-05 (656 giorni). Risultato totale 14.350.057 $, perp 14.347.610 $; 365 g 6.232.928; 30 g -86.783.
- Rendimento ponderato 442% totale, 156% annuo (prima metà 256%, seconda 52%). Calo massimo 32,8%. Rapporto 4,76. Mesi positivi 15, negativi 6: 2026-01 -6%, 2026-02 -18%, 2026-03 6%, 2026-04 21%, 2026-05 10%, 2026-06 5%, 2026-07 -0%, 2026-08 3%, 2026-09 -17%, 2026-10 16%, 2026-11 19%, 2026-12 -2%.
- Operazioni chiuse in 12 mesi 9 (5 short, 4 long), vinte 89% (short 100%), profit factor 2106,2, risultato delle chiuse 7.458.630 $, quota delle 3 migliori 85%; migliore 2.868.251, peggiore -3.543.
- Volume perp 12 m 61.849.075 $: BTC+ETH 56% del volume, 38% del risultato. Monete per risultato: BTC 2.867.147, PONS 2.170.521, ZEC 1.288.658, xyz:CL 617.277, xyz:MRVL 395.885, XPL 83.060, UNI 36.081. Operazioni HIP-3: 2.
- Stile: maker 66% del volume; aggiunte medie 31,3 (massimo 235); durata mediana 13 h, media 25,7 giorni. Esecuzioni lette 8936 dal 2025-12-21.
- Oggi: 1 posizioni, leva sul conto intero 0,93; perdenti aperte 1 per -106.745 $. Posizioni: BTC long 10.611.826 (-93.352). Ordini aperti 0 (limite 0, valore 0 $).
- Somiglianza con Wallet 3: coincide su S2_btc_eth, S3_long_short, S4_maker, S5_aggiunte, S6_durata, S7_leva; non coincide su S1_operazioni. Correlazione dei rendimenti settimanali con Wallet 3 -0,16 su 58 settimane. Esecuzioni di Wallet 3 nello stesso minuto (moneta e lato): 0,6%. Ruolo: user; controparti comuni con Wallet 3: 0x207700bd207df757825f9193ef9c648c1c65e06a, 0x6b9e773128f453f5c2c60935ee2de2cbc5390a24.

### R3 · riserva · `0x2ac4880624dae9e823874d65e43bfeba97fc61b5`
- Conto 347.804 $ (conto perp 57.774; massimo 2.255.326). Storia dal 2024-12-04 (747 giorni). Risultato totale 2.194.407 $, perp 349.257 $; 365 g 307.433; 30 g 76.228.
- Rendimento ponderato 443% totale, 129% annuo (prima metà 190%, seconda 87%). Calo massimo 32,8%. Rapporto 3,93. Mesi positivi 15, negativi 9: 2026-01 5%, 2026-02 -7%, 2026-03 1%, 2026-04 8%, 2026-05 4%, 2026-06 6%, 2026-07 -5%, 2026-08 28%, 2026-09 24%, 2026-10 -3%, 2026-11 -9%, 2026-12 21%.
- Operazioni chiuse in 12 mesi 134 (56 short, 78 long), vinte 75% (short 79%), profit factor 2,6, risultato delle chiuse 304.542 $, quota delle 3 migliori 62%; migliore 90.163, peggiore -83.306.
- Volume perp 12 m 36.441.834 $: BTC+ETH 24% del volume, 6% del risultato. Monete per risultato: ZEC 91.005, SOL 78.531, xyz:ANT 47.387, BTC 32.862, VVV 26.395, xyz:NVDA 25.844, xyz:SPCX 16.833, NEAR 15.493. Operazioni HIP-3: 41.
- Stile: maker 83% del volume; aggiunte medie 2,0 (massimo 121); durata mediana 41 h, media 16,0 giorni. Esecuzioni lette 10214 dal 2025-12-21.
- Oggi: 6 posizioni, leva sul conto intero 0,13; perdenti aperte 3 per -15.492 $. Posizioni: PUMP long 17.201 (-12.792); xyz:ANT short 15.262 (+806); VVV short 14.374 (-2.793); ZEC short 6 (+1); LIT long 2 (-1); io:PRL long 0 (+-0). Ordini aperti 4 (limite 4, valore 124.156 $): SOL vende ×2, @591 vende ×1, PUMP vende ×1.
- Somiglianza con Wallet 3: coincide su S1_operazioni, S3_long_short, S4_maker, S5_aggiunte, S6_durata, S7_leva; non coincide su S2_btc_eth. Correlazione dei rendimenti settimanali con Wallet 3 -0,10 su 58 settimane. Esecuzioni di Wallet 3 nello stesso minuto (moneta e lato): 0,0%. Ruolo: user; controparti comuni con Wallet 3: 0x207700bd207df757825f9193ef9c648c1c65e06a.

## Avvertenza: selezione dei sopravvissuti

La classifica contiene solo chi è ancora in piedi. Lo stile di Wallet 3 (scale di ordini limite, aggiunte alle posizioni in
perdita, perdenti tenuti aperti) produce molte operazioni vinte e poche perdite grandi finché il mercato torna indietro:
chi ha usato lo stesso metodo ed è stato travolto da un movimento senza ritorno non compare, o compare con un calo > 35% e
cade sul filtro B4 (243 conti cadono lì per primo). Che Wallet 3 sia l'unico a passare tutto non dice che il metodo funzioni:
dice che fra i sopravvissuti è raro.

## Limiti

- Fotografia di un istante (21/12/2026, 14:56–15:48 UTC): posizioni, ordini e leva cambiano di ora in ora.
- Universo = classifica pubblica: chi non vi compare (conti nuovi, sotto soglia) non è stato visto. Il pre-filtro P3 esclude
  chi questo mese è stato quasi fermo (volume < 0,3 volte il conto), anche se lo stile è simile.
- Il pre-esame C0 usa le ultime 2.000 esecuzioni (circa 1–8 settimane): un conto che di recente ha operato su altcoin ma
  nell'anno soprattutto su BTC/ETH può essere caduto su E1. È un'approssimazione di budget dichiarata prima.
- L'API dà solo le ~10.000 esecuzioni più recenti: per R1 le esecuzioni coprono 120 giorni su 365, quindi operazioni,
  vinte e profit factor di R1 valgono per quel tratto (risultato delle chiuse 46.198 $ contro 581.339 $ del risultato a
  365 giorni: la parte più grande è fuori dal tratto o non realizzata).
- I punti `allTime` di `portfolio` sono radi (circa settimanali): il calo massimo vero può essere maggiore; mesi e
  correlazioni settimanali risentono della stessa granularità.
- Rendimento ponderato: Δrisultato / valore precedente; un deposito o prelievo grande dentro un intervallo lo sposta. R3
  ha prelevato quasi tutto (massimo 2,26 M$, oggi 348 k$) e il suo risultato totale (2,19 M$) viene soprattutto da fuori
  dai perp (perp 349 k$).
- Risultato delle operazioni senza funding. Nessuna verifica di identità oltre a ruolo e controparti.

## File

- `CRITERI_W3.md`: criteri fissati prima, con l'aggiunta dichiarata sulla fase B.
- `cerca_w3.py`: `python research/wallet_seguiti/simili_w3/cerca_w3.py universo | fase_b tutti | fase_c0 | fase_c | finali | rapporto | testo`.
  Importa `radar/scout.py` (Api, points, max_dd, pnl_between) e `radar/seguiti.py` (normalizza, ordina, ricostruisci,
  marca_polvere, raccogli_fills, raccogli_stato) senza modificarli. Le risposte grezze restano nella cache dello scratchpad
  (variabile `CERCA_W3_CACHE`), non versionata.
- `dati/`: `run.json` (istante), `fase_a.json` (conteggi e 150 candidati), `fase_b.json` (775 profili `portfolio` con serie
  mensile e settimanale), `fase_c0.json`, `fase_c.json` (12 profili di stile, Wallet 3 compreso), `finali.json` (posizioni,
  ordini, ruolo, controparti, correlazioni), `rapporto.json` (conteggi e profili), `tabelle.md` (tabella e schede generate).
