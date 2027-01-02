# Entrate e uscite scaglionate, DCA, copertura su W3.2 · risultati (02/01/2027)

> **Corretto dalla revisione indipendente:** leggere prima `REVISIONE.md` (opzioni stimate troppo care, U2/U3/B1 dipendono da una operazione, spiegazione di A3).
Solo BTC, conto 60.000 $, dati fino al 01/01/2027. Regole: `PREREG.md` (commit e04e9faf) e `DEVIAZIONI.md`. Tutte le tabelle: `risultati.txt`.

## Conclusione
**Nessuna delle 22 prove passa: W3.2 resta com'è e lo studio si chiude.** Per avere meno calo, la via dimostrata è investire meno capitale.
- **Entrare a pezzi non conviene.** Le quattro entrate a tempo o con limite rendono 5–8 punti l'anno in meno di W3.2 ridotta allo stesso calo. Le due che aggiungono
  a favore (E5, E6) fanno pari dal 2018 e perdono 15–24 punti dal 2021.
- **Uscire a pezzi: non dimostrato.** Vendere una parte a +1R o a +15/30/45% (U2, U3, U4) dà +3/+5 punti a pari calo, ma il caso basta a spiegarlo (p 0,24–0,36).
  Rallentare l'uscita (U5, U6) peggiora.
- **Coprire con opzioni costa troppo:** −11 e −21 punti l'anno, e il calo massimo non scende nemmeno (−22% e −25% contro −21%).
- **Coprire con un perp a +20% (B1)** è la migliore delle coperture stabili: +5,6 punti, p 0,16. In pratica equivale a vendere metà. Non dimostrata.
- **L'hedge classico a −5% (B4)** sembra buono dal 2018 (+10 punti) solo grazie a due operazioni, gennaio 2018 e marzo 2020. Dal 2021 perde 12 punti l'anno.
- **Chi possiede già BTC** è il caso in cui coprire può servire: vedi sotto. Anche lì la prova non passa.

## Conviene scaglionare/coprire o basta investire meno?
Basta investire meno. W3.2 dal 2018 rende il 45,1% l'anno con calo −37,3%; tenendo una parte in contanti:

| Quota in W3.2 | Calo massimo | CAGR | Chi ha lo stesso calo |
|---|---|---|---|
| 82% | −31,3% | 36,6% | U2 39,8%; B1 42,4% (calo −31,4%) |
| 79% | −30,4% | 35,4% | U3 40,7%; U4 38,7%; U1 29,4% |
| 72% | −28,0% | 32,2% | E6 32,4% |
| 68% | −26,6% | 30,3% | E3 24,8% |

U2, U3, U4 e B1 stanno sopra anche dal 2021 e senza l'operazione migliore. Mancano però le prove: con 23 operazioni l'incertezza va da −8/−13 a +18/+24 punti, quindi lo
studio **non dimostra che siano inutili, solo che non si può distinguerle dal caso**. Inoltre fra il 2019 e il 2021 rendono meno di W3.2; il vantaggio viene soprattutto
dal 2025–26. Il costo è sempre lo stesso: tagliano i grandi long (dicembre 2020: da +71% a +40/47%).

## Le 22 prove
Vantaggio = punti di CAGR a pari calo. Campione dal 2018; B2, B3, A4–A6 dal 24/03/2021. Riferimento: W3.2 per E, U, B; BTC tenuti per A.

| Prova | Finale $ | CAGR | Calo | Vantaggio | p | Holm | Dal 2021 | 2026: oper., utile, da 60.000 $, calo |
|---|---|---|---|---|---|---|---|---|
| **W3.2** | 1.712.009 | 45,1% | −37,3% | – | – | – | – | 4, 75%, 82.062, −18% |
| **BTC tenuti** | 207.271 | 14,8% | −81,2% | – | – | – | – | –, –, 33.805, −56% |
| E1 giorni 0-2-4 | 1.140.890 | 38,7% | −37,5% | −6,6 | 0,889 | 1 | −5,4 | 4, 75%, 78.346, −20% |
| E2 giorni 0-7-14 | 720.093 | 31,8% | −33,7% | −8,2 | 0,892 | 1 | −19,2 | 4, 50%, 72.524, −21% |
| E3 limite, resta metà | 442.276 | 24,8% | −26,6% | −5,4 | 0,912 | 1 | −15,0 | 4, 75%, 70.724, −10% |
| E4 limite, poi mercato | 746.879 | 32,3% | −32,3% | −5,6 | 0,983 | 1 | −16,5 | 4, 50%, 71.020, −22% |
| E5 metà a +0,5 ATR | 1.080.960 | 37,9% | −32,0% | +0,2 | 0,580 | 1 | −14,5 | 4, 75%, 71.932, −21% |
| E6 terzi a +0,5/+1 ATR | 751.734 | 32,4% | −28,0% | +0,3 | 0,763 | 1 | −23,5 | 4, 50%, 65.122, −24% |
| U1 terzi a +10/+20% | 610.588 | 29,4% | −30,4% | −6,0 | 0,496 | 1 | +10,3 | 4, 100%, 87.437, −9% |
| U2 metà a +1R | 1.224.100 | 39,8% | −31,3% | +3,2 | 0,357 | 1 | +3,5 | 4, 75%, 94.754, −14% |
| U3 terzi a +1R/+2R | 1.297.283 | 40,7% | −30,4% | +5,3 | 0,359 | 1 | +4,2 | 4, 75%, 90.418, −14% |
| U4 quarti a +15/30/45% | 1.137.862 | 38,7% | −30,4% | +3,2 | 0,239 | 1 | +5,1 | 4, 75%, 86.387, −15% |
| U5 metà con lo stop | 1.369.595 | 41,5% | −45,3% | −12,5 | 0,889 | 1 | −3,0 | 4, 75%, 78.843, −20% |
| U6 uscita 0-2-4 | 1.739.468 | 45,4% | −38,5% | −1,6 | 0,591 | 1 | −0,8 | 4, 75%, 81.511, −20% |
| B1 perp a +20% | 1.441.990 | 42,4% | −31,4% | +5,6 | 0,162 | 1 | +11,9 | 4, 75%, 95.951, −14% |
| B2 opzione sempre | 179.329 | 20,9% | −25,0% | −20,5 | 1,000 | 1 | −20,5 | 4, 75%, 75.829, −20% |
| B3 opzione da +20% | 251.314 | 28,2% | −21,7% | −11,1 | 0,955 | 1 | −11,1 | 4, 75%, 74.291, −17% |
| B4 hedge a −5% | 1.719.654 | 45,2% | −29,9% | +10,4 | 0,364 | 1 | −12,0 | 4, 75%, 73.870, −20% |
| A1 short 100% | 399.753 | 23,5% | −71,4% | +8,0 | 0,254 | 1 | +12,6 | 3, 100%, 53.035, −26% |
| A2 short 50% | 302.665 | 19,7% | −72,1% | +4,2 | 0,254 | 1 | +6,1 | 3, 100%, 42.887, −37% |
| A3 short se non long | 1.683.322 | 44,8% | −47,2% | +33,1 | 0,0115 | 0,253 | +44,3 | 2, 100%, 58.505, −14% |
| A4 put −20% | 50.040 | −3,1% | −70,0% | −3,6 | 0,745 | 1 | −3,6 | 5, 20%, 40.588, −42% |
| A5 put −10% | 44.288 | −5,1% | −70,5% | −5,5 | 0,817 | 1 | −5,5 | 5, 40%, 44.313, −37% |
| A6 collar | 53.936 | −1,8% | −50,0% | −4,8 | 0,785 | 1 | −4,8 | 5, 20%, 42.606, −38% |

Dal 24/03/2021 i riferimenti valgono: W3.2 393.029 $ (38,5%, calo −21,1%); BTC tenuti 54.353 $ (−1,7%, calo −76,6%).

**Classifica per rendimento (dal 2018):** U6, B4, W3.2, A3, B1, U5, U3, U2, E1, U4, E5, E6, E4, E2, U1, E3, A1, A2, BTC. Le prime due superano W3.2 di 0,1–0,3 punti: è un pareggio.
**Classifica per calo (dal meno profondo):** E3, E6, B4, U4, U3, U1, U2, B1, E5, E4, E2, W3.2, E1, U6, U5, A3, A1, A2, BTC.
**Con opzioni (dal 24/03/2021):** W3.2 è prima sia per rendimento sia per calo.

## Quando la copertura serve: BTC già posseduti
- **A3** (short su tutti i BTC ogni volta che W3.2 non è long) porta il calo da −81% a −47% e il finale da 207.000 a 1.683.000 $. È il risultato più forte dello studio, ma p 0,0115
  diventa 0,25 dopo la correzione per 22 prove: **non passa**. È quasi W3.2 fatta tenendo i BTC: chi può vendere ottiene lo stesso finale con meno calo (W3.2: 1.712.000 $, −37%).
  Ha senso solo per chi non vuole o non può vendere.
- **A1/A2** (short solo quando W3.2 è short) aiutano poco: calo ancora −71/−72%, perché buona parte del 2018 e del 2022 è scesa senza segnale short.
- **Put e collar** rendono meno che vendere una parte dei BTC (15% per le put, 48% per il collar). Le put rinnovate ogni 3 mesi non fermano un ribasso lungo:
  ogni rinnovo riparte più in basso e ogni volta si paga (calo −70%).

## DCA puro (descrittivo)
1. A un anno le 52 rate settimanali battono il «tutto subito» solo nel **40%** degli avvii.
2. A un anno la mediana da 60.000 $ è **74.920 $** contro 82.236 $ del tutto subito.
3. Il calo mediano a un anno è **−28%** contro −50%: protegge perché metà dei soldi, in media, è ancora ferma. A 3 anni la protezione sparisce (−62% contro −67%).

Nel solo 2026: tutto subito 33.738 $, 52 settimane 42.071 $, metà W3.2 e metà DCA 55.387 $, W3.2 82.062 $.

## Limiti
- **Opzioni = stime.** DVOL a 30 giorni usata anche per i 3 mesi, volatilità aggiunta scelta a mano e fissa, spread sempre al 4%, nessun prezzo vero di Deribit. Con aggiunta zero
  B2 resta a −15,9 punti, B3 a −8,0, A5 a −2,5; A4 (+0,3) e A6 (−0,4) diventano un pareggio. Il no a B2 e B3 è solido, quello ad A4 e A6 dipende dalla stima.
- **Funding 2018–19 assente** (messo a zero, come nel modello). Margini e rischio di liquidazione dei perp non simulati: favorisce B1, B4, A1–A3.
- **Poche operazioni**: servirebbero vantaggi di circa 10–20 punti l'anno per essere dimostrabili.
- **Statistica severa**: il p è la quota di ricampionamenti senza vantaggio, non una prova centrata sullo zero; con vantaggio nullo può stare sopra 0,5 (E5, E6).
- **Ordine delle scelte**: `DEVIAZIONI.md` è stato scritto prima degli esiti ma non committato; lo provano solo orario e impronta. La più pesante è regolare in BTC il risultato delle
  coperture: lasciandolo in contanti A3 scende da +33 a +18 punti (p non ricalcolato: controllo solo descrittivo).
- **Aggiunte dopo gli esiti**: più decimali nelle classifiche, la riga DCA 2026 e i controlli incrociati. Nessuna regola e nessuna prova modificata.

## Controlli
W3.2 riprodotta al centesimo su tre campioni; 24 test su casi fatti a mano; U2 e U3 uguali al motore indipendente di `ingressi_uscite`; A1–A3 uguali a una formula chiusa;
storico troncato in 5 date senza alcuna differenza (nessuno sguardo al futuro).

## Testo proposto per RESEARCH.md
**Lezione** (02/01/2027; research/scaglioni_copertura, PREREG e04e9faf, 22 prove, Holm): su W3.2 scaglionare o coprire non batte il semplice investire meno. Entrate a pezzi −5/−8 punti
l'anno a pari calo (quelle a favore pari dal 2018, −15/−24 dal 2021); prese di profitto parziali e perp a +20% +3/+6 ma p 0,16–0,36, non dimostrate; opzioni −11/−21; hedge a −5% retto da
due operazioni del 2018 e 2020. Per chi possiede già BTC lo short quando W3.2 non è long porta il calo da −81% a −47% (p 0,0115, Holm 0,25: non passa), senza battere W3.2 stessa.
Con 23 operazioni un vantaggio sotto i 10–20 punti non si può dimostrare: non riproporre varianti di scaglioni senza dati nuovi.
