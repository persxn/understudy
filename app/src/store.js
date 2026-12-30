// Which screen is open, and what it was opened with. Outside React, so that the page can ask for it before anything is drawn.
// On a phone an open screen has one entry in the browser's history, so that Back closes it and the page stays where it was.
// Closed in any other way, the entry is taken out again; a screen that leads to another page gives its entry to that page.
import { useSyncExternalStore } from 'react';
import { us } from './data.js';

let now = { view: '', with: null, back: null }, held = false, leaving = false, after = null; const heard = new Set(), small = matchMedia('(max-width:640px)');
export const screen = () => now;
export const useScreen = () => useSyncExternalStore((f) => (heard.add(f), () => heard.delete(f)), screen);
function put(view, extra = null) {
  const back = now.view ? now.back : document.activeElement; // from one screen to the next, the way back stays the first one
  now = { view, with: extra, back, from: now.view, n: (now.n || 0) + 1 }; heard.forEach((f) => f());
}
const hold = () => { held = true; history.pushState({ us: 1 }, ''); };
const letGo = () => { held = false; leaving = true; history.back(); }; // the browser answers a moment later, with popstate
export function show(view, extra) {
  put(view, extra);
  if (!view) { if (held) letGo(); } else if (!held && !leaving && small.matches) hold();
}
/** Close, and go to another page or stay on this one. `then` runs when the page is at rest. */
export function leave(href, then) {
  const stays = new URL(href, location.href).href === location.href; after = then || null;
  if (!stays && held) { held = false; put(''); history.replaceState(null, ''); return location.replace(href); } // cleared first: Safari hands the old state on to the new page
  show('');
  if (!stays) us.go(href); else if (!leaving) done();
}
const done = () => { const f = after; after = null; if (f) f(); };
/** What the browser's Back and Forward mean here. close: draws the change at once. */
export function listen(close) {
  if (history.state?.us) letGo(); // loaded again with a screen open: the screen is gone, so its entry goes too
  addEventListener('popstate', () => {
    if (leaving) { leaving = false; if (now.view) hold(); else requestAnimationFrame(() => requestAnimationFrame(done)); } // the browser has put the scroll back by then
    else if (held && !history.state?.us) { held = false; close(() => put('')); }
    else if (!held && history.state?.us) letGo(); // Forward, to a screen that was closed
  });
  addEventListener('hashchange', () => { if (now.view) { held = false; close(() => put('')); } done(); });
}
