# Wallet seguito 1 · analisi delle operazioni

Indirizzo `0x2fcb6898d5a0623de19c3691904927685014c4d8` (Hyperliquid) · dati al 04/12/2026 · periodo visibile: dal 19/11/2025 al 03/12/2026 (12,4 mesi). Rigenerabile con `python3 research/wallet_seguiti/analisi.py`.

Questa è una descrizione di ciò che il wallet ha fatto, non una previsione né un consiglio: non è una consulenza finanziaria. Serve come contesto, mai come segnale per W3.2.

Parole usate: **short** = scommessa al ribasso (guadagna se il prezzo scende); **long** = al rialzo; **ordine limite** = ordine lasciato a un prezzo fisso, che si esegue solo se il mercato ci arriva; **ordine a mercato** = eseguito subito al prezzo che c'è; **esposizione** = valore in dollari delle posizioni; **funding** = piccolo interesse che chi tiene una posizione su questi contratti paga o riceve ogni ora; **mediana** = il valore di mezzo (metà dei casi sta sopra, metà sotto).

## Il suo metodo in breve

- Nel periodo visibile (19/11/2025–03/12/2026) 103 operazioni su 126 sono state al ribasso (short); sulle monete minori 64 short su 47 monete.
- I suoi short su monete minori sono arrivati dopo un rialzo: nei 7 giorni precedenti, escluso il giorno d'ingresso, il prezzo era salito in 42/48 casi (mediana +20%); misurato fino al suo prezzo di vendita in 43/48 (mediana +32%). Misura su 49 operazioni con inizio visibile.
- È entrato a scaglioni con ordini a prezzo limite (77% del valore) e ha ricomprato a pezzi; fra gli ordini aperti oggi non ci sono stop e nelle uscite non se ne vedono tracce (stop cancellati o manuali non sono visibili).
- Ha incassato +2,90 M$ netti, di cui +1,87 M$ da una sola operazione (short sull'argento); senza le 3 migliori le operazioni chiuse sono a −240.174 $.
- Su BTC ed ETH ha perso 559.594 $ (15 operazioni in utile su 36), operando soprattutto in giornata.
- Oggi l'esposizione è 97.886 $ su un conto di 2,64 M$. Restano 243 ordini di vendita in attesa per 8,13 M$: 3,87 M$ su BTC sono il resto non eseguito degli ordini con cui ha aperto lo short del 03/12/2026; gli altri 239 sono stati inseriti da mesi a prezzi lontani (già a +70% dal prezzo il giorno dell'inserimento, mediana).
- Prima del periodo visibile, a luglio 2025, la serie del conto mostra un calo di circa 1,09 M$ in quattro settimane (−65% del capitale di allora): con quali operazioni non si vede.

## 1. Chi è, in sintesi

Nota sui conteggi: 2 delle 126 operazioni (2 delle 105 chiuse, entrambe su BTC) sono residui di pochi dollari lasciati da un'inversione ('operazioni-polvere'). Restano in tutti i totali in dollari e nei conteggi (126, 105 chiuse, 36 su BTC ed ETH); sono escluse solo dalle statistiche in percentuale e sul numero di ordini per operazione, che per questo usano 103 chiuse.

Un conto che nel periodo visibile ha lavorato quasi solo al ribasso, con molte posizioni piccole su monete minori tenute per settimane o mesi e, ogni tanto, poche posizioni molto grandi su BTC, ETH, argento e indici di borsa (i mercati del dex `xyz` di Hyperliquid replicano materie prime, indici e azioni).

| Mercato | Operazioni | Short | Long | Monete |
|---|---|---|---|---|
| Monete minori | 67 | 64 | 3 | 47 |
| BTC ed ETH | 36 | 24 | 12 | 2 |
| Materie prime (xyz) | 11 | 4 | 7 | 3 |
| Azioni (xyz) | 8 | 8 | 0 | 6 |
| Indici di borsa (xyz) | 4 | 3 | 1 | 2 |
| **Totale** | 126 | 103 | 23 | 60 |

- **Frequenza**: 108 aperture viste in 12,4 mesi, cioè 8,7 al mese; ma non in modo uniforme: fra dicembre 2025 e maggio 2026 da 6 a 23 al mese, da giugno a novembre 2026 da 0 a 4 al mese (tabella alla sezione 5).
- **Durata**: mediana 7,9 giorni. meno di 1 ora: 8; da 1 ora a 1 giorno: 20; da 1 a 7 giorni: 16; da 7 a 30 giorni: 27; oltre 30 giorni: 25 (operazioni chiuse con inizio visibile). Le operazioni brevissime sono quasi tutte su BTC ed ETH.
- **Dimensione**: l'esposizione massima di un'operazione vale di solito il 3,6% del conto (mediana, 127.640 $); una su dieci supera il 55% e 7 hanno superato l'intero conto (tutte su BTC, ETH, ZEC, argento o indici).
- **Attività**: 26.682 esecuzioni in 12,4 mesi: le operazioni sono poche decine al semestre, ma ognuna è stata eseguita con decine o centinaia di piccoli ordini.

Grado di certezza: **alto** per il periodo visibile (le posizioni ricostruite coincidono con quelle del conto); **nullo** per marzo–novembre 2025, che non si vede.

## 2. Come entra

- **Con ordini limite, non a mercato**: il 77% del valore entrato è passato da ordini limite (monete minori 88%, BTC ed ETH 69%). L'ordine viene lasciato a un prezzo e si esegue se il mercato ci arriva.
- **A scaglioni**: su 106 operazioni, 30 sono entrate con un solo ordine, 39 con 2–5, 26 con 6–20 e 11 con più di 20 (massimo 219, lo short sull'argento). Mediana 3 ordini.
- **Ha aggiunto un po' più spesso contro che a favore**: nelle operazioni in cui il suo prezzo medio è noto senza stime, 715 aggiunte su 1.227 (58%) sono state fatte a un prezzo peggiore del suo prezzo medio (per uno short: ha venduto ancora più in alto); pesate per il valore sono circa metà (53%). Contando anche le operazioni con prezzo medio stimato: 792 su 1.351 (59%). Rispetto all'ordine precedente, 1.055 su 1.351 (78%) sono a un prezzo più alto: le vendite sono disposte a scala verso l'alto.
- **Ampiezza della scala**: nelle 60 operazioni con almeno 3 ordini d'ingresso, la distanza fra il primo ordine e il più lontano contro di lui è 6,9% (mediana); in un quarto dei casi oltre il 14%, nel caso estremo 246%. Fra un ordine e il successivo la distanza tipica è piccola (0,21%): molti ordini ravvicinati.

**Che cosa ha fatto il prezzo prima e dopo il primo ingresso.** Due misure del 'prima', perché non dicono la stessa cosa: (a) *escluso il giorno d'ingresso*: chiusura del giorno prima su quella di 8 giorni prima, confrontabile con la base; (b) *fino al suo prezzo*: il suo prezzo d'ingresso sulla chiusura di 7 giorni prima; è più alta in parte per costruzione, perché un ordine limite di vendita sopra il mercato si esegue solo se quel giorno il prezzo sale. Il 'dopo' è la chiusura a 7 e 30 giorni sul suo prezzo d'ingresso. Base = tutte le variazioni chiusura su chiusura delle stesse monete nel periodo visibile.

| Ingressi | N. | 7 giorni prima (a) escluso il giorno d'ingresso | 7 giorni prima (b) fino al suo prezzo | Base 7 giorni | 7 giorni dopo | 30 giorni dopo | Base 30 giorni |
|---|---|---|---|---|---|---|---|
| Monete minori · short | 49 | +20% · saliti 42/48 · ≥20% 23/48 | +32% · saliti 43/48 | −3% | −11% · più basso 35/49 | −26% · più basso 37/49 | −9% |
| Materie prime (xyz) · short | 4 | +10% · saliti 4/4 · ≥20% 1/4 | +15% · saliti 4/4 | +0% | −21% · più basso 3/4 | −17% · più basso 3/4 | −1% |
| Azioni (xyz) · short | 8 | +16% · saliti 6/8 · ≥20% 4/8 | +29% · saliti 6/8 | +1% | −10% · più basso 5/8 | −7% · più basso 7/8 | +1% |
| BTC ed ETH · short | 22 | +0% · saliti 12/22 · ≥20% 0/22 | +1% · saliti 13/22 | −1% | +1% · più basso 8/21 | −4% · più basso 14/21 | −1% |
| BTC ed ETH · long | 10 | −2% · saliti 5/10 · ≥20% 0/10 | +1% · saliti 6/10 | −1% | −1% · più basso 8/10 | −4% · più basso 6/10 | −1% |
| Materie prime (xyz) · long | 7 | −4% · saliti 2/7 · ≥20% 0/7 | −6% · saliti 2/7 | +1% | −3% · più basso 6/7 | −3% · più basso 5/7 | +2% |

Lettura per gli short su monete minori. La misura copre 49 operazioni con inizio visibile su 36 monete (non tutte le 64 su 47: delle altre non si vede l'inizio); senza dato: CHIP (venduta nei primi giorni di quotazione). *Prima*: escluso il giorno d'ingresso il prezzo era salito in 42/48 casi, mediana +20%, e di almeno il 20% in 23/48; sulle stesse monete solo il 7% delle settimane è a +20% o più e la variazione di una settimana qualunque è −3%. Fino al suo prezzo di vendita: 43/48, mediana +32%. Il rialzo dell'ultimo giorno (mediana +6,8%) è in buona parte l'effetto meccanico dell'ordine limite, non va letto come una scelta. *Dopo*: a 7 giorni il prezzo era più basso del suo prezzo di vendita in 35/49 casi (mediana −11% contro −3% di base), a 30 giorni in 37/49 (mediana −26% contro −9%). Sugli altri mercati i casi sono pochi; su BTC ed ETH non si vede nessuno schema.

**Orari e giorni** (solo i 848 ordini a mercato dicono quando decide: un ordine limite si esegue quando il prezzo ci arriva). Ora italiana: 00–06 → 200, 06–12 → 303, 12–18 → 31, 18–24 → 314. Quasi mai attivo fra le 12 e le 18 italiane. Giorni: lun 123, mar 103, mer 175, gio 195, ven 146, sab 44, dom 62: lavora soprattutto nei giorni feriali, meno nel fine settimana.

Grado di certezza: **alto** su limite/mercato e scaglioni (dato diretto delle esecuzioni); **medio** sui rialzi precedenti e successivi (candele giornaliere, 49 ingressi su 36 monete, un solo anno di mercato in discesa); **basso** per BTC/ETH e materie prime long (pochi casi, nessuno schema chiaro).

## 3. Come esce

- **A pezzi**: su 103 operazioni chiuse, 33 chiuse con un solo ordine, 44 con 2–5, 26 con più di 5. Il 61% del valore in uscita è passato da ordini limite.
- **A che punto chiude**: le operazioni vincenti (55) rendono di solito il +6,4% dell'esposizione massima (un quarto oltre il +23%, la migliore +70%); le perdenti (48) perdono di solito il −1,8% (un quarto oltre il −6,4%, la peggiore −22%). Sulle ricoperture di monete minori il guadagno mediano rispetto al suo prezzo medio è +9%; un quarto oltre +30%, un quarto in perdita di almeno 4%.
- **Riduzioni in guadagno o in perdita**: 519 riduzioni su 811 (64%) sono in guadagno; pesate per il valore sono il 47%, perché le uscite in perdita su BTC ed ETH sono poche ma molto grandi.
- **Stop**: non si vedono stop fra i 243 ordini aperti oggi né tracce nelle uscite (le uscite in perdita sono avvenute a mercato nella stessa misura di quelle in guadagno: 38% contro 40% del valore). Stop cancellati o chiusure manuali decise a un livello prefissato non sono visibili.

**Quando un'operazione va contro** (prezzo oltre il primo ingresso, nella direzione sbagliata; 106 operazioni con inizio visibile):

| Andata contro di almeno | Operazioni | Ha aggiunto ancora | Chiuse in utile | Chiuse in perdita | Ancora aperte | Liquidate | Risultato complessivo |
|---|---|---|---|---|---|---|---|
| 10% | 42 | 25 | 16 | 17 | 9 | 1 | +2.086.304 $ |
| 20% | 23 | 15 | 9 | 8 | 6 | 1 | +137.280 $ |
| 50% | 9 | 7 | 4 | 3 | 2 | 0 | +256.330 $ |

Lettura: fra le 23 operazioni andate contro di almeno il 20%, in 15 ha aggiunto ancora (qui 'aggiunto' vuol dire almeno un'aggiunta a un prezzo oltre il 10% contro il primo ingresso: è una definizione diversa da quella del 58% della sezione 2, che confronta ogni aggiunta con il prezzo medio). Di queste 23, 9 si sono chiuse in utile, 8 in perdita e 6 sono ancora aperte. I casi estremi: VVV salita fino a +810% dal suo primo ingresso → −88.304 $ (chiusa); TNSR salita fino a +332% dal suo primo ingresso → −33.931 $ (aperta); WLD salita fino a +148% dal suo primo ingresso → +208.182 $ (aperta); NEAR salita fino a +138% dal suo primo ingresso → +37.429 $ (chiusa). Le posizioni su monete minori erano piccole rispetto al conto, e le perdite sono rimaste piccole anche nel caso VVV. La posizione grande andata contro è stata invece chiusa in perdita: il long su BTC del 27/01/2026–11/02/2026 (−22% dell'esposizione, −384.514 $), comprato a scaglioni in discesa e venduto vicino ai minimi.

**Le 3 liquidazioni** (chiusura forzata da parte della piattaforma): tutte piccole.

| Moneta | Giorno | Valore liquidato | Risultato della parte liquidata | Netto dell'operazione |
|---|---|---|---|---|
| WLFI | 24/11/2025 | 8.249 $ | −565 $ | −601 $ |
| xyz:MU | 01/06/2026 | 81.192 $ | −3.820 $ | −3.823 $ |
| LIT | 30/06/2026 | 3.888 $ | +1.446 $ | +13.615 $ |

Grado di certezza: **alto** su come chiude; **medio-basso** sugli stop (si vedono solo gli ordini in attesa oggi e le esecuzioni, non gli ordini cancellati né le decisioni manuali).

## 4. Rischio

- **Esposizione rispetto al conto** (a fine giornata, 381 giorni): mediana 0,51 volte il conto; in un giorno su dieci oltre 0,98; massimo 2,64 il 19/11/2025; 35 giorni sopra 1 volta il conto. Dentro la giornata il picco è stato 3,7 volte il conto (16,11 M$ il 05/06/2026 alle 20:31 UTC, uno short su BTC durato 37 minuti e chiuso a −99.332 $).
- **Direzione**: esposizione netta (long meno short) negativa in 362 giorni su 381; mediana −0,36 volte il conto. È quasi sempre, nel complesso, al ribasso.
- **Concentrazione**: la posizione più grande vale di solito il 49% dell'esposizione totale (per mesi è stato l'argento). Oggi: TRUMP = 48% di 97.886 $.
- **Perdita peggiore su una operazione**: BTC long 27/01/2026–11/02/2026, −384.514 $ (−13,4% del conto di allora), dopo 28 aggiunte in discesa.
- **Calo massimo del conto** (risultato cumulato, depositi e prelievi esclusi): nel periodo visibile −615.377 $ fra il 29/04/2026 e il 13/05/2026 (−15,2% del capitale di allora); in tutta la storia −1.090.066 $ fra il 25/06/2025 e il 23/07/2025 (−65%), prima del periodo visibile: non sappiamo con quali operazioni. Base di quel 65%: 1.676.843 $, cioè il conto al picco (676.843 $) più il deposito da 1,00 M$ arrivato il 09/07/2025, a metà del calo. **Avvertenza**: la serie ha solo 117 punti, uno a settimana fino a novembre 2026: i cali veri dentro la settimana possono essere stati più profondi.
- **Funding**: −107.463 $ in tutto, il 3,5% del risultato chiuso lordo (+3,03 M$); commissioni −27.380 $. Il 3,5% complessivo è basso solo perché lo short sull'argento ne ha incassati 100.880 $: **sugli short di monete minori il funding è costato 184.712 $ su 1.517.516 $ di risultato chiuso lordo (12%)**. Le monete più care: TNSR −60.285 $, AXS −31.480 $, INIT −29.079 $.
- **Rischio di coda, messo insieme**: gli ordini residui su BTC valgono 3,87 M$ su un conto di 2,64 M$ (dopo il milione uscito il 03/12/2026): se il prezzo risalisse a circa 57.370 $ e gli ordini fossero ancora lì, si aprirebbe uno short da 1,5 volte il conto, senza alcun ordine di uscita visibile. Sulle monete minori il caso VVV (salita fino a +810% dal suo primo ingresso, −88.304 $) mostra che una posizione senza stop può moltiplicarsi contro: lì la perdita è rimasta contenuta solo perché la posizione era piccola (esposizione massima 424.060 $).

Esposizione media per mese (volte il conto):

| Mese | Esposizione media | Massimo a fine giornata | Netta media (− = al ribasso) |
|---|---|---|---|
| 2025-11 | 0,91 | 2,64 | −0,41 |
| 2025-12 | 0,39 | 1,13 | −0,17 |
| 2026-01 | 0,50 | 1,72 | −0,42 |
| 2026-02 | 0,39 | 0,91 | −0,21 |
| 2026-03 | 0,65 | 1,32 | −0,64 |
| 2026-04 | 1,02 | 2,33 | −1,02 |
| 2026-05 | 0,93 | 1,20 | −0,86 |
| 2026-06 | 0,59 | 0,80 | −0,56 |
| 2026-07 | 0,39 | 0,43 | −0,39 |
| 2026-08 | 0,51 | 0,66 | −0,46 |
| 2026-09 | 0,57 | 0,63 | −0,11 |
| 2026-10 | 0,46 | 0,59 | −0,14 |
| 2026-11 | 0,35 | 1,74 | −0,01 |
| 2026-12 | 0,03 | 0,04 | −0,03 |

Grado di certezza: **medio**. Le posizioni giorno per giorno sono esatte; il valore del conto fra un punto settimanale e l'altro è interpolato, e comprende il saldo fermo in USDC.

## 5. Da dove viene il risultato

| Voce | $ |
|---|---|
| Operazioni chiuse (105), netto di commissioni e funding | +2.260.940 $ |
| Già incassato sulle 21 operazioni ancora aperte | +634.605 $ |
| **Realizzato netto del periodo** | **+2.895.546 $** |
| Guadagno non ancora incassato sulle posizioni aperte | +302.193 $ |
| Totale con le posizioni aperte | +3.197.739 $ |

**Le 3 operazioni migliori** (obbligo dei criteri):

| Operazione | Periodo | Esposizione massima | Netto |
|---|---|---|---|
| argento (xyz:SILVER) short | 26/01/2026–20/11/2026 | 4.287.832 $ | +1.867.992 $ |
| indice Nasdaq 100 (xyz:XYZ100) long | 20/11/2026–23/11/2026 | 5.849.136 $ | +373.830 $ |
| ZEC short | 19/11/2025–13/04/2026 | 5.535.040 $ | +259.293 $ |
| **Somma delle 3** |  |  | **+2.501.114 $** |

- Le 3 migliori valgono il 111% del netto delle operazioni chiuse: **senza di esse le altre 102 operazioni chiuse sono a −240.174 $**.
- Contando anche l'incassato e il non incassato delle operazioni aperte (+3,20 M$), le 3 migliori valgono il 78% e il resto è +696.624 $; la sola operazione sull'argento vale il 58%.
- Operazioni chiuse in utile: 55 su 105 (52%). Guadagno medio 60.986 $ contro perdita media 21.866 $ (rapporto 2,79); togliendo l'argento il rapporto scende a 1,26. Valori di mezzo: guadagno 7.469 $, perdita 3.068 $ (rapporto 2,43).

**Per mercato**

| Mercato | Operazioni | Chiuse in utile | Netto chiuse | Incassato su aperte | Non incassato | Totale | di cui funding |
|---|---|---|---|---|---|---|---|
| Materie prime (xyz) | 11 | 4/11 | +1.906.643 $ | — | — | +1.906.643 $ | +94.270 $ |
| Monete minori | 67 | 32/46 | +679.180 $ | +634.605 $ | +302.193 $ | +1.615.979 $ | −184.933 $ |
| Indici di borsa (xyz) | 4 | 1/4 | +254.771 $ | — | — | +254.771 $ | −7.437 $ |
| Azioni (xyz) | 8 | 3/8 | −20.059 $ | — | — | −20.059 $ | +2.177 $ |
| BTC ed ETH | 36 | 15/36 | −559.594 $ | — | — | −559.594 $ | −11.540 $ |

**Per lato**

| Lato | Operazioni | Chiuse in utile | Netto chiuse | Totale con le aperte |
|---|---|---|---|---|
| long | 23 | 8/23 | −31.182 $ | −31.182 $ |
| short | 103 | 47/82 | +2.292.123 $ | +3.228.921 $ |

I long sono 23, quasi in pari solo grazie a un'operazione (long sull'indice Nasdaq 100, +373.830 $ in tre giorni); gli altri long hanno perso, soprattutto su BTC.

**Per moneta** (prime 12 per importanza)

| Moneta | Lato | Operazioni | Chiuse in utile | Totale con le aperte |
|---|---|---|---|---|
| xyz:SILVER | short | 1 | 1/1 | +1.867.992 $ |
| BTC | long/short | 23 | 9/23 | −616.209 $ |
| xyz:XYZ100 | long/short | 3 | 1/3 | +335.921 $ |
| ZEC | short | 4 | 1/4 | +237.107 $ |
| WLD | short | 1 | ancora aperta | +208.182 $ |
| TRUMP | short | 1 | ancora aperta | +175.087 $ |
| ORDI | short | 1 | ancora aperta | +170.942 $ |
| INIT | short | 2 | 2/2 | +140.351 $ |
| STRK | short | 1 | ancora aperta | +138.648 $ |
| VVV | short | 2 | 0/2 | −88.672 $ |
| xyz:SP500 | short | 1 | 0/1 | −81.150 $ |
| FIL | short | 1 | ancora aperta | +63.892 $ |

Monete in utile: 47 su 60.

**Per mese** (realizzato netto = guadagni e perdite incassati nel mese, meno commissioni, più funding; la colonna 'conto' è la variazione del risultato del conto, che comprende le posizioni aperte ed è presa da punti settimanali)

| Mese | Realizzato netto | di cui argento | Variazione conto (perp) | Aperture | Chiusure |
|---|---|---|---|---|---|
| 2025-11 | −64.705 $ |  | +423.558 $ | 3 | 4 |
| 2025-12 | +200.469 $ |  | +18.806 $ | 17 | 11 |
| 2026-01 | +864.776 $ | +756.025 $ | −99.413 $ | 21 | 13 |
| 2026-02 | −162.254 $ | +174.331 $ | +1.022.504 $ | 9 | 5 |
| 2026-03 | +329.961 $ | +150.005 $ | +477.342 $ | 6 | 5 |
| 2026-04 | +34.143 $ | +43.920 $ | +118.582 $ | 23 | 21 |
| 2026-05 | +162.758 $ | +39.019 $ | −40.384 $ | 14 | 16 |
| 2026-06 | +61.047 $ | +124.141 $ | +403.754 $ | 4 | 10 |
| 2026-07 | +94.403 $ |  | +248.106 $ | 0 | 2 |
| 2026-08 | +240.255 $ | +197.734 $ | −259.798 $ | 2 | 5 |
| 2026-09 | +177.409 $ | +93.456 $ | +44.962 $ | 3 | 2 |
| 2026-10 | +13.256 $ |  | +115.188 $ | 4 | 1 |
| 2026-11 | +921.189 $ | +188.481 $ | +805.396 $ | 1 | 9 |
| 2026-12 | +22.837 $ |  | +23.267 $ | 1 | 1 |

Mesi con realizzato positivo: 12 su 14 (10 su 14 togliendo l'argento). Il primo e l'ultimo mese sono parziali.

**Abilità ripetuta o colpo singolo?** Tutte e due le cose, e vanno tenute separate:
- *Ripetuto*: lo short sulle monete minori dopo i rialzi. 64 operazioni su 47 monete, 31 chiuse in utile su 43, 42 monete in utile su 47, totale +1.630.429 $ (chiuse +693.631 $, incassato su aperte +634.605 $, non incassato +302.193 $); le 3 monete migliori fanno il 39%, la peggiore −88.304 $.
- *Quanto ha aiutato il mercato*: il vento era a favore. Delle 47 monete, 41 sono scese dal 19/11/2025 a oggi (variazione mediana −64%). Ma uno short passivo (stessa quantità tenuta ferma, pesi uguali, sulle stesse 47 monete per tutto il periodo) avrebbe reso solo circa +13% del valore iniziale, perché VVV è salita fino a 31 volte (oggi 20 volte); senza VVV +56%. 10 monete su 47 sono almeno raddoppiate in qualche momento. Quindi il suo risultato non dipende solo dalla direzione: dipende anche dalla dimensione data a ogni moneta e dal momento d'ingresso e di ricopertura. Quanto pesi ciascuna delle due cose, con un solo anno, non si può separare.
- *Colpo singolo*: l'argento (+1,87 M$): venduto da 110 $ in su dal 26/01/2026 dopo un rialzo del 39% in un mese; il 30/01/2026 il prezzo è crollato del 27% in un giorno e 756.025 $ sono stati incassati già nel primo mese. Poi ha continuato a rivendere i rimbalzi e a ricomprare più in basso fino al 20/11/2026 (197 ordini di vendita, 137 di ricopertura): stessa tecnica delle monete minori, ma un solo mercato e una dimensione (4,29 M$) pari a 1,5 volte il conto. Il funding qui lo ha pagato il mercato a lui (+100.880 $).
- *Ripetuto in negativo*: BTC ed ETH, 15 in utile su 36, −559.594 $.

Due avvertenze sui conti. (1) Fra le chiuse in utile ci sono 3 chiusure d'ufficio per ritiro dal listino (USTC, IP, ZEREBRO): netto delle tre operazioni +58.874 $, di cui +41.411 $ nell'esecuzione di regolamento; l'uscita non è stata una sua scelta. (2) Il risultato ricostruito dalle esecuzioni e quello della serie del conto differiscono di −109.258 $ (3,3% del risultato del periodo): la causa principale è il non realizzato delle posizioni già aperte all'inizio, che non è noto (dettagli nella nota di ricostruzione).

Grado di certezza: **alto** sui numeri delle operazioni (quadrano con le esecuzioni; resta lo scarto di −109.258 $ con la serie del conto); **basso** sulla lettura 'abilità': 12 mesi, un solo tipo di mercato (monete minori in discesa), direzione e scelte non separabili.

## 6. BTC ed ETH, e confronto con la simulazione delle regole di W3.2

Uso: solo contesto, **mai segnale**. **Attenzione: 'W3.2' qui è la simulazione delle regole di W3.2 applicate al passato** (`research/uscite/percorsi.csv`). W3 è in uso dal 12/11/2026 e W3.2 dal 22/11/2026: per quasi tutto il periodo l'utente non aveva quelle posizioni. Le sue operazioni su BTC ed ETH sono 36 (comprese 2 operazioni-polvere), 19 chiuse entro 24 ore: lui qui ha operato in giornata con importi molto grandi, la regola simulata tiene la posizione per mesi. Il confronto dice solo se, mentre lui operava, era dallo stesso lato della regola simulata.

Simulazione delle regole di W3.2 nello stesso periodo (per le posizioni aperte: sola variazione di prezzo a favore, all'ultimo prezzo disponibile):

| Moneta | Lato | Dal | Al | Ingresso | Risultato |
|---|---|---|---|---|---|
| BTC | short | 01/12/2025 | 27/04/2026 | 90.270 $ | +11,9% |
| BTC | short | 25/05/2026 | 20/08/2026 | 76.988 $ | +5,7% |
| BTC | long | 24/08/2026 | 09/11/2026 | 77.812 $ | −4,1% |
| BTC | short | 16/11/2026 | aperta (prezzo 52.112 $) | 65.286 $ | +20,2% |
| ETH | short | 04/05/2026 | 19/08/2026 | 2.320 $ | +4,9% |
| ETH | long | 24/08/2026 | 02/11/2026 | 2.466 $ | −7,4% |
| ETH | short | 09/11/2026 | aperta (prezzo 1.584 $) | 2.125 $ | +25,5% |

Le sue operazioni rispetto alla regola simulata (lato della simulazione nel giorno in cui lui ha aperto):

| Rispetto alla simulazione di W3.2 | Sue operazioni | In utile | Entro 24 ore | Suo netto |
|---|---|---|---|---|
| simulazione fuori dal mercato | 16 | 8 | 7 | +44.715 $ |
| lato opposto | 6 | 2 | 1 | −386.205 $ |
| stesso lato | 14 | 5 | 11 | −218.104 $ |
| **Totale** | 36 | 15 | 19 | −559.594 $ |

Le 11 operazioni con risultato oltre ±20.000 $ (elenco completo in `tab_confronto_w32.csv`):

| Moneta | Lato | Aperta (UTC) | Durata | Esposizione massima | Netto | Simulazione W3.2 | Chi era dal lato giusto in quella finestra |
|---|---|---|---|---|---|---|---|
| BTC | short | prima del 19/11/2025 | non nota | 650.951 $ | +24.244 $ | fuori | — |
| BTC | long | 19/11/2025 23:47 | 26 giorni | 585.614 $ | −38.259 $ | fuori | — |
| BTC | short | 18/12/2025 21:06 | 11 ore | 5.103.479 $ | −91.636 $ | short | nessuno dei due |
| BTC | long | 27/01/2026 02:03 | 15 giorni | 1.728.000 $ | −384.514 $ | short | regola simulata |
| ETH | long | 02/02/2026 07:02 | 4 giorni | 111.425 $ | −23.115 $ | fuori | — |
| ETH | short | 12/03/2026 14:00 | 18 giorni | 4.038.180 $ | +103.672 $ | fuori | — |
| BTC | short | 02/04/2026 01:54 | 12 giorni | 2.014.080 $ | −51.273 $ | short | nessuno dei due |
| ETH | short | 02/04/2026 01:56 | 10 giorni | 1.116.300 $ | −56.086 $ | fuori | — |
| ETH | short | 22/04/2026 05:24 | 8 giorni | 5.572.656 $ | +28.126 $ | fuori | — |
| BTC | short | 05/06/2026 20:10 | 36 minuti | 13.189.396 $ | −99.332 $ | short | nessuno dei due |
| BTC | short | 03/12/2026 06:41 | 2 ore | 3.018.822 $ | +23.265 $ | short | entrambi |

- Giorni (fine giornata, sua esposizione netta su BTC+ETH contro il lato della simulazione su BTC): stesso lato 102, lato opposto 50, lui senza posizione 181, simulazione fuori 48.
- **Lato opposto alla simulazione**: 6 operazioni, 2 in utile, −386.205 $. Quasi tutta la perdita è il long su BTC comprato in discesa (27/01/2026–11/02/2026) mentre la regola simulata era short: in quella finestra la regola simulata era dal lato giusto.
- **Stesso lato della simulazione**: 14 operazioni, 5 in utile, −218.104 $: essere dallo stesso lato non è bastato, perché è entrato e uscito in poche ore perdendo sui movimenti brevi.
- In sintesi: su BTC ed ETH, nel periodo visibile, il risultato di questo wallet è −559.594 $. Le sue mosse su BTC/ETH non confermano né smentiscono le regole di W3.2: gli orizzonti sono diversi e il confronto è con una simulazione, non con posizioni reali dell'utente.

Grado di certezza: **alto** sui suoi numeri; **basso** sul confronto (simulazione e non posizioni reali; ore contro mesi; la simulazione su ETH risulta fuori fino a maggio 2026).

## 7. Mosse future: dichiarate, non previste

Sono solo gli ordini lasciati in attesa al 04/12/2026 e ciò che ha fatto in passato. Possono essere cancellati in qualsiasi momento.

- **243 ordini, tutti di vendita a prezzo limite, tutti sopra il prezzo attuale**, su 20 mercati, per 8,13 M$. Nessuno è 'solo per ridurre': se eseguiti aprono o aumentano posizioni short. Nessun ordine di acquisto, nessuno stop, nessuna presa di profitto.
- **BTC: 4 ordini fra 57.370 $ e 57.410 $ per 3,87 M$. Sono il resto non eseguito degli ordini con cui ha aperto lo short del 03/12/2026**: inseriti fra le 06:41:18 e le 06:41:45 UTC, negli stessi secondi dell'apertura (06:41:16); uno è stato eseguito in parte (restano 7,38 BTC su 20); lo short (3,02 M$ a 57.376 $) è stato chiuso alle 08:37 con +23.265 $ e questi ordini sono rimasti in attesa. Non sappiamo se sia una scelta o un residuo dimenticato. All'inserimento erano a ridosso del prezzo; il +10% di distanza di oggi (prezzo circa 52.112 $) nasce dal calo successivo. Per confronto, le regole di W3.2 sono short su BTC dal 16/11/2026 a 65.286 $: stessa direzione, ma questo resta contesto e non segnale.
- **Gli altri 239 ordini (4,26 M$) sono stati messi lontani apposta**: il giorno dell'inserimento erano già a +70% dal prezzo (mediana; quartili +35% e +122%); 54 sono stati inseriti nello stesso minuto in cui apriva una posizione su quella moneta. Da allora i prezzi sono scesi e oggi distano fra +75% e +2.094% (mediana +380%); l'argento a 90–131 $ con il prezzo a circa 44 $; età mediana 185 giorni, il più vecchio 309. **Nessun prezzo è mai stato toccato dopo l'inserimento** (0 su 239, sui massimi giornalieri).
- **Che cosa si può dire**: sono ordini lasciati aperti da mesi a prezzi lontani. In 15 mercati su 19 il primo ordine sta sopra il prezzo medio a cui era entrato l'ultima volta (mediana +9%). Se un prezzo arrivasse a quei livelli e l'ordine fosse ancora lì, si eseguirebbe una vendita: questo è meccanico; che cosa ne farebbe poi non lo sappiamo. Per 12 mercati ci sono ordini ma nessuna posizione; 13 posizioni aperte non hanno alcun ordine (né per aumentare né per chiudere).

Scala per mercato (prezzo attuale: dalla posizione se c'è, altrimenti dall'ultima candela giornaliera; 'all'inserimento' = distanza dalla chiusura del giorno in cui l'ordine è stato messo, mediana dei livelli; * = ordini inseriti nello stesso minuto di un'apertura):

| Mercato | Livelli | Valore | Prezzo ora | Dal livello | Al livello | Distanza oggi | Distanza all'inserimento | Primo livello rispetto al suo ultimo prezzo d'ingresso | Posizione ora | Inseriti |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC * | 4 | 3.867.238 $ | 52.112 | 57.370 | 57.410 | +10% … +10% | +9% | +0% | nessuna | 03/12/2026 |
| xyz:SILVER | 21 | 1.203.150 $ | 43,872 | 90 | 131 | +105% … +199% | +12% | −2% | nessuna | 29/01/2026–17/04/2026 |
| TRUMP | 31 | 662.000 $ | 0,82395 | 3,1 | 7 | +276% … +750% | +57% | +4% | −46.965 $ | 13/06/2026–28/08/2026 |
| ORDI * | 31 | 430.650 $ | 2,506 | 7 | 24,5 | +179% … +878% | +84% | −9% | −2.757 $ | 16/04/2026–24/04/2026 |
| WLD | 44 | 312.252 $ | 0,22828 | 0,68 | 1,45 | +198% … +535% | +114% | +24% | −11.300 $ | 01/06/2026–17/06/2026 |
| SAND * | 16 | 286.100 $ | 0,032344 | 0,084 | 0,27 | +160% … +735% | +151% | +1% | nessuna | 07/10/2026 |
| ZRO | 12 | 243.000 $ | 0,850771 | 2,6 | 3,85 | +206% … +353% | +46% | +8% | −2.978 $ | 11/02/2026 |
| APE * | 12 | 177.900 $ | 0,04482 | 0,224 | 0,404 | +400% … +801% | +80% | +28% | nessuna | 25/04/2026 |
| INIT | 7 | 177.500 $ | 0,11466 | 0,3 | 0,7 | +162% … +511% | +239% | +41% | nessuna | 16/02/2026–11/11/2026 |
| BIO * | 10 | 159.350 $ | 0,013674 | 0,071 | 0,3 | +419% … +2.094% | +241% | +49% | nessuna | 16/04/2026–03/05/2026 |
| NIL * | 10 | 142.400 $ | 0,039957 | 0,151 | 0,5 | +278% … +1.151% | +85% | +15% | nessuna | 24/09/2026 |
| FARTCOIN * | 4 | 114.000 $ | 0,07813 | 0,27 | 0,3 | +246% … +284% | +40% | +4% | nessuna | 08/04/2026 |
| CHIP * | 11 | 109.250 $ | 0,024445 | 0,145 | 0,275 | +493% … +1.025% | +74% | +21% | −1.711 $ | 22/04/2026 |
| RESOLV | 4 | 72.000 $ | 0,011807 | 0,15 | 0,2 | +1.170% … +1.594% | +62% | +15% | nessuna | 11/03/2026 |
| STRK | 7 | 57.150 $ | 0,0351 | 0,129 | 0,199 | +268% … +467% | +54% | −16% | −158 $ | 10/10/2026 |
| MET | 7 | 49.300 $ | 0,15648 | 0,59 | 0,85 | +277% … +443% | +59% | +34% | −117 $ | 08/10/2026 |
| kPEPE * | 6 | 37.300 $ | 0,003248 | 0,0057 | 0,007 | +75% … +116% | +25% | +11% | nessuna | 30/10/2026 |
| BERA | 2 | 10.750 $ | 0,07357 | 1,05 | 1,1 | +1.327% … +1.395% | +49% | +9% | −1.251 $ | 12/02/2026 |
| MEME | 1 | 10.400 $ | 0,000387 | 0,00104 | 0,00104 | +169% … +169% | +87% | — | nessuna | 01/06/2026 |
| AZTEC | 3 | 7.500 $ | 0,007709 | 0,04 | 0,06 | +419% … +678% | +55% | +6% | nessuna | 20/02/2026 |

Che cosa diventerebbe l'esposizione (oggi 97.886 $, 0,04 volte il conto):

| Se si eseguissero… | Ordini | Valore | Esposizione risultante | Volte il conto |
|---|---|---|---|---|
| gli ordini entro +25% dal prezzo | 4 | 3.867.238 $ | 3.965.124 $ | 1,50 |
| gli ordini entro +100% dal prezzo | 8 | 3.891.038 $ | 3.988.924 $ | 1,51 |
| gli ordini entro +200% dal prezzo | 40 | 5.209.588 $ | 5.307.474 $ | 2,01 |
| gli ordini entro +500% dal prezzo | 179 | 6.990.640 $ | 7.088.526 $ | 2,69 |
| solo il primo livello di ogni mercato | 20 | 1.456.600 $ | 1.554.486 $ | 0,59 |
| tutti | 243 | 8.129.190 $ | 8.227.076 $ | 3,12 |

Gli ordini su BTC sono gli unici a distanza di un movimento ordinario. Elenco completo dei livelli in `tab_scala_ordini.csv`.

**Che cosa ha fatto in passato, con la frequenza** (quante volte / su quante):

| Comportamento | Casi | % | Nota |
|---|---|---|---|
| Operazioni aperte al ribasso (short) | 103/126 | 82% | tutte le operazioni ricostruite |
| Operazioni su monete minori al ribasso | 64/67 | 96% |  |
| Ha aperto lo short su una moneta minore dopo 7 giorni di rialzo (escluso il giorno d'ingresso) | 42/48 | 88% | mediana +20%; base sulle stesse monete −3%; 49 operazioni con inizio visibile su 36 monete |
| …e quel rialzo era almeno del 20% | 23/48 | 48% | sulle stesse monete solo il 7% delle settimane è a +20% o più |
| Stessa misura fino al suo prezzo di vendita (comprende il giorno d'ingresso) | 43/48 | 90% | mediana +32%; in parte meccanico: un ordine limite sopra il mercato si esegue solo se il prezzo sale |
| 7 giorni dopo il primo short il prezzo era più basso del suo prezzo di vendita | 35/49 | 71% | mediana −11% (base −3%); a 30 giorni −26% (base −9%) |
| Ha aggiunto alla posizione a un prezzo peggiore del proprio prezzo medio | 715/1227 | 58% | solo operazioni con prezzo medio noto senza stime; pesate per valore 53% |
| Operazioni andate contro di almeno il 20% dal primo ingresso in cui ha aggiunto ancora | 15/23 | 65% | definizione diversa dalla riga sopra: almeno un'aggiunta fatta a un prezzo oltre il 10% contro il primo ingresso |
| …e l'operazione andata contro del 20% si è poi chiusa in utile | 9/17 | 53% | 6 sono ancora aperte |
| Short su moneta minore: la prima volta che il prezzo è sceso del 20% sotto il suo prezzo medio, ha ricomprato una parte entro 3 giorni | 10/44 | 23% | in 23 casi su 44 aveva già ricomprato qualcosa prima |
| Ricoperture su monete minori fatte in guadagno rispetto al suo prezzo medio | 268/425 | 63% | guadagno mediano alla ricopertura 9%; un quarto oltre il 30% |
| Operazioni chiuse con più ordini scaglionati (non in una volta sola) | 70/103 | 68% | escluse 2 operazioni-polvere |
| Short su monete minori chiusi in utile | 31/43 | 72% |  |
| Posizioni aperte oggi ridotte a una 'coda' (meno del 10% della quantità massima avuta) | 6/18 | 33% | escluse le 3 posizioni senza esecuzioni visibili |
| Dopo aver chiuso una moneta l'ha riaperta entro 30 giorni | 50/93 | 54% | operazioni chiuse da almeno 30 giorni |
| Operazioni su BTC ed ETH chiuse entro 24 ore | 19/36 | 53% | comprese 2 operazioni-polvere |
| Operazioni su BTC ed ETH chiuse in utile | 15/36 | 42% | netto complessivo −559.594 $ |
| Ordini in attesa oggi che sono vendite a prezzo limite sopra il mercato (nessuno stop fra questi) | 243/243 | 100% |  |
| Operazioni finite con una liquidazione | 3/126 | 2% | tutte piccole: vedi sezione 3 |

Grado di certezza: **alto** sugli ordini (fotografia del 04/12/2026); **medio** sulle frequenze (un solo anno, un solo tipo di mercato). Nessuna di queste frequenze è una previsione.

## 8. Depositi e prelievi (separati dal risultato)

| Giorno | Movimento | $ | Nota |
|---|---|---|---|
| 15/03/2025 | deposito | +199.925 $ |  |
| 23/04/2025 | deposito | +103.501 $ |  |
| 23/04/2025 | deposito | +101.967 $ |  |
| 24/04/2025 | deposito | +38.849 $ |  |
| 09/07/2025 | deposito | +1.000.000 $ |  |
| 04/08/2025 | ricevuto da altro indirizzo | +1.035 $ |  |
| 26/08/2025 | ricevuto da altro indirizzo | +1.053.033 $ | 239 UETH |
| 02/10/2025 | prelievo | −400.000 $ |  |
| 28/10/2025 | prelievo | −3.900.000 $ |  |
| 28/10/2025 | prelievo | −80.515 $ |  |
| 03/11/2025 | ricevuto da altro indirizzo | +1.089.329 $ | 294 UETH |
| 06/11/2025 | deposito | +1.400.359 $ |  |
| 20/04/2026 | prelievo | −500.000 $ |  |
| 07/08/2026 | invio verso HyperEVM | −1.000.000 $ |  |
| 07/08/2026 | invio verso HyperEVM | −1.000.000 $ |  |
| 03/12/2026 | invio verso HyperEVM | −1.000.000 $ |  |

- Entrate 4,99 M$ (depositi 2,84 M$ + 2,14 M$ ricevuti da altri indirizzi, quasi tutti in ETH), uscite 7,88 M$ (prelievi 4,88 M$ + 3,00 M$ inviati verso HyperEVM). Saldo: ha portato fuori 2,89 M$ più di quanto ha messo, e sul conto restano 2,64 M$: la somma, +5,53 M$, è il risultato di tutta la storia.
- **Ha portato fuori fondi a blocchi grandi.** L'uscita più grande è di ottobre 2025: 4,38 M$, quando il risultato cumulato era +2,08 M$; sul conto sono rimasti 200.000 $, e in novembre 2025 ha rimesso 2,49 M$. Dopo, solo uscite: 0,50 M$ in aprile 2026, 2,00 M$ in agosto 2026, 1,00 M$ in dicembre 2026.
- Nel periodo visibile ha fatto entrare 0 $ e uscire 3,50 M$.
- Il 09/07/2025 ha depositato 1,00 M$; nelle due settimane successive il risultato del conto è passato da +78.165 $ a −857.465 $ (−935.630 $): un deposito grande è arrivato subito prima della perdita più grande. Con quali operazioni, non si vede.

Grado di certezza: **alto** sui movimenti; **nullo** su dove vanno i fondi dopo l'uscita e su chi possiede gli indirizzi di provenienza.

## 9. Che cosa NON possiamo sapere

- **La storia prima del 19/11/2025**: circa un terzo dell'attività (95,55 M$ di scambi su 286,74 M$) non è visibile. In quel tratto il conto ha prima perso 1,09 M$ e poi ne ha guadagnati 3,17 M$: non sappiamo con quali monete né con quale metodo. Tutto ciò che è scritto qui vale per l'ultimo anno.
- **Altri conti dello stesso proprietario**: riceve fondi da tre indirizzi e ne invia verso HyperEVM; non possiamo sapere se ha altri wallet, conti su altre piattaforme o conti collegati non dichiarati.
- **Coperture fuori da Hyperliquid**: gli short sulle monete minori potrebbero coprire monete possedute altrove (per esempio ricevute come investitore o come compenso). In quel caso il 'guadagno' visto qui sarebbe solo metà della storia e il suo 'pensiero' sarebbe proteggere un patrimonio, non scommettere al ribasso. Lo stesso vale per l'argento.
- **Spot e staking**: nel periodo non compra né vende monete vere; i 533 ETH ricevuti nel 2025 non sono più sul conto e non sappiamo a che prezzo sono stati venduti. Ha 10.633 HYPE in staking e un token (MAX) senza prezzo; il risultato totale del conto comprende circa 0,29 M$ di spot/staking che qui non è analizzato.
- **Gli ordini cancellati e le decisioni manuali**: vediamo solo gli ordini in attesa oggi. Non sappiamo quante volte ha messo e tolto ordini, né se ha usato stop poi cancellati o chiuso a mano a livelli prefissati. Per gli ordini rimasti su BTC non sappiamo se siano una scelta o un residuo.
- **Le intenzioni**: le frequenze misurano che cosa ha fatto, non perché. Non sappiamo perché da giugno 2026 ha operato meno, né che cosa farebbe se gli ordini lontani venissero eseguiti. Un comportamento visto per un anno in un mercato in discesa può cambiare se il mercato cambia.
- **Selezione**: questo wallet è stato scelto perché ha guadagnato. Chi ha usato lo stesso metodo e ha perso non lo stiamo guardando.

## 10. Che cosa può imparare l'utente (osservazioni, non consigli)

1. **Il risultato è molto concentrato.** Una operazione (argento) vale il 58% del totale e senza le 3 migliori le operazioni chiuse sono a −240.174 $. Visto da fuori il totale sembra il frutto di un anno intero, ma il grosso viene da pochi giorni di gennaio 2026. Vale per qualsiasi wallet: prima del totale, guardare che cosa resta togliendo le 3 operazioni migliori.
2. **La parte che si è ripetuta è una sola.** Short su monete minori arrivati dopo un rialzo (mediana +20% nei 7 giorni prima escluso il giorno d'ingresso, +32% fino al suo prezzo), con ordini limite e posizioni piccole (di solito il 3,6% del conto): 31 chiuse in utile su 43. Il mercato ha aiutato (41 monete su 47 scese), ma uno short passivo sulle stesse monete avrebbe reso circa +13%: dimensione e momento hanno contato. È un metodo che va contro il movimento; le regole di W3.2 lo seguono: sono due cose diverse.
3. **Le perdite grandi che vediamo vengono da posizioni grandi.** Le monete minori gli sono andate contro anche del 100–800% con perdite contenute, perché ogni posizione pesava pochi punti percentuali del conto. Le perdite pesanti sono il long su BTC mediato in discesa (−384.514 $, −13% del conto) e, prima del periodo visibile, il −65% di luglio 2025 (di cui non si vedono le operazioni). Fra gli ordini di oggi non ci sono stop; se ne abbia usati di manuali o poi cancellati non si vede.
4. **Su BTC ed ETH il risultato è negativo.** 15 operazioni in utile su 36, −559.594 $, in gran parte in giornata con importi molto grandi (fino a 3,7 volte il conto per mezz'ora). Ha perso sia quando era dal lato opposto alla simulazione delle regole di W3.2 sia quando era dallo stesso lato. Le sue mosse su BTC/ETH non aggiungono informazione alla strategia settimanale dell'utente.
5. **Da giugno 2026 ha operato poco e ha fatto uscire fondi.** Da giugno a novembre 2026 ha aperto da 0 a 4 operazioni al mese, oggi l'esposizione è pari al 4% del conto e nel periodo sono usciti 3,50 M$. Il calo di attività è arrivato quando le monete su cui era short erano già scese (a inizio giugno 2026: mediana −43% dal 19/11/2025, metà dei casi fra −60% e −23%). Il motivo non è noto.
6. **Aspetti sfavorevoli da non dimenticare.** Lo short senza stop visibile con aggiunte in salita ha una perdita potenziale non limitata su ogni posizione (VVV è arrivata a 31 volte). Il funding sugli short di monete minori è costato il 12% del risultato lordo. Gli ordini residui su BTC, se eseguiti, aprirebbero uno short da 1,5 volte il conto senza uscita visibile. E un anno senza incidenti gravi non dimostra che il metodo sia sicuro: l'unico calo grande che vediamo (luglio 2025) è fuori dal periodo ricostruito.

## Incongruenze e avvertenze sui dati della ricostruzione

- Tabella delle operazioni e file dati coincidono (126 operazioni, stesso netto): sì. Continuità delle esecuzioni e identificativi delle operazioni ricalcolati qui da zero: coincidono (123 operazioni dalle esecuzioni + 3 senza esecuzioni).
- 2 operazioni sono residui di pochi dollari lasciati da un'inversione (esposizione massima 15 $, 1 $): una ha un rendimento di −3.876% perché le è stato attribuito il funding di un giorno intero. Contano nel numero delle operazioni (126, 105 chiuse, 36 su BTC ed ETH) e in tutti i totali in dollari; sono escluse solo dalle statistiche in percentuale e sul numero di ordini (103 chiuse).
- Le '3 liquidazioni' esistono ma sono minuscole: 93.329 $ liquidati in tutto, risultato −2.939 $; quella su LIT è avvenuta in guadagno (+1.446 $), cosa insolita per una liquidazione vera: potrebbe essere una chiusura forzata di altro tipo. Non sono un evento di rischio.
- Gli '8,1 M$ di ordini su 20 monete' non sono soprattutto monete minori: 3.867.238 $ (48%) sono il resto non eseguito di 4 ordini su BTC inseriti il 03/12/2026 insieme all'apertura di uno short poi chiuso, e 1.203.150 $ sono sull'argento.
- 'Depositi 4,99 M$' comprende 2.143.397 $ ricevuti da altri indirizzi (quasi tutti in ETH, valutati al giorno dell'arrivo), non depositi veri; 'uscite 7,88 M$' comprende 3.000.000 $ inviati verso HyperEVM, che potrebbero essere rimasti suoi.
- Il netto delle operazioni chiuse (+2,26 M$) non è tutto il realizzato: altri +634.605 $ sono già stati incassati sulle 21 operazioni ancora aperte (ricoperture parziali). Realizzato netto del periodo: +2,90 M$.
- `netto_pct` delle operazioni è calcolato sull'esposizione massima dell'operazione, non sul conto: un −22% su BTC long è stato circa il −13% del conto.
- Scarto fra risultato ricostruito e serie del conto: −109.258 $ (3,3% del risultato del periodo), dichiarato dalla ricostruzione e non chiudibile con questi dati.
- Tre chiusure d'ufficio per ritiro dal listino (USTC, IP, ZEREBRO) contano fra le operazioni chiuse in utile: netto +58.874 $.
- Il confronto della sezione 6 usa la simulazione delle regole di W3.2 (percorsi.csv), non posizioni reali: W3 è in uso dal 12/11/2026, W3.2 dal 22/11/2026; il risultato delle posizioni simulate ancora aperte è ricalcolato all'ultimo prezzo.
- La serie del conto mostra a luglio 2025 (prima del periodo visibile) un calo di circa 1,09 M$ in quattro settimane: non era tra i fatti riportati dalla ricostruzione.

## File

- `analisi.py`: rigenera questa nota, `analisi_2fcb.json` e le tabelle `tab_*.csv` (senza rete; `--candele` riscarica le candele giornaliere pubbliche).
- `tab_candele.csv`: candele giornaliere pubbliche di Hyperliquid (per BTC ed ETH si usano `data/spot.csv` e `data/eth_spot.csv` fin dove arrivano).
- `tab_per_mese.csv`; `tab_per_moneta.csv`; `tab_short_passivo.csv`; `tab_scala_ordini.csv`; `tab_esposizione_giornaliera.csv`; `tab_confronto_w32.csv`; `tab_ingressi.csv`; `tab_quando_va_contro.csv`.
