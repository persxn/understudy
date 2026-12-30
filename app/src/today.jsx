import { DATA, ix, keeps, now, useMemory } from './data.js';
import { count, day, next, plan, stateOf, unsaved, when, SAVE_AFTER } from './memory.js';
import { load, save, saved } from './acts.js';
import { Button, Rolling } from './parts.jsx';
import { show } from './store.js';

/** The first thing on the shelf: what today asks for, or what to do first. */
export function Today() {
  const mem = useMemory(), t = now(), p = plan(ix, mem, t), n = next(ix, mem, t), days = unsaved(mem, saved());
  const some = p.cards.length > 0 || !!p.task, first = !mem.live.length, unread = DATA.learn.sections.find((s) => !mem.read.has(s.ref)), fading = DATA.learn.ideas.filter((i) => stateOf(i, ix, mem, t) === 'fading').length;
  const read = unread && <a className={`btn big${some ? '' : ' go'}`} href={unread.href}>{first ? 'Read the first section' : 'Go on reading'}</a>;
  return <section className="u-today" aria-labelledby="u-today">
    <div className="u-now">
      {first ? <><h2 id="u-today">Start here</h2><p className="u-what">Read one section, and press Next at its end. From then on, what is worth keeping waits for you here: about ten minutes a day.</p></>
        : some ? <><h2 id="u-today">Today</h2><p className="u-big"><Rolling value={p.minutes} /> {p.minutes === 1 ? 'minute' : 'minutes'}</p><p className="u-what">{[p.cards.length && count(p.cards.length, 'card'), p.task && '1 problem'].filter(Boolean).join(' and ')}{p.cards.length > 0 && ', from what you have read'}</p></>
        : <><h2 id="u-today">Today</h2><p className="u-big">{p.done ? 'Done' : 'Free'}</p><p className="u-what">{n ? <>Next: {when(n.on, day(t))}, {[n.cards && count(n.cards, 'card'), n.task && '1 problem'].filter(Boolean).join(' and ')}.</> : 'Nothing to revise yet. The next section you read brings its cards here.'}</p></>}
    </div>
    <p className="u-start">{some && <Button big go onClick={() => show('revise')}>Start</Button>}{read}</p>
    <p className="u-more">{!first && <button type="button" className="u-link" onClick={() => show('map')}>My map{fading > 0 && <small>{fading} fading</small>}</button>}<button type="button" className="u-link" onClick={() => show('palette')}>Search</button>{first ? <button type="button" className="u-link" onClick={load}>Load progress from another device</button> : <button type="button" className="u-link" onClick={() => show('progress')}>Save or load progress</button>}</p>
    {!keeps() ? <p className="u-note">This browser does not let the page keep anything, so your progress is lost when you close it.</p>
      : days >= SAVE_AFTER && <p className="u-note">You have learned on {days} days since your progress was last saved. It lives only in this browser. <button type="button" className="u-link" onClick={save}>Save it now</button></p>}
  </section>;
}
