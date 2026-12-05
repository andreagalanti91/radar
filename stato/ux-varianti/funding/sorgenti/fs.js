// Card "Funding e flussi dei futures" (solo contesto): A = barre sulla soglia, B = grafico orario. Dati in window.FS_DATA.
(function () {
  const D = window.FS_DATA, V = window.FS_VAR, el = document.getElementById("fsCard");
  const L = D.side === "long", F = D.funding, W = D.flusso, E = D.esito;
  const it = (x, d) => (x < 0 ? "−" : x > 0 ? "+" : "") + Math.abs(x).toFixed(d).replace(".", ",");
  const pd = x => it(x * 100, 3) + "%";                // funding: frazione al giorno → "% al giorno"
  const p8 = x => it(x * 100, 4) + "%";                // funding: frazione ogni 8 ore
  const sg = x => it(x, 2) + "σ";
  const t = s => new Date(s.replace(" ", "T") + "Z");
  const dd = s => { const d = t(s); return String(d.getUTCDate()).padStart(2, "0") + "/" + String(d.getUTCMonth() + 1).padStart(2, "0"); };
  const hh = s => String(t(s).getUTCHours()).padStart(2, "0") + ":" + String(t(s).getUTCMinutes()).padStart(2, "0");
  const thr = F.soglia_giorno, side = L ? "long" : "short";
  const FRASE = { attiva: "La regola di distribuzione <b>scatterebbe</b> domenica.", vicina: "La regola di distribuzione è <b>vicina</b>.",
    "si avvicina": "La regola di distribuzione <b>si sta avvicinando</b>.", "si allontana": "La regola di distribuzione <b>si sta allontanando</b>.",
    stabile: "La regola di distribuzione è <b>a metà strada</b>, ferma.", lontana: "La regola di distribuzione è <b>lontana</b>." };
  const need = L ? `funding medio 7 giorni sopra ${pd(thr)} al giorno <i>e</i> flussi in vendita` : `funding medio 7 giorni sotto ${pd(thr)} al giorno <i>e</i> flussi in acquisto`;
  const buyShare = W.oggi_parziale_coinalyze == null ? null : Math.round((1 + W.oggi_parziale_coinalyze) / 2 * 100);
  const head = `<header><div class="fs-head"><h2 class="k-h">Funding e flussi dei futures</h2><span class="k-pill">solo contesto</span></div></header>
    <p class="fs-sub">Posizione <span class="k-side ${side}">${L ? "Long" : "Short"}</span> · dati alle ${hh(D.asof)} UTC del ${dd(D.asof)} · la regola legge domenica ${dd(D.domenica)} a fine giornata</p>
    <p class="k-ans">${FRASE[E.frase]}</p>
    <p class="k-note">Per uscire dallo ${side} servono ${need}. Ora: funding ${E.funding_ok ? "oltre" : "lontano dalla"} soglia, flussi ${E.flusso_ok ? "dal lato della regola" : "non ancora dal lato della regola"}. Nessuna previsione sul prezzo.</p>`;
  const trend = `<p class="k-note">Ultime 24 ore: stima del funding di domenica ${pd(F.stima_24h_prima)} → ${pd(F.stima_domenica)} al giorno; stima del flusso ${sg(W.stima_24h_prima)} → ${sg(W.stima_domenica)}.</p>`;
  const det = `<details class="k-det fs-det"><summary>Cos'è il funding (non è il volume)</summary><div class="k-detB">
      <p>Il <b>funding</b> è il pagamento che ogni 8 ore (00, 08, 16 UTC) passa fra chi è long e chi è short sui futures perpetui. Se è positivo i long pagano gli short: di solito vuol dire long affollati. Dipende dal premio del perpetuo sul prezzo spot, <b>non dai volumi</b>.</p>
      <p>Il <b>flusso</b> invece è volume: acquisti a mercato contro vendite a mercato sui futures Binance. La regola usa la media di giovedì, venerdì e sabato del flusso a 14 giorni, in deviazioni (σ) dalla norma dei 6 mesi.</p>
      <p>Il funding cambia davvero solo a ogni pagamento: il valore "orario" è la previsione del prossimo pagamento e oscilla. Per questo la stima di domenica usa la media degli ultimi 3 pagamenti (24 ore) per i pagamenti che mancano.</p></div></details>
    <details class="k-det fs-det"><summary>Serve guardarlo ora per ora? (verifica dal 2021)</summary><div class="k-detB">
      <p>Su 308 settimane la condizione è stata vera di domenica 17 volte; con una posizione aperta 4 volte (le 4 uscite per distribuzione). Nel 91% delle settimane in posizione il funding era sotto metà soglia.</p>
      <table><tr><th>Settimane sbagliate (su 308)</th><th>gio 12</th><th>ven 12</th><th>sab 12</th></tr>
        <tr><td>Lettura giornaliera (ieri)</td><td>4</td><td>5</td><td>4</td></tr>
        <tr><td>Funding orario istantaneo</td><td>12</td><td>5</td><td>3</td></tr>
        <tr><td>Media ultimi 3 pagamenti*</td><td>4</td><td>2</td><td>1</td></tr></table>
      <p>La lettura oraria non anticipa la decisione: a metà settimana sbaglia quanto o più di quella giornaliera; aiuta solo venerdì–sabato e su pochi casi. *Prova esplorativa, non preregistrata.</p></div></details>`;

  function bar(lo, hi, zone, marks) {   // k-bar: zona della regola + tacche + punto
    const x = v => Math.max(0, Math.min(100, (v - lo) / (hi - lo) * 100));
    const z = `<i class="bd warn" style="left:${x(zone[0])}%;width:${x(zone[1]) - x(zone[0])}%"></i>`;
    return `<div class="k-bar"><i class="trk"></i>${z}${marks.map(m => m.kind === "dot" ? `<i class="dot" style="left:${x(m.v)}%"></i>` : `<i class="tk ${m.cls || ""}" style="left:${x(m.v)}%"></i>`).join("")}
      ${marks.filter(m => m.lb).map(m => { const p = x(m.v), a = p < 18 ? "" : p > 82 ? "e" : "c"; return `<span class="lb ${m.pos} ${a}" style="left:${p}%">${m.lb}</span>`; }).join("")}</div>`;
  }
  function variantA() {
    const lo = Math.min(-0.0006, thr * 1.8, F.stima_domenica, F.fund7_ora), hi = Math.max(L ? thr * 1.4 : 0.0006, F.stima_domenica * 1.3, F.fund7_ora * 1.3);
    const fz = L ? [thr, hi] : [lo, thr];
    const fb = bar(lo, hi, fz, [{ v: thr, cls: "neg", lb: `soglia <b>${pd(thr)}</b>`, pos: "up" }, { v: 0, cls: "" },
      { v: F.fund7_ora, cls: "now" }, { v: F.stima_domenica, kind: "dot", lb: `domenica ≈ <b>${pd(F.stima_domenica)}</b>`, pos: "dn" }]);
    const fl = Math.max(-2.5, Math.min(2.5, W.stima_domenica));
    const wb = bar(-2.5, 2.5, L ? [-2.5, 0] : [0, 2.5], [{ v: 0, cls: "neg", lb: "soglia <b>0</b>", pos: "up" }, { v: Math.max(-2.5, Math.min(2.5, W.live_flow_ora)), cls: "now" },
      { v: fl, kind: "dot", lb: `domenica ≈ <b>${sg(W.stima_domenica)}</b>`, pos: "dn" }]);
    el.innerHTML = head + `
      <div class="fs-row"><div class="t"><b>Funding medio 7 giorni</b><span>al giorno · ora ${pd(F.fund7_ora)}</span></div>${fb}</div>
      <div class="fs-row"><div class="t"><b>Flusso dei futures</b><span>acquisti − vendite · ora ${sg(W.live_flow_ora)}</span></div>${wb}</div>
      <div class="k-legend"><span><i class="warn"></i>zona in cui scatta la regola</span><span><i class="tk now"></i>valore di oggi</span><span><i class="dotL"></i>stima per domenica</span></div>
      <div class="fs-st"><div class="k-stat"><span class="l">Ultimi 3 pagamenti</span><span class="v num">${p8(F.media_ultimi_3_pagamenti_8h)}</span><span class="d">ogni 8 ore (media 24 ore)</span></div>
        <div class="k-stat"><span class="l">Futures oggi finora</span><span class="v num">${buyShare == null ? "–" : buyShare + "%"} <small>acquisti</small></span><span class="d">${buyShare == null ? "dato non disponibile" : (100 - buyShare) + "% vendite a mercato"}</span></div></div>
      ${trend}${det}`;
  }
  function chart() {   // B: due pannelli orari (funding ogni 8 ore e flusso perp) dagli ultimi 7 giorni a domenica
    const w = Math.max(300, el.clientWidth - 40), pad = { l: 46, r: 8 }, h1 = 120, h2 = 110, gapY = 40, top = 18;
    const t0 = t(D.asof).getTime() - 7 * 864e5, tEnd = t(D.domenica).getTime() + 864e5, tNow = t(D.asof).getTime();
    const X = ms => pad.l + (ms - t0) / (tEnd - t0) * (w - pad.l - pad.r);
    const thr8 = thr / 3, pays = F.pagamenti_8h.map(([s, v]) => [t(s).getTime(), v]), liv = F.campioni_orari.map(([s, v]) => [t(s).getTime(), v]);
    const vals = pays.map(p => p[1]).concat(liv.map(p => p[1]), [thr8, 0, F.media_ultimi_3_pagamenti_8h]);
    let lo = Math.min(...vals), hi = Math.max(...vals); const m = (hi - lo) * .15; lo -= m; hi += m;
    const Y1 = v => top + (hi - v) / (hi - lo) * h1;
    let s = `<defs><pattern id="fsHatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line class="hatch" x1="0" y1="0" x2="0" y2="6"/></pattern></defs>`;
    s += `<rect class="fut" x="${X(tNow)}" y="${top}" width="${X(tEnd) - X(tNow)}" height="${h1 + gapY + h2}"/>`;
    s += `<text class="ttl" x="${pad.l}" y="11">Funding ogni 8 ore</text>`;
    s += `<line class="zero" x1="${pad.l}" x2="${w - pad.r}" y1="${Y1(0)}" y2="${Y1(0)}"/>`;
    pays.forEach(([ms, v]) => { const x0 = X(ms - 8 * 36e5), x1 = X(ms); const y = Math.min(Y1(v), Y1(0)); s += `<rect class="pay" x="${x0 + .5}" y="${y}" width="${Math.max(1, x1 - x0 - 1)}" height="${Math.max(1, Math.abs(Y1(v) - Y1(0)))}"/>`; });
    liv.forEach(([ms, v]) => { s += `<circle class="liv" cx="${X(ms)}" cy="${Y1(v)}" r="2.2"/>`; });
    s += `<line class="thr" x1="${pad.l}" x2="${w - pad.r}" y1="${Y1(thr8)}" y2="${Y1(thr8)}"/>`;
    s += `<line class="proj" x1="${X(tNow)}" x2="${X(tEnd)}" y1="${Y1(F.media_ultimi_3_pagamenti_8h)}" y2="${Y1(F.media_ultimi_3_pagamenti_8h)}"/>`;
    s += `<text x="${pad.l - 6}" y="${Y1(hi - (hi - lo) * .08) + 4}" text-anchor="end">${p8(hi).replace(/0+%$/, "%")}</text><text x="${pad.l - 6}" y="${Y1(0) + 4}" text-anchor="end">0</text>`;
    s += `<text x="${pad.l + 4}" y="${Y1(thr8) + (thr8 < 0 ? 14 : -6)}" style="fill:var(--orange)">soglia ${it(thr8 * 100, 3)}% ogni 8 ore</text>`;
    // flusso orario
    const top2 = top + h1 + gapY, fh = W.orario_perp.filter(p => p[1] != null).map(([s2, v]) => [t(s2).getTime(), v]);
    const am = Math.max(.05, ...fh.map(p => Math.abs(p[1])), Math.abs(W.oggi_parziale_coinalyze || 0)) * 1.1;
    const Y2 = v => top2 + (am - v) / (2 * am) * h2;
    s += `<text class="ttl" x="${pad.l}" y="${top2 - 8}">Flusso dei futures ora per ora</text>`;
    s += `<line class="zero" x1="${pad.l}" x2="${w - pad.r}" y1="${Y2(0)}" y2="${Y2(0)}"/>`;
    const bw = Math.max(1, (X(36e5) - X(0)) - .4);
    fh.forEach(([ms, v]) => { s += `<rect class="${v >= 0 ? "buy" : "sell"}" x="${X(ms)}" y="${Math.min(Y2(v), Y2(0))}" width="${bw}" height="${Math.max(.8, Math.abs(Y2(v) - Y2(0)))}"/>`; });
    const lastH = t(W.ultima_ora_perp).getTime() + 36e5;
    if (lastH < tNow) { s += `<rect class="gap" x="${X(lastH)}" y="${top2}" width="${X(tNow) - X(lastH)}" height="${h2}"/>`;
      s += `<text x="${(X(lastH) + X(tNow)) / 2}" y="${top2 + h2 + 14}" text-anchor="middle">archivio non ancora uscito</text>`; }
    if (W.oggi_parziale_coinalyze != null) { const d0 = new Date(tNow); d0.setUTCHours(0, 0, 0, 0); s += `<line class="cz" x1="${X(d0.getTime())}" x2="${X(tNow)}" y1="${Y2(W.oggi_parziale_coinalyze)}" y2="${Y2(W.oggi_parziale_coinalyze)}"/>`; }
    s += `<text x="${pad.l - 6}" y="${Y2(am * .8) + 4}" text-anchor="end">acq.</text><text x="${pad.l - 6}" y="${Y2(-am * .8) + 4}" text-anchor="end">vend.</text>`;
    s += `<line class="now" x1="${X(tNow)}" x2="${X(tNow)}" y1="${top}" y2="${top2 + h2}"/>`;
    // assi dei giorni
    for (let d = new Date(t0); d.getTime() <= tEnd; d = new Date(d.getTime() + 864e5)) { d.setUTCHours(0, 0, 0, 0); if (d.getTime() < t0) continue;
      const x = X(d.getTime()), step = w < 500 ? 2 : 1, k = Math.round((d.getTime() - t0) / 864e5);
      s += `<line class="ax" x1="${x}" x2="${x}" y1="${top}" y2="${top + h1}"/><line class="ax" x1="${x}" x2="${x}" y1="${top2}" y2="${top2 + h2}"/>`;
      if (k % step === 0 && x < w - 40) s += `<text x="${x + 3}" y="${top2 + h2 + 28}">${String(d.getUTCDate()).padStart(2, "0")}/${String(d.getUTCMonth() + 1).padStart(2, "0")}</text>`; }
    s += `<text x="${X(tEnd) - 2}" y="${top + 12}" text-anchor="end">domenica</text>`;
    return `<svg class="fs-ch" viewBox="0 0 ${w} ${top2 + h2 + 34}" width="${w}" height="${top2 + h2 + 34}" role="img" aria-label="Funding ogni 8 ore e flusso dei futures ora per ora, ultimi 7 giorni fino a domenica">${s}</svg>`;
  }
  function variantB() {
    el.innerHTML = head + `
      <div class="fs-st"><div class="k-stat"><span class="l">Funding medio 7 giorni a domenica</span><span class="v num">≈ ${pd(F.stima_domenica)}</span><span class="d">al giorno · soglia ${pd(thr)}</span></div>
        <div class="k-stat"><span class="l">Flusso che la regola leggerà</span><span class="v num">≈ ${sg(W.stima_domenica)}</span><span class="d">${L ? "scatta sotto 0" : "scatta sopra 0"} · ora ${sg(W.live_flow_ora)}</span></div></div>
      <div id="fsCh">${chart()}</div>
      <div class="k-legend"><span><i style="background:color-mix(in srgb,var(--tint) 30%,transparent)"></i>pagato</span><span><i class="dotL" style="background:var(--tint)"></i>previsto dal vivo</span><span><i class="ref"></i>media 24 ore fino a domenica</span><span><i class="tk now"></i>adesso</span><span><i style="background:color-mix(in srgb,var(--tint) 70%,transparent)"></i>acquisti</span><span><i style="background:color-mix(in srgb,var(--orange) 75%,transparent)"></i>vendite</span>${W.oggi_parziale_coinalyze != null ? '<span><i style="background:var(--orange);height:3px;vertical-align:3px"></i>oggi finora</span>' : ""}</div>
      ${trend}${det}`;
  }
  (V === "A" ? variantA : variantB)();
  if (V === "B") { let r; addEventListener("resize", () => { clearTimeout(r); r = setTimeout(() => { document.getElementById("fsCh").innerHTML = chart(); }, 120); }); }
  document.documentElement.dataset.ready = "1";
})();
