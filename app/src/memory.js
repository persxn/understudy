// What the reader knows, worked out from the log and nothing else. No page, no clock of its own: every function is told the time in seconds.
// docs/contract.md holds the rules; 'us reader' follows the same ones in Python.
import { fsrs, createEmptyCard } from 'ts-fsrs';

const F = fsrs({ request_retention: 0.9, maximum_interval: 365, enable_fuzz: false, enable_short_term: false });
const MS = 864e5, W = 0.1542, FACTOR = 0.9 ** (-1 / W) - 1;
export const SESSION = 600, NEW = 8, CARD = 12, TASK = 180, FADING = 0.8, SAVE_AFTER = 7;

// Days are the reader's own calendar days, counted from 1970. FSRS sees each as a whole day, so 23:00 to 8:00 is one day and a clock change is none.
export const day = (t) => { const d = new Date(t * 1000); return Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / MS; };
export const dayStart = (n) => { const u = new Date(n * MS); return new Date(u.getUTCFullYear(), u.getUTCMonth(), u.getUTCDate()).getTime() / 1000; };

/** One answer: the memory before it, and after. A wrong answer the reader was sure of, or a problem not solved, returns tomorrow. */
export function step(before, { t, r, s }, strict = false) {
  const today = Math.max(day(t), before ? before.on : 0), at = new Date(today * MS);
  const { card } = F.next(before ? before.card : createEmptyCard(at), at, r);
  const wait = r === 1 && (s || strict) ? 1 : card.scheduled_days;
  return { card, s: card.stability, d: card.difficulty, due: today + wait, on: today, first: before ? before.first : today, last: t, r };
}
export const recall = (m, now) => (1 + FACTOR * Math.max(0, now - m.last) / 86400 / m.s) ** -W;

/** Lists of the book by name, made once. A kind of problem is remembered as a whole; its questions take turns. */
export function index(learn) {
  const by = (rows, keys) => { const m = new Map(); for (const x of rows) for (const k of keys(x)) m.has(k) ? m.get(k).push(x) : m.set(k, [x]); return m; };
  const kind = (x) => x.ref.slice(0, x.ref.lastIndexOf('/')) + '|' + (x.method || x.ref);
  return { learn, kind: new Map(learn.tasks.map((x) => [x.ref, kind(x)])), kinds: by(learn.tasks, (x) => [kind(x)]), cards: by(learn.cards, (x) => x.terms), tasks: by(learn.tasks, (x) => x.terms), card: new Map(learn.cards.map((x) => [x.ref, x])), task: new Map(learn.tasks.map((x) => [x.ref, x])), idea: new Map(learn.ideas.map((x) => [x.ref, x])), section: new Map(learn.sections.map((x) => [x.ref, x])), chapter: new Map(learn.chapters.map((x) => [x.ref, x])) };
}

// Replaying is cheap, but not free: each name keeps its result until one of its own entries changes.
const kept = new Map();
function replay(key, list, strict) {
  const sign = list.map((x) => x.i).join(), old = kept.get(key);
  if (old && old.sign === sign) return old.m;
  const m = list.reduce((b, x) => step(b, x, strict), null);
  kept.set(key, { sign, m });
  return m;
}
export function remember(log, ix) {
  const off = new Set(log.filter((x) => x.k === 'undo').map((x) => x.ref)), live = log.filter((x) => x.k !== 'undo' && !off.has(x.i));
  const read = new Map(), cards = new Map(), tasks = new Map(), kinds = new Map(), put = (m, k, x) => (m.has(k) ? m.get(k).push(x) : m.set(k, [x]));
  for (const x of live) {
    if (x.k === 'read') read.has(x.ref) || read.set(x.ref, x.t);
    else if (![1, 2, 3, 4].includes(x.r)) continue;
    else if (x.k === 'card') put(cards, x.ref, x);
    else { put(tasks, x.ref, x); put(kinds, ix.kind.get(x.ref) || x.ref, x); }
  }
  const all = (m, name, strict) => new Map([...m].map(([k, l]) => [k, replay(name + k, l, strict)]));
  return { live, read, answers: cards, tasks, tries: kinds, cards: all(cards, 'c ', false), kinds: all(kinds, 't ', true) };
}

/** Seconds a card costs this reader: the middle of what they took before today, so that the size of a day does not change during it. */
export function pace(mem, now) {
  const today = day(now), ms = mem.live.filter((x) => x.k === 'card' && x.ms > 0 && day(x.t) < today).slice(-200).map((x) => x.ms / 1000).sort((a, b) => a - b);
  return ms.length < 10 ? CARD : Math.min(60, Math.max(4, ms[ms.length >> 1]));
}

/** Today's session: due cards, the likeliest forgotten first; then new ones, in the order they were read; then one problem that is due. */
export function plan(ix, mem, now, more = false) {
  const today = day(now), cost = pace(mem, now), mine = ix.learn.cards.filter((c) => c.core && mem.read.has(c.sec));
  const known = [...mem.cards.values()], news = Math.max(0, NEW - known.filter((m) => m.first === today).length);
  const tried = [...mem.tries.values()].some((l) => day(l[l.length - 1].t) === today && day(l[0].t) < today);
  const ripe = tried ? [] : [...mem.kinds].filter(([k, m]) => ix.kinds.has(k) && m.due <= today).sort((a, b) => recall(a[1], now) - recall(b[1], now));
  const last = (x) => { const l = mem.tasks.get(x.ref); return l ? l[l.length - 1].t : 0; }, task = ripe.length ? [...ix.kinds.get(ripe[0][0])].sort((a, b) => last(a) - last(b))[0] : null;
  const room = Math.floor((SESSION - (task || tried ? TASK : 0)) / cost) - (more ? 0 : known.filter((m) => m.on === today).length);
  const due = mine.filter((c) => mem.cards.has(c.ref) && mem.cards.get(c.ref).due <= today).sort((a, b) => recall(mem.cards.get(a.ref), now) - recall(mem.cards.get(b.ref), now));
  const fresh = mine.filter((c) => !mem.cards.has(c.ref)).sort((a, b) => mem.read.get(a.sec) - mem.read.get(b.sec)).slice(0, news);
  const cards = [...due, ...fresh].slice(0, Math.max(0, room));
  return { cards, task, rest: Math.max(0, due.length - cards.length), minutes: Math.ceil((cards.length * cost + (task ? TASK : 0)) / 60), done: known.some((m) => m.on === today) };
}

/** The next day with something to do after today. */
export function next(ix, mem, now) {
  const today = day(now), read = ix.learn.cards.filter((c) => c.core && mem.read.has(c.sec));
  const days = [...read.map((c) => mem.cards.get(c.ref)?.due ?? 0), ...[...mem.kinds].filter(([k]) => ix.kinds.has(k)).map(([, m]) => m.due)].map((d) => Math.max(d, today + 1));
  if (!days.length) return null;
  const on = Math.min(...days), p = plan(ix, mem, dayStart(on) + 43200);
  return { on, cards: p.cards.length, task: !!p.task };
}

/** When each answer would bring the card back. */
export const ahead = (m, now, sure) => [1, 2, 3].map((r) => step(m || null, { t: now, r, s: sure }).due);

export const STATES = ['remembered', 'used', 'fading', 'read', 'not met'];
export function stateOf(idea, ix, mem, now) {
  if (!mem.read.has(idea.sec)) return 'not met';
  const cards = (ix.cards.get(idea.ref) || []).map((c) => mem.cards.get(c.ref)).filter(Boolean);
  const tries = (ix.tasks.get(idea.ref) || []).flatMap((x) => mem.tasks.get(x.ref) || []).sort((a, b) => a.t - b.t);
  if (!cards.length && !tries.length) return 'read';
  if (cards.some((m) => m.r === 1 || recall(m, now) < FADING) || tries.at(-1)?.r === 1) return 'fading';
  return tries.some((x) => x.r >= 3) ? 'used' : 'remembered';
}
/** The cards to take for these ideas: the weakest first, the core ones before the others. */
export function cardsFor(ideas, ix, mem, now, limit = SESSION / CARD) {
  const all = [...new Set(ideas.flatMap((i) => ix.cards.get(i.ref) || []))].filter((c) => mem.read.has(c.sec)), core = all.filter((c) => c.core || mem.cards.has(c.ref));
  const r = (c) => { const m = mem.cards.get(c.ref); return !m ? 2 : m.r === 1 ? recall(m, now) - 1 : recall(m, now); }; // forgotten, fading, known, new
  return (core.length ? core : all).sort((a, b) => r(a) - r(b)).slice(0, limit);
}
export const taskFor = (idea, ix, mem) => [...(ix.tasks.get(idea.ref) || [])].sort((a, b) => (mem.tasks.get(a.ref)?.at(-1).t || 0) - (mem.tasks.get(b.ref)?.at(-1).t || 0))[0];

/** The file of the contract. The memory in it is for 'us reader'; loading works everything out again from the log. */
export function progressFile(log, mem, now) {
  const round = (x) => Math.round(x * 1e4) / 1e4, row = (m) => ({ s: round(m.s), d: round(m.d), due: dayStart(m.due), last: m.last });
  return { understudy: 1, saved: now, log, memory: Object.fromEntries([...[...mem.cards].map(([k, m]) => [k, row(m)]), ...[...mem.kinds].map(([k, m]) => [mem.tries.get(k).at(-1).ref, row(m)])]) };
}
export function readFile(text) {
  let f; try { f = JSON.parse(text); } catch { f = null; }
  if (!f || f.understudy !== 1 || !Array.isArray(f.log)) throw Error('This is not a progress file of Understudy. Look for understudy-progress.json.');
  return f.log;
}
/** Days on which something was done since the last save. */
export const unsaved = (mem, saved) => new Set(mem.live.filter((x) => x.t > (saved || 0)).map((x) => day(x.t))).size;

const say = (d, o) => new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', ...o }).format(new Date(d * MS));
/** tomorrow, Friday, 14 January, 3 March 2028 */
export function when(due, today) {
  const n = due - today;
  return n <= 0 ? 'today' : n === 1 ? 'tomorrow' : n < 7 ? say(due, { weekday: 'long' }) : say(due, { day: 'numeric', month: 'long', ...(say(due, { year: 'numeric' }) === say(today, { year: 'numeric' }) ? {} : { year: 'numeric' }) });
}
export const count = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`;
