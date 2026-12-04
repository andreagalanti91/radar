# Wallet seguito 1 · analisi delle operazioni

Indirizzo `0x2fcb6898d5a0623de19c3691904927685014c4d8` (Hyperliquid) · dati al 04/12/2026 · periodo visibile: dal 19/11/2025 al 03/12/2026 (12,4 mesi). Rigenerabile con `python3 research/wallet_seguiti/analisi.py`.

Questa è una descrizione di ciò che il wallet ha fatto, non una previsione né un consiglio: non è una consulenza finanziaria. Serve come contesto, mai come segnale per W3.2.

Parole usate: **short** = scommessa al ribasso (guadagna se il prezzo scende); **long** = al rialzo; **ordine limite** = ordine lasciato a un prezzo fisso, che si esegue solo se il mercato ci arriva; **ordine a mercato** = eseguito subito al prezzo che c'è; **esposizione** = valore in dollari delle posizioni; **funding** = piccolo interesse che chi tiene una posizione su questi contratti paga o riceve ogni ora; **mediana** = il valore di mezzo (metà dei casi sta sopra, metà sotto).

## Il suo metodo in breve

- È un venditore allo scoperto paziente: 103 operazioni su 126 sono al ribasso (short), quasi sempre su monete minori (64 operazioni su 47 monete).
- Vende dopo i rialzi forti: nei 7 giorni prima dei suoi short su monete minori il prezzo era salito in 43/48 casi, con un rialzo mediano del 32%.
- Entra a scaglioni con ordini a prezzo limite (77% del valore), senza stop; se il prezzo gli va contro di solito aggiunge, poi ricompra a pezzi quando scende.
- Dal 19/11/2025 ha incassato +2,90 M$ netti, ma +1,87 M$ vengono da una sola operazione (short sull'argento); senza le 3 migliori le operazioni chiuse sono a −240.174 $.
- Su BTC ed ETH, dove opera soprattutto in giornata, ha perso 559.594 $ (15 operazioni in utile su 36).
- Oggi è quasi fermo (esposizione 98.629 $ su un conto di 2,64 M$) ma ha 243 ordini di vendita in attesa per 8,13 M$: 3,87 M$ su BTC a circa 57.370 $ (+10% dal prezzo), gli altri fra +75% e +2.094% sopra i prezzi attuali.
- Prima del periodo visibile, a luglio 2025, il conto ha perso circa 1,09 M$ in quattro settimane (−65% del capitale di allora): il metodo senza stop ha già avuto un episodio molto pesante.

## 1. Chi è, in sintesi

Un operatore che lavora quasi solo al ribasso, con molte posizioni piccole su monete minori tenute per settimane o mesi e, ogni tanto, poche posizioni molto grandi su BTC, ETH, argento e indici di borsa (i mercati del dex `xyz` di Hyperliquid replicano materie prime, indici e azioni).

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
- **Attività**: 26.682 esecuzioni in 12,4 mesi: non è uno che fa 'poche mosse'; sono poche le *idee*, ma ognuna è eseguita con decine o centinaia di piccoli ordini.

Grado di certezza: **alto** per il periodo visibile (le posizioni ricostruite coincidono con quelle del conto); **nullo** per marzo–novembre 2025, che non si vede.

## 2. Come entra

- **Con ordini limite, non a mercato**: il 77% del valore entrato è passato da ordini limite (monete minori 88%, BTC ed ETH 69%). Lascia l'ordine e aspetta che il prezzo ci arrivi.
- **A scaglioni**: su 106 operazioni, 30 sono entrate con un solo ordine, 39 con 2–5, 26 con 6–20 e 11 con più di 20 (massimo 219, lo short sull'argento). Mediana 3 ordini.
- **Aggiunge più spesso contro che a favore**: su 1.351 aggiunte, 792 (59%) sono state fatte a un prezzo peggiore del suo prezzo medio (per uno short: vende ancora più in alto, cioè quando il prezzo gli è andato contro); 1.055 (78%) a un prezzo più alto dell'ordine precedente. In pratica costruisce una scala di vendite verso l'alto.
- **Ampiezza della scala**: nelle 60 operazioni con almeno 3 ordini d'ingresso, la distanza fra il primo ordine e il più lontano contro di lui è 6,9% (mediana); in un quarto dei casi oltre il 14%, nel caso estremo 246%. Fra un ordine e il successivo la distanza tipica è piccola (0,21%): molti ordini ravvicinati.

**Che cosa aveva fatto il prezzo prima del primo ingresso** (variazione rispetto alla chiusura di 1, 7 e 30 giorni prima; fra parentesi la variazione di un giorno qualunque della stessa moneta nello stesso periodo):

| Ingressi | N. | 1 giorno | 7 giorni | 30 giorni | Saliti in 7 giorni | Saliti ≥ 20% in 7 giorni |
|---|---|---|---|---|---|---|
| Monete minori · short | 49 | +6,8% (−0,3%) | +32% (−3%) | +43% (−5%) | 43/48 | 31/48 |
| Materie prime (xyz) · short | 4 | +3,8% (+0,2%) | +15% (+1%) | +27% (+3%) | 4/4 | 1/4 |
| Azioni (xyz) · short | 8 | +2,1% (+0,1%) | +29% (−0%) | +86% (−3%) | 6/8 | 5/8 |
| BTC ed ETH · short | 22 | −0,7% (−0,1%) | +1% (−1%) | +5% (−0%) | 13/22 | 0/22 |
| BTC ed ETH · long | 10 | −0,5% (−0,1%) | +1% (−1%) | −2% (−0%) | 6/10 | 0/10 |
| Materie prime (xyz) · long | 7 | −1,6% (+0,2%) | −6% (+1%) | −8% (+3%) | 2/7 | 0/7 |

Lettura: sulle monete minori **vende i rialzi forti**. Il primo short arriva dopo una settimana in cui la moneta è salita in 43/48 casi (in 31/48 di almeno il 20%), mentre in una settimana qualunque le stesse monete scendevano del 3%. Guardando tutti i 1.017 ordini di vendita su monete minori (non solo il primo): rialzo mediano a 7 giorni +27%, a 30 giorni +75%. Stesso schema su argento e azioni. Su BTC ed ETH invece non c'è nessuno schema: entra dopo movimenti piccoli in entrambe le direzioni; i long su BTC di gennaio–febbraio 2026 sono acquisti durante una discesa.

**Orari e giorni** (solo i 848 ordini a mercato dicono quando decide: un ordine limite si esegue quando il prezzo ci arriva). Ora italiana: 00–06 → 200, 06–12 → 303, 12–18 → 31, 18–24 → 314. Quasi mai attivo fra le 12 e le 18 italiane. Giorni: lun 123, mar 103, mer 175, gio 195, ven 146, sab 44, dom 62: lavora soprattutto nei giorni feriali, meno nel fine settimana.

Grado di certezza: **alto** su limite/mercato e scaglioni (dato diretto delle esecuzioni); **medio-alto** sui rialzi precedenti (candele giornaliere, 49 ingressi); **basso** per BTC/ETH e materie prime long (pochi casi, nessuno schema chiaro).

## 3. Come esce

- **A pezzi**: su 103 operazioni chiuse, 33 chiuse con un solo ordine, 44 con 2–5, 26 con più di 5. Il 61% del valore in uscita passa da ordini limite: anche per uscire aspetta il prezzo.
- **A che punto chiude**: le operazioni vincenti (55) rendono di solito il +6,4% dell'esposizione massima (un quarto oltre il +23%, la migliore +70%); le perdenti (48) perdono di solito il −1,8% (un quarto oltre il −6,4%, la peggiore −22%). Sulle ricoperture di monete minori il guadagno mediano rispetto al suo prezzo medio è +9%; un quarto oltre +30%, un quarto in perdita di almeno 4%.
- **Riduzioni in guadagno o in perdita**: 519 riduzioni su 811 (64%) sono in guadagno; pesate per il valore sono il 47%, perché le uscite in perdita su BTC ed ETH sono poche ma molto grandi.
- **Stop**: non risultano. Nessuno dei 243 ordini in attesa è uno stop o una presa di profitto; le uscite in perdita avvengono a mercato nella stessa misura di quelle in guadagno (38% contro 40% del valore), quindi non c'è traccia di stop automatici. La storia degli ordini cancellati però non si vede.

**Quando un'operazione va contro** (prezzo oltre il primo ingresso, nella direzione sbagliata; 106 operazioni con inizio visibile):

| Andata contro di almeno | Operazioni | Ha aggiunto ancora | Chiuse in utile | Chiuse in perdita | Ancora aperte | Liquidate | Risultato complessivo |
|---|---|---|---|---|---|---|---|
| 10% | 42 | 25 | 16 | 17 | 9 | 1 | +2.086.078 $ |
| 20% | 23 | 15 | 9 | 8 | 6 | 1 | +137.119 $ |
| 50% | 9 | 7 | 4 | 3 | 2 | 0 | +256.224 $ |

Lettura: quando va contro **non taglia subito: media** (aggiunge in 15 casi su 23 fra quelli andati contro del 20%) e aspetta. Di questi, 9 si sono chiusi in utile, 8 in perdita e 6 sono ancora aperti. I casi estremi: VVV salita fino a +810% dal suo primo ingresso → −88.304 $ (chiusa); TNSR salita fino a +332% dal suo primo ingresso → −33.945 $ (aperta); WLD salita fino a +148% dal suo primo ingresso → +208.089 $ (aperta); NEAR salita fino a +138% dal suo primo ingresso → +37.429 $ (chiusa). Regge perché le posizioni su monete minori sono piccole rispetto al conto. Quando invece la posizione è grande, alla fine taglia: il long su BTC del 27/01/2026–11/02/2026 (−22% dell'esposizione, −384.514 $) è stato comprato a scaglioni in discesa e chiuso vicino ai minimi.

**Le 3 liquidazioni** (chiusura forzata da parte della piattaforma): tutte piccole.

| Moneta | Giorno | Valore liquidato | Risultato della parte liquidata | Netto dell'operazione |
|---|---|---|---|---|
| WLFI | 24/11/2025 | 8.249 $ | −565 $ | −601 $ |
| xyz:MU | 01/06/2026 | 81.192 $ | −3.820 $ | −3.823 $ |
| LIT | 30/06/2026 | 3.888 $ | +1.446 $ | +13.615 $ |

Grado di certezza: **alto** su come chiude; **medio** sull'assenza di stop (si vedono solo gli ordini in attesa oggi e le esecuzioni, non gli ordini cancellati).

## 4. Rischio

- **Esposizione rispetto al conto** (a fine giornata, 381 giorni): mediana 0,51 volte il conto; in un giorno su dieci oltre 0,98; massimo 2,64 il 19/11/2025; 35 giorni sopra 1 volta il conto. Dentro la giornata il picco è stato 3,7 volte il conto (16,11 M$ il 05/06/2026 alle 20:31 UTC, uno short su BTC durato 37 minuti e chiuso a −99.332 $).
- **Direzione**: esposizione netta (long meno short) negativa in 362 giorni su 381; mediana −0,36 volte il conto. È quasi sempre, nel complesso, al ribasso.
- **Concentrazione**: la posizione più grande vale di solito il 49% dell'esposizione totale (per mesi è stato l'argento). Oggi: TRUMP = 48% di 98.629 $.
- **Perdita peggiore su una operazione**: BTC long 27/01/2026–11/02/2026, −384.514 $ (−13,4% del conto di allora), dopo 28 aggiunte in discesa.
- **Calo massimo del conto** (risultato cumulato, depositi e prelievi esclusi): nel periodo visibile −615.377 $ fra il 29/04/2026 e il 13/05/2026 (−15,2% del capitale di allora); in tutta la storia −1.090.066 $ fra il 25/06/2025 e il 23/07/2025 (−65%), prima del periodo visibile: non sappiamo con quali operazioni. **Avvertenza**: la serie ha solo 117 punti, uno a settimana fino a novembre 2026: i cali veri dentro la settimana possono essere stati più profondi.
- **Funding**: −107.462 $ in tutto, il 3,5% del risultato chiuso lordo (+3,03 M$); commissioni −27.380 $. Pesa poco nel complesso, ma su singole monete minori molto: TNSR −60.285 $, AXS −31.480 $, INIT −29.079 $; sull'argento invece lo ha incassato (+100.880 $).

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
| Già incassato sulle 21 operazioni ancora aperte | +634.606 $ |
| **Realizzato netto del periodo** | **+2.895.546 $** |
| Guadagno non ancora incassato sulle posizioni aperte | +301.450 $ |
| Totale con le posizioni aperte | +3.196.996 $ |

**Le 3 operazioni migliori** (obbligo dei criteri):

| Operazione | Periodo | Esposizione massima | Netto |
|---|---|---|---|
| argento (xyz:SILVER) short | 26/01/2026–20/11/2026 | 4.287.832 $ | +1.867.992 $ |
| indice Nasdaq 100 (xyz:XYZ100) long | 20/11/2026–23/11/2026 | 5.849.136 $ | +373.830 $ |
| ZEC short | 19/11/2025–13/04/2026 | 5.535.040 $ | +259.293 $ |
| **Somma delle 3** |  |  | **+2.501.114 $** |

- Le 3 migliori valgono il 111% del netto delle operazioni chiuse: **senza di esse le altre 102 operazioni chiuse sono a −240.174 $**.
- Contando anche l'incassato e il non incassato delle operazioni aperte (+3,20 M$), le 3 migliori valgono il 78% e il resto è +695.882 $; la sola operazione sull'argento vale il 58%.
- Operazioni chiuse in utile: 55 su 105 (52%). Guadagno medio 60.986 $ contro perdita media 21.866 $ (rapporto 2,79); togliendo l'argento il rapporto scende a 1,26. Valori di mezzo: guadagno 7.469 $, perdita 3.068 $ (rapporto 2,43).

**Per mercato**

| Mercato | Operazioni | Chiuse in utile | Netto chiuse | Incassato su aperte | Non incassato | Totale |
|---|---|---|---|---|---|---|
| Materie prime (xyz) | 11 | 4/11 | +1.906.643 $ | — | — | +1.906.643 $ |
| Monete minori | 67 | 32/46 | +679.180 $ | +634.606 $ | +301.450 $ | +1.615.236 $ |
| Indici di borsa (xyz) | 4 | 1/4 | +254.771 $ | — | — | +254.771 $ |
| Azioni (xyz) | 8 | 3/8 | −20.059 $ | — | — | −20.059 $ |
| BTC ed ETH | 36 | 15/36 | −559.594 $ | — | — | −559.594 $ |

**Per lato**

| Lato | Operazioni | Chiuse in utile | Netto chiuse | Totale con le aperte |
|---|---|---|---|---|
| long | 23 | 8/23 | −31.182 $ | −31.182 $ |
| short | 103 | 47/82 | +2.292.123 $ | +3.228.179 $ |

I long sono 23, quasi in pari solo grazie a un'operazione (long sull'indice Nasdaq 100, +373.830 $ in tre giorni); gli altri long hanno perso, soprattutto su BTC.

**Per moneta** (prime 12 per importanza)

| Moneta | Lato | Operazioni | Chiuse in utile | Totale con le aperte |
|---|---|---|---|---|
| xyz:SILVER | short | 1 | 1/1 | +1.867.992 $ |
| BTC | long/short | 23 | 9/23 | −616.209 $ |
| xyz:XYZ100 | long/short | 3 | 1/3 | +335.921 $ |
| ZEC | short | 4 | 1/4 | +237.107 $ |
| WLD | short | 1 | ancora aperta | +208.089 $ |
| TRUMP | short | 1 | ancora aperta | +174.829 $ |
| ORDI | short | 1 | ancora aperta | +170.924 $ |
| INIT | short | 2 | 2/2 | +140.351 $ |
| STRK | short | 1 | ancora aperta | +138.645 $ |
| VVV | short | 2 | 0/2 | −88.672 $ |
| xyz:SP500 | short | 1 | 0/1 | −81.150 $ |
| FIL | short | 1 | ancora aperta | +63.862 $ |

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
| 2026-12 | +22.837 $ |  | +22.524 $ | 1 | 1 |

Mesi con realizzato positivo: 12 su 14 (10 su 14 togliendo l'argento). Il primo e l'ultimo mese sono parziali.

**Abilità ripetuta o colpo singolo?** Tutte e due le cose, e vanno tenute separate:
- *Ripetuto*: lo short sulle monete minori dopo i rialzi. 64 operazioni su 47 monete, 31 chiuse in utile su 43, 42 monete in utile su 47, totale +1.629.687 $ (chiuse +693.631 $, incassato su aperte +634.606 $, non incassato +301.450 $); le 3 monete migliori fanno il 39%, la peggiore −88.304 $. Va però detto che in questo periodo le monete minori sono scese quasi tutte: stare short è stato giusto a prescindere dal momento d'ingresso.
- *Colpo singolo*: l'argento (+1,87 M$): venduto da 110 $ in su dal 26/01/2026 dopo un rialzo del 39% in un mese; il 30/01/2026 il prezzo è crollato del 27% in un giorno e 756.025 $ sono stati incassati già nel primo mese. Poi ha continuato a rivendere i rimbalzi e a ricomprare più in basso fino al 20/11/2026 (197 ordini di vendita, 137 di ricopertura): stessa tecnica delle monete minori, ma un solo mercato e una dimensione (4,29 M$) pari a 1,5 volte il conto. Il funding qui lo ha pagato il mercato a lui (+100.880 $).
- *Ripetuto in negativo*: BTC ed ETH, 15 in utile su 36, −559.594 $.

Grado di certezza: **alto** sui numeri (quadrano al dollaro con le esecuzioni); **medio** sulla lettura 'abilità': 12 mesi, un solo tipo di mercato (monete minori in discesa).

## 6. BTC ed ETH, e confronto con W3.2

Uso: solo contesto, **mai segnale**. Le sue operazioni su BTC ed ETH sono 34 (esclusi i residui di pochi dollari), 18 chiuse entro 24 ore: lui qui opera in giornata con importi molto grandi, W3.2 tiene la posizione per mesi. Il confronto dice solo se, mentre lui operava, era dalla stessa parte di W3.2.

W3.2 nello stesso periodo:

| Moneta | Lato | Dal | Al | Ingresso | Risultato |
|---|---|---|---|---|---|
| BTC | short | 01/12/2025 | 27/04/2026 | 90.270 $ | +11,9% |
| BTC | short | 25/05/2026 | 20/08/2026 | 76.988 $ | +5,7% |
| BTC | long | 24/08/2026 | 09/11/2026 | 77.812 $ | −4,1% |
| BTC | short | 16/11/2026 | aperta | 65.286 $ | +8,0% |
| ETH | short | 04/05/2026 | 19/08/2026 | 2.320 $ | +4,9% |
| ETH | long | 24/08/2026 | 02/11/2026 | 2.466 $ | −7,4% |
| ETH | short | 09/11/2026 | aperta | 2.125 $ | +16,9% |

Le sue operazioni rispetto a W3.2 (posizione di W3.2 nel giorno in cui lui ha aperto):

| Rispetto a W3.2 | Sue operazioni | In utile | Entro 24 ore | Suo netto |
|---|---|---|---|---|
| W3.2 fuori | 16 | 8 | 7 | +44.715 $ |
| contro | 5 | 2 | 1 | −386.171 $ |
| d'accordo | 13 | 5 | 10 | −218.102 $ |
| **Totale** | 34 | 15 | 18 | −559.558 $ |

Le 11 operazioni con risultato oltre ±20.000 $ (elenco completo in `tab_confronto_w32.csv`):

| Moneta | Lato | Aperta (UTC) | Durata | Esposizione massima | Netto | W3.2 era | Chi ha avuto ragione |
|---|---|---|---|---|---|---|---|
| BTC | short | prima del 19/11/2025 | non nota | 650.951 $ | +24.244 $ | fuori | — |
| BTC | long | 19/11/2025 23:47 | 26 giorni | 585.614 $ | −38.259 $ | fuori | — |
| BTC | short | 18/12/2025 21:06 | 11 ore | 5.103.479 $ | −91.636 $ | short | nessuno dei due |
| BTC | long | 27/01/2026 02:03 | 15 giorni | 1.728.000 $ | −384.514 $ | short | W3.2 |
| ETH | long | 02/02/2026 07:02 | 4 giorni | 111.425 $ | −23.115 $ | fuori | — |
| ETH | short | 12/03/2026 14:00 | 18 giorni | 4.038.180 $ | +103.672 $ | fuori | — |
| BTC | short | 02/04/2026 01:54 | 12 giorni | 2.014.080 $ | −51.273 $ | short | nessuno dei due |
| ETH | short | 02/04/2026 01:56 | 10 giorni | 1.116.300 $ | −56.086 $ | fuori | — |
| ETH | short | 22/04/2026 05:24 | 8 giorni | 5.572.656 $ | +28.126 $ | fuori | — |
| BTC | short | 05/06/2026 20:10 | 36 minuti | 13.189.396 $ | −99.332 $ | short | nessuno dei due |
| BTC | short | 03/12/2026 06:41 | 2 ore | 3.018.822 $ | +23.265 $ | short | entrambi |

- Giorni (fine giornata, sua esposizione netta su BTC+ETH contro il lato di W3.2 su BTC): stesso lato 102, lato opposto 50, lui senza posizione 181, W3.2 fuori 48.
- **Contro W3.2**: 5 operazioni, 2 in utile, −386.171 $. Quasi tutta la perdita è il long su BTC comprato in discesa (27/01/2026–11/02/2026) mentre W3.2 era short: lì ha avuto ragione W3.2.
- **D'accordo con W3.2**: 13 operazioni, 5 in utile, −218.102 $: essere dalla stessa parte di W3.2 non gli è bastato, perché entra ed esce in poche ore e perde sui movimenti brevi, mentre W3.2 tiene la posizione per mesi (risultati nella prima tabella).
- Conclusione onesta: su BTC ed ETH questo wallet **non ha mostrato abilità** nel periodo visibile (−559.558 $); la sua forza è altrove. Non c'è motivo di leggere le sue mosse su BTC/ETH come conferma o smentita di W3.2.

Grado di certezza: **alto** sui suoi numeri; **medio** sul confronto (orizzonti diversi: ore contro mesi; W3.2 su ETH risulta fuori fino a maggio 2026).

## 7. Mosse future: dichiarate, non previste

Sono solo gli ordini che ha lasciato in attesa al 04/12/2026 e ciò che ha fatto di solito in passato. Può cancellarli in qualsiasi momento.

- **243 ordini, tutti di vendita a prezzo limite, tutti sopra il prezzo attuale**, su 20 mercati, per 8,13 M$. Nessuno è 'solo per ridurre': se eseguiti aprono o aumentano posizioni short. Nessun ordine di acquisto, nessuno stop, nessuna presa di profitto.
- **BTC**: 4 ordini di vendita fra 57.370 $ e 57.410 $ per 3,87 M$, inseriti il 03/12/2026 (lo stesso giorno in cui ha aperto e chiuso in 1,9 ore uno short da 3,02 M$ a 57.376 $, +23.265 $). Prezzo attuale circa 52.112 $: sono a +10%. Dichiarano l'intenzione di rivendere BTC se risale lì. Per confronto, W3.2 è short su BTC dal 16/11/2026 a 65.286 $: stessa direzione, ma questo resta contesto e non segnale.
- **Tutti gli altri** sono lontanissimi dal prezzo: distanza mediana +376%; l'argento a 90–131 $ con il prezzo a circa 44 $; le monete minori da +75% a +2.094%. Sono lì da molto: età mediana 185 giorni, il più vecchio 309 giorni; solo 10 inseriti negli ultimi 30 giorni.
- **Che cosa dice del suo piano**: non insegue i prezzi in discesa. In 15 mercati su 19 il primo ordine in attesa sta sopra il prezzo medio a cui era entrato l'ultima volta (mediana +9%): sono in buona parte i gradini alti, mai raggiunti, delle scale di vendita costruite a suo tempo e mai cancellate. Restano come rete: se una di queste monete rimbalzasse con forza fino a lì, venderebbe di nuovo. Per 12 mercati ha ordini ma nessuna posizione; 13 posizioni aperte non hanno alcun ordine (né per aumentare né per chiudere).

Scala per mercato (prezzo attuale: dalla posizione se c'è, altrimenti dall'ultima candela giornaliera):

| Mercato | Livelli | Valore | Prezzo ora | Dal livello | Al livello | Distanza dal prezzo | Primo livello rispetto al suo ultimo prezzo d'ingresso | Posizione ora | Inseriti |
|---|---|---|---|---|---|---|---|---|---|
| BTC | 4 | 3.867.238 $ | 52.112 | 57.370 | 57.410 | +10% … +10% | +0% | nessuna | 03/12/2026 |
| xyz:SILVER | 21 | 1.203.150 $ | 43,872 | 90 | 131 | +105% … +199% | −2% | nessuna | 29/01/2026–17/04/2026 |
| TRUMP | 31 | 662.000 $ | 0,8285 | 3,1 | 7 | +274% … +745% | +4% | −47.224 $ | 13/06/2026–28/08/2026 |
| ORDI | 31 | 430.650 $ | 2,5231 | 7 | 24,5 | +177% … +871% | −9% | −2.775 $ | 16/04/2026–24/04/2026 |
| WLD | 44 | 312.252 $ | 0,23016 | 0,68 | 1,45 | +195% … +530% | +24% | −11.393 $ | 01/06/2026–17/06/2026 |
| SAND | 16 | 286.100 $ | 0,032344 | 0,084 | 0,27 | +160% … +735% | +1% | nessuna | 07/10/2026 |
| ZRO | 12 | 243.000 $ | 0,866889 | 2,6 | 3,85 | +200% … +344% | +8% | −3.034 $ | 11/02/2026 |
| APE | 12 | 177.900 $ | 0,04482 | 0,224 | 0,404 | +400% … +801% | +28% | nessuna | 25/04/2026 |
| INIT | 7 | 177.500 $ | 0,11466 | 0,3 | 0,7 | +162% … +511% | +41% | nessuna | 16/02/2026–11/11/2026 |
| BIO | 10 | 159.350 $ | 0,013674 | 0,071 | 0,3 | +419% … +2.094% | +49% | nessuna | 16/04/2026–03/05/2026 |
| NIL | 10 | 142.400 $ | 0,039957 | 0,151 | 0,5 | +278% … +1.151% | +15% | nessuna | 24/09/2026 |
| FARTCOIN | 4 | 114.000 $ | 0,07813 | 0,27 | 0,3 | +246% … +284% | +4% | nessuna | 08/04/2026 |
| CHIP | 11 | 109.250 $ | 0,024771 | 0,145 | 0,275 | +485% … +1.010% | +21% | −1.734 $ | 22/04/2026 |
| RESOLV | 4 | 72.000 $ | 0,011807 | 0,15 | 0,2 | +1.170% … +1.594% | +15% | nessuna | 11/03/2026 |
| STRK | 7 | 57.150 $ | 0,03576 | 0,129 | 0,199 | +261% … +456% | −16% | −161 $ | 10/10/2026 |
| MET | 7 | 49.300 $ | 0,157653 | 0,59 | 0,85 | +274% … +439% | +34% | −118 $ | 08/10/2026 |
| kPEPE | 6 | 37.300 $ | 0,003248 | 0,0057 | 0,007 | +75% … +116% | +11% | nessuna | 30/10/2026 |
| BERA | 2 | 10.750 $ | 0,0739 | 1,05 | 1,1 | +1.321% … +1.388% | +9% | −1.256 $ | 12/02/2026 |
| MEME | 1 | 10.400 $ | 0,000387 | 0,00104 | 0,00104 | +169% … +169% | — | nessuna | 01/06/2026 |
| AZTEC | 3 | 7.500 $ | 0,007709 | 0,04 | 0,06 | +419% … +678% | +6% | nessuna | 20/02/2026 |

Che cosa diventerebbe l'esposizione (oggi 98.629 $, 0,04 volte il conto):

| Se si eseguissero… | Ordini | Valore | Esposizione risultante | Volte il conto |
|---|---|---|---|---|
| gli ordini entro +25% dal prezzo | 4 | 3.867.238 $ | 3.965.867 $ | 1,50 |
| gli ordini entro +100% dal prezzo | 8 | 3.891.038 $ | 3.989.667 $ | 1,51 |
| gli ordini entro +200% dal prezzo | 42 | 5.239.038 $ | 5.337.667 $ | 2,03 |
| gli ordini entro +500% dal prezzo | 180 | 7.015.390 $ | 7.114.019 $ | 2,70 |
| solo il primo livello di ogni mercato | 20 | 1.456.600 $ | 1.555.229 $ | 0,59 |
| tutti | 243 | 8.129.190 $ | 8.227.819 $ | 3,12 |

In pratica, a breve conta solo BTC: è l'unico ordine raggiungibile con un movimento normale. Elenco completo dei livelli in `tab_scala_ordini.csv`.

**Comportamento tipico, con la frequenza storica** (quante volte lo ha fatto / quante volte poteva):

| Comportamento | Casi | % | Nota |
|---|---|---|---|
| Apre operazioni al ribasso (short) | 103/126 | 82% | tutte le operazioni ricostruite |
| Sulle monete minori sta al ribasso | 64/67 | 96% |  |
| Apre lo short su una moneta minore dopo una settimana di rialzo | 43/48 | 90% | rialzo mediano nei 7 giorni prima +32%; in una settimana qualunque −3% |
| …e il rialzo della settimana era almeno del 20% | 31/48 | 65% |  |
| Aggiunge alla posizione a un prezzo peggiore del proprio prezzo medio (media contro) | 792/1351 | 59% | aggiunte = ordini eseguiti dopo il primo |
| Quando il prezzo gli va contro di almeno il 20% dal primo ingresso, aggiunge ancora | 15/23 | 65% | aggiunte fatte oltre il 10% contro |
| …e l'operazione andata contro del 20% si è poi chiusa in utile | 9/17 | 53% | 6 sono ancora aperte |
| Short su moneta minore: la prima volta che il prezzo scende del 20% sotto il suo prezzo medio, ricompra una parte entro 3 giorni | 10/44 | 23% | in 23 casi su 44 aveva già ricomprato qualcosa prima |
| Ricoperture su monete minori fatte in guadagno rispetto al suo prezzo medio | 268/425 | 63% | guadagno mediano alla ricopertura 9%; un quarto oltre il 30% |
| Chiude con più ordini scaglionati (non in una volta sola) | 70/103 | 68% |  |
| Short su monete minori chiusi in utile | 31/43 | 72% |  |
| Posizioni aperte oggi ridotte a una 'coda' (meno del 10% della quantità massima avuta) | 6/18 | 33% | escluse le 3 posizioni senza esecuzioni visibili |
| Dopo aver chiuso una moneta la riapre entro 30 giorni | 50/93 | 54% | operazioni chiuse da almeno 30 giorni |
| Operazioni su BTC ed ETH chiuse entro 24 ore | 18/34 | 53% |  |
| Operazioni su BTC ed ETH chiuse in utile | 15/34 | 44% | netto complessivo −559.561 $ |
| Ordini in attesa che sono vendite a prezzo limite sopra il mercato, senza stop | 243/243 | 100% |  |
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
- **Porta fuori i guadagni? Sì, a blocchi grandi.** L'uscita più grande è di ottobre 2025: 4,38 M$, quando il risultato cumulato era +2,08 M$; sul conto sono rimasti 200.000 $, e in novembre 2025 ha rimesso 2,49 M$. Dopo, solo uscite: 0,50 M$ in aprile 2026, 2,00 M$ in agosto 2026, 1,00 M$ in dicembre 2026.
- Nel periodo visibile ha fatto entrare 0 $ e uscire 3,50 M$.
- Il 09/07/2025 ha depositato 1,00 M$; nelle due settimane successive il risultato del conto è passato da +78.165 $ a −857.465 $ (−935.630 $): un deposito grande è arrivato subito prima della perdita più grande. Con quali operazioni, non si vede.

Grado di certezza: **alto** sui movimenti; **nullo** su dove vanno i fondi dopo l'uscita e su chi possiede gli indirizzi di provenienza.

## 9. Che cosa NON possiamo sapere

- **La storia prima del 19/11/2025**: circa un terzo dell'attività (95,55 M$ di scambi su 286,74 M$) non è visibile. In quel tratto il conto ha prima perso 1,09 M$ e poi ne ha guadagnati 3,17 M$: non sappiamo con quali monete né con quale metodo. Tutto ciò che è scritto qui vale per l'ultimo anno.
- **Altri conti dello stesso proprietario**: riceve fondi da tre indirizzi e ne invia verso HyperEVM; non possiamo sapere se ha altri wallet, conti su altre piattaforme o conti collegati non dichiarati.
- **Coperture fuori da Hyperliquid**: gli short sulle monete minori potrebbero coprire monete possedute altrove (per esempio ricevute come investitore o come compenso). In quel caso il 'guadagno' visto qui sarebbe solo metà della storia e il suo 'pensiero' sarebbe proteggere un patrimonio, non scommettere al ribasso. Lo stesso vale per l'argento.
- **Spot e staking**: nel periodo non compra né vende monete vere; i 533 ETH ricevuti nel 2025 non sono più sul conto e non sappiamo a che prezzo sono stati venduti. Ha 10.633 HYPE in staking e un token (MAX) senza prezzo; il risultato totale del conto comprende circa 0,29 M$ di spot/staking che qui non è analizzato.
- **Gli ordini cancellati**: vediamo solo gli ordini in attesa oggi. Non sappiamo quante volte ha messo e tolto ordini, né se ha usato stop poi cancellati.
- **Le intenzioni**: le frequenze misurano che cosa ha fatto, non perché. Un comportamento ripetuto per un anno in un mercato in discesa può cambiare se il mercato cambia.
- **Selezione**: questo wallet è stato scelto perché ha guadagnato. Chi ha usato lo stesso metodo e ha perso non lo stiamo guardando.

## 10. Che cosa può imparare l'utente (osservazioni, non consigli)

1. **Il risultato è molto concentrato.** Una operazione (argento) vale il 58% del totale e senza le 3 migliori le operazioni chiuse sono a −240.174 $. Un conto così visto da fuori sembra 'bravo sempre', ma il grosso viene da pochi giorni di gennaio 2026. Vale per qualsiasi wallet che si decida di seguire: prima di ammirare il totale, guardare che cosa resta togliendo le 3 operazioni migliori.
2. **La parte ripetibile è un'idea sola, eseguita con pazienza.** Vendere le monete minori dopo un rialzo forte (mediana +32% in una settimana), con ordini limite lasciati in alto per mesi e posizioni piccole (di solito il 3,6% del conto): 31 chiuse in utile su 43. Non insegue: aspetta che il prezzo venga da lui. È l'opposto di W3.2, che segue la tendenza; le due cose non si mescolano.
3. **Niente stop regge solo finché la posizione è piccola.** Le monete minori gli sono andate contro anche del 100–800% e il conto non ne ha risentito, perché ognuna pesava pochi punti percentuali. Le perdite vere sono arrivate dalle posizioni grandi senza stop e mediate in perdita: il long su BTC (−384.514 $, −13% del conto) e, prima del periodo visibile, il −65% di luglio 2025. Senza stop, l'unica protezione è la dimensione.
4. **Su BTC ed ETH non è un riferimento.** 15 operazioni in utile su 36, −559.594 $, quasi tutte in giornata con importi enormi (fino a 3,7 volte il conto per mezz'ora). Quando era contro W3.2 ha perso; quando era d'accordo ha perso lo stesso. Le sue mosse su BTC/ETH non aggiungono informazione alla strategia settimanale dell'utente.
5. **Sa stare fermo e porta via i guadagni.** Da giugno 2026 apre poche operazioni al mese (sezione 1), oggi ha un'esposizione pari al 4% del conto e nel periodo ha fatto uscire 3,50 M$. Quando non ha l'occasione che cerca (un rialzo forte da vendere) non opera. È l'aspetto più vicino a 'poche mosse ma buone'.
6. **Aspetto sfavorevole da non dimenticare**: ha guadagnato stando short su monete minori in un anno in cui sono scese quasi tutte. Il metodo (vendere allo scoperto senza stop e aggiungere in salita) ha una perdita potenziale illimitata su ogni posizione; il fatto che in 12 mesi non sia successo non dimostra che sia sicuro, e l'unica volta che vediamo un calo grande (luglio 2025) non sappiamo che cosa l'ha causato.

## Incongruenze e avvertenze sui dati della ricostruzione

- Tabella delle operazioni e file dati coincidono (126 operazioni, stesso netto): sì. Continuità delle esecuzioni e identificativi delle operazioni ricalcolati qui da zero: coincidono (123 operazioni dalle esecuzioni + 3 senza esecuzioni).
- 2 operazioni sono residui di pochi dollari lasciati da un'inversione (esposizione massima 15 $, 1 $): una ha un rendimento di −3.876% perché le è stato attribuito il funding di un giorno intero. Contano nel numero delle operazioni (105 chiuse, 50 in perdita) ma qui sono escluse dalle statistiche in percentuale.
- Le '3 liquidazioni' esistono ma sono minuscole: 93.329 $ liquidati in tutto, risultato −2.939 $; quella su LIT è avvenuta in guadagno (+1.446 $), cosa insolita per una liquidazione vera: potrebbe essere una chiusura forzata di altro tipo. Non sono un evento di rischio.
- Gli '8,1 M$ di ordini su 20 monete' non sono soprattutto monete minori: 3.867.238 $ (48%) sono 4 ordini su BTC inseriti il 03/12/2026, e 1.203.150 $ sono sull'argento.
- 'Depositi 4,99 M$' comprende 2.143.397 $ ricevuti da altri indirizzi (quasi tutti in ETH, valutati al giorno dell'arrivo), non depositi veri; 'uscite 7,88 M$' comprende 3.000.000 $ inviati verso HyperEVM, che potrebbero essere rimasti suoi.
- Il netto delle operazioni chiuse (+2,26 M$) non è tutto il realizzato: altri +634.606 $ sono già stati incassati sulle 21 operazioni ancora aperte (ricoperture parziali). Realizzato netto del periodo: +2,90 M$.
- `netto_pct` delle operazioni è calcolato sull'esposizione massima dell'operazione, non sul conto: un −22% su BTC long è stato circa il −13% del conto.
- La serie del conto mostra a luglio 2025 (prima del periodo visibile) un calo di circa 1,09 M$ in quattro settimane: non era tra i fatti riportati dalla ricostruzione.

## File

- `analisi.py`: rigenera questa nota, `analisi_2fcb.json` e le tabelle `tab_*.csv` (senza rete; `--candele` riscarica le candele giornaliere pubbliche).
- `tab_candele.csv`: candele giornaliere pubbliche di Hyperliquid (per BTC ed ETH si usano `data/spot.csv` e `data/eth_spot.csv` fin dove arrivano).
- `tab_per_mese.csv`; `tab_per_moneta.csv`; `tab_scala_ordini.csv`; `tab_esposizione_giornaliera.csv`; `tab_confronto_w32.csv`; `tab_ingressi.csv`; `tab_quando_va_contro.csv`.
