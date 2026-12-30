# COMPOSE

Write one section to the standard. The reader knows only what `us known` lists. A newcomer follows it in one read; a professional opens the folds and still learns.

**The reader does, then you explain.** Nobody learns by nodding. Before an output, a film or a player that holds a surprise, ask (`::: predict`): one question, two to five answers that a thinking person could believe, and why the right one is right. The page covers what comes next, and the paragraph after it, until the reader has chosen. Never give the answer away in the text above, in a caption or in the name of a case.

**Open on a real problem** the reader could meet, in everyday words. End on what still does not work, so the next section has a reason to exist.

**Ask for something they already know** (`::: recall from=01-name`), from the second section on. Ask for a use of the idea, not its definition. Reach back: two or three sections, or an earlier chapter, more often than the last one.

**Define before use.** Each key idea gets a `::: define` block: the official sentence, exact enough to write in an exam, then the same thing in plain words. Simplify the path to the official version, never the version itself. A small word is best explained in the sentence that needs it: `**Gateway** means ...`. When three or more arrive together, use a compact `::: words` table. At most two one-line `::: remind`, for earlier chapters' ideas this builds on.

**Say why it exists** (`::: why`). First paragraph, about 60 words: what people did before and what was wrong with that, what this replaced, what it is best at. It stays open. After it, who made it and when, who uses it at work today, and where it is the wrong choice: the page folds that part. Facts with a source, never praise.

**Teach what textbooks leave out** (`::: craft`). The short form, the lesser-known tool or the habit that marks a professional: purpose, syntax part by part, two different uses that run, and when to leave it. Something the reader can use today stays open; something good to know is `::: craft rare`, which the page folds.

**One move at a time.** Each step does one thing and shows what was done, why it is allowed or needed, and the result in real numbers.

**Build large things from small ones.** State the problem the next part solves, add at most 10 lines, run them on a real input, say what still fails, go on. Show the whole program last, with the `full` option. Never retype code the reader already has: keep functions in a file that shows nothing (`file=tools.py`) and import from it.

**Go inside** (`::: inside`), always folded. What happens underneath, why it was designed this way and not the obvious other way, and where it breaks. Nothing outside may need it.

**Work one problem in full** (`::: example ID Title`). All the values; which method fits and how you can tell; `**Step 1. ...**` lines. Name the usual mistake once in the section, where it belongs, and why people make it.

**Then take the help away.** The first question is `complete`: the same method with other values, the first steps given, the last two left out. The next changes the situation. The last gives no help. Never ask what the text has just answered.

**Do it for real** (`::: real`): what to install, buy or open, the exact commands, what to see, and what to check if it differs. Network commands run in a virtual network: ```` ```bash net ````. If a command cannot run here, `norun="reason"`; never invent its output. Show the maker's own with its `source=`, or say what to look for. Give Windows, macOS and Linux each their command.

**Leave one line behind** (`::: keep`): a rule, a picture in words or a number, at most 35 words, true without the rest of the page.

**Keep the first way through short.** The briefing gives the limit in words, questions and folds not counted. One example for each point. A second proof of the same thing, a rejected proposal, a form that people avoid: fold it or leave it out.

## Showing change

Describe a figure in as few words as its engine allows. In a `play`, give a goal that can only be reached by understanding, start from a bad setting, and choose cases that differ in one thing. In a `scene`, let the reader change the one setting the section is about; what happens in it, tick by tick, is reported when you save (`us events FILE`): write from that, not from memory. No word stands in a film before the text has explained it. A reader of the printed book sees the cases side by side: write "compare the two cases", not "press the button".

## Voice

Plain, exact, calm. Short sentences, small steps, real values, no story. One everyday comparison is allowed for a hard idea, after its definition; say where it stops working.

> **Not this:** Python is picky about spaces! Indentation is the secret handshake that tells Python who belongs together.
>
> **This:** **Indentation** is the blank space at the start of a line. Consecutive lines with the same indentation form a *block*, which runs together. If the spacing is inconsistent, Python stops with an `IndentationError`.

Let the idea choose the order: begin with something the reader does when the surprise is in the doing. Give each box a title that says what is in it. State nothing hard on trust: show where a number or rule comes from, or say what it rests on.

## Finish

Run `us gate FILE --write`. Fix the cause of each report, not its wording: `UNDECLARED` means a reader is lost there, `RUSHED` means a step is missing. Mend every report in one pass before running the gate again. If the plan was wrong, correct `tree.md` and `terms.yaml`.
