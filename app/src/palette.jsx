import { useMemo, useState } from 'react';
import { Command } from 'cmdk';
import { DATA, get, here, ix, library, now, place, text, useMemory, written } from './data.js';
import { count, plan, stateOf } from './memory.js';
import { find, sift } from './search.js';
import { ask, askable, close, go, load, print, save } from './acts.js';
import { chosen } from './ask.js';
import { Key, Name, Shut } from './parts.jsx';
import { screen, show } from './store.js';

const bare = (s) => s.replace(/[`*$]/g, '');
// Everything one can go to. Made once, at the first opening.
let all = null;
function places() {
  const chapters = written.flatMap((b) => [...(library ? [{ id: 'b ' + b.slug, title: b.title, sub: 'Book', href: `books/${b.slug}/index.html` }] : []), ...b.chapters.map((c) => ({ id: 'c ' + c.ref, title: c.title, sub: library ? `Chapter ${c.n} of ${b.title}` : `Chapter ${c.n}`, href: (library ? `books/${b.slug}/index.html` : '') + '#/' + c.id }))]);
  const pages = library ? DATA.learn.sections.map((s) => ({ id: 's ' + s.ref, title: text(s.title), sub: place(s.ref), href: s.href }))
    : DATA.search.map(([a, t, c, x]) => ({ id: 's ' + a, title: bare(t), sub: bare(c), href: '#/' + a, text: x }));
  const ideas = DATA.learn.ideas.map((i) => ({ id: 'i ' + i.ref, title: text(i.name), idea: i, sub: place(i.ref.split('/')[0] + '/' + i.ch) }));
  return { pages: [...chapters, ...pages], ideas };
}
function acts(mem) {
  const p = plan(ix, mem, now()), n = p.cards.length + !!p.task, some = chosen();
  return [
    { id: 'a revise', title: 'Revise today', also: 'cards flashcards repeat practise session', sub: n ? [p.cards.length && count(p.cards.length, 'card'), p.task && '1 problem', count(p.minutes, 'minute')].filter(Boolean).join(', ') : 'nothing now', run: () => show('revise') },
    { id: 'a map', title: 'My map', also: 'progress ideas knowledge fading remembered', sub: 'what you know, idea by idea', run: () => show('map') },
    ...(askable() ? [{ id: 'a ask', title: 'Ask Claude about this', also: 'help question explain copy ai', sub: some ? `copies the ${count(some.split(/\s+/).length, 'word')} you selected` : 'copies a question about this page', run: ask }] : []),
    { id: 'a save', title: 'Save progress', also: 'export download backup file', sub: 'to a file', run: () => { close(); save(); } },
    { id: 'a load', title: 'Load progress', also: 'import restore file', sub: 'adds a saved file to what is here', run: () => { close(); load(); } },
    { id: 'a print', title: 'Print', also: 'paper pdf', sub: library ? 'this page' : 'a chapter or the book', run: print },
  ];
}
/** With nothing typed yet: go on reading, what one can do, and the rest of this chapter. */
function start(actions) {
  const h = here(), ch = h && h.page.split('/')[0], at = !library && get('at:' + DATA.slug), on = at && (!h || h.page !== at) && all.pages.find((x) => x.id === 's ' + at);
  const near = library ? all.pages.filter((x) => x.id[0] === 'b') : all.pages.filter((x) => (ch ? x.id.startsWith(`s ${ch}/`) && x.id !== 's ' + h.page : x.id[0] === 'c'));
  return [...(on ? [{ name: 'Go on reading', rows: [on] }] : []), { name: 'Actions', rows: actions }, ...(near.length ? [{ name: library ? 'Books' : ch ? 'In this chapter' : 'Chapters', rows: near }] : [])];
}

export function Palette() {
  const mem = useMemory(), [q, setQ] = useState(screenText), [at, setAt] = useState(null); all ||= places();
  const actions = useMemo(() => acts(mem), [mem]);
  const groups = useMemo(() => {
    const said = q.trim().toLowerCase().replace(/\s+/g, ' '); if (!said) return start(actions);
    const hit = sift([{ name: library ? 'Books, chapters, sections' : 'Sections', rows: all.pages }, { name: 'Ideas', rows: all.ideas }, { name: 'Actions', rows: actions }], q);
    const have = new Set(hit.flatMap((g) => g.rows.map((x) => x.id)));
    const inside = said.length < 2 ? [] : all.pages.filter((x) => x.text && !have.has(x.id)).map((x) => ({ x, f: find(x.text, said) })).filter((o) => o.f).slice(0, 8).map(({ x, f }) => ({ ...x, id: 't ' + x.id, found: f }));
    return inside.length ? [...hit, { name: 'In the text', rows: inside }] : hit;
  }, [q, actions]);
  const rows = groups.flatMap((g) => g.rows), sel = rows.some((x) => x.id === at) ? at : rows[0]?.id || '';
  const pick = (x) => (x.run ? x.run() : x.idea ? toIdea(x.idea) : go(x.href));
  return <Command label="Search and go" className="u-find" shouldFilter={false} loop vimBindings={false} value={sel} onValueChange={setAt}>
    <Name>Search and go</Name>
    <div className="u-ask"><Command.Input data-first="" value={q} onValueChange={(v) => { setQ(v); setAt(null); }} placeholder={library ? 'Search all books' : 'Search this book'} enterKeyHint="go" /><Shut>Close</Shut></div>
    <Command.List className="u-list" label="What was found">
      <Command.Empty className="u-none">Nothing found for “{q.trim()}”. Try a shorter word.</Command.Empty>
      {groups.map((g) => <Command.Group key={g.name} heading={g.name}>{g.rows.map((x) => <Command.Item key={x.id} value={x.id} className="u-row" onSelect={() => pick(x)}>
        <span><Marked text={x.title} q={q} />{x.found && <small className="u-found">{x.found[0]}<mark>{x.found[1]}</mark>{x.found[2]}</small>}</span>
        <small>{x.idea ? <><State of={stateOf(x.idea, ix, mem, now())} />{stateOf(x.idea, ix, mem, now())}</> : x.sub}</small></Command.Item>)}</Command.Group>)}
    </Command.List>
    <p className="u-keys" aria-hidden="true"><span><Key>↑</Key><Key>↓</Key> choose</span><span><Key>Enter</Key> open</span><span><Key>Esc</Key> close</span></p>
  </Command>;
}
const screenText = () => screen().with?.typed || '';
/** An idea leads to its definition, not only to the page that holds it. */
const toIdea = (i) => go(ix.section.get(i.sec).href, library ? null : () => document.querySelector(`article:not([hidden]) #${CSS.escape('t-' + i.ref.split('/')[1])}`)?.scrollIntoView({ block: 'start' }));
/** The look of a state: a square that is empty, dashed, half full, full or solid. */
export const State = ({ of }) => <i className="u-state" data-s={of.replace(' ', '-')} aria-hidden="true" />;
function Marked({ text: t, q }) {
  const k = q.trim() ? t.toLowerCase().indexOf(q.trim().toLowerCase()) : -1, n = q.trim().length;
  return k < 0 ? t : <>{t.slice(0, k)}<mark>{t.slice(k, k + n)}</mark>{t.slice(k + n)}</>;
}
