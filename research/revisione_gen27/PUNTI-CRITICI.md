# W3.2 prima del capitale reale · punti critici e scheda 2027 · 02/01/2027
Fonti: `research/esame_w32/RISULTATI.md` (esame statistico, controllato da un revisore), `RISULTATI.md` e `scelta_capitale.txt` di questa cartella (i difetti sono stati
riprodotti due volte; le simulazioni sul capitale non hanno avuto una revisione separata). W3.2 non è stata modificata. Non è una consulenza finanziaria.

## Punti critici, dal più grave
| # | Punto | Prova | Rimedio | Stato |
|---|---|---|---|---|
| 1 | **Il rendimento atteso è circa metà di quello storico** e non si può escludere che parte del vantaggio sia fortuna | esame: 14–21% l'anno prudente contro 36,5%; anno in perdita 1 su 4–5 | tarare capitale e aspettative sulla stima prudente | decisione dell'utente |
| 2 | **Gli importi dei messaggi restano su 30.000 $ per conto** anche dopo una perdita: dopo uno stop pieno il rischio vero è il 34% del conto, dopo due il 51% | `weekly.asset_capital`; B9-N1 | importi sul saldo aggiornato | serve un sì |
| 3 | **Molto guadagno viene restituito**: senza uscita per distribuzione, in mediana il 70% del massimo raggiunto (operazioni arrivate a +10%). La distribuzione non scatta sui long da marzo 2024 | B1 | nessuno dimostrato: studio sulle uscite a scaglioni a parte | limite noto |
| 4 | **Un'uscita dimenticata costa molto**: −11% BTC e −26% ETH sul finale con 7 giorni di ritardo; «Chiudi» e «Stop toccato» partono una volta sola | B4, B9-N2 | promemoria d'uscita già pronti, spenti | serve un sì |
| 5 | **Operazione annullata dai dati rivisti**: se eri già entrato non arriva un avviso chiaro e lo stop non è più sorvegliato | B9-A7 | avviso «segnale annullato» e sorveglianza dello stop | serve un sì |
| 6 | **Un giorno di dati vuoto spegneva i segnali** fino a 15 giorni senza avviso | B5, B9-A6 | ora si segnala (con la conseguenza) | corretto, mai successo nei dati salvati |
| 7 | **Uno stop pieno farebbe scattare «fuori dal backtest»**, pur essendo previsto (−25,2%) | `limiti.LIMITS`; B9-N4 | allineare alla soglia d'arresto scelta | dipende dalla decisione sul rischio |
| 8 | **ETH è il pezzo debole**: non supera l'esame, senza le 3 operazioni migliori 2% l'anno, non riduce il calo in modo utile | esame Q1, Q4; B7 | valutare una quota più piccola | decisione dell'utente |
| 9 | Ingressi al bordo: 15 su 38 passano per pochissimo | B6 | nessuno: è casualità normale | limite noto |
| 10 | «Lunedì ti confermo» arrivava martedì; domenica mancante non spiegata | B9-N5, N6 | testi | corretti |

Prezzo dello stop: in 9 stop veri il prezzo, nel minuto del tocco, ha chiuso fino al 3,1% oltre il livello. L'ordine va messo sull'exchange, non solo seguito con l'avviso.

## Quando conviene lo stop
1. **Sull'operazione: quello che c'è.** Più stretto (−5, −8, −10% della quota) toglie il 32–54% del finale su BTC e il 18–41% su ETH, e di solito aumenta il calo. −15/−20%: differenze fatte da 1–3 operazioni.
2. **Togliere lo stop mobile non conviene**: BTC dal 2018 da 285.335 a 192.665 $, calo da −37 a −52%.
3. **Sulla strategia intera serve un secondo stop, largo.** Arresto definitivo in base al calo dal massimo del capitale assegnato (simulazioni a 3 anni, scenario prudente contro W3.2 senza più vantaggio):

| Soglia | Scatta per sbaglio se W3.2 funziona | Scatta se W3.2 non vale più | Capitale mediano se funziona (senza arresto 106.500 $) |
|---|---|---|---|
| −20% | 83% | 100% | 69.500 $ |
| −25% | 49% | 98% | 89.600 $ |
| −30% | 25% | 89% | 101.500 $ |
| **−35%** | **10%** | **75%** | **105.300 $** |
| −40% | 4% | 59% | 106.400 $ |

## Quanto capitale assegnare (60.000 $, regole invariate, scenario prudente)
| Assegnato a W3.2 | Persi se scattano i due stop iniziali | Anno 1: valore centrale | 8 casi su 10 | Calo nel 1° anno: tipico / 1 su 10 | Calo in 3 anni: tipico / 1 su 10 | Arresto a −35% dall'inizio |
|---|---|---|---|---|---|---|
| 24.000 $ (40%) | 6.100 $ | 64.400 $ | 57.300–77.400 $ | −5.400 / −8.100 $ | −10.200 / −16.700 $ | −8.400 $ |
| **36.000 $ (60%)** | **9.100 $** | **66.600 $** | **56.000–86.100 $** | **−8.200 / −12.100 $** | **−15.300 / −25.000 $** | **−12.600 $** |
| 48.000 $ (80%) | 12.200 $ | 68.800 $ | 54.700–94.700 $ | −10.900 / −16.200 $ | −20.400 / −33.400 $ | −16.800 $ |
| 60.000 $ (100%) | 15.200 $ | 71.100 $ | 53.400–103.400 $ | −13.600 / −20.200 $ | −25.500 / −41.700 $ | −21.000 $ |

I cali in dollari a 3 anni si misurano dal massimo raggiunto, quindi comprendono anche guadagni restituiti. Anno in perdita: 24% dei casi in ogni riga.
**Proposta:** iniziare con 36.000 $ (18.000 + 18.000), il resto fermo; salire a 60.000 $ dopo 6 operazioni chiuse senza aver toccato l'arresto e con esecuzione vicina al modello; arresto a −35%.
Il numero di 6 operazioni è un criterio pratico, non una prova statistica: per dimostrare un vantaggio servirebbero anni.

## Regole d'avvio
1. Si entra solo su un segnale nuovo. Gli short oggi aperti sono solo del modello.
2. Ordine di stop sull'exchange subito dopo l'ingresso; si sposta quando arriva il messaggio.
3. Attesa normale prima del primo ingresso: 50–70 giorni, fino a 4–6 mesi.
4. Uscite entro 24 ore dal messaggio. 5. Nessun aumento di rischio dopo una perdita o una vincita.

**Limiti:** prove su 2021–2026, circa 6 finestre annuali indipendenti. Stop e cali simulati sulle chiusure; imposte, guasti e fallimento dell'exchange esclusi.
