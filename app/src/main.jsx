// The app sits beside the page, never in its way. On a book page nothing is drawn until the reader asks for something;
// if anything here breaks, it takes itself away and the page's own search is back.
import { Component } from 'react';
import { createRoot } from 'react-dom/client';
import { createPortal, flushSync } from 'react-dom';
import { get, library, now, set, us } from './data.js';
import { note } from './ask.js';
import { Toaster, Window, toast } from './parts.jsx';
import { listen, screen, show, useScreen } from './store.js';
import { Palette } from './palette.jsx';
import { Revise } from './revise.jsx';
import { KnowMap } from './map.jsx';
import { Progress } from './progress.jsx';
import { Today } from './today.jsx';

const SCREENS = { palette: Palette, revise: Revise, map: KnowMap, progress: Progress };
const host = document.createElement('div'); host.id = 'us-ui';
let root = null, dead = false, today = null;
const field = document.querySelector('.find input'), dock = document.querySelector('[data-dock=find]');

function die(e) {
  if (dead) return; dead = true; console.error(e); us.open = us.toast = null;
  if (field) { field.readOnly = false; field.removeAttribute('aria-haspopup'); }
  setTimeout(() => { try { root.unmount(); } catch { /* it is gone already */ } host.remove(); today?.remove(); });
}
class Guard extends Component { state = { bad: false }; static getDerivedStateFromError() { return { bad: true }; } componentDidCatch(e) { die(e); } render() { return this.state.bad ? null : this.props.children; } }

function App() {
  const s = useScreen(), Screen = SCREENS[s.view];
  const back = () => { const b = s.back; return b && b.isConnected && b !== document.body && b.getClientRects().length ? b : false; };
  return <>
    <Window view={s.view} still={s.view === 'palette' || !!s.from} host={host} onClose={() => show('')} back={back}>{Screen && <Screen key={s.n} />}</Window>
    <Toaster />
    {today && createPortal(<Today />, today)}
  </>;
}
function draw() { if (root || dead) return; document.body.append(host); root = createRoot(host.appendChild(document.createElement('div')), { onUncaughtError: die }); flushSync(() => root.render(<Guard><App /></Guard>)); }
function open(view, extra) {
  if (dead || !SCREENS[view]) return;
  if (document.querySelector('.side.open')) dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' })); // the contents sheet of the phone
  draw(); flushSync(() => show(view, extra));
  host.querySelector('.u-win [data-first]')?.focus({ preventScroll: true }); // at once: no letter typed after the shortcut is lost, and a phone brings its keyboard
}
const shut = () => { if (root && screen().view) flushSync(() => show('')); };

if (library) { const h = document.querySelector('.shelf>header'); if (h && document.querySelector('.covers')) { today = document.createElement('div'); h.after(today); draw(); } }
if (!dead) {
  us.open = open; us.toast = (...a) => { if (!dead) { draw(); toast(...a); } };
  const take = (e, f) => { if (dead) return; e.preventDefault(); e.stopImmediatePropagation(); f(); };
  const typing = (e) => e && e !== field && (/^(INPUT|TEXTAREA|SELECT)$/.test(e.tagName) || e.isContentEditable);
  if (field) { field.readOnly = true; field.setAttribute('aria-haspopup', 'dialog'); }
  addEventListener('pointerdown', note, true);
  addEventListener('mousedown', (e) => { if (field && e.target === field && !e.button) take(e, () => {}); }, true); // the field itself never takes the focus from a press
  addEventListener('click', (e) => { if (field && e.target === field || dock && dock.contains(e.target)) take(e, () => open('palette')); }, true);
  addEventListener('keydown', (e) => {
    const k = e.key.toLowerCase(), cmd = (e.ctrlKey || e.metaKey) && !e.altKey && !e.shiftKey, on = screen().view;
    if (cmd && k === 'k') { if (!on) note(); return take(e, () => (on === 'palette' ? shut() : open('palette'))); }
    if (cmd && k === 'p') return shut(); // the page's own print window comes next
    if (on || document.querySelector('dialog[open]')) return;
    if (k === '/' && !cmd && !typing(document.activeElement)) { note(); return take(e, () => open('palette')); }
    if (document.activeElement === field && !cmd && !e.altKey && (k === 'enter' || k === 'arrowdown' || e.key.length === 1)) take(e, () => open('palette', { typed: e.key.length === 1 && k !== ' ' ? e.key : '' }));
  }, true);
  if (!library && location.protocol === 'file:') addEventListener('click', (e) => { // some browsers give every file its own storage: the way to the shelf carries what is new
    const a = e.target.closest?.('a[href*="../index.html"]'); if (!a) return;
    const fresh = us.log.all().filter((x) => x.t >= (get('sent') || 0)); if (!fresh.length) return;
    a.href = a.getAttribute('href').split('#')[0] + '#log=' + btoa(unescape(encodeURIComponent(JSON.stringify(fresh)))).replace(/\+/g, '-').replace(/\//g, '_'); set('sent', now());
  }, true);
  listen(flushSync); addEventListener('beforeprint', shut);
  document.documentElement.dataset.app = '1';
}
