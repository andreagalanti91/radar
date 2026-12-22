# STATO · Menu nuovo e pagine «dashboard»

**Stato:** COMPLETATO
**Avviato:** 22/12/2026

## Prompt originale (per intero)
> Sto eseguendo le revisioni in un altro branch.
> Qua sistemiamo cose di ux ui adesso.
> Nuovo menù: Oggi / Posizioni / Opzioni / Scanner / Grafico / Notizie / Altro (dentro inseriamo wallet - wallet seguiti - simulatore)
> Oggi: Togliere pre analisi e dove può andare btc tra 30 giorni. Algoritmi sostanzialmente inutili così come sono. Andrei a togliergli, manteniamoli solo in posizioni. Il mercato è con noi mi piace, va migliorato. fai un giro di revisione anche sui dettagli interni. Deve essere sempre molto più visivo con grafici e meno testuale. Una sorta di dashboard. Cosa succede oggi ok mantieni
> Posizioni fammi versione di concept nuovo non comprendo mai bene il Funding e flussi dei futures
> Wallet va spostato in altro -> ok così
> Wallet seguici va spostato in altro -> Manteniamo solo wallet 3, unico che mi sembra da seguire. Togli elementi superflui. Capire bene quando apre short chiude short, apre long chiude long.
> Opzioni -> togliere Le opzioni prevedono BTC? Anche qua inserisci più formato dashboard, meno testi. Più data chart. Se non hai dati fai stato empty.
> Scanner da migliorare ux ui non capisco bene entrata SL E TP voglio la lista dei movimenti e i nuovi ingressi e uscite.
> Grafico ok così
> Simulatore inserire in altro
> Notizie suddividi in tab: Eventi importanti, Dati e riunioni, Azioni, Crypto, Notizie che toccano le posizioni
> Procedi con tutto

## Vincoli
- W3.2 non cambia; nessun avviso Telegram nuovo; `research/` non si tocca (le revisioni sono in un altro branch).
- Pubblicazione solo con suite completa verde, render a 400/1280 px, deploy e verifica sul sito.

## Decisioni
- **Altro** = pagina `#altro` con le voci Wallet, CopyTrading (prima «Wallet seguiti», solo Wallet 3), Simulatore; su computer sono anche sotto-voci del menu laterale. I vecchi indirizzi restano validi.
- **Oggi**: via Pre-analisi e 30 giorni (spostate in Posizioni); «Il mercato è con noi?» a tutta larghezza con sei tessere grafiche.
- **Posizioni**: grafico della posizione, «Quando si esce?» con tre strade, funding e flussi riscritti in parole semplici.
- **Opzioni**: via «Le opzioni prevedono BTC?»; grafici su scadenze, open interest, storico; stati vuoti chiari.
- **Scanner**: prima scheda «Movimenti» (nuovi ingressi con entrata, SL e TP; uscite; elenco cronologico). W3.2 non ha un TP fisso: si scrive, non si inventa.
- **Notizie**: cinque schede.

- **CopyTrading**: solo Wallet 3; quattro azioni (apre/chiude long, apre/chiude short), posizioni, ordini. Nel Grafico l'interruttore si chiama CopyTrading e mostra solo Wallet 3.
- Avvisi Telegram di Wallet 1 e 2: non toccati, da decidere con l'utente.

## Passi
- [x] Menu, Altro, router
- [x] Oggi
- [x] Posizioni
- [x] Opzioni
- [x] Scanner
- [x] Notizie
- [x] CopyTrading (radar/pages/seguiti.js e .css)
- [x] Test aggiornati e nuovi (tests/test_ux_dicembre.py), render a 360/400/1280 px chiaro e scuro
- [x] Pubblicazione e verifica sul sito (22/12/2026, commit 89def02b, 1.902 prove verdi, 11 pagine a 400 e 1280 px senza errori)

## Risposte dell'utente (22/12/2026)
- «Si mantieni solo wallet 3 -> Rename -> Wallet seguito»: Wallet 3 si chiama «Wallet seguito»; Wallet 1 e 2 hanno `"seguito": false` in `data/seguiti/elenco.json` (niente avvisi Telegram, controllo giornaliero, proposte e Notizie; i dati si raccolgono ancora). La pagina resta CopyTrading. Test: `tests/test_wallet_seguito.py`.
- «Si ok per i colori»: long blu, short arancione nella pagina CopyTrading.

## Prossima azione
Nessuna.
