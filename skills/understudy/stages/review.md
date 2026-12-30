# REVIEW

1. Run `us gate SLUG CHAPTER`. Everything it reports must be fixed before a person's time is spent reading.
2. Start the `reviewer` agent of this plugin with the chapter's folder and the output of `us known SLUG CHAPTER`. Say nothing about how the chapter was written. Where agents are not available, start a new session with `agents/reviewer.md` as its instructions.
3. It writes `flaws.md`, one line each: `- [ ] FILE:LINE CODE what the reader is missing`.
4. Fix every flaw, one file at a time, all of a file's flaws together. Settle a `DOUBT` by running it or looking it up, never by rewording it. Tick the line and add what you did: `- [x] ... -> fixed: ...`. If a flaw is wrong, say why on its line.
5. Look for the same flaw elsewhere in the chapter.
6. Gate every file you changed.

One review per chapter. There is no second.

| Code | Meaning |
|---|---|
| `UNDECLARED` | used before it is explained |
| `WEAK` | defined, but a newcomer still would not understand it |
| `LOST` | a step or a reason is missing |
| `RUSHED` | more than one move at once |
| `SHALLOW` | says what, not why or how |
| `PURPOSE` | does not say why the thing exists, what it replaced or when to use it |
| `IMPRACTICAL` | the reader could not do it for real from this |
| `VOICE` | storytelling, hype or filler |
| `ORPHAN` | no link to its neighbours or to real use |
| `UNSEEN` | a question or lab step needs something nobody taught |
| `DOUBT` | may be wrong |
