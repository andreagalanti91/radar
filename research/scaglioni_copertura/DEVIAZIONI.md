# Interpretazioni del PREREG e scelte non scritte · fissate prima di calcolare qualunque variante (02/01/2027)
Prima di questo file ho calcolato soltanto W3.2 com'è (riproduzione) e scaricato la DVOL. Nessuna variante era stata eseguita.
Il file non è committato (vincolo ricevuto: niente commit): l'ordine è provato solo dall'orario e dall'impronta SHA-256 in `risultati.txt`.

**Costi e prezzi**
1. Il PREREG scrive «0,1% per eseguito», ma W3.2 nel modello paga di più: spot 0,1% + 0,1% di scivolamento, perp 0,05% + 0,1%. Per riprodurla al
   centesimo e per prudenza uso i costi del modello ovunque: 0,20% a eseguito sullo spot, 0,15% sul perp (anche coperture, limiti e DCA).
2. «Prezzi di chiusura»: un ordine deciso in chiusura si esegue all'apertura seguente, come W3.2 (nei dati coincide con la chiusura).
   Limiti, prese di profitto e stop: sugli estremi; se il giorno apre oltre il livello si esegue all'apertura.
3. Nello stesso giorno: il limite d'ingresso si riempie prima dello stop (prudente); stop e presa di profitto → solo stop.
4. Livelli in % e in R/ATR: dal prezzo effettivo del primo ingresso; R = 2,5 ATR settimanali del segnale.
5. Funding Binance dal repository (`data/funding.csv`, completo dal 01/01/2020). Per il 2018–19 non esiste: vale 0, come nel modello W3.2.

**E · entrate**
6. «Parti uguali» = uguali in dollari: quota di W3.2 (calcolata al segnale) divisa in parti; niente ricalcolo del rischio a ogni parte.
7. E1/E2 all'apertura dei giorni 0+k. E3/E4 limite attivo 14 giorni, ingresso compreso; E4 entra a mercato all'apertura del giorno 14.
8. E5/E6: la soglia si misura in chiusura giornaliera, si entra all'apertura seguente. E6 non ha scadenza.
9. Se nello stesso momento cadono uscita e parte nuova, vale l'uscita.

**U · uscite**
10. Le parti sono frazioni della quantità iniziale. Gli ordini sono attivi dal giorno d'ingresso.
11. U5: la metà che resta segue solo lo stop mobile (ATR e miglior chiusura continuano ad aggiornarsi). Se W3.2 apre una nuova operazione, il resto si
    chiude a mercato in quel momento (con i costi) e la nuova entra intera: così i segnali restano gli stessi di W3.2.
12. U6: durante i giorni 0–4 lo stop resta attivo.

**B · copertura**
13. «Guadagno aperto ≥ 20%» = movimento del prezzo a favore dall'ingresso, in chiusura. La copertura parte all'apertura seguente e non si toglie se il
    guadagno torna sotto il 20%.
14. Opzioni «1 mese» = 30 giorni, «3 mesi» = 91 giorni; quantità = BTC in posizione; rinnovo alla scadenza con nuovo prezzo d'esercizio dal prezzo di quel
    momento. Rivendute al prezzo teorico meno 4% e commissione se la posizione chiude prima. Alla scadenza: valore intrinseco, commissione 0,03% solo se vale qualcosa.
15. Black-76 con futures = spot e tasso zero; DVOL dell'ultima chiusura nota; la volatilità aggiuntiva resta fissa per la vita dell'opzione. Conto
    valutato ogni giorno al prezzo teorico. Nessun tetto alla commissione (prudente).
16. Premio pagato con il contante del conto; se il long è pieno e il contante manca si vende un po' di spot (con i costi): mai debiti gratuiti.
17. B4: ordine a −5% dal prezzo d'ingresso sugli estremi, chiusura al ritorno sul prezzo d'ingresso, ripetibile. Se nello stesso giorno vengono toccati entrambi i
    livelli, il secondo evento conta solo se la chiusura lo rende certo. Se scatta lo stop dell'operazione chiude tutto allo stop.

**A · BTC già posseduti**
18. La copertura al 100% = tutti i BTC posseduti in quel momento. Il risultato di ogni copertura si regola in BTC alla chiusura (guadagno → si comprano BTC,
    perdita o premio → se ne vendono, costo 0,20%): mai debiti e mai contante accumulato. Possedere BTC all'inizio non costa.
    Controllo d'interpretazione, che non decide: A1–A3 con il risultato lasciato in contanti.
19. Una «operazione» di A = un periodo di short (A1–A3) o un ciclo di opzioni (A4–A6); in utile se la copertura da sola guadagna.

**Campioni e statistica**
20. E, U, B1, B4, A1–A3: frame lungo dal 01/01/2018; «dal 2021» = frame del tool dal 01/01/2021 senza posizione (come `revisione.py`). B2, B3, A4–A6: conto che parte
    alla chiusura del 24/03/2021 (W3.2 era ferma); per loro i due campioni coincidono. I rendimenti annui vengono dal conto lungo; 2021 è parziale per le opzioni.
21. Quota costante w ≤ 1 riequilibrata ogni giorno senza costi (come `es_stat.scala_dd`), ricalcolata in ogni ricampionamento.
22. Blocchi di 91 giorni fissi e circolari. p = (1 + numero di vantaggi ≤ 0)/(4.001), come nell'esame W3.2.
23. «2026 non peggiore di 2 punti»: sui rendimenti 2026 non ridotti. «Tolta la più favorevole»: nei giorni di quell'operazione i rendimenti della variante
    si sostituiscono con quelli del riferimento, poi si rifà il confronto a pari calo.
24. Operazioni del 2026 = quelle aperte almeno un giorno nel 2026; la posizione aperta al 01/01/2027 conta come chiusa a quel prezzo.

**P · DCA**
25. Acquisti ogni 7 giorni dal giorno d'avvio; contante non remunerato. W3.2 riparte ferma dal giorno d'avvio (non si entra in un'operazione già in corso). Il calo è sul
    conto intero, contante compreso. Solo avvii con l'orizzonte completo.
