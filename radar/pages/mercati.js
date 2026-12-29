// Scheda «Mercati» dello Scanner (29/12/2026): prezzi e misure di adesso per crypto, azioni, indici e oro. Dati: mercati/ora.json e mercati/grafici.json (radar/mercati.py).
// Qui solo i pezzi (window.MK): tabella, sintesi, parti della scheda di un mercato, voto delle misure. Elenco, filtri e schede stanno in renderScanner.
// Descrive il mercato e misura da solo quanto le descrizioni servono; nessun segnale. Un dato che manca si dichiara. Studio: research/mercati/.
window.MK = (function () {
  "use strict";
  const e = escS, OGGI = 864e5;
  let D, GR;
  const cifre = x => { x = Math.abs(x); return x >= 1e3 ? 0 : x >= 100 ? 1 : x >= 1 ? 2 : Math.min(8, 3 - Math.floor(Math.log10(x || 1))); }, pz = x => x == null ? "–" : "$" + nfIT(x, cifre(x));
  const pc = (x, d = 1) => x == null ? "–" : (x > 0 ? "+" : x < 0 ? "−" : "") + nfIT(Math.abs(x * 100), d) + "%", cl = x => x > 0 ? "pos" : x < 0 ? "neg" : "", su100 = p => nfIT(p * 100, 0);
  const roma = (t, o) => new Date(t).toLocaleString("it-IT", { timeZone: "Europe/Rome", ...(o || { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" }) });
  const MIS = { tendenza: "Tendenza di fondo", fase: "Fase", range: "Posizione nel range", ritracciamento: "Ritracciamento", forza: "Forza contro BTC" };
  const CL = { tendenza: { su: "Al rialzo", giu: "Al ribasso", incerta: "Incerta" }, fase: { su: "Spinta al rialzo", giu: "Spinta al ribasso", passaggio: "Di passaggio", laterale: "Laterale" },
    range: { sopra: "Uscito sopra", alto: "Vicino al bordo alto", centro: "A metà range", basso: "Vicino al bordo basso", sotto: "Uscito sotto", nessuno: "Nessun range" },
    ritracciamento: { su_lieve: "Rialzo, ripreso poco", su_medio: "Rialzo, ripreso a metà", su_profondo: "Rialzo, ripreso molto", giu_lieve: "Ribasso, ripreso poco", giu_medio: "Ribasso, ripreso a metà", giu_profondo: "Ribasso, ripreso molto", nessuno: "Nessun movimento ampio" }, forza: { forte: "Più forte", media: "Nella media", debole: "Più debole" } };
  const dentro = m => ["alto", "centro", "basso"].includes(m.range.v), FIL = { su: ["Al rialzo", m => m.tendenza.v === "su"], giu: ["Al ribasso", m => m.tendenza.v === "giu"], range: ["In range", dentro], bordo: ["Al bordo", m => m.range.v === "alto" || m.range.v === "basso"], azioni: ["Azioni e oro", m => m.azione] };
  const min = t => t[0].toLowerCase() + t.slice(1);
  const nome = m => m.nome || m.a, trova = a => D.mercati.find(m => m.a === a), T = { su: ["Rialzo", "pos"], giu: ["Ribasso", "neg"], incerta: ["Incerta", ""] };
  // a 30 giorni su BTC c'è già il cono della pagina Oggi: stesso numero, non un secondo calcolo
  const fas = (m, o) => m.a === "BTC" && o === 30 && R.cone && R.cone.i80 ? R.cone.i80 : m.fascia[o], fra = f => f ? `${pz(f[0])} – ${pz(f[1])}` : null;
  const manca = t => `<span class="mkN">${t || "Dato assente"}</span>`, dl = L => `<dl class="mkD">${L.map(([a, b]) => `<dt>${a}</dt><dd>${b}</dd>`).join("")}</dl>`;
  const utili = o => Object.keys(MIS).filter(k => D.voti[k + "|" + o].aiuta), stacco = (k, o) => { const p = Object.values(D.classi[k + "|" + o]).filter(x => x[1] >= 300).map(x => x[0]); return p.length ? Math.max(...p) - Math.min(...p) : 0; };
  const verdetto = () => { const u = utili(7), g = utili(1); return (u.length ? `A 7 giorni aiuta: ${u.map(k => min(MIS[k])).join(", ")}.` : "Nessuna misura indica in modo affidabile dove andrà un prezzo fra 7 giorni.") + (g.length ? ` A un giorno aiuta di poco: ${g.map(k => `${min(MIS[k])} (${nfIT(stacco(k, 1) * 100, 1)} casi su 100 fra il gruppo migliore e il peggiore)`).join(", ")}.` : " Nemmeno a un giorno."); };

  const j = f => fetch(`mercati/${f}.json?v=${R._mercati_dati.v}`).then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); });
  const carica = () => j("ora").then(d => { D = d; });
  const X = (h, c) => `<div class="mkX${c ? " " + c : ""}">${h}</div>`, W = (h, t) => `<div class="mkW" tabindex="0" role="region" aria-label="${t}">${h}</div>`;

  // colonne dell'elenco; un elemento ha t (sigla), n (nome), m (misure di adesso)
  const COL = [["nome", "Mercato", x => x.m.nome || x.t], ["px", "Prezzo", x => x.m.px], ["g1", "24 ore", x => x.m.g1], ["tendenza", "Tendenza", x => ({ su: 2, incerta: 1, giu: 0 })[x.m.tendenza.v]],
    ["g7", "7 giorni", x => x.m.g7], ["range", "Range", x => x.m.range.pos], ["fascia", "Fra 7 giorni", x => x.m.fascia[7] ? x.m.fascia[7][1] / x.m.fascia[7][0] : null], ["scambi", "Scambi 24 ore", x => x.m.scambi]];
  const ordina = (L, [k, s]) => { const v = COL.find(c => c[0] === k)[2]; return L.slice().sort((a, b) => { const x = v(a), y = v(b); return x == null ? (y == null ? 0 : 1) : y == null ? -1 : (typeof x === "string" ? x.localeCompare(y) : x - y) * s; }); };
  const rg = m => dentro(m) ? `<span class="mkR" role="img" aria-label="${CL.range[m.range.v]}"><i style="left:${(m.range.pos * 100).toFixed(0)}%"></i></span>` : m.range.v === "nessuno" ? manca("–") : CL.range[m.range.v];
  const riga = x => { const m = x.m, t = T[m.tendenza.v], n = m.nome || x.t, s = m.nome ? x.t : x.n !== x.t ? x.n : "";
    return `<tr data-t="${e(x.t)}"><th scope="row"><button type="button" aria-haspopup="dialog" aria-label="Apri ${e(n)}">${e(n)}${s ? `<small>${e(s)}</small>` : ""}</button></th>` +
      `<td>${pz(m.px)}</td><td class="${cl(m.g1)}">${pc(m.g1)}</td><td class="${t ? t[1] : ""}">${t ? t[0] : manca("Storia corta")}</td><td class="${cl(m.g7)}">${pc(m.g7)}</td><td>${rg(m)}</td><td>${fra(m.fascia[7]) || manca(m.azione ? "Non verificata" : "Storia corta")}</td><td>$${nfIT(m.scambi / 1e6, 1)} mln</td></tr>`; };
  const tabella = (L, ord) => W(`<table id="mkT"><thead><tr>${COL.map(([k, t]) => `<th scope="col"${ord[0] === k ? ` aria-sort="${ord[1] > 0 ? "ascending" : "descending"}"` : ""}><button type="button" data-ord="${k}">${t}${ord[0] === k ? (ord[1] > 0 ? " ↑" : " ↓") : ""}</button></th>`).join("")}</tr></thead><tbody>${L.map(riga).join("")}</tbody></table>`, "Elenco dei mercati");
  const vecchi = () => Date.now() - D.aggiornato > 3 * 36e5, quando = () => `${vecchi() ? "<b>Dati fermi:</b> ultimo aggiornamento" : "Prezzi delle"} ${vecchi() ? roma(D.aggiornato) : roma(D.aggiornato, { hour: "2-digit", minute: "2-digit" }) + " del " + roma(D.aggiornato, { day: "2-digit", month: "2-digit" })}, da Binance, ogni ora.`;
  const testa = () => { const u = utili(7), f = `la fascia «Fra 7 giorni», che nell'ultimo anno ha contenuto il prezzo ${su100(D.coperture[7][0])} volte su 100`; return u.length ? `<b>A 7 giorni aiuta: ${u.map(k => min(MIS[k])).join(", ")}.</b> Più affidabile ${f}.` : `<b>Nessuna misura dice dove andrà un prezzo fra 7 giorni.</b> Più affidabile ${f}.`; };
  const piede = nd => `«Fra 7 giorni» è la fascia in cui il prezzo dovrebbe trovarsi 8 volte su 10. ${nd ? `Altre ${nfIT(nd)} monete non hanno un prezzo orario: sono solo in Segnali. ` : ""}Azioni, indici e oro sono token quotati su Binance: seguono il titolo, ma non sono il titolo.${D.errori.length ? ` <b>Non letti in questo giro: ${D.errori.map(e).join(", ")}.</b>` : ""}`;

  const perche = m => { const t = m.tendenza; if (!t.v) return "Servono 41 settimane di storia: non ci sono ancora."; const [a, b] = [t.ema21, t.sma40].map(pz); return t.v === "su" ? `Il prezzo è sopra le due medie settimanali (${a} e ${b}).` : t.v === "giu" ? `Il prezzo è sotto le due medie settimanali (${a} e ${b}).` : `Il prezzo è fra le due medie settimanali (${a} e ${b}).`; };
  const casi = m => `<div class="mkW" tabindex="0" role="region" aria-label="Casi simili"><table><thead><tr><th scope="col">Adesso</th><th scope="col">Dopo 1 giorno</th><th scope="col">Dopo 7 giorni</th></tr></thead><tbody>${Object.keys(MIS).filter(k => m[k].v).map(k => `<tr><th scope="row">${CL[k][m[k].v]}<br><small class="mkN">${MIS[k]}</small></th>${[1, 7].map(o => `<td>${su100(D.classi[k + "|" + o][m[k].v][0])} su 100</td>`).join("")}</tr>`).join("")}<tr><th scope="row">Media di tutti i casi</th>${[1, 7].map(o => `<td>${su100(D.media[o])} su 100</td>`).join("")}</tr></tbody></table></div>`;
  const livelli = m => [["Bordo alto del range", m.range.alto], ["Bordo basso del range", m.range.basso], ["Media settimanale a 21", m.tendenza.ema21], ["Media settimanale a 40", m.tendenza.sma40], ["Massimo di 30 giorni", m.max30], ["Minimo di 30 giorni", m.min30]].filter(x => x[1]).sort((a, b) => b[1] - a[1]).map(([t, p]) => [t, `${pz(p)} (${pc(p / m.px - 1)})`]);

  // scheda di un mercato, in due pezzi: sopra il prezzo e il grafico, sotto fascia, livelli e casi simili; in mezzo renderScanner mette W3.2
  const sopra = m => { const r = m.range, t = T[m.tendenza.v]; return X(`<div class="mkK">${kStat("Prezzo", pz(m.px), roma(D.aggiornato))}${kStat("24 ore", pc(m.g1), m.g1 == null ? "dato assente" : "7 giorni " + pc(m.g7), cl(m.g1))}${kStat("Tendenza", t ? t[0] : "–", t ? "adesso" : "storia corta", t ? t[1] : "")}${kStat("30 giorni", pc(m.g30), m.g30 == null ? "dato assente" : "variazione", cl(m.g30))}</div>
      <div class="mkG" id="mkG"></div><div class="mkLg">${r.alto ? `<span><i class="rg"></i>Range</span>` : ""}${m.fascia[7] ? `<span><i class="fa"></i>Fascia dei prossimi 7 giorni</span>` : ""}</div>
      <p>${perche(m)}${r.alto ? ` ${CL.range[r.v]}: il range va da ${pz(r.basso)} a ${pz(r.alto)}, su ${nfIT(r.ore / 24, 0)} giorni.` : " Nessun range riconoscibile negli ultimi 14 giorni."}</p>`); };
  const sotto = m => X(kSec("Dove può trovarsi", m.azione ? `<p class="k-note">Sulle azioni la fascia non è stata verificata, quindi non si mostra.</p>` : dl([7, 30].map(o => [`Fra ${o} giorni, 8 volte su 10`, fra(fas(m, o)) || manca("Storia corta")]))) + kSec("Livelli vicini", dl(livelli(m))) + extra(m) +
    kSec("Casi simili: quante volte è poi salita", m.azione ? `<p class="k-note">Le frequenze sono misurate solo sulle crypto.</p>` : casi(m) + `<p class="k-note">${verdetto()} Numeri vicini alla media vogliono dire che la misura non anticipa la direzione. Frequenze misurate sulle 45 crypto più scambiate.</p>`));
  const disegna = m => { if (GR) grafico(m); else j("grafici").then(g => { GR = g; grafico(m); }).catch(() => { const g = $("mkG"); if (g) g.innerHTML = `<p class="k-note">Il grafico non è arrivato.</p>`; }); };

  function grafico(m) {
    const g = $("mkG"), P = GR && GR[m.a]; if (!g || !P || P.length < 2) return; const w = g.clientWidth || 340, h = 200, md = 62, mb = 22, f = m.fascia[7], n = P.length, pas = 144e5, t0 = D.aggiornato - (n - 1) * pas, t1 = D.aggiornato + (f ? 7 * OGGI : 0), r = m.range;
    const Y = [...P, ...(f || []), ...(r.alto ? [r.alto, r.basso] : [])], a = Math.min(...Y), b = Math.max(...Y), x = t => (t - t0) / (t1 - t0) * (w - md), y = p => 8 + (b - p) / (b - a || 1) * (h - 8 - mb), pt = i => [x(t0 + i * pas), y(P[i])];
    let o = [a, (a + b) / 2, b].map(p => `<line class="gr" x1="0" x2="${w - md}" y1="${y(p)}" y2="${y(p)}"/><text x="${w - md + 8}" y="${y(p) + 4}">${nfIT(p, cifre(p))}</text>`).join("");
    if (r.alto) { const X = Math.max(0, x(r.dal)); o += `<rect class="rg" x="${X}" y="${y(r.alto)}" width="${x(D.aggiornato) - X}" height="${y(r.basso) - y(r.alto)}"/>`; }
    if (f) { const s = [...Array(15).keys()].map(i => i / 14), q = (z, k) => `${x(D.aggiornato + k * 7 * OGGI).toFixed(1)} ${y(m.px * Math.exp(Math.log(z / m.px) * Math.sqrt(k))).toFixed(1)}`; o += `<path class="fa" d="M${s.map(k => q(f[1], k)).join("L")}L${s.reverse().map(k => q(f[0], k)).join("L")}Z"/>`; }
    o += `<path class="ln" d="M${P.map((_, i) => pt(i).map(v => v.toFixed(1)).join(" ")).join("L")}"/><text x="0" y="${h - 5}">${roma(t0, { day: "2-digit", month: "2-digit" })}</text><text x="${x(D.aggiornato)}" y="${h - 5}" text-anchor="${f ? "middle" : "end"}">oggi</text><g class="mv"><line class="cr" y1="8" y2="${h - mb}"/><circle class="pt" r="5"/></g>`;
    g.innerHTML = `<svg viewBox="0 0 ${w} ${h}" height="${h}" role="img" aria-label="Prezzo di ${e(nome(m))} negli ultimi ${nfIT((n - 1) / 6, 0)} giorni">${o}</svg><div class="mkQ" hidden></div>`;
    const M = g.querySelector(".mv"), q = g.querySelector(".mkQ"); M.style.display = "none";
    g.onpointermove = g.onpointerdown = ev => { const i = Math.max(0, Math.min(n - 1, Math.round(((ev.clientX - g.getBoundingClientRect().left) / (w - md) * (t1 - t0)) / pas))), [X, Yy] = pt(i); M.style.display = ""; M.firstChild.setAttribute("x1", X); M.firstChild.setAttribute("x2", X); M.lastChild.setAttribute("cx", X); M.lastChild.setAttribute("cy", Yy); q.hidden = false; q.innerHTML = `<b>${pz(P[i])}</b>${roma(t0 + i * pas)}`; q.style.left = Math.max(0, Math.min(w - q.offsetWidth, X - q.offsetWidth / 2)) + "px"; };
    g.onpointerleave = () => { M.style.display = "none"; q.hidden = true; };
  }

  // BTC ed ETH hanno in più funding e, per BTC, contratti aperti e livelli di Infraday
  const extra = m => { if (m.a !== "BTC" && m.a !== "ETH") return ""; const I = R.infraday || {}, oi = R.derivati && R.derivati.oi_usd, liv = L => L && L[0] ? pz(L[0].livello) : manca(), f = R.funding_ctx && R.funding_ctx[m.a] && R.funding_ctx[m.a].funding, x = f ? f.fund7_ora : null;
    return kSec(m.a === "BTC" ? "Derivati e Infraday" : "Derivati", dl([["Funding medio di 7 giorni", x == null ? manca() : `${pc(x, 3)} al giorno`], ...(m.a === "BTC" ? [["Contratti aperti", oi ? `$${nfIT(oi / 1e9, 1)} mld` : manca()], ["Livello Infraday sopra", liv(I.su)], ["Livello Infraday sotto", liv(I.giu)]] : [])])); };
  // sintesi: una frase e quattro riquadri; BTC ed ETH aprono la loro scheda
  function sintesi() { const C = D.mercati.filter(m => !m.azione), n = f => C.filter(f).length, su = n(FIL.su[1]), giu = n(FIL.giu[1]), k = n(m => m.tendenza.v);
    const f = giu > su * 1.5 ? `Prevale il ribasso: <b>${giu}</b> crypto su ${k}, contro <b>${su}</b> al rialzo.` : su > giu * 1.5 ? `Prevale il rialzo: <b>${su}</b> crypto su ${k}, contro <b>${giu}</b> al ribasso.` : `Mercato diviso: <b>${su}</b> crypto al rialzo e <b>${giu}</b> al ribasso, su ${k}.`;
    const a = (t, nm) => { const m = trova(t); return m ? `<button type="button" class="mkB" data-t="${t}" data-scheda aria-haspopup="dialog">${kStat(nm, pz(m.px), `<span class="${cl(m.g1)}">${pc(m.g1)}</span> in 24 ore`)}</button>` : kStat(nm, "–", "prezzo non arrivato"); };
    return X(`<p class="k-ans">${f}</p><div class="mkK">${a("BTC", "Bitcoin")}${a("ETH", "Ethereum")}${kStat("Salite in 24 ore", `${n(m => m.g1 > 0)} su ${n(m => m.g1 != null)}`, "crypto")}${kStat("Vicine a un bordo", `${n(FIL.bordo[1])} su ${n(dentro)}`, "crypto in un range")}</div>`); }
  const contro = x => !!(x.m && (x.lato === "long" && x.m.tendenza.v === "giu" || x.lato === "short" && x.m.tendenza.v === "su"));

  function voti() {
    const V = (k, o) => { const v = D.voti[k + "|" + o]; return v.guadagno == null ? manca(`${v.giorni} giorni su 180`) : v.aiuta ? `<b class="pos">Aiuta</b>` : "Non aiuta"; };
    return X(`<h3>Quali misure servono davvero</h3><div class="mkW" tabindex="0" role="region" aria-label="Voto delle misure"><table id="mkV"><thead><tr><th scope="col">Misura</th><th scope="col">A 1 giorno</th><th scope="col">A 7 giorni</th></tr></thead><tbody>${Object.keys(MIS).map(k => `<tr><th scope="row">${MIS[k]}</th><td>${V(k, 1)}</td><td>${V(k, 7)}</td></tr>`).join("")}</tbody></table></div>
      <p class="k-note">${verdetto()} «Aiuta» vuol dire che negli ultimi 12 mesi, conoscendo la misura, la previsione ha sbagliato meno che usando la media, con almeno il 99% di sicurezza.</p>
      <h3>La fascia probabile</h3><div class="mkK">${[7, 30].map(o => kStat(`A ${o} giorni`, `${su100(D.coperture[o][0])} su 100`, "obiettivo 80")).join("")}</div><p class="k-note">Quante volte il prezzo è finito dentro la fascia nell'ultimo anno, su tutte le crypto dell'elenco.</p>
      <details class="k-det"><summary>Che cosa succede dopo, misura per misura</summary><div class="k-detB mkX">${Object.keys(MIS).map(k => `<div class="mkW" tabindex="0" role="region" aria-label="${MIS[k]}"><table><thead><tr><th scope="col">${MIS[k]}</th><th scope="col">Sale dopo 1 giorno</th><th scope="col">Sale dopo 7 giorni</th><th scope="col">Casi</th></tr></thead><tbody>${Object.entries(D.classi[k + "|1"]).map(([c, [p, n]]) => `<tr><th scope="row">${CL[k][c]}</th><td>${nfIT(p * 100, 1)}%</td><td>${nfIT(D.classi[k + "|7"][c][0] * 100, 1)}%</td><td>${nfIT(n)}</td></tr>`).join("")}<tr><th scope="row">Media</th><td>${nfIT(D.media[1] * 100, 1)}%</td><td>${nfIT(D.media[7] * 100, 1)}%</td><td></td></tr></tbody></table></div>`).join("")}</div></details>
      <details class="k-det"><summary>Come impara</summary><div class="k-detB mkX"><p>Ogni notte il radar registra le misure delle 45 crypto più scambiate, controlla com'è andata un giorno e sette giorni dopo e aggiorna le percentuali. I casi recenti pesano di più: dopo un anno un caso conta la metà.</p>
      <p>È partito da uno studio su 343 crypto, dal 2022 al 29/12/2026. Dal vivo ha imparato ${D.dal_vivo === 1 ? "da 1 giorno" : `da ${D.dal_vivo} giorni`}.${D.persi ? ` Giorni persi per dati mancanti: ${D.persi}.` : ""} Una misura che smette di funzionare perde il voto da sola, e una che comincia a funzionare lo guadagna.</p></div></details>`);
  }

  return { carica, trova: a => D && D.mercati.find(m => m.a === a), tutti: () => D.mercati, FIL, tabella, ordina, quando, testa, piede, sopra, sotto, disegna, sintesi, contro, voti };
})();
