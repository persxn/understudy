// "Ask Claude about this": no model in the page. It copies the passage, where it stands and a good first question.
import { DATA, here } from './data.js';

let last = '';
/** Remember what is selected before a press or a dialog takes it away. */
export const note = () => { const s = getSelection(), n = s && s.anchorNode, e = n && (n.nodeType === 1 ? n : n.parentElement); last = s && !s.isCollapsed && e && e.closest('#main') ? s.toString().trim() : ''; };
export const chosen = () => last;
export function question() {
  const h = here(); if (!h && !last) return '';
  const where = h ? `I am reading "${h.title}"${h.chapter && h.chapter !== h.title ? ` in the chapter "${h.chapter}"` : ''} of the book "${DATA.title}".` : `I am looking at the shelf of my Understudy books.`;
  const file = h && h.ref ? `\n(The section is books/${h.ref.replace('/', '/chapters/')}.md)` : '';
  const part = last.length > 4000 ? last.slice(0, 4000).replace(/\s+\S*$/, '') + ' …' : last;
  return part
    ? `${where}${file}\n\nThis is the part I am asking about:\n\n${part.split('\n').map((l) => ('> ' + l).trimEnd()).join('\n')}\n\nPlease explain it in plain words with one small example of your own. Then ask me one question that shows whether I have understood it, and wait for my answer.`
    : `${where}${file}\n\nPlease ask me three short questions about it, one at a time, and wait for each answer. Start with the idea that most people get wrong. When I am wrong, explain why with one small example.`;
}
export async function copy(t) {
  try { await navigator.clipboard.writeText(t); return true; } catch { /* the old way, for pages from disk */ }
  const a = document.createElement('textarea'), back = document.activeElement; a.value = t; a.style.cssText = 'position:fixed;top:0;opacity:0'; document.body.append(a); a.select();
  let ok = false; try { ok = document.execCommand('copy'); } catch { ok = false; }
  a.remove(); if (back && back.focus) back.focus({ preventScroll: true }); return ok;
}
