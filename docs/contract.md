# What the page, the app and `us reader` share

Three programs read and write the same data: the page script (`site/page.js`), the app (`app/`) and the command line (`engines/reader.py`). This is what they agree on.

## The contract: data in every page

`engines/learn.py` builds it, `build.py` puts it into `DATA` (the JSON in `<script id="data">`).

```
DATA.kind        "book" | "library"
DATA.learn = {
  book:   "python",                       (library: "" )
  cards:  [{ref, f, b, terms, sec, ch, core}],     f and b are HTML
  ideas:  [{ref, name, html, sec, ch, needs}],     key terms; needs = refs
  tasks:  [{ref, ch, kind, method, terms, mixed, title}],
  sections: [{ref, title, ch, href}],              href from this page
  chapters: [{ref, title, book, ideas}]
}
```

- **ref** never changes: `python/04-lists-dictionaries/01-lists` (section file), `python/04-lists-dictionaries/c-ab12cd34` (card), `python/04-lists-dictionaries/e7` (question), `python/alias` (idea).
- In the library page the same lists hold every book, and `href` leads into the books.
- Element ids on a book page: a question is `#q-e7` on its page; a section is `#04-lists-dictionaries/1` as today, and `[data-ref="…"]` on every `article` and `.q`.

## The contract: the log

`localStorage["us:log"]`, a JSON array that only grows: `{i, t, k, ref, r, s, ms}`. `i` random id, `t` seconds since 1970, `k` one of `read | card | task | undo`, `r` 1 forgot, 2 hard, 3 knew it, 4 easy (task: 3 solved, 2 solved with the hint, 1 not solved), `s` true if the reader said "sure" first, `ms` time taken. `undo` names the `i` it takes back in `ref`.

The page script and the app share it through `window.understudy`:

```
understudy.log.all()            understudy.log.add({k, ref, r, s, ms}) -> entry
understudy.log.on(fn)           called after every change, also from another tab
understudy.go(href)             show a page of this book
understudy.open("palette" | "revise" | "map" | "progress")     set by the app
understudy.toast(text, {undo, tone})                          set by the app; page.js calls it if it exists
```

**Progress file** `understudy-progress.json`: `{"understudy": 1, "saved": SECONDS, "log": [...], "memory": {ref: {s: stability, d: difficulty, due, last}}}`. `us reader import FILE` merges logs by `i`. Links from a book to the shelf carry unseen entries as `#log=` when the page is a local file.

## State of an idea (page and script agree)

First line that fits. **not met**: its section is not read. **read**: no card or task of it answered. **fading**: recall of its weakest card under 0.8, or the last answer to any of its cards was "Forgot", or its last task failed. **used**: a task of it solved without the hint. **remembered**: otherwise. Recall follows FSRS-6: `R = (1 + F * days / S) ^ -w`, `w = 0.1542`, `F = 0.9 ^ (-1 / w) - 1`.
