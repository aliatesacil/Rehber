// The page as shop_order.py sees it: one call reads everything, one call acts. Runs in Firefox's "rehber" sandbox
// (browser_drive.Browser.call): the shop's own scripts cannot change these functions or read what is kept here.
// Nothing here decides anything; every rule (which button may be pressed, what is typed) is in shop_order.py.
(arg) => {
  const PRICE = /(?:₺|\bTL\b|\$|€)\s*\d|\d[\d.,]*\s*(?:TL|₺|TRY|\$|€)/i;
  const clean = (s, n = 160) => (s || '').replace(/\s+/g, ' ').trim().slice(0, n);
  const TURKISH = Object.fromEntries([...'çğıöşüâîûÇĞİIÖŞÜÂÎÛ'].map((c, n) => [c, 'cgiosuaiucgiiosuaiu'[n]]));
  const fold = (s) => (s || '').replace(/[çğıöşüâîûÇĞİIÖŞÜÂÎÛ]/g, (c) => TURKISH[c]).toLowerCase().replace(/\u0307/g, '')
    .replace(/[^\p{L}\p{N}_\s]+/gu, ' ').replace(/\s+/g, ' ').trim();      // as fold() in shop_order.py
  const say = Object.fromEntries(Object.entries(arg.words || {}).map(([k, v]) => [k, new RegExp(v)]));
  const says = (k, s) => !!say[k] && say[k].test(fold(s));
  const shown = (el) => {
    if (!el || !el.isConnected) return false;
    const box = el.getBoundingClientRect();
    if (box.width < 1 && box.height < 1) return false;
    return el.checkVisibility ? el.checkVisibility({visibilityProperty: true, opacityProperty: true}) : true;
  };
  const words = (el) => {                    // "×" and "🗑" say nothing; the name for screen readers does
    const drawn = clean(el.innerText || el.value);
    return /[\p{L}\p{N}]/u.test(drawn) ? drawn : clean(el.getAttribute('aria-label') || el.title ||
      el.querySelector?.('img[alt]')?.alt || el.querySelector?.('[aria-label]')?.getAttribute('aria-label')) || drawn;
  };
  const labelOf = (el) => {
    const by = (el.getAttribute('aria-labelledby') || '').split(/\s+/).map((id) => id && document.getElementById(id)?.innerText);
    const own = [...(el.labels || [])].map((l) => l.innerText);
    let text = clean([el.getAttribute('aria-label'), ...by, ...own].filter(Boolean).join(' '));
    if (!text) {   // the words just before the field: a table cell, a heading, a bare <span>
      for (let at = el, up = 0; at && up < 3 && !text; at = at.parentElement, up++) {
        for (let b = at.previousElementSibling; b && !text; b = b.previousElementSibling) {
          if (b.querySelector('input,select,textarea')) break;
          text = clean(b.innerText);
        }
      }
    }
    return text;
  };
  const starred = (el, label) => el.required || el.getAttribute('aria-required') === 'true' || /\*/.test(label) ||
    [...(el.parentElement?.children || [])].some((c) => c !== el && !c.querySelector('input,select,textarea') &&
                                                       /^\s*\*\s*$/.test(c.textContent || ''));
  // A row to choose from (sizes, colours): the word in front of it, and which one is taken or sold out.
  const headOf = (box, first) => {
    const named = box.closest('[role=radiogroup]');
    const said = named && clean(named.getAttribute('aria-label') ||
                                document.getElementById(named.getAttribute('aria-labelledby') || '')?.innerText, 60);
    if (said) return said;
    for (let at = box, up = 0; at && at !== document.body && up < 5; at = at.parentElement, up++) {
      const before = document.createRange();
      before.setStart(at, 0);
      before.setEndBefore(first);
      const part = before.cloneContents();
      if (part.querySelector('input:not([type=hidden]),select,textarea') || part.querySelectorAll('button').length > 1) break;
      part.querySelectorAll('script,style').forEach((e) => e.remove());
      const text = clean(part.textContent, 400);
      if (text) return text.slice(-60);
    }
    return '';
  };
  const marked = (el, box, mark) => {
    for (let at = el; at && at !== box; at = at.parentElement) if (mark(at)) return true;
    return false;
  };
  const isOff = (el) => el.matches(':disabled') || el.getAttribute('aria-disabled') === 'true' ||
    /disabled|sold-?out|out-?of-?stock|unavailable|pasif|passive|tukendi|tükendi|stokta-?yok/i.test(el.getAttribute('class') || '');
  const isOn = (el) => ['aria-checked', 'aria-pressed', 'aria-selected'].some((a) => el.getAttribute(a) === 'true') ||
    /(?:^|[\s_-])(?:selected|active|checked|current|secili|seçili|aktif)(?:$|[\s_-])/i.test(
      (el.getAttribute('class') || '').replace(/\b(?:not|un|non|de)[-_]?(?:selected|active|checked)/gi, ''));
  const store = (globalThis.rehberItems ||= []);
  const keep = (el) => { let i = store.indexOf(el); if (i < 0) i = store.push(el) - 1; return i; };

  if (arg.act) {
    const el = store[arg.i];
    if (!el || !el.isConnected) return {ok: false};
    if (arg.act === 'click') {
      el.scrollIntoView({block: 'center'});
      setTimeout(() => el.click(), 0);      // answer first: the click may leave this page
      return {ok: true};
    }
    if (arg.act === 'check') {
      if (el.checked !== arg.value) (shown(el) ? el : el.labels?.[0] || el).click();
      if (el.checked !== arg.value) el.click();
      return {ok: el.checked === arg.value};
    }
    el.focus();
    el.value = arg.value;
    for (const name of ['input', 'change']) el.dispatchEvent(new Event(name, {bubbles: true}));
    el.blur();
    return {ok: true, value: el.value};
  }

  // Between two pages the browser shows about:blank for a moment: not a page yet, the caller asks again.
  if (!/^https?:$/.test(location.protocol)) return null;
  const out = {url: location.href, title: clean(document.title), ready: document.readyState};
  const body = document.body;
  if (!body) return out;
  out.text = (body.innerText || '').slice(0, 40000);
  out.ld = [...document.querySelectorAll('script[type="application/ld+json"]')].slice(0, 12)
    .map((s) => s.textContent.slice(0, 200000));
  out.h1 = clean([...document.querySelectorAll('h1')].find(shown)?.innerText);
  const priced = document.querySelector('[itemprop=price], meta[property="product:price:amount"]');
  out.price = clean(priced?.getAttribute('content') || priced?.innerText);
  out.frames = [...document.querySelectorAll('iframe')].filter((f) => shown(f) && !f.closest('.grecaptcha-badge'))
    .map((f) => clean(f.src, 300));
  out.errors = [...document.querySelectorAll('[role=alert], [class*=error i], [class*=hata i], [class*=invalid i]')]
    .filter((e) => shown(e) && !e.querySelector('input,select,textarea')).map((e) => clean(e.innerText)).filter(Boolean).slice(0, 5);

  // Where the product itself is on the page: from its title to its "Sepete ekle" (and that button's form), before a heading
  // like "Benzer ürünler". Sizes and colours are looked for there.
  const before = (a, b) => !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
  const title = [...document.querySelectorAll('h1')].find(shown);
  const edge = [...document.querySelectorAll('h2, h3, h4, h5, [class*=title i], [class*=baslik i]')]
    .find((h) => (!title || (before(title, h) && !title.contains(h))) && says('other', h.innerText) && shown(h));
  const past = (el) => !!edge && before(edge, el);
  const add = [...document.querySelectorAll('button, a[href], input[type=submit], input[type=button], input[type=image], [role=button]')]
    .find((el) => says('add', words(el)) && shown(el) && !past(el) && (!title || before(title, el)));
  let form = add?.closest('form'), top = add;
  if (form && ((title && form.contains(title)) || form.querySelector('header, nav, footer'))) form = null;   // it wraps the whole page
  for (let up = 0; top && up < 5 && top.parentElement !== body; up++) top = top.parentElement;
  const inZone = (el) => !past(el) && ((!!form && form.contains(el)) ||
    ((title ? before(title, el) && !title.contains(el) : !!top?.contains(el)) &&
     (add ? before(el, add) && !el.contains(add) : !el.closest('footer'))));

  // The way to take something out of the cart, and the smallest box around it that also names the product (`arg.row`).
  const EMPTY_OUT = 'button, a, [role=button], [onclick], input[type=submit], input[type=button], input[type=image]';
  const takesOut = (el) => {
    const text = words(el);
    if (text && /\p{L}/u.test(text)) return says('remove', text);
    return /(?:^|[\s_-])(?:remove|delete|trash|sil|kaldir)(?:$|[\s_-])/i.test(`${el.getAttribute('class') || ''} ${el.querySelector('i, svg, img')?.getAttribute('class') || ''}`);
  };
  if (arg.row) {
    const all = [...document.querySelectorAll(EMPTY_OUT)].filter((el) => shown(el) && !past(el) && takesOut(el));
    const outs = all.filter((el) => !all.some((o) => o !== el && el.contains(o)));
    const counts = [...document.querySelectorAll('input[type=number], input[type=text], input[type=tel], input:not([type])')].filter((el) => shown(el) &&
      /\badet|\bmiktar|\bqty|quantity/.test(fold(`${labelOf(el)} ${el.name.replace(/_/g, ' ')} ${el.id}`)));
    out.outs = outs.map((el) => {
      let box = el;
      for (let up = 0; box && box !== body && up < 9 && !arg.row.every((w) => fold(box.innerText).includes(w)); up++) box = box.parentElement;
      if (!box || !arg.row.length || !arg.row.every((w) => fold(box.innerText).includes(w))) return {i: keep(el), mine: false, count: '', said: ''};
      const own = counts.filter((c) => box.contains(c));
      return {i: keep(el), mine: outs.filter((o) => box.contains(o)).length === 1 && own.length <= 1, count: own.length ? clean(own[0].value) : '',
              said: (box.innerText || '').slice(0, 2000)};
    });
    out.sure = [...document.querySelectorAll('[role=dialog], dialog[open], [class*=modal i], [class*=popup i]')].filter((d) => shown(d) && !says('all', d.innerText))
      .flatMap((d) => [...d.querySelectorAll(EMPTY_OUT)]).filter((el) => shown(el) && says('sure', words(el))).map(keep);
  }

  out.buttons = [];
  for (const el of document.querySelectorAll('button, a[href], input[type=submit], input[type=button], input[type=image], [role=button]')) {
    if (out.buttons.length >= 500) break;
    if (!shown(el)) continue;
    const text = words(el);
    if (!text || text.length > 70) continue;
    out.buttons.push({i: keep(el), text, href: el.tagName === 'A' ? el.href : '', off: !!el.disabled,
                      submit: el.type === 'submit' || el.type === 'image', other: past(el)});
  }

  out.fields = [];
  for (const el of document.querySelectorAll('input, select, textarea')) {
    const type = el.tagName === 'INPUT' ? el.type : el.tagName.toLowerCase();
    if (['hidden', 'submit', 'button', 'image', 'reset', 'file'].includes(type) || out.fields.length >= 200) continue;
    const pick = type === 'checkbox' || type === 'radio';
    if (!(shown(el) || (pick && [...(el.labels || [])].some(shown))) || el.disabled) continue;
    const label = labelOf(el);
    out.fields.push({
      i: keep(el), type, name: clean(el.name), id: clean(el.id), auto: clean(el.autocomplete), label,
      hint: clean(el.placeholder), required: starred(el, label), checked: !!el.checked, max: el.maxLength > 0 ? el.maxLength : 0,
      value: type === 'password' ? '' : clean(el.value), readonly: !!el.readOnly, zone: inZone(el), other: past(el),
      options: type === 'select' ? [...el.options].filter((o) => !o.disabled).slice(0, 1500).map((o) => [o.value, clean(o.text, 80)]) : [],
    });
  }

  const order = new Map([...document.querySelectorAll('*')].map((el, n) => [el, n]));
  for (const f of out.fields) f.at = order.get(store[f.i]) ?? 0;

  // Rows to choose from. `near`: the words before a row, nearest first; shop_order.py decides which of them names it.
  const CONTROL = 'button, select, input, textarea, label, option, [role=radio], [role=button]';
  const nameOf = (el) => {
    const own = (e) => [e.getAttribute('aria-label'), e.getAttribute('title'), e.getAttribute('alt'),
                        ...Object.entries(e.dataset).filter(([k]) => /^(?:(?:bs)?(?:original)?title|tooltip|name|label|renk|colou?r(?:name)?|beden|size)$/i.test(k)).map(([, v]) => v)]
      .map((t) => clean(t, 80)).find((t) => says('size', t) || (/\p{L}{2}/u.test(t) && !/^(?:#|rgb|hsl|var\(|https?:|[0-9a-f]{6}$)/i.test(t)));
    return clean(el.innerText, 80) || own(el) || [...el.querySelectorAll('*')].map(own).find(Boolean) || '';
  };
  const isHead = (text) => says('title', (text || '').split(/[:*]/)[0]) && !says('small', text);      // "Renk", "Beden seçin", "3 renk seçeneği", "Renk: Siyah"
  const wordsOf = (t) => (/^(?:SCRIPT|STYLE|NOSCRIPT|TEMPLATE)$/.test(t.parentElement?.tagName || 'SCRIPT') || !t.data.trim() ||
                          !shown(t.parentElement) ? '' : clean(t.data, 80));
  const between = (a, b) => {
    const walk = document.createTreeWalker(body, NodeFilter.SHOW_TEXT), got = [];
    walk.currentNode = a;
    for (let t = walk.nextNode(); t && got.length < 20 && before(t, b) && !b.contains(t); t = walk.nextNode()) {
      if (!a.contains(t) && wordsOf(t)) got.push(wordsOf(t));
    }
    return got;
  };

  // Links, pictures and plain boxes that can be clicked, and bare words like "38" or "XL"
  const zone = title || add ? [...body.querySelectorAll('*')].filter((el) => inZone(el) && !el.closest('nav, header, footer')) : [];
  const bare = new Set();                    // only their words look like an option: "38", "750 ml"
  const sizeCell = (row) => row && (row.matches('[onclick]') || getComputedStyle(row).cursor === 'pointer') && [...row.cells].find((c) => says('size', c.innerText));
  const clickable = new Set(zone.filter((el) => {
    const cell = sizeCell(el.closest('tr'));             // a row that is clicked as a whole: "Küçük | 250 ml" stands for its measure
    if (cell) return el === cell;
    if (el.closest(CONTROL) || el.querySelector(CONTROL) || /^(?:SCRIPT|STYLE|TEMPLATE|IFRAME)$/.test(el.tagName) || !shown(el)) return false;
    if (el.tagName === 'A') return el.origin === location.origin || /^(?:#|javascript:|$)/i.test(el.getAttribute('href') || '');
    if (el.matches('[onclick], [role=option], [role=link], [role=tab], [role=menuitemradio], [tabindex]:not([tabindex="-1"])') ||
        getComputedStyle(el).cursor === 'pointer') return true;
    if (el.children.length || !says('size', el.innerText)) return false;
    bare.add(el);
    return true;
  }));
  const inner = (el) => [...el.children].flatMap((c) => (clickable.has(c) ? [c] : inner(c)));
  const tilesOf = (el) => {                  // a list that is clickable as a whole is its items; a link is itself
    const kids = el.tagName === 'A' || el.hasAttribute('onclick') ? [] : inner(el);
    if (kids.length > 1 && kids.every((k) => k.tagName === kids[0].tagName)) return kids.flatMap(tilesOf);
    return kids.length === 1 && kids[0].tagName === 'A' ? kids : [el];
  };
  const together = (a, b, most = 4) => {
    for (let at = a.parentElement, up = 0; at && up < most; at = at.parentElement, up++) if (at.contains(b)) return at;
    return null;
  };
  const looks = [...clickable].filter((el) => {
    for (let at = el.parentElement; at; at = at.parentElement) if (clickable.has(at)) return false;
    return true;
  }).flatMap(tilesOf);
  // "Hacim | 750 ml": a measure that stands alone, without a sign that it can be clicked, tells what the product is. Two side by
  // side are a choice; two that each have a word of their own in front ("Uzunluk 90 cm", "Genişlik 20 cm") are not.
  const isMeasure = (text) => !says('small', text) && (says('measure', (text || '').split(/[:*]/)[0]) || isHead(text));
  const termOf = (el) => {                   // the words before it in its row of a table or list of terms
    const cell = el.closest('td, dd'), prior = cell?.previousElementSibling;
    return prior && (cell.tagName !== 'DD' || prior.tagName === 'DT') && !says('size', prior.innerText) && /\p{L}/u.test(prior.innerText) ? prior : null;
  };
  const lineOf = (el) => {                   // that row or term, if the words name a measure; "Küçük | 250 ml" is one of the choices
    const term = termOf(el);
    return term && isMeasure(term.innerText) ? (term.tagName === 'DT' ? term : term.parentElement) : null;
  };
  const choiceOf = (el) => {                 // "Küçük" before "250 ml"
    const term = says('size', el.innerText) ? termOf(el) : null;
    return term && !isMeasure(term.innerText) && !clickable.has(term) ? term : null;
  };
  const sized = [...looks, ...zone.filter((el) => el.matches(CONTROL))].filter((el) => says('size', words(el)));
  const beside_ = (a, b) => {
    if (a === b || a.contains(b) || b.contains(a) || !together(a, b, 6)) return false;
    if (lineOf(a) && lineOf(b) && lineOf(a) !== lineOf(b)) return false;
    const [first, second] = before(a, b) ? [a, b] : [b, a];
    return !between(first, second).some(isMeasure);
  };
  const told = new Set(looks.filter((el) => bare.has(el) && (says('unit', el.innerText) || lineOf(el)) && !sized.some((o) => beside_(o, el))));
  told.forEach((el) => clickable.delete(el));
  const tiles = looks.filter((el) => !told.has(el));

  const near = (el) => {
    const walk = document.createTreeWalker(body, NodeFilter.SHOW_TEXT), got = [];
    walk.currentNode = el;
    for (let t = walk.previousNode(); t && got.length < 6; t = walk.previousNode()) {
      const p = t.parentElement;
      if (title && (title.contains(p) || before(p, title))) break;
      const text = wordsOf(t);
      if (!text || says('guide', text)) continue;
      if (p.closest('button, select, option, textarea, [role=radio], [role=button]') || p.closest('label')?.control ||
          tiles.some((x) => x !== el && x.contains(p))) break;
      got.push(text);
    }
    return got;
  };

  // The heading right in front of a row, whatever its word is ("Sap", "Kordon"): not a list item, a table cell or a sentence.
  const leadOf = (el) => {
    const walk = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
    walk.currentNode = el;
    for (let t = walk.previousNode(); t; t = walk.previousNode()) {
      const p = t.parentElement;
      if (title && (title.contains(p) || before(p, title))) return '';
      const text = wordsOf(t);
      if (text) return p.closest('li, td, button, select, a, [role=button]') || p.closest('label')?.control ? '' : text;
    }
    return '';
  };

  out.groups = [];
  const rows = [], open = new Map();
  for (const el of document.querySelectorAll('input, button, [role=radio], [role=button]')) {
    const radio = el.tagName === 'INPUT' && el.type === 'radio';
    if (radio ? !(shown(el) || [...(el.labels || [])].some(shown)) : (el.tagName === 'INPUT' || !shown(el))) continue;
    let text = words(el);
    if (radio) {
      const says_ = [...(el.labels || [])].map((l) => clean(l.innerText, 80) || nameOf(l)).join(' ');
      text = clean(says_ || el.getAttribute('aria-label') || el.title || (/^\d*$|^on$/.test(el.value) && !says('size', el.value) ? '' : el.value), 80);
    }
    if (text.length > 80) continue;
    let box = el.parentElement;
    if (radio) {
      const same = [...document.getElementsByName(el.name)].filter((o) => o.form === el.form);
      while (el.name && box.parentElement && !same.every((o) => box.contains(o))) box = box.parentElement;
    } else {
      for (let at = box, up = 0; at && at !== body && up < 3; at = at.parentElement, up++) {
        if (at.querySelectorAll('button, [role=radio], [role=button]').length > 1) { box = at; break; }
      }
    }
    const key = radio && el.name ? `${el.name}` : box;
    let row = open.get(key);
    if (!row || (!radio && between(row.options.at(-1).el, el).some(isHead))) {      // "Renk: [..] Beden: [..]" in one box
      row = {box, first: el, radio, options: []};
      rows.push(row);
      open.set(key, row);
    }
    row.options.push({el, text});
  }
  for (const row of rows) {
    if (out.groups.length >= 80) break;
    const label = headOf(row.box, row.first), around = near(row.first), zoned = inZone(row.first);
    if (!label && !around.length && !zoned) continue;
    out.groups.push({label, near: around, lead: zoned ? leadOf(row.first) : '', zone: zoned, radio: row.radio, tile: false, at: order.get(row.first), other: past(row.first), hint: '',
                     options: row.options.slice(0, 60).map(({el, text}) => ({
      i: keep(el), text, on: row.radio ? el.checked : marked(el, row.box, isOn), off: marked(el, row.box, isOff), href: ''})),
      more: Math.max(0, row.options.length - 60)});
  }

  const lines = [];
  for (const el of tiles) {
    const last = lines.at(-1)?.at(-1);
    if (last && together(last, el, bare.has(last) && bare.has(el) ? 6 : 4) && !between(last, el).some(isHead)) lines.at(-1).push(el);
    else lines.push([el]);
  }
  lines.forEach((line, n) => {
    if (out.groups.length >= 120) return;
    let box = line[0].parentElement;
    while (box.parentElement && box !== body && !(line.every((t) => box.contains(t)) && box.children.length > 1)) box = box.parentElement;
    // The one that is chosen is often no link: it stands among the others as plain text or a picture.
    const unit = [...box.children].find((c) => c.contains(line[0])), prior = lines[n - 1]?.at(-1), next = lines[n + 1]?.[0];
    const still = [...box.children].filter((c) => zone.includes(c) && !line.some((t) => c.contains(t)) && shown(c) &&
      !c.matches(CONTROL) && !c.querySelector(CONTROL) && (!prior || (before(prior, c) && !c.contains(prior))) && (!next || (before(c, next) && !c.contains(next))) &&
      (c.tagName === unit?.tagName || isOn(c) || c.matches('img') || c.querySelector('img') || says('size', nameOf(c))) &&
      !isHead(nameOf(c)) && !says('guide', nameOf(c)));
    const on = line.some((t) => marked(t, box, isOn)), free = still.filter((c) => !isOff(c));
    const options = [...line, ...still].sort((a, b) => order.get(a) - order.get(b)).slice(0, 60).map((el) => ({
      i: keep(el), text: nameOf(el), lead: clean(choiceOf(el)?.innerText, 40), on: marked(el, box, isOn) || (!on && free.length === 1 && free[0] === el), off: marked(el, box, isOff),
      href: el.tagName === 'A' && /^https?:/.test(el.href) ? el.href : ''}));
    const hint = [line[0], box, box.parentElement].map((e) => `${e?.getAttribute('class') || ''} ${e?.id || ''}`).join(' ');
    out.groups.push({label: '', near: near(choiceOf(line[0]) || line[0]), lead: '', zone: true, radio: false, tile: true, at: order.get(line[0]), other: false, hint: clean(hint, 200), options,
                     more: Math.max(0, line.length + still.length - 60)});
  });

  // Words like "Beden" or "3 renk seçeneği" in the product's own part, and what stands right after them ("Renk: Siyah");
  // `told`: a sentence explains it; `beside`: something to click or fill in comes next; `shut`: it is the lid of a closed 'list',
  // or of a closed 'part' with something to click in it.
  out.signs = [];
  if (say.title && zone.length) {
    const inside = new Set(zone), walk = document.createTreeWalker(body, NodeFilter.SHOW_TEXT);
    for (let t = walk.nextNode(); t && out.signs.length < 80; t = walk.nextNode()) {
      const p = t.parentElement, own = wordsOf(t);
      if (!own || !inside.has(p) || p.closest('option') || p.closest('label')?.control || !(isHead(own) || says('ask', own) || says('guide', own))) continue;
      const box = p.closest('tr, li, dl, p, div, section') || p, next = p.closest('h1, h2, h3, h4, h5, h6, dt')?.nextElementSibling;
      const all = document.createTreeWalker(body, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
      let value = '', beside = false;
      all.currentNode = t;
      for (let e = all.nextNode(); e; e = all.nextNode()) {
        if (e.nodeType === Node.ELEMENT_NODE) {
          if (e.matches('input:not([type=hidden]), select, textarea, button, canvas, [role=radio], [role=button]') || clickable.has(e)) { beside = true; break; }
          if (e.matches('img, svg, picture')) break;
        } else if (wordsOf(e)) {
          if (next?.contains(e)) value = clean(next.innerText, 400);
          else if (box.contains(e) || (says('measure', own.split(/[:*]/)[0]) && [...told].some((x) => x.contains(e)))) value = wordsOf(e);
          break;
        }
      }
      const lid = p.closest('[aria-expanded=false]'), part = p.closest('summary')?.parentElement;
      const under = lid ? document.getElementById(lid.getAttribute('aria-controls') || '') || lid.nextElementSibling : part?.matches('details:not([open])') ? part : null;
      const shut = lid?.matches('[aria-haspopup]:not([aria-haspopup=false]), [role=combobox]') ? 'list' :
        [...(under?.querySelectorAll(`${CONTROL}, a[href], [role=option], [onclick], [tabindex]:not([tabindex="-1"]), li + li`) || [])].some((c) => !c.closest('summary') && !lid?.contains(c)) ? 'part' : '';
      out.signs.push({text: clean(p.closest('button, a')?.innerText || t.data, 80), value: clean(value, 60), beside, shut,
                      told: fold(value).split(' ').length > 4 && !says('ask', value)});
    }
  }

  // Parts of the product's place this script cannot read, or only as text: a frame, a component with its own hidden tree.
  out.hidden = [];
  for (const el of zone) {
    if (out.hidden.length >= 12 || !shown(el)) continue;
    const box = el.getBoundingClientRect();
    if (box.width < 40 || box.height < 16) continue;
    let inner = null;
    if (el.tagName === 'IFRAME') {
      if (says('elsewhere', el.src.replace(/[^a-z0-9]+/gi, ' '))) continue;
      try { inner = el.contentDocument?.body?.innerText ?? null; } catch { inner = null; }
    } else if (el.shadowRoot) {
      inner = [...el.shadowRoot.children].filter((c) => !/^(?:STYLE|SCRIPT|LINK)$/.test(c.tagName)).map((c) => c.innerText || '').join('\n');
    } else if (!el.tagName.includes('-') || el.children.length || clean(el.innerText)) continue;
    out.hidden.push({tag: el.tagName.toLowerCase(), text: inner === null ? null : inner.slice(0, 2000)});
  }

  if (arg.cards) {   // search results: from each price up to the smallest box that also holds the product's link
    const seen = new Map();
    const isPrice = (el) => {
      const t = (el.textContent || '').trim();
      if (!t || t.length > 40 || !/\d/.test(t)) return false;
      if (PRICE.test(t)) return ![...el.children].some((c) => PRICE.test(c.textContent || ''));
      return /price|fiyat/i.test(`${el.className} ${el.getAttribute('itemprop') || ''}`) && /^\D{0,3}\d[\d.,]*\D{0,3}$/.test(t);
    };
    for (const el of body.querySelectorAll('*')) {
      if (seen.size >= 40) break;
      if (['SCRIPT', 'STYLE', 'OPTION'].includes(el.tagName) || !isPrice(el) || !shown(el)) continue;
      const old = !!el.closest('del, s, [class*=old i], [class*=eski i], [class*=strike i]') ||
        getComputedStyle(el).textDecorationLine.includes('line-through');
      for (let box = el, up = 0; box && box !== body && up < 9; box = box.parentElement, up++) {
        const links = [...box.querySelectorAll('a[href]'), ...(box.tagName === 'A' ? [box] : [])]
          .filter((a) => a.origin === location.origin && !/^#|javascript:/.test(a.getAttribute('href')) &&
                         a.pathname + a.search !== location.pathname + location.search);
        const named = links.map((a) => ({url: a.href.split('#')[0], name: clean(
          a.querySelector('h1,h2,h3,h4,[class*=name i],[class*=title i],[class*=baslik i]')?.innerText || a.title ||
          a.querySelector('img[alt]')?.alt || a.innerText)}))
          .filter((a) => /\p{L}{3}/u.test(a.name) && !PRICE.test(a.name) && !/sepet|cart|favori|karşılaştır|incele|detay/i.test(a.name));
        if (!named.length) continue;
        const urls = new Set(named.map((a) => a.url));
        if (urls.size > 1 && box.querySelectorAll('a[href]').length > 12) break;   // a whole list, not one product
        const best = named.reduce((a, b) => (b.name.length > a.name.length ? b : a));
        const card = seen.get(best.url) || {name: best.name, url: best.url, prices: []};
        if (!old) card.prices.push(clean(el.textContent, 40));
        seen.set(best.url, card);
        break;
      }
    }
    out.cards = [...seen.values()].filter((c) => c.prices.length);
  }
  return out;
}
