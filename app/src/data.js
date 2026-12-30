// What the page gives the app: its data, its log, and a few small helpers.
import { useSyncExternalStore } from 'react';
import { index, remember } from './memory.js';

export const DATA = JSON.parse(document.getElementById('data').textContent), us = window.understudy;
export const library = DATA.kind === 'library', ix = index(DATA.learn);
export const now = () => Math.floor(Date.now() / 1000);
export const get = (k) => { try { return JSON.parse(localStorage.getItem('us:' + k)); } catch { return null; } };
export const set = (k, v) => { try { localStorage.setItem('us:' + k, JSON.stringify(v)); } catch { /* said by keeps() */ } };
export const keeps = () => { try { localStorage.setItem('us:try', '1'); localStorage.removeItem('us:try'); return true; } catch { return false; } };

// The log, and the memory made from it, worked out again only when the log has changed.
let mem = null; const heard = new Set();
export const fresh = () => { mem = null; heard.forEach((f) => f()); };
us.log.on(fresh);
document.addEventListener('visibilitychange', () => { if (!document.hidden) fresh(); }); // another day may have begun
export const memory = () => (mem ||= remember(us.log.all(), ix));
export const useMemory = () => useSyncExternalStore((f) => (heard.add(f), () => heard.delete(f)), memory);

export const text = (html) => { const t = document.createElement('template'); t.innerHTML = html; return t.content.textContent; };
const bare = (s) => String(s).replace(/[`*$]/g, '');
const books = library ? DATA.books : [{ slug: DATA.slug, title: DATA.title, chapters: DATA.chapters }];
export const written = books.map((b) => ({ ...b, title: bare(b.title), chapters: b.chapters.map((c, i) => ({ ...c, n: i + 1, title: bare(c.title), ref: `${b.slug}/${c.id}` })).filter((c) => c.written) })).filter((b) => b.chapters.length);
const chapters = new Map(written.flatMap((b) => b.chapters.map((c) => [c.ref, { ...c, book: b }])));
export const chapterOf = (ref) => chapters.get(ref.split('/').slice(0, 2).join('/'));
/** Chapter 4 of Python, or in the book itself Chapter 4 */
export const place = (ref) => { const c = chapterOf(ref); return c ? `${library && written.length > 1 ? c.book.title + ', chapter' : 'Chapter'} ${c.n}` : ''; };
export const ownColour = (slug) => { const li = library && document.querySelector(`[data-book="${CSS.escape(slug)}"]`); const c = li && li.style.getPropertyValue('--own'); return c ? { '--own': c } : undefined; };
/** The page the reader has in front of them. */
export function here() {
  const art = !library && [...document.querySelectorAll('article[data-page]')].find((a) => !a.hidden);
  if (!art || !art.dataset.page) return null;
  const c = DATA.chapters.find((x) => x.id === art.dataset.page.split('/')[0]);
  return { page: art.dataset.page, title: bare(art.dataset.title), ref: art.dataset.ref || '', chapter: c ? bare(c.title) : '' };
}
export const sectionLink = (ref) => ix.section.get(ref)?.href;
