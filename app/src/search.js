// Ranking for the palette. A title beats the text; the whole title beats its start, its start a later word, a later word the middle of one.
const word = /[\p{L}\p{N}]/u;
export function rank(title, q) {
  const t = title.toLowerCase(), k = t.indexOf(q);
  if (t === q) return 6;
  if (k === 0) return 5;
  for (let i = k; i > 0; i = t.indexOf(q, i + 1)) if (!word.test(t[i - 1])) return 4;
  if (k > 0) return 3;
  const w = q.split(/\s+/);
  return w.length > 1 && w.every((x) => t.includes(x)) ? 2 : 0;
}
/** Where the words stand in a text: [before, found, after], or null. */
export function find(text, q) {
  const t = text.toLowerCase(); let k = t.indexOf(q), n = q.length;
  for (let i = k; i > 0; i = t.indexOf(q, i + 1)) if (!word.test(t[i - 1])) { k = i; break; } // the start of a word reads better than its middle
  if (k < 0) { const w = q.split(/\s+/); if (w.length < 2 || !w.every((x) => x.length > 1 && t.includes(x))) return null; const long = w.sort((a, b) => b.length - a.length)[0]; k = t.indexOf(long); n = long.length; }
  let from = Math.max(0, k - 36); if (from) from = Math.max(from, Math.min(k, text.indexOf(' ', from) + 1));
  return [(from ? '… ' : '') + text.slice(from, k), text.slice(k, k + n), text.slice(k + n, k + n + 70).replace(/\s+\S*$/, '') + ' …'];
}
/** groups: [{name, rows: [{title, also}], most}] -> the same with only what fits, best first, the group with the best title first */
export function sift(groups, query) {
  const q = query.trim().toLowerCase().replace(/\s+/g, ' ');
  if (!q) return null;
  return groups.map((g, n) => {
    const rows = g.rows.map((x, i) => ({ x, i, r: rank(x.title, q) || (x.also && rank(x.also, q) ? 1 : 0) })).filter((o) => o.r).sort((a, b) => b.r - a.r || a.i - b.i);
    return { name: g.name, rows: rows.slice(0, g.most || 8).map((o) => o.x), best: rows.length ? rows[0].r : 0, n };
  }).filter((g) => g.best).sort((a, b) => b.best - a.best || a.n - b.n);
}
