// «Popeye» (Altro, 29/12/2026): operazioni pubblicate da @SailorManCrypto e «Strategia Popeye», la sua range deviation girata in automatico sulla carta.
// Dati: popeye/operazioni.json (scritto a mano dai suoi post), popeye/carta.json (radar/popeye.py, ogni ora), popeye/test.json. Solo lettura.
(function () {
  "use strict";
  const B = $("poB"); if (!B) return;
  const e = escS, el = s => B.querySelector(s), MIN = 30, X = "https://x.com/SailorManCrypto";
  let P, C, T, tab = "ora", chi = "tutte";
  const R2 = x => x == null ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + nfIT(Math.abs(x), 2) + "R", cl = x => x > 0 ? "pos" : x < 0 ? "neg" : "", dI = s => s.slice(8, 10) + "/" + s.slice(5, 7) + "/" + s.slice(0, 4);
  const pz = x => x == null ? "–" : "$" + nfIT(Math.abs(x), Math.abs(x) >= 1e4 ? 0 : 1), roma = s => new Date(s.replace(" ", "T").slice(0, 19) + "Z").toLocaleString("it-IT", { timeZone: "Europe/Rome", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const giorno = o => o.dal ? (o.dal === o.al ? dI(o.al) : o.dal.slice(8, 10) + "–" + dI(o.al)) : dI(o.uscita || o.pubblicata), somma = L => L.reduce((a, o) => a + o.r, 0), n1 = (n, a, b) => n + " " + (n === 1 ? a : b);
  const mis = L => { const v = L.filter(o => o.r > 0), p = L.filter(o => o.r < 0), g = somma(v), q = -somma(p); return { n: L.length, v: v.length, p: p.length, z: L.length - v.length - p.length, r: somma(L), m: L.length ? somma(L) / L.length : null, pf: q ? g / q : null }; };
  const chiuse = () => P.operazioni.filter(o => o.stato === "chiusa"), vive = () => P.operazioni.filter(o => o.stato === "aperta" || o.stato === "attesa");
  const ST = { attesa: "In attesa", aperta: "Aperta" }, TB = [["ora", "In corso"], ["ops", "Operazioni"], ["cfr", "Confronto"], ["reg", "Regole"]];
  const tag = (t, on) => `<span class="poS${on ? " on" : ""}">${t}</span>`, dl = L => `<dl>${L.filter(Boolean).map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("")}</dl>`;

  function flusso(k) {
    const [a, h] = k.split("|"), o = C.flussi[k].ordine, l = C.livelli[k], capo = s => `<header><b>${a} · range ${h}h</b>${s}</header>`;
    if (o) { const ap = o.stato === "aperta"; return `<div class="poC">${capo(tag((o.lato > 0 ? "LONG" : "SHORT") + " · " + (ap ? "aperta" : "ordine in attesa"), 1))}${dl([[ap ? "Ingresso" : "Limite", pz(ap ? o.prezzo : o.entra)], ["Stop", pz(o.stop) + (o.quota < 1 ? " (in pari)" : "")], o.quota < 1 ? null : ["Metà posizione a", pz(o.meta)], ["Obiettivo", pz(o.basso)], l && ["Prezzo", pz(l.prezzo)], ap ? ["Aperta il", roma(o.ingresso)] : ["Valido fino al", roma(o.scade)]])}</div>`; }
    if (!l) return `<div class="poC">${capo(tag("Dati non arrivati"))}</div>`;
    const lato = l.trend > 0 ? "Sopra la media a 200 giorni: solo long" : l.trend < 0 ? "Sotto la media a 200 giorni: solo short" : "Media a 200 giorni non disponibile";
    if (l.alto == null) return `<div class="poC">${capo(tag("Nessun range valido"))}<p class="k-note">Prezzo ${pz(l.prezzo)}. ${lato}.</p></div>`;
    const q = (l.prezzo - l.basso) / (l.alto - l.basso), dove = q > 1 ? "Il prezzo è sopra il range" : q < 0 ? "Il prezzo è sotto il range" : `Il prezzo è al ${nfIT(q * 100, 0)}% del range`;
    return `<div class="poC">${capo(tag("Nessun ordine"))}<div class="poR" aria-hidden="true"><i style="left:${Math.max(0, Math.min(100, q * 100)).toFixed(1)}%"></i></div><div class="poE"><span>${pz(l.basso)}</span><span>${pz(l.alto)}</span></div><p class="k-note">${dove}: ${pz(l.prezzo)}. ${lato}.</p></div>`;
  }
  const vecchia = o => Date.now() - Date.parse(o.pubblicata) > 14 * 864e5;
  const sua = o => `<div class="poC"><header><b>${e(o.mercato)} ${o.lato.toUpperCase()}</b>${tag(vecchia(o) ? "Esito non ricevuto" : ST[o.stato], !vecchia(o))}</header>${o.ingresso ? dl([["Ingresso", pz(o.ingresso)], ["Stop", pz(o.stop)], ["Obiettivi", o.obiettivi.map(pz).join(" · ") || "–"]]) : ""}<p class="k-note">${o.nota ? e(o.nota) + " " : ""}<a href="${e(o.fonte)}" target="_blank" rel="noopener">Post</a></p></div>`;

  function ora() {
    const V = vive(), ks = C ? Object.keys(C.flussi) : [];
    return `<h3>Strategia Popeye, in automatico</h3>${ks.length ? `<div class="poL">${ks.map(flusso).join("")}</div><p class="k-note">Aggiornata ${roma(C.aggiornato)}. Gli avvisi arrivano su Telegram con il titolo «Strategia Popeye».</p>` : `<p class="k-note">Parte al prossimo aggiornamento orario.</p>`}
      <h3>Operazioni di Popeye</h3>${V.length ? `<div class="poL">${V.map(sua).join("")}</div>` : ""}<p class="k-note">Ultime notizie dai suoi post: ${dI(P.operazioni.map(o => o.pubblicata).sort().pop())}. Le nuove operazioni compaiono qui quando vengono registrate.</p>`;
  }

  function barre() {
    const g = el("#poG"); if (!g) return; const L = chiuse(), w = g.clientWidth || 340, h = 210, ml = 40, mt = 12, mb = 12, M = Math.ceil(Math.max(...L.map(o => o.r))), m = Math.floor(Math.min(0, ...L.map(o => o.r))), y = v => mt + (M - v) / (M - m) * (h - mt - mb), s = (w - ml) / L.length, bw = Math.min(24, s - 4);
    let o = ""; for (let v = m; v <= M; v++) if (v % 2 === 0 || v === m) o += `<line class="${v ? "gr" : "ax"}" x1="${ml}" x2="${w}" y1="${y(v)}" y2="${y(v)}"/><text x="${ml - 8}" y="${y(v) + 4}" text-anchor="end">${v > 0 ? "+" : v < 0 ? "−" : ""}${Math.abs(v)}R</text>`;
    const barra = (r, x) => { if (!r) return `<rect class="b z" x="${x}" y="${y(0) - 1.5}" width="${bw}" height="3" rx="1.5"/>`; const H = Math.max(2, Math.abs(y(r) - y(0))), k = Math.min(4, H), a = y(0), f = r > 0 ? -1 : 1; return `<path class="b ${r > 0 ? "p" : "n"}" d="M${x} ${a}v${f * (H - k)}q0 ${f * k} ${k} ${f * k}h${bw - 2 * k}q${k} 0 ${k} ${-f * k}v${-f * (H - k)}z"/>`; };
    L.forEach((q, i) => { o += `<g data-i="${i}" tabindex="0" role="img" aria-label="${e(q.mercato)} ${q.lato}, ${R2(q.r)}"><rect class="h" x="${ml + i * s}" y="0" width="${s}" height="${h}"/>${barra(q.r, ml + i * s + (s - bw) / 2)}</g>`; });
    g.innerHTML = `<svg viewBox="0 0 ${w} ${h}" height="${h}" role="group" aria-label="Risultato in R delle ${L.length} operazioni chiuse di Popeye, in ordine">${o}</svg><div class="poT" hidden></div>`;
    const t = g.querySelector(".poT"), su = ev => { const G = ev.target.closest("[data-i]"); t.hidden = !G; if (!G) return; const i = +G.dataset.i, q = L[i]; t.innerHTML = `<b>${e(q.mercato)} ${q.lato} ${R2(q.r)}</b>${giorno(q)}<br>Totale fin qui ${R2(somma(L.slice(0, i + 1)))}`; t.style.left = Math.max(0, Math.min(w - t.offsetWidth, ml + (i + .5) * s - t.offsetWidth / 2)) + "px"; };
    g.onpointermove = g.onclick = su; g.onfocusin = su; g.onpointerleave = g.onfocusout = () => { t.hidden = true; };
  }

  function ops() {
    const A = (C ? C.chiuse : []).map(o => ({ ...o, chi: "Algoritmo", mercato: o.asset + " " + o.ore + "h", es: o.motivo, k: o.uscita })), S = P.operazioni.filter(o => o.stato !== "annullata").map((o, i) => ({ ...o, chi: "Popeye", es: o.stato === "chiusa" ? (o.r > 0 ? "vinta" : o.r < 0 ? "persa" : "in pari") : vecchia(o) ? "esito non ricevuto" : ST[o.stato].toLowerCase(), k: o.al || o.pubblicata, i }));
    const L = [...(chi !== "algoritmo" ? S : []), ...(chi !== "popeye" ? A : [])].sort((a, b) => a.k < b.k ? 1 : a.k > b.k ? -1 : (b.i || 0) - (a.i || 0));
    return `<h3>Diario di Popeye, operazione per operazione</h3><div class="poG" id="poG"></div>
      <div class="poF" role="group" aria-label="Quali operazioni">${[["tutte", "Tutte"], ["popeye", "Popeye"], ["algoritmo", "Algoritmo"]].map(([k, t]) => `<button type="button" data-chi="${k}" aria-pressed="${chi === k}">${t}</button>`).join("")}</div>
      ${L.length ? `<div class="poW" tabindex="0" role="region" aria-label="Elenco delle operazioni"><table id="poOp"><thead><tr><th scope="col">Mercato</th><th scope="col">Risultato</th><th scope="col">Esito</th><th scope="col">Data</th><th scope="col">Di chi</th></tr></thead><tbody>${L.map(o => `<tr><th scope="row">${e(o.mercato)} ${o.lato}</th><td class="${cl(o.r)}">${R2(o.r)}</td><td>${e(o.es)}</td><td>${giorno(o)}</td><td>${o.chi}</td></tr>`).join("")}</tbody></table></div>` : `<p class="k-note">L'algoritmo non ha ancora chiuso operazioni.</p>`}
      <p class="k-note">I risultati di Popeye sono dichiarati da lui, senza prezzi né commissioni; quelli dell'algoritmo sono al netto dei costi. Per le sue operazioni di settembre si conosce solo la settimana; quelle di novembre e dicembre vengono da post per abbonati, quindi senza prezzi. Per HYPE long ha dichiarato solo il target raggiunto: il risultato è calcolato. Mancano le operazioni di cui non ha dichiarato il risultato. <a href="${X}/status/2099159905026396524" target="_blank" rel="noopener">Diario originale</a></p>`;
  }

  function cfr() {
    const da = C ? C.avvio.slice(0, 10) : null, d = chiuse(), nuove = d.filter(o => da && o.dal_vivo && o.pubblicata >= da), bt = o => o.mercato === "BTC" || o.mercato === "ETH", a = mis(nuove.filter(bt)), al = mis(nuove.filter(o => !bt(o))), b = mis(C ? C.chiuse : []), s = mis(d), bc = mis(d.filter(o => o.mercato === "BTC")), pr = mis(d.filter(o => o.dal_vivo)), po = mis(d.filter(o => !o.dal_vivo));
    const riga = (n, f, c) => `<tr><th scope="row">${n}</th>${[a, b].map(m => `<td class="${c ? cl(f(m)) : ""}">${c ? R2(f(m)) : f(m) == null ? "–" : f(m)}</td>`).join("")}</tr>`, basta = a.n >= MIN && b.n >= MIN;
    return `<h3>Da quando gira l'algoritmo${da ? ", " + dI(da) : ""}</h3><div class="poW"><table id="poCf"><thead><tr><th scope="col">BTC ed ETH</th><th scope="col">Popeye</th><th scope="col">Algoritmo</th></tr></thead><tbody>${riga("Chiuse", m => m.n)}${riga("Vinte", m => m.v)}${riga("Totale", m => m.n ? m.r : null, 1)}${riga("Media", m => m.m, 1)}${riga("Vinti per 1R perso", m => m.pf == null ? null : nfIT(m.pf, 2))}</tbody></table></div>
      <p class="k-note">${basta ? "Ci sono almeno " + MIN + " operazioni chiuse per parte." : `Servono almeno ${MIN} operazioni chiuse per parte prima di dire chi va meglio.`} Contano solo le operazioni di Popeye registrate prima dell'esito.${al.n ? ` Altre monete, a parte: ${al.n} chiuse, ${R2(al.r)}.` : ""}</p>
      <h3>Quando le ha pubblicate</h3><div class="poK">${kStat("Prima dell'esito", R2(pr.r), n1(pr.n, "operazione", "operazioni"), cl(pr.r))}${kStat("A risultato già visibile", R2(po.r), n1(po.n, "operazione", "operazioni"), cl(po.r))}</div>
      <p class="k-note">Solo le prime dimostrano qualcosa: chi legge poteva ancora seguirle. Le altre comprendono il diario di settembre e tre post usciti con il prezzo già a circa +2R. Può averle annunciate prima altrove, per esempio su Telegram.</p>
      <h3>Le sue operazioni finora</h3><div class="poK">${kStat("Totale", R2(s.r), n1(s.n, "chiusa", "chiuse"), cl(s.r))}${kStat("Vinte, perse, in pari", `${s.v} · ${s.p} · ${s.z}`, nfIT(100 * s.v / s.n, 0) + "% vinte")}${kStat("Solo BTC", R2(bc.r), n1(bc.n, "chiusa", "chiuse"), cl(bc.r))}${kStat("Senza le 2 migliori", R2(s.r - d.map(o => o.r).sort((x, y) => y - x).slice(0, 2).reduce((x, y) => x + y, 0)), `su ${R2(s.r)} in tutto`)}</div>
      <p class="k-note">Sono operazioni scelte e pubblicate da lui, ancora poche per giudicare. Un controllo esterno sulle sue previsioni BTC ne conta 13 centrate, 4 parziali e 10 sbagliate su 27 concluse (<a href="https://worthafollow.com" target="_blank" rel="noopener">worthafollow.com</a>).</p>`;
  }

  function reg() {
    const V = T.varianti, f = V.find(v => v.id === "V5");
    return `<p class="poA"><b>Nel test storico la strategia non ha retto.</b> Su BTC ed ETH la regola completa rende ${R2(f.sviluppo.r_medio)} a operazione nel 2018–2024 e ${R2(f.prova.r_medio)} nel 2025–2026. Nessuna delle sei versioni provate supera la prova, compresa la nostra. Gira sulla carta per il confronto: non è un consiglio di acquisto.</p>
      <h3>Che cosa fa</h3><ol class="poO"><li><b>Range.</b> Cerca a 4 ore e a 1 ora una fascia di prezzo toccata almeno due volte sopra e due sotto.</li><li><b>Uscita.</b> Aspetta che il prezzo esca dal bordo con volume alto. Qui non entra.</li><li><b>Rientro.</b> Una candela deve chiudere di nuovo dentro il range.</li><li><b>Conferma.</b> Sui 15 minuti il prezzo deve rompere l'ultimo minimo (o massimo) locale. L'ordine aspetta il ritorno a quel livello.</li><li><b>Trend.</b> Solo long sopra la media a 200 giorni, solo short sotto.</li><li><b>Stop e obiettivi.</b> Stop oltre la punta dell'uscita; metà posizione a metà range con stop in pari, il resto al bordo opposto. Il rapporto deve essere almeno 1:3.</li><li><b>Uscita anticipata.</b> Chiude se una candela torna a chiudere fuori dal range.</li></ol>
      <h3>Il test, versione per versione</h3><div class="poW" tabindex="0" role="region" aria-label="Esito del test storico"><table id="poTe"><thead><tr><th scope="col">Versione</th><th scope="col">2018–2024</th><th scope="col">2025–2026</th><th scope="col">Operazioni</th><th scope="col">$10.000 dal 2021</th></tr></thead><tbody>${V.map(v => `<tr${v.id === "V5" ? ' class="me"' : ""}><th scope="row">${e(v.nome)}</th><td class="${cl(v.sviluppo.r_medio)}">${R2(v.sviluppo.r_medio)}</td><td class="${cl(v.prova.r_medio)}">${R2(v.prova.r_medio)}</td><td>${v.sviluppo.n + v.prova.n}</td><td>${usd(v.dal2021.conto)}</td></tr>`).join("")}</tbody></table></div>
      <p class="k-note">Media per operazione, costi compresi, rischio 1% a operazione. In evidenza la versione che gira adesso. È la nostra traduzione in regole fisse: Popeye sceglie a mano quali setup prendere, e questo il test non lo misura.</p>
      <h3>Secondo giro di prove, 29/12/2026</h3><div class="poW" tabindex="0" role="region" aria-label="Esito del secondo giro di prove"><table id="poT2"><thead><tr><th scope="col">Strategia</th><th scope="col">2018–2024</th><th scope="col">2025–2026</th><th scope="col">Versioni</th></tr></thead><tbody>${T.secondo.map(v => `<tr><th scope="row">${e(v.nome)}</th><td class="${cl(v.sviluppo[1])}">${fra(v.sviluppo)}</td><td class="${v.prova[0] * v.prova[1] > 0 ? cl(v.prova[1]) : ""}">${fra(v.prova)}</td><td>${v.versioni}</td></tr>`).join("")}</tbody></table></div>
      <p class="k-note">Media per operazione, dalla versione peggiore alla migliore. Nessuna supera la prova, quindi l'algoritmo resta quello di prima. Le regole vengono dai post per abbonati e qui non sono riportate.</p>
      <p class="k-note">Fonti della versione in uso, tutte pubbliche: <a href="${X}/status/2067894810762002873" target="_blank" rel="noopener">il setup</a> · <a href="${X}/status/2098035339898114209" target="_blank" rel="noopener">le uscite da evitare</a> · <a href="${X}/status/2077707059714195938" target="_blank" rel="noopener">il voto ai setup</a>.</p>`;
  }

  function fra([a, b]) { return `${R2(a)} / ${R2(b)}`; }

  const F = { ora, ops, cfr, reg };
  function disegna() { TB.forEach(([k]) => { const b = el(`[data-tab="${k}"]`), on = tab === k; b.setAttribute("aria-selected", on); b.tabIndex = on ? 0 : -1; const s = el("#poT-" + k); s.hidden = !on; s.innerHTML = on ? F[k]() : ""; }); if (tab === "ops") barre(); }
  function monta() {
    const s = mis(chiuse()), b = mis(C ? C.chiuse : []), ord = C ? Object.values(C.flussi).map(f => f.ordine).filter(Boolean) : [], ap = ord.filter(o => o.stato === "aperta").length;
    B.innerHTML = `<p class="k-note">Le operazioni pubblicate da <a href="${X}" target="_blank" rel="noopener">@SailorManCrypto</a> accanto a un algoritmo che segue le sue regole sulla carta, senza ordini reali. 1R è quanto si rischia in un'operazione: rischiando $100, +2R sono $200 guadagnati e −1R sono $100 persi.</p>
      <div class="poK">${kStat("Popeye, dichiarato", R2(s.r), n1(s.n, "operazione chiusa", "operazioni chiuse"), cl(s.r))}${kStat("Algoritmo", b.n ? R2(b.r) : "–", b.n ? n1(b.n, "chiusa", "chiuse") : "nessuna chiusa", cl(b.r))}${kStat("Algoritmo, aperte", String(ap), n1(ord.length - ap, "ordine in attesa", "ordini in attesa"))}${kStat("Conto di prova", usd(C ? C.riepilogo.conto : 1e4), "partito da $10.000")}</div>
      <div class="poTs" role="tablist" aria-label="Popeye">${TB.map(([k, t]) => `<button type="button" role="tab" id="poTb-${k}" aria-controls="poT-${k}" data-tab="${k}">${t}</button>`).join("")}</div>${TB.map(([k]) => `<section role="tabpanel" id="poT-${k}" aria-labelledby="poTb-${k}"></section>`).join("")}`;
    B.onclick = ev => { const b = ev.target.closest("button"); if (!b) return; if (b.dataset.tab) { tab = b.dataset.tab; disegna(); } else if (b.dataset.chi) { chi = b.dataset.chi; disegna(); el(`[data-chi="${chi}"]`).focus({ preventScroll: true }); } };
    el(".poTs").onkeydown = ev => { const d = { ArrowRight: 1, ArrowLeft: 3 }[ev.key]; if (!d) return; ev.preventDefault(); tab = TB[(TB.findIndex(t => t[0] === tab) + d) % 4][0]; disegna(); el(`[data-tab="${tab}"]`).focus({ preventScroll: true }); };
    let lw = B.clientWidth; new ResizeObserver(() => { const w = B.clientWidth; if (w && w !== lw) { lw = w; if (tab === "ops") barre(); } }).observe(B); disegna();
  }
  const j = f => fetch(`popeye/${f}.json?v=${R._popeye_dati.v}`).then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  const parti = () => { B.innerHTML = `<p class="k-note" role="status">Caricamento…</p>`; Promise.all([j("operazioni"), j("test"), R._popeye_dati.carta ? j("carta") : null]).then(([p, t, c]) => { P = p; T = t; C = c; monta(); }).catch(x => { console.warn(x); B.innerHTML = `<p class="k-note">I dati non sono arrivati: connessione lenta o assente.</p><button type="button" class="k-more">Riprova</button>`; el("button").onclick = parti; }); };
  parti();
})();
