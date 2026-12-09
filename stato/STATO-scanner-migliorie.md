# STATO — Migliorie scanner

**Stato:** IN CORSO (deploy)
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
Agente radar-ui al lavoro su radar/scanner.py (+ nuovo modulo registro) e sezione Scanner in dashboard_template.html; poi
suite pulita, commit, deploy, verifica 400/1280.
