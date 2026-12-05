# Decisioni chieste all'utente · 05/12/2026

**Risposta dell'utente (05/12, 09:30 UTC): «Tutto consigliato».** Valgono le scelte in grassetto: A1 B, A2 sì, A3 in sequenza,
A4 3 frasi; B1 no, B2 sì, B3 sì, B4 no per ora; C1 sì, C2 sì, C3 riscritto, C4 togliere; D tutti; E1 sì, E2 sì, E3 tenere;
F confermo; G confermo; H azioni dell'utente. W3.2 non cambia in nessun caso.

## Esecuzione
| Gruppo | Chi | Quando | Stato |
|---|---|---|---|
| D (testi weekly.py) poi C (bot) | radar-dati | 05/12 | pubblicato e verificato |
| E2 indicatore funding e flussi | radar-ui | 05/12 | pubblicato e verificato |
| E1 sezioni spente fuori dalla pagina | radar-ui | 05/12 | pubblicato e verificato |
| B3 indicatore «guadagno protetto» | radar-ui | 05/12 | pubblicato e verificato |
| A Wallet seguiti in produzione (variante B) | radar-wallet / radar-ui | 05/12 | pubblicato e verificato |
| B2 registro sulla carta delle tre uscite | radar-dati | 05/12 | pubblicato (dati nel report, senza card) |

## A · Wallet seguiti (anteprime in stato/ux-varianti/seguiti/img/)
- A1 Variante: A scheda unica a blocchi / **B tre viste Ora · Operazioni · Metodo** (consigliata)
- A2 Voce di menu propria «Wallet seguiti»: **sì** (consigliato) / no, dentro Wallet
- A3 Movimenti delle operazioni: **in sequenza** (consigliato) / su scala del tempo
- A4 Frasi del metodo a vista: **3, le altre nel popup** (consigliato) / tutte e 7

## B · Studio sulle uscite (research/uscite/README.md)
- B1 Stop personale a −20% dall'ingresso mostrato in Posizioni come tuo limite: sì / **no** (consigliato dai dati)
- B2 Registro sulla carta di F3-M50, F4-FLOW, «metà dopo 30 giorni oltre +15%»: **sì** (consigliato) / no
- B3 Indicatore informativo «guadagno protetto» in Oggi e Posizioni: **sì** (consigliato) / no
- B4 Nuovo ciclo di ricerca su campione mai usato («metà nella fase matura»): sì / **no per ora** (consigliato)

## C · Bot Telegram (stato/BOT-STATI.md)
- C1 Lista dei 19 messaggi e allarme unico a due livelli (soglie + limiti): **sì** (consigliato) / no
- C2 VIX senza «Buy/Sell» e «segnale»: **sì** (consigliato) / no
- C3 Resoconto del lunedì: **riscritto nel formato W3.2** (consigliato) / tolto
- C4 xinbox (post inoltrati del trader seguito): tenere / **togliere** se non lo usi

## D · Ritocchi di solo testo in radar/weekly.py (regole e numeri identici, provato da test)
- D1 Messaggio di salute: «prezzi fino al … · metriche fino al …» come nel riepilogo
- D2 Uscita a 0,00%: «chiuso in pari» invece di «chiuso in perdita: +0,00%»
- D3 Giorno d'ingresso: un solo messaggio invece di due con lo stesso livello
- D4 Riepilogo con ETH non calcolato: riga ETH esplicita
- D5 Un dollaro di scarto fra riepilogo ed eventi: stesso arrotondamento
- Risposta: **D tutti** (consigliato) / nessuno / elenco

## E · Pagina
- E1 Togliere le sezioni spente (Book, Liquidazioni, Hyperliquid, circa 225 KB): **sì** (consigliato) / no
- E2 Anteprima di un indicatore di contesto su funding e flussi orari: **sì** (consigliato) / no
- E3 Barra delle uscite in Oggi (etichetta vicina al prezzo sopra la barra, già pubblicata): **tenere** (consigliato) / anteprima di alternative

## F · Soglie del Wallet (confermi o indichi valori diversi)
- quotazione pubblica oltre 1 ora: scartata; due fonti discordi oltre il 5%: «da verificare»
- prezzo lontano dal medio: fonte unica sotto 1/3 o sopra 3 volte; fonte confermata sotto 1/10 o sopra 10 volte
- «2,805» e «12.345» chiedono quale lettura intendi; prezzo a mano sempre nel totale con nota
- anno fiscale calcolato in ora italiana
- Risposta: **F confermo** (consigliato) / valori diversi

## G · Lasciati com'è per scelta (confermi?)
- giro fallito e salvataggio fallito insieme: alcuni avvisi possono ripetersi una volta (come oggi)
- salvataggio anticipato dello stato solo dopo gli avvisi di W3.2
- due giri completi nella stessa ora possibili (C5 L6)
- Scanner: righe aggiornate solo alla chiusura settimanale (un'uscita a metà settimana compare la domenica)
- Risposta: **G confermo** (consigliato) / indica quale correggere

## H · Azioni tue
- H1 Rigenerare la chiave Coinalyze e salvarla solo nei segreti di GitHub (`COINALYZE_API_KEY`)
- H2 Conferma con un commercialista del calcolo fiscale del Wallet (non è consulenza fiscale)

## Priorità per chiudere in questa sessione (05/12, richiesta dell'utente)
- Priorità 1: verifica del sito; D; E1; C2 e C4; suite, pubblicazione, verifica, rapporto finale.
- Priorità 2 (solo se c'è tempo): B3, E2 variante A, C1, C3.
- Rimandati alla prossima release: A (Wallet seguiti in produzione), B2 (registro sulla carta delle tre uscite).

**Chiusura 05/12 ~17:50 UTC.** Tutti i gruppi eseguiti. Decisioni aggiunte dall'utente: «stesso numero» in Oggi e Posizioni
(pubblicato); H1 chiave Coinalyze e H2 commercialista «lasciamo così»; resoconto del lunedì: testo nuovo da incollare
dall'utente (stato/RESOCONTO-LUNEDI-NUOVO-PROMPT.md); backup: l'utente legge BACKUP.md.
