# STATO — Migliorie scanner

**Stato:** IN CORSO (avviso Telegram)
**Avvio:** 09/12/2026

## Prompt originale
"Lo scanner funziona, analizza e migliora. Sto vedendo i risultati sulle operazioni. Dammi idee di miglioramento e funzionalità"
→ analisi (38 posizioni aperte, 36 in guadagno, media +31,5% non realizzato al 06/12; caveat: solo aperte, beta di mercato,
concentrazione 41 short) e 7 idee. Poi: "Procedi in autonomia".

## Decisioni
- Si fanno le idee 1 (registro di ogni operazione dello scanner sulla carta, con uscite), 2 (rendimento relativo a BTC per riga),
  3 (esposizione complessiva + stress ±10% mercato), 5 (profitto protetto dallo stop).
- Non si fa la 7 (riepilogo Telegram): avviso nuovo, serve un sì esplicito dell'utente.
- 4 (funding pagato dagli short) e 6 (filtri pagina) dopo, se il tempo lo consente; verifiche di ricerca solo su richiesta.
- W3.2 e le regole dello scanner non cambiano: solo dati informativi.

## Prossima azione
Idee 1,2,3,5 pubblicate e verificate (commit 4cc1204, deploy bb52b4f, run 48371821184, sito = artifact, 400/1280 OK).
Idea 7 richiesta esplicitamente dall'utente il 09/12: avviso Telegram settimanale dello scanner in lavorazione (agente radar-dati);
poi mostrare all'utente il testo d'esempio, suite pulita, commit, deploy, verifica. In attesa: avviso alla chiusura delle previsioni G1/C2/R3 (chiesto all'utente).
