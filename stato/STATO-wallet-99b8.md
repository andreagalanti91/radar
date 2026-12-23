# STATO · Wallet 0x99b8… (Hyperliquid) e Devetronix (pump.fun) · 23/12/2026
**Stato:** wallet 0x99b8 pubblicato e verificato (fc43d54), solo osservato. **Devetronix TOLTO** il 23/12 («Stop. Togli wallet da radar. Eliminiamo la cosa»): era stato online poche ore con d1a62a9, codice recuperabile da quel commit. Non riproporlo.
Richieste: «Analizza questo wallet» · «Si seguiamo e confrontiamo se può essere utile la strategia per noi» · «C'è modo di vedere performance e operazioni di questo trader? Approfondiamo» (Devetronix). Niente gengar.
- [x] Analisi e Excel del wallet inviati · [x] prova storica `research/wallet_99b8` (0 su 5, lezione 172)
- [x] CopyTrading: selettore «Wallet seguito / Wallet osservato», nota, voce in `data/seguiti/elenco.json` con `seguito: false` e `mostra: true` (nessun avviso)
- [x] Suite completa verde (2.044 test), render 400/1280 px chiaro e scuro senza errori
- [x] Pubblicato (così): patch di `radar tests`; `data/seguiti/elenco.json` va modificato nel ramo del sito aggiungendo solo la voce nuova (gli altri riepiloghi li scrive il giro orario), più i due file `data/seguiti/0x99b8…`
- [x] Devetronix: 31.971 operazioni dal 14/09 lette da `user-trades` di pump.fun, costi misurati su 260 transazioni Solana. Attenzione: 463 «acquisti» di settembre-ottobre hanno valore 0 (vendite pagate metà in SOL e metà in un'altra moneta): senza correzione il guadagno risulta 10.500 $ più alto. Dati in scratchpad `dev/`, non nel repository
