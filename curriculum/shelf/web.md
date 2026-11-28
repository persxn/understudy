# Shelf: web

### flexbox-froggy
- kind: game
- title: Flexbox Froggy
- link: https://flexboxfroggy.com/
- cost: free
- checked: 2026-11-20
- for: html-and-css 8
- time: 30 minutes
- covers: type flex declarations to move frogs; levels on justify-content, align-items, flex-direction, order, align-self, flex-wrap, flex-flow, align-content; no sign-in seen
- misses: normal flow, `gap`, `flex: 1`, `min-width: 0`
- after: A long word stops a flex item shrinking on a phone; which declaration fixes it, and why?

### grid-garden
- kind: game
- title: Grid Garden
- link: https://cssgridgarden.com/
- cost: free
- checked: 2026-11-20
- for: html-and-css 9
- time: 30 minutes
- covers: type grid declarations to water plants; levels on grid-column, grid-row, span, grid-area, order, grid-template-columns and -rows, `fr`; no sign-in seen
- misses: `grid-template-areas`, `auto-fill` with `minmax()`, grid against flex
- after: Show as many 200px-or-wider columns as fit, with no media query: what goes in `grid-template-columns`?

### css-diner
- kind: game
- title: CSS Diner
- link: https://flukeout.github.io/
- cost: free
- checked: 2026-11-20
- for: html-and-css 5
- time: 30 minutes
- covers: type a selector; a right one advances a level; hover shows the markup; a help button; no sign-in seen
- misses: the cascade: specificity, order, `!important`, `@layer`, inheritance
- after: `#main p` and `.note.warn` both colour one paragraph; which wins, and how would the class win without `!important`?

### type-challenges
- kind: game
- title: Type Challenges
- link: https://github.com/type-challenges/type-challenges
- cost: free
- checked: 2026-11-20
- for: typescript 7,9
- time: 2 hours (warm-up and easy)
- covers: type puzzles with an online judge, strict mode; 1 warm-up, 13 easy, 104 medium, 55 hard, 17 extreme; MIT
- misses: when a union beats a generic; `Omit` taking any key, so a typo removes nothing
- after: `fetchJson<T>()` returns `response.json()` as `Promise<T>`; what has `T` proved about the data?

### portswigger-xss
- kind: lab
- title: Web Security Academy: cross-site scripting
- link: https://portswigger.net/web-security
- cost: free
- checked: 2026-11-20
- for: javascript 13
- time: 2 hours
- covers: 30 XSS labs on deliberately vulnerable sites; "100% free"; an account tracks progress
- misses: `textContent` against `innerHTML` in your code; bubbling, `currentTarget`, delegation
- after: A comment box strips `<script>`, then uses `innerHTML`; why is it still exploitable, and what closes it?
