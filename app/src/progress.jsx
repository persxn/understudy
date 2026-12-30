import { DATA, get, keeps, now, useMemory } from './data.js';
import { count, day, unsaved } from './memory.js';
import { load, save } from './acts.js';
import { Button, Head } from './parts.jsx';

export function Progress() {
  const mem = useMemory(), last = get('saved'), t = now(), days = unsaved(mem, last), read = DATA.learn.sections.filter((s) => mem.read.has(s.ref)).length;
  return <>
    <Head title="Your progress" />
    <div className="u-body u-progress">
      <p className="u-lead">Your progress lives in this browser, on this device. Nobody else has it, and nobody can bring it back when the browser’s data is deleted.</p>
      {!keeps() && <p className="u-bad">This browser does not let the page keep anything. What you do now is lost when you close it.</p>}
      <dl className="u-facts"><div><dt>Sections read</dt><dd>{read} of {DATA.learn.sections.length}</dd></div><div><dt>Cards met</dt><dd>{mem.cards.size}</dd></div><div><dt>Last saved</dt><dd>{last ? (day(last) === day(t) ? 'today' : `${count(day(t) - day(last), 'day')} ago`) : 'never'}{days > 0 && <small>{count(days, 'day')} of learning {last ? 'since then' : 'so far'}</small>}</dd></div></dl>
      <section><h3>Save it</h3><p>You get one small file, <code>understudy-progress.json</code>. Keep it where you keep other things that matter.</p><Button big go data-first="" onClick={save}>Save progress</Button></section>
      <section><h3>Load it</h3><p>On another device, or after a clean-up. The file is added to what is here; nothing is lost or counted twice.</p><Button big onClick={load}>Load progress</Button></section>
    </div></>;
}
