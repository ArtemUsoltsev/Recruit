// Пакетний збір резюме у браузері рекрутера (Claude in Chrome -> javascript_tool), відновлено 22.11.2026
// за описом прогону Academy DTEK (20.11.2026). Працює на відкритій вкладці потрібного порталу:
// кожну сторінку резюме завантажує в прихований iframe того самого сайту, читає текст і складає записи
// в <pre id="claude-dump"> на сторінці. Контакти не відкриває, нічого не натискає, внутрішніх API не викликає.
//
//   Work.ua / Robota.ua:  спершу вставити extractors/extract_candidate.js як рядок у window.__EXTRACTOR_SRC,
//                         потім: await Collector.portal(["https://www.work.ua/resumes/123/", ...])
//   LinkedIn:             await Collector.linkedin(["slug-1", "slug-2", "slug-3"])   (пакет 3–5 slug)
//   Результат:            get_page_text цієї вкладки -> файл -> python collectors/parse_dump.py <файл> ...
//
// Правило LinkedIn (рішення АРТЕМА 22.11.2026): не більше 30 профілів на день через його акаунт,
// пакети по 3–5 з паузами. Ліміт рахується в localStorage цієї вкладки (ключ claude-li-YYYY-MM-DD).
(() => {
  const LI_DAILY_LIMIT = 30;
  const LI_PAGES = { main: "", experience: "details/experience/", languages: "details/languages/",
                     education: "details/education/", posts: "recent-activity/all/" };
  // Chrome гальмує setTimeout у фонових вкладках (~1 раз на хвилину). MessageChannel не гальмується.
  function sleep(ms) {
    return new Promise((res) => {
      const end = Date.now() + ms, ch = new MessageChannel();
      ch.port1.onmessage = () => (Date.now() >= end ? res() : ch.port2.postMessage(0));
      ch.port2.postMessage(0);
    });
  }
  function dumpBox() {
    let pre = document.getElementById("claude-dump");
    if (!pre) {
      const art = document.createElement("article"); pre = document.createElement("pre");
      pre.id = "claude-dump"; art.appendChild(pre); document.body.appendChild(art);
    }
    return pre;
  }
  // Записи @@C@@{json}@@E@@. Текст доповнюється рядками «~» до >52 000 символів, щоб get_page_text
  // зберіг вивід у файл (коротший вивід приходить обрізаним), а пробіли не обрізались.
  function writeDump(records) {
    const body = records.map((r) => "@@C@@" + JSON.stringify(r) + "@@E@@").join("\n");
    const pad = Math.max(0, 52500 - body.length);
    dumpBox().textContent = body + "\n" + "~\n".repeat(Math.ceil(pad / 2));
    return records.length;
  }
  // Завантажити сторінку в прихований iframe і дочекатися умови ready(win). Таймаут — щоб вкладка не зависала.
  async function loadFrame(url, ready, timeoutMs = 20000) {
    const f = document.createElement("iframe");
    f.style.cssText = "position:fixed;left:-9999px;top:0;width:1200px;height:900px;visibility:hidden";
    f.src = url; document.body.appendChild(f);
    const t0 = Date.now();
    try {
      while (Date.now() - t0 < timeoutMs) {
        await sleep(700);
        try { const w = f.contentWindow; if (w && w.document && w.document.readyState !== "loading" && ready(w)) return { f, w }; }
        catch (e) { /* інший origin / ще вантажиться */ }
      }
      return { f, w: null };
    } catch (e) { return { f, w: null }; }
  }
  const T = (el) => (el ? el.innerText.replace(/ /g, " ").trim() : "");

  // ---------------------------------------------------------------- Work.ua / Robota.ua
  async function portal(urls, { pauseMs = 3500, timeoutMs = 20000 } = {}) {
    if (!window.__EXTRACTOR_SRC) throw new Error("Спершу покладіть текст extract_candidate.js у window.__EXTRACTOR_SRC");
    const out = [];
    for (const url of urls) {
      const robota = location.hostname.includes("robota.ua");
      const { f, w } = await loadFrame(url, (w) => robota ? !!w.document.querySelector("lib-resume-main-info")
                                                          : !!w.document.querySelector('[id^="resume_"]'), timeoutMs);
      try {
        if (!w) { out.push({ url, error: "timeout" }); continue; }
        if (robota) await sleep(2500);  // SPA дорендерює секції
        w.eval(window.__EXTRACTOR_SRC);
        out.push(w.extractCandidate());
      } catch (e) { out.push({ url, error: String(e).slice(0, 200) }); }
      finally { f.remove(); }
      writeDump(out);  // після кожного резюме — щоб зависання не забрало вже зібране
      await sleep(pauseMs);
    }
    return out.map((r) => (r.error ? `✗ ${r.url}: ${r.error}` : `✓ ${r.url}`)).join("\n");
  }

  // ---------------------------------------------------------------- LinkedIn
  function liCount(add = 0) {
    const k = "claude-li-" + new Date().toISOString().slice(0, 10);
    let n = 0; try { n = +localStorage.getItem(k) || 0; if (add) localStorage.setItem(k, n + add); } catch (e) {}
    return n + add;
  }
  async function linkedin(slugs, { pauseMs = 4000, timeoutMs = 20000, posts = 5 } = {}) {
    if (!location.hostname.endsWith("linkedin.com")) throw new Error("Відкрийте вкладку linkedin.com (ви маєте бути в акаунті)");
    if (slugs.length > 5) throw new Error("Пакет не більше 5 профілів: після 10–15 підряд вкладка зависала");
    const left = LI_DAILY_LIMIT - liCount();
    if (left <= 0) throw new Error(`Денний ліміт ${LI_DAILY_LIMIT} профілів вичерпано. Продовжимо завтра або через «Зберегти у PDF».`);
    const todo = slugs.slice(0, left), out = [];
    for (const slug of todo) {
      const rec = { source: "LinkedIn", slug, url: `https://www.linkedin.com/in/${slug}/`, pages: {} };
      for (const [k, path] of Object.entries(LI_PAGES)) {
        const { f, w } = await loadFrame(rec.url + path, (w) => T(w.document.querySelector("main")).length > 200, timeoutMs);
        try {
          if (!w) { rec.pages[k] = null; continue; }
          await sleep(1500);
          let txt = T(w.document.querySelector("main"));
          if (k === "posts") txt = txt.slice(0, 1500 * posts);  // лише кілька останніх постів
          rec.pages[k] = txt;
        } catch (e) { rec.pages[k] = null; }
        finally { f.remove(); }
        await sleep(1200);
      }
      out.push(rec); liCount(1); writeDump(out);
      await sleep(pauseMs);
    }
    const skipped = slugs.slice(todo.length);
    return `Зібрано ${out.length}, сьогодні всього ${liCount()} з ${LI_DAILY_LIMIT}` +
      (skipped.length ? `. Не зібрано через ліміт: ${skipped.join(", ")}` : "");
  }

  // Посилання на профілі зі сторінки пошуку LinkedIn (люди): /in/<slug>/
  function linkedinSearchSlugs() {
    return [...new Set([...document.querySelectorAll('a[href*="/in/"]')]
      .map((a) => (a.getAttribute("href").match(/\/in\/([^/?#]+)/) || [])[1]).filter(Boolean))];
  }
  window.Collector = { portal, linkedin, linkedinSearchSlugs, writeDump, sleep, liCount, LI_DAILY_LIMIT };
  return "Collector ready";
})();
