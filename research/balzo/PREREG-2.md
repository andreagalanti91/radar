# Sentinella · taratura dell'allarme, fissata prima dei risultati (22/12/2026, 22:34 UTC)
L'utente chiede: «monitorare l'order book per vedere quando il prezzo sale in maniera così repentina e, tramite un alert, segnalarmi un volume insolito a ribasso o in eccesso». Quindi: un allarme veloce, nei due versi, su BTC, ETH, SOL, ZEC. **L'allarme informa: non è un segnale d'ingresso** (quello lo decide PREREG.md, B).

## Misure a ogni minuto chiuso (perp Binance nello storico; dal vivo Binance spot + OKX perp)
Finestra di 3 minuti. V = volume diviso la mediana dei 7 giorni prima (stessa finestra). Z = rendimento / (σ a 1 minuto di 7 giorni × √3). Q = quota di acquisti a mercato.
- **Volume insolito con direzione:** V ≥ v, |Z| ≥ z, Q ≥ 55% (su) o ≤ 45% (giù).
- **Volume insolito fermo:** V ≥ v ma |Z| < 2: qualcuno assorbe. Solo descritto.
Episodio: gli allarmi dello stesso verso entro 4 ore contano una volta.

## Taratura: solo sulla frequenza, solo sullo sviluppo (2021 → 06/2024)
z = 5 fisso. Per moneta si sceglie il v più basso (griglia 3, 5, 8, 12, 20, 30) che dà in media **al massimo 8 episodi al mese** per verso (livello giallo) e quello che ne dà **al massimo 2** (livello rosso). Se nemmeno 30 basta, si alza z a 7, 10, 14. Non si guarda il rendimento.

## Misure sulla prova (07/2024 → 21/12/2026) e sul 22/12/2026
1. **Copertura:** «balzo» = movimento ≥ 1,5 volte la σ giornaliera di 30 giorni in 4 ore, verso l'alto o il basso. Quota dei balzi preceduti o accompagnati da un allarme prima che metà del movimento fosse fatta.
2. **Precisione:** quota degli allarmi dopo cui, entro 4 ore, il prezzo fa un altro 0,5 σ giornaliera nel verso prima di tornare indietro di 0,5 σ. Confronto con minuti a caso (stessa moneta).
3. **Ritardo** dal minimo (o massimo) dell'ora prima, in minuti e in quota di movimento già fatto.
4. **Book** (BTC, ETH, SOL, ZEC dal 2023): alla partenza, profondità ±1% contro la mediana di 7 giorni e squilibrio; gli allarmi con il lato davanti sottile (sotto la mediana) proseguono di più? Una sola ipotesi per verso, Holm su 2, ricampionamento per settimane.
5. **Open interest** in calo o in salita all'allarme: chi prosegue di più? Come sopra, Holm su 2.
Utile se la precisione supera il caso di ≥ 5 punti con p < 0,05 e la copertura è ≥ 50%. In ogni caso i numeri veri vanno scritti nel messaggio.

## Aggiunta (22/12, 22:36 UTC, prima di ogni risultato): la fonte dal vivo è diversa
Dal vivo il volume viene dal perp **OKX** e gli acquisti a mercato dallo **spot Binance** (il perp Binance non è accessibile da qui). Quindi le soglie finali si ricontrollano sulla fonte vera: un anno di minuti OKX (22/12/2025 → 21/12/2026), 4 monete. Regola: se con le soglie tarate la frequenza sulla fonte dal vivo supera i tetti (8 e 2 al mese per verso), si alza v al primo gradino che li rispetta, guardando **solo la frequenza sui primi 6 mesi**; gli ultimi 6 mesi misurano copertura e precisione. Il 22/12 resta fuori: serve solo da prova finale.

# Ciclo 2 (22/12, 22:42 UTC) · scritto dopo il ciclo 1, prima dei risultati del ciclo 2
**Cosa si è visto nel ciclo 1** (`sentinella_risultati.txt`): copertura 13–34% dei balzi (chiesto 50%): non basta. E un errore di disegno mio: la precisione era confrontata con minuti a caso, ma dopo un allarme la volatilità è più alta, quindi «prosegue» sale comunque. Il confronto giusto è **prosegue contro torna indietro** (stesse ±0,5 σ): 50% = nessuna indicazione di verso.
**Ricerca, solo sullo sviluppo (2021 → 06/2024), 4 monete e 2 versi insieme, una sola scelta per tutte:** finestra w ∈ {3, 5, 15, 30, 60} minuti o due finestre insieme (tetto diviso a metà); volume V_w ≥ v ∈ {0 = solo prezzo, 2, 3, 5, 8, 12}; quota a mercato ≥ q ∈ {0 = libera, 52%, 55%}. Il movimento minimo z (in σ giornaliere × √(w/1440)) si ricava per moneta e verso dalla frequenza: 8 episodi al mese (giallo), 2 (rosso). Vince la combinazione con la **copertura media più alta a parità di allarmi**.
**Prova (07/2024 →):** copertura, movimento già fatto, prosegue/torna indietro, episodi al mese. Si riportano anche «solo prezzo» e la versione del ciclo 1, per dire se volume e acquisti a mercato servono davvero. Promossa se la copertura in prova supera quella del ciclo 1 su almeno 6 delle 8 coppie moneta/verso.

# Ciclo 3 (22/12, 22:46 UTC) · dopo i cicli 1–2 e il blocco C, prima dei risultati del ciclo 3
**Visto finora:** a parità di allarmi il solo prezzo su 30 minuti copre il 49% dei balzi in prova; chiedere anche volume non migliora la copertura, ma quasi non la peggiora (sviluppo: 51,8% → 51,0% con volume ≥ 2 volte; per il rosso 22,2% → 21,7% con volume ≥ 5 volte su 3 minuti).
**Versione candidata** (scelta sui numeri dello sviluppo, perché l'utente chiede volumi insoliti): **giallo** = finestra 30 minuti, volume ≥ 2 volte; **rosso** = finestra 3 minuti, volume ≥ 5 volte; z per moneta e verso come nel ciclo 2. Prova: copertura dei due insieme. Tabella del compromesso: tetti 1, 2, 4, 8, 16 al mese.
**3a · chi prosegue?** Allarmi gialli delle 4 monete dal 2023. Ingressi: V, movimento, quota perp e spot, Δ open interest 15 minuti e 1 ora, funding, book davanti e dietro contro la norma, squilibrio, allarme di un'altra moneta nelle 2 ore prima, movimento di BTC in 4 ore, distanza da massimo e minimo di 24 ore. Logistica addestrata fino al 30/06/2024, provata dopo. Esito: prosegue contro torna indietro. **Serve** se AUC ≥ 0,55 con p < 0,05 (ricampionamento per settimane) e, seguendo solo il terzo più alto con stop e obiettivo a 0,5 σ, il netto è > 0 dopo i costi. Speculare: andare contro nel terzo più basso.
**3b · volume insolito a prezzo fermo** (V a 15 minuti ≥ 8 volte, movimento < 0,5 σ × √(15/1440) × 2): nelle 4 ore dopo arriva un balzo (1,5 σ) più spesso che in minuti con la **stessa volatilità recente** (abbinati per decile di volatilità delle ultime 24 ore e moneta)? E il verso si intuisce dalla quota a mercato?

# Ciclo 6 (22/12, 22:59 UTC) · punteggio unico movimento × volume
**Perché:** il motore con le soglie del ciclo 3, rivissuto sul 22/12, **non avvisa su BTC** (movimento a 30 minuti 4,9 contro soglia 5,2; σ di 30 giorni al 4,4%), con volume 20 volte il normale. Da qui il 22/12 non è più una prova indipendente: è il caso che ha suggerito il ciclo.
**Punteggio** S = |movimento| × V^p, sulla finestra w. Griglia: w ∈ {3, 5, 15, 30}, p ∈ {0; 0,25; 0,5; 1}, volatilità di riferimento ∈ {30 giorni, 7 giorni} (32 combinazioni), con movimento minimo 1,5 e V ≥ 2. Soglia di S per moneta e verso dalla frequenza (8 al mese; rosso 2). Una sola scelta per tutte, sullo sviluppo, per copertura media. Con il volume dentro il punteggio conta anche **quanto resta del movimento** all'allarme: a parità di copertura entro 1 punto vince il ritardo minore.
**Prova:** 07/2024 → 21/12/2026, stesse misure. Sostituisce la versione del ciclo 3 se la copertura in prova non è più bassa di oltre 2 punti e il 22/12 viene visto su BTC e ZEC entro 10 minuti dalla partenza. Se nessuna combinazione ci riesce, lo si scrive e si aggiunge ciò che manca come avviso a parte, con la sua frequenza.

**Esito del ciclo 6:** nessuna combinazione migliora la copertura; quella che la regola indicava (3 minuti, solo prezzo) in prova scende al 43,7% e **non passa**. Si adotta 5 minuti con p = 0,5 (sviluppo 48,4%, prova 48,2%, ciclo 3 giallo 49,5%), scelta **a mano e sapendo del 22/12**: contiene il volume chiesto dall'utente, vede ZEC alle 19:54 e BTC alle 20:29, lascia in media il 60% del movimento. Un solo punteggio, due soglie.

# Ciclo 7 (22/12, 23:03 UTC) · l'order book da solo
Book a ±1% e ±5% ogni 5 minuti, BTC ETH SOL ZEC, dal 2023 (sviluppo fino al 30/06/2024, prova dopo). «Norma» = mediana di 7 giorni.
**7a · eventi del book** (uno ogni 4 ore): svuotato = profondità ±1% ≤ 50% della norma; svuotato da un lato (solo vendite o solo acquisti ≤ 50%, l'altro ≥ 80%); muro = un lato ≥ 200%, l'altro ≤ 120%; squilibrio estremo = |squilibrio a ±1%| nell'1% più alto dello sviluppo. Misura: balzo (1,5 σ) entro 4 ore contro minuti di pari volatilità, e **verso**: media del rendimento a 4 ore nel verso atteso (lato sottile = il prezzo ci va; muro = il prezzo se ne allontana; squilibrio = verso il lato più debole). 5 ipotesi sul verso, Holm su 5, p per settimane, in prova.
**7b · volume insolito a prezzo fermo: da che parte?** Eventi del ciclo 3b dal 2023. Una alla volta, verso = segno di: acquisti a mercato perp, acquisti spot, squilibrio del book ±1%, Δ open interest × rendimento 1 ora, funding (contrario). Quota giusta sul segno del rendimento a 4 ore e rendimento medio nel verso; Holm su 5 in prova.
**Un segnale del book entra nel motore** se in prova alza la probabilità di balzo ≥ 2 volte a pari volatilità, con ≤ 8 avvisi al mese per moneta; il verso si scrive nel messaggio solo se passa Holm.

**Controllo aggiunto dopo il ciclo 7 (23:03 UTC, dichiarato: non era previsto).** «Pari volatilità» usava le ultime 24 ore. Si ripete abbinando la volatilità dell'**ultima ora** (e quella delle 24 ore), per il book svuotato e per il volume insolito a prezzo fermo; poi i due insieme. Un preavviso resta nel motore solo se in prova vale ancora ≥ 2 volte.

**Esito del ciclo 7:** nessuna misura del book indica il verso (Holm 0,37–0,43; 0,79–1). I due preavvisi, a pari volatilità dell'ultima ora, valgono 1,2 volte (volume fermo) e 1,6 (book svuotato): sotto 2, non si mandano.

# Ciclo 8 (22/12, 23:06 UTC) · allarme contro una posizione W3.2 aperta: conviene uscire?
Operazioni BTC di W3.2 dal 2021 (`research/w32_ufficiale/tab_operazioni_2021.csv`, più lo short aperto dal 16/11/2026, tenuto a parte). Allarmi del motore (soglie storiche del ciclo 6) nel verso contrario alla posizione. Si misura il rendimento **della posizione** dall'allarme a 24 ore, 72 ore e all'uscita vera, contro minuti a caso della stessa operazione. Uscire conviene solo se la media fino all'uscita è < 0 con p < 0,05 (ricampionando le operazioni) in entrambe le metà del periodo. È un controllo su W3.2, non una modifica.

# Verifica del motore (23/12, 00:36 UTC) · leggere ogni 20 secondi cambia la frequenza?
Lo studio valuta a minuto chiuso, il motore ogni 20 secondi con l'ultima candela in corso. Dati a 1 secondo dello spot Binance (BTC e ZEC, 09–11/2026), stesse formule e soglie; si contano gli episodi nei due modi. Se quelli ogni 20 secondi superano di oltre il 15% quelli a minuto chiuso, le soglie si alzano dello stesso fattore necessario a pareggiare.

**Esito (00:35 UTC):** 79 episodi ogni 20 secondi contro 74 a minuto chiuso (+7%), strappi 16 contro 14: soglie invariate (`ogni20.txt`).

# Ciclo 9 (23/12, 02:30 UTC) · convalida dell'allarme su monete mai usate per tararlo
La versione finale (finestra 5 minuti, radice del volume, σ a 30 giorni) è stata scelta su BTC, ETH, SOL e ZEC sapendo del 22/12. La riprovo identica su 28 monete che non hanno mai toccato l'allarme: le 20 di ciclo 4 e le 8 rimaste delle 12. Soglia di ogni moneta e verso tarata sullo sviluppo (fino al 2023, 8 avvisi al mese il giallo, 2 il rosso), misura dal 2024.
**Confermata** se nella media delle 28 (giallo): copertura ≥ 40%, non più di 10 avvisi al mese, avvisi dentro un vero balzo ≥ 20%. Confronto: stessi avvisi spostati a caso nel tempo (20 spostamenti). Prosegue contro torna indietro: solo riportato, con intervallo ricampionando i mesi; un vantaggio qui sarebbe un'ipotesi, non una strategia. Nessuna modifica alle soglie, qualunque sia l'esito.

**Esito ciclo 9 (02:31 UTC): confermata.** Copertura 43,3% (avvisi a caso 3,0%), 7,4 avvisi al mese, 24,9% dentro un vero balzo; peggiore moneta 28%. Prosegue 42%, torna indietro 37%.

# Ciclo 10 (23/12, 02:33 UTC) · comprare lo strappo in salita e tenere 4 ore
Ipotesi nata dal ciclo 9 (28 monete dal 2024: +0,154 σ in 4 ore dopo il rosso in salita, uno di quattro confronti guardati). Quei dati non valgono come prova. Regola: compra alla chiusura del minuto dopo l'avviso rosso in salita, esci dopo 240 minuti, nessuno stop; costi 0,15% andata e ritorno, funding escluso (sfavorevole ai long: se passa, si aggiunge). Prove: **A** le 28 monete fino al 2023 (l'esito non è mai stato guardato lì; la soglia è tarata sul numero di avvisi, non sul guadagno); **B** BTC, ETH, SOL, ZEC su tutto il periodo.
**Passa** solo se il netto medio è > 0 con p < 0,05 (ricampionando i mesi) sia in A sia in B, e resta > 0 a costi doppi. Altrimenti chiusa: nessuna variante di durata, stop o soglia.

**Esito ciclo 10 (02:32 UTC): passa.** A netto +0,83% (2.353 operazioni, p < 0,001), B +0,81% (571, p < 0,001), a costi doppi +0,68% e +0,66%. Su BTC da solo no (+0,17%, p 0,21). Correzione di date nei cicli 9 e 10: il taglio sviluppo/prova è il **1° luglio 2024**, non la fine del 2023.

# Ciclo 11 (23/12, 02:40 UTC) · prova di resistenza dello strappo in salita
B1 («rincorri il balzo», stop stretto pari alla spinta, 24 ore) era bocciata: prima di credere a questa cerco errori e fragilità. Regola identica al ciclo 10. Costi dello studio (0,16% o 0,24% andata e ritorno) e funding vero. **Resiste** solo se tutte:
1. **C**, spot 2018–2020 di 8 monete, mai usato per questa idea: netto > 0, p < 0,05 (soglia tarata lì sul solo numero di avvisi, 2 al mese; funding assente);
2. A e B netto > 0 e p < 0,05 coi costi pieni; 3. con 5 minuti di ritardo netto > 0 in A, B e C; 4. senza l'1% di operazioni migliori netto > 0 in A e B;
5. meglio di acquisti a caso sulla stessa moneta entro ±30 giorni (200 estrazioni), p < 0,05 in A e B; 6. netto > 0 in almeno 5 anni su 6 (2021–2026, tutte le monete);
7. forma operabile coi limiti dell'utente (stop 1 σ giornaliera, massimo 10%; obiettivo 15%; 4 ore; rischio 1%, 3 posizioni al massimo) su BTC, ETH, SOL, ZEC: R medio > 0 con p < 0,05 e calo ≤ 10%.
Se cade solo la 7 è un'informazione da mettere nell'avviso, non una strategia. Se passa tutto è **candidata da seguire sulla carta**, non attiva: l'idea nasce comunque da dati già molto guardati.

**Esito ciclo 11 (02:34 UTC): non resiste, cadono 1 e 7.** 1: C +0,31%, p 0,060 (serviva 0,05). 2, 3, 4, 5 passano: A +0,75%, B +0,80% (p < 0,001), col ritardo +0,75% e +0,79%, senza l'1% migliore +0,39% e +0,55%, acquisti a caso −0,14% e −0,12%. 6 passa (5 anni su 6; il 2022 è a −0,05%). 7 no: con stop e limiti dell'utente R +0,071, p 0,096, calo −8,9%, +0,8% l'anno su BTC, ETH, SOL, ZEC; su 32 monete −1,4% l'anno e calo −16,7%. BTC da solo: +0,16%, p 0,23. Correzione dichiarata: il primo lancio si è fermato sui dati 2018–2020 per la data del taglio, che lì non esiste; nessun risultato era uscito. Nessuna variante: la sentinella registra già il rendimento a 4 ore di ogni avviso, sono quelli i dati nuovi che possono riaprire l'idea.

# Ciclo 12 (23/12, 04:33 UTC) · l'order book ogni 10 secondi, raccolto dal vivo stanotte
Il ciclo 7 usava il book ogni 5 minuti: qui guardo se una lettura più fitta indica il verso a brevissimo. Dati: book OKX perp di BTC e ZEC ogni 10 s, dal 22/12 22:27 UTC (tratti mancanti esclusi). Squilibrio = (acquisti − vendite)/(somma) entro ±0,25% e ±1%, meno la mediana dell'ora precedente. Misura: correlazione di rango col rendimento a 1 e 5 minuti; 2 monete × 2 fasce × 2 orizzonti = 8 prove, p per spostamento circolare della serie (almeno 30 minuti, 2.000 spostamenti), Holm su 8.
**Utile** solo se p Holm < 0,05 e il rendimento medio nel verso, nel 10% di letture più squilibrate, supera il costo di 0,10%. Una notte sola: anche se passa è un indizio da raccogliere per settimane, il motore non cambia. In più, solo descrittivo: quanto si sono avvicinati alla soglia BTC e ZEC durante la discesa della notte.

**Esito ciclo 12 (04:33 UTC): non utile.** 1.783 letture (22/12 22:27–23:24 e 23/12 00:31–04:30 UTC). Correlazioni fra −0,02 e +0,07, p Holm 1 in tutte e 8 le prove; rendimento nel verso al massimo +0,017%, sotto il costo di 0,10%. Conferma il ciclo 7 a cadenza più fitta, con i limiti di una notte sola. Discesa della notte (BTC da 49.204 a un minimo di 46.722, ZEC da 835 a 715): graduale, il punteggio non ha superato il 35% (BTC) e il 62% (ZEC) della soglia. Il silenzio è giusto per un allarme sui movimenti improvvisi: **le discese lente non le segnala**.

# Difetto trovato e corretto (23/12, 04:40 UTC) · moneta cieca dopo un avvio con la rete ferma
Se all'avvio la settimana di candele non si scaricava per 3 tentativi, la moneta non poteva dare avvisi fino al riavvio (fino a 5 ore) e il registro non lo diceva. Ora ogni richiesta si ripete, la storia mancante si riprova ogni minuto, il registro scrive «SENZA STORIA» e le candele salvate restano. 3 test nuovi.

**Ciclo 12, notte completa (06:07 UTC, stesso programma, 2.364 letture):** esito identico, p Holm 1 in tutte e 8 le prove, correlazioni fra −0,02 e +0,06, rendimento nel verso al massimo +0,047%. Massimo del punteggio invariato (35% BTC, 62% ZEC).
