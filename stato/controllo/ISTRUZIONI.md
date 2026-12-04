# Controllo complessivo · istruzioni comuni per i controllori (04/12/2026)

## Perché
Oggi il sito mostrava l'opzione sulla carta (put BTC 65.000, 0,53 BTC, spesa 1.481 $) a −1.478 $ mentre valeva circa +5.500 $:
`radar/opzioni.py` prendeva alla lettera il "denaro" di un contratto illiquido (segnaposto di 5 $). Corretto nel commit 6fb8252.
L'utente: "Se è un errore è gravissimo. Fai check complessivo di tutto. Non deve esserci errori."

## Regole
- SOLA LETTURA sul repo: non modificare codice, dati, test, template. Un altro agente sta modificando
  `radar/dashboard_template.html` e `radar/pages/profilo.html` (capitale impostabile): ignora le sue modifiche non committate
  (leggi il codice con `git show HEAD:<file>` se serve la versione stabile).
- Scrivi SOLO: il tuo rapporto `stato/controllo/C<n>.md` e i tuoi script/appunti in
  `/tmp/claude-0/-home-user-radar/b7a8e2e4-b649-54a9-beae-979c8acc3deb/scratchpad/controllo/C<n>/`.
- Nessun commit, nessun deploy, nessun messaggio Telegram, nessun segreto. Rete: solo API pubbliche in lettura, senza dati
  personali nelle richieste (mai l'email dell'utente). api.binance.com è bloccato da qui: per le candele usa
  `https://data-api.binance.vision/api/v3/klines`. OKX, Deribit, Hyperliquid, CoinGecko: API pubbliche.
- Non eseguire l'intera suite (la esegue la sessione principale); puoi eseguire singoli test.

## Cosa si controlla
1. **Ogni numero mostrato all'utente** nella tua area: confrontalo con un ricalcolo indipendente (codice tuo, dai dati grezzi)
   o con una fonte indipendente. Il sito pubblicato: https://andreagalanti91.github.io/radar/ (mostra un cancello di login, ma
   l'HTML contiene il rapporto in JSON; i file a richiesta sono `grafico/scanner/movimenti/news/file.json?v=<hash>` citati
   nell'HTML). Scaricali nella tua cartella e leggi i dati da lì; per vedere la pagina resa: servi la cartella con
   `python3 -m http.server <porta>` e apri `http://127.0.0.1:<porta>/?demo=1` con Playwright (`require('playwright')`,
   `chromium.launch()` senza opzioni). Lo stato del giro è in `data/state.json` del ramo `claude/vibrant-brahmagupta-fvv2gh`
   (`git fetch origin claude/vibrant-brahmagupta-fvv2gh` poi `git show FETCH_HEAD:<percorso>`).
2. **La stessa classe di errore**: punti in cui una sola quotazione (denaro, lettera, ultimo, un solo exchange) è presa alla
   lettera senza controllo di plausibilità; dati vecchi mostrati come attuali; valori mancanti sostituiti in silenzio con zero
   o con l'ultimo noto; strumento o unità sbagliati (BTC contro dollari, contratti contro monete, % contro frazione, UTC contro
   ora locale); arrotondamenti che cambiano il segno; date sfasate di un giorno; divisioni per capitale sbagliato.
3. **Coerenza fra le pagine**: lo stesso dato mostrato in due punti deve coincidere.
4. **Cosa succede quando una fonte manca**: il sito lo dichiara o mostra un numero sbagliato?

## Formato del rapporto `stato/controllo/C<n>.md` (in italiano, sobrio, massimo 120 righe)
- Verdetto in una riga e conteggio dei difetti per gravità.
- Tabella dei controlli fatti: voce → mostrato → ricalcolato → esito (ok / difetto / non verificabile, con il motivo).
- Elenco dei difetti, dal più grave: gravità (**grave** = numero o decisione sbagliati mostrati all'utente; **medio** = fuorviante
  o sbagliato solo in casi particolari; **lieve** = testo, arrotondamento, etichetta), prova (mostrato contro corretto),
  file:riga, causa, correzione proposta, test che lo riprodurrebbe.
- Rischi latenti (non sbagliati oggi, ma che possono sbagliare domani) con la condizione che li fa scattare.
- Cosa NON hai potuto controllare e perché.
Non gonfiare: un difetto non riprodotto è un "sospetto", scrivilo così. Se una cosa è corretta, dillo in una riga.
