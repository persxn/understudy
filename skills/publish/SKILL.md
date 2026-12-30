---
name: publish
description: Builds an Understudy library and puts it on GitHub Pages, after the user has said yes to making it public.
argument-hint: "[book]"
disable-model-invocation: true
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/us" *)
---

Publish: $ARGUMENTS

`us` means `sh "${CLAUDE_PLUGIN_ROOT}/us"`.

1. Run `us build SLUG --pdf` for each book to be published. Open `index.html` and one chapter, and look at them.
2. Run `us reader private`. If it says STOP, publish nothing until it no longer does. If a chapter has a `capstone.md`, ask whether that page may go: it grew out of the reader's own life.
3. Check what would become public: list the files git would add. Leave out `capstone.yaml`, `research.md`, `syllabus.md`, `flaws.md` and `score/` unless the user wants them shown. Look for private names, addresses and keys.
4. **Ask.** Say which repository, that anyone on the internet will be able to read the books, and which files go. Go on only after a yes given now.
5. Commit and push to the user's repository. Never delete or overwrite a repository; if one is in the way, ask.
6. Turn on Pages from the root of the main branch: `gh api repos/OWNER/REPO/pages -X POST -f 'source[branch]=main' -f 'source[path]=/'`. Add an empty `.nojekyll` file.
7. Wait until the page answers, open it, and give the user the address.
