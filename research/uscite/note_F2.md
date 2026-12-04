# Note F2 · stop a scalini (guadagno protetto sulla miglior chiusura) · 04/12/2026

File: `run_F2.py` (`python3 run_F2.py is`, poi `python3 run_F2.py oos`), `ris_F2_IS.csv` (scritto alle 08:15:12, prima dell'OOS),
`ris_F2.csv`, `placebo_F2.csv`. Regole e motore solo da `regole.py` (non modificato). Nessun commit.

## Verdetto
**F2 NON PASSA: W3.2 resta com'è.** Configurazione scelta in IS da `R.scegli_f2`: **A +30%, d −10%** (a +30% di miglior chiusura
lo stop sale a +20%, a +40% → +30%, a +50% → +40% …), con lo stop −20%. Criteri (rientro A, primario): a NO, b sì, c NO, d NO,
e NO, g NO, h NO; placebo p = 0,74 (f NO qualunque sia Holm). Dal 2021 BTC 61.966 $ contro 84.820 $ (−27%), DD −27,7% contro
−21,1%; insieme 102.219 $ contro 124.392 $. Lo scalino da solo esce spesso meglio di W3.2, ma il rientro "logica W3.2" ricompra
tardi e perde: 6 rientri su 7 chiudono a −8/−16% del capitale. È la lezione 109 con un'altra uscita.

## Griglia in IS (BTC 2018–2022, ETH 2021–2022; riferimento della scelta = F0 da solo: BTC 58.985 $, ETH 17.790 $)
Per cella: ammissibile?, punteggio, capitale rispetto a F0 (BTC / ETH), vicini ammissibili.

| d \ A | +15% | +20% | +30% |
|---|---|---|---|
| −10% | sì · 2,33 · 0,93 / 1,11 · vicini 0/2 → non stabile | **no** (BTC 0,83) · 1,79 | sì · 1,99 · 1,04 / 1,07 · vicini 1/2 → **SCELTA** |
| −15% | **no** (BTC 0,79) · 1,51 | sì · 1,48 · 1,09 / 1,01 · 2/4 (esempio dell'incarico) | sì · 1,48 · 1,15 / 1,01 · 3/3 |
| −20% | — | sì · 0,97 · 1,07 / 0,95 · 2/2 | sì · 0,97 · identica a 20/20 in IS · 2/2 |

- Stabile solo in senso formale: la scelta è in un angolo, passa la soglia "metà dei vicini" con 1 su 2; sulla riga d −10% il
  capitale BTC va 0,93 → 0,83 → 1,04 al crescere di A (non monotono: dipende da 1–2 operazioni). La zona davvero piatta è
  d ≥ 15 con A ≥ 20, ma con punteggio più basso e nessun guadagno di restituzione su BTC.
- Il punteggio è spinto da ETH: restituzione +23 punti rispetto a F0, ma F0 su ETH IS ha una mediana di 83% su 4–5 operazioni
  (W3.2: 39%). Rispetto a W3.2 la scelta in IS è già sotto: BTC 61.557 contro 65.568 $ (0,94), ETH 18.970 contro 19.628 $
  (0,97), restituzione ETH peggiore di 22 punti; l'unico guadagno è il DD di BTC (−32,8% contro −37,3%).
- Senza lo spillo del 15/10/2018 la scelta non cambia (30/10 resta ammissibile, 1,10 su F0; 15/10 e 20/10 no).
- I vicini della scelta NON funzionano fuori: 20/10 insieme 2021 0,77 e OOS 0,88; 30/15 0,71 e 0,78 (criterio e: NO).

## Tabella (10.000 $ per conto, 1x, costi inclusi; insieme = 20.000 $)
| Campione | Regola | Finale $ | CAGR | DD giorn. | CAGR/DD | MAR | Op. | WR | Perdita peggiore | Restituzione mediana |
|---|---|---|---|---|---|---|---|---|---|---|
| BTC dal 2021 | W3.2 | 84.820 | 43,7% | −21,1% | 2,07 | 35,4 | 14 | 93% | −4,1% | 62% |
| | F2 30/10 (rientro A) | 61.966 | 36,3% | −27,7% | 1,31 | 18,8 | 18 | 72% | −15,6% | 45% |
| | F2 30/10 rientro N (sensibilità) | 104.782 | 49,0% | −18,3% | 2,68 | 51,8 | 14 | 93% | −4,1% | 43% |
| | Buy & hold | 20.624 | 13,1% | −76,6% | 0,17 | 1,4 | – | – | – | – |
| ETH dal 2021 | W3.2 | 39.572 | 26,4% | −27,5% | 0,96 | 10,8 | 15 | 60% | −21,4% | 73% |
| | F2 30/10 (rientro A) | 40.253 | 26,8% | −29,7% | 0,90 | 10,2 | 18 | 56% | −19,0% | 41% |
| | F2 30/10 rientro N | 32.997 | 22,6% | −25,3% | 0,89 | 9,1 | 15 | 60% | −19,0% | 41% |
| | Buy & hold | 13.355 | 5,1% | −79,3% | 0,06 | 0,4 | – | – | – | – |
| BTC dal 2018 | W3.2 | 242.755 | 43,1% | −37,3% | 1,16 | 62,5 | 23 | 78% | −25,1% | 51% |
| | F2 30/10 (rientro A) | 167.319 | 37,3% | −32,8% | 1,14 | 47,9 | 32 | 56% | −15,6% | 43% |
| | W3.2 a rischio 0,20 (stesso DD) | 182.587 | | −32,3% | | | | | | |
| | F2 30/10 rientro N | 323.087 | 47,8% | −25,5% | 1,88 | 122,8 | 23 | 74% | −12,5% | 40% |
| | Buy & hold | 43.492 | 18,0% | −81,2% | 0,22 | 4,1 | – | – | – | – |
| Insieme dal 2021 | W3.2 | 124.392 | 36,5% | −20,2% | 1,81 | 25,9 | 29 | 76% | −21,4% | 64% |
| | F2 30/10 (rientro A) | 102.219 | 32,1% | −21,5% | 1,49 | 19,1 | 36 | 64% | −19,0% | 43% |
| Insieme OOS 2023→ | W3.2 | 51.936 | 27,8% | −24,5% | 1,13 | 6,5 | 21 | 71% | −21,4% | 65% |
| | F2 30/10 (rientro A) | 45.520 | 23,5% | −22,0% | 1,07 | 5,8 | 26 | 58% | −19,0% | 42% |
| | W3.2 a rischio 0,22 (stesso DD) | 50.344 | | | | | | | | |

IS / OOS (F2 contro W3.2): BTC IS 61.557 / 65.568 $ (0,94), ETH IS 18.970 / 19.628 (0,97), BTC OOS 24.691 / 33.046 (0,75), ETH OOS
20.829 / 18.890 (1,10). Uscite aggiunte: BTC dal 2018 11 scalini + 6 stop −20%; BTC dal 2021 8 + 0; ETH 7 + 4.

## Criteri (R.giudica, variante con rientro A)
- a NO: capitale 0,69 (BTC 2018), 0,73 (BTC 2021), 1,02 (ETH), 0,82 (insieme). Nessuna delle 8 configurazioni arriva a 0,90 su
  BTC dal 2018 (0,52–0,81) né su BTC dal 2021 (0,59–0,86): a posteriori, non utilizzabile, ma chiude la famiglia.
- b sì, ma solo per la restituzione (−22 punti sull'insieme); il DD peggiora su BTC 2021 (−6,6 punti), ETH (−2,2), insieme (−1,3).
- c NO: perdita peggiore su BTC dal 2021 −15,6% contro −4,1% (i rientri). d NO: BTC OOS 0,75, insieme OOS 0,88, ETH IS peggiora.
- e NO (vicini sopra). g NO: senza l'episodio migliore BTC 2018 97.571 / 141.561 $, BTC 2021 40.715 / 55.730 $.
- h NO: dove il DD migliora, W3.2 a rischio ridotto rende di più (BTC 2018 182.587 > 167.319; insieme OOS 50.344 > 45.520).
- f NO: placebo (1.000 livelli a caso per operazione) CAGR/DD insieme OOS: variante 1,066, W3.2 1,134, mediana placebo 1,208,
  p 0,74. Il solo F0 in OOS fa 1,441: aggiungere scalini a caso toglie, quelli scelti tolgono di più.

## Sensibilità
- Senza F0: BTC 2018 195.775 $ (0,81), insieme 2021 0,81, OOS 0,79: non è lo stop −20% a far fallire F2.
- Senza lo spillo del 15/10/2018: BTC 2018 196.846 $ (0,81 di W3.2), IS 72.420 $ (1,10): non cambia il giudizio.
- **Rientro N (dopo lo scalino si resta fuori finché W3.2 non avrebbe chiuso)**: BTC 2018 323.087 $ (1,33, DD −25,5%), BTC 2021
  104.782 $ (1,24, DD −18,3%), insieme OOS 66.129 $ (1,27); ma ETH dal 2021 32.997 $ (0,83) ed ETH IS 12.197 $ (0,62): criteri
  a, d, h NO. Il danno ETH viene da un'operazione (03/2021: uscita a +30% di un movimento da +107%, −54 punti di capitale). È una
  sensibilità vista a posteriori su una configurazione scelta con il rientro A, senza placebo: NON è una prova. Dice però dove
  sta il costo (nel rientro, non nello scalino) e merita, se mai, una preregistrazione propria.

## Dove lo scalino ha protetto e dove ha fatto uscire presto
$ sul capitale che W3.2 aveva all'ingresso dell'episodio (BTC: corsa dal 2018; ETH: dal 2021); "scalino" = uscita senza rientro
contro W3.2, "rientro" = effetto dell'operazione riaperta, totale = variante contro W3.2. Somme non composte.

| Asset · ingresso W3.2 | Uscita a scalino | W3.2 | Scalino $ | Rientro (rientro A) | Totale $ |
|---|---|---|---|---|---|
| BTC long 13/05/2019 | 27/06/2019 +69,8% | stesso giorno +51,4% | +1.559 | – | +1.559 |
| BTC long 04/05/2020 | 02/08/2020 +19,9% | 03/08 +24,2% | −296 | – | −296 |
| BTC long 02/08/2021 | 07/09/2021 +19,9% | 27/09 +8,1% | +2.786 | – | +2.786 |
| BTC long 04/10/2021 | 28/10/2021 +19,9% | 08/11 +31,0% | −3.427 | – | −3.427 |
| BTC short 15/08/2022 | 13/01/2023 +19,9% | 16/01 +13,9% | +1.806 | – | +1.806 |
| BTC long 23/01/2023 | 21/04/2023 +19,9% | 17/08 +14,2% | +3.199 | 08/05 a 28.459 → −8,8%: −6.378 | −3.179 |
| BTC long 12/02/2024 | 05/03/2024 +29,9% | 11/03 +42,5% | −12.046 | – | −12.046 |
| BTC long 23/09/2024 | 20/12/2024 +49,8% | 26/02/2025 +34,0% | +19.698 | 06/01 a 98.462 → −15,4%: −30.790 | −11.093 |
| BTC long 28/04/2025 | 20/08/2025 +19,9% | 10/10 +11,6% | +14.630 | 06/10 a 123.606 → −15,3%: −32.880 | −18.250 |
| BTC short 01/12/2025 | 08/02/2026 +19,9% | 27/04 +12,8% | +13.025 | 09/02 a 70.260 → −12,1%: −21.057 | −8.032 |
| ETH long 08/03/2021 | 18/04/2021 +29,9% | 17/05 +107,1% | −5.379 | 19/04 a 2.238 → +69,8%: +6.536 | +1.157 |
| ETH long 23/01/2023 | 19/04/2023 +19,9% | 12/06 +7,5% | +1.545 | – | +1.545 |
| ETH long 30/10/2023 | 13/12/2023 +19,9% | 01/01/2024 +26,9% | −1.313 | – | −1.313 |
| ETH short 03/02/2025 | 08/05/2025 +29,9% | 09/05 +14,1% | +2.634 | – | +2.634 |
| ETH long 14/07/2025 | 01/08/2025 +19,9% | 10/10 +21,5% | −348 | – | −348 |
| ETH short 04/05/2026 | 14/07/2026 +19,9% | 19/08 +6,8% | +2.928 | 03/08 a 1.883 → stop −20%: −5.743 | −2.815 |

Più l'episodio BTC short del 15/10/2018 (spillo: stop −20%, rientro, scalino il 20/12/2018 a +39,9%, nuovo rientro in stop):
−1.203 $. BTC: scalino da solo 7 meglio / 4 peggio, +38.856 $; rientri −90.231 $. ETH: 3 / 3, +67 $; rientri +793 $.
Protegge quando W3.2 restituisce molto con uscite lente (trailing, EMA21); esce presto quando W3.2 chiude in "distribuzione"
vicino al massimo (10/2021, 03/2024, 01/2024) e, soprattutto, sulle code (ETH 03/2021).

## Verifica a mano (indipendente dal motore)
BTC long, ingresso 02/08/2021 a 39.890,12 (apertura 39.850,27 + 0,1%). 06/09/2021: chiusura 52.663,90 = +32,0% ≥ +30% → stop a
+20% = 39.890,12 × 1,20 = 47.868,14 dal 07/09. 07/09/2021: apertura 52.666,20, minimo 42.843,05 → toccato; uscita 47.868,14 ×
0,999 = 47.820,28 (+19,88%): uguale al motore. Controllato anche ETH short 03/02/2025 (2.866,81): chiusure 10/03 (+34,9% → stop
+20%) e 06/04 (+44,9% → stop +30% = 2.006,77); 08/05 massimo 2.226 → uscita 2.008,77: uguale.

## Oggi (solo informativo; dati al 02/12/2026, ultimo giorno da OKX, provvisorio)
- BTC short da 65.286 $: miglior chiusura 58.904 $ (+9,8%). Nessuno scalino attivo. Stop −20% a 78.343 $ (più lontano dello
  stop di W3.2: 75.764 $ al 24/11). Primo scalino: chiusura giornaliera ≤ 45.700 $ → stop a 52.229 $; poi ≤ 39.172 $ → 45.700 $.
- ETH short da 2.125 $: miglior chiusura 1.623 $ (20/11, +23,6%), ultima 1.646 $. Nessuno scalino attivo. Stop −20% a 2.550 $
  (W3.2: 2.311 $ al 24/11). Primo scalino: chiusura ≤ 1.487,5 $ → stop a 1.700 $; poi ≤ 1.275 $ → 1.487,5 $.
- Con la configurazione scelta oggi non cambierebbe nulla su nessuna delle due. (Con l'esempio dell'incarico +20/−15, non
  scelto, ETH avrebbe già lo stop a +5% = 2.019 $.)

## Dubbi sul motore (segnalati, non corretti)
1. Restituzione mediana: conta solo le operazioni con MFE ≥ 10%. I rientri che perdono senza arrivare a +10% non entrano nella
   mediana e un'operazione spezzata vale per due: il criterio b può risultare vero mentre capitale e DD peggiorano (qui succede).
2. `punteggio_is` usa F0 come riferimento: su ETH IS la restituzione di F0 (83%) è una mediana di 4–5 operazioni, lontana da W3.2
   (39%); il "guadagno di restituzione" che guida la scelta di F2 (e di F5) è in buona parte un effetto del riferimento.
3. Rientro A: dopo l'uscita a scalino si rientra al primo lunedì con segnale vero (anche il giorno dopo: 08/02 → 09/02/2026 a un
   prezzo peggiore del 2,8%), con stop iniziale nuovo e largo. È la regola scritta, ma decide l'esito più dello scalino.
4. Rientro N: richiede dal vivo di seguire la posizione "ombra" di W3.2; non è un'anticipazione di dati, ma è un'altra regola.
5. Candele giornaliere: lo scalino esegue al livello anche in giorni come il 07/09/2021 (−18% intragiornaliero) con 0,1% di
   slittamento: ottimistico. Controllo a 4 ore non fatto (previsto solo per le varianti che passano).
6. Placebo: F0 resta fisso, quindi la mediana del placebo (1,208) va letta contro F0 da solo (1,441), non contro W3.2 (1,134).

## Lezione proposta (parte F2)
Lo stop a scalini sulla miglior chiusura (griglia +15/20/30% × −10/15/20%, scelta in IS +30/−10, con stop −20%) non protegge
W3.2: BTC dal 2021 61.966 $ contro 84.820 $, DD −27,7% contro −21,1%, perdita peggiore −15,6% contro −4,1%; nessuna delle 8
configurazioni tiene il 90% del capitale su BTC; placebo p 0,74. L'uscita da sola è spesso migliore di quella di W3.2 (10 volte
su 17), ma il rientro con la logica di W3.2 ricompra tardi con uno stop nuovo e perde (6 su 7, −8/−16% del capitale): come nella
lezione 109. Senza rientro BTC migliora (104.782 $, DD −18,3%) ma ETH no (0,83: una sola coda tagliata costa 54 punti): è una
sensibilità a posteriori, da preregistrare a parte e non da adottare.
