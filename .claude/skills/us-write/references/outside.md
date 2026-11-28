# An outside reading: one original source, found now, for this reader

Read this when `us_plan.py brief` says an outside reading is due. The product ships no reading list on purpose: you find the source for what these chapters taught, and the scripts and the reviewer check that it is real and that the reader worked on it.

**What to look for.** One source, of the kind that fits what the last three chapters taught:
- a **classic**: the paper, book chapter or original document where the idea was first set out (the system's own design paper, a standard, the language designer's account);
- a **case**: a large organisation's own engineering write-up of how they built or run such a system at a scale this reader cannot yet reach;
- an **incident**: the organisation's own report of an outage, where the mechanism just taught is what failed.

Prefer the original over anyone's summary of it. One is enough; a second is never added to make the chapter look learned.

**It must fit this reader.** They must already hold what it needs: name those ideas and the sections that taught them. If the whole of it is too hard, pick the pages that are not and say which to skip. If nothing fits yet, write `- none: N (date, why)` in `LIBRARY.md` and move on; the reading comes due again later.

**Never from memory.** Open the link today with the web tool. If you cannot open it, there is no entry: a title you remember is not a source. What you write about it is only what you saw on the page.

**The entry**, in the book's `LIBRARY.md` (the shelf entry format):

```
### borg-2015
- kind: classic
- title: Large-scale cluster management at Google with Borg
- link: https://...
- cost: free
- checked: 2026-11-28
- chapter: 6
- why: the problem it answered, in one sentence, and what of today's tools grew from it
- needs: what the reader must already know, with section numbers
- skip: the parts to leave for later
- time: about 90 minutes
```

**In the chapter** it is a task in the practice section, never a lesson: two lines on why this source and how to read it, the link, then three or four questions tagged `read="ID"`, answers hidden, which the reader can only answer by reading it. Ask for the problem, the idea and its cost, and what it means for something this book has already built; never for a summary.

**For an incident, the ten questions** (set the four or five that this report can answer; the last is always asked):
1. What was the system meant to do, and what did its design assume?
2. What changed just before it failed?
3. What actually failed: the mechanism, step by step?
4. In what order did things happen?
5. How far did it spread, and why that far?
6. Which safeguards existed, and why did each not stop it?
7. How was it noticed, and how long did that take?
8. What did the engineers do to recover, and what did they choose not to do?
9. What was changed afterwards?
10. How would you design it differently, and what would that cost?

**Weak:** "Read the Dynamo paper. Summarise it." **Better:** "Read sections 4.1 to 4.4 (skip 5 and 6). Your order table in 5.3 lives on one machine: which of the paper's three techniques would it need first if it lived on three, and what would a reader of your table see while two copies disagree?"
