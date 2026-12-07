# STATO — Prima apertura più leggera + piccoli difetti (07/12/2026)
**Stato:** IN CORSO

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

## Prossima azione
Attendere A e B.
