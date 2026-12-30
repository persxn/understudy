import { useEffect, useRef, useState } from 'react';
import { chapterOf, ix, memory, now, ownColour, place, text, us, useMemory } from './data.js';
import { ahead, count, day, next, plan, step, unsaved, when, SAVE_AFTER } from './memory.js';
import { close, go, save, saved } from './acts.js';
import { Button, Head, Html, Key, Rolling, Shut } from './parts.jsx';
import { screen } from './store.js';

const on = (due) => { const w = when(due, day(now())); return /^to/.test(w) ? w : 'on ' + w; };
const GRADES = [['Forgot', 1], ['Hard', 2], ['Knew it', 3]];
/** A session is fixed when it begins: today's plan, or the cards that were asked for. */
const begin = (more) => { const w = screen().with, t = now(); return w && w.cards && !more ? { cards: w.cards, task: w.task || null, name: w.name } : plan(ix, memory(), t, more); };

export function Revise() {
  const [set, renew] = useState(() => begin(false)), [at, move] = useState(0), [side, turn] = useState('front'), [sure, setSure] = useState(false), [done, note] = useState([]), [skip, setSkip] = useState(false);
  const mem = useMemory(), face = useRef(null), since = useRef(0), card = set.cards[at], left = set.cards.length - at + (set.task && !skip ? 1 : 0), stage = card ? 'card' : set.task && !skip ? 'task' : 'end';
  useEffect(() => { if (side === 'front') since.current = Date.now(); face.current?.focus({ preventScroll: true }); face.current?.closest('.u-body')?.scrollTo(0, 0); }, [at, side, stage, set]);

  const flip = (s) => { setSure(s); turn('back'); };
  const grade = (r) => {
    const before = mem.cards.get(card.ref) || null, e = us.log.add({ k: 'card', ref: card.ref, r, s: sure, ms: Date.now() - since.current });
    note([...done, { i: e.i, r, sure, due: step(before, e).due }]); move(at + 1); turn('front'); setSure(false);
  };
  const last = done.at(-1), undo = () => { if (!last) return; us.log.add({ k: 'undo', ref: last.i }); note(done.slice(0, -1)); setSkip(false); move(at - 1); turn('front'); setSure(false); };
  const again = () => { renew(begin(true)); move(0); note([]); setSkip(false); turn('front'); };
  const press = (e) => {
    if (e.altKey || e.repeat) return;
    const k = e.key.toLowerCase(), run = (f) => { e.preventDefault(); f(); };
    if (k === 'z' && (e.ctrlKey || e.metaKey) || k === 'u' && !e.ctrlKey && !e.metaKey) return run(undo);
    if (e.ctrlKey || e.metaKey || !card) return;
    const own = e.target.closest('button') && (k === ' ' || k === 'enter'); // the button in focus answers to these itself
    if (side === 'front') { if (k === 's') run(() => flip(true)); else if ((k === ' ' || k === 'enter') && !own) run(() => flip(false)); } else if ('123'.includes(k)) run(() => grade(+k));
  };
  const back = <button type="button" className="u-undo" onClick={undo} disabled={!last}>{last ? <><span>{last.sure && last.r === 1 ? 'You were sure, so it comes back ' : 'The last one comes back '}{on(last.due)}.</span> <u>Undo</u><Key>U</Key></> : ''}</button>;

  return <div className="u-revise" onKeyDown={press}>
    <Head title={set.name || 'Revise today'}>{stage !== 'end' && <span className="u-left" role="status" aria-label={`${left} to go`}><Rolling value={left} aria-hidden="true" /> to go</span>}</Head>
    <div className="u-far" aria-hidden="true"><i style={{ transform: `scaleX(${set.cards.length ? at / set.cards.length : 1})` }} /></div>
    {stage === 'card' && <>
      <div className="u-body"><section className="u-card" data-side={side} key={at + side} ref={face} tabIndex={-1} data-first="" aria-label={side === 'front' ? 'Question' : 'Answer'} style={ownColour(card.ref.split('/')[0])}>
        <p className="u-where">{place(card.ref)}<span>{text(chapterOf(card.ref)?.title || '')}</span></p>
        <Html className="u-front" html={card.f} />{side === 'back' && <Html className="u-back-side" html={card.b} />}
      </section></div>
      <footer className="u-foot">{side === 'front'
        ? <><p className="u-tell">Say the answer first. Are you sure of it?</p><div className="u-two"><Button big onClick={() => flip(false)}>Not sure<Key>Space</Key></Button><Button big onClick={() => flip(true)}>I’m sure<Key>S</Key></Button></div></>
        : <><p className="u-tell">How did it go?</p><div className="u-three">{GRADES.map(([n, r], i) => { const d = ahead(mem.cards.get(card.ref), now(), sure)[i]; return <Button key={r} big go={r === 3} onClick={() => grade(r)}><b>{n}</b><small>{when(d, day(now()))}</small><Key>{r}</Key></Button>; })}</div></>}
        {back}</footer></>}
    {stage === 'task' && <>
      <div className="u-body"><section className="u-card u-problem" ref={face} tabIndex={-1} aria-label="One problem" style={ownColour(set.task.ref.split('/')[0])}><p className="u-where">{place(set.task.ref)}<span>{text(chapterOf(set.task.ref)?.title || '')}</span></p>
        <p className="u-front">{set.cards.length ? 'One problem to finish with' : 'One problem today'}</p><p className="u-back-side">{set.task.title}</p></section></div>
      <footer className="u-foot"><p className="u-tell">About three minutes. Afterwards the page asks how it went.</p><div className="u-two"><Button big onClick={() => setSkip(true)}>Not now</Button><Button big go onClick={() => go(set.task.href)}>Open the problem</Button></div>{back}</footer></>}
    {stage === 'end' && <End {...{ set, done, mem, face, again, back }} />}
  </div>;
}

function End({ set, done, mem, face, again, back }) {
  const t = now(), today = day(t), n = next(ix, mem, t), rest = plan(ix, mem, t, true), waits = rest.cards.filter((c) => mem.cards.has(c.ref)).length;
  const tally = GRADES.map(([w, r]) => [done.filter((x) => x.r === r).length, w.toLowerCase()]).filter(([k]) => k).reverse(), days = unsaved(mem, saved());
  return <>
    <div className="u-body"><section className="u-card u-end" ref={face} tabIndex={-1} aria-label="The end of this session">
      <p className="u-front">{done.length ? 'Done.' : set.task ? 'Another time.' : 'Nothing to revise now.'}</p>
      <p className="u-next">{n ? <>Next: <b>{when(n.on, today)}</b>, {[n.cards && count(n.cards, 'card'), n.task && 'one problem'].filter(Boolean).join(' and ')}.</> : 'Read a section and press Next at its end. Its cards come here.'}</p>
      {tally.length > 0 && <p className="u-tally">{tally.map(([k, w]) => <span key={w}><b>{k}</b> {w}</span>)}</p>}
      {waits > 0 && <p className="u-soft">{count(waits, 'more card')} could be revised. They can wait. <button type="button" className="u-link" onClick={again}>Go on for ten minutes</button></p>}
      {days >= SAVE_AFTER && <p className="u-soft">You have learned on {days} days since your progress was last saved to a file. It lives only in this browser. <button type="button" className="u-link" onClick={save}>Save it now</button></p>}
    </section></div>
    <footer className="u-foot"><div className="u-two"><Shut className="btn big go">Close</Shut></div>{back}</footer></>;
}
