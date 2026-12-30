/* Things the reader operates: live graphs (data-play) and films (data-scene). Every picture is worked out from its settings, never stored. */
const Play = (() => {
'use strict';
const M = Math, $ = (s, r) => r.querySelector(s), $$ = (s, r) => [...r.querySelectorAll(s)];
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const el = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstChild; };
const num = (v, d = 4) => { if (!isFinite(v)) return '?'; const a = M.abs(v); return (a >= 1e6 || (a && a < 1e-4) ? v.toExponential(2).replace('e+', 'e') : String(+v.toPrecision(M.max(d, a >= 1 ? M.floor(M.log10(a)) + 1 : d)))).replace(/-/g, '\u2212'); };
const tidy = (v, d) => num(M.abs(v) < 1e-5 ? 0 : v, d); // the last crumbs of a sum that has settled
const phone = () => innerWidth <= 640;
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const clamp = (v, a, b) => M.max(a, M.min(b, v)), ease = (u) => u < .5 ? 4 * u * u * u : 1 - (-2 * u + 2) ** 3 / 2;
const F = { sin: M.sin, cos: M.cos, tan: M.tan, exp: M.exp, log: (a, b) => b === undefined ? M.log(a) : M.log(a) / M.log(b), log2: M.log2, sqrt: M.sqrt, tanh: M.tanh, pi: M.PI, e: M.E, floor: M.floor, ceil: M.ceil, abs: M.abs, max: M.max, min: M.min,
  pow: (a, b) => a ** b, mod: (a, b) => a - b * M.floor(a / b), sum: (D, f) => D.reduce((s, p) => s + f(p[0], p[1]), 0), mean: (D, f) => F.sum(D, f) / D.length };
const made = new Map();
const calc = (js, env, D) => { const names = Object.keys(env), key = names.join() + '|' + js; if (!made.has(key)) made.set(key, Function('F', 'D', ...names, 'return +(' + js + ')')); return made.get(key)(F, D, ...Object.values(env)); };
const txt = (x, y, s, o = {}) => `<text class="${o.c || 't2'}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" text-anchor="${o.a || 'middle'}" font-size="${o.s || 13}">${esc(s)}</text>`;
const rect = (x, y, w, h, c, more = '') => `<rect class="${c}" x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${M.max(0, w).toFixed(1)}" height="${M.max(0, h).toFixed(1)}" ${more}/>`;
const line = (d, c) => `<path class="${c}" d="${d}"/>`;
const svg = (w, h, s, alt = '') => `<svg class="fig live" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" ${alt ? `role="img" aria-label="${esc(alt)}"` : 'aria-hidden="true"'}>${s}</svg>`;
let uid = 0;
const ticks = (lo, hi, want) => { const raw = (hi - lo) / want, mag = 10 ** M.floor(M.log10(raw)), st = [1, 2, 5, 10].map((m) => m * mag).find((m) => m >= raw * .999), out = []; for (let v = M.ceil(lo / st - 1e-9) * st; v <= hi + st * 1e-6; v += st) out.push(M.abs(v) < st * 1e-6 ? 0 : v); return out; };

/* ---------------------------------------------------------------- live graphs */
function graph(g, env, D, trail, W, keep) {
  const H = phone() && !keep.still ? (keep.two ? 158 : 232) : M.round(clamp(W * .68, 210, 330)), X = g.x, Y = g.y, ty = ticks(Y.lo, Y.hi, H / 48), L = M.max(...ty.map((v) => num(v).length)) * 7.6 + 12, R = W - 10, T = 26, B = H - 40, id = keep.id;
  const px = (v) => L + (v - X.lo) / (X.hi - X.lo) * (R - L), py = (v) => B - (v - Y.lo) / (Y.hi - Y.lo) * (B - T);
  keep.at = (cx, cy) => [X.lo + (cx - L) / (R - L) * (X.hi - X.lo), Y.lo + (B - cy) / (B - T) * (Y.hi - Y.lo)]; keep.to = (a, b) => [px(a), py(b)]; keep.env = env; keep.data = D;
  const fit = (v) => clamp(v, -4000, 4000), f = (js, more) => calc(js, { ...env, ...more }, D);
  let s = `<clipPath id="${id}"><rect x="${L}" y="${T}" width="${R - L}" height="${B - T}"/></clipPath>` + rect(L, T, R - L, B - T, 'plotbg'), inner = '', top = '', color = 0;
  for (const m of g.marks) if (m.what === 'heights') inner += heights(m, g, f, L, R, T, B, keep);
  let grid = ''; for (const v of ty) { grid += line(`M${L} ${py(v).toFixed(1)}H${R}`, 'grid'); s += txt(L - 6, py(v) + 4, num(v), { a: 'end', s: 12 }); }
  for (const v of ticks(X.lo, X.hi, (R - L) / 62)) { grid += line(`M${px(v).toFixed(1)} ${T}V${B}`, 'grid'); s += txt(px(v), B + 16, num(v), { s: 12 }); }
  if (X.lo < 0 && X.hi > 0) grid += line(`M${px(0)} ${T}V${B}`, 'axis'); if (Y.lo < 0 && Y.hi > 0) grid += line(`M${L} ${py(0)}H${R}`, 'axis');
  s += txt(2, 15, Y.label, { a: 'start', c: 't' }) + txt(R, H - 5, X.label, { a: 'end', c: 't' });
  for (const m of g.marks) {
    if (m.what === 'line') {
      color++; let d = '', on = false; const N = 160;
      for (let i = 0; i <= N; i++) { const x = X.lo + (X.hi - X.lo) * i / N, y = f(m.f, { x }); if (!isFinite(y)) { on = false; continue; } d += `${on ? 'L' : 'M'}${px(x).toFixed(1)} ${fit(py(y)).toFixed(1)}`; on = true; }
      inner += line(d, `curve s${(color - 1) % 4 + 1}${m.dashed ? ' dash' : ''}`); m.key = `<path class="curve s${(color - 1) % 4 + 1}${m.dashed ? ' dash' : ''}" d="M0 7h26"/>`;
    } else if (m.what === 'residuals' || m.what === 'squares') for (const [a, b] of D) {
      const y = f(m.f, { x: a }), y0 = fit(py(b)), y1 = fit(py(y)), h = M.abs(y1 - y0);
      if (m.what === 'residuals') inner += line(`M${px(a).toFixed(1)} ${y0.toFixed(1)}V${y1.toFixed(1)}`, 'resid');
      else inner += rect(px(a) + h > R ? px(a) - h : px(a), M.min(y0, y1), h, h, 'sq');
    } else if (m.what === 'points') D.forEach(([a, b], i) => { top += `<circle class="dot${g.drag === 'points' ? ' grab' : ''}" data-pt="${i}" data-hit cx="${px(a).toFixed(1)}" cy="${fit(py(b)).toFixed(1)}" r="${g.drag === 'points' ? 8 : 6}"/>`; });
    else if (m.what === 'dot') { const [a, b] = m.f.map((q) => f(q)); if (isFinite(a + b)) top += `<circle class="dot hotdot${g.drag && g.drag.x ? ' grab' : ''}" cx="${fit(px(a)).toFixed(1)}" cy="${fit(py(b)).toFixed(1)}" r="8"/>`; }
    else if (m.what === 'trail') { const pts = trail.map((e) => m.f.map((q) => calc(q, e, D))).concat([m.f.map((q) => f(q))]).filter((p) => isFinite(p[0] + p[1])).map(([a, b]) => [fit(px(a)), fit(py(b))]);
      if (pts.length > 1) { inner += line('M' + pts.map((p) => p.map((v) => v.toFixed(1)).join(' ')).join('L'), 'trail'); inner += pts.slice(0, -1).map((p) => `<circle class="step" cx="${p[0].toFixed(1)}" cy="${p[1].toFixed(1)}" r="3.5"/>`).join(''); } }
    else if (m.what === 'vline') inner += line(`M${fit(px(f(m.f))).toFixed(1)} ${T}V${B}`, 'rule'); else if (m.what === 'hline') inner += line(`M${L} ${fit(py(f(m.f))).toFixed(1)}H${R}`, 'rule');
  }
  if (g.drag && g.drag.line && !keep.still) { const [w, b] = g.drag.line; keep.grips = [.14, .86].map((q) => X.lo + (X.hi - X.lo) * q); keep.grips.forEach((x, i) => { top += `<rect class="grip grab" data-grip="${i}" x="${(px(x) - 9).toFixed(1)}" y="${(clamp(py(env[w] * x + env[b]), T, B) - 9).toFixed(1)}" width="18" height="18"/>`; }); }
  if (phone() && !keep.still) top += top.match(/<(?:circle|rect) class="[^"]*grab[^>]*>/g)?.map((h) => { const n = (k) => +(new RegExp(` ${k}="([-\\d.]+)`).exec(h) || [])[1], c = /^<c/.test(h) ? [n('cx'), n('cy')] : [n('x') + 9, n('y') + 9]; return `<circle class="finger" cx="${c[0]}" cy="${c[1]}" r="27"/>`; }).join('') || ''; // a fingertip is wider than the thing it holds
  const clip = `clip-path="url(#${id})"`;
  return svg(W, H, s + (g.marks.some((m) => m.what === 'heights') ? '' : `<g ${clip}>${grid}</g>`) + `<g ${clip}>${inner}</g>` + line(`M${L} ${T}V${B}H${R}`, 'axis') + `<g>${top}</g>`);
}
const legend = (g) => { const k = g.marks.filter((m) => m.name); return k.length ? `<ul class="legend">${k.map((m) => `<li><svg class="fig" width="26" height="14" aria-hidden="true">${m.key || ({ points: '<circle class="dot" cx="13" cy="7" r="5.5"/>', residuals: '<path class="resid" d="M13 0v14"/>', squares: '<rect class="sq" x="6" y="0" width="14" height="14"/>', dot: '<circle class="dot hotdot" cx="13" cy="7" r="5.5"/>', trail: '<path class="trail" d="M0 7h26"/>', vline: '<path class="rule" d="M13 0v14"/>', hline: '<path class="rule" d="M0 7h26"/>', heights: '<rect class="h1" width="9" height="14"/><rect class="h4" x="9" width="9" height="14"/><rect class="h7" x="18" width="8" height="14"/>' }[m.what] || '')}</svg>${esc(m.name)}</li>`).join('')}</ul>` : ''; };
const picks = (cases) => `<div class="picks"><b>Compare</b>${cases.map((c, i) => `<button class="btn" data-case="${i}" aria-pressed="false">${esc(c.name)}</button>`).join('')}<p class="note-case" role="status"></p></div>`;
const chosen = (fig, i, cases) => { $$('[data-case]', fig).forEach((b) => b.setAttribute('aria-pressed', +b.dataset.case === i)); $('.note-case', fig).innerHTML = i === null ? '' : cases[i].say; };
/* a landscape seen from above: nine shades from low to high; kept until its formula's own inputs change */
function heights(m, g, f, L, R, T, B, keep) {
  const free = JSON.stringify([L, R, B, m.f.replace(/F\.\w+/g, '').match(/[A-Za-z_]\w*/g).filter((k) => k in keep.env && k !== 'x' && k !== 'y').map((k) => keep.env[k]), keep.data]); if (keep.key === free) return keep.map; keep.key = free;
  const nx = 90, ny = 56, v = []; let lo = Infinity, hi = -Infinity;
  for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const z = f(m.f, { x: g.x.lo + (i + .5) / nx * (g.x.hi - g.x.lo), y: g.y.hi - (j + .5) / ny * (g.y.hi - g.y.lo) }); v.push(z); if (isFinite(z)) { lo = M.min(lo, z); hi = M.max(hi, z); } }
  const shade = (z) => isFinite(z) ? M.min(8, M.floor(9 * M.sqrt((z - lo) / (hi - lo || 1)))) : 8, cw = (R - L) / nx, ch = (B - T) / ny; let out = '';
  for (let j = 0; j < ny; j++) for (let i = 0, k; i < nx; i = k) { const q = shade(v[j * nx + i]); k = i + 1; while (k < nx && shade(v[j * nx + k]) === q) k++; out += rect(L + i * cw, T + j * ch, (k - i) * cw + .6, ch + .6, 'h' + q); }
  return keep.map = out;
}

function play(fig, still) {
  const d = JSON.parse(fig.dataset.play); if (d.kind === 'subnet') return strip(fig, d, still);
  const first = Object.fromEntries(Object.entries(d.inputs).map(([k, v]) => [k, v.value])), D = d.data.map((p) => [...p]);
  let val = { ...first }, trail = [], met = 0, run = 0, wait = 0, busy = false; // busy: a finger is down, so nothing above it may grow
  const env = () => { const e = { ...val, n: D.length }; for (const s of d.steps) e[s.name] = calc(s.is, e, D); return e; };
  const shown = d.steps.filter((s) => !s.hide), keeps = d.graphs.map(() => ({ id: 'g' + (++uid), two: d.graphs.length > 1 }));
  if (still) return paper();
  /* one still picture for each case: its settings, its graphs, its results, and what to notice */
  function paper() {
    const list = el(`<ol class="cases n${d.graphs.length}"></ol>`); fig.append(list); const w = d.graphs.length > 1 ? 306 : d.cases.length > 1 ? 300 : 620;
    for (const c of d.cases) {
      val = { ...first, ...c.set }; trail = []; const m = d.moves[c.move], n = m ? c.times || m.times : 0;
      for (let i = 0; i < n; i++) { const e = env(), next = {}; for (const k in m.set) next[k] = calc(m.set[k], e, D); if (Object.values(next).some((v) => !isFinite(v) || M.abs(v) > 1e9)) break; trail.push(e); Object.assign(val, next); }
      const e = env(), begin = { ...first, ...c.set }, seen = Object.entries(d.inputs).filter(([, v]) => !v.hide).map(([k]) => `<span><i>${esc(k)}</i>${num(begin[k])}</span>`);
      list.append(el(`<li><h5>${esc(c.name)}</h5><div class="graphs n${d.graphs.length}">${d.graphs.map((g) => `<div class="pad">${graph(g, e, D, trail, w, { id: 'g' + (++uid), still: true })}</div>`).join('')}</div><div class="vars">${seen.join('')}${n ? `<b>after ${plural(n, 'step')}</b>` : ''}${shown.map((s) => `<span class="new"><i>${esc(s.name)}</i>${tidy(e[s.name], s.digits)}</span>`).join('')}</div><div class="say">${c.say}</div></li>`));
    }
    const keys = d.graphs.map((g) => legend(g)).join(''); if (shown.length) list.before(el(`<ul class="keys2">${shown.map((s) => `<li><code>${esc(s.name)}</code> ${s.say}</li>`).join('')}</ul>`));
    if (keys) list.before(el(`<div class="keys">${keys}</div>`));
  }
  const names = d.graphs.map((g) => { const k = g.marks.filter((m) => m.name); return k.length ? '<ul class="legend"></ul>' : ''; });
  fig.append(el(`<div class="deck">${picks(d.cases)}<div class="graphs n${d.graphs.length}">${d.graphs.map((g, i) => `<div class="g"><div class="pad"></div>${names[i]}</div>`).join('')}${shown.length ? '<div class="nowbar" aria-hidden="true"></div>' : ''}</div>${d.tex ? '<div class="live-tex" aria-live="off"></div>' : ''}
    <div class="desk"><div class="ins">${Object.entries(d.inputs).filter(([, v]) => !v.hide).map(([k, v]) => `<label><span>${esc(v.label)}${v.label === k ? '' : ` <code>${esc(k)}</code>`}</span><input type="range" name="${k}" min="${v.min}" max="${v.max}" step="${v.step}" value="${v.value}" aria-label="${esc(v.label)}"><input type="number" name="${k}" step="${v.step}" value="${v.value}" aria-label="${esc(v.label)}, exact"></label>`).join('')}</div>
    ${shown.length ? `<dl class="res">${shown.map((s) => `<div><dt><code>${esc(s.name)}</code></dt><dd><output></output><span>${s.say}</span></dd></div>`).join('')}</dl>` : ''}</div>
    ${d.goals.length ? '<div class="goal" role="status"></div>' : ''}<div class="ctl">${d.moves.map((m, i) => `<button class="btn go" data-move="${i}">${esc(m.name)}</button>`).join('')}<button class="btn" data-reset>Start again</button><span class="at" role="status"></span></div></div>`));
  const pads = $$('.pad', fig), outs = $$('.res output', fig), goal = $('.goal', fig), tex = $('.live-tex', fig), at = $('.ctl .at', fig);
  const show = () => {
    wait = 0; const e = env();
    pads.forEach((p, i) => { p.innerHTML = graph(d.graphs[i], e, D, trail, M.max(240, p.clientWidth || 600), keeps[i]); });
    $$('.legend', fig).forEach((u) => { u.outerHTML = legend(d.graphs[pads.findIndex((p) => p.parentNode === u.parentNode)]); });
    const nb = $('.nowbar', fig); if (nb) nb.innerHTML = shown.map((s) => `<span><i>${esc(s.name)}</i>${tidy(e[s.name], s.digits)}</span>`).join('');
    shown.forEach((s, i) => { outs[i].textContent = tidy(e[s.name], s.digits); });
    $$('.ins input', fig).forEach((i) => { if (i !== document.activeElement || i.type === 'range') i.value = i.type === 'range' ? val[i.name] : +val[i.name].toPrecision(4); });
    if (tex) { const t = d.tex.replace(/@(\w+)/g, (_, k, o) => { const v = (k in d.inputs ? num(e[k]) : tidy(e[k])).replace(/\u2212/g, '-').replace(/e(-?\d+)/, '\\times 10^{$1}'); return e[k] < 0 && !/(^|[=({,])\s*$/.test(d.tex.slice(0, o)) ? `(${v})` : `{${v}}`; }); if (window.katex) katex.render(t, tex, { displayMode: true, throwOnError: false, strict: false }); else tex.textContent = t; }
    if (goal && !(busy && phone())) { while (met < d.goals.length && calc(d.goals[met].when, e, D)) met++; const g = d.goals[met]; goal.innerHTML = (met ? `<p class="won"><b>Done.</b> ${d.goals[met - 1].then}</p>` : '') + (g ? `<p><b>Try${d.goals.length > 1 ? ` ${met + 1} of ${d.goals.length}` : ''}.</b> ${g.do}</p>` : ''); goal.classList.toggle('all', !g); }
  };
  const later = () => { if (!wait) wait = requestAnimationFrame(show); };
  const halt = () => { clearTimeout(run); run = 0; };
  const set = (k, v) => { val[k] = v; };
  fig.addEventListener('input', (e) => { const i = e.target, v = d.inputs[i.name]; if (!v || i.value === '' || !isFinite(+i.value)) return; busy = i.type === 'range'; halt(); trail = []; at.textContent = ''; set(i.name, clamp(+i.value, v.min, v.max)); chosen(fig, null, d.cases); later(); });
  fig.addEventListener('change', () => { busy = false; later(); });
  fig.addEventListener('click', (e) => {
    const b = e.target.closest('button'); if (!b) return; halt();
    if ('reset' in b.dataset) { val = { ...first }; d.data.forEach((p, i) => { D[i] = [...p]; }); trail = []; met = 0; at.textContent = ''; chosen(fig, null, d.cases); return show(); }
    const c = d.cases[b.dataset.case]; if (c) { val = { ...first, ...c.set }; d.data.forEach((p, i) => { D[i] = [...p]; }); trail = []; at.textContent = ''; chosen(fig, +b.dataset.case, d.cases); show(); if (c.move === null) return; }
    const m = d.moves[c ? c.move : b.dataset.move], all = c && c.times || m.times; let left = all, done = 0;
    const go = () => {
      const e2 = env(), next = {}; for (const k in m.set) next[k] = calc(m.set[k], e2, D);
      if (Object.values(next).some((v) => !isFinite(v) || M.abs(v) > 1e9)) { at.textContent = 'The numbers have run away. Start again.'; return halt(); }
      trail.push(e2); if (trail.length > 600) trail.shift(); Object.assign(val, next); done++; at.textContent = all > 1 ? `${done} of ${all}` : `${trail.length} ${trail.length > 1 ? 'steps' : 'step'}`; show();
      if (--left > 0) { if (calm()) go(); else run = setTimeout(go, all > 60 ? 16 : 70); } };
    go();
  });
  pads.forEach((p, i) => { const g = d.graphs[i], k = keeps[i]; if (!g.drag) return; let hold = null; const pt = (e) => { const r = p.getBoundingClientRect(); return k.at(e.clientX - r.left, e.clientY - r.top); };
    const move = (e) => { let [x, y] = pt(e); x = clamp(x, g.x.lo, g.x.hi); y = clamp(y, g.y.lo, g.y.hi); trail = []; at.textContent = '';
      if (g.drag === 'points') D[hold] = [x, y];
      else if (g.drag.line) { const [w, b] = g.drag.line, far = k.grips[1 - hold], fy = val[w] * far + val[b], sl = (y - fy) / (k.grips[hold] - far), lim = (n, v) => clamp(+(M.round(v / d.inputs[n].step) * d.inputs[n].step).toPrecision(10), d.inputs[n].min, d.inputs[n].max); val[w] = lim(w, sl); val[b] = lim(b, fy - val[w] * far); }
      else for (const [ax, n] of Object.entries(g.drag)) { const q = d.inputs[n]; val[n] = clamp(+(M.round((ax === 'x' ? x : y) / q.step) * q.step).toPrecision(10), q.min, q.max); }
      later(); };
    p.classList.add('can-drag');
    p.addEventListener('pointerdown', (e) => { const r = p.getBoundingClientRect(), cx = e.clientX - r.left, cy = e.clientY - r.top, near = (list) => { const o = list.map((q, j) => [M.hypot(q[0] - cx, q[1] - cy), j]).sort((a, b) => a[0] - b[0])[0]; return o && o[0] < 34 ? o[1] : null; };
      hold = g.drag === 'points' ? near(D.map((q) => k.to(...q))) : g.drag.line ? near(k.grips.map((x) => { const q = k.to(x, clamp(val[g.drag.line[0]] * x + val[g.drag.line[1]], g.y.lo, g.y.hi)); return q; })) : e.pointerType !== 'touch' || e.target.closest('.finger') ? 0 : null; // a finger beside the point scrolls the page
      if (hold === null) return; halt(); e.preventDefault(); p.setPointerCapture(e.pointerId); busy = true; p.classList.add('held'); move(e); });
    p.addEventListener('pointermove', (e) => { if (hold !== null) move(e); });
    for (const n of ['pointerup', 'pointercancel']) p.addEventListener(n, () => { if (hold !== null) { busy = false; later(); } hold = null; p.classList.remove('held'); }); });
  show(); wide(fig, show);
}
const wide = (n, fn) => { let w = n.clientWidth; new ResizeObserver(() => { if (n.clientWidth && n.clientWidth !== w) { w = n.clientWidth; fn(); } }).observe(n); };

/* 32 bits to touch */
function strip(fig, d, still) {
  let ip = d.address.split('.').reduce((s, x) => s * 256 + +x, 0), pre = d.prefix; const first = [ip, pre];
  const dot = (v) => [24, 16, 8, 0].map((s) => M.floor(v / 2 ** s) % 256).join('.'), bit = (v, i) => M.floor(v / 2 ** (31 - i)) % 2;
  fig.append(el(`<div class="deck"><div class="bits"></div><div class="desk"><div class="ins"><label><span>Address</span><input type="text" class="ip" inputmode="decimal" aria-label="Address"></label><label><span>Prefix length</span><input type="range" min="0" max="32" class="pre" aria-label="Prefix length"><input type="number" min="0" max="32" class="pre" aria-label="Prefix length, exact"></label></div><dl class="res"></dl></div><p class="bad" role="status"></p>${still ? '' : '<div class="ctl"><button class="btn" data-reset>Start again</button><span class="at">Touch a bit to turn it over.</span></div>'}</div>`));
  if (still) $('.ins input[type=range]', fig).remove();
  const box = $('.bits', fig), res = $('.res', fig), bad = $('.bad', fig);
  const row = (name, v, on) => `<div class="brow"><b>${name}</b><span class="oct">${[0, 1, 2, 3].map((o) => `<span>${[...Array(8)].map((_, j) => { const i = o * 8 + j, c = `b1${bit(v, i) ? ' one' : ''}${i < pre ? ' net' : ' host'}`; return on && !still ? `<button class="${c}" data-bit="${i}" aria-label="bit ${i + 1}, now ${bit(v, i)}">${bit(v, i)}</button>` : `<i class="${c}">${bit(v, i)}</i>`; }).join('')}<em>${dot(v).split('.')[o]}</em></span>`).join('')}</span></div>`;
  const show = (from) => { const size = 2 ** (32 - pre), mask = 2 ** 32 - size, net = M.floor(ip / size) * size, end = net + size - 1, focus = document.activeElement && document.activeElement.dataset.bit;
    box.innerHTML = row('Address', ip, true) + row('Mask', mask) + row('Address AND mask', net);
    if (focus !== undefined && from === 'bit') { const b = $(`[data-bit="${focus}"]`, box); if (b) b.focus(); }
    res.innerHTML = [['network', dot(net) + '/' + pre, 'Every bit after the prefix is 0.'], ['last', dot(end), pre < 31 ? 'Every bit after the prefix is 1: the broadcast address.' : 'The last address.'], ['hosts', String(pre < 31 ? size - 2 : size), pre < 31 ? `${size} addresses, less the first and the last.` : 'With so few addresses, both are used.']].map(([a, b, c]) => `<div><dt><code>${a}</code></dt><dd><output>${b}</output><span>${c}</span></dd></div>`).join('');
    $$('.pre', fig).forEach((i) => { if (i !== document.activeElement || i.type === 'range') i.value = pre; }); if (from !== 'ip') $('.ip', fig).value = dot(ip); bad.textContent = ''; };
  fig.addEventListener('click', (e) => { const b = e.target.closest('[data-bit]'); if (b) { const i = +b.dataset.bit; ip += bit(ip, i) ? -(2 ** (31 - i)) : 2 ** (31 - i); b.focus(); show('bit'); } if (e.target.closest('[data-reset]')) { [ip, pre] = first; show(); } });
  fig.addEventListener('input', (e) => { if (e.target.classList.contains('ip')) { const o = e.target.value.trim().split('.'); if (o.length !== 4 || o.some((x) => !/^\d+$/.test(x) || +x > 255)) { bad.textContent = 'An IPv4 address is four numbers from 0 to 255, such as 192.168.10.70.'; return; } ip = o.reduce((s, x) => s * 256 + +x, 0); show('ip'); } else if (e.target.value !== '') { pre = clamp(M.round(+e.target.value), 0, 32); show(); } });
  show();
}

/* ---------------------------------------------------------------- simulators: settings in, everything that happens out */
const dice = (seed) => { let a = seed * 2654435761 >>> 0; return () => { a = a + 0x6D2B79F5 >>> 0; let t = M.imul(a ^ a >>> 15, 1 | a); t = t + M.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const plural = (n, w) => `${n} ${w}${n === 1 ? '' : 's'}`;
/* Whole ticks. A signal from place p that starts at a and ends at b is heard at place x during a+|x-p| <= t < b+|x-p|. */
function csma(p) {
  const S = Object.entries(p.stations).map(([id, x]) => ({ id, x, state: p.ready[id] === undefined ? 'quiet' : 'off', n: 0, log: [[0, '']] })), by = Object.fromEntries(S.map((s) => [s.id, s]));
  const cd = p.mode === 'csma-cd', ca = p.mode === 'csma-ca', reach = ca && p.reach ? p.reach : 1e9, D = M.max(...S.map((s) => s.x)) - M.min(...S.map((s) => s.x)), slot = cd ? 2 * D : ca ? M.max(1, D) : p.frame, rnd = dice(p.luck || 1), sig = [], ev = [], ACK = 3, DIFS = 3;
  const heardAt = (s, t, x) => { const d = M.abs(x - s.x); return d <= reach && t >= s.a + d && t < s.b + d; };
  const busy = (st, t) => sig.some((s) => s.id !== st.id && heardAt(s, t, st.x));
  const hurt = (f, x) => sig.some((s) => s !== f && !(s.x === x && s.kind === 'ack') && M.abs(x - s.x) <= reach && s.a + M.abs(x - s.x) < f.b + M.abs(x - f.x) && f.a + M.abs(x - f.x) < s.b + M.abs(x - s.x));
  const goals = (f) => p.to && p.to !== f.id ? [by[p.to]] : S.filter((s) => s.id !== f.id && M.abs(s.x - f.x) <= reach);
  const damaged = (f) => goals(f).filter((s) => hurt(f, s.x)).map((s) => s.id);
  const say = (t, text, st, note) => { ev.push({ t, text }); if (st) st.log.push([t, note]); };
  const draw = (st, t, max, unit, from) => { const k = M.floor(rnd() * (max + 1)); st.until = t + k * unit; st.k = k; return k; };
  const send = (st, t) => { const f = { id: st.id, x: st.x, a: t, b: t + p.frame, kind: 'frame' }; sig.push(f); st.f = f; st.state = 'send'; };
  let t = 0;
  for (; t < 600; t++) {
    const hears = new Map(S.map((s) => [s, busy(s, t)]));
    for (const st of S) {
      const h = hears.get(st);
      if (st.state === 'off' && t === p.ready[st.id]) { st.state = p.mode === 'aloha' ? 'go' : 'listen'; st.fresh = true; st.idle = st.idle || 0; st.told = false; }
      if (st.state === 'send' && t === st.f.b) {
        if (cd) { st.state = 'done'; const f = st.f; ev.push({ t, late: () => { const x = damaged(f); return x.length ? `${st.id} finishes and noticed nothing, but its frame was damaged at ${x.join(' and ')}. The frame was too short: ${st.id} stopped before the other signal came back.` : `${st.id} finishes. Its frame arrived whole.`; } }); st.log.push([t, 'finished']); }
        else { st.state = 'reply'; st.until = ca ? t + 2 * D + 1 + ACK : t + 2 * D; say(t, `${st.id} has sent its whole frame and waits for an answer.`, st, 'waits for an answer'); }
      }
      if (st.state === 'send' && cd && h) {
        st.f.b = t; st.f.cut = true; sig.push({ id: st.id, x: st.x, a: t, b: t + p.jam, kind: 'jam' }); st.state = 'jam'; st.until = t + p.jam; st.n++;
        say(t, `${st.id} hears a second signal while it is still sending: a collision. It stops its frame and sends a short jam signal, so that everyone notices.`, st, 'collision: jams');
      }
      if (st.state === 'jam' && t === st.until) {
        const max = 2 ** M.min(st.n, 10) - 1, k = draw(st, t, max, slot); st.state = 'wait';
        say(t, `${st.id} draws a number from 0 to ${max} and gets ${k}: ${k ? `it waits ${k} × ${slot} = ${k * slot} ticks` : 'it may try again at once'}.`, st, `waits ${k} × ${slot}`);
      }
      if (st.state === 'reply' && t === st.until) {
        const ok = ca ? st.f.acked : !damaged(st.f).length;
        if (ok) { st.state = 'done'; say(t, `${st.id} has its answer: the frame arrived whole.`, st, 'finished'); }
        else { st.n++; const max = ca ? 2 ** M.min(st.n + 2, 6) - 1 : 2 ** M.min(st.n, 10) - 1, k = draw(st, t, max, slot); st.state = ca ? 'listen' : 'wait'; st.count = k; st.fresh = false; st.idle = 0; st.told = false;
          say(t, `No answer reaches ${st.id}, so its frame was damaged. It draws ${k} from 0 to ${max} and will ${ca ? `let ${plural(k, 'quiet slot')} pass` : (k ? `wait ${k} × ${slot} = ${k * slot} ticks` : 'try again at once')}.`, st, ca ? `counts ${k} quiet slots` : `waits ${k} × ${slot}`); }
      }
      if (st.state === 'wait' && t === st.until) { st.state = p.mode === 'aloha' ? 'go' : 'listen'; st.told = false; }
      if (st.state === 'go') { say(t, st.n ? `${st.id} sends again.` : `${st.id} has a frame and sends it at once, without listening.`, st, 'sends'); send(st, t); }
      if (st.state === 'listen' && cd) {
        if (h) { if (!st.told) { st.told = true; say(t, `${st.id} ${st.n ? 'listens again' : 'has a frame'}, but the cable is busy where it stands. It waits.`, st, 'cable busy: waits'); } }
        else { say(t, `${st.id} hears nothing on the cable${st.n ? ' and tries again' : ', so it starts to send'}.`, st, 'sends'); send(st, t); }
      } else if (st.state === 'listen' && ca) {
        if (h) { st.idle = 0; if (st.fresh) { st.fresh = false; const k = draw(st, t, 7, slot); st.count = k; say(t, `${st.id} has a frame, but the channel is busy. It draws ${k} from 0 to 7: once the channel is quiet, it lets ${k} slots pass.`, st, `busy: will count ${k}`); } }
        else { st.idle++; const past = st.idle - DIFS; if (past > 0 && st.count > 0 && !st.fresh && past % slot === 0) st.count--; if (past >= 0 && (st.fresh || !(st.count > 0))) { say(t, st.fresh ? `${st.id} has heard nothing for ${DIFS} ticks, so it sends.` : `${st.id} has counted down to 0 on a quiet channel, so it sends.`, st, 'sends'); send(st, t); } }
      }
    }
    if (ca) for (const f of sig.filter((s) => s.kind === 'frame' && !s.checked)) { const to = goals(f)[0]; if (!to) { f.checked = true; continue; } if (t === f.b + M.abs(to.x - f.x) + 1) { f.checked = true; if (!hurt(f, to.x)) { const a = { id: to.id, x: to.x, a: t, b: t + ACK, kind: 'ack' }; sig.push(a); f.acked = true; say(t, `${to.id} received ${f.id}'s frame whole and answers with a short ACK.`, to, 'answers'); to.log.push([t + ACK, '']); } else say(t, `${to.id} received two signals at once and can read neither. It stays silent.`); } }
    if (S.every((s) => s.state === 'done' || s.state === 'quiet') && sig.every((s) => t >= s.b + D)) break;
  }
  ev.sort((a, b) => a.t - b.t); const beats = [];
  for (const e of ev) { const text = e.late ? e.late() : e.text, last = beats[beats.length - 1]; if (last && last.t === e.t) last.say += ' ' + text; else beats.push({ t: e.t, say: text }); }
  const frames = sig.filter((s) => s.kind === 'frame'), bad = frames.filter((f) => f.cut || damaged(f).length), used = frames.filter((f) => !bad.includes(f)).reduce((s, f) => s + f.b - f.a, 0);
  beats.push({ t, say: `All quiet at tick ${t}. ${plural(frames.length, 'frame')} started, ${bad.length} damaged. Useful sending filled ${M.round(100 * used / t)}% of the time.` });
  return { T: t, S, sig, beats, D, tries: frames.length, bad: bad.length, share: used / t };
}

function window_(p) {
  const kind = p.protocol, N = kind === 'stop' ? 1 : p.window, d = p.delay, TO = p.timeout || 2 * d + 2, P = p.packets, tx = [], ev = [], snap = [];
  let base = 0, next = 0, expect = 0, timer = null; const acked = new Set(), got = new Set(), own = {}; let lost = p.lose === 'none' ? -1 : +p.lose, lostAck = p.loseack === 'none' ? -1 : +p.loseack, resend = [];
  const say = (t, s) => ev.push({ t, s });
  let t = 0;
  for (; t < 400; t++) {
    for (const m of tx.filter((m) => !m.lost && m.a + d === t)) {
      if (m.kind === 'data') {
        const ack = (n, why) => { const gone = n === lostAck; if (gone) lostAck = -1; tx.push({ kind: 'ack', n, a: t, lost: gone }); say(t, why + (gone ? ` ACK ${n} is lost on the way.` : '')); };
        if (kind === 'sr') { const fresh = !got.has(m.n); got.add(m.n); const was = expect; while (got.has(expect)) expect++; ack(m.n, !fresh ? `Packet ${m.n} arrives a second time. The receiver throws the copy away and confirms it again.` : expect > was ? `Packet ${m.n} arrives.${expect - was > 1 ? ` Now ${was} to ${expect - 1} can be handed on together.` : ''}` : `Packet ${m.n} arrives, but ${expect} is missing. The receiver keeps ${m.n} aside and confirms it.`); }
        else if (m.n === expect) { got.add(m.n); expect++; ack(m.n, `Packet ${m.n} arrives in order. ACK ${m.n} means: everything up to ${m.n} is here.`); }
        else if (expect) ack(expect - 1, m.n > expect ? `Packet ${m.n} arrives, but the receiver waits for ${expect}. It throws ${m.n} away and repeats ACK ${expect - 1}.` : `Packet ${m.n} arrives a second time. The receiver throws it away and repeats ACK ${expect - 1}.`);
        else say(t, `Packet ${m.n} arrives, but the receiver waits for 0. It throws ${m.n} away.`);
      } else if (kind === 'sr') { acked.add(m.n); delete own[m.n]; while (acked.has(base)) base++; }
      else if (m.n >= base) { for (let i = base; i <= m.n; i++) acked.add(i); base = m.n + 1; if (next < base) next = base; timer = base < next ? t : null; if (base < P) say(t, `ACK ${m.n} moves the window${N > 1 && base < P - 1 ? `: it now holds ${base} to ${M.min(base + N, P) - 1}` : ` to ${base}`}.`); }
    }
    if (base >= P) { say(t, `The last ACK arrives at tick ${t}: every packet is delivered. ${tx.filter((m) => m.kind === 'data').length} packets were sent for ${P}.`); break; }
    if (kind === 'sr') { for (const n of Object.keys(own).map(Number)) if (t - own[n] >= TO) { delete own[n]; resend.push(n); say(t, `The timer of packet ${n} runs out. Only packet ${n} is sent again.`); } }
    else if (timer !== null && t - timer >= TO) { say(t, N === 1 ? `No ACK came within ${TO} ticks. Packet ${base} is sent again.` : `No ACK came for packet ${base} within ${TO} ticks. The sender goes back and sends ${base}${next - 1 > base ? ` to ${next - 1}` : ''} again.`); next = base; timer = null; }
    let n = resend.length ? resend.shift() : next < P && next < base + N ? next++ : null;
    if (n !== null) { const gone = n === lost; if (gone) lost = -1; const again = tx.some((m) => m.kind === 'data' && m.n === n); tx.push({ kind: 'data', n, a: t, lost: gone, again }); if (kind === 'sr') own[n] = t; else if (timer === null) timer = t; if (gone) say(t, `Packet ${n} is sent, and lost on the way. Nobody knows yet.`); else if (t === 0) say(t, N > 1 ? `The window allows ${N} packets on the way at once. The sender starts with 0.` : 'The sender sends packet 0 and stops until its ACK comes.'); }
    snap[t] = { base, next, expect, acked: new Set(acked), got: new Set(got) };
  }
  snap[t] = { base, next, expect, acked: new Set(acked), got: new Set(got) }; const beats = [];
  for (const e of ev) { const l = beats[beats.length - 1]; if (l && l.t === e.t) l.say += ' ' + e.s; else beats.push({ t: e.t, say: e.s }); }
  return { T: t, tx, snap, beats, d, N, P, sent: tx.filter((m) => m.kind === 'data').length };
}

function schedule(p) {
  const J = Object.entries(p.jobs).map(([id, [at, need, pri]], i) => ({ id, at, need, pri: pri ?? 9, left: need, i })), segs = [], beats = [], rule = p.rule, pre = rule === 'srtf';
  let q = [], cur = null, slice = 0, t = 0, end = {}; const say = (x) => { const l = beats[beats.length - 1]; if (l && l.t === t) l.say += ' ' + x; else beats.push({ t, say: x }); };
  const rank = { fcfs: () => 0, rr: () => 0, sjf: (j) => j.need, srtf: (j) => j.left, priority: (j) => j.pri }[rule], best = () => q.reduce((a, b) => rank(b) < rank(a) ? b : a);
  const why = (j, others) => others ? { fcfs: 'it came first', rr: 'it is next in line', sjf: `it needs the least time, ${j.need}`, srtf: `it has the least time left, ${j.left}`, priority: `its priority, ${j.pri}, goes first` }[rule] : 'nobody else is waiting';
  for (; t < 400; t++) {
    const came = J.filter((j) => j.at === t); q.push(...came); if (came.length) say(`${came.map((j) => j.id).join(' and ')} ${came.length > 1 ? 'arrive' : 'arrives'}.`);
    if (cur && !cur.left) { end[cur.id] = t; say(`${cur.id} is finished.`); cur = null; }
    else if (cur && rule === 'rr' && slice === p.quantum) { if (q.length) { say(`${cur.id} has used its ${p.quantum} ticks and goes to the back of the line.`); q.push(cur); cur = null; } else slice = 0; }
    else if (cur && pre && q.length && best().left < cur.left) { say(`${best().id} needs ${best().left}, less than the ${cur.left} that ${cur.id} still needs, so ${cur.id} must stop.`); q.push(cur); cur = null; }
    if (!cur && q.length) { const j = best(), many = q.length > 1; q = q.filter((x) => x !== j); cur = j; slice = 0; say(`${j.id} runs: ${why(j, many)}.`); segs.push({ id: j.id, a: t, b: t }); }
    if (!cur && J.every((j) => !j.left)) break;
    if (cur) { cur.left--; slice++; segs[segs.length - 1].b = t + 1; }
  }
  const wait = Object.fromEntries(J.map((j) => [j.id, end[j.id] - j.at - j.need])), mean = J.reduce((s, j) => s + wait[j.id], 0) / J.length;
  say(`Everything is done at tick ${t}. Mean waiting time: ${num(mean)} ticks. Mean time from arrival to finish: ${num(J.reduce((s, j) => s + end[j.id] - j.at, 0) / J.length)}.`);
  return { T: t, J, segs, beats, end, wait, mean };
}

function sort(p) {
  const a = p.values.map((v, i) => ({ v, i })), n = a.length, S = [], done = new Set(); let looks = 0, moves = 0;
  const put = (say, look = [], more = {}) => S.push({ order: a.map((x) => x.i), look: look.map((k) => a[k] && a[k].i), done: [...done], looks, moves, say, ...more });
  const swap = (i, j) => { [a[i], a[j]] = [a[j], a[i]]; moves++; };
  put('The values as they stand.');
  if (p.by === 'bubble') for (let e = n - 1; e >= 0; e--) { let any = false; for (let i = 0; i < e; i++) { looks++; const x = a[i].v, y = a[i + 1].v; if (x > y) { put(`${x} is greater than its neighbour ${y}, so they must change places.`, [i, i + 1]); swap(i, i + 1); any = true; put(`${x} and ${y} have changed places.`, [i, i + 1]); } else put(`${x} and ${y} are in order. Nothing moves.`, [i, i + 1]); }
    if (!any) { a.forEach((x) => done.add(x.i)); put(e ? 'A whole round passed without a change, so everything is in order.' : 'Only the smallest is left, and it is in its place.'); break; } done.add(a[e].i); put(`The greatest of the rest, ${a[e].v}, has reached its place.`); }
  else if (p.by === 'insertion') { done.add(a[0].i); put(`One value alone is in order: ${a[0].v}.`); for (let i = 1; i < n; i++) { const v = a[i].v; let j = i; put(`Take ${v} and find its place on the left.`, [i]); while (j > 0) { looks++; const u = a[j - 1].v; if (u <= v) { put(`${u} is not greater than ${v}, so ${v} stays here.`, [j - 1, j]); break; } swap(j, j - 1); put(`${u} is greater than ${v}: ${u} moves right.`, [j - 1, j]); j--; } done.add(a[j].i); } put('Every value has found its place.'); }
  else if (p.by === 'selection') { for (let i = 0; i < n - 1; i++) { let m = i; for (let j = i + 1; j < n; j++) { looks++; const x = a[j].v < a[m].v; put(x ? `${a[j].v} is smaller than ${a[m].v}: remember it instead.` : `${a[j].v} is not smaller than ${a[m].v}.`, [m, j]); if (x) m = j; } const v = a[m].v; if (m !== i) swap(i, m); done.add(a[i].i); put(m !== i ? `The smallest of the rest, ${v}, goes to place ${i + 1}.` : `${v} already stands in its place.`, [i]); } done.add(a[n - 1].i); put('The last value has no other place left.'); }
  else { const go = (l, r) => { if (l > r) return; if (l === r) { done.add(a[l].i); put(`${a[l].v} is alone, so it is in its place.`, [l]); return; } const v = a[r].v; put(`Take the last value of this part, ${v}, as the pivot.`, [r], { part: [l, r] }); let k = l; for (let j = l; j < r; j++) { looks++; const x = a[j].v; if (x < v) { if (j !== k) swap(j, k); put(`${x} is smaller than ${v}: it goes to the left side.`, [k, r], { part: [l, r] }); k++; } else put(`${x} is not smaller than ${v}: it stays on the right side.`, [j, r], { part: [l, r] }); } if (k !== r) swap(k, r); done.add(a[k].i); put(`The pivot ${v} goes between the two sides. It never moves again.`, [k], { part: [l, r] }); go(l, k - 1); go(k + 1, r); }; go(0, n - 1); }
  put(`Sorted. ${plural(looks, 'comparison')}, ${plural(moves, 'swap')}.`);
  return { T: S.length - 1, S, looks, moves, sorted: a.map((x) => x.v), beats: S.map((s, t) => ({ t, say: s.say })) };
}

/* ---------------------------------------------------------------- drawing one moment of a film. W is the room in pixels. */
const DRAW = {
  csma(r, p) {
    const color = Object.fromEntries(r.S.map((s, i) => [s.id, i])), lo = M.min(...r.S.map((s) => s.x)), hi = M.max(...r.S.map((s) => s.x)), ca = p.mode === 'csma-ca', k = ++uid;
    return (t, W) => {
      const L = 58, R = W - 40, top = 96, H2 = W < 310 ? clamp(r.T * 2.8, 150, 230) : phone() ? clamp(r.T * 3, 160, 236) : clamp(r.T * 4.2, 190, 330), H = top + 34 + H2 + 14, px = (x) => L + (x - lo) / (hi - lo) * (R - L), py = (v) => top + 34 + v / r.T * H2;
      let s = `<defs><clipPath id="n${k}"><rect x="0" y="${top + 34}" width="${W}" height="${(t / r.T * H2).toFixed(1)}"/></clipPath><pattern id="x${k}" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" class="crash"/><path d="M0 0v7" class="crash2"/></pattern>`, body = '';
      const on = (g, x) => { const d = M.abs(x - g.x); return !(ca && p.reach && d > p.reach) && t >= g.a + d && t < g.b + d; }, N = 240, runs = []; // what is on the wire at this moment
      for (let i = 0; i < N; i++) { const x = lo + (i + .5) / N * (hi - lo), here = [...new Set(r.sig.filter((g) => on(g, x)).map((g) => g.id))], key = here.length > 1 ? 'X' : here[0] ?? '', l = runs[runs.length - 1]; if (l && l.key === key) l.to = i + 1; else runs.push({ key, from: i, to: i + 1 }); }
      let w = rect(L - 8, top - 8, R - L + 16, 16, 'wire'); for (const u of runs) if (u.key !== '') w += rect(L + u.from / N * (R - L), top - 8, (u.to - u.from) / N * (R - L) + .5, 16, u.key === 'X' ? '' : 'c' + color[u.key], u.key === 'X' ? `fill="url(#x${k})"` : ''); w += rect(L - 8, top - 8, R - L + 16, 16, 'wire-edge');
      const shape = (g) => { const side = (e) => { const far = ca && p.reach ? M.sign(e - g.x) * M.min(M.abs(e - g.x), p.reach) + g.x : e, d = M.abs(far - g.x); return [[px(g.x), py(g.a)], [px(far), py(g.a + d)], [px(far), py(g.b + d)], [px(g.x), py(g.b)]]; }; const a = side(lo), b = side(hi); return 'M' + [a[1], a[0], b[1], b[2], b[3], a[2]].map((q) => q.map((v) => v.toFixed(1)).join(' ')).join('L') + 'Z'; };
      r.sig.forEach((g, i) => { s += `<clipPath id="s${k}-${i}"><path d="${shape(g)}"/></clipPath>`; body += line(shape(g), `c${color[g.id]} sigedge${g.kind === 'jam' ? ' jam' : ''}`); });
      r.sig.forEach((g, i) => r.sig.forEach((h, j) => { if (j > i && h.id !== g.id && g.a < h.b + r.D && h.a < g.b + r.D) body += `<path clip-path="url(#s${k}-${i})" fill="url(#x${k})" d="${shape(h)}"/>`; }));
      s += '</defs>' + w + rect(L - 8, top + 34, R - L + 16, H2, 'plotbg');
      for (const v of ticks(0, r.T, 6)) s += txt(L - 14, py(v) + 4, v, { a: 'end', s: 12 }) + line(`M${L - 8} ${py(v).toFixed(1)}H${R + 8}`, 'grid');
      s += `<g clip-path="url(#n${k})">${body}</g>` + txt(4, top + 26, 'tick', { a: 'start', c: 't', s: 12 });
      const room = (R - L) / M.max(1, r.S.length - 1);
      r.S.forEach((q, i) => { const x = px(q.x), now = q.log.filter((e) => e[0] <= t).pop()[1] || '', w2 = 19; s += line(`M${x.toFixed(1)} ${top - 30}V${top - 8}M${x.toFixed(1)} ${top + 34}V${top + 34 + H2}`, 'post') + rect(x - w2, top - 62, 38, 32, `box c${color[q.id]}`) + txt(x, top - 41, q.id, { c: 't', s: 15 });
        const words = /^collision/.test(now) ? 'jams' : /^waits for/.test(now) ? 'answer?' : /busy/.test(now) ? 'busy' : now; if (words) { const wd = words.length * 7.3 + 10, cx = clamp(x, wd / 2 + 2, W - wd / 2 - 2); s += rect(cx - wd / 2, 2, wd, 21, /jams/.test(words) ? 'tag bad' : 'tag') + txt(cx, 17, words, { s: 12 }); } });
      s += line(`M${L - 8} ${py(t).toFixed(1)}H${R + 8}`, 'now');
      return svg(W, M.ceil(H), s);
    };
  },
  window(r) {
    return (t, W) => {
      const L = 74, R = W - 74, cell = M.min(30, (W - 100) / r.P), y0 = 92, H2 = W < 310 ? clamp(r.T * 10.5, 180, 360) : phone() ? clamp(r.T * 10.5, 200, 330) : clamp(r.T * 13, 220, 460), fs = clamp(H2 / r.T - .5, 8.5, 12.5), H = y0 + H2 + 24, py = (v) => y0 + 8 + v / r.T * H2, q = r.snap[M.min(r.T, M.floor(t))] || r.snap[r.T]; let s = '';
      const row = (y, name, cls) => { s += txt(4, y + 18, name, { a: 'start', c: 't', s: 12.5 }); for (let i = 0; i < r.P; i++) s += rect(86 + i * cell, y, cell - 3, 25, 'box ' + cls(i)) + txt(86 + i * cell + (cell - 3) / 2, y + 17, i, { c: 't' }); };
      row(6, 'Sender', (i) => q.acked.has(i) ? 'okay' : i < q.next ? 'hot' : ''); row(46, 'Receiver', (i) => i < q.expect ? 'okay' : q.got.has(i) ? 'c0' : '');
      if (q.base < r.P) s += rect(86 + q.base * cell - 3, 2, M.min(r.N, r.P - q.base) * cell + 3, 33, 'frame-now');
      s += line(`M${L} ${y0}V${y0 + H2 + 14}M${R} ${y0}V${y0 + H2 + 14}`, 'post2');
      for (const v of ticks(0, r.T, H2 / 60)) s += txt(L - 40, py(v) + 4, v, { a: 'end', s: 12 });
      for (const m of r.tx) { if (t < m.a) continue; const data = m.kind === 'data', u = clamp((t - m.a) / r.d, 0, m.lost ? .55 : 1), x0 = data ? L : R, x1 = data ? R : L, x = x0 + (x1 - x0) * u, y = py(m.a + r.d * u), c = data ? m.again ? 'sent again' : 'sent' : 'sent ack';
        s += line(`M${x0} ${py(m.a).toFixed(1)}L${x.toFixed(1)} ${y.toFixed(1)}`, c);
        if (m.lost && u >= .55) s += line(`M${x - 7} ${y - 7}l14 14m0 -14l-14 14`, 'cross'); else if (u < 1) s += rect(x - 15, y - 11, 30, 22, data ? 'box hot' : 'box okay') + txt(x, y + 5, m.n, { c: 't' });
        const lab = data ? String(m.n) : 'ACK ' + m.n; s += txt(data ? x0 - 8 : x0 + 8, py(m.a) + 4, lab, { a: data ? 'end' : 'start', s: fs, c: 't' }); }
      return svg(W, M.ceil(H), s + line(`M${L - 6} ${py(t).toFixed(1)}H${R + 6}`, 'now'));
    };
  },
  schedule(r) {
    const c = Object.fromEntries(r.J.map((j, i) => [j.id, i]));
    return (t, W) => {
      const L = 54, R = W - 12, top = 66, rh = 34, H = top + r.J.length * rh + 34, px = (v) => L + v / r.T * (R - L), now = r.segs.find((g) => t >= g.a && t < g.b); let s = '';
      s += txt(4, 27, 'CPU', { a: 'start', c: 't' }) + rect(L, 8, 62, 30, 'box ' + (now ? 'c' + c[now.id] : '')) + txt(L + 31, 28, now ? now.id : 'idle', { c: 't' });
      const line_ = r.J.filter((j) => j.at <= t && !(now && now.id === j.id) && !(r.end[j.id] <= t)), last = (j) => M.max(j.at, ...r.segs.filter((g) => g.id === j.id && g.b <= t).map((g) => g.b)); line_.sort((a, b) => last(a) - last(b) || a.i - b.i);
      s += txt(L + 84, 27, 'waiting', { a: 'start', c: 't2' }); line_.forEach((j, i) => { s += rect(L + 150 + i * 44, 10, 38, 26, 'box c' + c[j.id]) + txt(L + 169 + i * 44, 28, j.id, { c: 't' }); });
      for (const v of ticks(0, r.T, (R - L) / 44)) s += line(`M${px(v).toFixed(1)} ${top - 8}V${H - 28}`, 'grid') + txt(px(v), H - 12, v, { s: 12 });
      r.J.forEach((j, i) => { const y = top + i * rh, stop = M.min(t, r.end[j.id]); s += txt(4, y + 18, j.id, { a: 'start', c: 't' }); if (t > j.at) s += rect(px(j.at), y + 9, px(stop) - px(j.at), 8, 'idle'); for (const g of r.segs) if (g.id === j.id && t > g.a) s += rect(px(g.a), y, px(M.min(t, g.b)) - px(g.a), 26, 'box c' + c[j.id]); if (t >= j.at) s += line(`M${px(j.at).toFixed(1)} ${y - 3}v32`, 'post'); });
      return svg(W, H, s + line(`M${px(t).toFixed(1)} ${top - 10}V${H - 26}`, 'now'));
    };
  },
  sort(r, p) {
    const max = M.max(...p.values);
    return (t, W) => {
      const n = p.values.length, w = M.min(64, (W - 20) / n), x0 = (W - w * n) / 2, H = 214, i = M.floor(t), a = r.S[i], b = r.S[M.min(i + 1, r.T)], u = ease(t - i), base = 172; let s = '';
      const q = u > .5 ? b : a; if (q.part) s += rect(x0 + q.part[0] * w - 2, 4, (q.part[1] - q.part[0] + 1) * w + 4, base + 26, 'part');
      p.values.forEach((v, id) => { const from = a.order.indexOf(id), to = b.order.indexOf(id), x = x0 + (from + (to - from) * u) * w, h = 18 + v / max * 124, up = from !== to ? M.sin(M.PI * u) * 12 : 0; s += rect(x + 3, base - h - up, w - 6, h, 'box ' + (q.look.includes(id) ? 'hot' : q.done.includes(id) ? 'okay' : '')) + txt(x + w / 2, base + 19 - up * .2, v, { c: 't', s: 15 }); });
      return svg(W, H, s + txt(W / 2, H - 4, `${plural(q.looks, 'comparison')}, ${plural(q.moves, 'swap')}`, { s: 12.5 }));
    };
  },
  film(r, all) {
    return (t, W) => {
      const p = all.slim && W < 500 ? { ...all, ...all.slim } : all; // a phone gets the drawing that runs downwards
      const i = M.min(p.beats.length - 1, M.floor(t)), b = p.beats[i], u = clamp((t - i) / .62, 0, 1), state = {}; let s = '';
      p.beats.slice(0, i + 1).forEach((x, k) => { if (k < i || u >= .5) Object.assign(state, x.state); });
      for (const k in state) if (p.under[k]) s += txt(...p.under[k], state[k], { s: 13 });
      const lit = b.glow[0] || Object.keys(b.state)[0]; const moves = p.ways[i]; r.at = moves.length ? null : lit && p.under[lit] ? p.under[lit][0] : null; // where to look
      for (const m of moves) { let len = 0; const seg = m.pts.slice(1).map((q, j) => { const d = M.hypot(q[0] - m.pts[j][0], q[1] - m.pts[j][1]); len += d; return d; }); let go = len * ease(u) * (m.lost ? .55 : 1), at = m.pts[0]; for (let j = 0; j < seg.length; j++) { const q = m.pts[j], z = m.pts[j + 1]; if (go <= seg[j] || j === seg.length - 1) { const f = seg[j] ? M.min(1, go / seg[j]) : 1; at = [q[0] + (z[0] - q[0]) * f, q[1] + (z[1] - q[1]) * f]; break; } go -= seg[j]; }
        r.at = at[0]; const wd = M.max(26, m.text.length * 7.9 + 14); if (m.lost && u >= 1) s += line(`M${at[0] - 10} ${at[1] - 10}l20 20m0 -20l-20 20`, 'cross'); else if (u < 1) s += rect(at[0] - wd / 2, at[1] - 13, wd, 26, 'box hot') + txt(at[0], at[1] + 5, m.text, { c: 't' }); }
      let base = p.svg.replace('</svg>', `<g>${s}</g></svg>`);
      for (const k of b.glow) base = base.replace(new RegExp(`(<g class="node)(" data-id="${k}">)`), '$1 lit$2');
      const own = +/ width="(\d+)/.exec(p.svg)[1]; return base.replace('class="fig"', `class="fig live" style="max-width:none;width:${M.min(own, M.max(W || own, own * (W < 500 ? .72 : .82)))}px"`);
    };
  },
};
const SIM = { csma, window: window_, schedule, sort, film: (p) => ({ T: p.beats.length - .01, beats: p.beats.map((b, i) => ({ t: i, stop: i + .99, say: b.say, html: true })) }) };
const RATE = { csma: 7, window: 4, schedule: 2.2, sort: 1.8, film: .62 }; // ticks a second

/* ---------------------------------------------------------------- the player */
function film(fig, still) {
  const d = JSON.parse(fig.dataset.scene), first = JSON.stringify(d.p); let p = d.p, r, draw, t = 0, on = 0, last = 0, hold = 0, speed = 1, goal = null;
  const get = (k) => k.split('.').reduce((o, x) => o[x], p), put = (k, v) => { const path = k.split('.'), end = path.pop(); path.reduce((o, x) => o[x], p)[end] = v; };
  const knob = (k) => k.pick ? `<label><span>${esc(k.label)}</span><select data-k="${k.path}">${k.pick.map(([v, n]) => `<option value="${esc(v)}">${esc(n)}</option>`).join('')}</select></label>` : k.list ? `<label class="wide"><span>${esc(k.label)}</span><input type="text" data-k="${k.path}" inputmode="numeric"></label>` : `<label><span>${esc(k.label)}<output></output></span><input type="range" data-k="${k.path}" min="${k.min}" max="${k.max}" step="${k.step}"></label>`;
  if (still && d.cases) { // paper: the cases side by side, each at the moment that matters
    const list = el(`<ol class="cases n1${d.cases.length === 3 ? ' three' : ''}"></ol>`); fig.append(list);
    for (const c of d.cases) { p = JSON.parse(first); for (const k in c.set) put(k, c.set[k]); const q = SIM[d.kind](p), when = M.min(c.at ?? q.T, q.T), near = q.beats.filter((b) => b.t <= when).slice(-2); if (c.at != null && d.kind !== 'sort') q.T = M.min(q.T, M.ceil(when * 1.25)); // the picture ends soon after the moment that matters
      list.append(el(`<li><h5>${esc(c.name)}</h5><div class="pic">${DRAW[d.kind](q, p)(when, 306)}</div><div class="say">${c.say}</div>${d.kind === 'sort' ? '' : `<ul class="told">${near.map((b) => `<li><b>${b.t}</b> ${esc(b.say)}</li>`).join('')}</ul>`}</li>`)); }
    return; }
  fig.append(el(`<div class="deck">${d.cases ? picks(d.cases) : ''}${d.knobs.length && !still ? `<div class="ins">${d.knobs.map(knob).join('')}</div>` : ''}<div class="pic scene"></div>${d.kind === 'csma' ? '<ul class="legend"><li><svg class="fig" width="26" height="14" aria-hidden="true"><rect class="crash" width="26" height="14"/><path class="crash2" d="M3 14L13 0M13 14L23 0"/></svg>two signals mixed</li><li><svg class="fig" width="26" height="14" aria-hidden="true"><rect class="jam" width="26" height="14"/></svg>jam signal</li></ul>' : ''}<div class="say"></div>${still ? '' : `<div class="ctl film-ctl"><button class="btn" data-by="-1">Back</button><button class="btn go" data-run>Play</button><button class="btn" data-by="1">Next</button><input type="range" class="scrub" min="0" step="any" aria-label="Moment in the film"><select class="speed" aria-label="Speed"><option value=".5">half speed</option><option value="1" selected>normal</option><option value="2">double</option></select><span class="at"></span></div>`}</div>`));
  const pic = $('.pic', fig), say = $('.say', fig), scrub = $('.scrub', fig), runb = $('[data-run]', fig), at = $('.ctl .at', fig);
  const stop = (b) => b.stop ?? b.t, beat = () => { let k = 0; r.beats.forEach((b, i) => { if (b.t <= t + 1e-6) k = i; }); return k; };
  let told = -1;
  const words = (b) => b.html ? b.say : `<p>${esc(b.say)}</p>`, room = () => { if (still) return; const was = say.innerHTML; let h = 0; say.style.minHeight = ''; for (const b of r.beats) { say.innerHTML = words(b); h = M.max(h, say.offsetHeight); } say.innerHTML = was; say.style.minHeight = h + 'px'; };
  const show = () => { pic.innerHTML = draw(t, M.max(280, pic.clientWidth - 24 || 600)); if (r.at != null && pic.scrollWidth > pic.clientWidth + 2) { const v = $('svg', pic), box = v.viewBox.baseVal; pic.scrollLeft = (r.at - box.x) * v.clientWidth / box.width - pic.clientWidth / 2 + 12; } // on a small screen the view follows the packet
    const k = beat(); if (k !== told) { told = k; say.innerHTML = words(r.beats[k]); } if (still) return; scrub.value = t; at.textContent = `${k + 1} of ${r.beats.length}`; $('[data-by="-1"]', fig).disabled = t <= 0; $('[data-by="1"]', fig).disabled = t >= r.T - 1e-6; scrub.setAttribute('aria-valuetext', `step ${k + 1} of ${r.beats.length}`); };
  const quit = () => { cancelAnimationFrame(on); on = 0; goal = null; if (runb) runb.textContent = 'Play'; };
  const read = (k) => clamp(r.beats[k].say.replace(/<[^>]*>/g, '').split(/\s+/).length * .27, 1.1, 7); // seconds to read the words
  const tick = (now) => { const dt = clamp((now - last) / 1000, 0, .1) * speed; last = now;
    if (hold > 0) hold -= dt; else { const before = t; t = M.min(r.T, t + dt * RATE[d.kind]);
      const mark = r.beats.find((b) => stop(b) > before + 1e-6 && stop(b) <= t + 1e-6);
      if (goal !== null && t >= goal - 1e-6) { t = M.min(r.T, goal); show(); return quit(); }
      if (mark && goal === null) { t = M.max(t, stop(mark)); hold = read(r.beats.indexOf(mark)); }
      show(); if (t >= r.T && hold <= 0) return quit(); }
    on = requestAnimationFrame(tick); };
  const start = () => { last = performance.now(); on = requestAnimationFrame(tick); };
  const by = (n) => { const from = goal; quit(); hold = 0; if (from !== null) t = from;
    if (n < 0) { const b = r.beats.filter((x) => stop(x) < t - 1e-6).pop(); t = b ? stop(b) : 0; return show(); }
    const b = r.beats.find((x) => stop(x) > t + 1e-6); goal = b ? stop(b) : r.T; if (calm()) { t = goal; goal = null; return show(); } start(); };
  const make = () => { r = SIM[d.kind](p); draw = DRAW[d.kind](r, p); told = -1; t = M.min(t, r.T); if (still) return; room(); scrub.max = r.T; $$('[data-k]', fig).forEach((i) => { const v = get(i.dataset.k); if (i !== document.activeElement || i.type !== 'text') i.value = Array.isArray(v) ? v.join(', ') : v; const o = $('output', i.parentNode); if (o) o.textContent = v; }); };
  make(); if (still) { t = r.T; if (d.kind === 'film') { const size = (k) => +new RegExp(` ${k}="(\\d+)`).exec(d.p.svg)[1], row = d.p.slim && size('height') < size('width') * .4; // a row of boxes is printed as a row, over the whole width
    pic.remove(); say.remove(); fig.querySelector('.deck').append(el(`<ol class="stills${row ? ' one' : ''}">${r.beats.map((b, i) => `<li><div class="pic">${draw(i + (d.p.ways[i].length ? .3 : .95), row ? 640 : 300).replace(/style="[^"]*"/, '')}</div><div class="say">${b.say}</div></li>`).join('')}</ol>`)); return; } return; }
  show();
  $$('[data-case]', fig).forEach((b) => { b.onclick = () => { quit(); hold = 0; p = JSON.parse(first); const c = d.cases[b.dataset.case]; for (const k in c.set) put(k, c.set[k]); t = 0; chosen(fig, +b.dataset.case, d.cases); make(); show(); if (!calm()) runb.click(); }; });
  runb.onclick = () => { if (on) return quit(); if (t >= r.T - 1e-6) t = 0; if (calm()) return by(1); hold = t === 0 && stop(r.beats[0]) === 0 ? read(0) : 0; goal = null; runb.textContent = 'Pause'; start(); };
  $$('[data-by]', fig).forEach((b) => { b.onclick = () => by(+b.dataset.by); });
  scrub.oninput = () => { quit(); hold = 0; t = +scrub.value; show(); };
  $('.speed', fig).onchange = (e) => { speed = +e.target.value; };
  fig.addEventListener('input', (e) => { const k = e.target.dataset.k; if (!k) return; let v = e.target.value; const spec = d.knobs.find((x) => x.path === k);
    if (spec.list) { v = v.split(/[\s,]+/).filter(Boolean).map(Number); const fine = v.length >= 2 && v.length <= 10 && v.every((x) => Number.isInteger(x) && x > 0 && x < 100); e.target.setAttribute('aria-invalid', !fine); if (!fine) return; } else if (!spec.pick) v = +v;
    quit(); hold = 0; if (d.cases) chosen(fig, null, d.cases); p = JSON.parse(JSON.stringify(p)); put(k, v); t = 0; make(); show(); });
  fig.tabIndex = 0; fig.setAttribute('role', 'group');
  fig.addEventListener('keydown', (e) => { if (/INPUT|SELECT|BUTTON/.test(e.target.tagName)) return; if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') { e.preventDefault(); by(e.key === 'ArrowRight' ? 1 : -1); } if (e.key === ' ') { e.preventDefault(); runb.click(); } });
  document.addEventListener('visibilitychange', () => { if (document.hidden) quit(); }); addEventListener('hashchange', quit);
  wide(pic, () => { room(); show(); }); document.fonts.ready.then(() => { room(); show(); }); // captions are measured again in the real letters
  fig.film = { T: r.T, first, beats: () => r.beats, seek: (x) => { quit(); t = x; show(); }, plan: () => { const out = [[0, read(0)]]; let x = 0; for (const b of r.beats.slice(stop(r.beats[0]) ? 0 : 1)) { const to = stop(b), n = M.max(1, M.round((to - x) / RATE[d.kind] * 10)); for (let i = 1; i <= n; i++) out.push([x + (to - x) * i / n, i === n ? read(r.beats.indexOf(b)) : .1]); x = to; } return out; } };
}
return { play, film, sim: SIM, F, calc, num };
})();
