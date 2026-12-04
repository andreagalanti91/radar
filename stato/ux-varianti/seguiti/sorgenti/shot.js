// shot.js: screenshot delle anteprime (400 e 1280 px, chiaro e scuro, dpr 2) + controlli: errori JS, scorrimento orizzontale.
// Uso: (cd stato/ux-varianti/seguiti && python3 -m http.server 8765 &) ; node sorgenti/shot.js [porta]
const { chromium } = require("playwright");
const path = require("path");
const PORT = process.argv[2] || 8765, IMG = path.join(__dirname, "..", "img"), U = `http://127.0.0.1:${PORT}/`;
(async () => {
  const br = await chromium.launch(); let bad = 0;
  const run = async (name, file, w, tema, q, act, clipSel) => {
    const ctx = await br.newContext({ viewport: { width: w, height: w < 600 ? 860 : 900 }, deviceScaleFactor: 2 });
    const p = await ctx.newPage(), errs = [];
    p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error" && !/404/.test(m.text())) errs.push(m.text()); });
    p.on("response", r => { if (r.status() >= 400 && !/analisi_/.test(r.url())) errs.push(r.status() + " " + r.url()); });   // il file dell'analisi è facoltativo
    await p.goto(`${U}${file}?tema=${tema}${q || ""}`);
    await p.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 15000 });
    if (act) await act(p);
    await p.waitForTimeout(350);
    const m = await p.evaluate(() => { const de = document.documentElement, vw = de.clientWidth;
      const over = [...document.querySelectorAll("#v-seguiti *, #sheet *")].filter(n => { const r = n.getBoundingClientRect(); return r.width && (r.right > vw + 1 || r.left < -1) && !n.closest(".seg.scroll") && !n.closest("svg"); }).slice(0, 5).map(n => n.className || n.tagName);
      return { sw: de.scrollWidth, vw, over, ready: de.dataset.ready }; });
    const f = path.join(IMG, `${name}_${w}_${tema}.png`);
    if (clipSel === "vp") await p.screenshot({ path: f }); else if (clipSel) await p.locator(clipSel).first().screenshot({ path: f }); else await p.screenshot({ path: f, fullPage: true });
    const ok = !errs.length && m.sw <= m.vw && !m.over.length && m.ready === "1"; if (!ok) bad++;
    console.log(ok ? "ok " : "!! ", path.basename(f), JSON.stringify(m), errs.join(" | "));
    await ctx.close();
  };
  const openOp = async p => { await p.click('#sgOps [data-seg="esito"] [data-k="utile"]'); await p.click("#sgOrdB"); await p.click("#sgOpsL .sg-opH >> nth=0"); await p.locator("#sgOps").scrollIntoViewIfNeeded(); };
  for (const tema of ["light", "dark"]) for (const w of [400, 1280]) {
    await run("elenco", "variante_A.html", w, tema, "&vista=elenco");
    await run("A", "variante_A.html", w, tema, "&w=1");
    await run("A_operazione_aperta", "variante_A.html", w, tema, "&w=1", openOp, "#sgOps");
    await run("A_popup_ordini", "variante_A.html", w, tema, "&w=1", async p => { await p.click("#sgOrd .sg-lad button >> nth=0"); }, w < 600 ? "vp" : "#sheet");
    await run("A_popup_metodo", "variante_A.html", w, tema, "&w=1", async p => { await p.click('#sgMet [data-sheet="metodo"]'); }, w < 600 ? "vp" : "#sheet");
    for (const t of ["ora", "ops", "met"]) await run("B_" + t, "variante_B.html", w, tema, "&w=1&tab=" + t);
    await run("B_operazione_aperta", "variante_B.html", w, tema, "&w=1&tab=ops", openOp, "#sgOps");
  }
  await br.close(); console.log(bad ? `${bad} render con problemi` : "tutti i render puliti"); process.exit(bad ? 1 : 0);
})();
