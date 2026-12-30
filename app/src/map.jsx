import { useMemo, useRef, useState } from 'react';
import { DATA, ix, now, ownColour, text, useMemory, written } from './data.js';
import { cardsFor, count, stateOf, taskFor, STATES } from './memory.js';
import { go } from './acts.js';
import { Button, Head, Html, usePhone } from './parts.jsx';
import { State } from './palette.jsx';
import { show } from './store.js';

const MEANS = { remembered: 'you answered its cards, and would still know them', used: 'you solved a problem with it, without the hint', fading: 'forgotten the last time, or likely to be soon', read: 'read, but nothing asked yet', 'not met': 'its section is not read yet' };

export function KnowMap() {
  const mem = useMemory(), phone = usePhone(), t = now(), box = useRef(null);
  const states = useMemo(() => new Map(DATA.learn.ideas.map((i) => [i.ref, stateOf(i, ix, mem, t)])), [mem]);
  const fading = DATA.learn.ideas.filter((i) => states.get(i.ref) === 'fading'), weak = cardsFor(fading, ix, mem, t), [at, choose] = useState(''), [tab, setTab] = useState('');
  const idea = ix.idea.get(at), needs = new Set(idea ? idea.needs : []), sum = STATES.map((s) => [s, [...states.values()].filter((x) => x === s).length]);
  const first = tab || at || DATA.learn.ideas[0]?.ref;
  const walk = (e) => { // the arrows walk through the ideas; Tab leaves them
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key], b = e.target.closest('[data-idea]'); if (!b || !d && e.key !== 'Home' && e.key !== 'End') return; e.preventDefault();
    const all = [...box.current.querySelectorAll('[data-idea]')], to = e.key === 'Home' ? all[0] : e.key === 'End' ? all.at(-1) : all[all.indexOf(b) + d]; if (to) { setTab(to.dataset.idea); to.focus(); }
  };
  const revise = (name, ideas) => { const cards = cardsFor(ideas, ix, mem, t), task = cards.length ? null : taskFor(ideas[0], ix, mem); show('revise', { name, cards, task }); };
  const jump = (ref) => { choose(ref); setTab(ref); requestAnimationFrame(() => box.current?.querySelector(`[data-idea="${CSS.escape(ref)}"]`)?.closest('li').scrollIntoView({ block: 'nearest' })); };
  const about = idea && <Idea {...{ idea, state: states.get(at), states, jump, revise, phone }} can={cardsFor([idea], ix, mem, t).length || (mem.read.has(idea.sec) && taskFor(idea, ix, mem))} />;
  return <>
    <Head title="My map" />
    <div className="u-sum"><p className="u-legend">{sum.map(([s, n]) => <span key={s} title={MEANS[s]}><State of={s} /><b>{n}</b> {s}</span>)}</p>
      {!phone && (fading.length > 0 ? <Button go onClick={() => revise('Fading ideas', fading)}>Revise {fading.length === 1 ? 'the fading one' : `the ${fading.length} fading ones`}</Button> : <p className="u-soft">Nothing is fading.</p>)}</div>
    <div className="u-map">
      <div className="u-ideas" ref={box} onKeyDown={walk}>{written.map((b) => <section key={b.slug} style={ownColour(b.slug)}>{written.length > 1 && <h3 className="u-book">{b.title}</h3>}
        {b.chapters.map((c) => { const mine = DATA.learn.ideas.filter((i) => i.ch === c.id && i.ref.startsWith(b.slug + '/')); return mine.length > 0 && <section key={c.id} aria-label={c.title}><h4><i>{c.n}</i>{c.title}</h4>
          <ul>{mine.map((i) => { const s = states.get(i.ref), on = at === i.ref; return <li key={i.ref}><button type="button" className="u-idea" data-s={s.replace(' ', '-')} data-idea={i.ref} data-need={needs.has(i.ref) || undefined} aria-pressed={phone ? undefined : on} aria-expanded={phone ? on : undefined} tabIndex={phone || i.ref === first ? 0 : -1} onClick={() => (phone && on ? choose('') : jump(i.ref))}>
            <State of={s} /><Html as="span" html={i.name} /><small>{s}</small></button>{phone && on && about}</li>; })}</ul></section>; })}</section>)}</div>
      {!phone && <aside className="u-side" aria-live="polite">{about || <><h3>Choose an idea</h3><p>You see what it means, what it rests on, and where to read or revise it.</p><dl className="u-means">{STATES.map((s) => <div key={s}><dt><State of={s} />{s}</dt><dd>{MEANS[s]}</dd></div>)}</dl></>}</aside>}
    </div>
    {phone && fading.length > 0 && <footer className="u-foot"><Button big go onClick={() => revise('Fading ideas', fading)}>Revise {count(fading.length, 'fading idea')}</Button></footer>}
  </>;
}

function Idea({ idea, state, states, jump, revise, can, phone }) {
  const s = ix.section.get(idea.sec), needs = idea.needs.map((r) => ix.idea.get(r)).filter(Boolean);
  return <div className="u-about">{!phone && <><h3><Html as="span" html={idea.name} /></h3><p className="u-word"><State of={state} /><b>{state}</b>: {MEANS[state]}</p></>}
    <Html html={idea.html} />
    {needs.length > 0 && <><p className="u-soft">Rests on</p><p className="u-needs">{needs.map((n) => <button key={n.ref} type="button" className="u-link" onClick={() => jump(n.ref)}><State of={states.get(n.ref)} /><Html as="span" html={n.name} /></button>)}</p></>}
    <p className="u-acts">{can ? <Button go={state === 'fading'} onClick={() => revise(text(idea.name), [idea])}>Revise</Button> : null}{s && <Button go={state === 'not met'} onClick={() => go(s.href)}>Read</Button>}</p></div>;
}
