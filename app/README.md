# The app

Palette, notices, revision, map and progress, for every page. The sources are here; the page uses two built files, `site/app.js` and `site/app.css`, which are committed. Readers and authors never need Node.

After a change in `src/`, with Node (22 was used; one package asks for 24 and only warns):

    cd app && npm ci && npm run build

Then `./us build SLUG` puts the files into the pages, and `pytest tests/test_app.py` tries every screen.
`src/memory.js` holds the rules of `docs/contract.md` and knows no page. `src/main.jsx` ties the app to `window.understudy`.
`NOTICES.md` is written by the build. Without the two files a page still works, with its own plain search.
