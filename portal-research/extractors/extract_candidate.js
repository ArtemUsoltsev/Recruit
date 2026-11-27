// Екстрактор кандидата зі сторінки резюме / сторінки пошуку (Work.ua, Robota.ua).
// Запускається В БРАУЗЕРІ рекрутера (Claude in Chrome -> javascript_tool або консоль DevTools)
// на вже відкритій сторінці. Нічого не завантажує й не відкриває контакти:
// читає лише те, що видно на сторінці без акаунта роботодавця.
//
// Використання:
//   extractCandidate()   на сторінці резюме  -> об'єкт кандидата (формат: candidate.schema.json)
//   extractSearchList()  на сторінці пошуку  -> [{url, title, name, city, salary, snippet}] (вік свідомо не беремо)
//   extractSearchMeta()  на сторінці пошуку  -> {source, query_url, found} — для воронки звіту (--funnel)
(() => {
  const T = (el) => (el ? el.innerText.replace(/ /g, ' ').trim() : '');
  const clean = (s) => (s || '').replace(/[ \t]+/g, ' ').replace(/\n{3,}/g, '\n\n').trim();
  const now = () => new Date().toISOString().slice(0, 19);

  // "2 роки 3 місяці", "1 рік", "10 міс" -> місяці
  function durToMonths(s) {
    let m = 0;
    const y = s.match(/(\d+)\s*(рок|рік|рр|year)/i);
    const mo = s.match(/(\d+)\s*(міс|month)/i);
    if (y) m += +y[1] * 12;
    if (mo) m += +mo[1];
    return m;
  }
  // "з 04.2016 по 09.2022" / "з 10.2025 по нині" -> [startIdx, endIdx] у місяцях (рік*12+міс)
  function periodToRange(s) {
    const m = (s || '').match(/(\d{2})\.(\d{4})\s*(?:по|-|–|—)\s*(?:(\d{2})\.(\d{4})|нині|теперішн|now|present|дотепер)/i);
    if (!m) return null;
    const a = +m[2] * 12 + (+m[1] - 1);
    const now = new Date();
    const b = m[3] ? +m[4] * 12 + (+m[3] - 1) : now.getFullYear() * 12 + now.getMonth();
    return b >= a ? [a, b] : null;
  }
  // Стаж без подвійного рахунку: сумісництво й перетини періодів рахуються один раз.
  function unionMonths(ranges) {
    const rs = ranges.filter(Boolean).sort((x, y) => x[0] - y[0]);
    let total = 0, cur = null;
    for (const [a, b] of rs) {
      if (!cur || a > cur[1] + 1) { if (cur) total += cur[1] - cur[0] + 1; cur = [a, b]; }
      else cur[1] = Math.max(cur[1], b);
    }
    if (cur) total += cur[1] - cur[0] + 1;
    return total;
  }
  // Рядки з віком / датою народження / сімейним станом не потрапляють у текст для оцінки.
  const PROTECTED = /^(Вік|Возраст|Дата (і |та )?(місце )?народження|Дата рождения|Сімейний стан|Семейное положение)\s*:?/i;
  function stripProtected(text) {
    const out = []; let skip = false;
    for (const l of text.split('\n')) {
      if (skip) { skip = false; if (l.trim().length < 40) continue; }
      if (PROTECTED.test(l.trim())) { if (/:?\s*$/.test(l.trim()) && l.trim().replace(PROTECTED, '').trim() === '') skip = true; continue; }
      out.push(l);
    }
    return out.join('\n');
  }
  window.__extractorTest = { periodToRange, unionMonths, stripProtected };
  function parseSalary(s) {
    const mm = (s || '').match(/([\d\s]{3,})\s*(грн|\$|usd|eur|€)|\$\s*([\d\s]+)/i);
    if (!mm) return null;
    const amount = +(mm[1] || mm[3]).replace(/\s/g, '');
    const cur = /\$|usd/i.test(mm[0]) ? 'USD' : /eur|€/i.test(mm[0]) ? 'EUR' : 'UAH';
    return { amount, currency: cur, raw: mm[0].trim() };
  }
  function base(source, id) {
    return {
      id: `${source}:${id}`, source, url: location.origin + location.pathname,
      scraped_at: now(), contacts_available: false,
      name: null, title: null, desired_positions: [], age: null, location: null,
      relocation: [], salary: null, salary_parsed: null,
      experience_years: null, experience: [], education: [], skills: [], languages: [],
      resume_format: 'form', updated_raw: null, resume_text: '',
    };
  }

  // ---------------------------------------------------------------- Work.ua
  function workuaResume() {
    const root = document.querySelector('[id^="resume_"]');
    if (!root) throw new Error('Work.ua: не знайдено блок резюме');
    const c = base('workua', root.id.replace('resume_', ''));
    c.name = T(root.querySelector('h1')) || null;
    if (/приховані/.test(c.name || '')) c.name = null; // шукач приховав особисті дані
    const h2 = T(root.querySelector('h2'));
    // "Посада, 25 000 грн"
    const sal = parseSalary(h2);
    c.title = sal ? h2.replace(/,\s*[\d\s]+\s*грн.*$/, '').trim() : h2;
    if (sal) { c.salary = sal.raw; c.salary_parsed = sal; }
    // dt/dd пари: Розглядає посади, Вік, Місто, Готовий працювати
    root.querySelectorAll('dt').forEach((dt) => {
      const k = T(dt).replace(':', ''), v = T(dt.nextElementSibling);
      if (/Розглядає/.test(k)) c.desired_positions = v.split(',').map((x) => x.trim()).filter(Boolean);
      else if (/Вік/.test(k)) c.age = parseInt(v) || null;
      else if (/Місто/.test(k)) c.location = v;
      else if (/Вид зайнятості/.test(k)) c.employment = v;
      else if (/Готовий/.test(k)) c.relocation = v.split(',').map((x) => x.trim()).filter(Boolean);
    });
    const upd = T(root).match(/Резюме від ([^\n]+)/); if (upd) c.updated_raw = upd[1];
    c.skills = [...root.querySelectorAll('.label-skill')].map(T).filter(Boolean);
    const file = root.querySelector('.js-resume-file-preview-component');
    if (file) c.resume_format = 'file';

    // Секції форми: діти root, розділені <h2>
    const known = /^(Досвід роботи|Освіта|Знання і навички|Знання мов|Додаткова освіта|Додаткова інформація|Рекомендації|Про себе)/;
    let sec = null, sections = {};
    for (const el of root.children) {
      if (el.tagName === 'H2' && known.test(T(el))) { sec = T(el); sections[sec] = []; continue; }
      if (el.tagName === 'H2' && /Контактна/.test(T(el))) { sec = null; continue; }
      if (sec) sections[sec].push(el);
    }
    const exp = sections['Досвід роботи'] || [];
    for (let i = 0; i < exp.length; i++) {
      if (exp[i].tagName !== 'H2') continue;
      const block = [];
      for (let j = i + 1; j < exp.length && exp[j].tagName !== 'H2'; j++) block.push(T(exp[j]));
      // Блок: [компанія, місто (галузь)]? -> "з 01.2009 по нині (17 років 11 місяців)" -> опис
      const pi = block.findIndex((s) => /^з .*\(.*(рік|рок|міс).*\)/.test(s));
      const period = pi >= 0 ? block[pi] : '';
      c.experience.push({ position: T(exp[i]), company: pi > 0 ? block.slice(0, pi).join(', ') : null,
        period_raw: period || null, months: durToMonths((period.match(/\(([^)]*)\)\s*$/) || [])[1] || '') || null,
        description: clean(block.slice(pi + 1).join('\n')) });
    }
    const ranges = c.experience.map((e) => periodToRange(e.period_raw));
    const months = ranges.every(Boolean) ? unionMonths(ranges)  // перетини (сумісництво) — один раз
      : c.experience.reduce((a, e) => a + (e.months || 0), 0);  // запасний варіант: сума тривалостей
    if (months) c.experience_years = Math.round((months / 12) * 10) / 10;
    const edu = sections['Освіта'] || [];
    for (let i = 0; i < edu.length; i++) if (edu[i].tagName === 'H2')
      c.education.push({ institution: T(edu[i]), details: clean(T(edu[i + 1])) });
    c.languages = (sections['Знання мов'] || []).map(T).join('\n').split('\n').filter(Boolean);

    // Повний текст для скорингу: innerText блоку резюме без службових рядків про контакти
    c.resume_text = stripProtected(clean(T(root).split('\n').filter((l) => !/^(Шукач вказав|Телефон$|Ел\. пошту$|Месенджер$|Прізвище, контакти|Отримати контакти|Шукач приховав|Цей шукач вирішив|Завантажити)/.test(l.trim())).join('\n'))
      .replace(/\[?відкрити контакти\]?/g, '[приховано]'));
    delete c.age;  // вік не зберігаємо і в оцінку не передаємо
    return c;
  }
  function workuaList() {
    return [...document.querySelectorAll('div.resume-link')].map((card) => {
      const a = card.querySelector('h2 a');
      const spans = [...card.querySelectorAll('p span, div span')].map(T);
      return {
        url: a ? new URL(a.getAttribute('href'), location.origin).href.split('?')[0] : null,
        title: T(a), name: T(card.querySelector('span.strong-600')),
        salary: T(card.querySelector('p.h5')) || null,
        snippet: T(card.querySelector('p.overflow')) || null,
        updated_raw: T(card.querySelector('time')) || null,
      };
    });
  }

  // ---------------------------------------------------------------- Robota.ua
  function robotaResume() {
    const id = (location.pathname.match(/candidates\/(\d+)/) || [])[1];
    if (!id) throw new Error('Robota.ua: це не сторінка резюме');
    const c = base('robotaua', id);
    // Шапка (Angular-компонент): ім'я, посада, службові рядки, місто, райони, зарплата, вік, зайнятість...
    const head = document.querySelector('lib-resume-main-info');
    if (!head) throw new Error('Robota.ua: сторінка ще не догрузилась (немає lib-resume-main-info)');
    c.name = T(head.querySelector('h1')) || null;
    const service = /^(Пошукач сховав|Написати в чат|Завантажити|Роздрукувати|Остання активність|Активно шукає|Розглядає пропозиції)/;
    const lines = T(head).split('\n').map((s) => s.trim()).filter((s) => s && !service.test(s));
    c.title = lines[1] || null;
    for (const s of lines.slice(2)) {
      if (/^\d+\s*(рік|роки|років)$/.test(s)) c.age = parseInt(s);
      else if (/\d/.test(s) && /(грн|\$|€)/.test(s)) { c.salary = s; c.salary_parsed = parseSalary(s); }
      else if (/зайнятість/i.test(s)) c.employment = s;
      else if (/^Характер роботи:/.test(s)) c.work_format = s.replace(/^Характер роботи:\s*/, '');
      else if (!c.location) c.location = s;
      else if (/район/.test(s)) c.location += ` (${s})`;
    }
    const sec = (name) => document.querySelector(`alliance-shared-ui-prof-resume-${name}`);
    const exp = sec('experience');
    if (exp) {
      const h = T(exp.querySelector('h3'));
      c.experience_years = Math.round((durToMonths(h.split('\n').slice(1).join(' ')) / 12) * 10) / 10 || null;
      c.experience_section = clean(T(exp));
    }
    const skills = sec('skill-summary');
    if (skills) {
      // "Мови: Python, JavaScript (базовий)" -> окремі навички
      c.skills = T(skills).split('\n').slice(1).flatMap((s) => s.replace(/^[^:]{1,30}:\s*/, '').split(/,|;/))
        .map((s) => s.trim()).filter((s) => s && s.length < 50);
    }
    const langs = sec('languages');
    if (langs) {
      const l = T(langs).split('\n').map((s) => s.trim()).filter(Boolean).slice(1);
      for (let i = 0; i < l.length; i += 2) c.languages.push(l[i + 1] ? `${l[i]} — ${l[i + 1]}` : l[i]);
    }
    const edu = sec('education');
    if (edu) c.education = [{ institution: null, details: clean(T(edu).split('\n').slice(1).join('\n')) }];
    const content = document.querySelector('alliance-employer-cvdb-desktop-resume-content') || document.querySelector('main');
    c.resume_text = stripProtected(clean([lines.join('\n'), T(content)].join('\n\n')).split(/Резюме, схожі на вибране/)[0]);
    delete c.age;  // вік не зберігаємо і в оцінку не передаємо
    return c;
  }
  function robotaList() {
    const seen = new Set();
    return [...document.querySelectorAll('a[href*="/candidates/"]')].filter((a) => {
      const id = (a.getAttribute('href').match(/candidates\/(\d+)/) || [])[1];
      if (!id || seen.has(id)) return false; seen.add(id); return true;
    }).map((a) => {
      const id = a.getAttribute('href').match(/candidates\/(\d+)/)[1];
      const lines = T(a).split('\n').map((s) => s.trim()).filter(Boolean);
      return { url: `${location.origin}/candidates/${id}`, title: lines[0] || null, name: lines[1] || null,
        city: lines[2] || null,
        salary: lines.find((s) => /(грн|\$)/.test(s)) || null,
        snippet: lines.filter((s) => / в .+ — /.test(s)).join('; ') || null };
    });
  }

  // Скільки резюме знайдено за запитом: перше «N резюме/кандидатів» у тексті сторінки (для воронки звіту).
  // Перевірено лише логікою, не на живій сторінці — якщо found = null, впишіть число вручну.
  function searchMeta() {
    const txt = (document.body ? document.body.innerText : '').slice(0, 5000);
    const m = txt.match(/(\d[\d\s]{0,7})\s+(резюме|кандидат)/i);
    return { source: host.includes('work.ua') ? 'Work.ua' : host.includes('robota.ua') ? 'Robota.ua' : host,
      query_url: location.href, found: m ? +m[1].replace(/\s/g, '') : null, checked_at: now() };
  }
  const host = location.hostname;
  window.extractCandidate = () => (host.includes('work.ua') ? workuaResume() : host.includes('robota.ua') ? robotaResume() : null);
  window.extractSearchMeta = searchMeta;
  window.extractSearchList = () => (host.includes('work.ua') ? workuaList() : host.includes('robota.ua') ? robotaList() : null);
  return 'ok';
})();
