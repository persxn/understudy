// What a reader can do from anywhere: the palette and the shelf share these.
import { fresh, get, library, memory, now, set, us } from './data.js';
import { leave, show } from './store.js';
import { progressFile, readFile } from './memory.js';
import { copy, question } from './ask.js';
import { toast } from './parts.jsx';

export const close = () => show('');
export const go = leave;
export function save() {
  const t = now(), url = URL.createObjectURL(new Blob([JSON.stringify(progressFile(us.log.all(), memory(), t))], { type: 'application/json' })), a = document.createElement('a');
  a.href = url; a.download = 'understudy-progress.json'; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 30000);
  set('saved', t); fresh();
  toast('Saved as understudy-progress.json, with your downloads.');
}
export const saved = () => get('saved') || 0;
/** Opens the file window of the system; the answer comes back as a notice. */
export function load() {
  const i = document.createElement('input'); i.type = 'file'; i.accept = '.json,application/json'; i.id = 'u-file'; i.hidden = true; document.getElementById('u-file')?.remove(); document.getElementById('us-ui').append(i);
  i.onchange = async () => {
    try { const n = us.log.merge(readFile(await i.files[0].text())); if (n) set('sent', 0); toast(n ? `Loaded. ${n} new ${n === 1 ? 'entry was' : 'entries were'} added to what is here.` : 'Everything in this file is here already.'); } catch (e) { toast(e.message, { tone: 'bad', stay: 8000 }); }
    i.remove();
  };
  i.click();
}
export function print() { close(); if (library) window.print(); else document.querySelector('.bar [data-print]').click(); }
export async function ask() {
  const t = question(); close();
  toast(await copy(t) ? 'Copied, with a first question. Paste it to Claude.' : 'The browser did not allow copying here.');
}
export const askable = () => !!question();
