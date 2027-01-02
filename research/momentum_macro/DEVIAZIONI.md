# Interpretazioni e deviazioni dal PREREG · scritte PRIMA di vedere qualsiasi esito (02/01/2027)
Visti finora solo i dati grezzi (date, unità, buchi). Nessun commit da parte dell'agente: l'ordine è provato solo da `impronta_regole.txt` (ora e SHA-256), non da git.

## Dati
1. **Oro**: nel repo parte dal 30/08/2000, non dal 1986. Prima uso la media mensile della Banca Mondiale (Pink Sheet; nei 305 mesi comuni dista in media 0,1% dai future). Finché la data di partenza è prima del 31/08/2000
   tutte e due le estremità sono medie mensili, e la partenza è la media del mese DOPO il punteggio. Ripetizione descrittiva dal 2000 con i soli future.
2. **S&P 500**: indice con dividendi dal 04/01/1988 (prima solo prezzo); dopo il 20/11/2026 prosegue con la serie di prezzo FRED. Oro dopo il 20/11/2026: variazioni di PAXG (Kraken, data/macro.csv).
3. **BTC**: frame di `revisione_dic22/revisione.py` ricostruito a oggi e congelato in `dati/`; prima del 2014 (solo per la media a 10 mesi) Bitstamp.
4. **CPI**: valori di oggi = valori dell'epoca; da ALFRED si prende quale mese era davvero uscito (chiusure del governo 1995–96, 2013, 2025). Dove l'archivio non arriva: mese m noto a fine mese m+1.
5. **Dollaro** (DTWEXBGS): giornaliero ma pubblicato una volta la settimana → +8 giorni, come nel previsionale2. Liquidità dal 2003, dollaro dal 2006: prima il punteggio usa le 7 voci rimaste.
6. RRPONTSYD in miliardi (× 1000), giorni senza dato = ultimo valore, prima del primo = 0, come in `radar/context.py`. ICNSA è rivista di poco la settimana dopo: uso i valori attuali, +8 giorni.
7. Richieste a FRED senza lo User-Agent indicato (contiene il nome GitHub dell'utente): curl com'è, come in `p2_fetch.py`. Un'intestazione generica scelta da me era stata rifiutata.

## Punteggio
8. CPI annuo arrotondato a 1 decimale (come pubblicato); uguale = 0. Disoccupazione «non più alta» = +1 anche se uguale. Le altre voci: 0 solo se identiche.
9. Mese mancante (10/2025): la media a 3 mesi chiede almeno 2 valori; se manca un mese necessario al confronto la voce è assente quel mese, non si inventa. Voce assente anche se l'ultimo dato ha più di 3 mesi
   (mensili) o 45 giorni (giornaliere e settimanali).

## Prove M1–M11
10. Partenza = primo prezzo di chiusura DOPO la fine del mese (il punteggio usa dati usciti anche l'ultimo giorno); arrivo = primo prezzo dopo la fine del mese t+h. Rendimento logaritmico meno quello della liquidità (DFF composto).
11. Una coda: pendenza positiva («migliora → sale») per tutti e tre i mercati. Spostamenti: tutti quelli da 12 a N−12 mesi; p = (1 + quanti ≥ osservato) / (1 + spostamenti).
12. **Limite noto prima di calcolare:** BTC ha circa 150 mesi, quindi circa 125 spostamenti: p minimo ≈ 0,008, che × 14 fa ≈ 0,11. M7–M9 e M11 da soli NON possono superare Holm (servirebbero almeno 8 altre prove già passate).
    Si eseguono lo stesso: un esito negativo su BTC vuol dire «non dimostrabile», non «dimostrato falso».
13. M10–M11: rendimento = a + b·punteggio + c·(chiusura di fine mese sopra la media delle ultime 10); si sposta solo il punteggio.

## Prove M12–M14
14. Conta l'ultimo punteggio di fine mese noto la domenica della decisione; si applica solo all'ingresso, la posizione aperta non si tocca. Ingresso saltato: la domenica dopo si rivaluta. Punteggio 0 = non contrario. M14: oltre 0,5 in senso stretto.
15. Stesso calo: si scala W3.2 al calo della variante (`es_stat.confronto_pari_dd`, blocchi medi di 91 giorni). Metà del campione: date divise a metà.
16. Costi: W3.2 con i suoi. Strategia descrittiva mensile: 0,15% per cambio su BTC, 0,05% su S&P 500 e oro; fuori mercato rende DFF su S&P 500 e oro, zero su BTC (come W3.2).

## Conteggi
17. **Ciclo** = il punteggio passa da ≤ −0,33 a ≥ +0,33 e ritorno (mezzo ciclo = una sola traversata). **Episodio in una fascia** = mesi consecutivi in quella fascia. **Finestre indipendenti** = mesi presi in ordine, distanti almeno h.

## Aggiunta dopo lo scarico, sempre prima degli esiti
18. L'archivio ALFRED copre tutti i 493 fine mese per M2SL, INDPRO, UNRATE e anche CPIAUCNS: nessun ripiego su valori attuali, quindi non serve ripetere la prova senza quelle voci. Per il CPI uso direttamente i valori dell'epoca.
19. La strategia descrittiva sull'oro parte dal 2000: prima ci sono solo medie mensili, non prezzi a cui si può comprare.

## Correzione fatta DOPO aver visto gli esiti
20. Alla prima esecuzione M14 risultava «passata» (p 0,0035, Holm 0,049) pur essendo identica a W3.2, giorno per giorno. Causa: la ricerca della quota in `es_stat.scala_dd` si ferma a 14 passi e lascia W3.2 a 0,9999 invece di 1,
    cioè un vantaggio finto sempre positivo. Ora 45 passi e i pareggi contano come pareggi (test `test_conti_identici_non_passano`). M12 e M13 si ricalcolano con la stessa misura; prima: M12 p 0,1847, M13 p 0,5541.
    La correzione può solo togliere esiti favorevoli. Nessun'altra regola è stata toccata dopo gli esiti.
