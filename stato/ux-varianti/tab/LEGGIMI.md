# Tab: 5 proposte (03/12/2026, anteprima, non nel sito)

Richiesta: "Elemento tab non mi piace, fammi altre proposte, cerca in altri UI kit". Oggi il sito usa `.seg.flat` (voce attiva =
pillola tenue indaco molto arrotondata) in Simulatore (BTC | ETH) e Grafico (4h | 1D | 1W | 1M), e `k-seg` (sottolineatura) nei popup.

- Pagina: `proposte.html` (autonoma, token di `:root` del sito, `?theme=light` per il chiaro, pulsante per cambiare tema).
- Immagini: `tab_400_dark.png`, `tab_400_light.png`, `tab_1280_dark.png`, `tab_1280_light.png` (deviceScaleFactor 2).
- Ogni proposta: Simulatore, Grafico, filtri dello Scanner (6 voci, scorrono su telefono con sfumatura a destra); stati normale,
  attivo, hover, focus. Tocco ≥ 44 × 44 px in tutte (verificato con Playwright), nessuno scorrimento orizzontale della pagina a 400 px.
- Ricreate in HTML/CSS puro: nessun codice copiato dai kit, solo il modello d'interazione.

| | Proposta | Ispirazione | Pro | Contro |
|---|---|---|---|---|
| A | Segmented control con binario, voce attiva "sollevata" | Apple HIG · iOS UISegmentedControl | Si legge subito come "uno fra N"; familiare su iPhone; ottimo per 2–4 voci che cambiano i dati della stessa card. | Con 6 voci il binario diventa lungo e va fatto scorrere; in scuro l'attiva si stacca poco (serve l'ombra/filetto). |
| B | Tabs con sottolineatura che scorre | shadcn/ui Tabs (line), Radix, Linear | Leggerissima, regge bene 6+ voci e lo scorrimento; coerente con `k-seg` già usato nei popup. | Sembra navigazione fra pagine più che un filtro; con 2 voci (BTC/ETH) l'attiva è poco evidente. |
| C | Segmented buttons con bordo e spunta | Material Design 3 · Segmented buttons | Stato attivo inequivocabile (colore + spunta, non solo colore); bordi chiari anche in pieno sole. | Più pesante visivamente; la spunta allarga le voci e a 6 voci occupa molto spazio. |
| D | Pillola piena ad alto contrasto (invertita) | Vercel Geist · Tabs/Switch | Massimo contrasto in chiaro e scuro, minimalista, nessun binario; si vede da lontano. | L'attiva "urla" più dei dati vicini (compete col prezzo e con le pillole Long/Short); nero pieno lontano dall'indaco del brand. |
| E | Tabs minimal con barretta sopra | Stripe Dashboard, Tremor TabList | Discretissima, lascia spazio ai numeri; elegante su desktop. | Su telefono l'attiva si distingue poco (barretta piccola, testo grigio vs bianco); poco "toccabile" a colpo d'occhio. |

## Raccomandazione

**A (segmented control con binario)** per i selettori che cambiano i dati della stessa card (Simulatore BTC | ETH, Grafico 4h–1M):
è il controllo più chiaro "al primo sguardo", ha il contrasto giusto senza competere coi numeri e resta nel brand (superficie
`--card` sul binario `--fill`, testo `--label`, focus indaco). Per i filtri dello Scanner a 6 voci, se il binario lungo non
convince, **B** come variante per gli elenchi che scorrono: insieme danno due ruoli distinti (scegli la vista / filtra l'elenco).
Nessun cambio nel sito finché l'utente non sceglie.
