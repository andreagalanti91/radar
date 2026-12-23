# STATO · Wallet 0x99b8… (Hyperliquid) e Devetronix (pump.fun) · 23/12/2026
**Stato:** wallet 0x99b8 pubblicato e verificato sul sito (fc43d54). Devetronix pubblicato e verificato (d1a62a9, giro 51366165841, «Ok pubblica nei wallet da seguire»).
Richieste: «Analizza questo wallet» · «Si seguiamo e confrontiamo se può essere utile la strategia per noi» · «C'è modo di vedere performance e operazioni di questo trader? Approfondiamo» (Devetronix). Niente gengar.
- [x] Analisi e Excel del wallet inviati · [x] prova storica `research/wallet_99b8` (0 su 5, lezione 172)
- [x] CopyTrading: selettore «Wallet seguito / Wallet osservato», nota, voce in `data/seguiti/elenco.json` con `seguito: false` e `mostra: true` (nessun avviso)
- [x] Suite completa verde (2.044 test), render 400/1280 px chiaro e scuro senza errori
- [x] Pubblicato (così): patch di `radar tests`; `data/seguiti/elenco.json` va modificato nel ramo del sito aggiungendo solo la voce nuova (gli altri riepiloghi li scrive il giro orario), più i due file `data/seguiti/0x99b8…`
- [x] Devetronix: 31.971 operazioni dal 14/09 lette da `user-trades` di pump.fun, costi misurati su 260 transazioni Solana. Attenzione: 463 «acquisti» di settembre-ottobre hanno valore 0 (vendite pagate metà in SOL e metà in un'altra moneta): senza correzione il guadagno risulta 10.500 $ più alto. Dati in scratchpad `dev/`, non nel repository
- [x] Devetronix in CopyTrading: `radar/pumpfun.py` (passo «Wallet seguiti» di daily.yml, solo operazioni nuove, stato in `data/seguiti/<indirizzo>_stato.json`), elenco a parte `data/seguiti/pump.json`, scheda in `seguiti.js` (tipo "pump"), 10 test. Nessun avviso Telegram.
- [ ] Solo se l'utente lo chiede: prova sulla carta di chi copia Devetronix 30–60 s dopo (serve una fonte dei prezzi al secondo)
