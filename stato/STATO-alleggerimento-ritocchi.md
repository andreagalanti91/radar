# STATO — Prima apertura più leggera + piccoli difetti (07/12/2026)
**Stato:** COMPLETATO

## Prompt originale
Proposta: "1) Alleggerire la prima apertura del sito (~5 s su 4G lento; margine peso ~250 byte). 2) Sistemare i piccoli difetti:
etichette che si toccano a 68–71k nel Grafico; 18 incoerenze minori dei testi Telegram (stato/telegram-preview/INCOERENZE.md)."
Utente: "Ok procedi".

## Misure di partenza (artifact del run 47785980763, Playwright, CPU x4)
index.html 796.568 byte; resto.json 527.905; grafico.json 83.492. 4G lento: pagina 5,3 s, Grafico dal tocco ~1 s; 3G: 18,8 s / 2,5 s.

## Piano
A (radar-ui): index.html più leggero (dati non necessari alla prima vista in file caricati dopo, codice di viste secondarie a parte),
   etichette Grafico senza sovrapposizioni; misura prima/dopo con lo stesso script; test peso con margine.
B (radar-dati): incoerenze Telegram residue solo testo/forma (nessun contenuto W3.2), test, galleria rigenerata.
Poi suite su copia pulita, commit, deploy, verifica sul sito 400/1280.

## Esiti
- B fatto: commit 6c8964f (testi Telegram, suite pulita 1262 OK).
- A fatto: index.html 796.568 -> 536.337 byte; 4G lento Oggi 5,1-5,4 -> 3,6 s; 3G 18,9 -> 12,7 s.
  Grafico con precaricamento a pagina ferma: tocco 3 s dopo il load 4G 0,95 -> 0,80-0,93 s, 3G 2,35 -> 1,65 s;
  tocco immediato 4G 0,97 -> 1,35 s, 3G 2,36 -> 4,0 s (load+tocco comunque piu' veloce). Etichette senza sovrapposizioni.

- Commit 0154d15 pubblicato (run 47855861607), verificato sul sito 400/1280: OK.
  Trovato: secret RADAR_SUPABASE_ANON contiene chiave service_role (non pubblicata dal codice) -> utente deve ruotarla e mettere la anon.
- Richiesta aggiuntiva utente: "loader anche degli oggetti" -> skeleton (skH, lzSkel/lzEnd). CLS Oggi 0,852 -> 0,008; Scanner 0,737 -> 0,008;
  load Oggi invariato. Corretta sovrapposizione 1 px etichette Grafico 4h a 400 px. Suite pulita 1278 OK.

- Commit b9e6cb7 pubblicato (run 47866184053), verificato sul sito 400/1280 chiaro/scuro: OK.
  Minori aperti: skeleton di Oggi restano nel DOM nascosti (display:none, aria-hidden); aria-busy sul Simulatore
  mentre solo i Dettagli aspettano movimenti.json; Wallet seguiti senza skeleton.

## Da fare per l'utente
Ruotare la chiave service_role di Supabase e mettere la chiave anon nel secret RADAR_SUPABASE_ANON.

## Prossima azione
Nessuna.
