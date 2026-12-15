// ============ WALLET SEGUITI (sezione #seguiti) ============
// File a parte: radar/dashboard.py lo pubblica come site/seguiti.js (con il CSS di radar/pages/seguiti.css davanti) e il template lo
// scarica alla prima apertura di #seguiti (sgLoad). Dati in site/seguiti/: elenco.json (wallet + riepilogo), <indirizzo>.json
// (radar/seguiti.py, ogni ora), se c'è, analisi_<indirizzo>.json (research/wallet_seguiti/analisi.py, descrizione con data) e, se c'è,
// validita.json (radar/seguiti_check.py: stato giornaliero di ogni wallet con il motivo, proposte di sostituzione).
// Tre viste: Ora · Operazioni · Metodo. Si descrive il comportamento del wallet: nessuna indicazione operativa.
// Dipende dai componenti k- del template: kStat kPill kSpark kRing kSide kRow kSheet nfIT.
(() => {
const BASE = "seguiti/";
const root = document.getElementById("v-seguiti");
if (!root || root.dataset.sg) return;
root.dataset.sg = "1";
const S = { V: null, list: [], addr: null, D: {}, tab: "ora", lato: "tutti", esito: "tutte", ord: "data", n: 8, open: null, chart: "conto", res: "mese" };
const E = t => String(t == null ? "" : t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const ico = n => `<svg aria-hidden="true"><use href="#i-${n}"/></svg>`;

// ---- formati: dollari, prezzi, date, durate
const sgn = x => x > 0 ? "+" : x < 0 ? "−" : "";
const usdC = x => { const a = Math.abs(x || 0); return a >= 1e6 ? "$" + nfIT(a / 1e6, 2) + " M" : "$" + nfIT(Math.round(a)); };   // $2,64 M · $98.629
const usdN = x => (x < 0 ? "−" : "") + usdC(x), usdS = x => (Math.round(x || 0) ? sgn(x) : "") + usdC(x);
const cls = x => x > 0 ? "pos" : x < 0 ? "neg" : "";
const pxF = x => { if (x == null || !isFinite(x)) return "–"; const a = Math.abs(x); if (a >= 1000) return nfIT(x, 0); if (a >= 100) return nfIT(x, 1); if (a >= 1) return nfIT(x, 2);
  if (!a) return "0"; return nfIT(x, Math.min(8, 2 - Math.floor(Math.log10(a)))); };
const qtyF = x => { const a = Math.abs(x); return a >= 1e6 ? nfIT(a / 1e6, 2) + " M" : a >= 100 ? nfIT(a, 0) : nfIT(a, a >= 1 ? 2 : 4); };
const pcF = (x, d = 0) => x == null || !isFinite(x) ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + nfIT(Math.abs(x), d) + "%";
const pcD = x => pcF(x, Math.abs(x) < 20 ? 1 : 0);
const dT = v => new Date(typeof v === "number" ? v : Date.parse(v));
const dmy = v => { const t = dT(v); return isNaN(t) ? "–" : t.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", year: "2-digit", timeZone: "UTC" }); };
const dm = v => { const t = dT(v); return isNaN(t) ? "–" : t.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", timeZone: "UTC" }); };
// apertura → chiusura: anno anche sull'apertura se cade in un altro anno (19/12/25 → 17/11/26, non «19/12 → 17/11/26»)
const span = (a, b) => `${dT(a).getUTCFullYear() !== dT(b).getUTCFullYear() ? dmy(a) : dm(a)} → ${dmy(b)}`;
const dmY = v => dmy(v).replace(/\/(\d\d)$/, "/20$1");
const hm = v => { const t = dT(v); return isNaN(t) ? "–" : t.toISOString().slice(11, 16); };
const durF = h => h == null ? "–" : h < 1 ? "meno di 1 ora" : h < 48 ? Math.round(h) + " ore" : Math.round(h / 24) + " giorni";
const median = a => { const s = a.filter(x => x != null && isFinite(x)).sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : null; };
// plurale: pl(1, "volta", "volte") → "1 volta"; pl(3, …) → "3 volte" (05/12/2026: «1 aperte», «1 volte»)
const pl = (n, uno, piu) => `${nfIT(n)} ${n === 1 ? uno : piu}`;
const sum = (a, f) => a.reduce((s, x) => s + (f(x) || 0), 0);
const pct = (a, b) => b ? a / b * 100 : 0;
const NAMES = { "xyz:SILVER": "Argento", "xyz:GOLD": "Oro", "xyz:SP500": "S&P 500", "xyz:BRENTOIL": "Petrolio Brent", "xyz:CL": "Petrolio WTI", "xyz:XYZ100": "Nasdaq 100" };
const nm = m => NAMES[m] || String(m).replace(/^[a-z]+:/, "").replace(/^k(?=[A-Z])/, "");
const norm = t => E(t).replace(/([+−-]?)(\d[\d.,]*) M\$/g, "$1$$$2 M").replace(/([+−-]?)(\d[\d.]*(?:,\d+)?) \$/g, "$1$$$2");
const short = a => a.slice(0, 6) + "…" + a.slice(-4);
const MESI = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"];
const get = async u => { const r = await fetch(BASE + u, { cache: "no-cache" }); if (!r.ok) throw new Error(u + " HTTP " + r.status); return r.json(); };
const CF = { liquidazione: ["liquidata", "warn"], regolamento: ["chiusa d'ufficio: contratto ritirato"], incerta: ["chiusura forzata incerta", "warn"] };

// ---- cosa farebbe un ordine in attesa se eseguito (campo `azione` di radar/seguiti.py, azioni_ordini): etichetta, freccia, colore
// (l = verso long, s = verso short, n = riduce o chiude). Testo sempre presente, il colore aiuta soltanto
const AZ = { apre_long: ["Apre long", "↑", "l"], aumenta_long: ["Aumenta long", "↑", "l"], riduce_long: ["Riduce long", "−", "n"], chiude_long: ["Chiude long", "×", "n"],
  chiude_long_apre_short: ["Chiude long e apre short", "⇅", "s"], apre_short: ["Apre short", "↓", "s"], aumenta_short: ["Aumenta short", "↓", "s"],
  riduce_short: ["Riduce short", "−", "n"], chiude_short: ["Chiude short", "×", "n"], chiude_short_apre_long: ["Chiude short e apre long", "⇅", "l"], nessun_effetto: ["Nessun effetto", "·", "n"] };
const RUOLO = { stop_loss: ["Stop loss", "sl"], take_profit: ["Take profit", "tp"] };
// dati senza `azione` (file scritti prima del 15/12/2026): ogni ordine letto da solo rispetto alla posizione di ora
const azDi = (o, p) => { const m = p ? p.monete : 0, sg = o.lato === "compra" ? 1 : -1;
  if (!m) return o.riduce_solo ? "nessun_effetto" : sg > 0 ? "apre_long" : "apre_short";
  const lp = m > 0 ? "long" : "short"; if (m * sg > 0) return o.riduce_solo ? "nessun_effetto" : "aumenta_" + lp;
  return o.quantita && o.quantita < Math.abs(m) ? "riduce_" + lp : o.riduce_solo || o.quantita === Math.abs(m) ? "chiude_" + lp : `chiude_${lp}_apre_${lp === "long" ? "short" : "long"}`; };
const azB = (a, n) => { const z = AZ[a] || AZ.nessun_effetto; return `<span class="sg-az ${z[2]}"><b aria-hidden="true">${z[1]}</b>${z[0]}${n ? ` <i>×${nfIT(n)}</i>` : ""}</span>`; };
const ruoloB = r => RUOLO[r] ? `<span class="sg-rl ${RUOLO[r][1]}">${RUOLO[r][0]}</span>` : "";

// ---- numeri ricavati dal JSON del wallet (radar/seguiti.py). Le operazioni "polvere" (sotto 100 $ di esposizione massima, residui di
// inversioni) restano nelle somme ma non nei conteggi né nell'elenco
function derive(d) {
  const allC = d.operazioni.chiuse || [], ch = allC.filter(o => !o.polvere), ap = (d.operazioni.aperte || []).filter(o => !o.polvere), all = ch.concat(ap);
  const t0 = Date.parse(d.copertura_dal), t1 = d.aggiornato_ms, mesi = Math.max((t1 - t0) / (30.44 * 864e5), 1 / 30);
  const win = ch.filter(o => o.netto > 0), los = ch.filter(o => o.netto <= 0);
  const netCh = sum(allC, o => o.netto), sorted = ch.slice().sort((a, b) => b.netto - a.netto), top3 = sorted.slice(0, 3);
  const perMese = {}; allC.forEach(o => { const k = o.chiusa_il.slice(0, 7); (perMese[k] = perMese[k] || { k, netto: 0, n: 0 }).netto += o.netto; if (!o.polvere) perMese[k].n++; });
  const mm = []; for (let t = new Date(Date.UTC(+d.copertura_dal.slice(0, 4), +d.copertura_dal.slice(5, 7) - 1, 1)); t <= t1; t.setUTCMonth(t.getUTCMonth() + 1)) {
    const k = t.toISOString().slice(0, 7); mm.push(perMese[k] || { k, netto: 0, n: 0 }); }
  const pc = {}; ch.forEach(o => { const c = pc[o.moneta] = pc[o.moneta] || { moneta: o.moneta, netto: 0, n: 0, w: 0 }; c.netto += o.netto; c.n++; if (o.netto > 0) c.w++; });
  const perMoneta = Object.values(pc).sort((a, b) => b.netto - a.netto);
  const perLato = ["long", "short"].map(l => { const x = ch.filter(o => o.lato === l); return { lato: l, n: x.length, w: x.filter(o => o.netto > 0).length, netto: sum(x, o => o.netto), aperte: ap.filter(o => o.lato === l).length }; });
  // prezzi di ora: d.prezzi (tutte le monete con posizioni o ordini), poi prezzo_ora degli ordini, poi valore/quantità della posizione
  const pos = {}; (d.posizioni || []).forEach(p => { pos[p.moneta] = p; });
  const PX = Object.assign({}, d.prezzi || {}); (d.ordini || []).forEach(o => { if (o.prezzo_ora && !PX[o.moneta]) PX[o.moneta] = o.prezzo_ora; });
  const pxOf = m => PX[m] || (pos[m] && Math.abs(pos[m].monete) ? pos[m].valore / Math.abs(pos[m].monete) : null);
  // scala degli ordini per moneta: livelli con distanza % dal prezzo di ora (positiva = sopra)
  const sc = {}; (d.ordini || []).forEach(o => { (sc[o.moneta] = sc[o.moneta] || []).push(o); });
  const scala = Object.entries(sc).map(([moneta, L]) => { const px = pxOf(moneta);
    const liv = L.map(o => ({ prezzo: o.prezzo, quantita: o.quantita, valore: o.valore, lato: o.lato, tipo: o.tipo, rs: !!o.riduce_solo,
      az: o.azione || azDi(o, pos[moneta]), ruolo: o.ruolo || null, quota: o.quota_posizione_pct ?? null, dopo: o.posizione_dopo ?? null,
      dist: o.distanza_pct != null ? o.distanza_pct : px && o.prezzo ? (o.prezzo / px - 1) * 100 : null })).sort((a, b) => Math.abs(a.dist ?? 1e9) - Math.abs(b.dist ?? 1e9));
    const ds = liv.map(l => l.dist).filter(x => x != null).map(Math.abs);
    return { moneta, px, liv, valore: sum(liv, l => l.valore), d0: liv[0].dist, min: ds.length ? Math.min(...ds) : null, max: ds.length ? Math.max(...ds) : null, pos: pos[moneta] || null }; })
    .sort((a, b) => (a.min == null ? 1e9 : a.min) - (b.min == null ? 1e9 : b.min));
  const ord = d.ordini || [], nStop = ord.filter(o => o.riduce_solo || o.tipo !== "limite").length;
  const vis = all.filter(o => o.inizio_visibile), sto = (d.quadratura || {}).storia_conto;
  return { ch, ap, all, mesi, win, los, netCh, top3, sorted, mm, perMoneta, perLato, scala, nStop, pxOf,
    nVende: ord.filter(o => o.lato === "vende").length, nCompra: ord.filter(o => o.lato === "compra").length,
    opMese: vis.length / mesi, durMed: median(ch.map(o => o.durata_ore)), durWin: median(win.map(o => o.durata_ore)), durLos: median(los.map(o => o.durata_ore)),
    aggMed: median(all.map(o => o.n_aggiunte)), nShort: all.filter(o => o.lato === "short").length,
    grad: all.filter(o => o.n_aggiunte >= 2).length, pezzi: ch.filter(o => o.n_riduzioni >= 2).length, brevi: ch.filter(o => o.durata_ore < 24).length,
    liq: all.filter(o => o.chiusura_forzata === "liquidazione").length, ordVal: sum(ord, o => o.valore),
    visibile: sto ? sto.ricostruito_con_aperto : netCh + sum(ap, o => o.netto_con_aperto),
    realizzato: sto ? sto.ricostruito_netto : netCh + sum(ap, o => o.netto) };
}

// ---- grafici (SVG/CSS a mano)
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
function hBars(rows) {   // barre orizzontali con lo zero in comune (positivi a destra, negativi a sinistra)
  const mx = Math.max(...rows.map(r => r.v), 0), mn = Math.min(...rows.map(r => r.v), 0), sp = mx - mn || 1, z = -mn / sp * 100;
  return `<div class="sg-hb">${rows.map(r => { const w = Math.abs(r.v) / sp * 100, l = r.v >= 0 ? z : z - w;
    return `<div><span class="nm">${r.t}</span><span class="tr"><i class="${cls(r.v) || "pos"}" style="left:${l.toFixed(2)}%;width:${w.toFixed(2)}%"></i>${mn < 0 ? `<i class="z" style="left:${z.toFixed(2)}%"></i>` : ""}</span><span class="vv ${cls(r.v)}">${usdS(r.v)}</span></div>`; }).join("")}</div>`;
}
function monthBars(mm) {   // barre per mese (verde/rosso = risultato)
  const mx = Math.max(...mm.map(m => m.netto), 0), mn = Math.min(...mm.map(m => m.netto), 0), sp = mx - mn || 1, z = mx / sp * 100;
  const best = mm.reduce((a, b) => b.netto > a.netto ? b : a), neg = mm.filter(m => m.netto < 0), worst = neg.length ? neg.reduce((a, b) => b.netto < a.netto ? b : a) : null;
  const lab = m => `${MESI[+m.k.slice(5, 7) - 1]} ${m.k.slice(2, 4)}`;
  return `<div class="sg-mon"><div class="sg-capL"><span>migliore: <b class="${cls(best.netto)}">${usdS(best.netto)}</b> (${lab(best)})</span><span>${worst ? `peggiore: <b class="neg">${usdS(worst.netto)}</b> (${lab(worst)})` : "nessun mese in perdita"}</span></div>` +
    `<div class="sg-monB" role="img" aria-label="Risultato delle operazioni chiuse, mese per mese">${mm.map(m => { const h = Math.abs(m.netto) / sp * 100;
      return `<div title="${lab(m)}: ${usdS(m.netto)}"><i class="${m.netto >= 0 ? "pos" : "neg"}" style="${m.netto >= 0 ? `bottom:${(100 - z).toFixed(2)}%` : `top:${z.toFixed(2)}%`};height:${h.toFixed(2)}%"></i><span class="z" style="top:${z.toFixed(2)}%"></span></div>`; }).join("")}</div>` +
    `<div class="sg-monX" aria-hidden="true">${mm.map(m => `<b>${MESI[+m.k.slice(5, 7) - 1][0].toUpperCase()}</b>`).join("")}</div>` +
    `<div class="sg-x"><span>${lab(mm[0])}</span><span>${lab(mm[mm.length - 1])}</span></div></div>`;
}
// asse della scala degli ordini: distanza dal prezzo di ora (in valore assoluto), logaritmica da 5% a 2.000%
const LX = d => Math.max(0, Math.min(100, (Math.log10(Math.max(Math.abs(d), 5)) - Math.log10(5)) / (Math.log10(2000) - Math.log10(5)) * 100));
const strip = s => `<span class="sg-strip" aria-hidden="true">${[10, 100, 1000].map(g => `<i class="g" style="left:${LX(g).toFixed(2)}%"></i>`).join("")}` +
  (s.min != null ? `<i class="bd" style="left:${LX(s.min).toFixed(2)}%;width:${Math.max(.6, LX(s.max) - LX(s.min)).toFixed(2)}%"></i>` : "") +
  `${s.liv.filter(l => l.dist != null).map(l => `<i class="lv ${AZ[l.az] ? AZ[l.az][2] : "n"}" style="left:${LX(l.dist).toFixed(2)}%"></i>`).join("")}</span>`;
// linea del tempo dei movimenti di un'operazione: movimenti in sequenza (non in scala di tempo), prezzo sopra e dimensione sotto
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
    `<div class="sg-x"><span>${dmy(ev[0][0] * 1e3)}</span><span>${n} movimenti in sequenza</span><span>${dmy(ev[n - 1][0] * 1e3)}</span></div>` +
    `<div class="k-legend"><span><i class="sg-m a"></i>apre</span><span><i class="sg-m p"></i>aggiunge</span><span><i class="sg-m r"></i>riduce</span><span><i class="sg-m c"></i>chiude</span><span><i class="dash"></i>ingresso medio</span></div></div>`;
}

// ---- blocchi della scheda (ognuno è una k-card)
const card = (id, title, body, more, extra) => `<section class="k-card sg-card${extra ? " " + extra : ""}" id="${id}" aria-labelledby="${id}H"><header><h2 class="k-h" id="${id}H">${title}</h2>` +
  (more ? `<button type="button" class="k-more" data-sheet="${more}" aria-haspopup="dialog">Dettagli${ico("chev")}</button>` : "") + `</header>${body}</section>`;
const warn = d => `<p class="sg-warn">${ico("warn")}<span>Contesto, non segnale: si descrive come opera il wallet. La storia visibile parte dal ${dmY(d.copertura_dal)}.</span></p>`;

function bHead(d, X) {
  const c = d.conto || {}, v = c.valore_totale;
  const stats = `<div class="sg-st four">` +
    kStat("Valore del conto", usdC(v), "aggiornato il " + dm(d.aggiornato_il) + " alle " + hm(d.aggiornato_il) + " UTC") +
    kStat("Esposizione", usdC(c.esposizione), v ? nfIT(pct(c.esposizione, v), 1) + "% del conto" : "") +
    kStat("Risultato visibile", usdS(X.visibile), "dal " + dmy(d.copertura_dal), cls(X.visibile)) +
    kStat("Di cui ancora aperto", usdS(c.non_realizzato), X.ap.length + (X.ap.length === 1 ? " posizione aperta" : " posizioni aperte"), cls(c.non_realizzato)) + `</div>`;
  const id = `<div class="sg-id"><h2>${E(d.nome)}</h2><code class="sg-addr" title="${E(d.indirizzo)}">${short(d.indirizzo)}</code>${kPill("Hyperliquid")}</div>`;
  return `<section class="k-card sg-card full" id="sgHead" aria-label="${E(d.nome)}">${id}<div class="sg-hero">${stats}</div></section>`;
}
function chartHtml(d) {
  const k = S.chart === "ris" ? 2 : 1, pts = ((d.serie || {}).conto || []).filter(r => r[k] != null).map(r => [Date.parse(r[0] + "T00:00:00Z"), r[k]]);
  const seg = `<div class="sg-capL"><span>Andamento</span><div class="seg" role="radiogroup" aria-label="Cosa mostra il grafico" data-seg="chart"><button type="button" data-k="conto" aria-checked="${S.chart === "conto"}">Valore del conto</button><button type="button" data-k="ris" aria-checked="${S.chart === "ris"}">Risultato</button></div></div>`;
  if (pts.length < 2) return seg + `<p class="k-note">Storia del conto non ancora disponibile.</p>`;
  return seg + lineChart(pts, { mark: Date.parse(d.copertura_dal), zero: k === 2, label: (k === 2 ? "Risultato totale del conto" : "Valore del conto") + " dal " + dmy(pts[0][0]) + " a oggi" }) +
    `<div class="k-legend"><span><i class="ref"></i>dal ${dmy(d.copertura_dal)} si vedono le operazioni</span>${k === 1 ? `<span>il valore scende anche quando ritira soldi</span>` : ""}</div>`;
}
const bChart = d => card("sgCh", "Come va il conto", `<div class="sg-chB" id="sgChart">${chartHtml(d)}</div>`);

// frasi del metodo: dall'analisi descrittiva se esiste per questo wallet, altrimenti calcolate qui dai dati (nessun testo inventato)
// frase «Oggi» dai dati correnti del wallet (aggiornati ogni ora): esposizione, posizione maggiore, ordini in attesa. L'analisi scritta
// non la contiene più (invecchiava: il 05/12 diceva ancora $97.886 di esposizione del 04/12); indica solo dove metterla (sintesi_oggi)
function oggiFrase(d, X) {
  const c = d.conto || {}, P = (d.posizioni || []).slice().sort((a, b) => Math.abs(b.valore) - Math.abs(a.valore)), p = P[0], ord = d.ordini || [];
  const top = p && c.esposizione ? ` La posizione più grande è ${p.lato} su ${E(nm(p.moneta))} per ${usdC(Math.abs(p.valore))} (${nfIT(pct(Math.abs(p.valore), c.esposizione), 0)}% dell'esposizione).` : "";
  const oo = ord.length ? ` In attesa ${pl(ord.length, "ordine", "ordini")} per ${usdC(X.ordVal)}: ${X.nVende} di vendita e ${X.nCompra} di acquisto; ${X.nStop ? X.nStop + " stop o solo per ridurre" : "nessuno stop"}.` : " Nessun ordine in attesa.";
  return `<b>Oggi</b> (dati del ${dm(d.aggiornato_il)} alle ${hm(d.aggiornato_il)} UTC): esposizione ${usdC(c.esposizione)} su un conto di ${usdC(c.valore_totale)} (${nfIT(pct(c.esposizione, c.valore_totale), 0)}%).${top}${oo}`;
}
function frasi(d, X) {
  const A = d._analisi;
  if (A && A.sintesi) { const F = [].concat(A.sintesi).map(norm); if (Number.isInteger(A.sintesi_oggi)) F.splice(Math.min(A.sintesi_oggi, F.length), 0, oggiFrase(d, X)); return F; }
  const n = X.all.length, pS = pct(X.nShort, n), c = d.conto || {}, t = X.top3[0], F = [];
  if (!n) return [`<b>Nessuna operazione</b> nel periodo visibile.`];
  F.push(`<b>${pS >= 70 ? "Soprattutto short" : pS <= 30 ? "Soprattutto long" : "Long e short"}</b>: ${pl(X.nShort, "operazione short", "operazioni short")} e ${n - X.nShort} long su ${n}; oggi ${pl(X.ap.length, "aperta", "aperte")}.`);
  F.push(`<b>${X.grad / n >= .5 ? "Entra a gradini" : "Entra per lo più in una volta"}</b>: aggiunge più volte alla stessa posizione in ${pl(X.grad, "operazione", "operazioni")} su ${n}; chiude a pezzi in ${X.pezzi} su ${X.ch.length}.`);
  F.push(`<b>${X.nStop ? "Ordini di protezione presenti" : "Nessuno stop fra gli ordini"}</b>: ${pl((d.ordini || []).length, "ordine", "ordini")} in attesa, ${X.nStop ? X.nStop + " stop o prese di profitto" : "nessuno di protezione"}; esposizione pari al ${nfIT(pct(c.esposizione, c.valore_totale), 0)}% del conto.`);
  if (t && X.netCh > 0) { const q = pct(t.netto, X.netCh);
    F.push(`<b>${q >= 50 ? "Risultato concentrato" : "Risultato distribuito"}</b>: l'operazione migliore (${t.lato} su ${E(nm(t.moneta))}) vale ${usdS(t.netto)} su ${usdS(X.netCh)} delle operazioni chiuse.`); }
  F.push(`<b>Durata</b>: le operazioni chiuse in utile durano tipicamente ${durF(X.durWin)}, quelle in perdita ${durF(X.durLos)}.`);
  return F;
}
const srcNote = d => d._analisi ? `Frasi e numeri dell'analisi descrittiva del ${dmY(d._analisi.aggiornato_il)}; conteggi${Number.isInteger(d._analisi.sintesi_oggi) ? " e frase «Oggi»" : ""} aggiornati con i dati del ${dmY(d.aggiornato_il)}.`
  : `Calcolato dai dati del wallet (aggiornati il ${dmY(d.aggiornato_il)}). Per questo wallet non c'è un'analisi descrittiva scritta.`;
function bMetodo(d, X) {
  const A = d._analisi, N = (A && A.numeri) || {}, F = frasi(d, X), q3 = X.netCh > 0 && X.top3.length === 3 ? pct(sum(X.top3, o => o.netto), X.netCh) : null;
  const cal = N.calo_massimo_periodo_coperto, rap = N.rapporto_guadagno_perdita_medi;
  const nums = `<div class="sg-nums">` +
    kStat("Operazioni al mese", nfIT(X.opMese, 1), "aperture visibili") +
    kStat("Durata tipica", durF(X.durMed), "metà dura meno") +
    kStat("Chiuse in utile", `${X.win.length} su ${X.ch.length}`, X.ch.length ? nfIT(pct(X.win.length, X.ch.length), 0) + "%" : "") +
    (q3 != null ? kStat("Le 3 migliori", nfIT(q3, 0) + "%", q3 > 100 ? "del risultato: il resto è in perdita" : "del risultato chiuso") : kStat("Chiuse entro 24 ore", `${X.brevi} su ${X.ch.length}`, "operazioni brevi")) +
    (rap ? kStat("Guadagno medio", nfIT(rap, 1) + " volte", "la perdita media") : kStat("Aggiunte per operazione", nfIT(X.aggMed, 0), "valore tipico")) +
    (cal ? kStat("Calo più forte", "−" + nfIT(cal.pct, 0) + "%", span(cal.dal, cal.al)) : kStat("Liquidazioni subite", `${X.liq} su ${X.all.length}`, "operazioni")) + `</div>`;
  return card("sgMet", "Il suo metodo in breve", `<ol class="sg-pts">${F.slice(0, 3).map(f => `<li><span>${f}</span></li>`).join("")}</ol>${nums}<p class="k-note">${srcNote(d)}</p>`, "metodo", "full");
}
function sMetodo(d, X) {
  const A = d._analisi, r = (t, n, den, s) => kRow("", t, `${nfIT(n)} su ${nfIT(den)}${s ? " · " + s : ""}`, kRing(pct(n, den), nfIT(pct(n, den), 0) + "%", `${n} su ${den}`));
  const C = A && A.comportamenti ? A.comportamenti.map(c => r(norm(c.frase.replace(/^…/, "… ")), c.numeratore, c.denominatore, norm(c.nota || "").replace(/(\d)\.(\d)%/g, "$1,$2%").replace(/: vedi sezione \d+/, ""))) :
    [r("Aggiunge più volte alla stessa posizione", X.grad, X.all.length), r("Chiude a pezzi, non in una volta", X.pezzi, X.ch.length),
     r("Chiude entro 24 ore", X.brevi, X.ch.length), r("Operazioni short", X.nShort, X.all.length), r("Liquidazioni subite", X.liq, X.all.length)];
  const altre = frasi(d, X).slice(3);
  const W = A && A.confronto_w32 && A.confronto_w32.riepilogo, WL = { "W3.2 fuori": "Quando il Radar era fuori", contro: "Lato opposto al Radar", "d'accordo": "Stesso lato del Radar" };
  const conf = W ? `<div class="k-list">${W.map(x => kRow("", WL[x.relazione] || E(x.relazione), `${pl(x.operazioni, "operazione", "operazioni")} · ${x.in_utile} in utile`, `<b class="${cls(x.netto)}">${usdS(x.netto)}</b>`)).join("")}</div><p class="k-note">Solo le sue operazioni su BTC ed ETH, le due monete della strategia del Radar, fino al ${dmY(A.aggiornato_il)}.</p>`
    : `<p class="k-note">Confronto non calcolato: per questo wallet non c'è un'analisi descrittiva scritta.</p>`;
  return `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Comportamenti misurati ${A && A.comportamenti ? `sulle operazioni dell'analisi del ${dmY(A.aggiornato_il)} (il totale è nella riga)` : X.all.length === 1 ? "sull'unica operazione visibile" : `sulle ${X.all.length} operazioni visibili`}: quante volte è successo, non cosa farà.</p></section>` +
    (altre.length ? `<section class="k-sec"><h3>${A ? `In più · analisi del ${dmY(A.aggiornato_il)}${Number.isInteger(A.sintesi_oggi) ? `; «Oggi» dai dati del ${dmY(d.aggiornato_il)}` : ", i numeri «oggi» sono di quel giorno"}` : "In più"}</h3><ol class="sg-pts" start="4" style="counter-reset:sgp 3">${altre.map(f => `<li><span>${f}</span></li>`).join("")}</ol></section>` : "") +
    `<section class="k-sec"><h3>Comportamenti ricorrenti</h3><div class="k-list">${C.slice(0, 6).join("")}</div></section>` +
    (C.length > 6 ? `<details class="k-det"><summary>Altri ${C.length - 6} comportamenti</summary><div class="k-detB"><div class="k-list">${C.slice(6).join("")}</div></div></details>` : "") +
    `<section class="k-sec"><h3>Quanto tiene le operazioni</h3><div class="k-list">${kRow("", "Chiuse in utile", "durata tipica", `<b>${durF(X.durWin)}</b>`)}${kRow("", "Chiuse in perdita", "durata tipica", `<b>${durF(X.durLos)}</b>`)}</div></section>` +
    `<section class="k-sec"><h3>Rispetto alla strategia del Radar</h3>${conf}</section>` +
    `<p class="k-note">${srcNote(d)} Le durate valgono per il tratto visibile: ${(n => n === 1 ? "1 operazione era già aperta" : n + " operazioni erano già aperte")(X.all.filter(o => !o.inizio_visibile).length)} il ${dmy(d.copertura_dal)}.</p></div>`;
}

const posRow = (p, X) => { const px = X.pxOf(p.moneta), ch = px && p.ingresso ? (px / p.ingresso - 1) * 100 : null;
  return kRow("", `${E(nm(p.moneta))}${kSide(p.lato)}`, `ingresso ${pxF(p.ingresso)} · ora ${pxF(px)}${ch != null ? ` (${pcF(ch)})` : ""}`,
    `<b class="${cls(p.non_realizzato)}">${usdS(p.non_realizzato)}</b><small>vale ${usdC(p.valore)}</small>`); };
function bPos(d, X) {
  const P = (d.posizioni || []).slice().sort((a, b) => b.valore - a.valore), tot = sum(P, p => p.valore), nS = P.filter(p => p.lato === "short").length, nL = P.length - nS;
  if (!P.length) return card("sgPos", "Cosa ha aperto ora", `<p class="k-ans">Nessuna posizione aperta.</p>`);
  const top = P.slice(0, 3), parts = top.map((p, i) => ({ v: p.valore, c: "s" + (i + 1), t: `${E(nm(p.moneta))} <b>${nfIT(pct(p.valore, tot), 0)}%</b>` }));
  if (P.length > 3) parts.push({ v: tot - sum(top, p => p.valore), c: "s4", t: `altre ${P.length - 3} <b>${nfIT(pct(tot - sum(top, p => p.valore), tot), 0)}%</b>` });
  const lati = P.length === 1 ? ` ${P[0].lato}` : nL && nS ? ` (${nS} short e ${nL} long)` : nS ? ", tutte short" : ", tutte long";
  const ans = `${P.length === 1 ? "1 posizione" : P.length + " posizioni"}${lati}: ${usdC(tot)} in tutto, il ${nfIT(pct(tot, (d.conto || {}).valore_totale), 0)}% del conto.`;
  return card("sgPos", "Cosa ha aperto ora", `<p class="k-ans">${ans}</p>${P.length > 1 ? `<div class="sg-sub">${stack(parts, "Quote dell'esposizione per moneta")}</div>` : ""}` +
    `<div class="k-list sg-p6">${P.slice(0, 6).map(p => posRow(p, X)).join("")}</div>` +
    (P.length > 4 ? `<button type="button" class="sg-txt" data-sheet="pos">Tutte le ${P.length} posizioni${ico("chev")}</button>` : ""), "pos");
}
const sPos = (d, X) => { const P = (d.posizioni || []).slice().sort((a, b) => b.valore - a.valore), c = d.conto || {};
  const L = P.filter(p => p.prezzo_liq && X.pxOf(p.moneta)).map(p => ({ p, x: (p.prezzo_liq / X.pxOf(p.moneta) - 1) * 100 })).sort((a, b) => Math.abs(a.x) - Math.abs(b.x));
  return `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">${P.length} ${P.length === 1 ? "posizione" : "posizioni"} per ${usdC(c.esposizione)}; risultato non ancora incassato ${usdS(c.non_realizzato)}.</p></section>` +
    `<section class="k-sec"><div class="k-list">${P.map(p => posRow(p, X)).join("")}</div></section>` +
    `<details class="k-det"><summary>Altri dati</summary><div class="k-detB"><div class="k-list">` +
    kRow("", "Leva effettiva", "esposizione divisa per il valore del conto", `<b>${nfIT(c.leva_effettiva, 2)}×</b>`) +
    kRow("", "Garanzia impegnata", "soldi bloccati per tenere aperte le posizioni", `<b>${usdC(c.margine_usato)}</b>`) +
    `</div><p class="k-note">${L.length ? `Prezzo di chiusura forzata più vicino: ${E(nm(L[0].p.moneta))} a ${pcF(L[0].x)} dal prezzo di ora.` : "Prezzo di chiusura forzata non indicato dall'API per queste posizioni."}</p></div></details></div>`; };

// effetto degli ordini di una moneta, raggruppato per azione nell'ordine in cui il prezzo li incontra (testo condizionale: se eseguiti)
const azGrp = s => { const g = []; s.liv.forEach(l => { const x = g.find(y => y.az === l.az); if (x) { x.n++; x.v += l.valore || 0; } else g.push({ az: l.az, n: 1, v: l.valore || 0 }); }); return g; };
const FX = { apre_long: "aprirebbe un long", aumenta_long: "aumenterebbe il long", riduce_long: "ridurrebbe il long", chiude_long: "chiuderebbe il long",
  chiude_long_apre_short: "chiuderebbe il long e aprirebbe uno short", apre_short: "aprirebbe uno short", aumenta_short: "aumenterebbe lo short",
  riduce_short: "ridurrebbe lo short", chiude_short: "chiuderebbe lo short", chiude_short_apre_long: "chiuderebbe lo short e aprirebbe un long", nessun_effetto: "non cambierebbe la posizione" };
const ladFx = s => azGrp(s).map(g => `${g.n === 1 ? "1" : g.n} ${FX[g.az] || ""}`).join(", ");
const posCtx = (s, X) => { const p = s.pos;
  return p ? `<div class="sg-pc"><span>Posizione ora</span>${kSide(p.lato)}<b>${qtyF(p.monete)} ${E(nm(s.moneta))}</b><span>vale <b>${usdC(p.valore)}</b></span>${p.ingresso ? `<span>ingresso <b>${pxF(p.ingresso)}</b></span>` : ""}<span>prezzo ora <b>${pxF(s.px)}</b></span></div>`
    : `<div class="sg-pc"><span>Nessuna posizione su ${E(nm(s.moneta))}</span><span>prezzo ora <b>${pxF(s.px)}</b></span></div>`; };
const legenda = `<div class="sg-leg" role="note"><span><span class="sg-az l"><b aria-hidden="true">↑</b>Apre/Aumenta long</span></span><span><span class="sg-az s"><b aria-hidden="true">↓</b>Apre/Aumenta short</span></span>` +
  `<span><span class="sg-az n"><b aria-hidden="true">−</b>Riduce</span> toglie una parte della posizione; <b>×</b> la chiude; <b>⇅</b> la chiude e apre quella opposta</span></div>`;
function bOrd(d, X) {
  const Sc = X.scala, O = d.ordini || []; if (!Sc.length) return card("sgOrd", "Ordini in attesa", `<p class="k-ans">Nessun ordine in attesa.</p>`, "", "full");
  const near = Sc[0], L = Sc.flatMap(s => s.liv), nA = L.filter(l => AZ[l.az] && AZ[l.az][2] !== "n").length, nR = L.length - nA;
  const ans = `${pl(O.length, "ordine", "ordini")}: se eseguiti, ${nA === L.length ? "tutti aprirebbero o aumenterebbero posizioni" : nR === L.length ? "tutti ridurrebbero o chiuderebbero posizioni" : `${nA} aprirebbero o aumenterebbero posizioni, ${nR} le ridurrebbero o chiuderebbero`}. ${X.nStop ? (X.nStop === 1 ? "1 è uno stop, una presa di profitto o solo per ridurre." : X.nStop + " sono stop, prese di profitto o solo per ridurre.") : "Nessuno stop o presa di profitto."}`;
  const stats = `<div class="sg-st">${kStat("Valore degli ordini", usdC(X.ordVal), `su ${Sc.length} ${Sc.length === 1 ? "moneta" : "monete"}`)}${kStat("Il più vicino", `${E(nm(near.moneta))} a ${pcD(near.d0)}`, `${(AZ[near.liv[0].az] || AZ.nessun_effetto)[0].toLowerCase()} · ${usdC(near.liv[0].valore)} a ${pxF(near.liv[0].prezzo)}`)}</div>`;
  const rows = Sc.slice(0, 6).map(s => `<button type="button" data-sheet="ord" data-m="${E(s.moneta)}" aria-haspopup="dialog" aria-label="${E(nm(s.moneta))}: ${pl(s.liv.length, "ordine", "ordini")} per ${usdC(s.valore)}; se eseguiti ${ladFx(s)}. Apri i livelli">` +
    `<span class="t"><b>${E(nm(s.moneta))}${s.pos ? kSide(s.pos.lato, `${s.pos.lato === "long" ? "Long" : "Short"} ${usdC(s.pos.valore)}`) : ""}</b><small>${s.pos ? "" : "nessuna posizione · "}${pl(s.liv.length, "ordine", "ordini")}</small>` +
    `<span class="sg-azs">${azGrp(s).map(g => azB(g.az, g.n > 1 ? g.n : 0)).join("")}</span></span>${strip(s)}` +
    `<span class="rv"><b>${usdC(s.valore)}</b><small>da ${pcD(s.d0)}</small></span></button>`).join("");
  const ax = `<div class="sg-ax" aria-hidden="true">${[[10, "10%"], [100, "100%"], [1000, "1.000%"]].map(g => `<span style="left:${LX(g[0]).toFixed(2)}%">${g[1]}</span>`).join("")}</div>`;
  return card("sgOrd", "Ordini in attesa", `<p class="k-ans">${ans}</p>${stats}${legenda}<div class="sg-sub"><div class="sg-lad">${rows}</div>${ax}</div>` +
    `<p class="k-note">Accanto alla moneta la posizione di ora. Ogni tacca è un ordine alla sua distanza dal prezzo, colorata come l'etichetta: scatta solo se il prezzo arriva fin lì.</p>` +
    (Sc.length > 6 ? `<button type="button" class="sg-txt" data-sheet="ord">Tutte le ${Sc.length} monete${ico("chev")}</button>` : ""), "ord", "full");
}
const ordRow = (l, s) => { const c = nm(s.moneta), q = l.quota != null && AZ[l.az] && /^(riduce|chiude)/.test(l.az) ? ` · <span class="q">−${nfIT(l.quota, l.quota < 10 ? 1 : 0)}% della posizione</span>` : "";
  const dopo = l.dopo != null && s.pos && l.az !== "nessun_effetto" ? ` · dopo: ${l.dopo ? `${l.dopo > 0 ? "long" : "short"} ${qtyF(l.dopo)}` : "nessuna posizione"}` : "";
  const tipo = l.tipo && l.tipo !== "limite" ? ` (${l.tipo})` : l.rs ? " (solo per ridurre)" : "";
  return `<div class="sg-oR"><span class="a">${azB(l.az)}${ruoloB(l.ruolo)}</span><span class="p">${pxF(l.prezzo)}</span>` +
    `<small>${pcD(l.dist)} dal prezzo · ${l.lato === "compra" ? "acquisto" : "vendita"}${tipo} di <span class="q">${qtyF(l.quantita)} ${E(c)}</span> (${usdC(l.valore)})${q}${dopo}</small></div>`; };
const sOrd = (d, X, m) => `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Ordini inseriti e non ancora eseguiti, con cosa farebbero alla posizione se il prezzo ci arrivasse. Non dicono che ci arriverà.</p>${legenda}</section>` +
  X.scala.map(s => `<details class="k-det"${s.moneta === m ? " open" : ""}><summary><span>${E(nm(s.moneta))} · ${pl(s.liv.length, "ordine", "ordini")} · ${usdC(s.valore)}</span></summary><div class="k-detB">` +
    posCtx(s, X) + `<div>${s.liv.map(l => ordRow(l, s)).join("")}</div></div></details>`).join("") +
  `<p class="k-note">Gli ordini sono in sequenza, dal più vicino al prezzo: ognuno parte dalla posizione lasciata dai precedenti dalla stessa parte del prezzo (sopra e sotto si leggono separatamente). La parte tolta è sulla posizione di quel momento. Si vedono solo gli ordini in attesa adesso, non quelli inseriti e poi cancellati. Prezzi letti il ${dm(d.aggiornato_il)} alle ${hm(d.aggiornato_il)} UTC.</p></div>`;

// operazioni: filtri, ordine, righe ad accordion
const opKey = o => o.stato === "aperta" ? (o.eventi && o.eventi.length ? o.eventi[o.eventi.length - 1][0] * 1e3 : 0) : Date.parse(o.chiusa_il);
const opVal = o => o.stato === "aperta" ? (o.netto_con_aperto ?? o.netto) : o.netto;
function opsList(X) {
  const L = X.all.filter(o => (S.lato === "tutti" || o.lato === S.lato) && (S.esito === "tutte" || (S.esito === "aperte" ? o.stato === "aperta" : o.stato === "chiusa" && (S.esito === "utile" ? o.netto > 0 : o.netto <= 0))));
  return L.sort(S.ord === "data" ? (a, b) => opKey(b) - opKey(a) : (a, b) => Math.abs(opVal(b)) - Math.abs(opVal(a)));
}
function opBody(o) {
  const cost = (o.funding || 0) - (o.commissioni || 0), ap = o.stato === "aperta", f = CF[o.chiusura_forzata];
  const pills = [!o.inizio_visibile ? kPill("inizio non visibile") : "", f ? kPill(f[0], f[1]) : "", o.eventi_fusi ? kPill("movimenti raggruppati") : ""].join("");
  const T = { a: "apre", "+": "aggiunge", "-": "riduce", c: "chiude" };
  return (pills ? `<div class="k-pills">${pills}</div>` : "") + `<div class="sg-opS">` +
    kStat("Ingresso medio", pxF(o.prezzo_ingresso), o.ingresso_stimato ? "ricavato" : "") +
    kStat(ap ? "Uscite finora" : "Uscita media", o.prezzo_uscita ? pxF(o.prezzo_uscita) : "–", `${pl(o.n_aggiunte, "aggiunta", "aggiunte")} · ${pl(o.n_riduzioni, "riduzione", "riduzioni")}`) +
    kStat("Dimensione massima", usdC(o.max_usd), o.netto_pct != null ? `risultato ${pcF(o.netto_pct, 1)} su questa` : "") +
    kStat("Commissioni e interessi", usdS(cost), ap ? `ancora aperto ${usdS(o.non_realizzato || 0)}` : "già nel risultato") + `</div>` + timeline(o) +
    (o.eventi && o.eventi.length ? `<details class="k-det"><summary>Tutti i movimenti (${o.eventi.length})</summary><div class="k-detB"><div class="sg-ev">${o.eventi.map(e => `<div><span>${dmy(e[0] * 1e3)}</span><span>${T[e[1]]} ${qtyF(e[2])}</span><span>a ${pxF(e[3])}</span></div>`).join("")}</div></div></details>` : "");
}
function opsHtml(d, X) {
  const L = opsList(X), shown = L.slice(0, S.n);
  const rows = shown.map(o => { const ap = o.stato === "aperta", v = opVal(o), open = S.open === o.id, vis = o.inizio_visibile;
    const when = ap ? (o.aperta_il ? `${vis ? "dal" : "da prima del"} ${dmy(o.aperta_il)} · aperta` : `da prima del ${dmy(d.copertura_dal)} · aperta`) : `${span(o.aperta_il, o.chiusa_il)} · ${durF(o.durata_ore)}`;
    return `<div class="sg-op"><button type="button" class="sg-opH" data-op="${E(o.id)}" aria-expanded="${open}"><span class="t"><b>${E(nm(o.moneta))}${kSide(o.lato)}</b><small>${when}</small></span>` +
      `<span class="rv"><b class="${cls(v)}">${usdS(v)}</b><small>${ap ? "con la parte aperta" : "netto"}</small></span>${ico("chev")}</button>${open ? `<div class="sg-opB">${opBody(o)}</div>` : ""}</div>`; }).join("");
  return `<div class="sg-ops">${rows || `<p class="k-note">Nessuna operazione con questi filtri.</p>`}</div>` +
    (L.length > S.n ? `<div class="sg-more"><button type="button" class="sg-txt" data-more="1">Mostra altre ${Math.min(20, L.length - S.n)} (${L.length - S.n} restanti)</button></div>` : "");
}
function bOps(d, X) {
  const seg = (k, opts, lab) => `<div class="seg${opts.length > 3 ? " scroll" : ""}" role="radiogroup" aria-label="${lab}" data-seg="${k}">${opts.map(([v, t]) => `<button type="button" data-k="${v}" aria-checked="${S[k] === v}">${t}</button>`).join("")}</div>`;
  const np = (d.operazioni || {}).n_polvere || 0;
  return card("sgOps", "Operazioni", `<p class="k-ans">${pl(X.all.length, "operazione", "operazioni")} dal ${dmy(d.copertura_dal)}: ${pl(X.ch.length, "chiusa", "chiuse")} (${X.win.length} in utile) e ${pl(X.ap.length, "aperta", "aperte")}.</p>` +
    `<div class="sg-flt">${seg("lato", [["tutti", "Tutti i lati"], ["long", "Long"], ["short", "Short"]], "Lato")}${seg("esito", [["tutte", "Tutte"], ["utile", "In utile"], ["perdita", "In perdita"], ["aperte", "Aperte"]], "Esito")}` +
    `<button type="button" class="sg-txt" data-ord="1" id="sgOrdB" style="margin:0">Ordine: ${S.ord === "data" ? "più recenti" : "più grandi"}</button></div><div id="sgOpsL">${opsHtml(d, X)}</div>` +
    (np ? `<p class="k-note">${np} ${np === 1 ? "operazione minima" : "operazioni minime"} (sotto $100 di esposizione, residui di inversioni) fuori dall'elenco e dai conteggi, dentro le somme.</p>` : ""), "", "full");
}

function resHtml(d, X) {
  if (S.res === "mese") return monthBars(X.mm);
  if (S.res === "moneta") { const P = X.perMoneta, best = P.slice(0, 5), worst = P.slice(-3).filter(p => p.netto < 0 && !best.includes(p));
    return P.length ? hBars(best.concat(worst).map(p => ({ t: E(nm(p.moneta)), v: p.netto }))) + `<p class="k-note">${P.length > 5 ? `Le 5 monete migliori e le peggiori in perdita, su ${P.length}.` : (P.length === 1 ? "Una sola moneta." : `Tutte le ${P.length} monete.`)}</p>` : `<p class="k-note">Nessuna operazione chiusa.</p>`; }
  return `<div class="k-list">${X.perLato.map(l => kRow("", kSide(l.lato), `${pl(l.n, "chiusa", "chiuse")} · ${l.w} in utile (${l.n ? nfIT(pct(l.w, l.n), 0) : 0}%)`, `<b class="${cls(l.netto)}">${usdS(l.netto)}</b>`)).join("")}</div>`;
}
function bRes(d, X) {
  const t = X.top3; if (!t.length) return card("sgRes", "Da dove viene il risultato", `<p class="k-ans">Nessuna operazione chiusa nel periodo visibile.</p>`);
  const rest = X.netCh - sum(t, o => o.netto), q1 = pct(t[0].netto, X.netCh), art = /^(8|11(\D|$))/.test(String(Math.round(q1))) ? "l'" : "il ";
  const parts = [{ v: t[0].netto, c: cls(t[0].netto) || "s4", t: `${E(nm(t[0].moneta))} ${t[0].lato} <b>${usdS(t[0].netto)}</b>` }];
  if (t.length > 1) { const v2 = sum(t.slice(1), o => o.netto); parts.push({ v: v2, c: v2 >= 0 ? "pos2" : "neg", t: `${t.length > 2 ? "2ª e 3ª" : "2ª"} <b>${usdS(v2)}</b>` }); }
  if (X.ch.length > 3) parts.push({ v: rest, c: rest < 0 ? "neg" : "s4", t: `le altre ${X.ch.length - 3} <b>${usdS(rest)}</b>` });
  const ans = X.netCh > 0 ? `L'operazione migliore, ${t[0].lato} su ${E(nm(t[0].moneta))}, vale ${art}${nfIT(q1, 0)}% del risultato chiuso (${usdS(X.netCh)}).`
    : `Le operazioni chiuse sono in perdita nel complesso (${usdS(X.netCh)}); la migliore, ${t[0].lato} su ${E(nm(t[0].moneta))}, vale ${usdS(t[0].netto)}.`;
  return card("sgRes", "Da dove viene il risultato", `<p class="k-ans">${ans}</p>` +
    `<div class="sg-sub">${stack(parts, "Quota delle operazioni migliori sul risultato chiuso")}</div>` +
    `<div class="seg" role="radiogroup" aria-label="Risultato diviso per" data-seg="res">${[["mese", "Per mese"], ["moneta", "Per moneta"], ["lato", "Per lato"]].map(([k, x]) => `<button type="button" data-k="${k}" aria-checked="${S.res === k}">${x}</button>`).join("")}</div>` +
    `<div id="sgResB">${resHtml(d, X)}</div>`, "res");
}
const sRes = (d, X) => `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Risultato netto ${X.ch.length === 1 ? "dell'unica operazione chiusa" : `delle ${X.ch.length} operazioni chiuse`}: ${usdS(X.netCh)}, già tolte commissioni e interessi.</p></section>` +
  `<section class="k-sec"><h3>Le ${Math.min(5, X.sorted.length)} migliori</h3><div class="k-list">${X.sorted.slice(0, 5).map(o => kRow("", `${E(nm(o.moneta))}${kSide(o.lato)}`, span(o.aperta_il, o.chiusa_il), `<b class="${cls(o.netto)}">${usdS(o.netto)}</b>`)).join("")}</div></section>` +
  `<section class="k-sec"><h3>Le ${Math.min(5, X.sorted.length)} peggiori</h3><div class="k-list">${X.sorted.slice(-5).reverse().map(o => kRow("", `${E(nm(o.moneta))}${kSide(o.lato)}`, span(o.aperta_il, o.chiusa_il), `<b class="${cls(o.netto)}">${usdS(o.netto)}</b>`)).join("")}</div></section>` +
  `<details class="k-det"><summary>Mese per mese</summary><div class="k-detB"><div class="k-list">${X.mm.slice().reverse().map(m => kRow("", `${MESI[+m.k.slice(5, 7) - 1]} ${m.k.slice(0, 4)}`, pl(m.n, "chiusa", "chiuse"), `<b class="${cls(m.netto)}">${usdS(m.netto)}</b>`)).join("")}</div></div></details>` +
  `<details class="k-det"><summary>Tutte le monete (${X.perMoneta.length})</summary><div class="k-detB"><div class="k-list">${X.perMoneta.map(p => kRow("", E(nm(p.moneta)), `${pl(p.n, "chiusa", "chiuse")} · ${p.w} in utile`, `<b class="${cls(p.netto)}">${usdS(p.netto)}</b>`)).join("")}</div></div></details>` +
  `<p class="k-note">Con le operazioni ancora aperte il risultato visibile è ${usdS(X.visibile)} (già incassato ${usdS(X.realizzato)}).</p></div>`;

// depositi e prelievi: flussi esterni divisi per tipo (radar/seguiti.py, riepilogo_flussi)
const FLS = { deposito: "Deposito", prelievo: "Prelievo", ricevuto_da_indirizzo: "Ricevuto da un altro indirizzo", inviato_a_indirizzo: "Inviato a un altro indirizzo",
  inviato_hyperevm: "Inviato a HyperEVM", ricevuto_hyperevm: "Ricevuto da HyperEVM" };
const flVoci = d => ((d.flussi || {}).voci || []).filter(v => v.classe === "esterno" && v.usd);
const flRow = v => kRow("", `${FLS[v.sottoclasse] || E(v.tipo)}${v.controparte && v.controparte !== "HyperEVM" ? ` · ${v.controparte.length > 12 ? short(v.controparte) : E(v.controparte)}` : ""}`, dmy(v.t), `<b>${usdS(v.usd)}</b>`);
function bFlu(d) {
  const F = d.flussi || {}, V = flVoci(d); if (!V.length) return card("sgFlu", "Depositi e prelievi", `<p class="k-ans">Nessun deposito o prelievo visibile.</p>`);
  const t0 = V[0].t, t1 = Math.max(d.aggiornato_ms, V[V.length - 1].t), mx = Math.max(...V.map(v => Math.abs(v.usd))), net = F.netto_esterno ?? sum(V, v => v.usd);
  const nOf = sc => V.filter(v => v.sottoclasse === sc).length;
  const bars = `<div class="sg-fl" role="img" aria-label="Soldi entrati e usciti nel tempo"><span class="z"></span>${V.map(v => `<i class="${v.usd > 0 ? "in" : "out"}" style="left:${((v.t - t0) / (t1 - t0 || 1) * 100).toFixed(2)}%;height:${(Math.abs(v.usd) / mx * 48).toFixed(1)}%" title="${dmy(v.t)}: ${usdS(v.usd)}"></i>`).join("")}</div>` +
    `<div class="sg-x"><span>${dmy(t0)}</span><span>${dmy(t1)}</span></div><div class="k-legend"><span><i class="in"></i>entrano</span><span><i class="out"></i>escono</span></div>`;
  const altri = [["ricevuti_da_indirizzi", "Ricevuti da altri indirizzi"], ["ricevuti_hyperevm", "Ricevuti da HyperEVM"], ["inviati_hyperevm", "Inviati a HyperEVM"], ["inviati_a_indirizzi", "Inviati ad altri indirizzi"]]
    .filter(([k]) => F[k]).map(([k, t]) => kRow("", t, "trasferimenti dentro Hyperliquid o verso HyperEVM", `<b>${usdS(F[k])}</b>`)).join("");
  const last = V[V.length - 1];
  return card("sgFlu", "Depositi e prelievi", `<p class="k-ans">Contando depositi, prelievi e trasferimenti, ${net < 0 ? "è uscito più di quanto è entrato" : "è entrato più di quanto è uscito"}: ${usdS(net)}.</p>` +
    `<div class="sg-st">${kStat("Depositi", usdS(F.depositi_esterni || 0), pl(nOf("deposito"), "volta", "volte"))}${kStat("Prelievi", usdS(F.prelievi_esterni || 0), pl(nOf("prelievo"), "volta", "volte"))}</div>` +
    (altri ? `<div class="k-list">${altri}</div>` : "") + `<div class="sg-sub">${bars}</div>` +
    `<p class="k-note">Ultimo movimento: ${(FLS[last.sottoclasse] || last.tipo).toLowerCase()} di ${usdC(last.usd)} il ${dmy(last.t)}. I soldi usciti non sono una perdita: sono separati dal risultato.</p>`, "flu");
}
const sFlu = d => { const V = flVoci(d).slice().reverse();
  return `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">${V.length} movimenti di soldi da e verso l'esterno del conto, dal ${dmy(V[V.length - 1].t)}.</p></section><section class="k-sec"><div class="k-list">${V.map(flRow).join("")}</div></section>` +
    `<p class="k-note">Non si vede che cosa succede ai soldi una volta usciti da Hyperliquid, né se gli indirizzi di arrivo sono dello stesso proprietario.</p></div>`; };

function bLim(d, X) {
  const A = d._analisi, full = A && A.limiti ? [].concat(A.limiti) : null, sc = (d.quadratura || {}).storia_conto || {};
  const fuori = sc.volume_portfolio_perp > sc.volume_esecuzioni ? `: circa il ${nfIT(pct(sc.volume_portfolio_perp - sc.volume_esecuzioni, sc.volume_portfolio_perp), 0)}% degli scambi del conto (${usdC(sc.volume_portfolio_perp - sc.volume_esecuzioni)} su ${usdC(sc.volume_portfolio_perp)}) resta fuori` : "";
  const L = full ? full.map(t => { const i = t.indexOf(": "), h = i > 0 && i < 60 ? t.slice(0, i) : "", b = (h ? t.slice(i + 2) : t).split(/(?<=[.!?]) /)[0]; return (h ? `<b>${norm(h)}</b>: ` : "") + norm(b); }) : [
    `Prima del ${dmy(d.copertura_dal)} non si vede nessuna operazione${fuori}.`,
    `${(n => n === 1 ? "1 operazione era già aperta" : n + " operazioni erano già aperte")(X.all.filter(o => !o.inizio_visibile).length)} a quella data: inizio, durata e dimensione valgono solo per il tratto visibile.`,
    `Si vedono solo i contratti su Hyperliquid: niente di ciò che fa su altri conti o fuori dalla piattaforma.`,
    `Degli ordini si vedono quelli in attesa adesso, non quelli inseriti e poi cancellati.`,
    `Chi viene scelto perché ha guadagnato sembra sempre bravo: un wallet solo non è una prova di metodo.`];
  return card("sgLim", "Cosa non si vede", `<ul class="sg-lim">${L.map(x => `<li>${x}</li>`).join("")}</ul>`, full ? "lim" : "", "full");
}
const sLim = d => `<div class="kSheet"><section class="k-sec"><p class="k-ans sm">Quello che questi dati non possono dire.</p></section><ul class="sg-lim">${[].concat(d._analisi.limiti).map(t => `<li>${norm(t)}</li>`).join("")}</ul></div>`;

// ---- validità giornaliera (validita.json, CRITERI.md Parte 4): etichetta per wallet, scheda, proposte. Nessuna sostituzione automatica
const VS = { "valido": ["Valido", "pos"], "da osservare": ["Da osservare", "warn"], "non più valido": ["Non più valido", "neg"] };
const vOf = a => ((S.V || {}).wallet || {})[a];
const vPill = v => { const k = VS[v.stato] || [E(v.stato), ""]; return kPill(k[0], k[1]); };
const pcR = x => x == null ? "–" : pcF(x * 100, 1);
const cap = t => { t = String(t || ""); return t.charAt(0).toUpperCase() + t.slice(1); };
function vList(a) {
  const v = vOf(a); if (!v) return "";
  return `<span class="sg-vs">${vPill(v)}<small>${E(cap(v.motivo))}</small></span>`;
}
function bVal(d) {
  const v = vOf(d.indirizzo); if (!v) return "";
  const m = v.misure || {}, t30 = m.twr_30 || {}, t90 = m.twr_90 || {}, c7 = m.variazione_7g, p = v.profilo || {};
  const head = `<div class="sg-vh">${vPill(v)}<span>dal ${dm(v.dal)} · controllo del ${dm(S.V.giorno)}</span></div><p class="sg-vm">${E(cap(v.motivo))}</p>`;
  const nums = `<div class="sg-st four">` +
    kStat("Rendimento 30 giorni", pcR(t30.rendimento), "depositi e prelievi esclusi", cls(t30.rendimento)) +
    kStat("Rendimento 90 giorni", pcR(t90.rendimento), "depositi e prelievi esclusi", cls(t90.rendimento)) +
    kStat("Calo massimo 90 giorni", t90.calo == null ? "–" : nfIT(t90.calo * 100, 1) + "%", p.calo != null ? "riferimento " + nfIT(p.calo * 100, 1) + "%" : "") +
    (c7 ? kStat("Conto in 7 giorni", usdS(c7.variazione), `risultato ${usdS(c7.risultato)} · flussi ${usdS(c7.flussi)}`, cls(c7.variazione)) : "") + `</div>`;
  return card("sgVal", "Ancora valido?", head + nums +
    `<p class="k-note">Controllo giornaliero con soglie fissate prima (rendimento e calo time-weighted, inattività, stile rispetto al profilo con cui è stato scelto). «Non più valido» dopo 3 giorni consecutivi, o subito per una causa grave.</p>`, "", "full");
}
function propHtml() {
  const P = ((S.V || {}).proposte || []).filter(p => p && p.candidati); if (!P.length) return "";
  const rows = [["conto", "Conto", x => x == null ? "–" : usdC(x)], ["rendimento_30", "Rendimento 30 g", pcR], ["rendimento_90", "Rendimento 90 g", pcR],
    ["calo", "Calo massimo", x => x == null ? "–" : nfIT(x * 100, 1) + "%"], ["aperture_mese", "Aperture al mese", x => x == null ? "–" : nfIT(x, 1)],
    ["durata_mediana_g", "Durata mediana", x => x == null ? "–" : nfIT(x, 1) + " g"], ["leva", "Leva", x => x == null ? "–" : nfIT(x, 2)],
    ["quota_btc_eth", "Quota BTC/ETH", x => x == null ? "–" : nfIT(x * 100, 0) + "%"]];
  const one = p => { const w = S.list.find(x => x.indirizzo === p.per) || {}, C = p.candidati;
    if (!C.length) return `<p class="k-note">Per ${E(w.nome || short(p.per))} (${dm(p.giorno)}): nessun candidato passa i filtri oggi.</p>`;
    const th = `<tr><th scope="col"></th>${C.map(c => `<th scope="col"><code title="${E(c.indirizzo)}">${short(c.indirizzo)}</code>${c.preferenza_btc_eth ? "<small>BTC/ETH</small>" : ""}</th>`).join("")}<th scope="col">${E(w.nome || "attuale")}</th></tr>`;
    const tb = rows.map(([k, l, f]) => `<tr><th scope="row">${l}</th>${C.map(c => `<td>${f((c.confronto[k] || [])[0])}</td>`).join("")}<td>${f(((C[0].confronto[k]) || [])[1])}</td></tr>`).join("");
    return `<h3 class="sg-ph">Per ${E(w.nome || short(p.per))} · ${dm(p.giorno)}</h3><div class="sg-pt"><table><thead>${th}</thead><tbody>${tb}</tbody></table></div>`; };
  return `<section class="k-card sg-card sg-prop" aria-labelledby="sgPropH"><header><h2 class="k-h" id="sgPropH">Proposte</h2></header>` + P.map(one).join("") +
    `<p class="sg-warn">${ico("warn")}<span>Nessuna sostituzione automatica: decidi tu. I candidati vengono da una classifica di chi ha vinto finora, non sono una prova di metodo.</span></p></section>`;
}

// ---- elenco (dal riepilogo di elenco.json: non scarica i file dei wallet), scheda, eventi
function listHtml() {
  return S.list.map(w => { const r = w.riepilogo, a = E(w.indirizzo);
    if (!r) return `<button type="button" class="sg-w" data-w="${a}"><span class="n">${E(w.nome)} <code>${short(w.indirizzo)}</code></span><small>dati non ancora raccolti</small></button>`;
    const sp = (r.serie_valore || []).map(p => p[1]);
    return `<button type="button" class="sg-w" data-w="${a}" aria-current="${S.addr === w.indirizzo}"><span class="n">${E(w.nome)} <code>${short(w.indirizzo)}</code></span>` +
      `<span class="v">${usdC(r.valore_conto)}</span><small>${r.n_posizioni} ${r.n_posizioni === 1 ? "posizione aperta" : "posizioni aperte"} · ${r.n_ordini} ${r.n_ordini === 1 ? "ordine" : "ordini"} in attesa</small>${vList(w.indirizzo)}` +
      `<span class="r">${kSpark(sp, { w: 84, h: 32, label: "Valore del conto negli ultimi 30 giorni" })}<small class="${cls(r.risultato_visibile)}" style="font-weight:650">${usdS(r.risultato_visibile)}</small>${ico("chev").replace("<svg", '<svg class="ch"')}</span></button>`; }).join("");
}
function detHtml() {
  const d = S.D[S.addr]; if (S.err) return `<p class="k-note">Dati del wallet non arrivati (${E(S.err)}). <button type="button" class="sg-txt" data-w="${E(S.addr)}">Riprova</button></p>`;
  if (!d) return `<p class="k-note">Caricamento del wallet…</p>`;
  const X = d._X, back = `<button type="button" class="sg-back" data-back="1">${ico("chev")}Wallet seguiti</button>`;
  const tabs = `<div class="sg-bar"><div class="seg" role="tablist" aria-label="Viste del wallet" data-seg="tab">${[["ora", "Ora"], ["ops", "Operazioni"], ["met", "Metodo"]].map(([k, t]) => `<button type="button" role="tab" data-k="${k}" aria-selected="${S.tab === k}">${t}</button>`).join("")}</div></div>`;
  const body = S.tab === "ora" ? bPos(d, X) + bChart(d) + bOrd(d, X) : S.tab === "ops" ? bOps(d, X) + bRes(d, X) + bFlu(d) : bMetodo(d, X) + bLim(d, X);
  return back + warn(d) + `<div class="sg-grid">${bHead(d, X)}${bVal(d)}</div>${tabs}<div class="sg-grid" role="tabpanel">${body}</div>`;
}
const draw = () => { root.querySelector("#sgList").innerHTML = listHtml(); root.querySelector("#sgProp").innerHTML = propHtml(); root.querySelector("#sgDet").innerHTML = S.addr ? detHtml() : ""; root.dataset.open = S.open1 ? "1" : "0"; };
async function load(a) {
  if (S.D[a]) return S.D[a];
  const w = S.list.find(x => x.indirizzo === a) || {}, d = await get(a + ".json");
  d._analisi = null; if (w.analisi) try { d._analisi = await get(w.analisi); } catch (_) {}   // facoltativa: senza, la scheda usa i dati calcolati
  d._X = derive(d); S.D[a] = d; return d;
}
async function pick(a, open) { S.addr = a; S.open1 = open; S.open = null; S.n = 8; S.err = null; draw();
  try { await load(a); } catch (e) { S.err = e.message; } draw(); if (open) window.scrollTo(0, 0); }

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

// stile delle etichette degli ordini in attesa (azione, stop loss / take profit, posizione di ora, legenda)
if (!document.getElementById("sgAzCss")) document.head.insertAdjacentHTML("beforeend", `<style id="sgAzCss">
.sg-az{display:inline-flex;align-items:center;gap:5px;padding:2px 9px 2px 7px;border-radius:999px;background:var(--fill);color:var(--label2);font:600 .75rem/1.35 var(--font);white-space:nowrap;max-width:100%}
.sg-az>b{font-weight:700;font-size:.875rem;line-height:1}.sg-az>i{font-style:normal;font-weight:500;opacity:.85}
.sg-az.l{background:var(--green-bg);color:var(--green-ink)}.sg-az.s{background:var(--red-bg);color:var(--red-ink)}
.sg-rl{display:inline-flex;align-items:center;padding:2px 8px;border-radius:999px;font:600 .75rem/1.35 var(--font);white-space:nowrap;border:1px solid currentColor}
.sg-rl.sl{color:var(--orange)}.sg-rl.tp{color:var(--tint)}
.sg-azs{display:flex;flex-wrap:wrap;gap:4px;margin-top:5px}
.sg-strip .lv.l{background:var(--green);opacity:.85}.sg-strip .lv.s{background:var(--red);opacity:.85}.sg-strip .lv.n{background:var(--label3);opacity:.9}
.sg-pc{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;padding:10px 12px;border-radius:14px;background:var(--card2);border:1px solid var(--line);font:500 .8125rem/1.4 var(--font);color:var(--label2);margin-bottom:6px}
.sg-pc b{color:var(--label);font-variant-numeric:tabular-nums}
.sg-oR{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;align-items:center;padding:9px 0;border-top:1px solid var(--line);min-width:0}
.sg-oR:first-of-type{border-top:0}.sg-oR .a{display:flex;flex-wrap:wrap;gap:4px;min-width:0}
.sg-oR .p{text-align:right;font:700 .9375rem/1.3 var(--font);font-variant-numeric:tabular-nums;white-space:nowrap}
.sg-oR small{grid-column:1/3;font:500 .8125rem/1.4 var(--font);color:var(--label2);font-variant-numeric:tabular-nums}
.sg-oR small .q{color:var(--label);font-weight:600}
.sg-leg{display:flex;flex-wrap:wrap;gap:6px 8px;align-items:center;font:500 .8125rem/1.5 var(--font);color:var(--label2);margin:4px 0}.sg-leg b{color:var(--label)}\n.sg-lad .t b .k-side{margin-left:8px;padding:2px 8px 2px 6px;font-size:.75rem}
</style>`);

(async () => {
  root.innerHTML = `<div class="sg-top"><span class="cap">Hyperliquid</span><h1>Wallet seguiti</h1><p class="sg-warn">${ico("warn")}<span>Contesto, non segnale: si guarda come operano, non si copiano. Non è consulenza finanziaria.</span></p></div><div class="sg-ws" id="sgList"><p class="k-note">Caricamento…</p></div><div id="sgProp"></div><div id="sgDet"></div>`;
  const [el, V] = await Promise.all([get("elenco.json"), get("validita.json").catch(() => null)]);   // validita.json è facoltativo
  S.V = V && V.wallet ? V : null;
  S.list = el.filter(w => w && /^0x[0-9a-f]{40}$/.test(w.indirizzo)); draw();
  // parametri per controlli e link diretti: ?sgw=2 (secondo wallet) · &tab=ora|ops|met · &w=1 apre la scheda su telefono · &vista=elenco
  const h = new URLSearchParams(location.search), w = S.list[Math.max(0, (+h.get("sgw") || 1) - 1)] || S.list[0];
  if (h.get("tab")) S.tab = h.get("tab");
  const open = h.get("vista") !== "elenco" && (h.has("w") || matchMedia("(min-width:900px)").matches);
  if (w && open) await pick(w.indirizzo, true); else if (w) { S.addr = w.indirizzo; S.open1 = false; draw(); }   // telefono: prima l'elenco, il file del wallet si scarica al tocco
  root.dataset.ready = "1";
})().catch(err => { root.innerHTML = `<p class="k-note">Dati dei wallet seguiti non disponibili: ${E(err.message)}</p>`; root.dataset.ready = "err"; });
})();
