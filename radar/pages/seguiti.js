// ============ COPYTRADING, già «Wallet seguiti» (sezione #seguiti) ============
// File a parte: radar/dashboard.py lo pubblica come site/seguiti.js (con il CSS di radar/pages/seguiti.css davanti) e il template lo
// scarica alla prima apertura di #seguiti (sgLoad). Dal 23/12/2026 la pagina apre su Wallet 3 (PRIMO) e, con un selettore, mostra anche i
// wallet solo osservati: voci di elenco.json con "seguito": false e "mostra": true (niente avvisi; "nota" = riga sotto il
// selettore) e i trader di pump.fun di pump.json (tipo "pump", radar/pumpfun.py: scheda propria). WALLET è quello scelto, ricordato in localStorage radarSg.w. Prima, dal 22/12/2026, mostrava solo Wallet 3 (richiesta dell'utente: «manteniamo solo
// wallet 3 […] Capire bene quando apre short chiude short, apre long chiude long»). Dati letti da site/seguiti/: elenco.json (le voci
// mostrate), <WALLET>.json (radar/seguiti.py, ogni ora) e, se c'è, copia_carta.json (radar/copia_carta.py). Nessun file di altri wallet.
// Pagina: testata (valore, risultato, long contro short) · schede Movimenti (lista e grafico delle operazioni nel tempo), Posizioni, Ordini ·
// «Approfondimenti» richiusi (rendimento, simulazione sulla carta, metodo). Si descrive cosa fa il wallet: nessuna indicazione operativa.
// Colori della pagina: long = --sgL (indaco), short = --sgS (arancio); verde e rosso solo per guadagno e perdita (seguiti.css).
// Dipende dai componenti del template: kStat kPill kSide kRow kSheet nfIT, .seg .k-card .k-det.
//
// TEMPO REALE (20/12/2026). Con la vista #seguiti aperta e la scheda del browser visibile la pagina interroga direttamente l'API pubblica
// di Hyperliquid (POST https://api.hyperliquid.xyz/info, CORS aperto, nessuna chiave), solo per il wallet mostrato (WALLET).
//   ogni 20 s: clearinghouseState (peso 2) su ogni dex attivo e frontendOpenOrders (peso 20) sugli stessi; poi allMids (peso 2) per dex
//   ogni 60 s, o subito se una posizione è cambiata: userFillsByTime (peso 20 + 1 ogni 20 esecuzioni) da dopo l'ultima esecuzione nota
//   una volta: perpDexs (peso 20); ogni 10 minuti clearinghouseState su tutti i dex per scoprire dove il wallet è attivo (peso 2 × dex)
// Storia e tempo reale senza doppioni: il file orario contiene tutte le esecuzioni fino a copertura_al; dal vivo si leggono solo quelle
// successive e `unisci` le aggiunge alle operazioni con le stesse regole di radar/seguiti.py (ricostruisci). Lista, grafico e dettaglio
// leggono tutti le operazioni unite.
// Peso stimato con 3 dex attivi: 3 × 2 + 3 × 20 + 3 × 2 = 72 a giro, 3 giri al minuto = 216, più 20 per le esecuzioni: ~240 al minuto su
// un limite di 1.200 per IP. La pagina conta il peso inviato nell'ultimo minuto e non supera BUDGET (600): se il ciclo successivo lo
// sforerebbe, aspetta.
// Errori (rete, HTTP, 429): backoff ×2 a partire da 40 s fino a 2 minuti, la barra in alto dice «Tempo reale in pausa, riprovo alle hh:mm»;
// al primo ciclo riuscito si torna a 20 s. Scheda nascosta o altra vista: nessuna richiesta. Interruttore in alto, scelta in localStorage.
// Nessun avviso Telegram: il tempo reale vive solo nella pagina aperta.
(() => {
const PRIMO = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352";   // Wallet 3: il trader seguito, sempre il primo
let WALLET = PRIMO, WS = [];   // wallet mostrato · voci di elenco.json fra cui scegliere
const TITOLO = "CopyTrading";   // nome della sezione (22/12/2026); l'hash resta #seguiti
const BASE = "seguiti/";
const root = document.getElementById("v-seguiti");
if (!root || root.dataset.sg) return;
root.dataset.sg = "1";
// d = documento del wallet · tab = scheda · az = filtro della lista (chiave di QUATTRO o null) · tutti = anche aumenti e riduzioni ·
// n = righe della lista · per = giorni del grafico (0 = tutto) · so = ordine delle tabelle · xp = moneta degli ordini aperta
const S = { d: null, nome: "", CC: null, tab: "mov", az: null, tutti: false, n: 12, per: "90", so: {}, xp: null, err: null };
try { S.tab = localStorage.getItem("radarSg.tab") || "mov"; } catch (_) {}
const E = t => String(t == null ? "" : t).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
const ico = n => `<svg aria-hidden="true"><use href="#i-${n}"/></svg>`;

// ---- formati: dollari, prezzi, date (sempre ora italiana), durate
const sgn = x => x > 0 ? "+" : x < 0 ? "−" : "";
const usdC = x => { const a = Math.abs(x || 0); return a >= 1e6 ? "$" + nfIT(a / 1e6, 2) + " M" : "$" + nfIT(Math.round(a)); };   // $2,64 M · $98.629
const usdN = x => (x < 0 ? "−" : "") + usdC(x), usdS = x => (Math.round(x || 0) ? sgn(x) : "") + usdC(x);
const cls = x => x > 0 ? "pos" : x < 0 ? "neg" : "";
const pxF = x => { if (x == null || !isFinite(x)) return "–"; const a = Math.abs(x); if (a >= 1000) return nfIT(x, 0); if (a >= 100) return nfIT(x, 1); if (a >= 1) return nfIT(x, 2);
  if (!a) return "0"; return nfIT(x, Math.min(8, 2 - Math.floor(Math.log10(a)))); };
const qtyF = x => { const a = Math.abs(x); return a >= 1e6 ? nfIT(a / 1e6, 2) + " M" : a >= 100 ? nfIT(a, 0) : nfIT(a, a >= 1 ? 2 : 4); };
const pcF = (x, d = 0) => x == null || !isFinite(x) ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + nfIT(Math.abs(x), d) + "%";
const pcD = x => pcF(x, Math.abs(x) < 20 ? 1 : 0);
const RM = { timeZone: "Europe/Rome" };
const dT = v => new Date(typeof v === "number" ? v : Date.parse(v));
const dF = (v, o) => { const t = dT(v); return isNaN(t) ? "–" : t.toLocaleString("it-IT", { ...o, ...RM }); };
const dmy = v => dF(v, { day: "2-digit", month: "2-digit", year: "2-digit" });
const dm = v => dF(v, { day: "2-digit", month: "2-digit" });
// apertura → chiusura: anno anche sull'apertura se cade in un altro anno (19/12/25 → 17/11/26, non «19/12 → 17/11/26»)
const span = (a, b) => `${dmy(a).slice(-2) !== dmy(b).slice(-2) ? dmy(a) : dm(a)} → ${dmy(b)}`;
const hm = v => dF(v, { hour: "2-digit", minute: "2-digit" });
const hms = v => dF(v, { hour: "2-digit", minute: "2-digit", second: "2-digit" });
// giorno in parole: «Oggi», «Ieri», «lunedì 21 dicembre» (con l'anno se non è quello in corso)
const giornoT = (t, ora = Date.now()) => { const k = dmy(t); if (k === dmy(ora)) return "Oggi"; if (k === dmy(ora - 864e5)) return "Ieri";
  return dF(t, Object.assign({ weekday: "long", day: "numeric", month: "long" }, k.slice(-2) !== dmy(ora).slice(-2) ? { year: "numeric" } : {})); };
const durF = h => h == null ? "–" : h < 1 ? "meno di 1 ora" : h < 48 ? Math.round(h) + " ore" : Math.round(h / 24) + " giorni";
const median = a => { const s = a.filter(x => x != null && isFinite(x)).sort((x, y) => x - y), n = s.length; return n ? (n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2) : null; };
// plurale: pl(1, "volta", "volte") → "1 volta"; pl(3, …) → "3 volte" (05/12/2026: «1 aperte», «1 volte»)
const pl = (n, uno, piu) => `${nfIT(n)} ${n === 1 ? uno : piu}`;
const sum = (a, f) => a.reduce((s, x) => s + (f(x) || 0), 0);
const pct = (a, b) => b ? a / b * 100 : 0;
const NAMES = { "xyz:SILVER": "Argento", "xyz:GOLD": "Oro", "xyz:SP500": "S&P 500", "xyz:BRENTOIL": "Petrolio Brent", "xyz:CL": "Petrolio WTI", "xyz:XYZ100": "Nasdaq 100" };
const nm = m => NAMES[m] || String(m).replace(/^[a-z]+:/, "").replace(/^k(?=[A-Z])/, "");
const short = a => a.slice(0, 6) + "…" + a.slice(-4);
const MESI = ["gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic"];
const get = async u => { const r = await fetch(BASE + u, { cache: "no-cache" }); if (!r.ok) throw new Error(u + " HTTP " + r.status); return r.json(); };
const CF = { liquidazione: ["liquidata", "warn"], regolamento: ["chiusa d'ufficio: contratto ritirato"], incerta: ["chiusura forzata incerta", "warn"] };
// tabelle (21/12/2026): dollari abbreviati $12,3k · $878k · $1,20 M, valore pieno nel title; frazioni (0,155) in percentuale
const usdA = x => { const a = Math.abs(x || 0); return a >= 1e6 ? "$" + nfIT(a / 1e6, 2) + " M" : a >= 1e4 ? "$" + nfIT(a / 1e3, a >= 1e5 ? 0 : 1) + "k" : "$" + nfIT(Math.round(a)); };
const usdF = (x, s) => (s ? (Math.round(x || 0) ? sgn(x) : "") : x < 0 ? "−" : "") + "$" + nfIT(Math.round(Math.abs(x || 0)));
const nU = (x, s) => x == null || !isFinite(x) ? "–" : `<span title="${usdF(x, s)}">${s ? (Math.round(x) ? sgn(x) : "") : x < 0 ? "−" : ""}${usdA(x)}</span>`;
const fr = (x, d = 1) => x == null || !isFinite(x) ? "–" : pcF(x * 100, d);
const pq = x => x == null || !isFinite(x) ? "–" : nfIT(x * 100, 0) + "%";   // quota senza segno (vinte, quote)
const levF = x => x == null || !isFinite(x) ? "–" : nfIT(x, x >= 10 ? 0 : x >= 1 ? 1 : 2) + "×";

// ---- cosa fa un movimento o cosa farebbe un ordine: parola, freccia, colore del lato (l = long, s = short) e forma (o = apre, pieno;
// c = chiude, contorno con il fermo; m = aumenta o riduce, leggero). La parola c'è sempre: colore e icona aiutano soltanto
const AZ = { apre_long: ["Apre long", "l", "o"], aumenta_long: ["Aumenta long", "l", "m"], riduce_long: ["Riduce long", "l", "m"], chiude_long: ["Chiude long", "l", "c"],
  apre_short: ["Apre short", "s", "o"], aumenta_short: ["Aumenta short", "s", "m"], riduce_short: ["Riduce short", "s", "m"], chiude_short: ["Chiude short", "s", "c"],
  chiude_long_apre_short: ["Chiude long e apre short"], chiude_short_apre_long: ["Chiude short e apre long"], nessun_effetto: ["Nessun effetto", "", "m"] };
const QUATTRO = ["apre_long", "chiude_long", "apre_short", "chiude_short"];
const RUOLO = { stop_loss: "Stop loss", take_profit: "Take profit" };
// dati senza `azione` (file scritti prima del 15/12/2026): ogni ordine letto da solo rispetto alla posizione di ora
const azDi = (o, p) => { const m = p ? p.monete : 0, sg = o.lato === "compra" ? 1 : -1;
  if (!m) return o.riduce_solo ? "nessun_effetto" : sg > 0 ? "apre_long" : "apre_short";
  const lp = m > 0 ? "long" : "short"; if (m * sg > 0) return o.riduce_solo ? "nessun_effetto" : "aumenta_" + lp;
  return o.quantita && o.quantita < Math.abs(m) ? "riduce_" + lp : o.riduce_solo || o.quantita === Math.abs(m) ? "chiude_" + lp : `chiude_${lp}_apre_${lp === "long" ? "short" : "long"}`; };
const FR = { l: "M6 10.2V3.2M2.8 6.2 6 3l3.2 3.2", s: "M6 1.8v7M2.8 5.8 6 9l3.2-3.2" }, FERMO = { l: "M2.4 1.2h7.2", s: "M2.4 10.8h7.2" };
const azIco = (l, f) => l && f !== "m" ? `<svg viewBox="0 0 12 12" aria-hidden="true"><path d="${FR[l]}${f === "c" ? FERMO[l] : ""}"/></svg>` : "";
const azB = (a, n) => { const inv = /^chiude_(long|short)_apre_(long|short)$/.exec(a); if (inv) return azB("chiude_" + inv[1], n) + azB("apre_" + inv[2]);
  const z = AZ[a] || AZ.nessun_effetto; return `<span class="sg-az ${z[1]} ${z[2]}">${azIco(z[1], z[2])}${z[0]}${n > 1 ? ` <i>×${nfIT(n)}</i>` : ""}</span>`; };
const lato = l => l === "long" || l === "short" ? `<span class="sg-lt ${l[0]}">${azIco(l[0], "o")}${l === "long" ? "Long" : "Short"}</span>` : "";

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
// operazioni del file orario + esecuzioni lette dal vivo → operazioni aggiornate (copie: `base` non si tocca). Contano solo le esecuzioni
// dopo `taglio` (ultima esecuzione già nel file, ms) e una volta sola (tid): niente doppioni. Stesse regole di radar/seguiti.py, ricostruisci:
// dalla posizione prima (startPosition) e dal verso si capisce se apre (a), aumenta (+), riduce (-) o chiude (c); un'inversione chiude
// l'operazione e ne apre un'altra; le esecuzioni consecutive dello stesso ordine sono un evento. Gli eventi aggiunti hanno un quinto campo
// { oid, arr }: arr = istante di arrivo nella pagina (0 = letto alla prima richiesta)
const POLVERE = 100;   // $: come SOGLIA_POLVERE di radar/seguiti.py
const nulla = (x, scala) => Math.abs(x) <= 1e-9 * Math.max(1, Math.abs(scala));
const isoS = t => new Date(t).toISOString().slice(0, 19) + "Z";
const media = (ev, re) => { let q = 0, n = 0; ev.forEach(e => { if (re.test(e[1])) { q += e[2]; n += e[2] * e[3]; } }); return q ? n / q : null; };
function unisci(base, fills, taglio, a = "") {
  const ops = base.map(o => ({ ...o, eventi: (o.eventi || []).map(e => e.slice()) })), cur = {}, visti = new Set();
  ops.forEach(o => { if (o.stato === "aperta") cur[o.moneta] = o; });
  const nuova = (c, l, t, vis, usd) => { const o = { id: `${c}|${t}`, moneta: c, dex: dexOf(c), lato: l, stato: "aperta", inizio_visibile: vis, aperta_il: isoS(t), chiusa_il: null, durata_ore: null,
    n_aggiunte: 0, n_riduzioni: 0, max_usd: usd, prezzo_ingresso: null, prezzo_uscita: null, realizzato: 0, commissioni: 0, funding: 0, netto: 0, netto_pct: null, residuo: 0, eventi: [] }; ops.push(o); return cur[c] = o; };
  const chiudi = (o, t) => { o.stato = "chiusa"; o.chiusa_il = isoS(t); o.durata_ore = (t - Date.parse(o.aperta_il)) / 36e5; o.residuo = 0; delete cur[o.moneta]; };
  const metti = (o, f, k, q, px, pnl, fee, dopo) => {
    const entra = k === "a" || k === "+", ev = o.eventi, u = ev[ev.length - 1], x = u && u[4];
    if (x && x.oid === f.oid && (u[1] === "a" || u[1] === "+") === entra) { u[3] = (u[2] * u[3] + q * px) / (u[2] + q); u[2] += q; x.arr = Math.max(x.arr, f.arr || 0);
      if (k === "c") { if (u[1] === "-") o.n_riduzioni--; u[1] = "c"; } }
    else { ev.push([Math.floor(f.time / 1e3), k, q, px, { oid: f.oid, arr: f.arr || 0 }]); if (k === "+") o.n_aggiunte++; if (k === "-") o.n_riduzioni++; }
    o.realizzato += pnl; o.commissioni += fee; o.netto += pnl - fee; o.residuo = dopo; o.max_usd = Math.max(o.max_usd || 0, Math.abs(dopo) * px);
    o.netto_pct = o.max_usd ? 100 * o.netto / o.max_usd : null; if (o.max_usd < POLVERE) o.polvere = true; else delete o.polvere;
    if (entra && o.inizio_visibile) o.prezzo_ingresso = media(ev, /[a+]/); if (!entra) o.prezzo_uscita = media(ev, /[-c]/);
    if (f.dir === "Settlement") o.chiusura_forzata = "regolamento";
    else if (a && f.liquidation && String(f.liquidation.liquidatedUser || "").toLowerCase() === a) o.chiusura_forzata = pnl > 0 ? "incerta" : "liquidazione";
    if (k === "c") chiudi(o, f.time); };
  // nello stesso istante: in fila secondo la posizione prima (chi compra sale, chi vende scende)
  const L = fills.filter(f => f.time > taglio && !/^(Buy|Sell)$/.test(f.dir) && !/^@|\//.test(f.coin) && !visti.has(f.tid) && visti.add(f.tid));
  L.sort((x, y) => x.time - y.time || (x.coin === y.coin && x.side === y.side ? (fN(x.startPosition) - fN(y.startPosition)) * (x.side === "B" ? 1 : -1) : x.tid - y.tid)).forEach(f => {
    const s = fN(f.startPosition), q = Math.abs(fN(f.sz)), px = fN(f.px), sg = f.side === "B" ? 1 : -1, ferma = nulla(s, q); if (!q) return;
    let dopo = s + sg * q; if (nulla(dopo, Math.max(Math.abs(s), q))) dopo = 0;
    const pnl = fN(f.closedPnl), fee = f.feeToken && f.feeToken !== "USDC" ? 0 : fN(f.fee), l = x => x > 0 ? "long" : "short"; let o = cur[f.coin];
    if (o && (ferma || l(s) !== o.lato)) { chiudi(o, f.time); o = null; }   // chiusa in un tratto non visto: nessun evento inventato
    if (!o && !ferma) o = nuova(f.coin, l(s), f.time, false, Math.abs(s) * px);
    if (ferma) metti(nuova(f.coin, l(sg), f.time, true, 0), f, "a", q, px, pnl, fee, dopo);
    else if (s * sg > 0) metti(o, f, "+", q, px, pnl, fee, dopo);
    else if (dopo * s >= 0) metti(o, f, dopo ? "-" : "c", q, px, pnl, fee, dopo);
    else { const k = Math.abs(s) / q; metti(o, f, "c", Math.abs(s), px, pnl, fee * k, 0); metti(nuova(f.coin, l(dopo), f.time, true, 0), f, "a", Math.abs(dopo), px, 0, fee * (1 - k), dopo); } });
  return ops;
}
// operazioni → movimenti, dal più recente. Aperture e chiusure: una riga ognuna (un'inversione ha lo stesso istante per la chiusura di un lato
// e l'apertura dell'altro: due righe, inv = true). Aumenti e riduzioni (minori): una riga per operazione e per giorno. `res` = risultato netto di
// tutta l'operazione, solo sulle chiusure. Le operazioni sotto 100 $ (polvere) restano fuori
const VERBO = { a: "apre", c: "chiude", "+": "aumenta", "-": "riduce" };
function movimenti(ops, giorno = t => Math.floor(t / 864e5)) {
  const out = [], G = new Map(), chiuse = new Map();
  ops.forEach(o => { if (!o.polvere) (o.eventi || []).forEach(([t, k, q, px, x], i) => {
    const m = { t: k === "c" && o.chiusa_il ? Date.parse(o.chiusa_il) : t * 1e3, o, moneta: o.moneta, lato: o.lato, k: VERBO[k], az: VERBO[k] + "_" + o.lato, q, px, v: q * px,
      vivo: !!x, arr: x ? x.arr : 0, id: o.id + "|" + i };
    if (k === "c") { m.res = o.netto; m.pct = o.netto_pct; chiuse.set([o.moneta, m.t, o.lato].join("|"), m); }
    if (k === "a" || k === "c") return out.push(m);
    const g = o.id + "|" + giorno(m.t), y = G.get(g), z = k === "+" ? "su" : "giu";
    if (!y) { const n = { ...m, id: g, minore: true, su: 0, giu: 0, vsu: 0, vgiu: 0, [z]: 1, ["v" + z]: m.v }; G.set(g, n); out.push(n); }
    else { y[z]++; y["v" + z] += m.v; y.t = Math.max(y.t, m.t); y.arr = Math.max(y.arr, m.arr); y.vivo = y.vivo || m.vivo; } }); });
  out.forEach(m => { const c = m.k === "apre" && chiuse.get([m.moneta, m.t, m.lato === "long" ? "short" : "long"].join("|")); if (c) c.inv = m.inv = true; });
  const peso = m => m.k === "apre" ? 2 : m.minore ? 1 : 0;   // stesso istante: l'apertura è successiva alla chiusura
  return out.sort((x, y) => y.t - x.t || peso(y) - peso(x));
}
// ---- fine funzioni pure del tempo reale

// ---- numeri ricavati dal JSON del wallet (radar/seguiti.py). Le operazioni "polvere" (sotto 100 $ di esposizione massima, residui di
// inversioni) restano nelle somme ma non nei conteggi né nell'elenco
function derive(d) {
  const allC = d.operazioni.chiuse || [], ch = allC.filter(o => !o.polvere), ap = (d.operazioni.aperte || []).filter(o => !o.polvere), all = ch.concat(ap);
  const t0 = Date.parse(d.copertura_dal), t1 = d.aggiornato_ms, mesi = Math.max((t1 - t0) / (30.44 * 864e5), 1 / 30), win = ch.filter(o => o.netto > 0), los = ch.filter(o => o.netto <= 0);
  const perMese = {}; allC.forEach(o => { const k = o.chiusa_il.slice(0, 7); (perMese[k] = perMese[k] || { k, netto: 0 }).netto += o.netto; });
  const mm = []; for (let t = new Date(Date.UTC(+d.copertura_dal.slice(0, 4), +d.copertura_dal.slice(5, 7) - 1, 1)); t <= t1; t.setUTCMonth(t.getUTCMonth() + 1)) {
    const k = t.toISOString().slice(0, 7); mm.push(perMese[k] || { k, netto: 0 }); }
  // prezzi di ora: d.prezzi (tutte le monete con posizioni o ordini), poi prezzo_ora degli ordini, poi valore/quantità della posizione
  const pos = {}; (d.posizioni || []).forEach(p => { pos[p.moneta] = p; });
  const PX = Object.assign({}, d.prezzi || {}); (d.ordini || []).forEach(o => { if (o.prezzo_ora && !PX[o.moneta]) PX[o.moneta] = o.prezzo_ora; });
  const pxOf = m => PX[m] || (pos[m] && Math.abs(pos[m].monete) ? pos[m].valore / Math.abs(pos[m].monete) : null);
  // ordini per moneta, dal più vicino al prezzo di ora (distanza % positiva = sopra il prezzo)
  const sc = {}; (d.ordini || []).forEach(o => { (sc[o.moneta] = sc[o.moneta] || []).push(o); });
  const scala = Object.entries(sc).map(([moneta, L]) => { const px = pxOf(moneta);
    const liv = L.map(o => ({ prezzo: o.prezzo, quantita: o.quantita, valore: o.valore, az: o.azione || azDi(o, pos[moneta]), ruolo: o.ruolo || null, quota: o.quota_posizione_pct ?? null, dopo: o.posizione_dopo ?? null,
      dist: o.distanza_pct != null ? o.distanza_pct : px && o.prezzo ? (o.prezzo / px - 1) * 100 : null })).sort((a, b) => Math.abs(a.dist ?? 1e9) - Math.abs(b.dist ?? 1e9));
    return { moneta, px, liv, valore: sum(liv, l => l.valore), pos: pos[moneta] || null }; }).sort((a, b) => Math.abs(a.liv[0].dist ?? 1e9) - Math.abs(b.liv[0].dist ?? 1e9));
  const sto = (d.quadratura || {}).storia_conto;
  return { ch, ap, all, win, los, mm, scala, pxOf, opMese: all.filter(o => o.inizio_visibile).length / mesi, durWin: median(win.map(o => o.durata_ore)), durLos: median(los.map(o => o.durata_ore)),
    grad: all.filter(o => o.n_aggiunte >= 2).length, liq: all.filter(o => o.chiusura_forzata === "liquidazione").length, ordVal: sum(d.ordini || [], o => o.valore),
    visibile: sto && sto.ricostruito_con_aperto != null ? sto.ricostruito_con_aperto : sum(allC, o => o.netto) + sum(ap, o => o.netto_con_aperto) };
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
    `<div class="sg-x"><span>${dmy(t0)}</span><span>massimo ${(o.fmt || usdN)(hi)} · ${MESI[new Date(pts[iMax][0]).getUTCMonth()]} ${dmy(pts[iMax][0]).slice(-2)}</span><span>${dmy(t1)}</span></div>`;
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

// operazioni nel tempo: una riga per moneta, una barra dall'apertura alla chiusura (fino a oggi se ancora aperta), long nella metà alta e
// short nella metà bassa della riga: il lato si riconosce anche senza il colore. S.per = ultimi giorni mostrati (0 = tutta la storia)
function ganttHtml(d, X) {
  const now = d._live || d.aggiornato_ms, dal = Date.parse(d.copertura_dal), t0 = +S.per ? Math.max(dal, now - S.per * 864e5) : dal, sp = now - t0 || 1, G = {};
  X.all.forEach(o => { const a = o.inizio_visibile ? Date.parse(o.aperta_il) : dal, b = o.chiusa_il ? Date.parse(o.chiusa_il) : now; if (b < t0) return;
    (G[o.moneta] = G[o.moneta] || { m: o.moneta, L: [], ap: null, b: 0 }).L.push({ o, a: Math.max(a, t0), b }); const g = G[o.moneta]; if (!o.chiusa_il) g.ap = o; g.b = Math.max(g.b, b); });
  const R = Object.values(G).sort((x, y) => !!y.ap - !!x.ap || y.b - x.b || y.L[y.L.length - 1].a - x.L[x.L.length - 1].a);
  if (!R.length) return `<p class="k-note">Nessuna operazione in questo periodo.</p>`;
  const P = t => (t - t0) / sp * 100, tk = [], gg = sp / 864e5, lim = gg <= 45 || gg > 200 ? 10 : 6;   // lim = margine in % delle date ai bordi: niente scritte tagliate o sovrapposte
  // tacche: ogni 7 giorni fino a 45, poi a inizio mese (al massimo 5)
  if (gg <= 45) for (let t = now - 7 * 864e5; t > t0; t -= 7 * 864e5) tk.push([P(t), dF(t, { day: "numeric", month: "short" })]);
  else { const D = new Date(t0), M = []; for (let t = Date.UTC(D.getUTCFullYear(), D.getUTCMonth() + 1, 1); t < now; ) { M.push(t); const e = new Date(t); t = Date.UTC(e.getUTCFullYear(), e.getUTCMonth() + 1, 1); }
    const st = Math.ceil(M.length / 5); M.reverse().filter((_, i) => i % st === 0).forEach(t => tk.push([P(t), MESI[new Date(t).getUTCMonth()] + (gg > 200 ? " " + String(new Date(t).getUTCFullYear()).slice(2) : "")])); }
  const grid = tk.map(([x]) => `<i class="g" style="left:${x.toFixed(2)}%"></i>`).join(""), n = (L, l) => L.filter(z => z.o.lato === l).length;
  const alt = R.map(r => `${nm(r.m)}: ${[["long", n(r.L, "long")], ["short", n(r.L, "short")]].filter(z => z[1]).map(z => z[1] + " " + z[0]).join(" e ")}${r.ap ? `, ${r.ap.lato} ancora aperto dal ${r.ap.inizio_visibile ? dmy(r.ap.aperta_il) : "periodo precedente"}` : ""}`).join("; ");
  return `<div class="sg-gt" role="img" aria-label="Operazioni dal ${dmy(t0)} al ${dmy(now)}. ${E(alt)}."><div class="gx"><span></span><div>${tk.filter(([x]) => x > lim && x < 100 - lim).map(([x, t]) => `<span style="left:${x.toFixed(2)}%">${t}</span>`).join("")}</div></div>` +
    R.map(r => `<div class="gr${r.ap ? " ap" : ""}"><b>${E(nm(r.m).replace("Petrolio ", ""))}</b><div>${grid}${r.L.map(({ o, a, b }) => { const x = P(a), w = P(b) - x;
      return `<i class="${o.lato[0]}${o.chiusa_il ? "" : " ap"}" style="left:min(${x.toFixed(2)}%,calc(100% - 5px));width:max(5px,${w.toFixed(2)}%)" title="${E(nm(o.moneta))} ${o.lato}: ${o.chiusa_il ? span(o.aperta_il, o.chiusa_il) + ", " + usdS(o.netto) : "ancora aperto, dal " + dmy(o.aperta_il)}"></i>`; }).join("")}</div></div>`).join("") + `</div>` +
    `<div class="k-legend sg-gl"><span><i class="l"></i>long (metà alta)</span><span><i class="s"></i>short (metà bassa)</span><span><i class="ap"></i>ancora aperta</span></div>`;
}
// movimenti di un'operazione: in sequenza (non in scala di tempo), prezzo sopra e dimensione sotto
function timeline(o) {
  const ev = o.eventi || []; if (!ev.length) return `<p class="k-note">Posizione aperta prima del ${dmy(S.d.copertura_dal)} e mai toccata: nessun movimento visibile.</p>`;
  const n = ev.length, X = i => n === 1 ? 50 : i / (n - 1) * 100, ps = ev.map(e => e[3]), lo = Math.min(...ps, o.prezzo_ingresso || Infinity), hi = Math.max(...ps, o.prezzo_ingresso || -Infinity), sp = hi - lo || 1;
  const Y = p => (1 - (p - lo) / sp) * 100, qmax = Math.max(...ev.map(e => e[2]));
  let cum = 0, mn = 0; const cs = ev.map(e => { cum += (e[1] === "a" || e[1] === "+") ? e[2] : -e[2]; mn = Math.min(mn, cum); return cum; });
  const off = Math.max(-mn, Math.abs(o.residuo || 0) - cum), sz = cs.map(c => c + off), smax = Math.max(...sz, off) || 1, K = { a: "a", "+": "p", "-": "r", c: "c" };
  const tx = ev.map(e => `${dmy(e[0] * 1e3)} ${VERBO[e[1]]} ${qtyF(e[2])} a ${pxF(e[3])}`).join("; ");
  return `<div class="sg-tl ${o.lato[0]}"><div class="sg-capL"><span>Prezzo di ogni movimento</span><span>da <b>${pxF(Math.min(...ps))}</b> a <b>${pxF(Math.max(...ps))}</b></span></div>` +
    `<div class="sg-tlP" role="img" aria-label="${E(tx)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">` +
    (o.prezzo_ingresso ? `<line class="avg" x1="0" x2="100" y1="${Y(o.prezzo_ingresso).toFixed(2)}" y2="${Y(o.prezzo_ingresso).toFixed(2)}"/>` : "") +
    `<polyline class="ln" points="${ev.map((e, i) => X(i).toFixed(2) + "," + Y(e[3]).toFixed(2)).join(" ")}"/></svg>` +
    ev.map((e, i) => `<i class="sg-m ${K[e[1]]} q${e[2] >= qmax * .66 ? 3 : e[2] >= qmax * .25 ? 2 : 1}" style="left:${X(i).toFixed(2)}%;top:${Y(e[3]).toFixed(2)}%"></i>`).join("") + `</div>` +
    `<div class="sg-capL"><span>Dimensione della posizione</span><span>massimo <b>${usdC(o.max_usd)}</b></span></div>` +
    `<div class="sg-tlQ" aria-hidden="true">${sz.map((s, i) => `<i style="left:${X(i).toFixed(2)}%;height:${(s / smax * 100).toFixed(1)}%"></i>`).join("")}</div>` +
    `<div class="sg-x"><span>${dmy(ev[0][0] * 1e3)}</span><span>${pl(n, "movimento", "movimenti")} in sequenza</span><span>${dmy(ev[n - 1][0] * 1e3)}</span></div>` +
    `<div class="k-legend"><span><i class="sg-m a"></i>apre</span><span><i class="sg-m p"></i>aumenta</span><span><i class="sg-m r"></i>riduce</span><span><i class="sg-m c"></i>chiude</span><span><i class="dash"></i>ingresso medio</span></div></div>`;
}
// dettaglio di un'operazione nel popup (dalla lista dei movimenti o da una posizione)
function apriOp(id) {
  const X = S.d._X, o = X.all.find(x => x.id === id); if (!o) return;
  const ap = o.stato === "aperta", f = CF[o.chiusura_forzata], p = ap && (S.d.posizioni || []).find(x => x.moneta === o.moneta && x.lato === o.lato), T = v => v == null ? kStat("Risultato", "–") : kStat(ap ? "Già incassato" : "Risultato", usdS(v), !ap && o.netto_pct != null ? `${pcF(o.netto_pct, 1)} sulla posizione massima` : "", cls(v));
  const pills = [lato(o.lato), ap ? kPill("ancora aperta") : "", !o.inizio_visibile ? kPill("inizio non visibile") : "", f ? kPill(f[0], f[1]) : ""].join("");
  kSheet(`${nm(o.moneta)}: ${o.lato} ${ap ? `aperto ${o.inizio_visibile ? "il " + dmy(o.aperta_il) : "prima del " + dmy(S.d.copertura_dal)}` : span(o.aperta_il, o.chiusa_il)}`, `<div class="kSheet sg-op"><div class="k-pills">${pills}</div><div class="sg-st">` + T(o.netto) +
    (p ? kStat("Ancora in corso", usdS(p.non_realizzato), "al prezzo di ora", cls(p.non_realizzato)) : kStat("Durata", durF(o.durata_ore))) +
    kStat("Ingresso medio", pxF(o.prezzo_ingresso), o.ingresso_stimato ? "ricavato" : pl(o.n_aggiunte, "aumento", "aumenti")) + kStat(ap ? "Uscite finora" : "Uscita media", o.prezzo_uscita ? pxF(o.prezzo_uscita) : "–", pl(o.n_riduzioni, "riduzione", "riduzioni")) +
    kStat("Posizione massima", usdC(o.max_usd)) + kStat("Costi e interessi", usdS((o.funding || 0) - (o.commissioni || 0)), "già nel risultato") + `</div>${timeline(o)}` +
    `<p class="k-note">Il risultato è al netto di commissioni e interessi periodici fra long e short.${o.eventi_fusi ? " Movimenti vicini uniti." : ""}</p></div>`);
}

const card = (id, title, body, extra, right) => `<section class="k-card sg-card${extra ? " " + extra : ""}" id="${id}" aria-labelledby="${id}H"><header><h2 class="k-h" id="${id}H">${title}</h2>${right || ""}</header>${body}</section>`;
const quando = d => d._live ? `prezzi dal vivo delle ${hms(d._live)}` : `prezzi del ${dm(d.aggiornato_il)} alle ${hm(d.aggiornato_il)}`;

// ---- tabelle ordinabili toccando l'intestazione (aria-sort); a ≤ 520 px ogni riga è una scheda: identità a sinistra (p-id), numero chiave
// a destra (p-key), dettaglio breve sotto (p-m). T = { id, lab, cols: [{ k, t, n (numero), v: valore per ordinare, f: html, c: classe,
// ph: "id" | "key" }], rows, m: r => html breve, def: { k, d }, op: r => id dell'operazione da aprire }
const cmpV = (x, y) => typeof x === "string" || typeof y === "string" ? String(x).localeCompare(String(y), "it") : x - y;
function tbl(T) {
  const so = S.so[T.id] || T.def, col = T.cols.find(c => c.k === so.k), dir = so.d === "asc" ? 1 : -1;
  const R = T.rows.slice().sort((a, b) => { const x = col.v(a), y = col.v(b); return x == null || y == null ? (x == null) - (y == null) : cmpV(x, y) * dir; });
  const cl = (c, x) => [c.n ? "n" : "", c.ph ? "p-" + c.ph : "", x || ""].filter(Boolean).join(" ");
  return `<div class="sg-tw" role="region" aria-label="${E(T.lab)}" tabindex="0" data-f="tw|${T.id}"><table class="sg-tab"><thead><tr>${T.cols.map(c =>
    `<th scope="col" class="${cl(c)}"${c.v ? ` aria-sort="${so.k === c.k ? (so.d === "asc" ? "ascending" : "descending") : "none"}"` : ""}>${c.v ? `<button type="button" data-so="${T.id}" data-sk="${c.k}" data-sd="${c.n ? "desc" : "asc"}" data-f="so|${T.id}|${c.k}">${c.t}<i aria-hidden="true"></i></button>` : c.t}</th>`).join("")}<th class="p-m" aria-hidden="true"></th></tr></thead>` +
    `<tbody>${R.map(r => { const op = T.op && T.op(r); return `<tr>${T.cols.map(c => { let h = c.f(r);
      if (c.ph === "id" && op) h = `<button type="button" class="sg-xb" data-op="${E(op)}" data-f="op|${T.id}|${E(op)}" aria-haspopup="dialog">${h}${ico("chev")}</button>`;
      return `<td class="${cl(c, c.c ? c.c(r) : "")}">${h}</td>`; }).join("")}<td class="p-m">${T.m(r)}</td></tr>`; }).join("")}</tbody></table></div>`;
}
const idM = (m, l) => `<span class="sg-idc"><b>${E(nm(m))}</b>${lato(l)}</span>`;

// ---- testata: valore del conto con la curva, risultato, posizioni aperte, long contro short
function bHead(d, X) {
  const c = d.conto || {}, P = d.posizioni || [], ds = (d.rendimento || {}).dal_seguito, som = l => sum(P.filter(p => p.lato === l), p => p.valore), L = som("long"), Sh = som("short"), tot = L + Sh, nL = P.filter(p => p.lato === "long").length;
  const pts = ((d.serie || {}).conto || []).filter(r => r[1] >= 1000).map(r => [Date.parse(r[0] + "T00:00:00Z"), r[1]]);   // sotto $1.000: punti a metà di un trasferimento, scartati anche da radar/seguiti_metriche.py
  if (d._live && c.valore_totale != null) pts.push([d._live, c.valore_totale]);
  const ris = X.visibile != null && isFinite(X.visibile) ? X.visibile + (d._delta || 0) : null;
  const expo = tot ? `<div class="sg-exL"><span class="l">${lato("long")}<b>${usdA(L)}</b><small>${nfIT(pct(L, tot))}%</small></span><span class="s"><small>${nfIT(pct(Sh, tot))}%</small><b>${usdA(Sh)}</b>${lato("short")}</span></div>` +
    `<div class="sg-exB" role="img" aria-label="Esposizione: long ${usdC(L)}, short ${usdC(Sh)}">${L ? `<i class="l" style="flex:${L}"></i>` : ""}${Sh ? `<i class="s" style="flex:${Sh}"></i>` : ""}</div>` +
    `<p class="k-note">Esposto per ${usdC(tot)}${c.valore_totale ? `, ${levF(tot / c.valore_totale).replace("×", "")} volte il valore del conto` : ""}: ${L > Sh * 1.5 ? "punta soprattutto sui rialzi" : Sh > L * 1.5 ? "punta soprattutto sui ribassi" : "long e short quasi pari"}.</p>`
    : `<p class="k-note">Nessuna posizione aperta: in questo momento non è esposto.</p>`;
  return `<section class="k-card sg-card" id="sgHead" aria-label="${TITOLO}, riepilogo"><div class="sg-hero"><div class="sg-chB">${kStat("Valore del conto", c.valore_totale != null ? usdC(c.valore_totale) : "–", d._live ? "stima dal vivo delle " + hms(d._live) : `aggiornato il ${dm(d.aggiornato_il)} alle ${hm(d.aggiornato_il)}`, "", "xl")}` +
    (pts.length > 1 ? lineChart(pts, { label: `Valore del conto dal ${dmy(pts[0][0])} a oggi` }) : `<p class="k-note">Storia del conto non ancora disponibile.</p>`) + `</div>` +
    `<div class="sg-hR"><div class="sg-st">${kStat("Risultato", ris == null ? "–" : usdS(ris), "dal " + dmy(d.copertura_dal), cls(ris))}` +
    (ds && ds.twr != null ? kStat("Da quando lo seguiamo", fr(ds.twr), "dal " + dmy(ds.dal), cls(ds.twr)) : "") +
    kStat("Posizioni aperte", nfIT(P.length), P.length ? `${nL} long · ${P.length - nL} short` : "nessuna") + kStat("Ancora in corso", usdS(c.non_realizzato), "non incassato", cls(c.non_realizzato)) + `</div><div class="sg-ex">${expo}</div></div></div></section>`;
}

// ---- scheda Movimenti: le quattro azioni (conteggio degli ultimi 30 giorni, si toccano per filtrare), lista e grafico nel tempo
const RES = v => v == null ? ["", ""] : Math.round(v) === 0 ? ["in pari", ""] : v > 0 ? ["guadagno", "pos"] : ["perdita", "neg"];
function mvRow(m, d, now) {
  const o = m.o, vivo = m.vivo ? `<span class="vv">dal vivo</span>` : "", nw = m.arr && now - m.arr < 8e3 ? " nw" : "", ap = o.stato === "aperta";
  const row = (cl, a, b, r, c) => `<li><button type="button" class="sg-mv${cl}${nw}" data-op="${E(o.id)}" data-f="mv|${E(m.id)}" data-az="${m.az}" aria-haspopup="dialog"><span class="a">${a}</span><span class="r">${r}</span><span class="d">${b}</span>${c ? `<span class="e">${c}</span>` : ""}</button></li>`;
  if (m.minore) { const t = [m.su ? `${pl(m.su, "aumento", "aumenti")} per ${usdC(m.vsu)}` : "", m.giu ? `${pl(m.giu, "riduzione", "riduzioni")} per ${usdC(m.vgiu)}` : ""].filter(Boolean).join(" · ");
    return row(" mi", `<span class="sg-az ${o.lato[0]} m">${m.su && m.giu ? "Aumenta e riduce" : m.su ? "Aumenta" : "Riduce"} ${o.lato}</span><b>${E(nm(m.moneta))}</b>`, `<time>${hm(m.t)}</time> · ${t}${vivo}`, ""); }
  const f = CF[o.chiusura_forzata], P = ap && (d.posizioni || []).find(p => p.moneta === o.moneta && p.lato === o.lato);
  const base = `<time>${hm(m.t)}</time> · a <b>${pxF(m.px)}</b>`, inv = m.inv ? `<span class="iv">inversione</span>` : "";
  if (m.k === "apre") return row("", azB(m.az) + `<b>${E(nm(m.moneta))}</b>`, `${base}${inv}${vivo}`,
    `<b>${usdC(m.v)}</b><small>valore</small>`, `${o.n_aggiunte ? `poi ${pl(o.n_aggiunte, "aumento", "aumenti")}, fino a ${usdC(o.max_usd)}` : "in una volta"}${ap ? ` · <b>ancora aperta</b>${P ? `, ora <span class="${cls(P.non_realizzato)}">${usdS(P.non_realizzato)}</span>` : ""}` : ` · chiusa il ${dm(o.chiusa_il)}`}`);
  const [w, k] = RES(m.res);
  return row("", azB(m.az) + `<b>${E(nm(m.moneta))}</b>`, `${base} · ${usdC(m.v)}${inv}${f ? `<span class="iv">${f[0]}</span>` : ""}${vivo}`,
    `<b class="${k}">${usdS(m.res)}</b><small>${w}${m.pct != null && w ? " " + pcF(m.pct, 1) : ""}</small>`,
    `${o.n_riduzioni ? `ultima di ${o.n_riduzioni + 1} uscite, ` : ""}${o.inizio_visibile ? "aperta per " + durF(o.durata_ore) : "aperta prima del " + dmy(d.copertura_dal)} · fino a ${usdC(o.max_usd)}`);
}
function listaHtml(d) {
  const M = d._M, now = Date.now(), Q = M.filter(m => !m.minore), L = S.az ? Q.filter(m => m.az === S.az) : S.tutti ? M : Q;
  if (!Q.length) return `<p class="k-ans sm">Nessuna operazione visibile dal ${dmy(d.copertura_dal)}.</p>`;
  if (!L.length) return `<p class="k-ans sm">Nessun movimento «${AZ[S.az][0]}» nel periodo visibile.</p>`;
  let g = null, h = ""; L.slice(0, S.n).forEach(m => { const k = giornoT(m.t, now); if (k !== g) { h += `${g ? "</ul>" : ""}<h3 class="sg-gg">${k}</h3><ul class="sg-mvL">`; g = k; } h += mvRow(m, d, now); });
  return h + `</ul>` + (L.length > S.n ? `<button type="button" class="sg-txt" data-piu="1" data-f="piu">Mostra altri ${Math.min(20, L.length - S.n)} (ne restano ${nfIT(L.length - S.n)})</button>` : "");
}
function tMov(d, X) {
  const da = Date.now() - 30 * 864e5, n = {}, u = d._M.find(m => !m.minore); d._M.forEach(m => { if (m.t >= da) n[m.az] = (n[m.az] || 0) + (m.minore ? 0 : 1); });
  const chi = { apre: { long: "apre un long", short: "apre uno short" }, chiude: { long: "chiude il long", short: "chiude lo short" } }, [w, k] = RES(u && u.res);
  const frase = u ? `Ultima mossa: ${chi[u.k][u.lato]} su ${E(nm(u.moneta))}, ${giornoT(u.t).toLowerCase()} alle ${hm(u.t)}${k ? `, <span class="${k}">${w} ${usdC(u.res)}</span>` : ""}.` : "";
  const q = QUATTRO.map(k => `<button type="button" class="sg-q ${AZ[k][1]}" data-az4="${k}" data-f="az|${k}" aria-pressed="${S.az === k}">${azB(k)}<span class="n"><b>${nfIT(n[k] || 0)}</b> in 30 giorni</span></button>`).join("");
  const sw = `<button type="button" class="sg-sw" role="switch" aria-checked="${S.tutti}" data-tutti="1" data-f="tutti"><span class="tr" aria-hidden="true"><i></i></span><span>Anche aumenti e riduzioni</span></button>`;
  const per = `<div class="seg" id="sgPer" role="radiogroup" aria-label="Periodo del grafico">${[["30", "30 g", "30 giorni"], ["90", "90 g", "90 giorni"], ["0", "Tutto", "Tutto"]].map(([k, t, a]) => `<button type="button" data-per="${k}" data-f="per|${k}" aria-label="${a}" aria-checked="${S.per === k}">${t}</button>`).join("")}</div>`;
  return card("sgMov", "Cosa fa", (frase ? `<p class="k-ans sm">${frase}</p>` : "") + `<div class="sg-qs" role="group" aria-label="Mostra solo un'azione">${q}</div>${S.az ? `<button type="button" class="sg-txt" data-az4="" data-f="az|">Mostra tutte le azioni</button>` : sw}<div class="sg-lis">${listaHtml(d)}</div>` +
    `<p class="k-note">Ora italiana. Il risultato è di tutta l'operazione, al netto dei costi. Tocca una riga per vederla intera.</p>`) +
    card("sgGan", "Le operazioni nel tempo", ganttHtml(d, X), "", per);
}

// ---- scheda Posizioni
function tPos(d, X) {
  const P = d.posizioni || [];
  if (!P.length) return card("sgPos", "Posizioni aperte", `<p class="k-ans sm">Nessuna posizione aperta in questo momento.</p>`, "full");
  const mx = Math.max(...P.map(p => p.valore)), R = P.map(p => { const px = X.pxOf(p.moneta), base = p.ingresso ? Math.abs(p.monete) * p.ingresso : null, o = X.ap.find(x => x.moneta === p.moneta && x.lato === p.lato), s = X.scala.find(x => x.moneta === p.moneta);
    return { p, px, o, l: s && s.liv[0], n: s ? s.liv.length : 0, pp: base ? p.non_realizzato / base * 100 : null }; });
  const ord = r => !r.l ? `<span class="sg-mut">nessuno</span>` : `<span class="sg-fx">${azB(r.l.az)}</span><small>a ${pxF(r.l.prezzo)} (${pcD(r.l.dist)})${r.n > 1 ? ` · altri ${r.n - 1}` : ""}</small>`;
  const bar = r => `<span class="sg-vb" aria-hidden="true"><i class="${r.p.lato[0]}" style="width:${Math.max(2, r.p.valore / mx * 100).toFixed(1)}%"></i></span>`;
  const cols = [
    { k: "m", t: "Moneta", ph: "id", v: r => nm(r.p.moneta), f: r => idM(r.p.moneta, r.p.lato) },
    { k: "val", t: "Valore", n: 1, v: r => r.p.valore, f: r => nU(r.p.valore) + bar(r) },
    { k: "in", t: "Ingresso", n: 1, f: r => pxF(r.p.ingresso) },
    { k: "px", t: "Prezzo ora", n: 1, f: r => pxF(r.px) },
    { k: "pnl", t: "Risultato", n: 1, ph: "key", v: r => r.p.non_realizzato, c: r => cls(r.p.non_realizzato), f: r => `<b>${nU(r.p.non_realizzato, 1)}</b><small>${pcF(r.pp, 1)}</small>` },
    { k: "ord", t: "Ordine più vicino", f: ord }];
  const nr = sum(P, p => p.non_realizzato), w = P.filter(p => p.non_realizzato > 0).length;
  return card("sgPos", "Posizioni aperte", `<p class="k-ans sm">${pl(P.length, "posizione", "posizioni")}, ${w} in guadagno: nel complesso <span class="${cls(nr)}">${usdS(nr)}</span> non ancora incassati.</p>` +
    tbl({ id: "pos", lab: "Posizioni aperte", cols, rows: R, def: { k: "val", d: "desc" }, op: r => r.o && r.o.id, m: r => `${bar(r)}<span>${usdA(r.p.valore)} · entrato a ${pxF(r.p.ingresso)}, ora ${pxF(r.px)}</span>${r.l ? `<span>Ordine più vicino: ${ord(r)}</span>` : ""}` }) +
    `<p class="k-note">${cap(quando(d))}. Tocca una moneta per i suoi movimenti.</p>`, "full");
}
const cap = t => t.charAt(0).toUpperCase() + t.slice(1);

// ---- scheda Ordini: per moneta, una scala di prezzo con gli ordini in attesa e cosa farebbero se il prezzo ci arrivasse (radar/seguiti.py,
// azioni_ordini; dal vivo lo stesso calcolo sugli ordini letti adesso)
const azGrp = L => { const g = []; L.forEach(l => { const x = g.find(y => y.az === l.az); if (x) x.n++; else g.push({ az: l.az, n: 1 }); }); return g.map(x => azB(x.az, x.n)).join(""); };
function scalaHtml(s) {
  if (!s.px) return "";
  const ps = s.liv.map(l => l.prezzo).concat(s.px), lo = Math.min(...ps), hi = Math.max(...ps), P = p => hi > lo ? 3 + (p - lo) / (hi - lo) * 94 : 50, mx = Math.max(...s.liv.map(l => l.valore || 0)) || 1;
  const c = az => { const m = /(?:^|_)(?:apre|aumenta)_(long|short)$/.exec(az); return m ? m[1][0] : "x"; };
  return `<div class="sg-sc" role="img" aria-label="${E(nm(s.moneta))}: ordini da ${pxF(Math.min(...s.liv.map(l => l.prezzo)))} a ${pxF(Math.max(...s.liv.map(l => l.prezzo)))}, prezzo ora ${pxF(s.px)}">` +
    s.liv.map(l => `<i class="${c(l.az)}" style="left:${P(l.prezzo).toFixed(2)}%;height:${(30 + (l.valore || 0) / mx * 60).toFixed(0)}%"></i>`).join("") + `<i class="now" style="left:${P(s.px).toFixed(2)}%"></i></div>`;
}
function ordMoneta(s) {
  const op = S.xp === s.moneta, nome = E(nm(s.moneta)), su = s.liv.filter(l => l.dist != null && l.dist >= 0), giu = s.liv.filter(l => l.dist != null && l.dist < 0), nd = s.liv.filter(l => l.dist == null);
  const riga = (t, L) => { if (!L.length) return ""; const ps = L.map(l => l.prezzo);
    return `<div class="sg-se"><b>${t}</b><span class="sg-fx">${azGrp(L)}</span><small>${L.length > 1 ? `${L.length} ordini da ${pxF(ps[0])} a ${pxF(ps[ps.length - 1])}` : `1 ordine a ${pxF(ps[0])}`} · ${usdC(sum(L, l => l.valore))}</small></div>`; };
  const uno = l => { const q = l.quota != null && /^(riduce|chiude)/.test(l.az) ? ` · ${nfIT(l.quota, l.quota < 10 ? 1 : 0)}% della posizione` : "", dopo = l.dopo != null && s.pos ? ` · poi ${l.dopo ? `${l.dopo > 0 ? "long" : "short"} ${qtyF(l.dopo)}` : "nessuna posizione"}` : "";
    return `<li><b>${pxF(l.prezzo)}</b><span class="sg-fx">${azB(l.az)}${RUOLO[l.ruolo] ? kPill(RUOLO[l.ruolo]) : ""}</span><small>${pcD(l.dist)} dal prezzo · ${usdC(l.valore)}${q}${dopo}</small></li>`; };
  return `<div class="sg-om"><div class="sg-oh"><h3>${nome}</h3><span>${s.pos ? `Posizione ora: ${lato(s.pos.lato)} <b>${usdC(s.pos.valore)}</b>` : "Posizione ora: nessuna"}</span><span class="px">prezzo ora <b>${pxF(s.px)}</b></span></div>${scalaHtml(s)}` +
    riga("Se sale", su) + riga("Se scende", giu) + riga("Senza prezzo", nd) +
    `<button type="button" class="sg-txt" data-xo="${E(s.moneta)}" data-f="xo|${E(s.moneta)}" aria-expanded="${op}">${op ? "Nascondi il dettaglio" : "Vedi " + pl(s.liv.length, "ordine", "ordini")}<span class="sr"> di ${nome}</span></button>${op ? [["Se sale", su], ["Se scende", giu], ["Senza prezzo", nd]].map(([t, L]) => L.length ? `<h4>${t}</h4><ul class="sg-ol">${L.map(uno).join("")}</ul>` : "").join("") : ""}</div>`;
}
function tOrd(d, X) {
  const n = (d.ordini || []).length, v = X.scala.find(s => s.liv[0].dist != null);
  if (!n) return card("sgOrd", "Ordini in attesa", `<p class="k-ans sm">Nessun ordine in attesa.</p>`, "full");
  return card("sgOrd", "Ordini in attesa", `<p class="k-ans sm">${pl(n, "ordine", "ordini")} per ${usdC(X.ordVal)} su ${pl(X.scala.length, "moneta", "monete")}.${v ? ` Il più vicino è su ${E(nm(v.moneta))}, a ${pcD(v.liv[0].dist)} dal prezzo.` : ""}</p>` +
    `<div class="k-legend sg-gl"><span><i class="l"></i>apre o aumenta long</span><span><i class="s"></i>apre o aumenta short</span><span><i class="x"></i>riduce o chiude</span><span><i class="now"></i>prezzo ora</span></div><div class="sg-oms">${X.scala.map(ordMoneta).join("")}</div>` +
    `<p class="k-note">Scattano solo se il prezzo ci arriva, dal più vicino al più lontano; può cancellarli in ogni momento. ${cap(quando(d))}.</p>`, "full");
}

// ---- Approfondimenti (richiusi): rendimento, simulazione sulla carta, metodo e limiti
function bRend(d, X) {
  const Rn = d.rendimento; if (!Rn || Rn.twr == null) return card("sgRend", "Rendimento", `<p class="k-ans sm">Rendimento non ancora calcolato.</p><div class="sg-sub"><h3 class="sg-h3">Risultato delle operazioni chiuse, mese per mese</h3>${monthBars(X.mm)}</div>`);
  const I = (Rn.indice || []).map(r => [Date.parse(r[0] + "T00:00:00Z"), r[1] - 100]).filter(p => isFinite(p[0]) && isFinite(p[1]));
  return card("sgRend", "Rendimento", `<div class="sg-st">${kStat("Rendimento del conto", fr(Rn.twr), "dal " + dmy(Rn.dal), cls(Rn.twr))}${kStat("Calo più forte", fr(Rn.dd_max), Rn.dd_dal && Rn.dd_al ? span(Rn.dd_dal + "T00:00:00Z", Rn.dd_al + "T00:00:00Z") : "", cls(Rn.dd_max))}</div>` +
    (I.length > 1 ? `<div class="sg-chB">${lineChart(I, { zero: true, fmt: x => pcF(x), label: `Rendimento del conto dal ${dmy(I[0][0])}: ora ${pcF(I[I.length - 1][1])}` })}</div>` : "") +
    `<div class="sg-sub"><h3 class="sg-h3">Risultato delle operazioni chiuse, mese per mese</h3>${monthBars(X.mm)}</div><p class="k-note">Il rendimento non conta i soldi versati o ritirati: misura solo come ha operato.</p>`);
}
function bMetodo(d, X) {
  const Q = d.qualita || {}, n = X.all.length, c = X.ch.length, gia = X.all.filter(o => !o.inizio_visibile).length;
  const st = c ? `<div class="sg-st">${kStat("Chiuse in guadagno", `${X.win.length} su ${c}`, nfIT(pct(X.win.length, c)) + "%")}${Q.vinte_corretta != null ? kStat("Contando le perdite aperte", pq(Q.vinte_corretta), "le perdenti ancora aperte come perse") : ""}` +
    kStat("Durata, se in guadagno", durF(X.durWin), "tipica") + kStat("Durata, se in perdita", X.los.length ? durF(X.durLos) : "–", "tipica") + kStat("Nuove operazioni", nfIT(X.opMese, 1), "al mese") + kStat("Aumenta più volte", `${X.grad} su ${n}`, "operazioni") + `</div>` : `<p class="k-ans sm">Nessuna operazione chiusa nel periodo visibile.</p>`;
  return card("sgMet", "Come opera e cosa non si vede", st + `<ul class="sg-lim"><li>Prima del ${dmy(d.copertura_dal)} non si vede nulla${gia ? `; ${pl(gia, "operazione era già aperta", "operazioni erano già aperte")}` : ""}.</li>` +
    `<li>Si vedono solo i contratti su Hyperliquid, non gli altri conti che può avere altrove.</li><li>${X.liq ? `${pl(X.liq, "operazione chiusa", "operazioni chiuse")} a forza per margine insufficiente.` : "Nessuna operazione chiusa a forza per margine insufficiente."}</li><li>È stato scelto perché ha guadagnato: non prova che continuerà.</li></ul>`);
}
// ---- copia sulla carta (radar/copia_carta.py, copia_carta.json): solo se il file dichiara solo_carta. Nessun ordine reale
const copiaDi = () => { const C = S.CC, c = C && C.solo_carta === true && C.copie && C.copie[WALLET]; return c && c.avvio_ms ? c : null; };
const copiaRiga = () => { const c = copiaDi(); return c && c.rendimento_pct != null ? `copia sulla carta ${pcF(c.rendimento_pct, 1)}` : ""; };
const ESITO = v => v === true ? kPill("Soddisfatto", "pos") : v === false ? kPill("Non soddisfatto", "neg") : v === "in_corso" ? kPill("In corso", "warn") : kPill("Non misurato");
function lines2(P) {   // due linee in % (copia e wallet sulle monete copiabili) sullo stesso asse
  const t0 = P[0][0], t1 = P[P.length - 1][0], V = P.flatMap(p => [p[1], p[2]]).filter(x => x != null), lo = Math.min(...V, 0), hi = Math.max(...V, 0), sp = hi - lo || 1;
  const X = t => (t - t0) / (t1 - t0 || 1) * 100, Y = v => 4 + (1 - (v - lo) / sp) * 92;
  const path = k => P.filter(p => p[k] != null).map((p, i) => (i ? "L" : "M") + X(p[0]).toFixed(2) + " " + Y(p[k]).toFixed(2)).join("");
  return `<div class="sg-line sg-l2" role="img" aria-label="Rendimento della copia e del wallet dal ${dmy(t0)}"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">` +
    `<line class="zero" x1="0" x2="100" y1="${Y(0).toFixed(2)}" y2="${Y(0).toFixed(2)}"/><path class="ln w" d="${path(2)}"/><path class="ln" d="${path(1)}"/></svg></div>` +
    `<div class="sg-x"><span>${dmy(t0)}</span><span>${dmy(t1)}</span></div><div class="k-legend"><span><i class="s1"></i>copia sulla carta</span><span><i class="s4"></i>wallet, sulle sole monete copiate</span></div>`;
}
function bCopia() {
  const c = copiaDi(), C = S.CC; if (!c) return card("sgCopia", "Copia sulla carta", `<p class="k-ans sm">Dati della copia sulla carta non disponibili.</p>`);
  const k = c.confronto || {}, cr = c.criteri || {}, pos = Object.entries(c.posizioni || {}).map(([m, p]) => Object.assign({ moneta: m }, p)).sort((a, b) => Math.abs(b.valore || 0) - Math.abs(a.valore || 0));
  const P = ((c.serie || {}).punti || []).filter(p => Array.isArray(p) && p.length >= 4).map(p => [typeof p[0] === "number" ? p[0] : Date.parse(p[0]), p[2], p[3]]).filter(p => isFinite(p[0]));
  const st = `<div class="sg-st">${kStat("Valore della copia", usdC(c.equity), `partita con ${usdC(c.capitale_iniziale)}`)}${kStat("Risultato", pcF(c.rendimento_pct, 1), "dal " + dmy(c.avvio_il), cls(c.rendimento_pct))}` +
    kStat("Differenza dal wallet", k.scarto_punti == null ? "–" : `${sgn(k.scarto_punti)}${nfIT(Math.abs(k.scarto_punti), 2)} punti`, "sulle sole monete copiate") + kStat("Calo più forte", c.calo_max_pct == null ? "–" : pcF(-c.calo_max_pct, 1), "", c.calo_max_pct > 0 ? "neg" : "") + `</div>`;
  const CR = [["durata", "Durata", v => `${nfIT(v, 1)} settimane`], ["scarto", "Differenza dal wallet", v => `${nfIT(Math.abs(v), 2)} punti`], ["calo", "Calo più forte", v => nfIT(v, 1) + "%"], ["continuita", "Continuità", v => pl(v, "interruzione", "interruzioni")]].filter(([x]) => cr[x]);
  return card("sgCopia", "Copia sulla carta", `<p class="sg-warn">${ico("warn")}<span><b>Solo sulla carta.</b> ${E(C.avvertenza || "Copia simulata: nessun ordine reale.")}</span></p>${st}` + (P.length > 1 ? `<div class="sg-chB">${lines2(P)}</div>` : "") +
    `<div class="sg-sub"><h3 class="sg-h3">Posizioni della copia</h3>${pos.length ? `<div class="k-list">${pos.map(r => kRow("", E(nm(r.moneta)) + " " + lato(r.monete > 0 ? "long" : "short"), `${usdC(r.valore)} · entrata a ${pxF(r.ingresso)}`, `<b class="${cls(r.non_realizzato)}">${usdS(r.non_realizzato)}</b>`)).join("")}</div>` : `<p class="k-note">Nessuna posizione aperta nella copia.</p>`}</div>` +
    (CR.length ? `<div class="sg-sub"><h3 class="sg-h3">Criteri per pensare al reale</h3><div class="k-list">${CR.map(([x, t, f]) => kRow("", t, E(cr[x].regola), `<span class="sg-crit"><b>${cr[x].valore == null ? "–" : f(cr[x].valore)}</b>${ESITO(cr[x].esito)}</span>`)).join("")}</div></div>` : "") +
    `<p class="k-note">Copia la posizione in proporzione al conto, solo sulle monete principali e senza mai superare il proprio capitale.</p>`);
}
// ---- fine copia sulla carta
// ---- trader di pump.fun (radar/pumpfun.py, 23/12/2026): stessa sezione, dati e scheda propri; aggiornati ogni ora, niente tempo reale
const isP = d => !!d && d.tipo === "pump";
const durP = s => s < 60 ? Math.round(s) + " secondi" : s < 3600 ? pl(Math.round(s / 60), "minuto", "minuti") : s < 172800 ? pl(Math.round(s / 3600), "ora", "ore") : Math.round(s / 86400) + " giorni";
const PV = [["ultime", "Ultime", "le più recenti"], ["grandi", "Raddoppi", "le ultime che hanno almeno raddoppiato"], ["migliori", "Migliori", "le più redditizie dal 14/09"]];
function pRow(o, conData) {
  const r = o.sp ? (o.inc / o.sp - 1) * 100 : null, [w, k] = RES(o.u);
  return `<li><div class="sg-mv"><span class="a"><b>${E(o.s || short(o.m))}</b></span><span class="r"><b class="${k}">${usdS(o.u)}</b><small>${w} ${pcF(r)}</small></span><span class="d">${conData ? dmy(o.a * 1e3) + " · " : ""}<time>${hm(o.a * 1e3)}</time> · tenuta ${durP(o.a - o.da)} · spesi ${usdC(o.sp)}, incassati ${usdC(o.inc)}</span></div></li>`;
}
function pLista(d) {
  const v = PV.find(x => x[0] === S.pv) || PV[0], L = d[v[0]] || [], m = v[0] === "migliori"; let g = null, h = "";
  L.slice(0, S.n).forEach(o => { const k = m ? "" : giornoT(o.a * 1e3); if (k !== g) { h += `${g != null ? "</ul>" : ""}${k ? `<h3 class="sg-gg">${k}</h3>` : ""}<ul class="sg-mvL">`; g = k; } h += pRow(o, m); });
  return (h ? h + "</ul>" : `<p class="k-ans sm">Nessuna operazione.</p>`) + (L.length > S.n ? `<button type="button" class="sg-txt" data-piu="1" data-f="piu">Mostra altre ${Math.min(20, L.length - S.n)}</button>` : "");
}
function pumpHtml(d) {
  const G = d.giorni || [], net = g => g[4], tot = sum(G, net), F = d.fasce || {}, D = d.durate || {}, nCh = sum(Object.values(F), x => x[0]), ora = Date.parse(d.aggiornato_il);
  const da = n => sum(G.filter(g => Date.parse(g[0] + "T00:00:00Z") > ora - n * 864e5), net);
  let c = 0, mx = 0, calo = 0; const pts = G.map(g => { c += net(g); mx = Math.max(mx, c); calo = Math.min(calo, c - mx); return [Date.parse(g[0] + "T00:00:00Z"), c]; });
  const mm = []; G.forEach(g => { const k = g[0].slice(0, 7), m = mm[mm.length - 1]; if (m && m.k === k) m.netto += net(g); else mm.push({ k, netto: net(g) }); });
  const riga = (t, x, sub) => `<div class="sg-pf"><span><b>${t}</b><small>${pl(x[0], "operazione", "operazioni")} · ${nfIT(pct(x[0], nCh), x[0] / nCh < .1 ? 1 : 0)}%${sub || ""}</small></span><b class="${cls(x[1])}">${usdS(x[1])}</b></div>`;
  const nOggi = G.length ? G[G.length - 1] : null, seg = `<div class="seg" id="sgPv" role="radiogroup" aria-label="Operazioni mostrate">${PV.map(([k, t, a]) => `<button type="button" data-pv="${k}" data-f="pv|${k}" title="${a}" aria-checked="${(S.pv || "ultime") === k}">${t}</button>`).join("")}</div>`;
  return `<section class="k-card sg-card" id="sgPump" aria-label="${E(S.nome)}, riepilogo"><div class="sg-hero"><div class="sg-chB">${kStat("Guadagno stimato", usdS(tot), `dal ${dmy(d.dal)}, tolti i costi`, cls(tot), "xl")}${pts.length > 1 ? lineChart(pts, { zero: true, fmt: usdS, label: `Guadagno accumulato dal ${dmy(pts[0][0])}: ora ${usdS(tot)}` }) : ""}</div>` +
    `<div class="sg-hR"><div class="sg-st">${kStat("Ultimi 7 giorni", usdS(da(7)), "", cls(da(7)))}${kStat("Ultimi 30 giorni", usdS(da(30)), "", cls(da(30)))}${kStat("Giorni in guadagno", `${G.filter(g => net(g) > 0).length} su ${G.length}`)}${kStat("Calo più forte", usdS(calo), "dal punto più alto", cls(calo))}</div>` +
    `<p class="k-note">${nOggi ? `${nfIT(nOggi[1])} acquisti e vendite il ${dm(nOggi[0])}. ` : ""}Ora ha ${pl(d.n_aperte || 0, "moneta aperta", "monete aperte")}, ${usdC(sum(d.aperte || [], x => x.sp))} spesi.${d.profilo ? ` <a href="${E(d.profilo)}" target="_blank" rel="noopener noreferrer">Vedi il profilo su pump.fun</a>` : ""}</p></div></div></section>` +
    `<div class="sg-grid">${card("sgPl", "Cosa compra e vende", `${seg}<div class="sg-lis">${pLista(d)}</div><p class="k-note">Una riga per ogni operazione chiusa, dal primo acquisto all'ultima vendita. Ora italiana.</p>`)}` +
    `<div class="sg-grid sg-uno">${card("sgPf", "Da dove viene il guadagno", riga("In perdita", F.perdita || [0, 0]) + riga("In guadagno, meno del doppio", F.sotto_doppio || [0, 0]) + riga("Dal doppio in su", F.doppio || [0, 0]) +
      `<div class="sg-sub"><h3 class="sg-h3">Per quanto tempo tiene la moneta</h3>${riga("Fino a 3 minuti e mezzo", D["3m"] || [0, 0])}${riga("Da 3 minuti e mezzo a 15 minuti", D["15m"] || [0, 0])}${riga("Da 15 minuti a 1 ora", D["1h"] || [0, 0])}${riga("Oltre 1 ora", D.oltre || [0, 0])}</div>`)}` +
    `${mm.length ? card("sgPm", "Mese per mese", monthBars(mm)) : ""}` +
    card("sgPn", "Cosa non si vede", `<ul class="sg-lim"><li>I costi sono una stima: ${nfIT(d.costi_stimati.acquisti * 100, 2)}% su ogni acquisto e ${nfIT(d.costi_stimati.vendite * 100, 2)}% su ogni vendita.</li><li>Altri ${usdC(d.vendite_senza_acquisto)} vengono da vendite di cui non si vede l'acquisto: non sono contati.</li><li>I giorni sono quelli dell'ora UTC.</li><li>Si vede solo questo wallet su Solana, non altri che può avere.</li></ul>`) + `</div></div>`;
}
function apprHtml(d, X) {
  const r = (d.rendimento || {}).twr;
  return `<details class="k-det sg-appr" id="sgAppr"><summary><span>Approfondimenti<small>${[r != null ? "rendimento " + fr(r, 0) : "", copiaRiga(), "metodo"].filter(Boolean).join(" · ")}</small></span></summary><div class="k-detB sg-grid">${bRend(d, X)}${WALLET === PRIMO || copiaDi() ? bCopia() : ""}${bMetodo(d, X)}</div></details>`;
}

// ---- pagina: testata, schede (tablist; scelta ricordata in localStorage radarSg.tab), approfondimenti
const CORPO = { mov: tMov, pos: tPos, ord: tOrd };
if (!CORPO[S.tab]) S.tab = "mov";
const TABS = d => [["mov", "Movimenti"], ["pos", "Posizioni", (d.posizioni || []).length], ["ord", "Ordini", (d.ordini || []).length]];
const tabsHtml = d => `<div class="seg sg-tabs" role="tablist" aria-label="Schede di ${TITOLO}" id="sgTabs">${TABS(d).map(([k, t, n]) =>
  `<button type="button" role="tab" id="sgTab_${k}" aria-controls="sgTabP" data-tab="${k}" aria-selected="${S.tab === k}">${t}${n != null ? `<small>${nfIT(n)}</small>` : ""}</button>`).join("")}</div>`;
function draw() {
  const B = root.querySelector("#sgBody"), d = S.d; if (!B) return;
  if (!d) { B.innerHTML = S.err ? `<section class="k-card"><p class="k-ans sm">Dati di ${TITOLO} non arrivati.</p><p class="k-note">${E(S.err)}</p><button type="button" class="sg-txt" data-riprova="1">Riprova</button></section>` : `<p class="k-note">Caricamento…</p>`; return barra(); }
  if (isP(d)) { B.innerHTML = pumpHtml(d); return barra(); }
  B.innerHTML = `${bHead(d, d._X)}${tabsHtml(d)}<div class="sg-grid" role="tabpanel" id="sgTabP"></div>${apprHtml(d, d._X)}`; drawTab(); barra();
}
// ridisegna il pannello della scheda solo se è cambiato, restituendo il fuoco al controllo che lo aveva (data-f)
function drawTab() {
  const d = S.d; if (isP(d)) return ridisegnaP(d); const p = root.querySelector("#sgTabP"); if (!d || !p) return;
  const h = CORPO[S.tab](d, d._X); p.setAttribute("aria-labelledby", "sgTab_" + S.tab); if (p._h === h) return;
  const a = document.activeElement, f = p.contains(a) && a.dataset.f, tw = p.querySelector(".sg-tw"), sx = tw ? tw.scrollLeft : 0; p.innerHTML = p._h = h;
  if (sx && p.querySelector(".sg-tw")) p.querySelector(".sg-tw").scrollLeft = sx;
  if (f != null) { const e = p.querySelector(`[data-f="${CSS.escape(f)}"]`); if (e) e.focus({ preventScroll: true }); }
}
function ridisegnaP(d) {   // solo lista e selettore delle operazioni; il fuoco torna al controllo che lo aveva (data-f)
  const a = document.activeElement, f = a && a.dataset && a.dataset.f, L = root.querySelector("#sgPl .sg-lis"); if (!L) return;
  L.innerHTML = pLista(d); root.querySelectorAll("#sgPv button").forEach(b => b.setAttribute("aria-checked", String(b.dataset.pv === (S.pv || "ultime"))));
  const e = f && root.querySelector(`[data-f="${CSS.escape(f)}"]`); if (e) e.focus({ preventScroll: true });
}
// aggiorna ciò che cambia con il tempo reale
function ridisegna() {
  barra(); const d = S.d, H = root.querySelector("#sgHead"); if (!d || !H) return; H.outerHTML = bHead(d, d._X);
  TABS(d).forEach(([k, , n]) => { const s = root.querySelector(`#sgTab_${k} small`); if (s) s.textContent = nfIT(n); }); drawTab();
}
function aggiorna(d) { d._X = derive(d); d._M = movimenti(d._X.all, dmy); }
async function carica() {
  const w = WALLET; S.err = null; draw();   // w: se intanto si sceglie un altro wallet, la risposta di prima si scarta
  try { const d = await get(WALLET + ".json"); if (w !== WALLET) return; if (isP(d)) { d.profilo = (voce() || {}).profilo; S.d = d; draw(); return sveglia(); } if (!d || !d.operazioni || !d.copertura_dal) throw new Error("il file del wallet non ha ancora operazioni"); d._h = { posizioni: d.posizioni, ordini: d.ordini, prezzi: d.prezzi, conto: d.conto, operazioni: d.operazioni }; aggiorna(d); S.d = d; }
  catch (e) { if (w !== WALLET) return; S.err = e.message; }
  draw(); sveglia();
}
// ---- scelta del wallet: riga con nome e indirizzo, selettore (solo se ce n'è più di uno) e nota dei wallet solo osservati
const voce = () => WS.find(x => x.indirizzo === WALLET);
const chiHtml = () => { const w = voce(); return `<p class="k-note">${E(S.nome)} <code title="${E(WALLET)}">${short(WALLET)}</code> · Contesto, non segnale. Non è consulenza finanziaria.</p>` +
  (w && w.nota ? `<p class="sg-warn">${ico("warn")}<span>${E(w.nota)}</span></p>` : ""); };
const sceltaHtml = () => WS.length > 1 ? `<div class="seg sg-w" role="group" aria-label="Wallet mostrato" id="sgW">${WS.map(x => `<button type="button" data-w="${E(x.indirizzo)}" aria-pressed="${x.indirizzo === WALLET}">${E(x.breve || x.nome)}</button>`).join("")}</div>` : "";
function scegli(a) {
  if (a === WALLET || !WS.some(x => x.indirizzo === a)) return; WALLET = a; try { localStorage.setItem("radarSg.w", a); } catch (_) {}
  clearTimeout(LV.t); Object.assign(LV, nuovoLV()); Object.assign(S, { d: null, nome: voce().nome || "", az: null, tutti: false, n: 12, so: {}, xp: null });   // le risposte del wallet di prima si scartano (gen)
  root.querySelectorAll("#sgW button").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.w === a))); root.querySelector("#sgChi").innerHTML = chiHtml(); carica();
}
root.addEventListener("click", e => {
  const q = s => e.target.closest(s); let b;
  if ((b = q("[data-w]"))) return scegli(b.dataset.w);
  if (q("[data-riprova]")) return void carica();
  if (q("[data-sw]")) { LV.on = !LV.on; try { localStorage.setItem("radarSg.live", LV.on ? "1" : "0"); } catch (_) {}
    if (!LV.on) { clearTimeout(LV.t); Object.assign(LV, nuovoLV()); orario(); ridisegna(); } return void sveglia(); }
  if (!S.d) return;
  if ((b = q("[data-tab]"))) { S.tab = b.dataset.tab; try { localStorage.setItem("radarSg.tab", S.tab); } catch (_) {}
    root.querySelectorAll("#sgTabs [role=tab]").forEach(x => x.setAttribute("aria-selected", String(x === b))); return drawTab(); }
  if ((b = q("[data-op]"))) return apriOp(b.dataset.op);
  if ((b = q("[data-az4]"))) { const k = b.dataset.az4 || null; S.az = S.az === k ? null : k; S.n = 12; return drawTab(); }
  if (q("[data-tutti]")) { S.tutti = !S.tutti; S.n = 12; return drawTab(); }
  if (q("[data-piu]")) { S.n += 20; return drawTab(); }
  if ((b = q("[data-pv]"))) { S.pv = b.dataset.pv; S.n = 12; return drawTab(); }
  if ((b = q("[data-per]"))) { S.per = b.dataset.per; return drawTab(); }
  if ((b = q("[data-xo]"))) { S.xp = S.xp === b.dataset.xo ? null : b.dataset.xo; return drawTab(); }
  if ((b = q("[data-so]"))) { const { so: id, sk: k, sd } = b.dataset, o = S.so[id] || {}; S.so[id] = { k, d: o.k === k ? (o.d === "asc" ? "desc" : "asc") : sd }; drawTab(); }
});

// ---- tempo reale: richieste a Hyperliquid (solo WALLET), stato, barra in alto (pesi e intervalli in testa al file)
const HL = "https://api.hyperliquid.xyz/info";
const LT = window.__sgLiveTest || {};   // solo per i test: intervalli ridotti
// dex = mercati attivi · fills = esecuzioni dopo il file orario · pos = quantità per moneta dell'ultimo giro · live = ultimo stato letto
const nuovoLV = () => ({ t: null, delay: 0, next: 0, err: null, ok: 0, dex: new Set([""]), scan: 0, fills: new Map(), fillsAt: 0, ultima: 0, pos: null, live: null, gen: (LV && LV.gen || 0) + 1 });
var LV = null; LV = Object.assign(nuovoLV(), { on: true, busy: false, base: LT.stato || 20e3, fillsMs: LT.fills || 60e3, max: LT.max || 120e3, rescan: LT.rescan || 600e3, budget: LT.budget || 600, dexAll: null, wlog: [], last: 0 });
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

const dArg = d => d ? { dex: d } : {};
const TAGLIO = d => Date.parse(d.copertura_al || d.aggiornato_il) + 999;   // il file orario ha i secondi, le esecuzioni i millesimi
async function ciclo() {
  const now = Date.now(), gen = LV.gen, a = WALLET, d = S.d;
  if (!LV.dexAll) LV.dexAll = [""].concat((await hl({ type: "perpDexs" }) || []).filter(x => x && x.name).map(x => x.name));
  const full = now - LV.scan >= LV.rescan, pos = [], perDex = [];
  const cs = await Promise.all((full ? LV.dexAll : [...LV.dex]).map(x => hl({ type: "clearinghouseState", user: a, ...dArg(x) }).then(r => [x, r || {}])));
  cs.forEach(([x, r]) => { const v = fN((r.marginSummary || {}).accountValue), P = (r.assetPositions || []).filter(p => fN(p.position.szi)); if (v || P.length) perDex.push({ dex: x, valore: v }); P.forEach(p => pos.push(hlPos(p.position))); });
  const dex = full ? new Set([""].concat(perDex.map(x => x.dex), ((d._h.conto || {}).per_dex || []).map(x => x.dex), (d._h.ordini || []).map(o => o.dex || "")).filter(x => LV.dexAll.includes(x))) : LV.dex;
  const oo = await Promise.all([...dex].map(x => hl({ type: "frontendOpenOrders", user: a, ...dArg(x) }))), ord = [...new Map(oo.flat().filter(Boolean).map(o => [o.oid, hlOrd(o)])).values()];
  // esecuzioni: ogni 60 s, o subito se una posizione è cambiata dal giro prima
  const Q = {}; pos.forEach(p => { Q[p.moneta] = p.monete; }); const mossa = LV.pos && [...new Set(Object.keys(Q).concat(Object.keys(LV.pos)))].some(m => Q[m] !== LV.pos[m]);
  const leggi = mossa || now - LV.fillsAt >= LV.fillsMs - 500, fills = leggi ? await hl({ type: "userFillsByTime", user: a, startTime: LV.ultima || TAGLIO(d) + 1, aggregateByTime: true }) || [] : [];
  const mids = {}; await Promise.all([...new Set(pos.concat(ord).map(x => dexOf(x.moneta)))].map(x => hl({ type: "allMids", ...dArg(x) }).then(m => Object.assign(mids, m || {})).catch(() => {})));
  if (gen !== LV.gen || !LV.on) return;   // interruttore spento nel frattempo: risposta ignorata
  if (full) { LV.dex = dex; LV.scan = now; } LV.pos = Q;
  const prima = LV.fillsAt === 0; if (leggi) LV.fillsAt = now;
  fills.forEach(f => { if (!LV.fills.has(f.tid)) LV.fills.set(f.tid, { ...f, arr: prima ? 0 : Date.now() }); LV.ultima = Math.max(LV.ultima, f.time); });
  const prezzi = {}; pos.forEach(p => { prezzi[p.moneta] = fN(mids[p.moneta]) || p.valore / Math.abs(p.monete); });
  ord.forEach(o => { const px = fN(mids[o.moneta]) || prezzi[o.moneta]; if (px) { prezzi[o.moneta] = px; if (o.prezzo) { o.prezzo_ora = px; o.distanza_pct = r2(100 * (o.prezzo / px - 1)); } } });
  LV.live = { posizioni: pos.sort((x, y) => y.valore - x.valore), ordini: azOrdini(ord, pos), prezzi, perDex, t: Date.now() }; vivo();
}
// applica lo stato dal vivo al documento (l'originale orario resta in d._h)
function vivo() {
  const d = S.d, L = LV.live, h = d._h, c = h.conto || {}, F = [...LV.fills.values()], taglio = TAGLIO(d), base = (h.operazioni.chiuse || []).concat(h.operazioni.aperte || []);
  const esp = r2(sum(L.posizioni, p => p.valore)), nr = r2(sum(L.posizioni, p => p.non_realizzato)), real = sum(F, f => f.time > taglio ? fN(f.closedPnl) - fN(f.fee) : 0), ops = unisci(base, F, taglio, WALLET);
  d._delta = nr - (c.non_realizzato || 0) + real; d.posizioni = L.posizioni; d.ordini = L.ordini; d.prezzi = Object.assign({}, h.prezzi, L.prezzi);
  d.conto = Object.assign({}, c, { esposizione: esp, non_realizzato: nr, valore_totale: c.valore_totale != null ? r2(c.valore_totale + d._delta) : c.valore_totale });
  d.operazioni = Object.assign({}, h.operazioni, { chiuse: ops.filter(o => o.stato !== "aperta"), aperte: ops.filter(o => o.stato === "aperta") }); d._live = L.t; aggiorna(d);
}
function orario() { const d = S.d; if (d) { Object.assign(d, d._h, { _live: null, _delta: 0 }); aggiorna(d); } }   // tempo reale spento: si torna al file orario
// niente richieste dietro la schermata di accesso (#authGate visibile: non autenticati o sessione scaduta; verifica sul sito del 20/12)
const gateAperto = () => { const g = document.getElementById("authGate"); return !!(g && !g.hidden); };
const attivo = () => LV.on && !root.hidden && !gateAperto() && document.visibilityState === "visible" && !!S.d && !isP(S.d);
function pianifica(ms) { clearTimeout(LV.t); LV.t = setTimeout(giro, Math.max(0, ms)); }
async function giro() {
  LV.t = null; if (!attivo() || LV.busy) return barra();
  const p = pesoMin(); if (LV.last && p + LV.last > LV.budget) { const t0 = LV.wlog[0] ? LV.wlog[0][0] + 60e3 - Date.now() : 1e3; LV.next = Date.now() + t0; barra(); return pianifica(t0 + 50); }
  LV.busy = true; const n0 = LV.wlog.length, gen = LV.gen; let err = null;
  try { await ciclo(); } catch (e) { err = (e && e.name === "AbortError") ? "nessuna risposta" : (e && e.message) || "errore"; }
  LV.busy = false; LV.last = sum(LV.wlog.slice(n0), x => x[1]) || LV.last;   // peso dell'ultimo giro: serve a non sforare BUDGET al prossimo
  root.dataset.sgPeso = String(pesoMin());
  if (gen === LV.gen) { LV.err = err; if (err) LV.delay = Math.min(LV.max, LV.delay ? LV.delay * 2 : LV.base * 2); else { LV.delay = 0; LV.ok = Date.now(); } LV.next = Date.now() + (err ? LV.delay : LV.base); ridisegna(); }
  if (attivo()) pianifica(LV.next - Date.now());
}
function sveglia() {
  if (attivo()) { if (!LV.t && !LV.busy) pianifica(LV.next - Date.now()); } else { clearTimeout(LV.t); LV.t = null; }
  barra();
}
// barra in alto: punto verde «In tempo reale · aggiornato hh:mm:ss», pausa con l'ora del nuovo tentativo, o data del file orario
function statoBarra() {
  const h = S.d ? `Dati del ${dmy(S.d.aggiornato_il)} alle ${hm(S.d.aggiornato_il)}` : "Dati non ancora arrivati";
  if (!LV.on || isP(S.d)) return ["off", S.d ? h + ", aggiornati ogni ora" : h];
  if (!S.d) return ["wait", h];
  if (LV.err) return ["err", `Tempo reale in pausa, riprovo alle ${hm(LV.next)}. ${LV.ok ? `Ultimi dati delle ${hm(LV.ok)}` : h}`];
  if (document.visibilityState !== "visible") return ["hid", "Tempo reale in pausa: scheda non visibile"];
  if (!LV.ok) return ["wait", `Collegamento in tempo reale… ${h}`];
  return ["on", `In tempo reale · aggiornato ${hms(LV.ok)}`];
}
function barra() {
  const b = root.querySelector("#sgLive"); if (!b) return;
  const [k, t] = statoBarra(), tx = b.querySelector(".tx"); b.dataset.st = root.dataset.live = k; if (tx.textContent !== t) tx.textContent = t;
  const sw = b.querySelector(".sg-sw"); sw.setAttribute("aria-checked", String(LV.on)); sw.hidden = isP(S.d) || (voce() || {}).tipo === "pump";
}
document.addEventListener("visibilitychange", sveglia);
new MutationObserver(sveglia).observe(root, { attributes: true, attributeFilter: ["hidden"] });
{ const g = document.getElementById("authGate"); if (g) new MutationObserver(sveglia).observe(g, { attributes: true, attributeFilter: ["hidden"] }); }

(async () => {
  const [el, CC, PU] = await Promise.all([get("elenco.json"), get("copia_carta.json").catch(() => null), get("pump.json").catch(() => null)]), tutti = (Array.isArray(el) ? el : []).concat(Array.isArray(PU) ? PU : []).filter(x => x && x.indirizzo && (x.indirizzo === PRIMO || x.mostra === true));
  WS = tutti.sort((x, y) => (y.indirizzo === PRIMO) - (x.indirizzo === PRIMO));
  try { const a = localStorage.getItem("radarSg.w"); if (WS.some(x => x.indirizzo === a)) WALLET = a; } catch (_) {}
  const w = voce(); S.CC = CC && CC.copie ? CC : null; S.nome = (w && w.nome) || "Wallet seguito";
  const t = new URLSearchParams(location.search).get("tab"); if (CORPO[t]) S.tab = t;   // link diretto: ?tab=mov|pos|ord
  root.innerHTML = `<div class="sg-top"><h1>${TITOLO}</h1>${sceltaHtml()}<div id="sgChi">${chiHtml()}</div></div>` +
    `<div class="sg-lv" id="sgLive"><i class="dot" aria-hidden="true"></i><span class="tx"></span><button type="button" class="sg-sw" role="switch" aria-checked="false" data-sw="1"><span class="tr" aria-hidden="true"><i></i></span><span class="lb">Tempo reale</span></button></div><div id="sgBody"></div>`;
  if (w) await carica(); else { root.querySelector("#sgBody").innerHTML = `<section class="k-card"><p class="k-ans sm">${E(S.nome)} non è più nell'elenco dei wallet raccolti: nessun dato da mostrare.</p></section>`; barra(); }
  root.dataset.ready = "1";
})().catch(err => { root.innerHTML = `<section class="k-card"><p class="k-ans sm">Dati di ${TITOLO} non disponibili.</p><p class="k-note">${E(err.message)}</p></section>`; root.dataset.ready = "err"; });
})();
