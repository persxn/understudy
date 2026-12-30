# STRUCTURE

Plan one chapter to `standard.md`, which is the same for every subject. Write `plan.md`, `tree.md`, `terms.yaml` and `chapter.yaml` in its folder.

`plan.md` holds the end: the finished program, configuration or solved problem, run and working. Everything the sections build is a piece of it. A function keeps its name, inputs and results from its first appearance to the end, so nothing is built twice. Give it one heading for each section, `## 01-name`, with the code and values that section uses, and last `## The finished program`: each writer sees only the start, their own part and the end.

The project of the book goes on from the files the briefing lists under "Files from earlier chapters": same file names, same functions, same results. If this chapter must change one of them, the change is a lesson of its own: say what was not enough, and show the old and the new.

## tree.md

One heading per section, `## 01-name: what the reader can do after it`. Under it, one line per leaf: a paragraph group, figure, worked example, player, real activity or question, and what the reader understands after it.

- Straight under each heading: `changes: value`, `changes: movement`, both, or `changes: nothing`. A value changes when the reader should ask "what if this number were larger?". Something moves when it travels, waits, takes turns or is built up. The writer then owes the reader a `play` or `try` for a value and a `scene`, `steps` or `trace` for a movement, so name the input to change or the case to show. `us help scene` lists the simulators; choose one before inventing a drawing.
- For each section name its predictions (two; one in a small chapter): the output, film or player that holds a surprise, the question, and the wrong answers people believe. Plan them first: the section is built round them.
- Say where each task of the job is practised, with its mark: a `::: real job=J1` in a section, an exercise `job=J1`, or a step of the lab. One practice for one task; it replaces a weaker exercise and does not lengthen the chapter.
- Say what is folded: the inside, and forms that are good to know and not needed today (`craft rare`).
- For each section also name the earlier idea its `recall` asks for and where it stands (reach back further than the last section), its `keep` line, and its `why`: what people did before, what this replaced, who uses it, where it is the wrong choice. Take the facts from the research notes.
- Every habit that `## Teachers` gives to this chapter gets a place in it, with its credit and its proof. At least every second section has a `craft`: a short form, a lesser-known tool or a habit of professionals that fits what the reader now knows (the syllabus lists them; `teachers.md` says where they come from). Name its two uses. A form that saves the reader work today must not wait for a later chapter because it is "advanced".
- The first section of a book introduces the subject itself: its history, what it replaced, what is special about it, what industry uses it for, and where another tool is better.
- **One subject at a time.** Use a tool or a language only if the reader knows it or the book is about it. A chapter on networks for someone who never said that they program has no program in it: calculate on paper, in a `try` or in a `play`, and use real commands. Teaching a second subject on the way loses the reader of the first.
- **A small chapter** (`size: small` in book.yaml): two to four sections of at most 8 leaves, one key idea each; one `why` at the start, one `inside`, one `real`, one `craft` in the whole chapter; no lab. If `pages:` is set, the briefing says how many words a section may have on paper: plan no more leaves than fit, with one example and two or three figures each, and give depth to the folds.
- Otherwise four to six sections. One key idea per section, two at most, and at most 14 leaves: a section is read in 15 to 20 minutes, code included. A side topic goes to an exercise or a later chapter. Name what a leaf shows in one line, and leave the wording to the writer. If a section needs three, make it two sections.
- Each section ends on something it still cannot do. The next one solves that.
- Give every large program, derivation or algorithm its own chain of leaves: the smallest part that runs, then one part at a time. Name the file each part goes into.
- Language basics count as ideas too. Functions, pairs and lists each need a small run of their own before they are used together.
- Say how the thing is done in general and in professional tools, not only in this one program, and name the standard terms a reader would look up.
- Read the tree as a newcomer. Wherever they would ask "why?" or "what is that?", add a leaf.

**Hard spots.** The briefing lists those of this chapter and the form for a deep one (`hardspots.md`). In tree.md give each deep one a leaf group of its own under a heading, in the section that first needs it, and write beside it what goes out for it: `H1 instead of: the part on ..., 330 words`. Say which later question brings it back. For each brief one name the prediction or the question that will catch the belief.

## terms.yaml

Every term, symbol, command and abbreviation. Do not write it from memory. Collect it from the glossaries in the research notes, from `us symbols FILE` run on a draft of the planned code and formulas, and from the words those definitions use, followed down to everyday words.

```yaml
subnet: {name: subnet, words: [subnetwork], kind: key, at: 2, needs: [network, prefix], figure: true}
prefix: {name: prefix length, words: [prefix], code: [], tex: [], kind: support, at: 1}
```

`kind: key` gets its own Definition; `support` gets a line in a "Words you need" table. `at` is the section that defines it. `code` and `tex` list the notation it covers, such as `for`, `INDENT`, `-c` or `eta`. Set `figure` for anything about position, order, memory, shape or change.

## chapter.yaml

```yaml
can: [...]            # from the syllabus
why: ...              # two or three sentences: what goes wrong without this
summary: ...          # 150 to 200 everyday words that prepare the reader
thread: ...           # what this chapter adds to the project
archetypes:           # every kind of problem this topic is known for
  - {name: ..., method: how you can tell which method fits, example: ex-id, exercises: [e1, e2]}
```

`why` and `summary` come before every definition, so write them without technical words.
