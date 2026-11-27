// Збір фото кандидатів для звіту (лише показ; в оцінку фото не передаються).
// Вставляється у вкладку того порталу, з якого беремо фото (Robota.ua, Work.ua або LinkedIn), у Chrome рекрутера.
// Сторінки резюме відкриваються в прихованих iframe того самого сайту, по одній, з паузою.
// Результат: window.__photos = {url: "data:image/jpeg;base64,..." | null}; Photos.download("назва") зберігає JSON-файл.
// Нічого не натискає, контактів не відкриває, внутрішніх API не викликає: бере лише фото, яке видно на сторінці.
(function () {
  function sleep(ms) {   // MessageChannel, бо фонова вкладка гальмує setTimeout
    return new Promise(res => {
      const end = Date.now() + ms, ch = new MessageChannel();
      ch.port1.onmessage = () => (Date.now() >= end ? res() : ch.port2.postMessage(0));
      ch.port2.postMessage(0);
    });
  }
  const SIZE = 160;
  function pick(doc, host) {
    const imgs = [...doc.querySelectorAll("img")];
    if (host.includes("robota.ua")) {
      const im = imgs.find(i => /cv-photos/.test(i.src) && i.closest("lib-resume-main-info, alliance-employer-resume-circle-photo"));
      return im ? im.src.replace(/\/cdn-cgi\/image\/[^/]*\//, "/cdn-cgi/image/w=320,f=jpeg/") : null;
    }
    if (host.includes("work.ua")) {
      const card = doc.querySelector("[id^=resume_]") || doc.querySelector("main") || doc.body;
      const im = [...card.querySelectorAll("img")].find(i => /photo|resume/i.test(i.src + " " + i.className + " " + i.alt)
        && !/logo|icon|svg|employer|company/i.test(i.src + " " + i.className) && (i.naturalWidth || i.width) >= 60);
      return im ? im.src : null;
    }
    if (host.includes("linkedin.com")) {
      // Фото власника профілю — найбільше відмальоване profile-displayphoto (аватар того, хто дивиться, і
      // «схожі профілі» дрібніші). Класи LinkedIn обфусковані, тож орієнтуємось на розмір.
      const im = imgs.filter(i => /profile-displayphoto/.test(i.src)).sort((a, b) => b.width - a.width)[0];
      if (!im || im.width < 120) return null;
      const best = (im.getAttribute("srcset") || "").split(",").map(x => x.trim().split(/\s+/))
        .filter(x => x[0]).sort((a, b) => parseInt(b[1] || 0) - parseInt(a[1] || 0))[0];
      return (best && best[0]) || im.currentSrc || im.src;
    }
    return null;
  }
  async function thumb(src) {
    // Спершу без кук (CDN Robota.ua дозволяє CORS лише так), потім з куками (LinkedIn, Work.ua того ж сайту).
    let r = await fetch(src).catch(() => null);
    if (!r || !r.ok) r = await fetch(src, {credentials: "include"});
    if (!r.ok) throw new Error("HTTP " + r.status);
    const bmp = await createImageBitmap(await r.blob());
    const s = Math.min(bmp.width, bmp.height), c = document.createElement("canvas");
    c.width = c.height = SIZE;
    c.getContext("2d").drawImage(bmp, (bmp.width - s) / 2, (bmp.height - s) / 2, s, s, 0, 0, SIZE, SIZE);
    return c.toDataURL("image/jpeg", 0.8);
  }
  async function load(url, waitMs) {
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;left:-3000px;top:0;width:1200px;height:900px;visibility:hidden";
    f.src = url; document.body.appendChild(f);
    let src = null;
    for (let t = 0; t < waitMs && !src; t += 500) {
      await sleep(500);
      try { const d = f.contentDocument; if (d && d.readyState !== "loading") src = pick(d, location.host); } catch (e) { break; }
    }
    f.remove();
    return src;
  }
  async function run(urls, {pauseMs = 3500, waitMs = 9000} = {}) {
    window.__photos = window.__photos || {};
    window.__photosLog = window.__photosLog || [];
    for (const u of urls) {
      if (u in window.__photos) continue;
      try {
        const src = await load(u, waitMs);
        window.__photos[u] = src ? await thumb(src) : null;
        window.__photosLog.push([u, src ? "фото" : "без фото"]);
      } catch (e) { window.__photosLog.push([u, "помилка: " + e.message]); }
      await sleep(pauseMs);
    }
    window.__photosDone = true;
    return Photos.status();
  }
  const Photos = {
    run,
    start(urls, opts) { window.__photosDone = false; run(urls, opts); return "запущено: " + urls.length; },
    status() { const p = window.__photos || {}, v = Object.values(p);
      return {done: !!window.__photosDone, total: v.length, with_photo: v.filter(Boolean).length,
              errors: (window.__photosLog || []).filter(x => x[1].startsWith("помилка")).length}; },
    download(name) {
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([JSON.stringify(window.__photos || {})], {type: "application/json"}));
      a.download = name + ".json"; document.body.appendChild(a); a.click();
      setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 2000);
      return a.download;
    },
  };
  window.Photos = Photos;
})();
