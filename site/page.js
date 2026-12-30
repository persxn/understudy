(() => {
'use strict';
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const root = document.documentElement, DATA = JSON.parse($('#data').textContent);
const store = { get(k) { try { return JSON.parse(localStorage.getItem('us:' + k)); } catch { return null; } }, set(k, v) { try { localStorage.setItem('us:' + k, typeof v === 'string' ? v : JSON.stringify(v)); } catch {} } };
/* What the reader did, as one list that only grows. The app, 'us reader' and this page share it; docs/contract.md holds the contract. */
const log = (() => {
  const heard = [], all = () => { const a = store.get('log'); return Array.isArray(a) ? a : []; }, tell = () => heard.forEach((f) => { try { f(all()); } catch (e) { console.error(e); } });
  const merge = (more) => { const a = all(), have = new Set(a.map((x) => x.i)), add = more.filter((x) => x && typeof x.i === 'string' && typeof x.ref === 'string' && Number.isFinite(x.t) && ['read', 'card', 'task', 'undo'].includes(x.k) && !have.has(x.i)); if (add.length) { store.set('log', [...a, ...add].sort((x, y) => x.t - y.t)); tell(); } return add.length; };
  addEventListener('storage', (e) => { if (e.key === 'us:log') tell(); });
  return { all, merge, on: (f) => { heard.push(f); }, add: (x) => { const e = { i: Math.random().toString(36).slice(2, 10) + Date.now().toString(36), t: Math.round(Date.now() / 1000), ...x }; merge([e]); return e; } };
})();
window.understudy = { log, toast: null, open: null, go: (h) => { if (h.startsWith('#')) location.hash = h.slice(1); else location.href = h; } };
{ const m = /[#&]log=([^&]+)/.exec(location.hash); if (m) { try { log.merge(JSON.parse(decodeURIComponent(escape(atob(m[1].replace(/-/g, '+').replace(/_/g, '/')))))); } catch {} history.replaceState(null, '', location.pathname + location.search); } } // a page opened from disk may not see what its neighbour stored
const el = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstChild; };
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

/* maths: drawn when its page is first shown */
function maths(r) {
  if (!window.katex) return;
  for (const s of $$('.tex:not(.ok)', r)) {
    const t = s.textContent;
    katex.render(t, s, { displayMode: s.classList.contains('big'), throwOnError: false, strict: false, trust: (c) => c.command === '\\htmlClass' });
    s.classList.add('ok');
  }
}

/* players: Back, Next, All steps; arrow keys work while the player has focus */
function player(p) {
  const fr = $$('.frame', p); let at = 0;
  const bar = el('<div class="ctl"><button class="btn" data-d="-1">Back</button><button class="btn go" data-run>Play</button><button class="btn" data-d="1">Next</button><button class="btn" data-all aria-pressed="false">All steps</button><span class="at" aria-live="polite"></span></div>');
  p.append(bar); p.tabIndex = 0; p.setAttribute('role', 'group'); p.setAttribute('aria-label', $('.pl-title', p).textContent + ': step through with the arrow keys');
  const show = (n, go) => {
    at = Math.max(0, Math.min(fr.length - 1, n));
    fr.forEach((f, i) => { f.classList.toggle('now', i === at); f.classList.toggle('past', i < at); f.classList.toggle('later', i > at); f.classList.toggle('go', !!go && i === at); });
    $('.at', bar).textContent = `Step ${at + 1} of ${fr.length}`;
    $('[data-d="-1"]', bar).disabled = at === 0; $('[data-d="1"]', bar).disabled = at === fr.length - 1;
  };
  // Play turns the pages by itself, and leaves time to read each one
  let clock = 0; const runb = $('[data-run]', bar), halt = () => { clearTimeout(clock); clock = 0; runb.textContent = 'Play'; };
  const roll = () => { clock = setTimeout(() => { show(at + 1, true); if (at < fr.length - 1) roll(); else halt(); }, Math.max(1500, Math.min(8000, 700 + $('.say', fr[at]).textContent.split(/\s+/).length * 270))); runb.textContent = 'Pause'; };
  addEventListener('hashchange', halt);
  bar.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; const was = clock; halt();
    if ('run' in b.dataset) { if (was) return; p.classList.remove('all'); $('[data-all]', bar).textContent = 'All steps'; if (at === fr.length - 1) show(0, true); roll(); }
    else if ('all' in b.dataset) { const on = p.classList.toggle('all'); b.setAttribute('aria-pressed', on); b.textContent = on ? 'One at a time' : 'All steps'; }
    else { p.classList.remove('all'); $('[data-all]', bar).textContent = 'All steps'; show(at + +b.dataset.d, true); } };
  p.addEventListener('keydown', (e) => { if (e.target.tagName === 'INPUT') return; const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) { e.preventDefault(); halt(); show(at + d, true); } });
  show(0);
}

/* try your own values */
const M = Math, FN = { sin: M.sin, cos: M.cos, tan: M.tan, exp: M.exp, log: M.log, log2: M.log2, sqrt: M.sqrt, tanh: M.tanh, pi: M.PI, e: M.E, floor: M.floor, ceil: M.ceil, abs: M.abs, max: M.max, min: M.min };
const num = (v) => String(+v.toPrecision(6)).replace('-', '\u2212');
function subnet(a, p) {
  const o = a.split('.').map(Number); p = Number(p);
  if (o.length !== 4 || o.some((x) => !Number.isInteger(x) || x < 0 || x > 255)) throw Error('An IPv4 address is four numbers from 0 to 255, such as 192.168.10.70.');
  if (!Number.isInteger(p) || p < 0 || p > 32) throw Error('The prefix is a whole number from 0 to 32.');
  const n = o.reduce((s, x) => s * 256 + x, 0), size = 2 ** (32 - p), net = Math.floor(n / size) * size, end = net + size - 1, mask = 2 ** 32 - size;
  const ip = (v) => [24, 16, 8, 0].map((s) => Math.floor(v / 2 ** s) % 256).join('.'), bits = (v) => ip(v).split('.').map((x) => (+x).toString(2).padStart(8, '0')).join('.');
  return [bits(n), ip(mask), bits(mask), ip(net), ip(end), ip(p < 31 ? net + 1 : net), ip(p < 31 ? end - 1 : end), String(p < 31 ? size - 2 : size)];
}
function tryIt(f) {
  const d = JSON.parse(f.dataset.try), ins = $$('input', f), out = $$('.val', f), bad = $('.bad', f);
  const go = () => { try {
      let v;
      if (d.kind === 'subnet') v = subnet(ins[0].value.trim(), ins[1].value);
      else { const env = {}; for (const i of ins) { if (i.value === '' || !isFinite(+i.value)) throw Error('Type a number in every box.'); env[i.name] = +i.value; }
        v = d.steps.map((s) => { const all = { ...FN, ...env }, r = Function(...Object.keys(all), 'return ' + s.is)(...Object.values(all)); if (!isFinite(r)) throw Error(`${s.name} has no value for these inputs.`); env[s.name] = r; return num(r); }); }
      v.forEach((x, i) => { out[i].textContent = x; }); bad.textContent = '';
    } catch (e) { bad.textContent = e.message; } };
  ins.forEach((i) => i.addEventListener('input', go));
}

function cards(ol) {
  const cs = $$('.card', ol); let at = 0;
  const bar = el('<div class="ctl"><button class="btn" data-d="-1">Back</button><button class="btn go" data-flip>Turn</button><button class="btn" data-d="1">Next</button><span class="at" aria-live="polite"></span></div>'); ol.after(bar);
  const show = (n) => { at = (n + cs.length) % cs.length; cs.forEach((c, i) => { c.classList.toggle('now', i === at); c.classList.remove('up'); }); $('.at', bar).textContent = `Card ${at + 1} of ${cs.length}`; };
  bar.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; if ('flip' in b.dataset) cs[at].classList.toggle('up'); else show(at + +b.dataset.d); };
  ol.onclick = () => cs[at].classList.toggle('up'); show(0);
}

/* A project: the reader plans first; milestones are hints that open one after another. */
function project(box) {
  const ref = box.dataset.project, ms = $$('.q', box), kept = store.get('plan:' + ref) || {};
  const save = () => store.set('plan:' + ref, kept), head = $$('h2', box).find((h) => /plan/i.test(h.textContent));
  const pad = el('<div class="planpad noprint"><label>My plan<textarea rows="7" placeholder="What comes in, what goes out, which parts, in which order"></textarea></label><label>My first test, worked out on paper<textarea rows="4" placeholder="This input should give this result"></textarea></label></div>'), [plan, test] = $$('textarea', pad);
  plan.value = kept.plan || ''; test.value = kept.test || ''; if (head) { let at = head; while (at.nextElementSibling && !at.nextElementSibling.matches('h2')) at = at.nextElementSibling; at.after(pad); }
  const ready = () => plan.value.trim().length > 30 && test.value.trim().length > 5;
  const show = () => ms.forEach((q, i) => { const a = q.nextElementSibling, shut = i >= (kept.open || 0); q.classList.toggle('shut', shut); if (a && a.matches('details')) a.hidden = shut; const lock = $('.lock', q); if (lock) { lock.hidden = !shut; $('button', lock).disabled = i > (kept.open || 0) || !ready(); $('span', lock).textContent = i > (kept.open || 0) ? 'Opens after the one before.' : ready() ? 'Try alone first. Stuck?' : 'Write your plan and your first test above. Then this can open.'; } });
  ms.forEach((q, i) => { const lock = el(`<p class="lock noprint"><button type="button" class="btn">Open milestone ${i + 1}</button><span></span></p>`); q.append(lock); $('button', lock).onclick = () => { kept.open = i + 1; save(); show(); }; });
  pad.oninput = () => { kept.plan = plan.value; kept.test = test.value; save(); show(); }; show();
  const end = el('<p class="acts noprint"><button type="button" class="btn go">My project is finished</button></p>'), b = $('button', end), done = () => log.all().some((x) => x.ref === ref); box.append(end);
  const mark = () => { if (done()) { b.textContent = 'Finished'; b.disabled = true; } }; mark();
  b.onclick = () => { log.add({ k: 'task', ref, r: 3 }); mark(); if (window.understudy.toast) window.understudy.toast('Finished. Show it to someone.'); };
}
/* The reader commits before looking: the next figure or output, the paragraph that explains it and a rule straight after it stay covered until then.
   For a topic that confuses beginners (data-hard) everything up to the next heading waits. */
function guess(s) {
  const next = s.nextElementSibling, after = next && next.nextElementSibling, hide = [next, after && after.matches('p') ? after : null].filter(Boolean), said = $('.said', s), opts = $$('.opts button', s), peek = $('.peek', s), right = +s.dataset.right;
  const rest = []; let x = hide[hide.length - 1]; while (x && (x = x.nextElementSibling) && !x.matches('h1,h2,h3,.predict') && (s.dataset.hard || x.matches('.define,.mistake'))) rest.push(x);
  hide.forEach((x) => { x.classList.add('veiled'); x.inert = true; }); rest.forEach((x) => x.classList.add('unguessed'));
  const open = () => { hide.forEach((x) => { x.classList.remove('veiled'); x.inert = false; }); rest.forEach((x) => x.classList.remove('unguessed')); peek.remove(); said.hidden = false; opts.forEach((b) => { b.disabled = true; }); opts[right].classList.add('right'); if (next && next.matches('.codebox,.screen')) fit(s.closest('article')); };
  opts.forEach((b, i) => { b.onclick = () => { b.classList.add('mine'); s.classList.add(i === right ? 'hit' : 'miss'); said.prepend(el(`<b class="verdict">${i === right ? 'Yes.' : 'Not this time.'}</b>`)); open(); }; });
  peek.onclick = open;
}
/* After an answer has been opened: how did it go? */
function went(q) {
  const a = q.nextElementSibling; if (!a || !a.matches('details.ans')) return;
  const bar = el('<p class="went noprint" hidden><span>How did it go?</span><button class="btn" data-r="3">Solved</button><button class="btn" data-r="2">With the hint</button><button class="btn" data-r="1">Not yet</button></p>'); $('div', a).append(bar);
  const show = () => { const off = new Set(), mine = log.all(); mine.forEach((x) => { if (x.k === 'undo') off.add(x.ref); }); const last = mine.filter((x) => x.k === 'task' && x.ref === q.dataset.ref && !off.has(x.i)).pop(); $$('button', bar).forEach((b) => b.setAttribute('aria-pressed', !!last && +b.dataset.r === last.r)); q.classList.toggle('solved', !!last && last.r > 1); };
  if (!$('.hint', q)) $('[data-r="2"]', bar).textContent = 'With help';
  a.addEventListener('toggle', () => { if (a.open) bar.hidden = false; }); show(); log.on(show);
  bar.onclick = (e) => { const b = e.target.closest('button'); if (!b) return; const x = log.add({ k: 'task', ref: q.dataset.ref, r: +b.dataset.r }); const t = window.understudy.toast; if (t) t(+b.dataset.r > 1 ? 'Noted. It comes back later.' : 'Noted. It comes back tomorrow.', { undo: () => log.add({ k: 'undo', ref: x.i }) }); };
}

/* each term is explained again where it first appears on a page */
let tip, arts = [];
const hideTip = () => { if (tip) { tip.remove(); tip = null; } };
function terms(art, chapter) {
  const g = {}; for (const c of DATA.chapters) { Object.assign(g, DATA.gloss[c.id]); if (c.id === chapter) break; }
  const here = new Set($$('.define', art).map((d) => d.id.slice(2)));
  const list = Object.entries(g).filter(([id]) => !here.has(id)).flatMap(([id, t]) => [t.name, ...t.words].map((w) => [w.replace(/[`*$]/g, ''), id])).filter(([w]) => /^[A-Za-z][\w -]{2,}$/.test(w) && !/^(blocks?|runs?|examples?|steps?|moves?|lines?|points?|numbers?|answers?|rules?|tables?|units?|states?|match|pairs?|lists?|sets?)$/i.test(w)).sort((a, b) => b[0].length - a[0].length);
  if (!list.length) return;
  const re = new RegExp('\\b(' + list.map(([w]) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')\\b', 'i'), caps = (w) => /^[A-Z]{2,}s?$/.test(w), by = new Map(list.map(([w, id]) => [w.toLowerCase(), [id, w]])), used = new Set();
  const walk = document.createTreeWalker(art, NodeFilter.SHOW_TEXT, (n) => n.parentElement.closest('code,pre,a,h1,h2,h3,h4,svg,.tex,.words,summary,button,.pl-title,.ins,.vars,.deck,.screen>b,.codebox>b') ? 2 : 1), nodes = [];
  while (walk.nextNode()) nodes.push(walk.currentNode);
  for (let n of nodes) { let m; while (n && (m = re.exec(n.data))) { const [id, w] = by.get(m[1].toLowerCase()), rest = n.splitText(m.index), after = rest.splitText(m[1].length);
      if (!used.has(id) && !(caps(w) && m[1] !== w)) { used.add(id); const s = el(`<span class="term" tabindex="0" role="button" data-t="${esc(id)}"></span>`); rest.replaceWith(s); s.append(rest); } n = after; } }
  const open = (s) => { hideTip(); const t = g[s.dataset.t]; tip = el(`<div class="tip" role="tooltip"><b>${esc(t.name.replace(/[`*]/g, ''))}</b>${t.html}</div>`); document.body.append(tip); maths(tip);
    const r = s.getBoundingClientRect(); tip.style.left = Math.max(12, Math.min(r.left, innerWidth - tip.offsetWidth - 12)) + scrollX + 'px'; tip.style.top = r.bottom + 8 + scrollY + 'px'; };
  art.addEventListener('mouseover', (e) => { const s = e.target.closest('.term'); if (s) open(s); }); art.addEventListener('mouseout', (e) => { if (e.target.closest('.term')) hideTip(); });
  art.addEventListener('focusin', (e) => { const s = e.target.closest('.term'); if (s) open(s); }); art.addEventListener('focusout', hideTip); art.addEventListener('click', (e) => { const s = e.target.closest('.term'); if (s) open(s); });
}

/* On a phone a map is a list: tap a line and it opens in place, and the lines it rests on light up. */
function maplist(box, rows, choose) { // rows: [key, number, name, small words]
  const ol = el(`<ol class="maplist">${rows.map(([k, n, t, w]) => `<li data-k="${esc(k)}"><button type="button" aria-expanded="false"><i>${n}</i><span>${t}</span><small>${w}</small></button></li>`).join('')}</ol>`), pick = $('.pick', box), home = pick.nextSibling;
  $('.stage', box).after(ol);
  ol.onclick = (e) => { const li = e.target.closest('li'); if (!li || !e.target.closest('button')) return; const shut = li.contains(pick) && box.classList.contains('on');
    $$('li', ol).forEach((x) => { x.classList.remove('self', 'need'); $('button', x).setAttribute('aria-expanded', false); });
    if (shut) { box.classList.remove('on'); $$('.self,.need', box).forEach((x) => x.classList.remove('self', 'need')); pick.innerHTML = ''; box.insertBefore(pick, home); return; }
    const need = choose(li.dataset.k); li.append(pick); li.classList.add('self'); $('button', li).setAttribute('aria-expanded', true); need.forEach((k) => { const x = $(`[data-k="${CSS.escape(k)}"]`, ol); if (x) x.classList.add('need'); }); };
}
/* what needs what */
function map(box, chapters, nodes, href) {
  const pick = $('.pick', box), byId = Object.fromEntries(chapters.map((c) => [c.id, c]));
  const link = (id) => byId[id].written ? `<a href="${href(id)}">${esc(byId[id].title)}</a>` : `${esc(byId[id].title)} (planned)`;
  const choose = (id) => {
    const c = byId[id], need = new Set(c.needs), i = chapters.indexOf(c), skip = chapters.slice(0, i).filter((x) => !need.has(x.id));
    box.classList.add('on');
    $$('.node', box).forEach((n) => { const k = nodes[n.dataset.id]; n.classList.toggle('self', k === id); n.classList.toggle('need', need.has(k)); n.setAttribute('aria-pressed', k === id); });
    $$('.link', box).forEach((l) => l.classList.toggle('need', (need.has(nodes[l.dataset.b]) || nodes[l.dataset.b] === id) && need.has(nodes[l.dataset.a])));
    pick.innerHTML = `<h3>${esc(c.title)}</h3>${c.can.length ? `<p>You will be able to: ${c.can.join('; ')}.</p>` : ''}<p><b class="g">Read first</b> ${c.needs.length ? c.needs.map(link).join(' → ') : 'nothing, you can start here'}</p>${skip.length ? `<p><b class="s">You can skip</b> ${skip.map((x) => link(x.id)).join(', ')}</p>` : ''}${c.written ? `<p><a class="btn go" href="${href(id)}">Read this chapter</a></p>` : '<p>This chapter is planned, not written yet.</p>'}`;
    return c.needs;
  };
  maplist(box, chapters.map((c, i) => [c.id, i + 1, esc(c.title), c.written ? '' : 'planned']), choose);
  $$('.node', box).forEach((n) => { const id = nodes[n.dataset.id]; n.classList.toggle('plan', !byId[id].written); n.setAttribute('tabindex', 0); n.setAttribute('role', 'button'); n.setAttribute('aria-label', byId[id].title); n.onclick = () => choose(id); n.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(id); } }; });
}

function bar(html) { $('#bar').innerHTML = html; }

/* Small screens: a figure is never shrunk until its words cannot be read. It keeps four fifths of its size and slides sideways. Long commands wrap; long code says that it goes on. */
function fit(art) {
  for (const s of $$('.draw svg.fig, .pic svg.fig:not(.live), .stage svg.fig', art)) { const box = s.parentNode, least = Math.min(14, ...$$('text', s).map((t) => +t.getAttribute('font-size') || 14)), w = +s.getAttribute('width') * Math.min(1, innerWidth <= 640 ? Math.max(.7, 9.1 / least) : Math.max(.82, 9.2 / least)), small = box.clientWidth && box.clientWidth < w - 2; s.style.width = small ? w + 'px' : ''; s.style.maxWidth = small ? 'none' : ''; box.classList.toggle('slides', !!small); }
  for (const p of $$('.codebox pre', art)) if (p.clientWidth) p.parentNode.classList.toggle('goes-on', p.scrollWidth > p.clientWidth + 4);
}
function ready(art) { if (art.dataset.ok) return; art._raw = art.innerHTML; art.dataset.ok = 1; maths(art); $$('[data-player]', art).forEach(player); $$('[data-try]', art).forEach(tryIt); $$('[data-cards]', art).forEach(cards); $$('.q[data-ref]', art).forEach(went); $$('.predict', art).forEach(guess); $$('.project', art).forEach(project); $$('[data-play]', art).forEach((f) => Play.play(f)); $$('[data-scene]', art).forEach((f) => Play.film(f));
  $$('.codebox:not(.beside)>b:not(:empty)', art).forEach((b) => { const k = el('<button class="copy" type="button">Copy</button>'); b.append(k); k.onclick = async () => { const t = $('pre', b.parentNode).textContent; try { await navigator.clipboard.writeText(t); } catch { const a = el('<textarea></textarea>'); a.value = t; document.body.append(a); a.select(); document.execCommand('copy'); a.remove(); } k.textContent = 'Copied'; k.classList.add('ok'); setTimeout(() => { k.textContent = 'Copy'; k.classList.remove('ok'); }, 1500); }; });
  fit(art); new ResizeObserver(() => fit(art)).observe(art);
  $$('.draw svg', art).forEach((s) => { s.style.cursor = 'zoom-in'; s.onclick = () => { const d = el('<dialog class="big"><form method="dialog"><button class="btn">Close</button></form></dialog>'); d.append(s.cloneNode(true)); document.body.append(d); d.showModal(); d.onclose = () => d.remove(); d.onclick = (e) => { if (e.target === d) d.close(); }; }; }); }

/* ---- paper: one print view, used by the Print button, by Ctrl+P and by the PDF builder ---- */
const PAGE = { w: 178, h: 262 }, MM = 96 / 25.4; // the text area of A4 inside the margins set in the style sheet
const raw = (a) => a.dataset.ok ? a._raw : a.innerHTML;
let put = null, held = false; // held: the PDF builder prints twice, so the view must stay

/* Work out every page break here, so that nothing is split badly and no error builds up over a long chapter.
   A figure that would jump to the next page and leave a hole is made a little smaller instead. */
const WHOLE = '.draw,.define,.q,.try,.can,.mistake,.short,.frame,.panel,.words dl>div,tr,svg,.tex.big,pre,.norun,.vars,.ins,.thread,.beside .row,.graphs,.live-tex,.res,.goal,.stills>li,.cases>li,.keys,.keys2,.keep,.bits,.desk,.traced .pic', TITLE = 'h1,h2,h3,h4,.file>summary,.pl-title,.codebox>b,.screen>b,header';
function atoms(e, out = []) {
  for (const c of e.children) {
    if (getComputedStyle(c).display === 'none' || !c.getClientRects().length) continue;
    if (c.matches(WHOLE) && !c.classList.contains('long') || c.matches(TITLE) || c.matches('p,li') || ![...c.children].some((x) => /block|grid|flex|table|list/.test(getComputedStyle(x).display))) out.push(c); else atoms(c, out);
  }
  return out;
}
// What is drawn again at the top of the next page: the edges of the boxes that go on, and the heading row of a table.
function again(e) {
  let h = 0;
  for (let up = e.parentElement; up && !up.matches('.sheetset'); up = up.parentElement) { const s = getComputedStyle(up); h += parseFloat(s.borderTopWidth) + parseFloat(s.paddingTop); }
  const head = e.closest('tbody') && $('thead', e.closest('table'));
  return h + (head ? head.getBoundingClientRect().height : 0);
}
function pack(paper) {
  const P = PAGE.h * MM - 22, SMALLEST = 0.55, TALL = DATA.compact ? 0.25 : 0.42;
  for (const x of $$('.pushed,.runs', paper)) x.classList.remove('pushed', 'runs');
  for (const p of $$('.pic,.try', paper)) { const inner = $('table,svg', p); if (inner && inner.scrollWidth > p.clientWidth + 1) inner.style.zoom = Math.max(0.5, (p.clientWidth - 2) / inner.scrollWidth); }
  for (const v of $$('.draw svg.fig', paper)) if (v.getBoundingClientRect().height > P * TALL) v.style.height = P * TALL + 'px';
  for (const q of $$('.q,.mistake', paper)) q.classList.toggle('long', q.getBoundingClientRect().height > P * 0.3); // a long question may run over
  if (DATA.compact) for (const s of $$('.sheet', paper)) { // one page of its own, a little smaller if it must be
    s.closest('.sheetset').classList.add('fresh', 'whole');
    for (let z = 1; z >= 0.7 && s.getBoundingClientRect().height > P - 10; z -= 0.03) s.style.zoom = z;
  }
  const runs = [];
  for (const sec of $$('.sheetset', paper)) { if (sec.classList.contains('fresh') || !runs.length) runs.push([]); if (!sec.matches('.whole')) runs[runs.length - 1].push(sec); }
  for (const run of runs.filter((r) => r.length)) {
    let base = run[0].getBoundingClientRect().top, held = null, last = null;
    for (const a of run.flatMap((sec) => atoms(sec))) {
      let r = a.getBoundingClientRect();
      const top = held ? held.getBoundingClientRect().top : r.top; // a title stays with what follows it
      if (a.matches(TITLE) && r.bottom - base <= P) { held = held || a; continue; }
      const svg = a.matches('.draw') && $('svg.fig', a), over = r.bottom - base - P;
      if (over > 0 && svg) { const h = svg.getBoundingClientRect().height; if ((h - over) / h >= SMALLEST) { svg.style.height = h - over - 1 + 'px'; r = a.getBoundingClientRect(); } }
      if (r.bottom - base > P && a.matches('.cases>li,.stills>li')) { // cases side by side: the whole row a little smaller
        const row = [...a.parentNode.children].filter((x) => Math.abs(x.getBoundingClientRect().top - r.top) < 2), low = Math.max(...row.map((x) => x.getBoundingClientRect().bottom)), pics = row.flatMap((x) => $$('svg.fig', x)), h = Math.max(...pics.map((v) => v.getBoundingClientRect().height)), k = (h - (low - base - P) - 2) / h;
        if (k >= SMALLEST && k < 1) { for (const v of pics) v.style.height = v.getBoundingClientRect().height * k + 'px'; r = a.getBoundingClientRect(); }
      }
      if (r.bottom - base > P) {
        const line = parseFloat(getComputedStyle(a).lineHeight) || 20, fit = Math.floor((P - (r.top - base)) / line), all = Math.round(r.height / line);
        const pre = a.matches('pre'), pad = pre ? parseFloat(getComputedStyle(a).paddingTop) : 0, room = Math.floor((P - (r.top - base) - pad) / line), lines = Math.round((r.height - 2 * pad) / line);
        if (a.matches('p') && fit >= 3 && all - fit >= 3) base = r.top + fit * line - again(a); // the paragraph runs over by itself
        else if (pre && lines >= 6 && room >= 3 && (r.height > P || top - base < P * 0.92)) { // a longer program or output runs over too, with at least three lines on each page
          let left = lines - Math.min(room, lines - 3);
          const page = Math.floor((P - again(a)) / line);
          while (left > page) left -= Math.min(page, left - 3);
          for (let up = a; up && !up.matches('.sheetset'); up = up.parentElement) up.classList.add('runs');
          base = r.bottom - pad - left * line - again(a);
        }
        else if (r.height > P) base = r.bottom - ((r.bottom - top) % P);
        else {
          let at = held || a; // a box that has only its title on this page moves as a whole
          for (let up = at.parentElement; up && !up.matches('.sheetset') && up.getBoundingClientRect().height && Math.abs(atoms(up)[0].getBoundingClientRect().top - at.getBoundingClientRect().top) < 2; up = up.parentElement) at = up;
          const q = at.closest('.q'), part = q && at.getBoundingClientRect().top - q.getBoundingClientRect().top;
          if (q && part < P * 0.25 && q.getBoundingClientRect().height <= P && q.getBoundingClientRect().top - base > P * 0.3) at = q.previousElementSibling && q.previousElementSibling.matches('h1,h2,h3,h4') ? q.previousElementSibling : q; // no frame with one line of text and a hole below it; its heading goes along
          const files = at.closest('.files');
          if (files && $('.file', files).contains(at)) at = files; // a heading and its sentence go with the first program
          const play = at.closest('.play'), high = play && play.getBoundingClientRect().height;
          if (play && high <= P * 0.6) at = play; // a calculator stays in one piece
          if (last && at.matches('.frame') && Math.abs(at.getBoundingClientRect().top - last.getBoundingClientRect().top) < 2) at = last;
          at.classList.add('pushed'); base = at.getBoundingClientRect().top - again(at);
        }
      }
      held = null; last = a;
    }
  }
}

/* On paper a program's trace is one listing and one table, not the listing again for every step. */
function traceTable(p) {
  const f = $$('.frame', p), rows = f.map((x, i) => {
    const at = $('.ln.on i', x), out = $('.screen pre', x).textContent.trim(), before = i ? $('.screen pre', f[i - 1]).textContent.trim() : '';
    const vars = $$('.vars span', x).map((v) => `<span class="${v.className}"><i>${esc($('i', v).textContent)}</i>${esc(v.textContent.slice($('i', v).textContent.length))}</span>`).join('');
    const mem = $('.mem', x), was = i && $('.mem', f[i - 1]), same = mem && was && was.textContent === mem.textContent && $('svg', was).getAttribute('aria-label') === $('svg', mem).getAttribute('aria-label');
    return `<tr><td>${at ? at.textContent : 'end'}</td><td>${mem ? (same ? 'as before' : mem.outerHTML) : `<div class="vars">${vars || '&nbsp;'}</div>`}</td><td>${$('.say', x).innerHTML}${out !== before ? `<div class="shown">Shows <code>${esc(out.slice(before.length).trim())}</code></div>` : ''}</td></tr>`; });
  const list = $('pre.code', f[0]).cloneNode(true); $$('.on', list).forEach((l) => l.classList.remove('on'));
  $('.frames', p).replaceWith(el(`<div class="traced">${list.outerHTML}<table><thead><tr><th>Line to run</th><th>Values just before it</th><th>What happens</th></tr></thead><tbody>${rows.join('')}</tbody></table></div>`));
}
/* A table that only ever fills in is printed once, full, with its steps listed under it. */
function filledTable(p) {
  const f = $$('.frame', p), grids = f.map((x) => $$('.pic tbody tr', x).map((r) => $$('td', r).map((c) => c.textContent.trim())));
  if (!f.length || grids.some((g) => !g.length)) return;
  const end = grids[grids.length - 1], blank = (v) => !v || v === '?';
  if (grids.some((g) => g.some((r, i) => r.some((v, k) => !blank(v) && v !== (end[i] || [])[k])))) return;
  const t = $('.pic table', f[f.length - 1]).cloneNode(true); $$('.hot', t).forEach((c) => c.classList.remove('hot'));
  $('.frames', p).replaceWith(el(`<div class="traced"><div class="pic">${t.outerHTML}</div><ol>${f.map((x) => `<li>${$('.say', x).innerHTML}</li>`).join('')}</ol></div>`));
}

function compose(scope, answers) {
  const mine = arts.filter((a) => { const p = a.dataset.page; return p && !p.endsWith('/cards') && (!scope || p === scope || p.startsWith(scope + '/')); });
  const paper = el('<main id="paper"></main>'), toc = [], solved = [];
  for (const a of mine) {
    const id = a.dataset.page, opener = !id.includes('/'), s = el(`<section class="sheetset ${opener ? 'chapter fresh' : /\/\d+$/.test(id) ? 'sec' : 'sec fresh'}" id="p-${esc(id)}"></section>`);
    s.innerHTML = raw(a); $$('.noprint', s).forEach((x) => x.remove());
    const found = $$('details.ans', s).map((d) => { d.remove(); return `<section class="ans"><header><b>${d.querySelector('summary').textContent}</b></header>${d.querySelector('div').innerHTML}</section>`; });
    if (opener || scope) $$('.inlist', s).forEach((x) => { if (!scope) x.remove(); });
    if (found.length) solved.push([id, a.dataset.title, found.join('')]);
    toc.push([id, a.dataset.title, opener]);
    if (answers !== 'only') paper.append(s);
  }
  const last = DATA.compact && answers === 'with' && $('.sheet', paper) && $('.sheet', paper).closest('.sheetset'); // a short book ends with its cheat sheet
  if (answers && solved.length) paper.insertBefore(el(`<section class="sheetset sec fresh" id="p-answers"><h1>Answers</h1>${solved.map(([id, t, h]) => `<h2 id="p-a-${esc(id)}">${esc(t)}</h2>${h}`).join('')}</section>`), last || null);
  const line = (id, t) => `<a href="#p-${esc(id)}"><span>${esc(t)}</span><i data-pg="p-${esc(id)}"></i></a>`;
  if (scope) { const box = $('.inlist', paper); if (box) $('ol', box).innerHTML = toc.filter((t) => !t[2]).map(([id, t]) => (last && last.id === 'p-' + id ? `<li>${line('answers', 'Answers')}</li>` : '') + `<li>${line(id, t)}</li>`).join('') + (answers && !last ? `<li>${line('answers', 'Answers')}</li>` : ''); }
  else {
    const rows = answers === 'only' ? solved.map(([id, t]) => `<li>${line('a-' + id, t)}</li>`) : toc.map(([id, t, o]) => `<li class="${o ? 'big' : ''}">${line(id, t)}</li>`);
    paper.prepend(el(`<section class="front"><h1>${esc(DATA.title)}</h1><p>${answers === 'only' ? 'Answers' : esc(DATA.subtitle)}</p></section>`), el(`<nav class="toc"><h1>Contents</h1><ol>${rows.join('')}</ol></nav>`));
  }
  return paper;
}

function spread(scope, answers) { // swap the screen view for the paper view
  if (put) put();
  const at = scrollY, kind = document.body.className, paper = compose(scope, answers), title = document.title;
  root.classList.remove('js'); document.body.className = DATA.compact ? 'print compact' : 'print'; document.body.append(paper);
  if (scope) document.title = DATA.title + ' - ' + arts.find((a) => a.dataset.page === scope).dataset.title;
  maths(paper); $$('[data-play]', paper).forEach((f) => Play.play(f, true)); $$('[data-scene]', paper).forEach((f) => Play.film(f, true));
  for (const s of $$('.predict', paper)) { const next = s.nextElementSibling, says = $('.said', s); says.hidden = false; says.prepend(el('<b class="verdict">Answer.</b>')); $$('.opts button', s).forEach((b) => b.replaceWith(el(`<span>${b.innerHTML}</span>`))); if (next) next.after(says); }
  if (DATA.compact) { // a page limit: what is folded stays on the page, and the paper names it
    for (const f of $$('.fold', paper)) { const p = el(`<p class="onpage">On the page: ${$('summary b', f).innerHTML}</p>`), before = f.previousElementSibling; if (before && before.matches('.onpage')) { before.innerHTML += '; ' + $('summary b', f).innerHTML; f.remove(); } else if (f.matches('.more')) f.remove(); else f.replaceWith(p); }
    $$('.ideas', paper).forEach((x) => x.remove()); $$('.sheetset.fresh:not(.chapter)', paper).forEach((x) => x.classList.remove('fresh'));
  }
  $$('.file,.hint,.fold', paper).forEach((d) => { d.open = true; }); $$('.file.test', paper).forEach((d) => d.replaceWith(el(`<p class="norun">The page has a file, <code>${esc($('summary code', d).textContent)}</code>, that checks your answer.</p>`)));
  $$('.trace', paper).forEach(traceTable); $$('.steps', paper).forEach(filledTable);
  for (const p of $$('.steps', paper)) { const f = $$('.frame', p); if (f.length > 8) { const keep = new Set([...Array(8)].map((_, i) => Math.round(i * (f.length - 1) / 7))); f.forEach((x, i) => { if (!keep.has(i)) x.remove(); }); p.append(el(`<p class="cutnote">${keep.size} of ${f.length} steps are shown. The page has them all.</p>`)); } }
  for (const c of $$('.codebox,.words', paper)) if (c.offsetHeight < 420) c.classList.add('short');
  pack(paper);
  put = () => { paper.remove(); document.body.className = kind; root.classList.add('js'); document.title = title; put = null; scrollTo(0, at); };
}
const fonts = async () => { await Promise.all([...document.fonts].map((f) => f.load().catch(() => {}))); await document.fonts.ready; };
async function printOut(scope, answers) { await fonts(); spread(scope, answers); await fonts(); print(); }

if (DATA.kind === 'library') {
  $('#bar').remove();
  for (const b of DATA.books) { const s = $(`[data-book="${b.slug}"]`), btn = $('button', s), box = document.getElementById('bk-' + b.slug);
    const open = (on) => { btn.setAttribute('aria-expanded', on); box.hidden = !on; };
    btn.onclick = () => { const on = box.hidden; open(on); history.replaceState(null, '', on ? '#' + b.slug : location.pathname); };
    map($('[data-map]', box), b.chapters, b.nodes, (id) => `books/${b.slug}/index.html#/${id}`);
    if (location.hash === '#' + b.slug || DATA.books.length === 1) open(true); }
  root.dataset.ready = '1';
}

if (DATA.kind === 'book') {
  bar('<button class="menu" aria-expanded="false" aria-controls="side">Contents</button><a class="brand" href="../../index.html">Understudy</a><span class="sp"></span><div class="find"><input type="search" placeholder="Search" aria-label="Search this book" enterkeyhint="search" autocomplete="off"><button class="shut" type="button">Close</button><div class="hits" hidden></div></div><a class="here" href="#/"></a><span class="where"></span><button data-print>Print</button><span class="far" aria-hidden="true"><i></i></span>');
  const icon = (d) => `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${d}"/></svg>`;
  document.body.append(el(`<nav class="dock" aria-label="Move through the book"><a data-go="-1">${icon('M15 4l-8 8 8 8')}<span>Back</span></a><button type="button" data-dock="menu" aria-expanded="false">${icon('M4 6h16M4 12h16M4 18h10')}<span>Contents</span></button><button type="button" data-dock="find">${icon('M10.5 4a6.5 6.5 0 1 1 0 13a6.5 6.5 0 1 1 0-13M15.5 15.5l5 5')}<span>Search</span></button><a data-go="1">${icon('M9 4l8 8-8 8')}<span>Next</span></a></nav>`));
  const dock = $('.dock'), body = document.body;
  arts = $$('article[data-page]');
  const side = $('#side'), menu = $('.menu'), pages = arts.map((a) => a.dataset.page), turn = $('.turn');
  const refs = Object.fromEntries(DATA.learn.sections.map((s) => [s.href.replace(/^#\//, ''), s.ref])), page = Object.fromEntries(Object.entries(refs).map(([p, r]) => [r, p]));
  const seen = new Set(store.get('read:' + DATA.slug) || []);
  { const known = new Set(log.all().filter((x) => x.k === 'read').map((x) => x.ref)), old = [...seen].filter((p) => refs[p] && !known.has(refs[p])); if (old.length) log.merge(old.map((p) => ({ i: 'old-' + refs[p], t: Math.round(Date.now() / 1000), k: 'read', ref: refs[p] }))); } // progress from before there was a log
  const again = () => { for (const x of log.all()) if (x.k === 'read' && page[x.ref]) seen.add(page[x.ref]); }; again();
  const real = pages.filter((p) => /\/\d+$/.test(p));
  const paint = () => { $$('.tree ol a, .secs a').forEach((a) => a.classList.toggle('read', seen.has(a.getAttribute('href').slice(2))));
    const last = store.get('at:' + DATA.slug), name = (p) => esc(arts[pages.indexOf(p)].dataset.title);
    $$('[data-start]').forEach((a) => { const c = a.dataset.start, mine = c ? pages.filter((p) => p.startsWith(c + '/')) : real, next = !c && pages.includes(last) ? last : mine.find((p) => !seen.has(p)); if (next && mine.some((p) => seen.has(p)) || !c && pages.includes(last)) { a.href = '#/' + next; a.textContent = 'Continue: ' + arts[pages.indexOf(next)].dataset.title; } });
    $$('.secs a').forEach((a) => { const p = a.getAttribute('href').slice(2), c = p.split('/')[0], mine = pages.filter((x) => x.startsWith(c + '/')); a.classList.toggle('next', mine.some((x) => seen.has(x)) && mine.find((x) => !seen.has(x)) === p); });
  };
  const far = () => { $('.far i').style.width = 100 * Math.min(1, scrollY / Math.max(1, root.scrollHeight - innerHeight)) + '%'; }; addEventListener('scroll', far, { passive: true });
  $$('[data-ideas]').forEach((box) => { const all = DATA.ideas[box.dataset.ideas], pick = $('.pick', box);
    $$('.node', box).forEach((n) => { const t = all[n.dataset.id], choose = () => { box.classList.add('on'); $$('.node', box).forEach((m) => { m.classList.toggle('self', m === n); m.classList.toggle('need', t.needs.includes(all[m.dataset.id].name)); m.setAttribute('aria-pressed', m === n); }); $$('.link', box).forEach((l) => l.classList.toggle('need', l.dataset.b === n.dataset.id));
        pick.innerHTML = `<h3>${t.name}</h3><p>${t.html}</p>${t.needs.length ? `<p><b class="g">Rests on</b> ${t.needs.join(', ')}</p>` : ''}${t.at ? `<p><a class="btn go" href="#/${esc(t.at)}">Read where it is explained</a></p>` : ''}`; maths(pick); }; t.choose = () => { choose(); return Object.keys(all).filter((k) => t.needs.includes(all[k].name)); };
      n.setAttribute('tabindex', 0); n.setAttribute('role', 'button'); n.setAttribute('aria-label', n.textContent); n.onclick = choose; n.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); choose(); } }; });
    maplist(box, Object.entries(all).map(([k, t], i) => [k, i + 1, t.name, '']), (k) => all[k].choose()); });
  // on a phone, contents and search each fill the screen; the page behind them stays where it is
  const sheet = (what) => { const on = what === 'menu'; side.classList.toggle('open', on); menu.setAttribute('aria-expanded', on); body.classList.toggle('searching', what === 'find'); body.classList.toggle('held', !!what); $('[data-dock=menu]').setAttribute('aria-expanded', on); $('[data-dock=menu] span').textContent = on ? 'Close' : 'Contents'; dock.classList.remove('away');
    if (on) { const a = $('.tree [aria-current]', side); if (a) a.scrollIntoView({ block: 'center' }); } };
  menu.onclick = () => sheet(side.classList.contains('open') ? '' : 'menu');
  $('[data-dock=menu]').onclick = () => sheet(side.classList.contains('open') ? '' : 'menu');
  $('[data-dock=find]').onclick = () => { if (body.classList.contains('searching')) return sheet(''); sheet('find'); $('.find input').focus(); };
  $('.shut').onclick = () => sheet('');
  addEventListener('keydown', (e) => { if (e.key === 'Escape') sheet(''); });
  let before = 0; addEventListener('scroll', () => { const y = scrollY, end = y + innerHeight > root.scrollHeight - 120; if (Math.abs(y - before) < 8 && !end) return; dock.classList.toggle('away', y > before && y > 160 && !end && !body.classList.contains('held')); before = y; }, { passive: true }); // out of the way while reading on, back at the first move up
  map($('.map[data-map]'), DATA.chapters, DATA.nodes, (id) => '#/' + id);
  function go() {
    hideTip(); let [id, spotAt] = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('~'); if (!pages.includes(id)) id = '';
    const i = pages.indexOf(id), art = arts[i];
    arts.forEach((a) => { a.hidden = a !== art; }); const first = !art.dataset.ok; ready(art); if (first && id.includes('/')) terms(art, id.split('/')[0]);
    document.title = (id ? art.dataset.title + ' · ' : '') + DATA.title;
    $$('.tree a').forEach((a) => { const on = a.getAttribute('href') === '#/' + id; if (on) { a.setAttribute('aria-current', 'page'); const d = a.closest('details'); if (d) d.open = true; } else a.removeAttribute('aria-current'); });
    const done = () => { if (id.includes('/')) { seen.add(id); store.set('read:' + DATA.slug, [...seen]); if (refs[id] && !log.all().some((x) => x.k === 'read' && x.ref === refs[id])) log.add({ k: 'read', ref: refs[id] }); paint(); } };
    const b = (k, t) => k >= 0 && k < pages.length ? `<a class="btn ${t === 'Next' ? 'go' : ''}" href="#/${pages[k]}">${t}: ${esc(arts[k].dataset.title)}</a>` : '<span></span>';
    turn.innerHTML = b(i - 1, 'Back') + b(i + 1, 'Next'); $$('a', turn).forEach((a, k) => { if (a.textContent.startsWith('Next')) a.addEventListener('click', done); });
    $('[data-go="1"]').onclick = done;
    if (id.includes('/')) store.set('at:' + DATA.slug, id); if (!id.includes('/')) paint();
    sheet(''); scrollTo(0, 0); before = 0; if (spotAt) { const s = $(`#q-${CSS.escape(spotAt)}`, art); if (s) { s.scrollIntoView({ block: 'start' }); scrollBy(0, -80); } }
    $$('[data-go]').forEach((a) => { const k = i + +a.dataset.go; if (pages[k] === undefined) a.removeAttribute('href'); else { a.href = '#/' + pages[k]; a.setAttribute('aria-label', $('span', a).textContent + ': ' + arts[k].dataset.title); } });
    const up = $('.here'), ch = id.includes('/') ? id.split('/')[0] : ''; up.href = '#/' + ch; up.textContent = id ? art.dataset.title : DATA.title; far(); const spot = $('.crumb span', art); $('.where').textContent = spot ? spot.textContent.replace('Section ', '') : '';
  }
  addEventListener('hashchange', go); paint(); go(); log.on(() => { again(); paint(); });
  const current = () => { const c = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('/')[0]; return pages.includes(c) ? c : ''; };
  function ask(scope) {
    const name = scope ? arts.find((a) => a.dataset.page === scope).dataset.title : DATA.title;
    const d = el(`<dialog class="big printer" aria-label="Print"><h2>Print ${esc(name)}</h2><p>Every figure, player and example is laid out for A4 paper.</p><label><input type="checkbox"> Add the answers at the end</label><p class="acts"><button class="btn go" data-go>Print</button>${DATA.pdfs ? `<a class="btn" href="${scope ? `print/${esc(scope)}.pdf` : 'book.pdf'}">Open as PDF</a>` : ''}<button class="btn" data-x>Close</button></p></dialog>`);
    document.body.append(d); d.onclose = () => d.remove(); $('[data-x]', d).onclick = () => d.close();
    $('[data-go]', d).onclick = () => { const a = $('input', d).checked; d.close(); printOut(scope, a); }; d.showModal();
  }
  document.addEventListener('click', (e) => { const b = e.target.closest('[data-print]'); if (b) ask(b.dataset.print || current()); });
  addEventListener('keydown', (e) => { if ((e.ctrlKey || e.metaKey) && !e.shiftKey && e.key.toLowerCase() === 'p') { e.preventDefault(); ask(current()); } });
  addEventListener('beforeprint', () => { if (!put) spread(current(), false); }); // the browser's own Print menu
  addEventListener('afterprint', () => { if (put && !held) put(); });
  Object.assign(window.understudy, { paper: async (scope, answers) => { held = true; await fonts(); spread(scope, answers); await fonts(); pack($('#paper')); }, number: (n) => $$('#paper [data-pg]').forEach((i) => { i.textContent = n[i.dataset.pg] || ''; }) });
  const q = $('.find input'), hits = $('.hits');
  q.oninput = () => { const s = q.value.trim().toLowerCase(); hits.hidden = s.length < 2; if (s.length < 2) return;
    const found = DATA.search.map(([a, t, c, x]) => { const k = x.toLowerCase().indexOf(s), inT = t.toLowerCase().includes(s); return (inT || k >= 0) && { a, t, c, inT, x: k >= 0 ? x.slice(Math.max(0, k - 40), k + 80) : '' }; }).filter(Boolean).sort((a, b) => b.inT - a.inT).slice(0, 12);
    const m = (x) => esc(x).replace(new RegExp(esc(s).replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'ig'), '<mark>$&</mark>');
    hits.innerHTML = found.map((f) => `<a href="#/${f.a}">${m(f.t)}<small>${esc(f.c)}${f.x ? ' · …' + m(f.x) + '…' : ''}</small></a>`).join('') || '<p>Nothing found.</p>'; };
  hits.onclick = () => { hits.hidden = true; q.value = ''; sheet(''); }; addEventListener('click', (e) => { if (!e.target.closest('.find,.dock')) hits.hidden = true; });
  addEventListener('keydown', (e) => { if (e.key === '/' && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { e.preventDefault(); q.focus(); } if (e.key === 'Escape') { hits.hidden = true; hideTip(); } });
  root.dataset.ready = '1';
}
})();
