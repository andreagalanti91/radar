// Grafico · altre famiglie di livelli (report.livelli_famiglie di radar/livelli_famiglie.py, studio research/dwell_time, lezione 140).
// File a parte (radar/dashboard.py: site/grafico_famiglie.js, R._gxf), scaricato solo aprendo il Grafico: non pesa su index.html.
// MAPPA INFORMATIVA, non segnali: 0/6 famiglie hanno passato i criteri. Tutte spente per default, scelta ricordata sul dispositivo.
// L1 (struttura) = Resistenze e Supporti di report.livelli, già disegnati: nessun pulsante né doppioni, solo la sua affidabilità.
// Famiglia con nota o senza livelli: pulsante disabilitato con la nota. Formato non valido o altro asset: messaggio, nessun pulsante.
// Numeri solo dalla frase del server (o tenute/caso/test): mai le rotture che proseguono (movimento già avvenuto, non previsione).
// Aggancio al Grafico del template: window.GXF = { draw, leg, hov } chiamati da renderChart; window.gxRe() ridisegna.
// DWELL LEVELS (14/12/2026, report.dwell_levels di radar/dwell_levels.py): livelli dove il prezzo è rimasto più a lungo negli ultimi
// 10 giorni (picchi di tempo e volume al prezzo, candele 15m). Interruttore on/off NELLA RIGA DEI FILTRI del grafico (#gxSw, come gli
// altri livelli, aria-pressed; richiesta del 14/12/2026), spento all'avvio, scelta in localStorage radarDwell (try/catch); TUTTI i livelli
// della definizione, linee orizzontali continue con "DW" + prezzo come etichetta (posto garantito come S/R: grafico.html, place()).
// ZONE STORICHE (16/12/2026, report.dwell_levels.zone, radar/dwell_levels.zone_storiche: «all'attivazione del selettore, apparire tutti
// i livelli dwell»): fasce dell'1% dove il prezzo è rimasto in lista almeno 20 giorni dal 2020. Linee intere tenui (sottili, senza tratteggio: allineato faceva righe verticali) su tutta
// l'area delle candele, 3 classi per giorni (20–39, 40–79, ≥ 80), solo nell'intervallo visibile, senza etichetta: il mirino le descrive.
// Mappa, non segnale: la nota della lezione 140 sta sotto il grafico quando sono accesi e nel pannello della legenda.
(function () {
  const CSS = `:root{--f2:#a87b00;--f3:#3d5bff;--f4:#5f8a12;--f5:#9a5630;--f6:#b8329a;--fdw:#d6336c}
:root[data-theme="dark"]{--f2:#e3bd45;--f3:#7088ff;--f4:#a6d15c;--f5:#dca27c;--f6:#ef84d6;--fdw:#ff6fa5}
.gxFam{display:grid;gap:6px;margin-top:10px;padding-top:10px;border-top:1px solid var(--line);font-size:.74rem;color:var(--label2);min-width:0}
.gxFam.inSheet{margin-top:0}
.gxFam p{margin:0}.gxFamH{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 8px}.gxFamH b{font:600 .84rem var(--font);color:var(--label)}.gxFamH small{font-size:.7rem;color:var(--label3)}
.gxFamN{padding:7px 10px;border-radius:10px;background:var(--raise);line-height:1.4}
.gxFamL{display:grid;gap:6px;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr))}
.gxFamL button{display:grid;grid-template-columns:16px minmax(0,1fr) 30px;align-items:center;gap:10px;min-height:44px;width:100%;text-align:left;font:inherit;color:var(--label);background:transparent;border:1px solid var(--line2);border-radius:12px;padding:6px 10px;cursor:pointer}
.gxFamL button[aria-pressed="true"]{background:var(--tint-bg);border-color:transparent}
.gxFamL button:disabled{cursor:default;opacity:.62}.gxFamL button:disabled em{visibility:hidden}
.gxFamL b{display:block;font:600 .78rem var(--font);line-height:1.3}.gxFamL small{display:block;font-size:.7rem;line-height:1.35;color:var(--label2)}
.gxFam i.fm,.gxLeg i.fm{width:16px;height:3px;border-radius:2px;background:repeating-linear-gradient(90deg,var(--c) 0 6px,transparent 6px 9px)}
.gxFamL em{justify-self:end;position:relative;width:30px;height:18px;border-radius:999px;background:var(--line2);transition:background .15s}
.gxFamL em::after{content:"";position:absolute;top:2px;left:2px;width:14px;height:14px;border-radius:50%;background:var(--card);box-shadow:0 1px 2px rgba(0,0,0,.25);transition:transform .15s}
.gxFamL button[aria-pressed="true"] em{background:var(--tint)}.gxFamL button[aria-pressed="true"] em::after{transform:translateX(12px)}
.gxFamX{font-size:.72rem;line-height:1.4}.gxFamX b{color:var(--label);font-weight:600}
@media (prefers-reduced-motion:reduce){.gxFamL em,.gxFamL em::after{transition:none}}
.gxLabs span.fm{background:var(--card);color:var(--label);box-shadow:inset 0 0 0 1px var(--c)}
.gxDwN{margin:8px 0 0;padding:8px 10px;border-radius:10px;background:var(--raise);font-size:.74rem;line-height:1.45;color:var(--label2);overflow-wrap:anywhere}.gxDwN b{color:var(--label);font-weight:600}
.gxSw button i.dw,.gxLeg i.dw{flex:none;width:14px;height:2px;border-radius:1px;background:var(--c)}
.gxSw button.gxDwB small{font:600 .68rem var(--font);color:var(--label2)}
.gxSw button.gxDwB:disabled{cursor:default;opacity:.55}
.gxDwH{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2;overflow:hidden}.gxDwH line{stroke:var(--fdw);stroke-width:1.5;stroke-opacity:.5;stroke-linecap:round}
.gxDwH line.z{stroke-linecap:butt;stroke-width:1;stroke-opacity:.1}.gxDwH line.z2{stroke-opacity:.2}.gxDwH line.z3{stroke-width:2;stroke-opacity:.3}
:root[data-theme="dark"] .gxDwH line.z{stroke-opacity:.14}:root[data-theme="dark"] .gxDwH line.z2{stroke-opacity:.26}:root[data-theme="dark"] .gxDwH line.z3{stroke-opacity:.38}
.gxLeg i.dwz{flex:none;width:14px;height:2px;border-radius:1px;background:var(--c);opacity:.3}
.gxHov{position:absolute;right:64px;z-index:4;transform:translateY(-50%);max-width:calc(100% - 80px);padding:2px 7px;border-radius:6px;font-size:.68rem;font-weight:600;line-height:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;pointer-events:none;color:var(--label);background:var(--card);border:1px solid var(--c);box-shadow:var(--lift);font-variant-numeric:tabular-nums}`;
  const NOTA = "Livelli informativi: nessuna famiglia ha mostrato un vantaggio sui livelli casuali dal 2018 (studio dwell time)";
  const COL = { L2: "--f2", L3: "--f3", L4: "--f4", L5: "--f5", L6: "--f6" };
  const esc = t => String(t == null ? "" : t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  // <parse> report.livelli_famiglie → { calcolato, fonte, fam: [...] } oppure null (tests/test_grafico_famiglie.py lo esegue con node)
  const parse = F => {
    if (!F || typeof F !== "object" || !Array.isArray(F.famiglie) || (F.asset != null && F.asset !== "BTC")) return null;
    const num = x => typeof x === "number" && isFinite(x), seen = {};
    const fam = F.famiglie.filter(f => f && typeof f === "object" && /^L[1-6]$/.test(f.id) && !seen[f.id] && (seen[f.id] = 1)).map(f => {
      const a = f.affidabilita && typeof f.affidabilita === "object" ? f.affidabilita : {};
      const frase = a.frase ? String(a.frase) : num(a.tenute_pct) && num(a.caso_pct)
        ? `Tiene nel ${Math.round(a.tenute_pct)}% ${num(a.test) ? `dei ${a.test} test` : "dei test"} (incluse false rotture) contro il ${Math.round(a.caso_pct)}% di livelli casuali: nessun vantaggio dimostrato.`
        : "Affidabilità storica non disponibile.";
      const px = {}, lv = (Array.isArray(f.livelli) ? f.livelli : []).filter(o => o && num(o.prezzo) && o.prezzo > 0 && !px[o.prezzo] && (px[o.prezzo] = 1))
        .map(o => ({ prezzo: o.prezzo, etichetta: String(o.etichetta || f.id) })).sort((x, y) => y.prezzo - x.prezzo);
      const nota = f.nota ? String(f.nota) : !lv.length && f.id !== "L1" ? "Nessun livello disponibile in questo aggiornamento." : null;
      return { id: f.id, nome: String(f.nome || f.id), descrizione: f.descrizione ? String(f.descrizione) : "", frase, livelli: lv, nota,
        col: COL[f.id] || "--label2", usabile: f.id !== "L1" && !f.nota && lv.length > 0 };
    }).sort((x, y) => x.id.localeCompare(y.id));
    return { calcolato: F.calcolato_al ? String(F.calcolato_al) : "", fonte: F.fonte_affidabilita ? String(F.fonte_affidabilita) : "", fam };
  };
  // </parse>
  // <parseDw> report.dwell_levels → { calcolato, fonte, nota, notaDati, livelli: [{ prezzo, fonte, ore }], storico: [[prezzo, dal, al]],
  // zone: [{ prezzo, giorni, volte, ultimo }] (per prezzo crescente, giorni ≥ 1, ultimo = giorno UTC dall'epoca) }
  // oppure null (anche questo con node). storico: livelli dei giorni passati (data/dwell_storico.json), giorni UTC dall'epoca, dal ≤ al
  const NOTA_DW = "Livelli dove il prezzo è rimasto più a lungo (10 giorni). Mappa, non segnale: nei test (lezione 140) i livelli di tempo e volume al prezzo hanno tenuto quanto livelli casuali. Studio della strategia \"da livello a livello\" in corso.";
  const parseDw = D => {
    if (!D || typeof D !== "object" || Array.isArray(D) || (D.asset != null && D.asset !== "BTC") || !Array.isArray(D.livelli)) return null;
    const num = x => typeof x === "number" && isFinite(x), px = {};
    const livelli = D.livelli.filter(o => o && num(o.prezzo) && o.prezzo > 0 && !px[o.prezzo] && (px[o.prezzo] = 1))
      .map(o => ({ prezzo: o.prezzo, fonte: o.fonte ? String(o.fonte) : "", ore: num(o.ore) ? o.ore : null })).sort((x, y) => y.prezzo - x.prezzo);
    const storico = (Array.isArray(D.storico) ? D.storico : []).filter(q => Array.isArray(q) && q.length === 3 && num(q[0]) && q[0] > 0
      && Number.isInteger(q[1]) && Number.isInteger(q[2]) && q[1] <= q[2]).map(q => [q[0], q[1], q[2]]);
    const zone = (Array.isArray(D.zone) ? D.zone : []).filter(z => z && typeof z === "object" && num(z.prezzo) && z.prezzo > 0
      && Number.isInteger(z.giorni) && z.giorni > 0 && Number.isInteger(z.ultimo)).map(z => ({ prezzo: z.prezzo, giorni: z.giorni,
      volte: Number.isInteger(z.volte) && z.volte > 0 ? z.volte : null, ultimo: z.ultimo })).sort((x, y) => x.prezzo - y.prezzo);
    return { calcolato: D.calcolato_al ? String(D.calcolato_al) : "", fonte: D.fonte ? String(D.fonte) : "", nota: NOTA_DW,
      notaDati: D.nota_dati ? String(D.nota_dati) : !livelli.length ? "Nessun livello in questo aggiornamento." : null, livelli, storico, zone };
  };
  // </parseDw>
  if (typeof document === "undefined") { module.exports = { parse, NOTA, parseDw, NOTA_DW }; return; }
  const $ = id => document.getElementById(id);
  const st0 = document.createElement("style"); st0.textContent = CSS; document.head.appendChild(st0);
  const FAM = parse(typeof R === "object" && R ? R.livelli_famiglie : null), KEY = "radarGraficoFam";
  let st = {}; try { const j = JSON.parse(localStorage.getItem(KEY) || "null"); if (j && typeof j === "object") st = j; } catch (_) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (_) {} };
  const on = () => FAM ? FAM.fam.filter(f => f.usabile && st[f.id] === true) : [];
  const DW = parseDw(typeof R === "object" && R ? R.dwell_levels : null), KDW = "radarDwell";
  let dwOn = false; try { dwOn = localStorage.getItem(KDW) === "1"; } catch (_) {}
  const dwUsa = () => !!(DW && DW.livelli.length);
  const dwRows = () => { if (!dwOn || !dwUsa()) return []; const p = window.LVX ? LVX.px() : 0;
    return DW.livelli.map(o => ({ tipo: "dwell", fid: "DW", fnome: "Dwell Levels", col: "--fdw", prezzo: o.prezzo, sty: 0,
      et: [o.fonte, o.ore != null ? nfIT(o.ore, 0) + " h al prezzo" : ""].filter(Boolean).join(", ") || "tempo e volume al prezzo", tag: "DW", dist: p ? o.prezzo / p - 1 : 0 })); };
  // livello da disegnare: tag = etichetta breve sul grafico (numeri tondi e nomi lunghi → id della famiglia)
  const rows = () => { const p = window.LVX ? LVX.px() : 0; return on().flatMap(f => f.livelli.map(o => ({ tipo: "fam", fid: f.id, fnome: f.nome, col: f.col, prezzo: o.prezzo, et: o.etichetta,
    tag: /^[\d.]+$/.test(o.etichetta) || o.etichetta.length > 14 ? f.id : o.etichetta, dist: p ? o.prezzo / p - 1 : 0 }))).concat(dwRows()); };
  const box = document.createElement("div"); box.className = "gxFam mHide"; box.id = "gxFam";
  const L1 = FAM && FAM.fam.find(f => f.id === "L1");
  box.innerHTML = !FAM ? `<p class="gxFamH"><b>Altre famiglie di livelli</b></p><p class="gxFamX">Mappa delle altre famiglie di livelli non disponibile in questo aggiornamento.</p>`
    : `<p class="gxFamH"><b>Altre famiglie di livelli</b><small>${FAM.calcolato ? "calcolate " + esc(FAM.calcolato) + " · " : ""}spente all'avvio</small></p>
    <p class="gxFamN">${NOTA}</p>
    <div class="gxFamL" role="group" aria-label="Famiglie di livelli informativi">${FAM.fam.filter(f => f.id !== "L1").map(f => `<button type="button" data-f="${esc(f.id)}" aria-pressed="${f.usabile && st[f.id] === true}"${f.usabile ? "" : " disabled"} style="--c:var(${f.col})"${f.descrizione ? ` title="${esc(f.descrizione)}"` : ""}>` +
      `<i class="fm" aria-hidden="true"></i><div><b>${esc(f.nome)}${f.usabile ? ` · ${f.livelli.length} ${f.livelli.length === 1 ? "livello" : "livelli"}` : ""}</b><small>${f.usabile ? esc(f.frase) : esc(f.nota) + " " + esc(f.frase)}</small></div><em aria-hidden="true"></em></button>`).join("")}</div>
    ${L1 ? `<p class="gxFamX"><b>${esc(L1.nome)}</b>: sono le Resistenze e i Supporti già sul grafico (interruttori in alto). ${esc(L1.frase)}</p>` : ""}
    ${FAM.fonte ? `<p class="gxFamX">Fonte dell'affidabilità: ${esc(FAM.fonte)}.</p>` : ""}`;
  const leg = $("gxLeg"); if (!leg) return;
  leg.parentNode.insertBefore(box, leg.nextSibling);
  // Dwell Levels: un filtro nella riga dei livelli sopra il grafico (#gxSw), nota sotto il grafico quando sono accesi
  const dw = document.createElement("button"); dw.type = "button"; dw.className = "gxDwB"; dw.id = "gxDwSw"; dw.style.setProperty("--c", "var(--fdw)");
  dw.setAttribute("aria-describedby", "gxDwN");
  const dwSub = () => !DW ? "non disponibili in questo aggiornamento" : !dwUsa() ? DW.notaDati
    : `${DW.livelli.length} ${DW.livelli.length === 1 ? "livello" : "livelli"} · ultimi 10 giorni`;
  const dwNote = document.createElement("p"); dwNote.className = "gxDwN"; dwNote.id = "gxDwN";
  const dwDraw = () => {
    dw.setAttribute("aria-pressed", String(dwOn && dwUsa())); dw.disabled = !dwUsa(); dw.title = "Dwell Levels: " + dwSub();
    dw.innerHTML = `<i class="dw" aria-hidden="true"></i>Dwell Levels${dwUsa() ? ` <small>${DW.livelli.length}</small>` : ""}`;
    dwNote.hidden = !(dwOn && dwUsa());
    dwNote.innerHTML = `<b>Dwell Levels</b> (${esc(dwSub())}): ${esc(NOTA_DW)}${DW && DW.calcolato ? ` Livelli del giorno, calcolati ${esc(DW.calcolato)}${DW.fonte ? " da candele 15m " + esc(DW.fonte) : ""}.` : ""}${DW && DW.notaDati && dwUsa() ? " " + esc(DW.notaDati) : ""}${DW && DW.storico.length ? ` Tratti tenui: i livelli dei giorni passati, ciascuno sui giorni in cui era nella lista (${nfIT(DW.storico.length, 0)} dal ${esc(new Date(DW.storico[0][1] * 864e5).toLocaleDateString("it-IT", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }))}).` : ""}${DW && DW.zone.length ? " Linee intere tenui: zone storiche, dove il prezzo è rimasto in lista almeno 20 giorni dal 2020; più marcate = più giorni." : ""}`;
  };
  dwDraw();
  const sw = $("gxSw"); if (sw) sw.appendChild(dw);
  const wrap = document.querySelector("#gxCard .gxWrap"); if (wrap) wrap.parentNode.insertBefore(dwNote, wrap.nextSibling);
  dw.addEventListener("click", e => { e.stopPropagation(); if (dw.disabled) return; dwOn = !dwOn;
    try { localStorage.setItem(KDW, dwOn ? "1" : "0"); } catch (_) {}
    dwDraw(); hovEl.hidden = true; if (!dwOn) { hist.innerHTML = ""; zVis = []; } if (window.gxRe) gxRe(); });
  // telefono: il selettore entra nel pannello "Legenda" insieme alla legenda
  if ($("gxLegBtn")) $("gxLegBtn").onclick = () => sheetNodes("Legenda del grafico", [$("gxLeg"), box]);
  const hovEl = document.createElement("div"); hovEl.className = "gxHov"; hovEl.hidden = true; ($("gxLabs") || leg).parentNode.appendChild(hovEl);
  let cs = null, mine = [];
  // al passaggio (mirino a meno di 7 px da una linea di famiglia): nome, prezzo e distanza, anche se l'etichetta non ha trovato posto
  // zone storiche (nessuna etichetta): stesso riquadro, solo se nessuna linea di oggi è più vicina
  const mese = g => new Date(g * 864e5).toLocaleDateString("it-IT", { month: "2-digit", year: "numeric", timeZone: "UTC" });
  const hov = e => { const y = e && e.point && e.time != null ? e.point.y : null; let best = null;
    if (y != null && cs) mine.forEach(q => { if (!q.vis) return; const c = cs.priceToCoordinate(q.o.prezzo); if (c == null) return;
      const d = Math.abs(c - y); if (d <= 7 && (!best || d < best.d)) best = { d, c, o: q.o }; });
    let bz = null; if (y != null && zVis.length) zVis.forEach(q => { const d = Math.abs(q.y - y); if (d <= 5 && (!bz || d < bz.d)) bz = { d, ...q }; });
    if (bz && (!best || bz.d + 2 < best.d)) { const p = window.LVX ? LVX.px() : 0, z = bz.z;
      hovEl.hidden = false; hovEl.style.top = bz.y.toFixed(1) + "px"; hovEl.style.setProperty("--c", "var(--fdw)");
      hovEl.textContent = `Dwell storico · ${nfIT(z.prezzo)} · ${nfIT(z.giorni, 0)} giorni in lista · ultima volta ${mese(z.ultimo)}${p ? ` · ${pct((z.prezzo / p - 1) * 100, 1)}` : ""}`; return; }
    if (!best) { hovEl.hidden = true; return; }
    hovEl.hidden = false; hovEl.style.top = best.c.toFixed(1) + "px"; hovEl.style.setProperty("--c", `var(${best.o.col})`);
    hovEl.textContent = `${best.o.fnome} · ${/^[\d.]+$/.test(best.o.et) ? "" : best.o.et + " "}${nfIT(best.o.prezzo)} (${pct(best.o.dist * 100, 1)}) · informativo`; };
  // livelli passati: segmenti orizzontali sui giorni in cui il livello era nella lista (SVG sopra le candele, sotto le etichette)
  const NS = "http://www.w3.org/2000/svg", hist = document.createElementNS(NS, "svg"); hist.setAttribute("class", "gxDwH"); hist.setAttribute("aria-hidden", "true");
  const wrapH = document.querySelector("#gxCard .gxWrap"); if (wrapH) wrapH.insertBefore(hist, $("gxBands") || null);
  let zVis = [];
  const over = ({ ch, cs: c, bars, yMax }) => {
    const S = DW ? DW.storico : [], Z = DW ? DW.zone : []; zVis = [];
    if (!dwOn || !dwUsa() || (!S.length && !Z.length) || !ch || !c || !bars || !bars.length) { hist.innerHTML = ""; return; }
    const ts = ch.timeScale(), W = ts.width(), sp = ts.options().barSpacing || 6, T = bars.map(b => b.time);
    // zone storiche prima (sotto i segmenti): linee su tutta l'area delle candele, solo quelle nell'intervallo di prezzo visibile
    const zl = Z.map(z => { const y = c.priceToCoordinate(z.prezzo); if (y == null || y < 2 || y > yMax) return "";
      zVis.push({ y, z }); return `<line class="z${z.giorni >= 80 ? " z3" : z.giorni >= 40 ? " z2" : ""}" data-p="${z.prezzo}" x1="0" x2="${W.toFixed(1)}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}"/>`; });
    const idx = t => { let lo = 0, hi = T.length - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (T[m] <= t) { r = m; lo = m + 1; } else hi = m - 1; } return r; };
    const out = zl.filter(Boolean);
    S.forEach(([p, d0, d1]) => { const i1 = idx(d1 * 86400 + 86399); if (i1 < 0) return; const i0 = Math.max(0, idx(d0 * 86400));
      const a = ts.logicalToCoordinate(i0), b = ts.logicalToCoordinate(i1), y = c.priceToCoordinate(p); if (a == null || b == null || y == null) return;
      const x0 = Math.max(0, a - sp / 2), x1 = Math.min(W, b + sp / 2); if (x1 <= 0 || x0 >= W || x1 - x0 < 1 || y < 2 || y > yMax) return;
      out.push(`<line x1="${x0.toFixed(1)}" x2="${x1.toFixed(1)}" y1="${y.toFixed(1)}" y2="${y.toFixed(1)}"/>`); });
    hist.innerHTML = out.join("");
    hist.dataset.pLo = String(c.coordinateToPrice(yMax)); hist.dataset.pHi = String(c.coordinateToPrice(2));   // intervallo visibile (test)
  };
  window.GXF = {
    over,
    draw: (c, lines) => { cs = c; mine = rows().map(o => ({ o, vis: true, line: c.createPriceLine({ price: o.prezzo, color: css(o.col), lineWidth: 1, lineStyle: o.sty != null ? o.sty : 3, lineVisible: true, axisLabelVisible: false, title: "" }) }));
      mine.forEach(q => lines.push(q)); },
    leg: it => { on().forEach(f => it.push(`<span style="--c:var(${f.col})"><i class="fm"></i>${esc(f.nome)} (informativo)</span>`));
      if (dwOn && dwUsa()) it.push(`<span style="--c:var(--fdw)"><i class="dw"></i>Dwell Levels, 10 giorni (mappa, non segnale: nota sotto il grafico)</span>`);
      if (dwOn && dwUsa() && DW.storico.length) it.push(`<span style="--c:var(--fdw)"><i class="dw" style="opacity:.5"></i>Dwell Levels dei giorni passati (tratti tenui)</span>`);
      if (dwOn && dwUsa() && DW.zone.length) it.push(`<span style="--c:var(--fdw)"><i class="dwz"></i>Zone storiche Dwell, almeno 20 giorni dal 2020 (linee intere tenui, senza etichetta)</span>`); },
    hov };
  box.addEventListener("click", e => { const b = e.target.closest("button[data-f]"); if (!b || b.disabled) return; const k = b.dataset.f; st[k] = !(st[k] === true);
    b.setAttribute("aria-pressed", st[k]); save(); hovEl.hidden = true; if (window.gxRe) gxRe(); });
  if (window.gxRe) gxRe();
})();
