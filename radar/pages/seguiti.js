// ============ WALLET SEGUITI (sezione #seguiti) ============
// File a parte: radar/dashboard.py lo pubblica come site/seguiti.js (con il CSS di radar/pages/seguiti.css davanti) e il template lo
// scarica alla prima apertura di #seguiti (sgLoad). Dati in site/seguiti/: elenco.json (wallet + riepilogo), <indirizzo>.json
// (radar/seguiti.py, ogni ora), se c'è, analisi_<indirizzo>.json (research/wallet_seguiti/analisi.py, descrizione con data) e, se c'è,
// validita.json (radar/seguiti_check.py: stato giornaliero di ogni wallet con il motivo, proposte di sostituzione).
// Tre viste: Ora · Operazioni · Metodo. Si descrive il comportamento del wallet: nessuna indicazione operativa.
// Dipende dai componenti k- del template: kStat kPill kSpark kRing kSide kRow kSheet nfIT.
//
// TEMPO REALE (20/12/2026). Con la vista #seguiti aperta e la scheda del browser visibile la pagina interroga direttamente l'API pubblica
// di Hyperliquid (POST https://api.hyperliquid.xyz/info, CORS aperto, nessuna chiave) e aggiorna posizioni, ordini e «Movimenti».
//   ogni 20 s, per ogni wallet di elenco.json: clearinghouseState (peso 2) su ogni dex attivo e frontendOpenOrders (peso 20) sugli stessi;
//             poi allMids (peso 2) una volta per dex delle monete in posizione o con ordini (prezzi di ora, distanza degli ordini)
//   ogni 60 s, per ogni wallet: userFillsByTime (peso 20 + 1 ogni 20 esecuzioni restituite) da dopo l'ultima esecuzione vista (prima: 24 ore)
//   una volta: perpDexs (peso 20); ogni 10 minuti clearinghouseState su tutti i dex per scoprire dove il wallet è attivo (peso 2 × dex)
// Peso stimato con 3 wallet e 2 dex attivi ciascuno (misurato il 20/12/2026 sull'API vera: 11 dex perp, ogni wallet attivo sul
// principale e su xyz): per giro 6 × 2 + 6 × 20 + allMids 3 × 2 = 138, 3 giri al minuto = 414, esecuzioni 3 × 20 = 60, scoperta dei dex
// 3 × 11 × 2 = 66 ogni 10 minuti (~7 al minuto) → ~480 al minuto. Primo giro (scoperta + esecuzioni delle 24 ore + perpDexs): 272.
// Limite dell'API: 1.200 al minuto per IP. La pagina conta il peso inviato nell'ultimo minuto e non supera BUDGET (600, metà del limite:
// resta posto per altre schede e per le altre pagine del sito che leggono Hyperliquid): se il ciclo successivo lo sforerebbe, aspetta.
// Errori (rete, HTTP, 429): backoff ×2 a partire da 40 s fino a 2 minuti, la barra in alto dice «Tempo reale in pausa, riprovo alle hh:mm»;
// al primo ciclo riuscito si torna a 20 s. Scheda nascosta o altra vista: nessuna richiesta. Interruttore in alto, scelta in localStorage.
// Nessun avviso Telegram: il tempo reale vive solo nella pagina aperta.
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
// ora locale (tempo reale): 14:03:21 · 14:03
const hmsL = t => new Date(t).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
const hmL = t => new Date(t).toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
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
  riduce_short: ["Riduce short", "−", "n"], chiude_short: ["Chiude short", "×", "n"], chiude_short_apre_long: ["Chiude short e apre long", "⇅", "l"], nessun_effetto: ["Nessun effetto", "·", "n"],
  compra_spot: ["Compra spot", "+", "n"], vende_spot: ["Vende spot", "−", "n"] };   // ultime due: solo esecuzioni spot nei Movimenti
const RUOLO = { stop_loss: ["Stop loss", "sl"], take_profit: ["Take profit", "tp"] };
// dati senza `azione` (file scritti prima del 15/12/2026): ogni ordine letto da solo rispetto alla posizione di ora
const azDi = (o, p) => { const m = p ? p.monete : 0, sg = o.lato === "compra" ? 1 : -1;
  if (!m) return o.riduce_solo ? "nessun_effetto" : sg > 0 ? "apre_long" : "apre_short";
  const lp = m > 0 ? "long" : "short"; if (m * sg > 0) return o.riduce_solo ? "nessun_effetto" : "aumenta_" + lp;
  return o.quantita && o.quantita < Math.abs(m) ? "riduce_" + lp : o.riduce_solo || o.quantita === Math.abs(m) ? "chiude_" + lp : `chiude_${lp}_apre_${lp === "long" ? "short" : "long"}`; };
const azB = (a, n) => { const z = AZ[a] || AZ.nessun_effetto; return `<span class="sg-az ${z[2]}"><b aria-hidden="true">${z[1]}</b>${z[0]}${n ? ` <i>×${nfIT(n)}</i>` : ""}</span>`; };
const ruoloB = r => RUOLO[r] ? `<span class="sg-rl ${RUOLO[r][1]}">${RUOLO[r][0]}</span>` : "";

// ---- tempo reale: funzioni pure (niente DOM, provate con node in tests/test_seguiti_live.py) ----
const fN = x => { const v = +x; return isFinite(v) ? v : 0; };
const sigN = (x, n = 8) => { const v = fN(x); return v ? Number(v.toPrecision(n)) : 0; };
const r2 = x => Number(fN(x).toFixed(2));   // come round(x, 2) di Python (cifra decimale esatta del numero binario)
// arrotondamento a un decimale come round() di Python (metà al pari: 6,25 → 6,2), per avere le stesse cifre di radar/seguiti.py
const round1 = x => { const m = x * 10, f = Math.floor(m); return (m - f === .5 ? (f % 2 ? f + 1 : f) : Math.round(m)) / 10; };
const dexOf = c => { c = String(c); return c.includes(":") ? c.split(":")[0] : ""; };
// voce di frontendOpenOrders → ordine in attesa (come radar/seguiti.py, ordine)
function hlOrd(o) {
  const testo = String(o.orderType || "Limit"), trig = !!o.isTrigger;
  const tipo = trig || /Stop|Take/.test(testo) ? (testo.includes("Take") ? "presa di profitto" : "stop") : "limite";
  const pL = fN(o.limitPx), pT = fN(o.triggerPx), px = trig ? (pT || pL) : pL, q = fN(o.sz) || fN(o.origSz);
  const out = { moneta: o.coin, dex: dexOf(o.coin), lato: o.side === "B" ? "compra" : "vende", tipo, prezzo: sigN(px), quantita: sigN(q),
    valore: r2(q * px), riduce_solo: !!o.reduceOnly, oid: o.oid, inserito_ms: o.timestamp || null };
  if (o.isPositionTpsl) out.su_tutta_la_posizione = true;
  return out;
}
// voce `position` di clearinghouseState → posizione aperta (come radar/seguiti.py, posizione)
function hlPos(p) { const szi = fN(p.szi);
  return { moneta: p.coin, dex: dexOf(p.coin), lato: szi > 0 ? "long" : "short", monete: szi, valore: r2(Math.abs(fN(p.positionValue))),
    ingresso: p.entryPx ? sigN(p.entryPx) : null, prezzo_liq: p.liquidationPx ? sigN(p.liquidationPx) : null, non_realizzato: r2(p.unrealizedPnl),
    leva: (p.leverage || {}).value ?? null, margine_usato: r2(p.marginUsed) }; }
// effetto sulla posizione (monete, + long / − short) che passa da `prima` a `dopo` (radar/seguiti.py, _azione)
function azDa(prima, dopo) {
  const e = 1e-12; if (Math.abs(dopo - prima) <= e) return "nessun_effetto";
  if (Math.abs(prima) <= e) return dopo > 0 ? "apre_long" : "apre_short";
  const lp = prima > 0 ? "long" : "short";
  if (prima * dopo > 0 && Math.abs(dopo) > Math.abs(prima)) return "aumenta_" + lp;
  if (Math.abs(dopo) <= e) return "chiude_" + lp;
  if (prima * dopo > 0) return "riduce_" + lp;
  return lp === "long" ? "chiude_long_apre_short" : "chiude_short_apre_long";
}
// cosa farebbe ogni ordine in attesa se eseguito: stessa sequenza di radar/seguiti.py, azioni_ordini (per moneta e verso, dal più vicino)
function azOrdini(ordini, posizioni) {
  const pos = {}; posizioni.forEach(p => { pos[p.moneta] = fN(p.monete); });
  const G = new Map();
  ordini.forEach((o, i) => { const d = o.distanza_pct, k = d == null ? o.moneta + "\u0001?\u0001" + i : o.moneta + "\u0001" + (d >= 0 ? "sopra" : "sotto");
    if (!G.has(k)) G.set(k, []); G.get(k).push(o); });
  G.forEach(L => { let cur = pos[L[0].moneta] || 0;
    L.slice().sort((a, b) => Math.abs(a.distanza_pct || 0) - Math.abs(b.distanza_pct || 0)).forEach(o => {
      let q = fN(o.quantita); const sg = o.lato === "compra" ? 1 : -1, solo = !!(o.riduce_solo || o.su_tutta_la_posizione);
      if (solo) { const rid = cur * sg < 0 ? Math.abs(cur) : 0; q = o.su_tutta_la_posizione || !q ? rid : Math.min(q, rid); }
      const dopo = cur + sg * q, a = azDa(cur, dopo);
      o.azione = a; o.posizione_dopo = dopo ? Number(dopo.toPrecision(10)) : 0;
      if (/^(riduce|chiude)/.test(a)) o.quota_posizione_pct = round1(100 * Math.min(Math.abs(cur), q) / Math.abs(cur));
      if ((o.tipo === "stop" || o.tipo === "presa di profitto") && /^(riduce|chiude)/.test(a) && !/apre_(short|long)$/.test(a)) o.ruolo = o.tipo === "stop" ? "stop_loss" : "take_profit";
      cur = dopo; }); });
  return ordini;
}
// esecuzione → azione, dal campo `dir` di Hyperliquid (Open/Close Long/Short, Long > Short, Short > Long, Buy/Sell spot) e dalla
// posizione prima (startPosition): Open su posizione nulla = apre, altrimenti aumenta; Close di tutta la posizione = chiude, altrimenti riduce.
// Altri valori (liquidazioni, regolamenti, deleveraging): dalla posizione prima e dopo
function dirAz(dir, start, sz, side) {
  const s = fN(start), q = Math.abs(fN(sz)), e = 1e-9 * Math.max(1, Math.abs(s)), nul = Math.abs(s) <= e, tutta = Math.abs(Math.abs(s) - q) <= e;
  switch (dir) {
    case "Open Long": return nul ? "apre_long" : "aumenta_long";
    case "Open Short": return nul ? "apre_short" : "aumenta_short";
    case "Close Long": return tutta ? "chiude_long" : "riduce_long";
    case "Close Short": return tutta ? "chiude_short" : "riduce_short";
    case "Long > Short": return "chiude_long_apre_short";
    case "Short > Long": return "chiude_short_apre_long";
    case "Buy": return "compra_spot";
    case "Sell": return "vende_spot";
  }
  return azDa(s, s + (side === "B" ? 1 : -1) * q);
}
const MV_UNISCI = 5 * 60e3;   // esecuzioni dello stesso ordine e verso a meno di 5 minuti l'una dall'altra: un solo movimento
// aggiunge a `mov` le esecuzioni non ancora viste (`visti`: tid), unite per ordine; `ora` = istante di arrivo (0 = storia, non evidenziata).
// Toglie i «cancellato» degli ordini che risultano eseguiti. Ritorna il numero di movimenti nuovi o aggiornati
function addFills(mov, fills, a, ora, visti) {
  let n = 0;
  fills.slice().sort((x, y) => x.time - y.time || x.tid - y.tid).forEach(f => {
    if (visti.has(f.tid)) return; visti.add(f.tid);
    const q = Math.abs(fN(f.sz)), px = fN(f.px), liq = !!(f.liquidation && String(f.liquidation.liquidatedUser || "").toLowerCase() === a);
    const m = mov.find(x => x.k === "fill" && x.a === a && x.oid === f.oid && x.dir === f.dir && x.moneta === f.coin && Math.abs(f.time - x.t) <= MV_UNISCI);
    if (m) { m.q += q; m.v += q * px; m.px = m.v / m.q; m.t = Math.max(m.t, f.time); m.pnl += fN(f.closedPnl); m.fee += fN(f.fee); m.liq = m.liq || liq;
      m.az = dirAz(m.dir, m.s0, m.q, m.lato); if (ora) m.arr = ora; }
    else mov.push({ id: "f" + f.tid, k: "fill", a, oid: f.oid, dir: f.dir, moneta: f.coin, lato: f.side, s0: fN(f.startPosition), q, px, v: q * px, t: f.time,
      pnl: fN(f.closedPnl), fee: fN(f.fee), liq, az: dirAz(f.dir, f.startPosition, q, f.side), arr: ora });
    for (let i = mov.length - 1; i >= 0; i--) { const x = mov[i];   // l'ordine «cancellato» era stato eseguito
      if (x.k === "ord-" && x.a === a && x.oids.includes(f.oid)) { x.oids = x.oids.filter(o => o !== f.oid); x.n--; if (!x.n) mov.splice(i, 1); } }
    n++; });
  return n;
}
// posizioni prima e ora ({moneta: {monete, valore}}) → movimenti: aperta, chiusa, invertita, cambio di dimensione ≥ soglia %
function posMov(prima, ora, a, t, soglia = 5) {
  const out = []; new Set(Object.keys(prima).concat(Object.keys(ora))).forEach(c => {
    const p = prima[c] ? fN(prima[c].monete) : 0, n = ora[c] ? fN(ora[c].monete) : 0;
    if (Math.abs(n - p) <= 1e-12) return;
    const pc = p && n && p * n > 0 ? (Math.abs(n) / Math.abs(p) - 1) * 100 : null;
    if (pc != null && Math.abs(pc) < soglia) return;
    out.push({ id: `p${t}${c}`, k: "pos", a, moneta: c, az: azDa(p, n), prima: p, dopo: n, pct: pc, v: (n ? ora[c] : prima[c]).valore || 0, t, arr: t }); });
  return out;
}
// ordini prima e ora (Map oid → ordine con `azione`) → nuovi e spariti; spariti già eseguiti (`eseguiti`: oid delle esecuzioni) esclusi.
// Più di 3 ordini nuovi (o spariti) sulla stessa moneta nello stesso giro: un movimento solo
function ordMov(prima, ora, a, t, eseguiti) {
  const out = [], grp = (k, L) => { const by = {}; L.forEach(o => { (by[o.moneta] = by[o.moneta] || []).push(o); });
    Object.entries(by).forEach(([c, O]) => { const one = O.length <= 3 ? O.map(o => [o]) : [O];
      one.forEach(G => { const o = G[0], az = G.every(x => x.azione === o.azione) ? o.azione : null, ps = G.map(x => x.prezzo);
        out.push({ id: `${k}${t}${o.oid}`, k, a, moneta: c, n: G.length, oids: G.map(x => x.oid), az, lato: G.every(x => x.lato === o.lato) ? o.lato : null,
          tipo: o.tipo, px: o.prezzo, q: o.quantita, dist: o.distanza_pct ?? null, lo: Math.min(...ps), hi: Math.max(...ps), v: G.reduce((s, x) => s + (x.valore || 0), 0), t, arr: t }); }); }); };
  grp("ord+", [...ora.values()].filter(o => !prima.has(o.oid)));
  grp("ord-", [...prima.values()].filter(o => !ora.has(o.oid) && !eseguiti.has(o.oid)));
  return out;
}
// ---- fine funzioni pure del tempo reale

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
    kStat("Valore del conto", usdC(v), d._live ? "stima dal vivo · " + hmsL(d._live) : "aggiornato il " + dm(d.aggiornato_il) + " alle " + hm(d.aggiornato_il) + " UTC") +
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
  return `<b>Oggi</b> (${d._live ? `dati dal vivo delle ${hmsL(d._live)}` : `dati del ${dm(d.aggiornato_il)} alle ${hm(d.aggiornato_il)} UTC`}): esposizione ${usdC(c.esposizione)} su un conto di ${usdC(c.valore_totale)} (${nfIT(pct(c.esposizione, c.valore_totale), 0)}%).${top}${oo}`;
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
  `<p class="k-note">Gli ordini sono in sequenza, dal più vicino al prezzo: ognuno parte dalla posizione lasciata dai precedenti dalla stessa parte del prezzo (sopra e sotto si leggono separatamente). La parte tolta è sulla posizione di quel momento. Si vedono solo gli ordini in attesa adesso, non quelli inseriti e poi cancellati. ${d._live ? `Ordini e prezzi dal vivo, letti alle ${hmsL(d._live)} (ora locale).` : `Prezzi letti il ${dm(d.aggiornato_il)} alle ${hm(d.aggiornato_il)} UTC.`}</p></div>`;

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
  const body = S.tab === "ora" ? bMovW() + bPos(d, X) + bChart(d) + bOrd(d, X) : S.tab === "ops" ? bOps(d, X) + bRes(d, X) + bFlu(d) : bMetodo(d, X) + bLim(d, X);
  return back + warn(d) + `<div class="sg-grid">${bHead(d, X)}${bVal(d)}</div>${tabs}<div class="sg-grid" role="tabpanel">${body}</div>`;
}
const draw = () => { root.querySelector("#sgList").innerHTML = listHtml(); root.querySelector("#sgMov").innerHTML = movCard("sgMovA", null); root.querySelector("#sgProp").innerHTML = propHtml();
  root.querySelector("#sgDet").innerHTML = S.addr ? detHtml() : ""; root.dataset.open = S.open1 ? "1" : "0"; barra(); };
async function load(a) {
  if (S.D[a]) return S.D[a];
  const w = S.list.find(x => x.indirizzo === a) || {}, d = await get(a + ".json");
  d._analisi = null; if (w.analisi) try { d._analisi = await get(w.analisi); } catch (_) {}   // facoltativa: senza, la scheda usa i dati calcolati
  d._X = derive(d); S.D[a] = d; vivo(a); return d;   // con il tempo reale acceso la scheda parte già dai dati dal vivo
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

// ---- tempo reale: richieste a Hyperliquid, stato per wallet, barra in alto, Movimenti (pesi e intervalli in testa al file)
const HL = "https://api.hyperliquid.xyz/info";
const LT = window.__sgLiveTest || {};   // solo per i test: intervalli ridotti
const LV = { on: true, t: null, busy: false, base: LT.stato || 20e3, fillsMs: LT.fills || 60e3, max: LT.max || 120e3, rescan: LT.rescan || 600e3,
  budget: LT.budget || 600, delay: 0, next: 0, err: null, ok: 0, dexAll: null, W: {}, mov: [], wlog: [], last: 0, n: { "*": 12 }, flash: null };
const PESO = { clearinghouseState: 2, allMids: 2, perpDexs: 20, frontendOpenOrders: 20, userFillsByTime: 20 };
try { LV.on = localStorage.getItem("radarSg.live") !== "0"; } catch (_) {}
const pesoMin = () => { const t = Date.now() - 60e3; LV.wlog = LV.wlog.filter(x => x[0] > t); return LV.wlog.reduce((s, x) => s + x[1], 0); };
async function hl(body) {
  LV.wlog.push([Date.now(), PESO[body.type] || 20]);
  const ac = new AbortController(), to = setTimeout(() => ac.abort(), 12e3);
  try { const r = await fetch(HL, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), signal: ac.signal, cache: "no-store" });
    if (!r.ok) throw new Error(r.status === 429 ? "troppe richieste (429)" : "HTTP " + r.status);
    const j = await r.json();
    if (body.type === "userFillsByTime" && Array.isArray(j)) LV.wlog.push([Date.now(), Math.floor(j.length / 20)]);   // peso in più per le righe
    return j; }
  finally { clearTimeout(to); }
}
const wSt = a => LV.W[a] = LV.W[a] || { dex: new Set([""]), scan: 0, pos: null, ord: null, fillsAt: 0, lastFill: 0, tids: new Set(), oids: new Set(), real: 0, live: null };
const r0 = w => w._r0 || w.riepilogo || null;   // riepilogo del giro orario, mai toccato
const dArg = d => d ? { dex: d } : {};
// un wallet: stato su ogni dex attivo (su tutti, alla scoperta), ordini sugli stessi, esecuzioni ogni 60 s
async function cicloW(w, now) {
  const a = w.indirizzo, st = wSt(a), full = now - st.scan >= LV.rescan, dexes = full ? LV.dexAll : [...st.dex];
  const cs = await Promise.all(dexes.map(d => hl({ type: "clearinghouseState", user: a, ...dArg(d) }).then(x => [d, x || {}])));
  const pos = [], perDex = [];
  cs.forEach(([d, x]) => { const v = fN((x.marginSummary || {}).accountValue), P = (x.assetPositions || []).filter(p => fN(p.position.szi));
    if (v || P.length) perDex.push({ dex: d, valore: v }); P.forEach(p => pos.push(hlPos(p.position))); });
  if (full) { const doc = S.D[a], dd = doc ? [].concat(((doc.conto || {}).per_dex || []).map(x => x.dex), (doc._h || doc).ordini.map(o => o.dex || "")) : [];
    st.dex = new Set([""].concat(perDex.map(x => x.dex), dd).filter(x => LV.dexAll.includes(x))); st.scan = now; }
  const oo = await Promise.all([...st.dex].map(d => hl({ type: "frontendOpenOrders", user: a, ...dArg(d) })));
  const seen = new Set(), ord = []; oo.forEach(L => (L || []).forEach(o => { if (!seen.has(o.oid)) { seen.add(o.oid); ord.push(hlOrd(o)); } }));
  let fills = null;
  if (now - st.fillsAt >= LV.fillsMs - 500) {
    fills = await hl({ type: "userFillsByTime", user: a, startTime: st.lastFill || now - 864e5, aggregateByTime: true }) || [];
    st.fillsAt = now; }
  return { w, a, st, pos, perDex, ord, fills };
}
async function ciclo() {
  const now = Date.now();
  if (!LV.dexAll) { try { LV.dexAll = [""].concat((await hl({ type: "perpDexs" }) || []).filter(d => d && d.name).map(d => d.name)); } catch (e) { LV.dexAll = [""]; throw e; } }
  const R = await Promise.allSettled(S.list.map(w => cicloW(w, now))), ok = R.filter(r => r.status === "fulfilled").map(r => r.value);
  // prezzi di ora: allMids dei dex delle monete in posizione o con ordini (una richiesta per dex, senza indirizzo)
  const coins = new Set(); ok.forEach(r => { r.pos.forEach(p => coins.add(p.moneta)); r.ord.forEach(o => coins.add(o.moneta)); });
  const mids = {}, dx = [...new Set([...coins].map(dexOf))];
  await Promise.all(dx.map(d => hl({ type: "allMids", ...dArg(d) }).then(m => Object.assign(mids, m || {})).catch(() => {})));
  ok.forEach(r => applica(r, mids, now));
  const bad = R.find(r => r.status === "rejected"); if (bad) throw bad.reason;
}
// risposta di un wallet → stato dal vivo, movimenti, documento della scheda aggiornato
function applica({ w, a, st, pos, perDex, ord, fills }, mids, now) {
  const prezzi = {}; pos.forEach(p => { prezzi[p.moneta] = fN(mids[p.moneta]) || (p.monete ? p.valore / Math.abs(p.monete) : 0); });
  ord.forEach(o => { const px = fN(mids[o.moneta]) || prezzi[o.moneta]; if (px) { prezzi[o.moneta] = px; if (o.prezzo) { o.prezzo_ora = px; o.distanza_pct = r2(100 * (o.prezzo / px - 1)); } } });
  azOrdini(ord, pos);
  const h0 = Date.parse((r0(w) || {}).aggiornato_il) || 0;
  if (fills) { const first = !st.lastFill;
    fills.forEach(f => { if (!st.tids.has(f.tid)) { st.oids.add(f.oid); if (f.time > h0) st.real += fN(f.closedPnl) - fN(f.fee); } st.lastFill = Math.max(st.lastFill, f.time); });
    if (addFills(LV.mov, fills, a, first ? 0 : now, st.tids) && !first) LV.flash = now; }
  const P = {}; pos.forEach(p => { P[p.moneta] = { monete: p.monete, valore: p.valore }; });
  const O = new Map(ord.map(o => [o.oid, o]));
  const nuovi = [].concat(st.pos ? posMov(st.pos, P, a, now) : [], st.ord ? ordMov(st.ord, O, a, now, st.oids) : []);
  if (nuovi.length) { LV.mov.push(...nuovi); LV.flash = now; }
  LV.mov.sort((x, y) => y.t - x.t); if (LV.mov.length > 400) LV.mov.length = 400;
  st.pos = P; st.ord = O;
  st.live = { posizioni: pos.sort((x, y) => y.valore - x.valore), ordini: ord.sort((x, y) => x.moneta < y.moneta ? -1 : x.moneta > y.moneta ? 1 : y.prezzo - x.prezzo), prezzi, perDex, t: now };
  vivo(a);
}
// applica lo stato dal vivo all'elenco e, se scaricato, al documento del wallet (l'originale orario resta in _h / _r0)
function vivo(a) {
  const w = S.list.find(x => x.indirizzo === a), st = LV.W[a], L = st && st.live; if (!w || !L) return;
  const esp = r2(sum(L.posizioni, p => p.valore)), nr = r2(sum(L.posizioni, p => p.non_realizzato)), r = r0(w);
  if (r) { w._r0 = r; w.riepilogo = Object.assign({}, r, { n_posizioni: L.posizioni.length, n_ordini: L.ordini.length, esposizione: esp,
    valore_conto: r.valore_conto != null ? r2(r.valore_conto + nr - (r.non_realizzato || 0) + st.real) : r.valore_conto }); }
  const d = S.D[a]; if (!d) return;
  d._h = d._h || { posizioni: d.posizioni, ordini: d.ordini, prezzi: d.prezzi, conto: d.conto };
  const c = d._h.conto || {}, base = c.tipo_conto === "unifiedAccount" || c.tipo_conto === "portfolioMargin" ? c.valore_totale : sum(L.perDex, x => x.valore);
  const vt = c.valore_totale != null ? r2(c.valore_totale + nr - (c.non_realizzato || 0) + st.real) : c.valore_totale;
  d.posizioni = L.posizioni; d.ordini = L.ordini; d.prezzi = Object.assign({}, d._h.prezzi, L.prezzi);
  const lb = base === c.valore_totale ? vt : base;
  d.conto = Object.assign({}, c, { esposizione: esp, non_realizzato: nr, valore_totale: vt, leva_effettiva: lb ? Math.round(esp / lb * 1000) / 1000 : c.leva_effettiva });
  d._live = L.t; d._X = derive(d);
}
function orario() {   // tempo reale spento: ogni documento torna ai dati del giro orario
  S.list.forEach(w => { if (w._r0) w.riepilogo = w._r0; });
  Object.values(S.D).forEach(d => { if (d._h) { Object.assign(d, d._h); d._h = null; d._live = null; d._X = derive(d); } });
}
// niente richieste dietro la schermata di accesso (#authGate visibile: non autenticati o sessione scaduta; verifica sul sito del 20/12)
const gateAperto = () => { const g = document.getElementById("authGate"); return !!(g && !g.hidden); };
const attivo = () => LV.on && !root.hidden && !gateAperto() && document.visibilityState === "visible" && S.list.length > 0;
function pianifica(ms) { clearTimeout(LV.t); LV.t = setTimeout(giro, Math.max(0, ms)); }
async function giro() {
  LV.t = null; if (!attivo() || LV.busy) return barra();
  const p = pesoMin(); if (LV.last && p + LV.last > LV.budget) { const t0 = LV.wlog[0] ? LV.wlog[0][0] + 60e3 - Date.now() : 1e3; LV.next = Date.now() + t0; barra(); return pianifica(t0 + 50); }
  LV.busy = true; const n0 = LV.wlog.length;
  try { await ciclo(); LV.err = null; LV.delay = 0; LV.ok = Date.now(); }
  catch (e) { LV.err = (e && e.name === "AbortError") ? "nessuna risposta" : (e && e.message) || "errore"; LV.delay = Math.min(LV.max, LV.delay ? LV.delay * 2 : LV.base * 2); }
  LV.last = sum(LV.wlog.slice(n0), x => x[1]) || LV.last;   // peso dell'ultimo giro: serve a non sforare BUDGET al prossimo
  LV.busy = false; LV.next = Date.now() + (LV.err ? LV.delay : LV.base);
  root.dataset.sgPeso = String(pesoMin());
  ridisegna(); if (attivo()) pianifica(LV.next - Date.now());
}
function sveglia() {
  if (attivo()) { if (!LV.t && !LV.busy) pianifica(LV.next - Date.now()); } else { clearTimeout(LV.t); LV.t = null; }
  barra();
}
// barra in alto: punto verde «In tempo reale · aggiornato hh:mm:ss», pausa con l'ora del nuovo tentativo, o dati del giro orario
function statoBarra() {
  const H = S.list.map(w => Date.parse((r0(w) || {}).aggiornato_il)).filter(isFinite), h = H.length ? Math.max(...H) : null;
  const orarioT = h ? `Dati dell'ultimo giro orario delle ${hmL(h)}` : "Dati del giro orario";
  if (!LV.on) return ["off", orarioT];
  if (LV.err) return ["err", `Tempo reale in pausa, riprovo alle ${hmL(LV.next)}`];
  if (document.visibilityState !== "visible") return ["hid", "Tempo reale in pausa: scheda non visibile"];
  if (!LV.ok) return ["wait", "Collegamento in tempo reale…"];
  return ["on", `In tempo reale · aggiornato ${hmsL(LV.ok)}`];
}
const barHtml = () => `<div class="sg-lv"><i class="dot" aria-hidden="true"></i><span class="tx"></span>` +
  `<button type="button" class="sg-sw" role="switch" aria-checked="false" data-sw="1"><span class="tr" aria-hidden="true"><i></i></span><span class="lb">Tempo reale</span></button></div>`;
function barra() {
  const b = root.querySelector("#sgLive .sg-lv"); if (!b) return;
  const [k, t] = statoBarra(); b.dataset.st = k; root.dataset.live = k;
  const tx = b.querySelector(".tx"); if (tx.textContent !== t) tx.textContent = t;
  b.querySelector(".sg-sw").setAttribute("aria-checked", String(LV.on));
}
// ---- Movimenti: esecuzioni delle ultime 24 ore, posizioni e ordini confrontati a ogni giro
// quantità nei Movimenti senza zeri in coda: 2 · 12,5 · 0,0035 · 1,6 M
const qtyM = x => { const a = Math.abs(x); if (a >= 1e6) return nfIT(a / 1e6, 2) + " M"; if (a >= 100) return nfIT(a, 0);
  return nfIT(a, a >= 10 ? 2 : a >= 1 ? 3 : 5).replace(/(,\d*?[1-9])0+$|,0+$/, "$1"); };
const KIND = { fill: "eseguito", pos: "posizione", "ord+": "ordine nuovo", "ord-": "ordine cancellato" };
const quandoL = t => { const d = new Date(t), o = new Date(); return d.toDateString() === o.toDateString() ? hmsL(t) : d.toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit" }) + " " + hmL(t); };
function mvRow(m, conW, now) {
  const w = conW ? (S.list.find(x => x.indirizzo === m.a) || {}).nome : "", lt = m.lato === "B" || m.lato === "compra" ? "acquisto" : m.lato ? "vendita" : "";
  let k = KIND[m.k], det;
  if (m.k === "fill") { if (m.liq) k = "liquidazione"; det = `${lt} ${qtyM(m.q)} a ${pxF(m.px)}${Math.abs(m.pnl) >= 1 ? ` · realizzato ${usdS(m.pnl)}` : ""}`; }
  else if (m.k === "pos") det = !m.prima ? `ora ${qtyM(m.dopo)} ${E(nm(m.moneta))}` : !m.dopo ? `era ${qtyM(m.prima)} ${E(nm(m.moneta))}` : `da ${qtyM(m.prima)} a ${qtyM(m.dopo)}${m.pct != null ? ` (${pcF(m.pct, Math.abs(m.pct) < 10 ? 1 : 0)})` : ""}`;
  else { if (m.n > 1) k = `${m.n} ${m.k === "ord+" ? "ordini nuovi" : "ordini cancellati"}`;
    det = m.n > 1 ? `${lt ? lt + " · " : ""}da ${pxF(m.lo)} a ${pxF(m.hi)}` : `${lt}${m.tipo && m.tipo !== "limite" ? ` (${m.tipo})` : ""} ${qtyM(m.q)} a ${pxF(m.px)}${m.dist != null ? ` · ${pcD(m.dist)} dal prezzo` : ""}`; }
  const age = m.arr ? now - m.arr : 1e9, nw = age < 8e3 ? ` nw" style="animation-delay:-${(age / 1e3).toFixed(1)}s` : "";
  return `<div class="sg-mv${m.k === "ord-" ? " cx" : ""}${nw}" data-k="${m.k}"><span class="t"><b>${E(nm(m.moneta))}</b><span class="kd">${k}</span>${w ? `<span class="wn">${E(w)}</span>` : ""}</span>` +
    `<b class="v">${m.v ? usdC(m.v) : ""}</b><span class="d">${m.az ? azB(m.az) : ""}<span>${det}</span></span><time>${quandoL(m.t)}</time></div>`;
}
function movHtml(a) {
  const key = a || "*", n = LV.n[key] || 12, conW = !a && S.list.length > 1;
  if (!LV.on) return `<p class="k-note">Tempo reale spento: accendilo in alto per vedere le esecuzioni delle ultime 24 ore e i movimenti man mano che arrivano.</p>`;
  if (!LV.ok && !LV.mov.length) return `<p class="k-note">${LV.err ? "Movimenti non ancora arrivati: il tempo reale è in pausa." : "Caricamento dei movimenti…"}</p>`;
  const M = LV.mov.filter(m => !a || m.a === a), now = Date.now();
  if (!M.length) return `<p class="k-ans">Nessun movimento nelle ultime 24 ore${a ? "" : " sui wallet seguiti"}.</p>`;
  return `<div class="sg-mvL">${M.slice(0, n).map(m => mvRow(m, conW, now)).join("")}</div>` +
    (M.length > n ? `<div class="sg-more"><button type="button" class="sg-txt" data-mv="${E(key)}">Mostra altri ${Math.min(20, M.length - n)} (${M.length - n} restanti)</button></div>` : "") +
    `<p class="k-note">Esecuzioni delle ultime 24 ore; posizioni (cambi dal 5%) e ordini confrontati a ogni aggiornamento da quando la pagina è aperta. Ora locale.</p>`;
}
const movCard = (id, a) => `<section class="k-card sg-card full sg-mvC" id="${id}" aria-labelledby="${id}H"><header><h2 class="k-h" id="${id}H">Movimenti</h2></header><div class="sg-mvB">${movHtml(a)}</div></section>`;
function bMovW() { return movCard("sgMovW", S.addr); }
// aggiorna solo i pezzi toccati dal tempo reale, senza togliere il fuoco a chi sta usando la pagina
function sost(sel, html, inner) { const el = root.querySelector(sel); if (!el || el.contains(document.activeElement)) return;
  if (inner) { if (el.innerHTML !== html) el.innerHTML = html; } else el.outerHTML = html; }
function ridisegna() {
  barra();
  sost("#sgList", listHtml(), true);
  sost("#sgMov .sg-mvB", movHtml(null), true);
  sost("#sgMovW .sg-mvB", movHtml(S.addr), true);
  const d = S.D[S.addr];
  if (d && !S.err) { const X = d._X; sost("#sgHead", bHead(d, X)); if (S.tab === "ora") { sost("#sgPos", bPos(d, X)); sost("#sgOrd", bOrd(d, X)); } }
  if (LV.flash) { const f = LV.flash; LV.flash = null; setTimeout(() => { if (!LV.flash) { sost("#sgMov .sg-mvB", movHtml(null), true); sost("#sgMovW .sg-mvB", movHtml(S.addr), true); } }, Math.max(0, f + 8100 - Date.now())); }
}
root.addEventListener("click", e => {
  let b;
  if ((b = e.target.closest("[data-sw]"))) { LV.on = !LV.on; try { localStorage.setItem("radarSg.live", LV.on ? "1" : "0"); } catch (_) {}
    if (!LV.on) { clearTimeout(LV.t); LV.t = null; LV.err = null; LV.delay = 0; LV.ok = 0; LV.mov = []; LV.W = {}; LV.next = 0; orario(); }
    const f = document.activeElement; draw(); barra(); const s = root.querySelector("[data-sw]"); if (f && f.dataset && f.dataset.sw && s) s.focus();
    sveglia(); return; }
  if ((b = e.target.closest("[data-mv]"))) { const k = b.dataset.mv; LV.n[k] = (LV.n[k] || 12) + 20;
    const box = k === "*" ? root.querySelector("#sgMov .sg-mvB") : root.querySelector("#sgMovW .sg-mvB"); if (box) box.innerHTML = movHtml(k === "*" ? null : k); }
});
document.addEventListener("visibilitychange", sveglia);
new MutationObserver(sveglia).observe(root, { attributes: true, attributeFilter: ["hidden"] });
{ const g = document.getElementById("authGate"); if (g) new MutationObserver(sveglia).observe(g, { attributes: true, attributeFilter: ["hidden"] }); }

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
  root.innerHTML = `<div class="sg-top"><span class="cap">Hyperliquid</span><h1>Wallet seguiti</h1><p class="sg-warn">${ico("warn")}<span>Contesto, non segnale: si guarda come operano, non si copiano. Non è consulenza finanziaria.</span></p></div><div id="sgLive">${barHtml()}</div><div class="sg-ws" id="sgList"><p class="k-note">Caricamento…</p></div><div id="sgMov"></div><div id="sgProp"></div><div id="sgDet"></div>`;
  const [el, V] = await Promise.all([get("elenco.json"), get("validita.json").catch(() => null)]);   // validita.json è facoltativo
  S.V = V && V.wallet ? V : null;
  S.list = el.filter(w => w && /^0x[0-9a-f]{40}$/.test(w.indirizzo)); draw();
  // parametri per controlli e link diretti: ?sgw=2 (secondo wallet) · &tab=ora|ops|met · &w=1 apre la scheda su telefono · &vista=elenco
  const h = new URLSearchParams(location.search), w = S.list[Math.max(0, (+h.get("sgw") || 1) - 1)] || S.list[0];
  if (h.get("tab")) S.tab = h.get("tab");
  const open = h.get("vista") !== "elenco" && (h.has("w") || matchMedia("(min-width:900px)").matches);
  if (w && open) await pick(w.indirizzo, true); else if (w) { S.addr = w.indirizzo; S.open1 = false; draw(); }   // telefono: prima l'elenco, il file del wallet si scarica al tocco
  root.dataset.ready = "1"; sveglia();
})().catch(err => { root.innerHTML = `<p class="k-note">Dati dei wallet seguiti non disponibili: ${E(err.message)}</p>`; root.dataset.ready = "err"; });
})();
