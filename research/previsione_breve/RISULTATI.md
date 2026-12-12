# RISULTATI · Previsione di breve termine per la vista Breve (research/previsione_breve)

- PREREG e codice sono nel commit 8bf2c00.
- Ho eseguito i comandi del par. 8 una sola volta, nell'ordine previsto:
  - test: 31 ok;
  - onestà: PASSA (in `onesta.txt` cambiano solo i tempi);
  - backtest: 30 s;
  - vicini: nessuna regola da verificare, quindi `vicini.csv` non è stato scritto;
  - esporta.
- **Nessuna deviazione.**
- Dati: Binance perp, BTC ed ETH, decisioni ogni ora. Sviluppo 2021–2024, prova dal 01/01/2025 al 30/11/2026. Holm m = 28 per
  campione.

## Verdetto

- **Direzione a 1 h e a 4 h: nessuna regola passa, né su BTC né su ETH.** In pagina non va nessuna freccia e nessuna
  probabilità di direzione.
- **Cono a 1, 4 e 24 h: passa ovunque con B2** (quantili per regime di volatilità). Lo stesso vale congelato al 31/12/2024.
  `modello.json` contiene solo i coni; le direzioni sono `null`.

## 1. Direzione: precisione (mosse ≥ 0,25 ATR, IC 95% di Wilson su n / H)

| Asset | H | Campione | M1 logistica | M3 (30% più sicure) | C contrarian | MOM | Caso / ALC |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BTC | 1 h | sviluppo | **53,8%** (53,1–54,5) | **56,4%** (55,3–57,6) | 53,4% | 46,6% | 50% / 48,3% |
| BTC | 1 h | prova | 52,2% (51,2–53,1) | **53,7%** (52,1–55,3) | 51,5% | 48,5% | 50% / 48,3% |
| BTC | 4 h | sviluppo | 52,7% (51,3–54,1) | **54,5%** (52,1–56,8) | **53,3%** | 46,7% | 50% / — |
| BTC | 4 h | prova | 51,8% (49,8–53,8) | **54,1%** (50,8–57,3) | 51,6% | 48,4% | 50% / — |
| ETH | 1 h | sviluppo | **53,9%** (53,2–54,5) | **56,8%** (55,7–58,0) | **53,2%** | 46,8% | 50% / 47,9% |
| ETH | 1 h | prova | 52,6% (51,6–53,6) | **54,1%** (52,4–55,8) | 52,4% | 47,6% | 50% / 49,2% |
| ETH | 4 h | sviluppo | 52,0% (50,7–53,4) | **54,3%** (52,0–56,7) | 52,1% | 47,9% | 50% / — |
| ETH | 4 h | prova | 52,2% (50,3–54,2) | 52,9% (49,4–56,3) | 51,3% | 48,7% | 50% / — |

Il bias ALC è stato misurato nello studio ALC a 12 candele da 5m, cioè a 1 h.

M2 (finestra di 365 giorni) è entro 0,7 punti da M1: 51,5–54,0%.

Previsioni indipendenti:

| Orizzonte | Sviluppo | Prova |
| --- | --- | --- |
| 1 h, tutte le regole tranne M3 | ~21.000 | ~10.000 |
| 1 h, M3 | ~7.100 | ~3.400–3.800 |
| 4 h, tutte le regole tranne M3 | ~5.000 | ~2.450 |
| 4 h, M3 | ~1.700 | ~800–900 |

- **Sopra il caso c'è un'inversione di breve, già nota.** Il momentum ingenuo indovina il 46,6–48,7%, quindi il contrarian il
  51,3–53,4%. La logistica la ritrova e aggiunge 0–1,2 punti.
- **Nessuna logistica batte il contrarian dopo Holm** (Δ fra −0,7 e +1,2 punti). L'unico Δ significativo è M3 su ETH 1 h in
  sviluppo (+1,2 punti, Holm 0,018); in prova è +0,1.
- **M3 supera il criterio assoluto in entrambi i campioni su BTC 1 h, BTC 4 h ed ETH 1 h.** Valgono tutte le condizioni:
  - precisione ≥ 53%;
  - Holm < 0,05;
  - senza le 3 settimane migliori resta 53,2–56,6%;
  - placebo 0,004.

  Cade però per tre motivi:
  - non batte C sulle stesse ore (Δ in prova +1,2 / −0,3 / +0,1 punti, Holm ≥ 0,19): nelle ore «sicure» il contrarian fa lo
    stesso;
  - a 1 h non è calibrata;
  - in prova perde 2,7 punti su BTC 1 h e ETH 1 h rispetto allo sviluppo.
- **C da solo non passa.** Supera il 53% solo in sviluppo (BTC 1 h 53,4%, BTC 4 h 53,3%, ETH 1 h 53,2%); in prova sta fra 51,3% e
  52,4%. È la stessa erosione della lezione 147.
- Modello congelato al 31/12/2024, in prova: M1 vale 52,1% / 51,9% / 52,7% / 52,0% (BTC 1 h, BTC 4 h, ETH 1 h, ETH 4 h). È
  uguale al walk-forward: le ristime settimanali non aggiungono nulla.
- Robustezza: dal 2021–23 al 2024–oggi M1 scende di 1,1–1,3 punti a 1 h (BTC 53,9 → 52,6, ETH 54,0 → 52,9) e di 0,2–0,7 punti
  a 4 h.

## 2. Calibrazione (M1, Brier su tutte le ore)

| Asset | H | BSS sviluppo | BSS prova | Fasce | Esito |
| --- | --- | --- | --- | --- | --- |
| BTC | 1 h | +0,81% | +0,01% | dice 62%, succede 52%; dice 53%, succede 50% (prova) | **non calibrato** |
| BTC | 4 h | +0,55% | +0,17% | tutte entro la tolleranza | calibrato |
| ETH | 1 h | +0,71% | +0,15% | dice 47%, succede 44% (sviluppo); dice 63%, succede 54% (prova) | **non calibrato** |
| ETH | 4 h | +0,39% | +0,22% | tutte entro la tolleranza | calibrato |

- Il Brier migliora la frequenza storica di 0,0–0,8%, cioè **in pratica nulla**: Brier 0,2480–0,2501 contro 0,2500.
- A 1 h le probabilità estreme sono troppo sicure.
- A 4 h la calibrazione regge, ma le probabilità restano schiacciate fra 0,45 e 0,55 e la precisione resta sotto il 53%.

## 3. Cono (B2, quota di esiti dentro il cono 10–90)

| Asset | H | Sviluppo: dentro / sotto 10 / sopra 90 | Prova: dentro / sotto 10 / sopra 90 | Congelato (prova) | Terzili di regime (prova) |
| --- | --- | --- | --- | --- | --- |
| BTC | 1 h | 80,3 / 10,1 / 9,6 | 79,1 / 10,8 / 10,1 | 79,0 | 78,8 / 78,2 / 80,1 |
| BTC | 4 h | 80,1 / 10,3 / 9,7 | 79,1 / 11,1 / 9,8 | 79,0 | 79,4 / 77,6 / 80,1 |
| BTC | 24 h | 80,0 / 10,7 / 9,3 | 80,1 / 11,7 / 8,2 | 80,0 | 81,0 / 79,7 / 79,7 |
| ETH | 1 h | 80,8 / 9,8 / 9,4 | 80,8 / 9,7 / 9,5 | 80,9 | 80,5 / 80,4 / 81,4 |
| ETH | 4 h | 80,4 / 10,2 / 9,4 | 80,0 / 10,5 / 9,6 | 80,0 | 79,6 / 79,7 / 80,6 |
| ETH | 24 h | 80,6 / 10,5 / 8,8 | 79,5 / 11,9 / 8,7 | 79,2 | 79,3 / 78,7 / 80,5 |

- Tutte le 12 celle stanno fra il 79% e l'81%, dentro la fascia 76–84%. Le code stanno fra l'8,2% e il 12,2%.
- B2 batte B1 nella perdita pinball in tutte le celle. Il margine è minimo su ETH 24 h in prova (0,2568 contro 0,2571).
- B1 è anch'esso calibrato.
- Tendenza comune in prova: la coda bassa è leggermente più frequente della alta (11–12% contro 8–10% a 24 h). Il quantile 50
  ha sotto di sé il 50,5–52% degli esiti: c'è una piccola deriva verso il basso rispetto alla storia, dentro i limiti.
- Larghezza del cono, BTC 1 h: ±0,67 σ1h in regime calmo, ±0,93 in regime medio e ±1,33 in regime agitato. A 4 h e a 24 h i
  valori sono simili, con una mediana di +0,01–0,06 σ.

## 4. Conto descrittivo (10.000 $ a 1x, una operazione ogni H ore, commissioni 0,05% per lato e funding)

| Asset | H | Regola | R lordo / netto (ATR) | Netto medio a operazione | 10.000 $ dal 2021 → | Buy & hold |
| --- | --- | --- | --- | --- | --- | --- |
| BTC | 1 h | C | +0,00 / −0,17 | −0,10% | 0 $ (51.826 operazioni) | 20.581 $ (DD −77%) |
| BTC | 4 h | C | +0,01 / −0,07 | −0,07% | 0 $ | 20.581 $ |
| BTC | 4 h | M3 | −0,00 / −0,08 | −0,09% | 133 $ (DD −99%) | 20.581 $ |
| ETH | 1 h | C | −0,00 / −0,13 | −0,10% | 0 $ | 22.584 $ (DD −79%) |
| ETH | 4 h | M3 | −0,03 / −0,08 | −0,13% | 33 $ | 22.584 $ |

- **Il lordo è circa 0 anche dove la precisione è al 54–56%.** Il vantaggio sul numero di previsioni giuste non è un vantaggio
  sull'ampiezza: le mosse sbagliate sono più grandi di quelle giuste.
- Netto: tutte le regole, su tutti gli asset e orizzonti, azzerano il conto. Riferimento: W3.2 78.474 $ (DD −21,1%).
- Conferma le lezioni 78, 82 e 144–146.

## 5. Dal vivo senza delta taker e OI del perp (fonte mancante)

M1 congelato in prova con dtk4 e doi4 a 0:

| Asset | H | Con i due ingressi | Senza | Differenza |
| --- | --- | --- | --- | --- |
| BTC | 1 h | 52,1% | 51,7% | −0,4 punti |
| BTC | 4 h | 51,9% | 51,9% | 0,0 |
| ETH | 1 h | 52,7% | 52,9% | +0,2 |
| ETH | 4 h | 52,0% | 52,1% | +0,1 |

- **Delta e OI del perp non contano.** La poca informazione sta nei ritorni passati, cioè nell'inversione.
- Il cono non usa questi ingressi: dal vivo bastano le candele orarie e σ1h.

## 6. Verdetti (`verdetti.csv`)

| Asset | H | Direzione | Cono |
| --- | --- | --- | --- |
| BTC | 1 h | nessuna (M3: assoluto sì, batte C no, calibrata no; C: solo sviluppo) | **B2** |
| BTC | 4 h | nessuna (M3: assoluto sì, batte C no; C: solo sviluppo) | **B2** |
| BTC | 24 h | — | **B2** |
| ETH | 1 h | nessuna (M3: assoluto sì, batte C no, calibrata no; C: solo sviluppo) | **B2** |
| ETH | 4 h | nessuna (nessuna regola sopra il 53% in prova) | **B2** |
| ETH | 24 h | — | **B2** |

## 7. Cosa può andare in pagina

- **Direzione: no.** Si può però dire in modo onesto quanto vale il caso: «nell'ora dopo una salita, il prezzo scende un po' più
  spesso (circa 52% in prova). Non è un segnale e dopo i costi non rende».
- Il bias ALC resta etichettato «circa 48%».
- **Cono: sì**, a 1, 4 e 24 h per BTC ed ETH, con le probabilità «80% dentro, 10% sotto, 10% sopra». Coefficienti in
  `modello.json`: soglie di regime e 3 terne di quantili per ogni orizzonte; l'applicazione è in `pb_core.apply_cone`.
- Dal vivo servono solo le candele orarie chiuse, σ1h come in `radar/breve.spinta` e il regime ρ delle ultime 24 ore.
- Il registro misura la copertura dalla chiusura dell'ora.

## 8. Frase per la lezione 148

**Lezione 148** (research/previsione_breve, PREREG 8bf2c00, Holm m = 28, nessuna deviazione):
- La direzione a 1–4 ore su BTC/ETH non è prevedibile in modo utile. Una logistica walk-forward su ritorni in σ, posizione nel
  range, delta taker, OI e funding indovina il 52–54% (prova 51,8–52,6%). Il contrarian ingenuo fa lo stesso (51,3–52,4% in
  prova) e la logistica non lo batte dopo Holm. Le ore più sicure arrivano al 54–57% in sviluppo e al 53–54% in prova, ma come il
  contrarian sulle stesse ore. A 1 h le probabilità sono troppo sicure: dice 62%, succede 52%. Il Brier non migliora la
  frequenza storica (≤ 0,8%).
- Il lordo è circa 0R, anche con una precisione del 54–56%: si indovina più spesso ma su mosse più piccole. Il netto va da
  −0,06 a −0,17R e azzera il conto.
- Delta e OI del perp non aggiungono nulla (≤ 0,4 punti).
- Il **cono** dei quantili 10/50/90 in σ1h per terzile di volatilità è invece calibrato a 1, 4 e 24 h su entrambi gli asset e in
  entrambi i campioni: 79–81% dentro, code dell'8–12%, anche congelato. Va in pagina senza direzione.
- Conferma le lezioni 78, 82, 115, 144–147. Metodo: una precisione sopra soglia in prova non basta se non batte la base
  ingenua sulle stesse ore; misurare sempre il lordo in R accanto alla precisione.

## Revisione indipendente (12/12/2026)

Esito: direzione respinta confermata (Holm, criteri, conto corretti); cono B2 con via libera alla pagina a due condizioni.
Nessun look-ahead (troncamento BTC al 01/06/2025: 38.689 decisioni precedenti identiche); `modello.json` si riapplica in modo
esatto (errore massimo 4,4e-16). Le correzioni sotto prevalgono sul testo precedente.

1. **Semi-ampiezze per regime.** A 4 h: ±0,76 / ±0,97 / ±1,33 σ; a 24 h: ±0,99 / ±1,12 / ±1,33 σ: a 24 h il regime differenzia
   poco. Mediana fra +0,01 e +0,06 σ (tendenza rialzista storica).
2. **Calibrazione condizionata.** Per anno 77–83% dentro. Nelle ore estreme no: con il regime nel 5% più alto il cono contiene il
   65–72% (code del 14–18%), dopo una mossa |r1z| ≥ 3 il 57–72%, con il regime nel 5% più basso l'84–91%. Il terzile alto è
   aperto. B2 migliora la perdita pinball di B1 dello 0,9–1,6% a 1–4 h e dello 0,1–0,4% a 24 h.
3. **Deriva a 24 h in prova.** La coda bassa (11,7–11,9%) sta a circa 1,5 errori standard dal 10%: picco nel secondo semestre
   2025 e nel primo del 2026 (12,8–14,4%), rientro nel secondo semestre 2026 (10,3–10,6%). Da sorvegliare, non da correggere.
4. **Conto di M3 a 1 h.** BTC lordo −0,01 / netto −0,17 R, ETH −0,02 / −0,13 R dal 2021, capitale finale circa 0. Il netto va da
   −0,06 a −0,17 R dal 2021, fino a −0,20 R in prova.
5. **Modello esportato.** Il json è stimato con tutti gli esiti al 30/11/2026; la versione validata in prova è quella congelata
   al 31/12/2024.
6. **Confronto con il cono ALC.** A 3 h il cono a mano dell'ALC è circa il 40% più stretto e contiene il 61–63% degli esiti.
7. **In pagina.** «Circa 80% dentro» e, quando il regime è oltre il 95° percentile storico o |r1z| ≥ 3, l'avviso «ora agitata:
   il cono è meno affidabile (circa 2 volte su 3 dentro)». Il registro misura la copertura per regime; revisione se a 90 giorni
   esce da 74–86% o una coda supera il 14%. Nessuna modifica ai quantili senza un nuovo PREREG.

Lezione registrata in RESEARCH.md: lezione 148.
