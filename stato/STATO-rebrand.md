# STATO — Rebrand «RadarSignal» (non solo BTC)

**Stato:** IN CORSO (in coda: parte quando finiscono l'agente Scanner e gli agenti backend dei Wallet seguiti, che toccano
dashboard_template.html e daily.yml)

## Prompt originale
«Ok modifica poi dappertutto con RadarSignal * Non solo BTC. Modifica, logo, readme github e tutto. Qualsiasi cosa»

## Inventario (21/12)
- Occorrenze: «Radar Signal BTC» ~140, «RADAR SIGNAL BTC» ~136, «Radar Signal» ~43, «RADAR SIGNAL» ~31, già «RadarSignal» 74.
- File: README.md, radar/dashboard.py (manifest PWA, apple title), radar/dashboard_template.html, site/index.html,
  site/manifest.webmanifest, .github/workflows/daily.yml (nome), radar/resoconto.py, testi Telegram e loro test
  (test_bot_c, test_telegram_formato, test_w32_testi_sentiment), memoria/00-inizia-qui/README.md, .claude/agents/*.md,
  brand/ (icon.svg, mark.svg, render.js → banner, logo chiaro/scuro, social-preview, icone PWA, apple-touch, favicon).
- Esclusi: research/ e stato/ storici (documenti datati), data/, .claude/worktrees/ (copie temporanee di agenti).
- Non cambiano: nome del repository e indirizzo del sito (andreagalanti91.github.io/radar), username del bot
  @CryptoRadarGalaBot (non modificabile via API); il nome visualizzato del bot si può cambiare con setMyName.

## Piano
1. [ ] Agente radar-ui: nome, logo e immagini rigenerate (brand/src/render.js), sito, manifest, README, testi Telegram,
   documentazione e agenti; nome bot con setMyName (idempotente) se approvato nel giro.
2. [ ] Suite verde, render 400/1280, deploy, verifica sul sito.
