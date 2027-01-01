// Grafico · altre famiglie di livelli (report.livelli_famiglie di radar/livelli_famiglie.py, studio research/dwell_time, lezione 140).
// File a parte (radar/dashboard.py: site/grafico_famiglie.js, R._gxf), scaricato solo aprendo il Grafico: non pesa su index.html.
// MAPPA INFORMATIVA, non segnali: 0/6 famiglie hanno passato i criteri. Tutte spente per default, scelta ricordata sul dispositivo.
// L1 (struttura) = Resistenze e Supporti di report.livelli, già disegnati: nessun pulsante né doppioni, solo la sua affidabilità.
// Famiglia con nota o senza livelli: pulsante disabilitato con la nota. Formato non valido o altro asset: messaggio, nessun pulsante.
// Numeri solo dalla frase del server (o tenute/caso/test): mai le rotture che proseguono (movimento già avvenuto, non previsione).
// Aggancio al Grafico del template: window.GXF = { draw, leg, hov, over, mk } chiamati da renderChart; window.gxRe() e window.gxMk() ridisegnano.
// DWELL LEVELS (14/12/2026, report.dwell_levels di radar/dwell_levels.py): livelli dove il prezzo è rimasto più a lungo negli ultimi
// 10 giorni (picchi di tempo e volume al prezzo, candele 15m). Interruttore on/off NELLA RIGA DEI FILTRI del grafico (#gxSw, come gli
// altri livelli, aria-pressed; richiesta del 14/12/2026), spento all'avvio, scelta in localStorage radarDwell (try/catch); dal 30/12/2026
// solo i livelli che contano (dwImp), tutti con «Mostra tutti»; linee orizzontali continue con "DW" + prezzo come etichetta (posto garantito come S/R: grafico.html, place()).
// ZONE STORICHE (16/12/2026, report.dwell_levels.zone, radar/dwell_levels.zone_storiche: «all'attivazione del selettore, apparire tutti
// i livelli dwell»): fasce dell'1% dove il prezzo è rimasto in lista almeno 20 giorni dal 2020. Linee intere tenui (sottili, senza tratteggio: allineato faceva righe verticali) su tutta
// l'area delle candele, 3 classi per giorni (20–39, 40–79, ≥ 80), solo nell'intervallo visibile, senza etichetta: il mirino le descrive.
// Mappa, non segnale: la nota della lezione 140 sta sotto il grafico quando sono accesi e nel pannello della legenda.
// COPYTRADING (21/12/2026, rinominato e limitato al Wallet 3 il 22/12): interruttore «CopyTrading» nella riga dei filtri, spento all'avvio; acceso, marcatori blu sulle candele
// dove il wallet scelto (predefinito Wallet 3) ha mosso la sua posizione BTC: ▲/▼ entrata long/short, ■ aggiunta, ● riduzione o uscita.
// Dati: eventi delle operazioni BTC in seguiti/<indirizzo>.json (giro orario di radar/seguiti.py), scaricati solo all'accensione. Mirino
// su una candela con movimenti: riquadro con i dettagli. Scelta (acceso, wallet) in localStorage radarGxWallet (try/catch). Contesto, non segnale.
// Il template li riceve da GXF.mk({ tf, bars }) dentro markers() e li ridisegna con window.gxMk().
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
.gxDwN .gxDwA{display:block;min-height:44px;margin:2px 0 -6px;padding:0;border:0;background:none;color:var(--tint);font:600 .8125rem var(--font);cursor:pointer}.gxDwN .gxDwA:focus-visible{outline:2px solid var(--tint);outline-offset:2px;border-radius:6px}
.gxDwT{width:100%;border-collapse:collapse;margin:6px 0 8px;font-variant-numeric:tabular-nums;color:var(--label)}.gxDwT th{font-weight:500;color:var(--label2);text-align:right;padding:3px 0 3px 6px}.gxDwT td{white-space:nowrap;text-align:right;padding:5px 0 5px 6px;border-top:1px solid var(--line)}
.gxDwT th:first-child,.gxDwT td:first-child{text-align:left;padding-left:0}.gxDwT tr.px td{background:var(--card);color:var(--label2)}.gxDwT tr.px td[colspan]{text-align:left;white-space:normal}
.gxSw button i.dw,.gxLeg i.dw{flex:none;width:14px;height:2px;border-radius:1px;background:var(--c)}
.gxSw button.gxDwB small{font:600 .68rem var(--font);color:var(--label2)}
.gxSw button.gxDwB:disabled{cursor:default;opacity:.55}
.gxDwH{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;z-index:2;overflow:hidden}.gxDwH line{stroke:var(--fdw);stroke-width:1.5;stroke-opacity:.5;stroke-linecap:round}
.gxDwH line.z{stroke-linecap:butt;stroke-width:1;stroke-opacity:.1}.gxDwH line.z2{stroke-opacity:.2}.gxDwH line.z3{stroke-width:2;stroke-opacity:.3}
:root[data-theme="dark"] .gxDwH line.z{stroke-opacity:.14}:root[data-theme="dark"] .gxDwH line.z2{stroke-opacity:.26}:root[data-theme="dark"] .gxDwH line.z3{stroke-opacity:.38}
.gxLeg i.dwz{flex:none;width:14px;height:2px;border-radius:1px;background:var(--c);opacity:.3}
.gxSw button.gxWsB i.ws,.gxLeg i.ws{flex:none;width:9px;height:9px;border-radius:2px;background:var(--tint)}
.gxWsN{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:8px 0 0;padding:6px 10px;border-radius:10px;background:var(--raise);font-size:.8125rem;line-height:1.4;color:var(--label2);min-width:0}
.gxWsN label{display:inline-flex;align-items:center;gap:6px;color:var(--label);font-weight:600}.gxWsN select{min-height:44px;max-width:100%;padding:0 8px;border:1px solid var(--line2);border-radius:10px;background:var(--card);color:var(--label);font:600 .8125rem var(--font)}
.gxWsN span{flex:1 1 220px;min-width:0;overflow-wrap:anywhere}
.gxHov{position:absolute;right:64px;z-index:4;transform:translateY(-50%);max-width:calc(100% - 80px);padding:2px 7px;border-radius:6px;font-size:.68rem;font-weight:600;line-height:16px;white-space:normal;overflow-wrap:anywhere;pointer-events:none;color:var(--label);background:var(--card);border:1px solid var(--c);box-shadow:var(--lift);font-variant-numeric:tabular-nums}`;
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
    // vivi (radar/dwell_vivi.py, 25/12/2026): tutti i livelli di adesso, compresi memoria di 60 giorni e livelli dell'utente; null se mancano
    const V = D.vivi && typeof D.vivi === "object" && Array.isArray(D.vivi.livelli) ? D.vivi : null, pv = {};
    const vl = V ? V.livelli.filter(o => o && num(o.prezzo) && o.prezzo > 0 && /^(tuo|nuovo|attivo|memoria)$/.test(o.tipo) && !pv[o.prezzo] && (pv[o.prezzo] = 1))
      .map(o => ({ prezzo: o.prezzo, tipo: o.tipo, tocco: num(o.tocco) ? o.tocco : null, lato: o.lato === "sotto" || o.lato === "sopra" ? o.lato : null })).sort((x, y) => y.prezzo - x.prezzo) : [];
    const vivi = vl.length ? { calcolato: num(V.calcolato) ? V.calcolato : null, livelli: vl } : null;
    return { vivi, calcolato: D.calcolato_al ? String(D.calcolato_al) : "", fonte: D.fonte ? String(D.fonte) : "", nota: NOTA_DW,
      notaDati: D.nota_dati ? String(D.nota_dati) : !livelli.length ? "Nessun livello in questo aggiornamento." : null, livelli, storico, zone };
  };
  // ultimo tocco in parole; ms = inizio della candela, ora = adesso
  const etaDw = (ms, ora) => { if (ms == null) return "oltre 60 giorni"; const h = Math.max(0, (ora - ms) / 36e5); return h < 1 ? "adesso" : h < 1.5 ? "un'ora fa" : h < 47.5 ? `${Math.round(h)} ore fa` : `${Math.round(h / 24)} giorni fa`; };
  // regola dell'utente al tocco: short se il prezzo arriva da sotto, long se arriva da sopra. Entro l'1% conta il lato di arrivo (come l'avviso), oltre la posizione
  const versoDw = (o, p) => (Math.abs(o.prezzo / p - 1) < .01 && o.lato ? o.lato === "sotto" : o.prezzo >= p) ? "short" : "long";
  // i livelli che contano (richiesta del 30/12/2026, «troppe linee orizzontali»): quelli tracciati dall'utente e, degli ultimi 10 giorni, il primo sopra
  // e il primo sotto il prezzo se non doppiano un livello dell'utente (0,3%); senza livelli dell'utente, i due più vicini per lato
  const dwImp = (L, p) => { const T = L.filter(o => o.tipo === "tuo"), n = T.length ? 1 : 2, V = L.filter(o => (o.tipo === "attivo" || o.tipo === "nuovo") && !T.some(t => Math.abs(t.prezzo / o.prezzo - 1) < .003));
    if (!(p > 0)) return T; const S = V.filter(o => o.prezzo >= p).sort((a, b) => a.prezzo - b.prezzo).slice(0, n), G = V.filter(o => o.prezzo < p).sort((a, b) => b.prezzo - a.prezzo).slice(0, n);
    return T.concat(S, G).sort((a, b) => b.prezzo - a.prezzo); };
  // </parseDw>
  // <wsEv> documento di un wallet seguito (radar/seguiti.py) → movimenti su `coin` [{ t (s), k: "a" apre | "+" aggiunge | "-" riduce | "c" chiude,
  // lato, q, px }] in ordine di tempo; eventi malformati scartati. wsMk: un marcatore per candela e tipo (entrata, aggiunta, riduzione o uscita)
  // per candele che iniziano a T (secondi, crescenti) e durano `dur` secondi; movimenti fuori dalle candele scartati
  const wsEv = (doc, coin = "BTC") => { const O = doc && doc.operazioni ? [].concat(doc.operazioni.chiuse || [], doc.operazioni.aperte || []) : [];
    return O.filter(o => o && o.moneta === coin && (o.lato === "long" || o.lato === "short") && Array.isArray(o.eventi)).flatMap(o => o.eventi
      .filter(e => Array.isArray(e) && e.length >= 4 && isFinite(e[0]) && /^[ac+-]$/.test(e[1]) && +e[2] > 0 && +e[3] > 0)
      .map(e => ({ t: +e[0], k: e[1], lato: o.lato, q: +e[2], px: +e[3] }))).sort((a, b) => a.t - b.t); };
  const wsMk = (ev, T, dur) => { const out = [], by = new Map(), n = T.length;
    const at = t => { let lo = 0, hi = n - 1, r = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (T[m] <= t) { r = m; lo = m + 1; } else hi = m - 1; } return r; };
    ev.forEach(e => { const i = at(e.t); if (i < 0 || e.t >= (i + 1 < n ? T[i + 1] : T[i] + dur)) return;
      const g = e.k === "a" ? "in" : e.k === "+" ? "add" : "out", key = T[i] + "|" + g + "|" + e.lato;
      if (!by.has(key)) { const m = { time: T[i], g, lato: e.lato, ev: [] }; by.set(key, m); out.push(m); } by.get(key).ev.push(e); });
    return out.sort((a, b) => a.time - b.time); };
  // </wsEv>
  // DWELL FORMULA (01/01/2027, report.mappa_dwell di radar/mappa_dwell.py, la stessa mappa della scheda «Livelli Dwell» di Infraday): [{ prezzo, forza 1-3, giorni, ultima }], null se manca
  const parseMd = D => { const L = D && Array.isArray(D.livelli) ? D.livelli.filter(o => o && o.p > 0 && [1, 2, 3].includes(o.f)).map(o => ({ prezzo: +o.p, forza: o.f, giorni: +o.giorni || 0, ultima: o.a > 0 ? +o.a : null })) : []; return L.length ? L : null; };
  // da disegnare: entro il 12% dal prezzo e non dove c'è già una linea Dwell (entro lo 0,3%): lì resta quella, niente linee doppie
  const mdVedi = (L, D, p) => L.filter(o => p > 0 && Math.abs(o.prezzo / p - 1) <= .12 && !D.some(t => Math.abs(t.prezzo / o.prezzo - 1) <= .003));
  // quelli che contano: i forti, più il primo sopra e il primo sotto il prezzo di qualunque forza («troppe linee orizzontali», 30/12/2026); gli altri con «Mostra tutti»
  const mdImp = (V, p) => { const su = V.filter(o => o.prezzo >= p).sort((a, b) => a.prezzo - b.prezzo)[0], giu = V.filter(o => o.prezzo < p).sort((a, b) => b.prezzo - a.prezzo)[0]; return V.filter(o => o.forza === 3 || o === su || o === giu); };
  if (typeof document === "undefined") { module.exports = { parseMd, mdVedi, mdImp, parse, NOTA, parseDw, etaDw, versoDw, dwImp, NOTA_DW, wsEv, wsMk }; return; }
  const $ = id => document.getElementById(id);
  const st0 = document.createElement("style"); st0.textContent = CSS; document.head.appendChild(st0);
  const FAM = parse(typeof R === "object" && R ? R.livelli_famiglie : null), KEY = "radarGraficoFam";
  let st = {}; try { const j = JSON.parse(localStorage.getItem(KEY) || "null"); if (j && typeof j === "object") st = j; } catch (_) {}
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch (_) {} };
  const on = () => FAM ? FAM.fam.filter(f => f.usabile && st[f.id] === true) : [];
  const DW = parseDw(typeof R === "object" && R ? R.dwell_levels : null), KDW = "radarDwell";
  // radarDwell: "1" = acceso, solo i livelli che contano; "2" = acceso con tutti (memoria, giorni passati, zone storiche); "0" = spento
  let dwOn = false, dwAll = false; try { const v = localStorage.getItem(KDW); dwOn = v === "1" || v === "2"; dwAll = v === "2"; } catch (_) {}
  const dwViv = () => dwAll ? DW.vivi.livelli : dwImp(DW.vivi.livelli, window.LVX ? LVX.px() : 0), dwSalva = () => { try { localStorage.setItem(KDW, !dwOn ? "0" : dwAll ? "2" : "1"); } catch (_) {} };
  const dwUsa = () => !!(DW && (DW.vivi || DW.livelli.length));
  const TIPO = { tuo: "tuo", nuovo: "nuovo", attivo: "attivo", memoria: "memoria" };
  // dwImp (o tutti): linea piena = attivo negli ultimi 10 giorni, tratteggiata = in memoria, spessa = tracciato dall'utente;
  // etichetta solo entro il 12% dal prezzo (gli altri: linea e riquadro del mirino)
  const dwRows = () => { if (!dwOn || !dwUsa()) return []; const p = window.LVX ? LVX.px() : 0;
    if (DW.vivi) return dwViv().map(o => { const dist = p ? o.prezzo / p - 1 : 0; return { tipo: "dwell", fid: "DW", fnome: "Dwell", col: "--fdw", prezzo: o.prezzo, sty: o.tipo === "memoria" ? 2 : 0, w: o.tipo === "tuo" ? 2 : 1,
      et: `${TIPO[o.tipo]}, ultimo tocco ${etaDw(o.tocco, Date.now())},`, tag: o.tipo === "tuo" ? "Tuo" : "DW", muto: Math.abs(dist) > .12, dist }; });
    return DW.livelli.map(o => ({ tipo: "dwell", fid: "DW", fnome: "Dwell Levels", col: "--fdw", prezzo: o.prezzo, sty: 0,
      et: [o.fonte, o.ore != null ? nfIT(o.ore, 0) + " h al prezzo" : ""].filter(Boolean).join(", ") || "tempo e volume al prezzo", tag: "DW", dist: p ? o.prezzo / p - 1 : 0 })); };
  // Dwell formula: spessa forte, sottile media, tratteggiata debole. Finché l'utente non sceglie segue i Dwell Levels (acceso con loro)
  const MD = parseMd(typeof R === "object" && R ? R.mappa_dwell : null), KMD = "radarDwellFormula", FZ = ["", "debole", "medio", "forte"]; let mdOn = false, mdAll = false; if (MD) try { const v = localStorage.getItem(KMD); mdOn = v ? v !== "0" : dwOn && dwUsa(); mdAll = v === "2"; } catch (_) {}   // "1" = solo quelli che contano, "2" = tutti, "0" = spento
  const mdMese = t => new Date(t).toLocaleDateString("it-IT", { month: "short", year: "numeric", timeZone: "UTC" });
  const mdL = D => { const p = window.LVX ? LVX.px() : 0, V = mdVedi(MD, D, p); return mdAll ? V : mdImp(V, p); };
  // etichetta come le famiglie (tipo "fam"): passa dopo quelle dell'utente e, se non c'è posto, resta la linea e il prezzo nella nota
  const mdRows = D => { if (!mdOn) return []; const p = LVX.px(); return mdL(D).map(o => ({ tipo: "fam", fid: "MD", fnome: "Dwell formula", col: "--tint", prezzo: o.prezzo, sty: o.forza === 1 ? 2 : 0, w: o.forza === 3 ? 2 : 1,
    et: `${FZ[o.forza]}, ${o.giorni} ${o.giorni === 1 ? "giorno" : "giorni"}${o.ultima ? `, l'ultima volta a ${mdMese(o.ultima)}` : ""},`, tag: "F", dist: o.prezzo / p - 1 })); };
  // livello da disegnare: tag = etichetta breve sul grafico (numeri tondi e nomi lunghi → id della famiglia)
  const rows = () => { const p = window.LVX ? LVX.px() : 0, D = dwRows(); return on().flatMap(f => f.livelli.map(o => ({ tipo: "fam", fid: f.id, fnome: f.nome, col: f.col, prezzo: o.prezzo, et: o.etichetta,
    tag: /^[\d.]+$/.test(o.etichetta) || o.etichetta.length > 14 ? f.id : o.etichetta, dist: p ? o.prezzo / p - 1 : 0 }))).concat(D, mdRows(D)); };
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
    : DW.vivi ? dwAll ? `${DW.vivi.livelli.length} livelli · attivi e in memoria` : "i tuoi e i più vicini al prezzo" : `${DW.livelli.length} ${DW.livelli.length === 1 ? "livello" : "livelli"} · ultimi 10 giorni`;
  const dwNote = document.createElement("p"); dwNote.className = "gxDwN"; dwNote.id = "gxDwN";
  // i 5 livelli più vicini sopra e sotto il prezzo: distanza, regola dell'utente al tocco (short se il livello è sopra, long se è sotto), ultimo tocco
  const dwTab = () => { const p = window.LVX ? LVX.px() : 0; if (!DW || !DW.vivi || !p) return "";
    const L = dwViv(), su = L.filter(o => o.prezzo >= p).slice(-5), giu = L.filter(o => o.prezzo < p).slice(0, 5), ora = Date.now();
    const r = o => `<tr><td><b>${nfIT(o.prezzo)}</b></td><td>${pct((o.prezzo / p - 1) * 100, 1)}</td><td>${versoDw(o, p)}</td><td>${TIPO[o.tipo]}</td><td>${etaDw(o.tocco, ora)}</td></tr>`;
    return `<table class="gxDwT"><thead><tr><th>Livello</th><th>Dista</th><th>Al tocco</th><th>Tipo</th><th>Ultimo tocco</th></tr></thead><tbody>${su.map(r).join("")}<tr class="px"><td><b>${nfIT(p)}</b></td><td colspan="4">${LVX.isLive() ? "prezzo di adesso" : esc((window.REF || {}).lab || "ultima chiusura")}</td></tr>${giu.map(r).join("")}</tbody></table>`; };
  const oraRm = ms => new Date(ms).toLocaleString("it-IT", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Rome" });
  // si ridisegna anche a ogni prezzo nuovo (GXF.draw): distanza e verso al tocco seguono il prezzo di adesso
  const dwBt = () => `<button type="button" class="gxDwA" data-dwall>${dwAll ? "Mostra solo quelli importanti" : DW.vivi ? `Mostra tutti i ${DW.vivi.livelli.length}` : "Mostra anche i giorni passati"}</button>`;
  const dwVivi = () => { const f = dwNote.contains(document.activeElement); dwNote.innerHTML = `<b>Dwell Levels${dwAll ? ", i più vicini" : ""}</b>${dwTab()}<span>${dwAll ? "Linea spessa: tracciato da te. Piena: ultimi 10 giorni. Tratteggiata: in memoria, ultimi 60 giorni." : "Linea spessa: tracciato da te. Sottile: il più vicino sopra e sotto il prezzo negli ultimi 10 giorni."}${DW.vivi.calcolato ? ` ${Date.now() - DW.vivi.calcolato > 108e5 ? "<b>Livelli non aggiornati</b>, calcolati " : "Calcolati "}${esc(oraRm(DW.vivi.calcolato))}.` : ""} Al tocco: la tua regola, short se il prezzo arriva da sotto e long se arriva da sopra. Quando vale la pena entrare lo dice Infraday. Resistenze, supporti e le altre linee si riaccendono dai tasti sopra il grafico.</span>${dwBt()}`; if (f) dwNote.querySelector("[data-dwall]").focus({ preventScroll: true }); };
  const dwDraw = () => {
    dw.setAttribute("aria-pressed", String(dwOn && dwUsa())); dw.disabled = !dwUsa(); dw.title = "Dwell Levels: " + dwSub();
    dw.innerHTML = `<i class="dw" aria-hidden="true"></i>Dwell Levels${dwUsa() ? ` <small>${DW.vivi ? dwViv().length : DW.livelli.length}</small>` : ""}`;
    dwNote.hidden = !(dwOn && dwUsa());
    if (DW && DW.vivi) { dwVivi(); return; }
    dwNote.innerHTML = `<b>Dwell Levels</b> (${esc(dwSub())}): ${esc(NOTA_DW)}${DW && DW.calcolato ? ` Livelli del giorno, calcolati ${esc(DW.calcolato)}${DW.fonte ? " da candele 15m " + esc(DW.fonte) : ""}.` : ""}${DW && DW.notaDati && dwUsa() ? " " + esc(DW.notaDati) : ""}${dwAll && DW && DW.storico.length ? ` Tratti tenui: i livelli dei giorni passati, ciascuno sui giorni in cui era nella lista (${nfIT(DW.storico.length, 0)} dal ${esc(new Date(DW.storico[0][1] * 864e5).toLocaleDateString("it-IT", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" }))}).` : ""}${dwAll && DW && DW.zone.length ? " Linee intere tenui: zone storiche, dove il prezzo è rimasto in lista almeno 20 giorni dal 2020; più marcate = più giorni." : ""}${DW && (DW.storico.length || DW.zone.length) ? dwBt() : ""}`;
  };
  const solo = () => { if (window.gxSolo) gxSolo(dwOn && dwUsa() || mdOn); }; solo();   // con Dwell acceso solo queste linee e il trailing di W3.2; le altre si riaccendono dai loro interruttori
  dwDraw();
  const sw = $("gxSw"); if (sw) sw.insertBefore(dw, sw.firstChild);   // 21/12: in testa alla riga (prima restava fuori vista)
  const wrap = document.querySelector("#gxCard .gxWrap"); if (wrap) wrap.parentNode.insertBefore(dwNote, wrap.nextSibling);
  dw.addEventListener("click", e => { e.stopPropagation(); if (dw.disabled) return; dwOn = !dwOn; dwSalva(); if (MD) try { if (!localStorage.getItem(KMD)) mdOn = dwOn; } catch (_) {} solo();
    dwDraw(); hovEl.hidden = true; if (!dwOn) { hist.innerHTML = ""; zVis = []; } if (window.gxRe) gxRe(); });
  const md = document.createElement("button"), mdNote = document.createElement("p"); md.type = "button"; md.className = "gxDwB"; md.id = "gxMdSw"; md.style.setProperty("--c", "var(--tint)"); md.setAttribute("aria-describedby", "gxMdN"); mdNote.className = "gxDwN"; mdNote.id = "gxMdN";
  const mdSalva = () => { try { localStorage.setItem(KMD, !mdOn ? "0" : mdAll ? "2" : "1"); } catch (_) {} };
  const mdDraw = () => { if (!MD) return; const p = window.LVX ? LVX.px() : 0, D = dwRows(), V = mdL(D), n = mdVedi(MD, D, p).length, f = mdNote.contains(document.activeElement), el = L => L.map(o => `<b>${nfIT(o.prezzo)}</b> ${FZ[o.forza]} (${pct((o.prezzo / p - 1) * 100, 1)})`).join(" · ") || "nessuno";
    md.setAttribute("aria-pressed", String(mdOn)); md.title = "I livelli Dwell trovati dalla formula, gli stessi di Infraday"; md.innerHTML = `<i class="dw" aria-hidden="true"></i>Dwell formula <small>${V.length}</small>`; mdNote.hidden = !mdOn;
    mdNote.innerHTML = `<b>Dwell formula</b><br>Sopra: ${el(V.filter(o => o.prezzo >= p).sort((a, b) => a.prezzo - b.prezzo))}<br>Sotto: ${el(V.filter(o => o.prezzo < p).sort((a, b) => b.prezzo - a.prezzo))}<br>${mdAll ? "Linea spessa forte, sottile media, tratteggiata debole." : "I livelli forti e i due più vicini al prezzo."}${D.length ? " Dove c'è già una linea Dwell resta quella." : ""} È una mappa, non un segnale.${n > V.length || mdAll ? `<button type="button" class="gxDwA" data-mdall>${mdAll ? "Mostra solo quelli importanti" : `Mostra tutti i ${n}`}</button>` : ""}`;
    if (f && mdNote.querySelector("[data-mdall]")) mdNote.querySelector("[data-mdall]").focus({ preventScroll: true }); };
  if (MD) { mdDraw(); if (sw) sw.insertBefore(md, dw.nextSibling); if (wrap) wrap.parentNode.insertBefore(mdNote, dwNote.nextSibling);
    md.addEventListener("click", e => { e.stopPropagation(); mdOn = !mdOn; mdSalva(); solo(); mdDraw(); hovEl.hidden = true; if (window.gxRe) gxRe(); });
    mdNote.addEventListener("click", e => { if (!e.target.closest("[data-mdall]")) return; mdAll = !mdAll; mdSalva(); mdDraw(); hovEl.hidden = true; if (window.gxRe) gxRe(); }); }
  // telefono: il selettore entra nel pannello "Legenda" insieme alla legenda
  if ($("gxLegBtn")) $("gxLegBtn").onclick = () => sheetNodes("Legenda del grafico", [$("gxLeg"), box]);
  dwNote.addEventListener("click", e => { if (!e.target.closest("[data-dwall]")) return; dwAll = !dwAll; dwSalva(); dwDraw(); hovEl.hidden = true; if (!dwAll) { hist.innerHTML = ""; zVis = []; } if (window.gxRe) gxRe(); const b = dwNote.querySelector("[data-dwall]"); if (b) b.focus({ preventScroll: true }); });
  const hovEl = document.createElement("div"); hovEl.className = "gxHov"; hovEl.hidden = true; ($("gxLabs") || leg).parentNode.appendChild(hovEl);
  let cs = null, mine = [];
  // ---- CopyTrading sul grafico (solo Wallet 3, 22/12/2026): interruttore nella riga dei filtri, riga sotto il grafico con lo stato
  const W3 = "0x21eaaee21905a7b9fbbb093caba2ee27fc1e9352", KWS = "radarGxWallet", TFS = { "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400, "1w": 604800, "1m": 2678400 };
  let ws = { on: false, w: W3 }; try { const j = JSON.parse(localStorage.getItem(KWS) || "null"); if (j && typeof j === "object") ws = { on: j.on === true, w: W3 }; } catch (_) {}
  const WS = { list: null, doc: {}, err: "", busy: false, ev: [], mk: [] };
  const wsSave = () => { try { localStorage.setItem(KWS, JSON.stringify(ws)); } catch (_) {} };
  const wsName = () => ((WS.list || []).find(w => w.indirizzo === ws.w) || {}).nome || "Wallet seguito";
  const wsTag = () => wsName().replace(/^Wallet\s*/, "W");
  const wb = document.createElement("button"); wb.type = "button"; wb.className = "gxWsB"; wb.id = "gxWsSw"; wb.setAttribute("aria-describedby", "gxWsN");
  wb.innerHTML = `<i class="ws" aria-hidden="true"></i>CopyTrading`; wb.title = "Entrate, aggiunte e uscite BTC del Wallet seguito (contesto, non segnale)";
  const wn = document.createElement("div"); wn.className = "gxWsN"; wn.id = "gxWsN";
  const wsGet = async u => { const r = await fetch("seguiti/" + u, { cache: "no-cache" }); if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); };
  const wsDraw = () => {
    wb.setAttribute("aria-pressed", String(ws.on)); wn.hidden = !ws.on; if (!ws.on) return;
    const d = WS.doc[ws.w], nE = WS.ev.length, nV = WS.mk.reduce((s, m) => s + m.ev.length, 0);
    const stato = WS.err ? `Dati del wallet non disponibili (${esc(WS.err)}).` : WS.busy || !d ? "Caricamento dei movimenti…"
      : !nE ? `${esc(wsName())} non ha operazioni BTC visibili.` : `${nE} movimenti BTC dal ${esc(new Date(WS.ev[0].t * 1e3).toLocaleDateString("it-IT", { day: "2-digit", month: "2-digit", year: "2-digit", timeZone: "UTC" }))}${nV < nE ? `, ${nV} in queste candele` : ""}; dati del ${esc(String(d.aggiornato_il || "").slice(8, 10) + "/" + String(d.aggiornato_il || "").slice(5, 7) + " " + String(d.aggiornato_il || "").slice(11, 16))} UTC. Contesto, non segnale.`;
    wn.innerHTML = `<b>${esc(wsName())}</b>` + `<span>${stato}</span>`; };
  const wsLoad = async () => {
    if (!ws.on) return; WS.err = ""; WS.busy = true; wsDraw();
    try { if (!WS.list) WS.list = (await wsGet("elenco.json")).filter(w => w && w.indirizzo === W3);
      if (!WS.list.some(w => w.indirizzo === ws.w) && WS.list.length) ws.w = WS.list[0].indirizzo;
      if (!WS.doc[ws.w]) WS.doc[ws.w] = await wsGet(ws.w + ".json");
      WS.ev = wsEv(WS.doc[ws.w], "BTC"); }
    catch (e) { WS.err = e.message || "errore"; WS.ev = []; }
    WS.busy = false; wsDraw(); if (window.gxMk) gxMk(); if (window.gxRe) gxRe(); };
  if (sw) sw.insertBefore(wb, sw.firstChild);   // 21/12: primo della riga dei filtri, visibile senza scorrere
  if (wrap) wrap.parentNode.insertBefore(wn, dwNote.nextSibling);
  wb.addEventListener("click", e => { e.stopPropagation(); ws.on = !ws.on; wsSave(); hovEl.hidden = true;
    if (ws.on) wsLoad(); else { WS.ev = []; wsDraw(); if (window.gxMk) gxMk(); if (window.gxRe) gxRe(); } });
  // marcatori per il template (markers()): entrata ▲ long sotto la candela / ▼ short sopra, aggiunta ■ dalla stessa parte, riduzione o uscita ● dall'altra
  const mk = ({ tf, bars }) => { WS.mk = []; if (!ws.on || !WS.ev.length || !bars || !bars.length) { wsDraw(); return []; }
    WS.mk = wsMk(WS.ev, bars.map(b => b.time), TFS[tf] || 86400); wsDraw();
    const c = css("--tint"), tag = wsTag();
    return WS.mk.map(m => { const L = m.lato === "long", inb = m.g !== "out";
      return { time: m.time, position: (L ? inb : !inb) ? "belowBar" : "aboveBar", color: c, shape: m.g === "in" ? (L ? "arrowUp" : "arrowDown") : m.g === "add" ? "square" : "circle",
        size: m.g === "in" ? 1 : .8, text: m.g === "in" ? `${tag} ${L ? "long" : "short"}` : "" }; }); };
  const T_WS = { a: "apre", "+": "aggiunge", "-": "riduce", c: "chiude" };
  const wsTip = time => { const M = WS.mk.filter(m => m.time === time); if (!M.length) return null; const E = M.flatMap(m => m.ev);
    const by = {}; E.forEach(e => { const k = e.k + e.lato; (by[k] = by[k] || { k: e.k, lato: e.lato, n: 0, q: 0, lo: Infinity, hi: -Infinity }); const g = by[k]; g.n++; g.q += e.q; g.lo = Math.min(g.lo, e.px); g.hi = Math.max(g.hi, e.px); });
    const t = new Date(E[0].t * 1e3).toLocaleString("it-IT", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "UTC" });
    const txt = Object.values(by).map(g => `${T_WS[g.k]} ${g.lato} ${nfIT(g.q, g.q >= 10 ? 1 : 3)} BTC ${g.lo === g.hi ? "a " + nfIT(g.lo) : `fra ${nfIT(g.lo)} e ${nfIT(g.hi)}`}${g.n > 1 ? ` (${g.n} volte)` : ""}`).join(" · ");
    return { px: E.reduce((s, e) => s + e.px, 0) / E.length, txt: `${wsName()} · ${E.length > 1 ? "dal " : ""}${t} UTC · ${txt}` }; };
  wsDraw(); if (ws.on) wsLoad();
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
    if (!best) { const w = e && e.time != null && ws.on && WS.mk.length ? wsTip(e.time) : null, yy = w && cs ? cs.priceToCoordinate(w.px) : null;
      if (w && yy != null) { hovEl.hidden = false; hovEl.style.top = yy.toFixed(1) + "px"; hovEl.style.setProperty("--c", "var(--tint)"); hovEl.textContent = w.txt; return; }
      hovEl.hidden = true; return; }
    hovEl.hidden = false; hovEl.style.top = best.c.toFixed(1) + "px"; hovEl.style.setProperty("--c", `var(${best.o.col})`);
    hovEl.textContent = `${best.o.fnome} · ${/^[\d.]+$/.test(best.o.et) ? "" : best.o.et + " "}${nfIT(best.o.prezzo)} (${pct(best.o.dist * 100, 1)}) · informativo`; };
  // livelli passati: segmenti orizzontali sui giorni in cui il livello era nella lista (SVG sopra le candele, sotto le etichette)
  const NS = "http://www.w3.org/2000/svg", hist = document.createElementNS(NS, "svg"); hist.setAttribute("class", "gxDwH"); hist.setAttribute("aria-hidden", "true");
  const wrapH = document.querySelector("#gxCard .gxWrap"); if (wrapH) wrapH.insertBefore(hist, $("gxBands") || null);
  let zVis = [];
  const over = ({ ch, cs: c, bars, yMax }) => {
    const S = DW ? DW.storico : [], Z = DW ? DW.zone : []; zVis = [];
    if (!dwOn || !dwAll || !dwUsa() || (!S.length && !Z.length) || !ch || !c || !bars || !bars.length) { hist.innerHTML = ""; return; }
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
    over, mk,
    draw: (c, lines) => { cs = c; if (dwOn && DW && DW.vivi) dwDraw(); mdDraw(); mine = rows().map(o => ({ o, vis: true, line: c.createPriceLine({ price: o.prezzo, color: css(o.col), lineWidth: o.w || 1, lineStyle: o.sty != null ? o.sty : 3, lineVisible: true, axisLabelVisible: false, title: "" }) }));
      mine.forEach(q => lines.push(q)); },
    leg: it => { on().forEach(f => it.push(`<span style="--c:var(${f.col})"><i class="fm"></i>${esc(f.nome)} (informativo)</span>`));
      if (dwOn && dwUsa()) it.push(`<span style="--c:var(--fdw)"><i class="dw"></i>Dwell Levels${!DW.vivi ? ", 10 giorni" : dwAll ? ": piena attivo o nuovo, tratteggiata in memoria, spessa tuo" : ": spessa tuo, sottile il più vicino"}</span>`);
      if (mdOn) it.push(`<span style="--c:var(--tint)"><i class="dw"></i>Dwell formula (F): spessa forte, sottile media, tratteggiata debole</span>`);
      if (dwOn && dwAll && dwUsa() && DW.storico.length) it.push(`<span style="--c:var(--fdw)"><i class="dw" style="opacity:.5"></i>Dwell Levels dei giorni passati (tratti tenui)</span>`);
      if (dwOn && dwAll && dwUsa() && DW.zone.length) it.push(`<span style="--c:var(--fdw)"><i class="dwz"></i>Zone storiche Dwell, almeno 20 giorni dal 2020 (linee intere tenui, senza etichetta)</span>`);
      if (ws.on && WS.ev.length) it.push(`<span style="--c:var(--tint)"><i class="ws"></i>${esc(wsName())} su BTC: ▲▼ entrata · ■ aggiunta · ● riduzione o uscita (contesto, non segnale)</span>`); },
    hov };
  box.addEventListener("click", e => { const b = e.target.closest("button[data-f]"); if (!b || b.disabled) return; const k = b.dataset.f; st[k] = !(st[k] === true);
    b.setAttribute("aria-pressed", st[k]); save(); hovEl.hidden = true; if (window.gxRe) gxRe(); });
  if (window.gxRe) gxRe();
})();
