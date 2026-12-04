// ============ WALLET SEGUITI (anteprima 04/12/2026) ============
// Elenco dei wallet + scheda di dettaglio. Il JSON del wallet (≈ 177 KB) si scarica solo quando si apre la scheda.
// VAR = "A" (scheda unica a blocchi) | "B" (selettore Ora | Operazioni | Metodo). Dipende da: kStat kPill kSpark kRing kSide kSheet nfIT.
(() => {
const VAR = window.SG_VAR || "A", BASE = "dati/";
const root = document.getElementById("v-seguiti");
const S = { list: [], addr: null, D: {}, tab: "ora", lato: "tutti", esito: "tutte", ord: "data", n: 8, open: null, chart: "conto", res: "mese", px: {} };
const E = t => String(t == null ? "" : t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const ico = n => `<svg aria-hidden="true"><use href="#i-${n}"/></svg>`;

// ---- formati: dollari, prezzi, date, durate
const sgn = x => x > 0 ? "+" : x < 0 ? "−" : "";
const usdC = x => { const a = Math.abs(x); return a >= 1e6 ? "$" + nfIT(a / 1e6, 2) + " M" : "$" + nfIT(Math.round(a)); };   // compatto: $2,64 M · $98.629
const usdN = x => (x < 0 ? "−" : "") + usdC(x), usdS = x => (Math.round(x) ? sgn(x) : "") + usdC(x);
const cls = x => x > 0 ? "pos" : x < 0 ? "neg" : "";
const pxF = x => { if (x == null || !isFinite(x)) return "–"; const a = Math.abs(x); if (a >= 1000) return nfIT(x, 0); if (a >= 100) return nfIT(x, 1); if (a >= 1) return nfIT(x, 2);
  return nfIT(x, Math.min(8, 2 - Math.floor(Math.log10(a)))); };
const qtyF = x => { const a = Math.abs(x); return a >= 1e6 ? nfIT(a / 1e6, 2) + " M" : a >= 100 ? nfIT(a, 0) : nfIT(a, a >= 1 ? 2 : 4); };
const pcF = (x, d = 0) => (x > 0 ? "+" : x < 0 ? "−" : "") + nfIT(Math.abs(x), d) + "%";
const dT = v => new Date(typeof v === "number" ? v : Date.parse(v));
const dmy = v => { const t = dT(v); return isNaN(t) ? "–" : t.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", year: "2-digit", timeZone: "UTC" }); };
const dm = v => { const t = dT(v); return isNaN(t) ? "–" : t.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", timeZone: "UTC" }); };
const hm = v => dT(v).toISOString().slice(11, 16);
const durF = h => h == null ? "" : h < 1 ? "meno di 1 ora" : h < 48 ? Math.round(h) + " ore" : Math.round(h / 24) + " giorni";
const median = a => { const s = a.filter(x => x != null && isFinite(x)).sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : null; };
const sum = (a, f) => a.reduce((s, x) => s + (f(x) || 0), 0);
const NAMES = { "xyz:SILVER": "Argento", "xyz:GOLD": "Oro", "xyz:SP500": "S&P 500", "xyz:BRENTOIL": "Petrolio Brent", "xyz:CL": "Petrolio WTI" };
const nm = m => NAMES[m] || String(m).replace(/^xyz:/, "").replace(/^k(?=[A-Z])/, "");
const norm = t => E(t).replace(/([+−-]?)(\d[\d.,]*) M\$/g, "$1$$$2 M").replace(/([+−-]?)(\d[\d.]*(?:,\d+)?) \$/g, "$1$$$2");
const short = a => a.slice(0, 6) + "…" + a.slice(-4);
const MESI = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"];
const get = async u => { const r = await fetch(BASE + u, { cache: "no-cache" }); if (!r.ok) throw new Error(u + " " + r.status); return r.json(); };

// ---- numeri ricavati dal JSON del wallet (in produzione arrivano già pronti dal file dell'analisi, se c'è)
function derive(d) {
  const ch = d.operazioni.chiuse, ap = d.operazioni.aperte, all = ch.concat(ap);
  const t0 = Date.parse(d.copertura_dal), t1 = d.aggiornato_ms, mesi = (t1 - t0) / (30.44 * 864e5);
  const win = ch.filter(o => o.netto > 0), los = ch.filter(o => o.netto <= 0);
  const netCh = sum(ch, o => o.netto), sorted = ch.slice().sort((a, b) => b.netto - a.netto), top3 = sorted.slice(0, 3);
  const perMese = {}; ch.forEach(o => { const k = o.chiusa_il.slice(0, 7); (perMese[k] = perMese[k] || { k, netto: 0, n: 0 }).netto += o.netto; perMese[k].n++; });
  const mm = []; for (let t = new Date(Date.UTC(+d.copertura_dal.slice(0, 4), +d.copertura_dal.slice(5, 7) - 1, 1)); t <= t1; t.setUTCMonth(t.getUTCMonth() + 1)) {
    const k = t.toISOString().slice(0, 7); mm.push(perMese[k] || { k, netto: 0, n: 0 }); }
  const pc = {}; ch.forEach(o => { const c = pc[o.moneta] = pc[o.moneta] || { moneta: o.moneta, netto: 0, n: 0, w: 0 }; c.netto += o.netto; c.n++; if (o.netto > 0) c.w++; });
  const perMoneta = Object.values(pc).sort((a, b) => b.netto - a.netto);
  const perLato = ["long", "short"].map(l => { const x = ch.filter(o => o.lato === l); return { lato: l, n: x.length, w: x.filter(o => o.netto > 0).length, netto: sum(x, o => o.netto), aperte: ap.filter(o => o.lato === l).length }; });
  // scala degli ordini per moneta: livelli con distanza % dal prezzo
  const pos = {}; d.posizioni.forEach(p => { pos[p.moneta] = p; });
  const AP = {}; ((d._analisi && d._analisi.scala_ordini) || []).forEach(x => { if (x.prezzo_ora) AP[x.moneta] = x.prezzo_ora; });
  const pxOf = m => AP[m] || S.px[m] || (pos[m] && Math.abs(pos[m].monete) ? pos[m].valore / Math.abs(pos[m].monete) : null);
  const sc = {}; d.ordini.forEach(o => { (sc[o.moneta] = sc[o.moneta] || []).push(o); });
  const scala = Object.entries(sc).map(([moneta, L]) => { const px = pxOf(moneta);
    const liv = L.map(o => ({ prezzo: o.prezzo, quantita: o.quantita, valore: o.valore, dist: px ? (o.prezzo / px - 1) * 100 : null, lato: o.lato })).sort((a, b) => a.prezzo - b.prezzo);
    return { moneta, px, liv, valore: sum(liv, l => l.valore), min: liv[0].dist, max: liv[liv.length - 1].dist, pos: pos[moneta] || null }; })
    .sort((a, b) => (a.min == null ? 1e9 : a.min) - (b.min == null ? 1e9 : b.min));
  const nStop = d.ordini.filter(o => o.riduce_solo || /stop/i.test(o.tipo)).length;
  const vis = all.filter(o => o.inizio_visibile);
  return { ch, ap, all, mesi, win, los, netCh, top3, sorted, mm, perMoneta, perLato, scala, nStop, pxOf,
    opMese: vis.length / mesi, durMed: median(ch.map(o => o.durata_ore)), durWin: median(win.map(o => o.durata_ore)), durLos: median(los.map(o => o.durata_ore)),
    aggMed: median(all.map(o => o.n_aggiunte)), nShort: all.filter(o => o.lato === "short").length,
    grad: all.filter(o => o.n_aggiunte >= 2).length, pezzi: ch.filter(o => o.n_riduzioni >= 2).length, brevi: ch.filter(o => o.durata_ore < 24).length,
    liq: all.filter(o => o.liquidazione).length, ordVal: sum(d.ordini, o => o.valore),
    visibile: d.quadratura && d.quadratura.storia_conto ? d.quadratura.storia_conto.ricostruito_con_aperto : netCh + sum(ap, o => o.netto_con_aperto),
    realizzato: d.quadratura && d.quadratura.storia_conto ? d.quadratura.storia_conto.ricostruito_netto : netCh + sum(ap, o => o.netto) };
}

// ---- grafici (SVG/CSS a mano)
// linea nel tempo: pts = [[ms, valore]]; etichette fuori dal disegno (mai sovrapposte)
function lineChart(pts, o = {}) {
  const t0 = pts[0][0], t1 = pts[pts.length - 1][0], vs = pts.map(p => p[1]), lo = Math.min(...vs, o.zero ? 0 : Infinity), hi = Math.max(...vs), sp = hi - lo || 1;
  const X = t => (t - t0) / (t1 - t0 || 1) * 100, Y = v => 4 + (1 - (v - lo) / sp) * 92;
  const d = pts.map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(2) + " " + Y(p[1]).toFixed(2)).join("");
  const iMax = vs.indexOf(hi), last = pts[pts.length - 1];
  return `<div class="sg-line" role="img" aria-label="${E(o.label || "")}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">` +
    (o.zero && lo < 0 ? `<line class="zero" x1="0" x2="100" y1="${Y(0).toFixed(2)}" y2="${Y(0).toFixed(2)}"/>` : "") +
    `<path class="ar" d="${d}L100 100L0 100Z"/><path class="ln" d="${d}"/></svg>` +
    (o.mark != null && o.mark > t0 && o.mark < t1 ? `<i class="vl" style="left:${X(o.mark).toFixed(2)}%"></i>` : "") +
    `<i class="pt" style="left:100%;top:${Y(last[1]).toFixed(2)}%"></i></div>` +
    `<div class="sg-x"><span>${dmy(t0)}</span><span>massimo ${usdN(hi)} · ${dmy(pts[iMax][0])}</span><span>${dmy(t1)}</span></div>`;
}
const stack = (parts, label) => { const tot = sum(parts, p => Math.abs(p.v)) || 1;
  return `<div class="sg-stack" role="img" aria-label="${E(label)}">${parts.map(p => `<i class="${p.c}" style="width:${(Math.abs(p.v) / tot * 100).toFixed(2)}%"></i>`).join("")}</div>` +
    `<div class="k-legend">${parts.map(p => `<span><i class="${p.c}"></i>${p.t}</span>`).join("")}</div>`; };
// barre orizzontali con lo zero in comune (positivi a destra, negativi a sinistra)
function hBars(rows) {
  const mx = Math.max(...rows.map(r => r.v), 0), mn = Math.min(...rows.map(r => r.v), 0), sp = mx - mn || 1, z = -mn / sp * 100;
  return `<div class="sg-hb">${rows.map(r => { const w = Math.abs(r.v) / sp * 100, l = r.v >= 0 ? z : z - w;
    return `<div><span class="nm">${r.t}</span><span class="tr"><i class="${cls(r.v) || "pos"}" style="left:${l.toFixed(2)}%;width:${w.toFixed(2)}%"></i>${mn < 0 ? `<i class="z" style="left:${z.toFixed(2)}%"></i>` : ""}</span><span class="vv ${cls(r.v)}">${usdS(r.v)}</span></div>`; }).join("")}</div>`;
}
// barre per mese (verde/rosso = risultato)
function monthBars(mm) {
  const mx = Math.max(...mm.map(m => m.netto), 0), mn = Math.min(...mm.map(m => m.netto), 0), sp = mx - mn || 1, z = mx / sp * 100;
  const best = mm.reduce((a, b) => b.netto > a.netto ? b : a), worst = mm.reduce((a, b) => b.netto < a.netto ? b : a);
  const lab = m => `${MESI[+m.k.slice(5, 7) - 1]} ${m.k.slice(2, 4)}`;
  return `<div class="sg-mon"><div class="sg-capL"><span>migliore: <b class="pos">${usdS(best.netto)}</b> (${lab(best)})</span><span>peggiore: <b class="neg">${usdS(worst.netto)}</b> (${lab(worst)})</span></div>` +
    `<div class="sg-monB" role="img" aria-label="Risultato delle operazioni chiuse, mese per mese">${mm.map(m => { const h = Math.abs(m.netto) / sp * 100;
      return `<div title="${lab(m)}: ${usdS(m.netto)}"><i class="${m.netto >= 0 ? "pos" : "neg"}" style="${m.netto >= 0 ? `bottom:${(100 - z).toFixed(2)}%` : `top:${z.toFixed(2)}%`};height:${h.toFixed(2)}%"></i><span class="z" style="top:${z.toFixed(2)}%"></span></div>`; }).join("")}</div>` +
    `<div class="sg-monX" aria-hidden="true">${mm.map(m => `<b>${MESI[+m.k.slice(5, 7) - 1][0].toUpperCase()}</b>`).join("")}</div>` +
    `<div class="sg-x"><span>${lab(mm[0])}</span><span>${lab(mm[mm.length - 1])}</span></div></div>`;
}
// asse della scala degli ordini: distanza % sopra il prezzo, logaritmica da +5% a +2.000%
const LX = d => Math.max(0, Math.min(100, (Math.log10(Math.max(d, 5)) - Math.log10(5)) / (Math.log10(2000) - Math.log10(5)) * 100));
const strip = s => `<span class="sg-strip" aria-hidden="true">${[10, 100, 1000].map(g => `<i class="g" style="left:${LX(g).toFixed(2)}%"></i>`).join("")}` +
  `<i class="bd" style="left:${LX(s.min).toFixed(2)}%;width:${Math.max(.6, LX(s.max) - LX(s.min)).toFixed(2)}%"></i>${s.liv.map(l => `<i class="lv" style="left:${LX(l.dist).toFixed(2)}%"></i>`).join("")}</span>`;
// linea del tempo dei movimenti di un'operazione: movimenti in ordine (non in scala di tempo), prezzo sopra e dimensione sotto
function timeline(o) {
  const ev = o.eventi || []; if (!ev.length) return `<p class="k-note">Posizione aperta prima del ${dmy(S.D[S.addr].copertura_dal)} e mai toccata: nessun movimento visibile.</p>`;
  const n = ev.length, X = i => n === 1 ? 50 : i / (n - 1) * 100, ps = ev.map(e => e[3]), lo = Math.min(...ps, o.prezzo_ingresso || Infinity), hi = Math.max(...ps, o.prezzo_ingresso || -Infinity), sp = hi - lo || 1;
  const Y = p => (1 - (p - lo) / sp) * 100, qmax = Math.max(...ev.map(e => e[2]));
  let cum = 0, mn = 0; const cs = ev.map(e => { cum += (e[1] === "a" || e[1] === "+") ? e[2] : -e[2]; mn = Math.min(mn, cum); return cum; });
  const off = Math.max(-mn, Math.abs(o.residuo || 0) - cum), sz = cs.map(c => c + off), smax = Math.max(...sz, off) || 1;
  const T = { a: "apre", "+": "aggiunge", "-": "riduce", c: "chiude" }, K = { a: "a", "+": "p", "-": "r", c: "c" };
  const tx = ev.map(e => `${dmy(e[0] * 1e3)} ${T[e[1]]} ${qtyF(e[2])} a ${pxF(e[3])}`).join("; ");
  return `<div class="sg-tl"><div class="sg-capL"><span>Prezzo di ogni movimento</span><span>da <b>${pxF(Math.min(...ps))}</b> a <b>${pxF(Math.max(...ps))}</b></span></div>` +
    `<div class="sg-tlP" role="img" aria-label="${E(tx)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">` +
    (o.prezzo_ingresso ? `<line class="avg" x1="0" x2="100" y1="${Y(o.prezzo_ingresso).toFixed(2)}" y2="${Y(o.prezzo_ingresso).toFixed(2)}"/>` : "") +
    `<polyline class="ln" points="${ev.map((e, i) => X(i).toFixed(2) + "," + Y(e[3]).toFixed(2)).join(" ")}"/></svg>` +
    ev.map((e, i) => `<i class="sg-m ${K[e[1]]} q${e[2] >= qmax * .66 ? 3 : e[2] >= qmax * .25 ? 2 : 1}" style="left:${X(i).toFixed(2)}%;top:${Y(e[3]).toFixed(2)}%" title="${dmy(e[0] * 1e3)} · ${T[e[1]]} ${qtyF(e[2])} a ${pxF(e[3])}"></i>`).join("") + `</div>` +
    `<div class="sg-capL"><span>Dimensione della posizione</span><span>massimo <b>${usdC(o.max_usd)}</b></span></div>` +
    `<div class="sg-tlQ" aria-hidden="true">${sz.map((s, i) => `<i style="left:${X(i).toFixed(2)}%;height:${(s / smax * 100).toFixed(1)}%"></i>`).join("")}</div>` +
    `<div class="sg-x"><span>${dmy(ev[0][0] * 1e3)}</span><span>${n} movimenti in ordine</span><span>${dmy(ev[n - 1][0] * 1e3)}</span></div>` +
    `<div class="k-legend"><span><i class="sg-m a"></i>apre</span><span><i class="sg-m p"></i>aggiunge</span><span><i class="sg-m r"></i>riduce</span><span><i class="sg-m c"></i>chiude</span><span><i class="dash"></i>ingresso medio</span></div></div>`;
}

// ---- blocchi della scheda (ognuno restituisce una k-card)
const card = (id, title, body, more, extra) => `<section class="k-card sg-card${extra ? " " + extra : ""}" id="${id}" aria-labelledby="${id}H"><header><h2 class="k-h" id="${id}H">${title}</h2>` +
  (more ? `<button type="button" class="k-more" data-sheet="${more}" aria-haspopup="dialog">Dettagli${ico("chev")}</button>` : "") + `</header>${body}</section>`;
const warn = d => `<p class="sg-warn">${ico("warn")}<span>Contesto, non segnale. La storia visibile parte dal ${dmy(d.copertura_dal).replace(/\/(\d\d)$/, "/20$1")}.</span></p>`;

function bHead(d, X, withChart) {
  const c = d.conto, stats = `<div class="sg-st${withChart ? "" : " four"}">` +
    kStat("Valore del conto", usdC(c.valore_totale), "aggiornato il " + dm(d.aggiornato_il) + " alle " + hm(d.aggiornato_il) + " UTC") +
    kStat("Esposizione", usdC(c.esposizione), nfIT(c.esposizione / c.valore_totale * 100, 1) + "% del conto") +
    kStat("Risultato visibile", usdS(X.visibile), "dal " + dmy(d.copertura_dal), cls(X.visibile)) +
    kStat("Di cui ancora aperto", usdS(c.non_realizzato), X.ap.length + " posizioni aperte", cls(c.non_realizzato)) + `</div>`;
  const id = `<div class="sg-id"><h2>${E(d.nome)}</h2><code class="sg-addr" title="${d.indirizzo}">${short(d.indirizzo)}</code>${kPill("Hyperliquid")}</div>`;
  return `<section class="k-card sg-card full" id="sgHead" aria-label="${E(d.nome)}">${id}<div class="sg-hero${withChart ? " two" : ""}">${stats}${withChart ? `<div class="sg-chB" id="sgChart">${chartHtml(d)}</div>` : ""}</div></section>`;
}
function chartHtml(d) {
  const k = S.chart === "ris" ? 2 : 1, pts = d.serie.conto.map(r => [Date.parse(r[0] + "T00:00:00Z"), r[k]]);
  return `<div class="sg-capL"><span>Andamento</span><div class="seg" role="radiogroup" aria-label="Cosa mostra il grafico" data-seg="chart"><button type="button" data-k="conto" aria-checked="${S.chart === "conto"}">Valore del conto</button><button type="button" data-k="ris" aria-checked="${S.chart === "ris"}">Risultato</button></div></div>` +
    lineChart(pts, { mark: Date.parse(d.copertura_dal), zero: k === 2, label: (k === 2 ? "Risultato totale del conto" : "Valore del conto") + " dal " + dmy(pts[0][0]) + " a oggi" }) +
    `<div class="k-legend"><span><i class="ref"></i>dal ${dmy(d.copertura_dal)} si vedono le operazioni</span>${k === 1 ? `<span>il valore scende anche quando ritira soldi</span>` : ""}</div>`;
}
const bChart = d => card("sgCh", "Come va il conto", `<div class="sg-chB" id="sgChart">${chartHtml(d)}</div>`, "", "full");

function bMetodo(d, X) {
  const A = d._analisi, N = (A && A.numeri) || {}, top = X.top3[0], q3 = N.quota_tre_migliori_su_chiuse_pct || sum(X.top3, o => o.netto) / X.netCh * 100;
  const frasi = A && A.sintesi ? [].concat(A.sintesi).slice(0, 3).map(norm) : [
    `<b>Quasi solo short</b>: ${X.nShort} operazioni su ${X.all.length}; oggi ${X.ap.length} aperte, tutte short su monete minori.`,
    `<b>Entra a gradini</b>: aggiunge più volte in ${X.grad} operazioni su ${X.all.length}, con ordini di vendita già pronti sopra il prezzo.`,
    `<b>Nessuno stop fra gli ordini</b>: ${d.ordini.length} ordini in attesa, ${X.nStop || "nessuno"} di protezione. Tiene poca esposizione (${nfIT(d.conto.esposizione / d.conto.valore_totale * 100, 0)}% del conto).`,
    `<b>Risultato concentrato</b>: lo short su ${nm(top.moneta)} vale ${usdS(top.netto)} su ${usdS(X.netCh)} delle operazioni chiuse.`,
    `<span class="sg-ph">[testo dall'analisi] Lettura d'insieme: come sceglie le monete e quando chiude.</span>`];
  const cal = N.calo_massimo_periodo_coperto, rap = N.rapporto_guadagno_perdita_medi;
  const nums = `<div class="sg-nums">` +
    kStat("Operazioni al mese", nfIT(N.operazioni_al_mese || X.opMese, 1), "aperture visibili") +
    kStat("Durata tipica", N.durata_mediana_giorni ? nfIT(N.durata_mediana_giorni, 0) + " giorni" : durF(X.durMed), "metà dura meno") +
    kStat("Chiuse in utile", `${X.win.length} su ${X.ch.length}`, nfIT(X.win.length / X.ch.length * 100, 0) + "%") +
    kStat("Le 3 migliori", nfIT(q3, 0) + "%", q3 > 100 ? "del risultato: il resto è in perdita" : "del risultato chiuso") +
    (rap ? kStat("Guadagno medio", nfIT(rap, 1) + " volte", "la perdita media") : kStat("Aggiunte per operazione", nfIT(X.aggMed, 0), "valore tipico")) +
    (cal ? kStat("Calo più forte", "−" + nfIT(cal.pct, 0) + "%", `${dm(cal.dal)} → ${dmy(cal.al)}`) : kStat("Liquidazioni subite", `${X.liq} su ${X.all.length}`, "operazioni")) + `</div>`;
  return card("sgMet", "Il suo metodo in breve", `<ol class="sg-pts">${frasi.map(f => `<li><span>${f}</span></li>`).join("")}</ol>${nums}`, "metodo");
}
function sMetodo(d, X) {
  const A = d._analisi, r = (t, n, den, s) => kRow("", t, `${nfIT(n)} su ${nfIT(den)}${s ? " · " + s : ""}`, kRing(n / den * 100, nfIT(n / den * 100, 0) + "%", `${n} su ${den}`));
  const C = A && A.comportamenti ? A.comportamenti.map(c => r(norm(c.frase.replace(/^…/, "… ")), c.numeratore, c.denominatore, norm(c.nota || "").replace(/(\d)\.(\d)%/g, "$1,$2%").replace(/: vedi sezione \d+/, ""))) :
    [r("Aggiunge più volte alla stessa posizione", X.grad, X.all.length), r("Chiude a pezzi, non in una volta", X.pezzi, X.ch.length),
     r("Chiude entro 24 ore", X.brevi, X.ch.length), r("Operazioni short", X.nShort, X.all.length), r("Liquidazioni subite", X.liq, X.all.length)];
  const altre = A && A.sintesi ? [].concat(A.sintesi).slice(3).map(norm) : [];
  const W = A && A.confronto_w32 && A.confronto_w32.riepilogo, WL = { "W3.2 fuori": "Quando il Radar era fuori", contro: "Lato opposto al Radar", "d'accordo": "Stesso lato del Radar" };
  const conf = W ? `<div class="k-list">${W.map(x => kRow("", WL[x.relazione] || E(x.relazione), `${x.operazioni} operazioni · ${x.in_utile} in utile`, `<b class="${cls(x.netto)}">${usdS(x.netto)}</b>`)).join("")}</div><p class="k-note">Solo le sue operazioni su BTC ed ETH, le due monete della strategia del Radar.</p>`
    : `<p class="k-note sg-ph">[testo dall'analisi] Confronto in due frasi: numero di operazioni, durata, uso degli stop.</p>`;
  return `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Comportamenti misurati sulle ${X.all.length} operazioni visibili: quante volte è successo, non cosa farà.</p></section>` +
    (altre.length ? `<section class="k-sec"><h3>In più</h3><ol class="sg-pts" start="4" style="counter-reset:sgp 3">${altre.map(f => `<li><span>${f}</span></li>`).join("")}</ol></section>` : "") +
    `<section class="k-sec"><h3>Comportamenti ricorrenti</h3><div class="k-list">${C.slice(0, 6).join("")}</div></section>` +
    (C.length > 6 ? `<details class="k-det"><summary>Altri ${C.length - 6} comportamenti</summary><div class="k-detB"><div class="k-list">${C.slice(6).join("")}</div></div></details>` : "") +
    `<section class="k-sec"><h3>Quanto tiene le operazioni</h3><div class="k-list">${kRow("", "Chiuse in utile", "durata tipica", `<b>${durF(X.durWin)}</b>`)}${kRow("", "Chiuse in perdita", "durata tipica", `<b>${durF(X.durLos)}</b>`)}</div></section>` +
    `<section class="k-sec"><h3>Rispetto alla strategia del Radar</h3>${conf}</section>` +
    `<p class="k-note">Le durate valgono per il tratto visibile: ${X.all.filter(o => !o.inizio_visibile).length} operazioni erano già aperte il ${dmy(d.copertura_dal)}.</p></div>`;
}

const posRow = (p, X) => { const px = X.pxOf(p.moneta), ch = px && p.ingresso ? (px / p.ingresso - 1) * 100 : null;
  return kRow("", `${E(nm(p.moneta))}${kSide(p.lato)}`, `ingresso ${pxF(p.ingresso)} · ora ${pxF(px)}${ch != null ? ` (${pcF(ch)})` : ""}`,
    `<b class="${cls(p.non_realizzato)}">${usdS(p.non_realizzato)}</b><small>vale ${usdC(p.valore)}</small>`); };
function bPos(d, X) {
  const P = d.posizioni.slice().sort((a, b) => b.valore - a.valore), tot = sum(P, p => p.valore), nS = P.filter(p => p.lato === "short").length, nL = P.length - nS;
  if (!P.length) return card("sgPos", "Cosa ha aperto ora", `<p class="k-ans">Nessuna posizione aperta.</p>`);
  const top = P.slice(0, 3), parts = top.map((p, i) => ({ v: p.valore, c: "s" + (i + 1), t: `${E(nm(p.moneta))} <b>${nfIT(p.valore / tot * 100, 0)}%</b>` }));
  if (P.length > 3) parts.push({ v: tot - sum(top, p => p.valore), c: "s4", t: `altre ${P.length - 3} <b>${nfIT((tot - sum(top, p => p.valore)) / tot * 100, 0)}%</b>` });
  const ans = `${P.length} posizioni${nL ? `: ${nS} short e ${nL} long` : ", tutte short"}: ${usdC(tot)} in tutto, il ${nfIT(tot / d.conto.valore_totale * 100, 0)}% del conto.`;
  return card("sgPos", "Cosa ha aperto ora", `<p class="k-ans">${ans}</p><div class="sg-sub">${stack(parts, "Quote dell'esposizione per moneta")}</div>` +
    `<div class="k-list sg-p6">${P.slice(0, 6).map(p => posRow(p, X)).join("")}</div>` +
    (P.length > 4 ? `<button type="button" class="sg-txt" data-sheet="pos">Tutte le ${P.length} posizioni${ico("chev")}</button>` : ""), "pos");
}
const sPos = (d, X) => { const P = d.posizioni.slice().sort((a, b) => b.valore - a.valore);
  return `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">${P.length} posizioni per ${usdC(d.conto.esposizione)}; guadagno non ancora incassato ${usdS(d.conto.non_realizzato)}.</p></section>` +
    `<section class="k-sec"><div class="k-list">${P.map(p => posRow(p, X)).join("")}</div></section>` +
    `<details class="k-det"><summary>Altri dati</summary><div class="k-detB"><div class="k-list">` +
    kRow("", "Leva effettiva", "esposizione divisa per il valore del conto", `<b>${nfIT(d.conto.leva_effettiva, 2)}×</b>`) +
    kRow("", "Garanzia impegnata", "soldi bloccati per tenere aperte le posizioni", `<b>${usdC(d.conto.margine_usato)}</b>`) +
    `</div><p class="k-note">Prezzo di chiusura forzata: molto lontano per tutte (la più vicina è a ${pcF(Math.min(...P.map(p => (p.prezzo_liq / X.pxOf(p.moneta) - 1) * 100)))} dal prezzo), perché l'esposizione è piccola rispetto al conto.</p></div></details></div>`; };

const ladFx = s => s.pos ? (s.pos.lato === "short" ? "aumenterebbe lo short" : "ridurrebbe il long") : "aprirebbe uno short";
function bOrd(d, X) {
  const Sc = X.scala; if (!Sc.length) return card("sgOrd", "Ordini in attesa", `<p class="k-ans">Nessun ordine in attesa.</p>`);
  const near = Sc[0], allSell = d.ordini.every(o => o.lato === "vende"), allUp = Sc.every(s => s.min == null || s.min > 0);
  const ans = `${d.ordini.length} ordini ${allSell ? "di vendita" : ""}${allUp ? ", tutti sopra il prezzo" : ""}. ${X.nStop ? X.nStop + " di protezione." : "Nessuno stop."}`;
  const stats = `<div class="sg-st">${kStat("Valore degli ordini", usdC(X.ordVal), `su ${Sc.length} monete`)}${kStat("Il più vicino", `${E(nm(near.moneta))} a ${pcF(near.min, near.min < 20 ? 1 : 0)}`, `${usdC(near.valore)} a ${pxF(near.liv[0].prezzo)}`)}</div>`;
  const rows = Sc.slice(0, 6).map(s => `<button type="button" data-sheet="ord" data-m="${E(s.moneta)}" aria-haspopup="dialog" aria-label="${E(nm(s.moneta))}: ${s.liv.length} ordini per ${usdC(s.valore)}, da ${pcF(s.min)} a ${pcF(s.max)} dal prezzo. Apri i livelli">` +
    `<span class="t"><b>${E(nm(s.moneta))}</b><small>${s.liv.length} ${s.liv.length === 1 ? "livello" : "livelli"} · ${ladFx(s)}</small></span>${strip(s)}` +
    `<span class="rv"><b>${usdC(s.valore)}</b><small>da ${pcF(s.min, s.min < 20 ? 1 : 0)}</small></span></button>`).join("");
  const ax = `<div class="sg-ax" aria-hidden="true">${[[10, "+10%"], [100, "+100%"], [1000, "+1.000%"]].map(g => `<span style="left:${LX(g[0]).toFixed(2)}%">${g[1]}</span>`).join("")}</div>`;
  return card("sgOrd", "Ordini in attesa", `<p class="k-ans">${ans}</p>${stats}<div class="sg-sub"><div class="sg-lad">${rows}</div>${ax}</div>` +
    `<p class="k-note">Ogni tacca è un ordine, messa a quanto sta sopra il prezzo di ora: scatta solo se il prezzo sale fin lì.</p>` +
    (Sc.length > 6 ? `<button type="button" class="sg-txt" data-sheet="ord">Tutte le ${Sc.length} monete${ico("chev")}</button>` : ""), "ord", "full");
}
const sOrd = (d, X, m) => `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Ordini inseriti e non ancora eseguiti. Dicono dove venderebbe, non che il prezzo ci arriverà.</p></section>` +
  X.scala.map(s => `<details class="k-det"${s.moneta === m ? " open" : ""}><summary><span>${E(nm(s.moneta))} · ${s.liv.length} ${s.liv.length === 1 ? "livello" : "livelli"} · ${usdC(s.valore)}</span></summary><div class="k-detB">` +
    `<p class="k-note">Prezzo ora ${pxF(s.px)} · ${ladFx(s)}${s.pos ? ` (ora vale ${usdC(s.pos.valore)})` : ""}.</p>` +
    `<div class="sg-tb"><div class="h"><span>Prezzo</span><span>Distanza</span><span>Quantità</span><span>Valore</span></div>${s.liv.map(l => `<div><b>${pxF(l.prezzo)}</b><span>${pcF(l.dist, l.dist < 20 ? 1 : 0)}</span><span>${qtyF(l.quantita)}</span><span>${usdC(l.valore)}</span></div>`).join("")}</div></div></details>`).join("") +
  `<p class="k-note">Si vedono solo gli ordini in attesa adesso, non quelli inseriti e poi cancellati. Prezzi letti il ${dm(S.pxAt || d.aggiornato_il)}.</p></div>`;

// operazioni: filtri, ordine, righe ad accordion
const opKey = o => o.stato === "aperta" ? (o.eventi && o.eventi.length ? o.eventi[o.eventi.length - 1][0] * 1e3 : 0) : Date.parse(o.chiusa_il);
const opVal = o => o.stato === "aperta" ? o.netto_con_aperto : o.netto;
function opsList(X) {
  let L = X.all.filter(o => (S.lato === "tutti" || o.lato === S.lato) && (S.esito === "tutte" || (S.esito === "aperte" ? o.stato === "aperta" : o.stato === "chiusa" && (S.esito === "utile" ? o.netto > 0 : o.netto <= 0))));
  return L.sort(S.ord === "data" ? (a, b) => opKey(b) - opKey(a) : (a, b) => Math.abs(opVal(b)) - Math.abs(opVal(a)));
}
function opBody(o, d) {
  const cost = (o.funding || 0) - (o.commissioni || 0), ap = o.stato === "aperta";
  const pills = [!o.inizio_visibile ? kPill("inizio non visibile") : "", o.liquidazione ? kPill("chiusura forzata", "warn") : "", o.regolamento ? kPill("chiusa d'ufficio") : "", o.eventi_fusi ? kPill("movimenti raggruppati") : ""].join("");
  const T = { a: "apre", "+": "aggiunge", "-": "riduce", c: "chiude" };
  return (pills ? `<div class="k-pills">${pills}</div>` : "") + `<div class="sg-opS">` +
    kStat("Ingresso medio", pxF(o.prezzo_ingresso), o.ingresso_stimato ? "ricavato" : "") +
    kStat(ap ? "Uscite finora" : "Uscita media", o.prezzo_uscita ? pxF(o.prezzo_uscita) : "–", `${o.n_aggiunte} aggiunte · ${o.n_riduzioni} riduzioni`) +
    kStat("Dimensione massima", usdC(o.max_usd), o.netto_pct != null ? `risultato ${pcF(o.netto_pct, 1)} su questa` : "") +
    kStat("Commissioni e interessi", usdS(cost), ap ? `ancora aperto ${usdS(o.non_realizzato || 0)}` : "già nel risultato") + `</div>` + timeline(o) +
    (o.eventi && o.eventi.length ? `<details class="k-det"><summary>Tutti i movimenti (${o.eventi.length})</summary><div class="k-detB"><div class="sg-ev">${o.eventi.map(e => `<div><span>${dmy(e[0] * 1e3)}</span><span>${T[e[1]]} ${qtyF(e[2])}</span><span>a ${pxF(e[3])}</span></div>`).join("")}</div></div></details>` : "");
}
function opsHtml(d, X) {
  const L = opsList(X), shown = L.slice(0, S.n);
  const rows = shown.map(o => { const ap = o.stato === "aperta", v = opVal(o), open = S.open === o.id, vis = o.inizio_visibile;
    const when = ap ? (o.aperta_il ? `${vis ? "dal" : "da prima del"} ${dmy(o.aperta_il)} · aperta` : `da prima del ${dmy(d.copertura_dal)} · aperta`) : `${dm(o.aperta_il)} → ${dmy(o.chiusa_il)} · ${durF(o.durata_ore)}`;
    return `<div class="sg-op"><button type="button" class="sg-opH" data-op="${E(o.id)}" aria-expanded="${open}"><span class="t"><b>${E(nm(o.moneta))}${kSide(o.lato)}</b><small>${when}</small></span>` +
      `<span class="rv"><b class="${cls(v)}">${usdS(v)}</b><small>${ap ? "con la parte aperta" : "netto"}</small></span>${ico("chev")}</button>${open ? `<div class="sg-opB">${opBody(o, d)}</div>` : ""}</div>`; }).join("");
  return `<div class="sg-ops">${rows || `<p class="k-note">Nessuna operazione con questi filtri.</p>`}</div>` +
    (L.length > S.n ? `<div class="sg-more"><button type="button" class="sg-txt" data-more="1">Mostra altre ${Math.min(20, L.length - S.n)} (${L.length - S.n} restanti)</button></div>` : "");
}
function bOps(d, X) {
  const seg = (k, opts, lab) => `<div class="seg${opts.length > 3 ? " scroll" : ""}" role="radiogroup" aria-label="${lab}" data-seg="${k}">${opts.map(([v, t]) => `<button type="button" data-k="${v}" aria-checked="${S[k] === v}">${t}</button>`).join("")}</div>`;
  const nA = X.ap.length;
  return card("sgOps", "Operazioni", `<p class="k-ans">${X.all.length} operazioni dal ${dmy(d.copertura_dal)}: ${X.ch.length} chiuse (${X.win.length} in utile) e ${nA} aperte.</p>` +
    `<div class="sg-flt">${seg("lato", [["tutti", "Tutti i lati"], ["long", "Long"], ["short", "Short"]], "Lato")}${seg("esito", [["tutte", "Tutte"], ["utile", "In utile"], ["perdita", "In perdita"], ["aperte", "Aperte"]], "Esito")}` +
    `<button type="button" class="sg-txt" data-ord="1" id="sgOrdB" style="margin:0">Ordine: ${S.ord === "data" ? "più recenti" : "più grandi"}</button></div><div id="sgOpsL">${opsHtml(d, X)}</div>`, "", "full");
}

function resHtml(d, X) {
  if (S.res === "mese") return monthBars(X.mm);
  if (S.res === "moneta") { const P = X.perMoneta, best = P.slice(0, 5), worst = P.slice(-3).filter(p => p.netto < 0 && !best.includes(p));
    return hBars(best.concat(worst).map(p => ({ t: E(nm(p.moneta)), v: p.netto }))) + `<p class="k-note">Le 5 monete migliori e le 3 peggiori su ${P.length}.</p>`; }
  return `<div class="k-list">${X.perLato.map(l => kRow("", kSide(l.lato), `${l.n} chiuse · ${l.w} in utile (${l.n ? nfIT(l.w / l.n * 100, 0) : 0}%)`, `<b class="${cls(l.netto)}">${usdS(l.netto)}</b>`)).join("")}</div>`;
}
function bRes(d, X) {
  const t = X.top3, rest = X.netCh - sum(t, o => o.netto), q1 = t[0].netto / X.netCh * 100;
  const parts = [{ v: t[0].netto, c: "pos", t: `${E(nm(t[0].moneta))} ${t[0].lato} <b>${usdS(t[0].netto)}</b>` }, { v: t[1].netto + t[2].netto, c: "pos2", t: `2ª e 3ª <b>${usdS(t[1].netto + t[2].netto)}</b>` },
    { v: rest, c: rest < 0 ? "neg" : "s4", t: `le altre ${X.ch.length - 3} <b>${usdS(rest)}</b>` }];
  return card("sgRes", "Da dove viene il risultato", `<p class="k-ans">Una sola operazione, lo ${t[0].lato} su ${E(nm(t[0].moneta))}, vale ${/^(8|11(\D|$))/.test(String(Math.round(q1))) ? "l'" : "il "}${nfIT(q1, 0)}% del risultato chiuso (${usdS(X.netCh)}).</p>` +
    `<div class="sg-sub">${stack(parts, "Quota delle operazioni migliori sul risultato chiuso")}</div>` +
    `<div class="seg" role="radiogroup" aria-label="Risultato diviso per" data-seg="res">${[["mese", "Per mese"], ["moneta", "Per moneta"], ["lato", "Per lato"]].map(([k, x]) => `<button type="button" data-k="${k}" aria-checked="${S.res === k}">${x}</button>`).join("")}</div>` +
    `<div id="sgResB">${resHtml(d, X)}</div>`, "res");
}
const sRes = (d, X) => `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Risultato netto delle ${X.ch.length} operazioni chiuse: ${usdS(X.netCh)}, già tolte commissioni e interessi.</p></section>` +
  `<section class="k-sec"><h3>Le 5 migliori</h3><div class="k-list">${X.sorted.slice(0, 5).map(o => kRow("", `${E(nm(o.moneta))}${kSide(o.lato)}`, `${dm(o.aperta_il)} → ${dmy(o.chiusa_il)}`, `<b class="pos">${usdS(o.netto)}</b>`)).join("")}</div></section>` +
  `<section class="k-sec"><h3>Le 5 peggiori</h3><div class="k-list">${X.sorted.slice(-5).reverse().map(o => kRow("", `${E(nm(o.moneta))}${kSide(o.lato)}`, `${dm(o.aperta_il)} → ${dmy(o.chiusa_il)}`, `<b class="neg">${usdS(o.netto)}</b>`)).join("")}</div></section>` +
  `<details class="k-det"><summary>Mese per mese</summary><div class="k-detB"><div class="k-list">${X.mm.slice().reverse().map(m => kRow("", `${MESI[+m.k.slice(5, 7) - 1]} ${m.k.slice(0, 4)}`, `${m.n} chiuse`, `<b class="${cls(m.netto)}">${usdS(m.netto)}</b>`)).join("")}</div></div></details>` +
  `<details class="k-det"><summary>Tutte le monete (${X.perMoneta.length})</summary><div class="k-detB"><div class="k-list">${X.perMoneta.map(p => kRow("", E(nm(p.moneta)), `${p.n} chiuse · ${p.w} in utile`, `<b class="${cls(p.netto)}">${usdS(p.netto)}</b>`)).join("")}</div></div></details>` +
  `<p class="k-note">Con le operazioni ancora aperte il risultato visibile è ${usdS(X.visibile)} (già incassato ${usdS(X.realizzato)}).</p></div>`;

const FLT = { deposit: "Deposito", withdraw: "Prelievo", send: "Invio", internalTransfer: "Trasferimento", spotTransfer: "Trasferimento" };
const flRow = v => kRow("", `${FLT[v.tipo] || v.tipo}${v.controparte ? ` · ${v.controparte.length > 12 ? short(v.controparte) : E(v.controparte)}` : ""}`, dmy(v.t), `<b>${usdS(v.usd)}</b>`);
function bFlu(d) {
  const F = d.flussi, V = F.voci.filter(v => v.classe === "esterno" && v.usd), t0 = V[0].t, t1 = d.aggiornato_ms, mx = Math.max(...V.map(v => Math.abs(v.usd)));
  const net = F.depositi + F.prelievi;
  const bars = `<div class="sg-fl" role="img" aria-label="Depositi e prelievi nel tempo"><span class="z"></span>${V.map(v => `<i class="${v.usd > 0 ? "in" : "out"}" style="left:${((v.t - t0) / (t1 - t0) * 100).toFixed(2)}%;height:${(Math.abs(v.usd) / mx * 48).toFixed(1)}%" title="${dmy(v.t)}: ${usdS(v.usd)}"></i>`).join("")}</div>` +
    `<div class="sg-x"><span>${dmy(t0)}</span><span>${dmy(t1)}</span></div><div class="k-legend"><span><i class="in"></i>versa</span><span><i class="out"></i>ritira</span></div>`;
  return card("sgFlu", "Depositi e prelievi", `<p class="k-ans">Ha ritirato ${net < 0 ? "più" : "meno"} di quanto ha versato: ${usdS(net)}.</p>` +
    `<div class="sg-st">${kStat("Versato", usdS(F.depositi), V.filter(v => v.usd > 0).length + " volte")}${kStat("Ritirato", usdS(F.prelievi), V.filter(v => v.usd < 0).length + " volte")}</div><div class="sg-sub">${bars}</div>` +
    `<p class="k-note">Ultimo movimento: ${(FLT[V[V.length - 1].tipo] || "").toLowerCase()} di ${usdC(V[V.length - 1].usd)} il ${dmy(V[V.length - 1].t)}. I soldi usciti non sono una perdita: sono separati dal risultato.</p>`, "flu");
}
const sFlu = d => { const V = d.flussi.voci.filter(v => v.classe === "esterno" && v.usd).slice().reverse();
  return `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">${V.length} movimenti di soldi da e verso l'esterno, dal ${dmy(V[V.length - 1].t)}.</p></section><section class="k-sec"><div class="k-list">${V.map(flRow).join("")}</div></section>` +
    `<p class="k-note">Non si vede che cosa succede ai soldi una volta usciti da Hyperliquid, né se gli indirizzi di arrivo sono dello stesso proprietario.</p></div>`; };

function bLim(d, X) {
  const A = d._analisi, full = A && A.limiti ? [].concat(A.limiti) : null;
  const L = full ? full.map(t => { const i = t.indexOf(": "), h = i > 0 && i < 60 ? t.slice(0, i) : "", b = (h ? t.slice(i + 2) : t).split(/(?<=[.!?]) /)[0]; return (h ? `<b>${norm(h)}</b>: ` : "") + norm(b); }) : [
    `Prima del ${dmy(d.copertura_dal)} non si vede nulla: circa un terzo dell'attività del conto resta fuori.`,
    `${X.all.filter(o => !o.inizio_visibile).length} operazioni erano già aperte a quella data: inizio, durata e dimensione valgono solo per il tratto visibile.`,
    `Si vedono solo i contratti su Hyperliquid: niente di ciò che fa su altri conti o fuori dalla piattaforma.`,
    `Degli ordini si vedono quelli in attesa adesso, non quelli inseriti e poi cancellati.`,
    `Chi viene scelto perché ha guadagnato sembra sempre bravo: un wallet solo non è una prova di metodo.`];
  return card("sgLim", "Cosa non si vede", `<ul class="sg-lim">${L.map(x => `<li>${x}</li>`).join("")}</ul>`, full ? "lim" : "");
}
const sLim = d => `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Quello che questi dati non possono dire.</p></section><ul class="sg-lim">${[].concat(d._analisi.limiti).map(t => `<li>${norm(t)}</li>`).join("")}</ul></div>`;

// ---- elenco, scheda, eventi
function listHtml() {
  const rows = S.list.map(w => { const d = S.D[w.indirizzo], X = d && d._X;
    if (!d) return `<button type="button" class="sg-w" data-w="${w.indirizzo}"><span class="n">${E(w.nome)} <code>${short(w.indirizzo)}</code></span><small>caricamento…</small></button>`;
    return `<button type="button" class="sg-w" data-w="${w.indirizzo}" aria-current="${S.addr === w.indirizzo}"><span class="n">${E(w.nome)} <code>${short(w.indirizzo)}</code></span>` +
      `<span class="v">${usdC(d.conto.valore_totale)}</span><small>${X.ap.length} posizioni aperte · ${d.ordini.length} ordini in attesa</small>` +
      `<span class="r">${kSpark(d.serie.conto.map(r => r[2]), { w: 84, h: 32, label: "Risultato del conto nel tempo" })}<small class="${cls(X.visibile)}" style="font-weight:650">${usdS(X.visibile)}</small></span></button>`; });
  for (let i = S.list.length; i < 3; i++) rows.push(`<div class="sg-w ph" aria-disabled="true"><span class="n">Wallet ${i + 1}</span><span class="v">In arrivo</span><small>scelto fra i wallet simili</small><span class="r">${kPill("in arrivo")}</span></div>`);
  return rows.join("");
}
function detHtml() {
  const d = S.D[S.addr]; if (!d) return `<p class="k-note">Caricamento del wallet…</p>`;
  const X = d._X, back = `<button type="button" class="sg-back" data-back="1">${ico("chev")}Wallet seguiti</button>`;
  if (VAR === "A") return back + warn(d) + `<div class="sg-grid">${bHead(d, X, true)}${bMetodo(d, X)}${bPos(d, X)}${bOrd(d, X)}${bOps(d, X)}${bRes(d, X)}${bFlu(d)}<div class="full">${bLim(d, X)}</div></div>`;
  const tabs = `<div class="sg-bar"><div class="seg" role="tablist" aria-label="Viste del wallet" data-seg="tab">${[["ora", "Ora"], ["ops", "Operazioni"], ["met", "Metodo"]].map(([k, t]) => `<button type="button" role="tab" data-k="${k}" aria-selected="${S.tab === k}">${t}</button>`).join("")}</div></div>`;
  const body = S.tab === "ora" ? bPos(d, X) + bChart(d).replace('sg-card full"', 'sg-card"') + bOrd(d, X) : S.tab === "ops" ? bOps(d, X) + bRes(d, X) + bFlu(d) : bMetodo(d, X) + bLim(d, X);
  return back + warn(d) + `<div class="sg-grid">${bHead(d, X, false)}</div>${tabs}<div class="sg-grid" role="tabpanel">${body}</div>`;
}
const draw = () => { root.querySelector("#sgList").innerHTML = listHtml(); root.querySelector("#sgDet").innerHTML = S.addr ? detHtml() : ""; root.dataset.open = S.open1 ? "1" : "0"; };
async function load(a) {
  if (S.D[a]) return S.D[a];
  const d = await get(a + ".json"); try { d._analisi = await get("analisi_" + a.slice(2, 6) + ".json"); } catch (_) { d._analisi = null; }
  d._X = derive(d); S.D[a] = d; return d;
}
async function pick(a, open) { S.addr = a; S.open1 = open; S.open = null; S.n = 8; draw(); await load(a); draw(); if (open) window.scrollTo(0, 0); }

root.addEventListener("click", e => {
  const d = S.D[S.addr], X = d && d._X, q = s => e.target.closest(s);
  let b;
  if ((b = q("[data-w]"))) return void pick(b.dataset.w, true);
  if (q("[data-back]")) { S.open1 = false; draw(); return; }
  if (!d) return;
  if ((b = q("[data-sheet]"))) { const k = b.dataset.sheet;
    const M = { metodo: ["Il suo metodo", sMetodo], pos: ["Posizioni aperte", sPos], ord: ["Ordini in attesa", (d, X) => sOrd(d, X, b.dataset.m)], res: ["Da dove viene il risultato", sRes], flu: ["Depositi e prelievi", sFlu], lim: ["Cosa non si vede", sLim] }[k];
    if (M) kSheet(M[0], M[1](d, X)); return; }
  if ((b = q(".seg button[data-k]"))) { const g = b.parentNode, k = g.dataset.seg; if (!k) return; S[k] = b.dataset.k;
    if (k === "tab") return draw();
    g.querySelectorAll("button").forEach(x => x.setAttribute("aria-checked", String(x === b)));
    if (k === "chart") root.querySelector("#sgChart").innerHTML = chartHtml(d);
    else if (k === "res") root.querySelector("#sgResB").innerHTML = resHtml(d, X);
    else { S.n = 8; root.querySelector("#sgOpsL").innerHTML = opsHtml(d, X); }
    return; }
  if ((b = q("[data-op]"))) { S.open = S.open === b.dataset.op ? null : b.dataset.op; root.querySelector("#sgOpsL").innerHTML = opsHtml(d, X);
    const n = root.querySelector(`[data-op="${CSS.escape(S.open || b.dataset.op)}"]`); n && n.focus({ preventScroll: true }); return; }
  if (q("[data-more]")) { S.n += 20; root.querySelector("#sgOpsL").innerHTML = opsHtml(d, X); return; }
  if (q("[data-ord]")) { S.ord = S.ord === "data" ? "valore" : "data"; S.n = 8; root.querySelector("#sgOrdB").textContent = "Ordine: " + (S.ord === "data" ? "più recenti" : "più grandi"); root.querySelector("#sgOpsL").innerHTML = opsHtml(d, X); }
});

(async () => {
  root.innerHTML = `<div class="sg-top"><span class="cap">Hyperliquid</span><h1>Wallet seguiti</h1><p class="sg-warn">${ico("warn")}<span>Contesto, non segnale: si guarda come operano, non si copiano.</span></p></div><div class="sg-ws" id="sgList"></div><div id="sgDet"></div>`;
  try { const P = await get("prezzi.json"); S.px = P.prezzi || {}; S.pxAt = P.letto_il; } catch (_) {}
  S.list = await get("elenco.json"); draw();
  const h = new URLSearchParams(location.search), first = S.list[0] && S.list[0].indirizzo;
  if (first) await pick(first, h.get("vista") !== "elenco" && (h.has("w") || matchMedia("(min-width:900px)").matches));
  if (h.get("tab")) { S.tab = h.get("tab"); draw(); }
  window.SG = S; document.documentElement.dataset.ready = "1";
})().catch(err => { root.innerHTML = `<p class="k-note">Dati non disponibili: ${E(err.message)}</p>`; document.documentElement.dataset.ready = "err"; });
})();
