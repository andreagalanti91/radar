# PREREG · Esame di credibilità della W3.2 su BTC ed ETH · 21/12/2026

Scritto PRIMA di calcolare gli esiti sui dati reali. Va committato insieme a `es_conteggio.csv`, `es_conteggio.py`, `es_dati.py`,
`es_motore.py`, `es_stat.py`, `es_sintetico.py`, `es_run.py`, `test_es.py` (lezione 132). La fase 2 si lancia una sola volta:
`python3 -I research/esame_w32/es_run.py --fase2` (rifiuta se un file non è committato o è modificato, se esistono già `risultati.txt`,
`decisioni.csv` o `fase2.log`, se mancano le candele a 1 minuto o la loro impronta è diversa). Dopo non si cambia nulla: ogni
correzione va in un ADDENDUM committato prima di rilanciare.

## 1. Domanda e vincoli
Quanto è credibile il rendimento storico della W3.2 (BTC 10.000 → 84.820 $ dal 2021, 242.755 $ dal 2018; ETH 39.572 $ dal 2021) e che
rendimento e che calo è ragionevole aspettarsi? **Nessuna variante di questo studio può essere adottata**: senza flusso, altri giorni,
7 quote, regole semplici e rischio diverso servono solo da confronto. Un esito che conferma e uno che smentisce valgono uguale.
W3.2 (`radar/weekly.py`) non si tocca. I dati finiscono il 24/11/2026: lo studio non dà indicazioni sulle posizioni in corso.

## 2. Che cosa NON è nuovo (dichiarato)
- **Nessun campione è davvero nuovo.** I dati 2018–2026 sono già stati usati per scegliere regole e parametri. L'unico fuori campione
  è dal 22/11/2026 (qui 2 giorni: non si valuta). Le correzioni di Q1 riducono il problema, non lo eliminano.
- Già pubblicati e visti da chi scrive: i 7 giorni su BTC (lezione 94: domenica 78,5k, mediana 62,7k, media 58,3k al 15/11) e su ETH
  (lezione 134); W2 senza flusso 75k contro 119k (`w2_robustezza`); W3.1 senza distribuzione 20,7k contro 27,2k e solo prezzo CAGR/calo
  0,68 contro 1,90 (105, 104); dipendenza dai 3 migliori (99: ×7,88 → ×2,59); DSR 0,98–0,999 con varianza «dei vicini» e 0,28–0,47
  con prove indipendenti; bootstrap di W2; compra-e-tieni 20,6k; prezzo > SMA40 36,9k (calo −54%, 11/2026); alt −2,4% l'anno nel
  2024–26 (152). Di Q2 (rimescolamento), Q5 (minuti), Q6 (pari calo) e di Q3/Q4 su BTC+ETH non esiste un esito precedente.
- Visto preparando questo studio: solo `verifica.txt` (scarti), `conteggio.txt` (conteggi, motivi d'uscita), correlazione del flusso con il
  rendimento dei 14 giorni precedenti (BTC 0,41, ETH 0,21) e sua memoria settimanale (0,66, 0,28, 0,16 a 1, 2, 4 settimane; circa 0 a
  8), usate per fissare i blocchi da 8 settimane. `sintetico.txt` usa solo mercati finti.

## 3. Dati
- Frame congelati di `research/uscite_ideali` (fine 24/11/2026): BTC21 (dal 01/01/2021), BTC18 (dal 01/01/2018), ETH21 (dal 11/01/2021);
  94 alt dello scanner con 1.733 operazioni. BTC+ETH = due conti separati da 10.000 $ dall'11/01/2021 (2.144 giorni), mai ribilanciati.
- **BTC18: il flusso perp vero esiste solo dal 12/04/2020**; prima è il CVD spot. Le prove di Q2 si fanno quindi solo dal 2021.
- Le 94 alt sono scelte col senno di poi (scanner di oggi, mediana di liquidità sull'intero periodo). Le fasce di liquidità invece usano solo
  dati noti: il primo giorno del mese, terzili della mediana a 90 giorni del volume perp in dollari fino al giorno prima. In più la
  riga «≥5M$»: solo le monete con quella mediana sopra 5 M$ alla data.
- Candele a 1 minuto Binance spot e perp di BTC ed ETH 2020–2026 (cache dello scratchpad, SHA-256 in `es_dati.py`): massimi, minimi
  e chiusure spot coincidono con i frame giornalieri (7 giorni con minuti mancanti per asset). Per BTC 2018–2019 solo estremi giornalieri.

## 4. Motore
`es_motore.corsa` rifà il ciclo di `radar.weekly.simulate` su condizioni già calcolate; scarto 0,00 $ su ogni giorno per BTC18, BTC21, ETH21
e le 94 alt. Costi, rischio e soglie importati. I 7 giorni usano `radar.weekly.simulate` stesso su un calendario traslato: candele da 7
giorni che finiscono nel giorno scelto, flusso = media dei 3 giorni che finiscono il giorno PRIMA, esecuzione all'apertura successiva.

## 5. Domande, statistica, confronto
**Prove che decidono: 5 (D1, D4, D5, D6, D7), corrette con Holm (m = 5, α 5%, una coda).** D2 e D3 (flusso su BTC+ETH) restano stime: sui mercati
finti, con 14 + 15 operazioni, non trovano nemmeno un flusso molto informato (§7). Tutto il resto è stima o descrizione e non decide.

### Q1 · Ricerca multipla
- **Conteggio** (`es_conteggio.csv` → `conteggio_prove.txt`, ogni voce con riga di RESEARCH.md o numero di righe del file, controllata da un
  test), solo prove precedenti al commit 50c4a050 (22/11/2026 14:48 UTC): **basso 146** = catena da cui vengono i pezzi di W3.2; **centrale
  1.784** = più tutte le regole e varianti su BTC a orizzonte giornaliero/settimanale (minimo dichiarato di ogni studio); **alto 25.337** =
  massimi, vicini, superfici, regole intraday, altri asset e celle statistiche. Il git parte dal 18/11/2026: prima vale solo il diario.
- **D1 (decide)**: prova del massimo a spostamento circolare su BTC21. Si ricostruiscono 908 regole provate (864 della famiglia W2/W3: SMA
  30/40/50 × EMA 15/20/26 × trailing 2/2,5/3 × MACD sì/no × flusso no/1/3/7 g × distribuzione sì/no × short sì/no; 44 regole classiche).
  Le loro esposizioni scorrono tutte insieme rispetto ai rendimenti (188 spostamenti di settimane intere, almeno 60 in ciascun verso):
  restano esposizione, durata, costi, code e correlazione fra le regole; sparisce il tempismo. p = (1 + spostamenti in cui la MIGLIORE delle
  908 ha Sharpe ≥ W3.2)/189 (minimo 0,0053, sotto 0,05/5 = 0,01). Le 60 settimane sono state fissate sui dati finti: con 4 lo
  spostamento circolare anticipava le medie lente (futuro nel termine di confronto) e la prova non respingeva quasi mai.
- **Sharpe corretto (DSR)** su rendimenti settimanali, con asimmetria e curtosi: prove 1/10/146/1.784/25.337, tutte distinte o ridotte per la
  correlazione media (N′ = ρ + (1−ρ)N), con due varianze: fra le 908 ricostruite, o di prove indipendenti senza abilità (1/anni). Anche con
  T = numero di operazioni. ETH21 e BTC18 come sensibilità.
- **Tenuta della classifica**: correlazione ρ fra gli Sharpe delle 864 regole nelle due metà (BTC/ETH 2021–23 e 2024–26; BTC18 2018–20 e 2021–26);
  λ = max(0, 2ρ/(1+ρ)); Sharpe atteso = mediana della famiglia + λ·(W3.2 − mediana). È lo scenario **CENTRALE** di Q4.
### Q2 · Contributo del flusso
Flusso vero contro: nessun filtro all'ingresso; nessuna distribuzione; distribuzione col solo funding; niente flusso; flusso **rimescolato a
blocchi di 8 settimane** (1.000 estrazioni; stesso ordine per tutte le monete; prezzi, medie, ATR, funding intatti). Statistica: logaritmo del
capitale finale (alt: indice equipesato ribilanciato ogni giorno). p = (1 + #{rimescolato ≥ vero})/1.001. **D2** ingresso BTC+ETH, **D3** uscita per
distribuzione BTC+ETH, **D4** ingresso alt, **D5** uscita alt. Descrittivi: entrambi insieme, BTC ed ETH separati, fasce, blocchi da 4 e 13
settimane (300 estrazioni).
### Q3 · Calendario
I 7 giorni e le 7 quote (1/7 del capitale per giorno, mai ribilanciate) su BTC21, ETH21, BTC+ETH, BTC18. **Non è un test**: con 7 giorni il p
minimo è 1/7 = 0,14. Stima: CAGR domenica − CAGR 7 quote, IC 95% da bootstrap appaiato a blocchi.
### Q4 · Poche operazioni
Bootstrap stazionario a blocchi di 91 giorni (10.000) e per operazioni intere con la loro attesa (5.000; solo asset singoli); togliendo le 1/2/3
operazioni migliori (diventano giorni fermi); a 1, 3, 5 anni: percentili di capitale, CAGR, calo massimo; probabilità di perdita e di calo oltre
25/40/50%. Scenari: com'è; senza le migliori; CENTRALE; **DURO** (Sharpe meno il massimo atteso dal caso fra 1.784 prove).
### Q5 · Rischio reale
Calo massimo con candele a 1 minuto (minimo contro il massimo delle chiusure e contro il massimo assoluto); scarto oltre lo stop nelle uscite
vere e nei giorni in cui è stato toccato un livello a 5/8/10/15% dall'apertura (chiusura del minuto, peggiore dei 5 minuti, avviso orario +
10 minuti a mano; long su spot dal 2020, short su perp dal 2021 perché il 13/03/2020 il perp ETH ha un massimo del 170% sopra lo spot); storico rifatto con quegli scarti; perdita sul capitale totale se gli stop in vigore di BTC ed ETH scattano insieme,
giorno per giorno, anche con il salto al 95° percentile; quanto spesso i due crollano nello stesso giorno/ora.
### Q6 · Confronto semplice
Compra-e-tieni e «long sopra la SMA 40 settimane, altrimenti liquidità» con i costi di W3.2, ridotti (o a leva fino a 3x, senza costi: a loro
favore) allo stesso calo massimo di W3.2. Statistica: differenza di CAGR a pari calo, bootstrap appaiato (5.000, quota ricalcolata ogni
volta). **D6** contro SMA40 e **D7** contro compra-e-tieni, su BTC+ETH. Si ripete per W3.2 nello scenario CENTRALE.

## 6. Letture scritte prima
| Se esce… | si dirà… |
|---|---|
| **Q1** D1 passa Holm e DSR (1.784 prove distinte, varianza ricostruita) ≥ 0,95 | «il vantaggio di tempismo regge alla correzione per le prove» |
| una sola delle due | «risultato fragile: una sola correzione regge» |
| nessuna | «non distinguibile dalla migliore fra tante regole senza abilità» (non «non funziona») |
| **Q2** su BTC+ETH (D2, D3): p ≤ 0,05 e meglio di senza / p ≥ 0,95 / altrimenti | «indizio a favore, non una prova» / «indizio contrario» / «non rispondibile con così poche operazioni» |
| **Q2** sulle alt (D4, D5): passa Holm e vero > senza flusso | «contributo dimostrato» |
| passa Holm ma vero ≤ senza flusso | «batte un filtro casuale, non l'assenza del filtro: non serve a guadagnare di più» |
| non passa | «contributo non dimostrato», con la potenza del §7 accanto; p ≥ 0,975: «dannoso» |
| **Q3** domenica − 7 quote ≤ 3 / 3–10 / > 10 punti di CAGR | «non gonfia» / «in parte fortuna» / «in gran parte fortuna»; l'attesa parte comunque dalle 7 quote |
| **Q4** senza le 3 migliori CAGR mediano a 3 anni < metà di com'è | «dipende da poche operazioni» |
| CENTRALE: P(perdita a 3 anni) ≥ 10%, P(calo > 40%) ≥ 10% | «da mettere in conto», altrimenti «bassa» |
| **Q5** calo dentro la giornata ≥ 3 punti più profondo | «differenza da comunicare», altrimenti «piccola» |
| **Q6** passa Holm e vantaggio corretto > 0 | «batte»; passa ma corretto ≤ 0: «batte solo prima della correzione»; non passa: «non dimostra di battere» |

**Attesa da comunicare (regola fissa), per BTC, ETH, BTC+ETH a 3 anni.** CAGR atteso = il più basso fra la mediana dello scenario CENTRALE e il
CAGR storico delle 7 quote; intervallo = 10°–90° percentile del CENTRALE; calo atteso = mediana, calo da sopportare = 10° percentile dei cali
del CENTRALE, più lo scarto dentro la giornata di Q5; accanto, sempre, le mediane senza le 3 migliori e DURO. Nessun altro numero di questo
studio può essere chiamato «rendimento atteso».

Aspettativa a priori di chi scrive: D1 e D3 incerti, D2 non dimostrato, D4/D5 non dimostrati, D6 non passa, D7 passa; attesa ben sotto il 40%
l'anno e calo oltre il −30%.

## 7. Falsi positivi e potenza (mercati sintetici, `sintetico.txt`)
Quota di mercati finti in cui la prova dà p ≤ 0,05 (`sintetico.txt`, 60–200 mercati per riga; la colonna «0,05/7» del file è di quando m era 7):

| Mercato finto | D1 W3.2 | DSR ≥ 0,95 | D2 | D3 | D4 | D5 | D6 | D7 |
|---|---|---|---|---|---|---|---|---|
| senza tendenze, flusso muto | 0,005 | 0,03 | 0,07 | 0,04 | 0,03 | 0,06 | 0,00 | 0,01 |
| tendenze moderate, flusso muto | 0,07 | 0,15 | 0,04 | 0,03 | 0,05 | 0,08 | 0,01 | 0,02 |
| tendenze forti, flusso muto | 0,27 | 0,53 | 0,07 | 0,05 | 0,07 | 0,07 | 0,10 | 0,18 |
| tendenze moderate, flusso molto informato | 0,05 | 0,22 | 0,32 | 0,08 | 0,48 | 0,18 | 0,03 | 0,02 |

**Conseguenza, scritta prima degli esiti:** le prove sono severe e quasi cieche. Anche se W3.2 avesse un vantaggio vero moderato, D1, D5, D6 e D7
non passerebbero quasi mai. Un «non passa» vuol dire «non dimostrabile con questi dati», mai «non funziona». Solo un «passa» sposta il giudizio.

## 8. Limiti dichiarati
- D1 copre 908 regole ricostruite, non tutte le prove: le 25.337 entrano solo nella tabella DSR. La tabella dipende molto dalla varianza scelta:
  si riporta intera, decide la riga indicata nel §6.
- Il CENTRALE corregge la scelta dentro la famiglia, non il fatto che la famiglia intera sia stata scelta su anni in cui BTC è salito e ha
  avuto pochi trend lunghi: è ancora ottimista. Tutti i ricampionamenti pescano dal 2021–26 (BTC18: 2018–26).
- 14 + 15 operazioni su BTC/ETH; uscite per distribuzione 4 + 5; **nessuno stop iniziale pieno dal 2021**: lo scarto sullo stop iniziale si può
  stimare solo sui livelli finti. Guasti di exchange, profondità del book e ordine dell'utente non sono misurabili qui.
- D6/D7 confrontano una regola scelta su questi dati con due regole non scelte: il vantaggio è un limite superiore.
- ETH: regole nate su BTC, ma ETH è stato tenuto perché unico a passare fra decine di asset: anche questa è una scelta sui dati.

## 9. Verifiche fatte
`verifica.txt` (W3.2 al centesimo, minuti coerenti), `conteggio.txt`, `conteggio_prove.txt` (0 fonti mancanti su 74), `test_es.py`: 24 test
(uguaglianza con radar.weekly, niente futuro per i 7 giorni e le fasce, flusso rimescolato con stessa distribuzione e nient'altro toccato,
formule, calo dentro la giornata, rifiuto della fase 2, pipeline). Prova generale a 94 alt su dati finti con estrazioni ridotte: 17 secondi, tutte le tabelle scritte.

## 10. Cambiamenti fra la bozza del 21/12/2026 e l'esecuzione (02/01/2027), decisi senza aver visto alcun esito
- Studio sospeso il 21/12 dall'utente e ripreso il 02/01/2027 su sua richiesta. Dati fermi al 24/11/2026 come nella bozza.
- Prove che decidono: 5 e non 7. Il codice era già a 5 dopo i mercati finti; qui si allinea il testo.
- Candele a 1 minuto riscaricate (332 archivi mensili con .CHECKSUM, `es_minuti.py`) perché la cache era andata persa: impronte nuove in
  `es_dati.py`, scarti dai frame giornalieri in `verifica.txt`.
- Già visti nel frattempo da chi scrive, perché pubblicati il 22/12 (`research/revisione_dic22`): W3.2 senza uscita per distribuzione (BTC dal
  2021 60.182 $ contro 102.310 $), i 7 giorni su BTC, alfa su BTC, correlazione BTC/ETH 0,37. Nessuno di questi decide qui.
