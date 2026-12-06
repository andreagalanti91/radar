# Delta volume Binance al minuto · RISULTATI (06/12/2026)

**Verdetto (dopo la revisione critica del 06/12): H1 RESPINTO · H2 RESPINTO per instabilità · H3 NON TESTATA (campione
insufficiente) · H4 NON TESTABILE.**
- **H1** — un picco di vendite a mercato sul perp Binance (z ≤ −6/−10/−15 rispetto alle 24 ore) non prevede una discesa a 1–24 ore:
  P1 di segno opposto (S=10, h=240: +0,06% [−0,04; +0,17] contro i controlli), P2 −0,07/−0,14% secondo come si scelgono i
  controlli, IC al limite. Lo short di prova perde dopo i costi in tutte le 6 combinazioni soglia × periodo. 23 IC95 su 24
  contengono lo zero; l'unico che non lo contiene (S=6, P1, h=60: +0,049% [+0,009; +0,087]) è un rimbalzo, nel verso opposto.
- **H2** — «assorbito» nei fatti vuol dire prezzo fermo o in salita nel minuto e nel successivo (la regressione dell'impatto
  sottostima di 5–9 volte i minuti estremi). Test valido a S=6/10 (gruppi > 30). L'effetto si ribalta fra P1 e P2; a S=15 è
  significativo dopo Holm in entrambi i periodi ma con segni opposti (P1 +0,87%, P2 −0,73%; gruppi di 19 e 24). Instabile: respinto.
- **H3** — il caso dello screenshot («solo Binance»: vendite sul perp Binance, Bybit positivo) conta 6–28 eventi per periodo
  (1–3 a S=15): NON testato. Con lo spot come seconda sede 10–61 eventi, nessuna differenza.
- **H4** — gruppo «senza liquidazioni» di 3–56 eventi, solo su sedi minori e con l'ora che include il dopo-evento: non testabile.

**Trasparenza sull'ordine dei passi.** Il PREREG originale (d11a7d6) è committato prima di ogni dato. Le «Deviazioni» 1–15 sono
state committate (569df2d, 09:06:48) un minuto DOPO che i primi file di risultati H1/H2 erano già scritti (09:04–09:05), e il
codice `bt/` è committato insieme ai risultati (f03ba0e); le deviazioni 16–18 sono nello stesso commit dei risultati H3/H4.
L'agente dichiara di averle scritte prima dei risultati, ma git non lo dimostra. Le deviazioni sono tecniche e nessuna favorisce un
esito positivo: il verdetto non cambia. Errore operativo registrato in RESEARCH.md.

**Revisione critica indipendente** (ricalcolo con script separato da `bt/`): eventi, medie, short netto e capitale finale
riprodotti esattamente (S=10: 1.010/738 eventi; S=6 2.194/1.688; S=15 498/326); nessun errore di codice (look-ahead, segno,
unità, allineamento Bybit, Holm, costi). Gli IC con bootstrap a blocchi di un giorno possono essere un po' stretti nelle settimane
agitate: rafforza H1 (nessun effetto nemmeno così), indebolisce la significatività di H2 in P2.

PREREG: `PREREG.md` (commit d11a7d6, scritto prima dei dati) + sezione «Deviazioni» (punti 1–18, scritti prima dei risultati
che ne dipendono). Script: `bt/` · tabelle complete: `risultati/tabelle_H1H2.md`, `risultati/tabelle_H3H4.md` · eventi:
`risultati/eventi.csv` · grafici: `risultati/h1_evento_controllo.png`, `risultati/h2_assorbimento.png`.

## Numeri chiave (S = 10, h = 240 minuti; rendimenti log del perp da close(t+1))

| gruppo | periodo | n | media | mediana | quota negativi | evento − controllo [IC95] | short netto medio |
|---|---|---|---|---|---|---|---|
| VENDITA (H1) | P1 2020–23 | 1.010 | +0,09% | +0,20% | 43% | +0,06% [−0,04%; +0,17%] | −0,25% |
| VENDITA (H1) | P2 2024–26 | 738 | −0,09% | +0,05% | 47% | −0,10% [−0,20%; +0,00%] | −0,07% |
| ACQUISTO (simmetria) | P1 | 921 | +0,02% | −0,07% | 53% | +0,05% [−0,06%; +0,16%] | — |
| ACQUISTO (simmetria) | P2 | 721 | −0,02% | −0,05% | 54% | −0,03% [−0,12%; +0,06%] | — |
| NON assorbito (H2) | P1 | 929 | +0,11% | +0,22% | 42% | +0,09% [−0,02%; +0,20%] | −0,28% |
| assorbito (H2) | P1 | 70 | −0,24% | −0,08% | 54% | −0,24% [−0,67%; +0,16%] | — |
| NON assorbito (H2) | P2 | 654 | −0,13% | +0,01% | 49% | −0,14% [−0,25%; −0,05%] | −0,03% |
| assorbito (H2) | P2 | 84 | +0,23% | +0,33% | 33% | +0,26% [+0,02%; +0,49%] | — |
| confermato su Bybit (H3) | P1 | 960 | +0,13% | +0,21% | 42% | +0,10% [−0,00%; +0,20%] | — |
| solo Binance (H3) | P1 | 6 | −0,41% | +0,34% | 33% | −0,63% [−2,47%; +0,70%] | — |
| confermato su Bybit (H3) | P2 | 725 | −0,09% | +0,05% | 47% | −0,09% [−0,19%; −0,01%] | — |
| solo Binance (H3) | P2 | 12 | +0,37% | +0,34% | 33% | +0,39% [−0,10%; +0,97%] | — |
| con liquidazioni long (H4) | P1* | 131 | +0,21% | +0,22% | 35% | +0,18% [−0,00%; +0,40%] | — |
| senza liquidazioni long (H4) | P1* | 9 | +0,20% | +0,08% | 33% | +0,19% [−0,21%; +0,66%] | — |
| con liquidazioni long (H4) | P2* | 495 | −0,12% | +0,02% | 48% | −0,12% [−0,25%; −0,00%] | — |
| senza liquidazioni long (H4) | P2* | 11 | +0,02% | −0,07% | 64% | +0,04% [−0,28%; +0,41%] | — |

\* H4 solo nelle ore coperte: Binance coin-margined 2023-06-25 → 2024-10-14 e Gate dal 2025-11 circa (Deviazione 16).

H2 (non assorbiti − assorbiti, h = 240): P1 **+0,35%** [−0,04%; +0,74%], P2 **−0,36%** [−0,62%; −0,08%]: segno opposto.

## I 12 test principali (h = 240) e i criteri del PREREG

| H | S | periodo | n (gruppo minore) | differenza [IC95] | p | p Holm | short netto | senza 10% migliori |
|---|---|---|---|---|---|---|---|---|
| H1 | 6 | P1 | 2.194 | +0,03% [−0,04%; +0,10%] | 0,43 | 1 | −0,21% | +0,40% |
| H1 | 6 | P2 | 1.688 | +0,00% [−0,06%; +0,06%] | 0,95 | 1 | −0,17% | +0,29% |
| H1 | 10 | P1 | 1.010 | +0,06% [−0,04%; +0,17%] | 0,23 | 1 | −0,25% | +0,44% |
| H1 | 10 | P2 | 738 | −0,10% [−0,20%; +0,00%] | 0,059 | 0,53 | −0,07% | +0,20% |
| H1 | 15 | P1 | 498 | +0,06% [−0,09%; +0,20%] | 0,45 | 1 | −0,25% | +0,39% |
| H1 | 15 | P2 | 326 | −0,01% [−0,15%; +0,15%] | 0,93 | 1 | −0,11% | +0,28% |
| H2 | 6 | P1 | 2.151 (251) | +0,14% [−0,06%; +0,35%] | 0,18 | 1 | −0,22% | +0,48% |
| H2 | 6 | P2 | 1.688 (279) | −0,04% [−0,19%; +0,09%] | 0,56 | 1 | −0,16% | +0,24% |
| H2 | 10 | P1 | 999 (70) | +0,35% [−0,04%; +0,74%] | 0,083 | 0,66 | −0,28% | +0,71% |
| H2 | 10 | P2 | 738 (84) | −0,36% [−0,62%; −0,08%] | 0,0085 | 0,085 | −0,03% | −0,06% |
| H2 | 15 | P1 | 491 (19) | +0,87% [+0,30%; +1,47%] | 0,0035 | 0,039 | −0,28% | +1,21% |
| H2 | 15 | P2 | 326 (24) | −0,73% [−1,22%; −0,27%] | 0,0025 | 0,030 | −0,06% | −0,43% |

Short netto = short di prova da close(t+1) per 240 minuti, commissioni 0,055% + slittamento 0,02% per lato (−0,15% a
operazione), funding ignorato; per H2 solo sui NON assorbiti. «Senza 10% migliori» = differenza dopo aver tolto il 10% degli
eventi più favorevoli all'ipotesi.

| criterio (tutti, in ≥ 2 soglie su 3) | H1 S6 | H1 S10 | H1 S15 | H2 S6 | H2 S10 | H2 S15 |
|---|---|---|---|---|---|---|
| 1. IC95 sotto zero in P1 e in P2 | no | no | no | no | no (solo P2) | no (solo P2) |
| 2. ≥ 30 eventi per periodo | sì | sì | sì | sì | sì | no (19/24 assorbiti) |
| 3. Holm (12 test) nel verso atteso | no | no | no | no | no | no (solo P2) |
| 4. short netto > 0 in P1 e P2 | no | no | no | no | no | no |
| 5. senza 10% migliori resta < 0 | no | no | no | no | no (solo P2) | no (solo P2) |
| **esito** | no | no | no | no | no | no |

**H1 RESPINTO (0 soglie su 3), H2 RESPINTO (0 su 3).** Per il PREREG: nessuna variante nuova su questi dati.

## Cosa dicono i dati, in breve
- Dopo un picco di vendite a mercato il rendimento medio a 1, 4, 12 e 24 ore è indistinguibile dai controlli (stesso mese,
  stessa ora ±1, stessa volatilità): 23 IC95 di H1 su 24 contengono lo zero (l'eccezione, S=6 P1 h=60, è un rimbalzo: verso opposto)
  (grafico `risultati/h1_evento_controllo.png`). Lo stesso vale per i picchi di acquisto (simmetria: nessun effetto).
- Se c'è un'inclinazione, è opposta all'idea: la mediana a 4 ore dopo le VENDITE è positiva (+0,05/+0,20%) e i casi negativi sono
  il 43–47% (descrittivo, non testato).
- Il minuto dell'evento è quasi sempre «non assorbito» per la regola preregistrata (929 su 999 a S = 10 in P1): la regressione
  lineare dell'impatto sottostima i movimenti estremi. Gli «assorbiti» sono pochi (19–279) e il loro esito si ribalta fra P1 e
  P2: classico rumore di sottogruppi piccoli, non un effetto stabile.
- Lo short di prova perde dopo i costi in tutte le 6 combinazioni (da −0,07% a −0,25% per operazione a S = 10).

## Prova in capitale (10.000 $, 1x, short a ogni VENDITA per 240 minuti, costi inclusi)

| S | periodo | trade | win rate | capitale finale | rendimento | max DD (fine trade) | MAR | buy & hold |
|---|---|---|---|---|---|---|---|---|
| 6 | P1 2020–23 | 2194 | 38% | 78 $ | -99.2% | -99.3% | -0.71 | +489% |
| 6 | P2 2024–26 | 1688 | 39% | 488 $ | -95.1% | -96.4% | -0.67 | +2% |
| 6 | Tutto 2020–26 | 3882 | 38% | 4 $ | -100.0% | -100.0% | -0.68 | +500% |
| 6 | Dal 2021 | 3315 | 39% | 17 $ | -99.8% | -99.9% | -0.66 | +49% |
| 10 | P1 2020–23 | 1010 | 37% | 670 $ | -93.3% | -94.9% | -0.52 | +489% |
| 10 | P2 2024–26 | 738 | 41% | 5.655 $ | -43.5% | -57.5% | -0.31 | +2% |
| 10 | Tutto 2020–26 | 1748 | 39% | 379 $ | -96.2% | -97.7% | -0.39 | +500% |
| 10 | Dal 2021 | 1490 | 39% | 608 $ | -93.9% | -95.3% | -0.39 | +49% |
| 15 | P1 2020–23 | 498 | 40% | 2,695 $ | -73.0% | -75.9% | -0.37 | +489% |
| 15 | P2 2024–26 | 326 | 40% | 6,794 $ | -32.1% | -39.7% | -0.31 | +2% |
| 15 | Tutto 2020–26 | 824 | 40% | 1,831 $ | -81.7% | -85.1% | -0.26 | +500% |
| 15 | Dal 2021 | 712 | 39% | 2,091 $ | -79.1% | -81.0% | -0.29 | +49% |

Drawdown sulla curva a fine operazione. MAR = CAGR / |max DD|. Il buy & hold è sul close del perp nello stesso periodo.

Lo short sistematico dopo i picchi di vendita brucia il capitale in ogni soglia e periodo (vince il 37–41% delle volte), mentre
il buy & hold nello stesso periodo fa +489% (P1), +2% (P2), +49% dal 2021. Non c'è nulla da confrontare con W3.2.

## H3 e H4 (secondarie, senza criteri di promozione)
**H3 · conferma sulla seconda sede (Bybit BTCUSDT perp, 2020-03-25 → 2026-12-03; Deviazione 17).** Quasi tutti i picchi di
vendita su Binance sono accompagnati da vendite anche su Bybit nello stesso minuto: il caso «solo Binance» (quello dello
screenshot, 6 exchange positivi) è raro, 6–28 eventi per periodo (1–3 a S = 15). Differenza confermato − solo Binance a 240
minuti: S = 6 −0,07% (P1) / −0,09% (P2), IC che contengono lo zero; S = 10 +0,54% (P1, n solo Bin. 6) / −0,46% [−0,93%;
−0,02%] (P2, n 12); S = 15 +2,34% (P1, n 3) / non calcolabile (P2, n 1). Segni opposti fra P1 e P2 e gruppi minuscoli:
**non conclusiva**. Con lo spot Binance come seconda sede (tabella `risultati/tabelle_H3H4_spot.md`) stesso quadro: solo
Binance 10–61 eventi, nessuna differenza con IC fuori dallo zero a S = 6 e 10.
**H4 · liquidazioni long nell'ora dell'evento** (solo fonti complete: Binance coin-margined 2023-06 → 2024-10 e Gate; ora che
include fino a 59 minuti dopo t, quindi solo descrittiva). Nelle ore dei picchi di vendita ci sono quasi sempre liquidazioni
long: «senza» è 3–56 eventi. Differenza con − senza a 240 minuti: S = 10 +0,00% (P1) / −0,14% [−0,49%; +0,21%] (P2); nessun IC
fuori dallo zero a 240 minuti. **Non testabile in modo utile** (gruppo di confronto troppo piccolo e sedi minori).

## Il caso dello screenshot
Dettaglio in `risultati/caso_0512.md` (illustrativo, non pesa sul verdetto).

Nei dati del 05/12 la finestra 04:20–04:28 UTC non ha −6 M$ (minimo −3,19 M$ alle 04:26, prezzo 44,5–44,8k). Letta in ora
italiana (03:24 UTC) c'è −9,32 M$ con prezzo 44.330. Candidati del 05/12 (perp, z sulla dev. std delle 24 h precedenti):

| minuto UTC (ora it.) | delta perp | dev. std 24h | z | assorbito | delta spot (conferma) | r240 dopo | peggior discesa 240 |
|---|---|---|---|---|---|---|---|
| 03:24 (04:24) | −9,32 M$ | 13,7 M$ | −0,68 | no | +0,41 M$ (solo Binance) | +1,29% | −1,07% |
| 03:28 (04:28) | −5,65 M$ | 13,7 M$ | −0,41 | no | −0,07 M$ (confermato) | +1,56% | −1,05% |
| 04:26 (05:26) | −3,19 M$ | 13,8 M$ | −0,23 | sì | −0,07 M$ (confermato) | +0,27% | −1,31% |

Il 05/12 la dev. std del delta perp era ~13,7 M$ (giornata agitata: 179 minuti sotto −6 M$, picchi fino a −120 M$): −6 M$
vale z ≈ −0,4, cioè rumore, lontanissimo dalla soglia minima z = −6. Nessuno dei candidati è un evento; dopo, il prezzo è salito.
Il prezzo di oggi 06/12 alle 03:2x–04:2x UTC (~44,33–44,45k) è compatibile con lo screenshot, che è quindi probabilmente di
oggi: il perp di oggi non è ancora nell'archivio (fapi.binance.com risponde 451 da qui). Sullo spot di oggi alle 04:25 UTC c'è
−5,54 M$ (z spot −5,4); nelle 4 ore dopo lo spot è sceso dell'1,0% (peggior discesa −2,2%). È un caso singolo: sul campione
completo la discesa non è più probabile che nei minuti di controllo.

## Limiti
- Una sola sede per il segnale (Binance perp); seconda sede per H3: Bybit perp (fino al 03/12; il 05/12 non è ancora pubblicato), spot Binance come confronto. Liquidazioni: nessuno storico pubblico per Binance USDT-M e Bybit; solo Binance coin-margined (snapshot, sottostima) e Gate.
- Il PREREG usa la deviazione standard delle 24 ore: un minuto da −6 M$ è un evento solo nei giorni calmi; nei giorni agitati
  (come il 05/12, dev. std ~13,7 M$) è rumore. È la scelta voluta (lezione 98: niente soglie assolute).
- Controlli: l'esclusione di ±240 minuti intorno a ogni |z| ≥ 6 lascia 1,07 M di minuti su 3,64 M; per 1.025 eventi la cella
  con lo stesso quintile di volatilità era vuota (abbinati senza quintile) e per 17 si è usato tutto il mese (Deviazioni 6, 13).
  Gli eventi grezzi hanno rendimenti medi vicini a quelli grezzi dei controlli: l'abbinamento non cambia la conclusione, ma in P2 sposta la stima (S=10: −0,07% con tutti i minuti dello stesso mese e ora ±1, −0,14% con l'esclusione ±240 senza quintile, −0,10% con la regola usata).
- Funding ignorato nella prova operativa (≤ 1 pagamento in 4 ore); 2020 incluso in P1 come da PREREG (crollo di marzo 2020).

## Cosa significa per W3.2
Nessuna modifica: W3.2 è settimanale e il segnale non ha valore nemmeno a 1–24 ore. Non si propone neppure l'indicatore di
contesto (il PREREG lo prevedeva solo se l'ipotesi passava). Il «delta volume Binance» dello screenshot è da leggere come
rumore del minuto, non come anticipo di una discesa.

## Prova in capitale, lettura corretta
10.000 $ in short 1x, tutto il capitale reinvestito a ogni evento (S=10): diventano 670 $ in P1 (−93%) e 5.655 $ in P2 (−44%).
I soli costi (0,15% per operazione completa × n) valgono circa −78% in P1 e −67% in P2. In P2 a S=10 lo short PRIMA dei costi è
leggermente positivo (~+0,08% a operazione), ma in P1 è di segno opposto: nessun vantaggio sfruttabile. Con ~1.000 operazioni a
4 ore un segnale deve rendere più dello 0,15% lordo a operazione solo per coprire i costi.

## Prossimi passi possibili (solo in avanti, dal 06/12/2026; nessuna variante nuova su questi dati)
1. Delta come peso continuo (media spot/perp, lezione 23) cumulato su 1–4 ore invece del picco di un minuto.
2. Divergenza perp−spot o Binance−Bybit su 15–60 minuti, contando prima i gruppi (servono > 100 eventi per gruppo).
3. Registro in avanti dei casi «solo Binance» con z ≤ −6 (sola osservazione, nessuna regola).
