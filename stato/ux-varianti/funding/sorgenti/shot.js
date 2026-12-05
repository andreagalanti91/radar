// screenshot delle due anteprime (400 e 1280 px, chiaro e scuro, dpr 2) + controlli: errori JS, scorrimento orizzontale.
// Uso: node sorgenti/shot.js  (apre i file direttamente, i dati sono nella pagina)
const { chromium } = require("playwright");
const path = require("path");
const DIR = path.join(__dirname, ".."), IMG = path.join(DIR, "img");
(async () => {
  const br = await chromium.launch(); let bad = 0;
  for (const v of ["A", "B"]) for (const tema of ["light", "dark"]) for (const w of [400, 1280]) for (const open of [false, true]) {
    const ctx = await br.newContext({ viewport: { width: w, height: 900 }, deviceScaleFactor: 2 });
    const p = await ctx.newPage(), errs = [];
    p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
    await p.goto("file://" + path.join(DIR, `variante_${v}.html`) + `?tema=${tema}`);
    await p.waitForFunction(() => document.documentElement.dataset.ready, null, { timeout: 15000 });
    if (open) await p.evaluate(() => document.querySelectorAll("details").forEach(d => d.open = true));
    await p.waitForTimeout(300);
    const m = await p.evaluate(() => { const de = document.documentElement, vw = de.clientWidth;
      const over = [...document.querySelectorAll("#fsCard *")].filter(n => { if (n.closest("defs")) return false; const r = n.getBoundingClientRect(); return r.width && (r.right > vw + 1 || r.left < -1); }).slice(0, 5).map(n => n.className.baseVal ?? n.className);
      return { sw: de.scrollWidth, vw, over }; });
    const f = path.join(IMG, `${v}${open ? "_dettagli" : ""}_${w}_${tema}.png`);
    await p.locator("#fsCard").screenshot({ path: f });
    const ok = !errs.length && m.sw <= m.vw && !m.over.length; if (!ok) bad++;
    console.log(ok ? "ok " : "!! ", path.basename(f), JSON.stringify(m), errs.join(" | "));
    await ctx.close();
  }
  await br.close(); console.log(bad ? `${bad} render con problemi` : "tutti i render puliti");
})();
