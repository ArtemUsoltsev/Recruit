const {chromium} = require('playwright');
(async () => {
  const [file, cfgJson] = process.argv.slice(2);
  const b = await chromium.launch(); const p = await b.newPage();
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  await p.goto('file://' + file);
  const cfg = JSON.parse(cfgJson); await p.click('#tune summary');
  for (const [k, v] of Object.entries(cfg)) {
    if (v.type) await p.selectOption(`#tune [data-type="${k}"], #tune [data-gate="${k}"]`, v.type);
    if (v.level) await p.selectOption(`#tune [data-level="${k}"]`, v.level);
  }
  const out = await p.evaluate(() => [...document.querySelectorAll('tbody[data-sec] tr.cand')].map(r => ({
    id: r.dataset.id, g: r.dataset.g, pct: r.querySelector('.pct').textContent, cov: r.querySelector('.cov').textContent,
    idx: r.querySelector('.idx').textContent,
    flags: [...document.getElementById('d' + r.id.slice(1)).querySelectorAll('[data-dyn] li')].map(l => l.textContent.trim()),
    tags: r.querySelector('.dyn').textContent})));
  const note = await p.textContent('#tuneNote');
  console.log(JSON.stringify({errs, out, note}));
  await b.close();
})();
