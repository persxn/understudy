// The small set of parts every screen is made of. Shaped as in shadcn/ui: the behaviour comes from a library, the look from look.css.
import { memo, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { Dialog } from '@base-ui/react/dialog';
import { Toaster as Sonner, toast as sonner } from 'sonner';
import NumberFlow from '@number-flow/react';

export const Button = ({ go, big, className = '', ...p }) => <button type="button" className={`btn${go ? ' go' : ''}${big ? ' big' : ''} ${className}`} {...p} />;
export const Key = ({ children }) => <kbd aria-hidden="true">{children}</kbd>;

const EASE = 'cubic-bezier(.23,1,.32,1)', roll = { duration: 200, easing: EASE };
export const Rolling = (p) => <NumberFlow transformTiming={roll} spinTiming={roll} opacityTiming={roll} willChange {...p} />;

/** HTML from the book, with its formulas set. The page carries KaTeX whenever a card or an idea has one. */
function maths(box) {
  if (window.katex) for (const s of box.querySelectorAll('.tex:not(.ok)')) { window.katex.render(s.textContent, s, { displayMode: s.classList.contains('big'), throwOnError: false, strict: false, trust: (c) => c.command === '\\htmlClass' }); s.classList.add('ok'); }
}
export const Html = memo(function Html({ html, as: T = 'div', ...p }) {
  const r = useRef(null), inner = useMemo(() => ({ __html: html }), [html]);
  useLayoutEffect(() => maths(r.current), [html]);
  return <T ref={r} dangerouslySetInnerHTML={inner} {...p} />;
});

export function usePhone() {
  const q = useMemo(() => matchMedia('(max-width:640px)'), []), [on, set] = useState(q.matches);
  useEffect(() => { const f = () => set(q.matches); q.addEventListener('change', f); return () => q.removeEventListener('change', f); }, [q]);
  return on;
}

/** One window for all screens: a panel on a desk, the whole screen on a phone. It keeps the focus and gives it back. */
export function Window({ view, still, host, onClose, back, children }) {
  return <Dialog.Root open={!!view} onOpenChange={(on, why) => { if (on) return; if (why.event?.target?.closest?.('[data-sonner-toaster]')) return why.cancel(); onClose(); }}>
    <Dialog.Portal container={host}>
      <Dialog.Backdrop className="u-back" />
      <Dialog.Popup className="u-win" data-view={view} data-still={still || undefined} initialFocus={() => host.querySelector('[data-first]') || true} finalFocus={back}>{children}</Dialog.Popup>
    </Dialog.Portal>
  </Dialog.Root>;
}
export const Head = ({ title, children }) => <header className="u-head"><Dialog.Title className="u-title">{title}</Dialog.Title>{children}<Dialog.Close className="btn u-shut">Close</Dialog.Close></header>;
export const Shut = (p) => <Dialog.Close className="btn" {...p} />;
export const Name = (p) => <Dialog.Title className="u-hide" {...p} />;

export const Toaster = () => { const phone = usePhone(); return <Sonner position={phone ? 'bottom-center' : 'bottom-right'} visibleToasts={2} gap={10} offset={24} mobileOffset={{ bottom: 'calc(var(--dock,0px) + var(--low,0px) + 14px)', left: 12, right: 12 }} toastOptions={{ unstyled: true }} />; };
/** A notice: only ever the answer to something the reader has just done. */
export function toast(text, { undo, tone, stay } = {}) {
  sonner.custom((id) => <div className="u-toast" data-tone={tone}><span>{text}</span>{undo && <Button onClick={() => { undo(); sonner.dismiss(id); }}>Undo</Button>}</div>, { duration: stay || (undo ? 7000 : 4000) });
}
