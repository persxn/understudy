# Exercises

**The ladder.** A chapter's practice climbs in three steps, and each section's **Check yourself** sits on the first rungs.
- *Guided*: one idea, familiar material, a nudge. Proves the reader followed.
- *On your own*: several ideas, new material, no nudge. Proves the reader can transfer.
- *Project or case*: the whole chapter, with choices nobody made for them. Proves the reader can do the job.

**Question types that make the reader act.** Recall ("what is a commit?") checks memory, not understanding; avoid it. Use these, one example each:
- *Predict*: "Before running it: what does this print when the list is empty?" The reader must run the model in their head; a wrong prediction is the most useful moment in the chapter.
- *Find the fault*: "This Dockerfile rebuilds every dependency on each code change. Which line causes it?" Real faults with real symptoms, not typos.
- *Change it*: "Make the endpoint return 404 instead of 500 for an unknown id. Which one line changes?" Small, precise edits show the reader where the moving parts are.
- *Decide*: "Two options for storing sessions: in memory or in Redis. Your app runs on three servers. Which, and why?" There is a better answer and a reason; say both.
- *Explain to a friend*: "A colleague says `git pull` is the same as `git fetch`. In three sentences, what would you tell them?" Forces the reader to order the idea in their own words.

**Tag every question.** On the line directly above each question's or task's first line (its number or its heading) goes `<!-- q: idea=ID type=TYPE -->`: the idea it tests (an id from the plan) and what it makes the reader do: `recall`, `explain`, `predict`, `fix`, `apply`, `decide` or `build`. When a question exists to catch one wrong belief, name it: `wrong="break leaves both loops"`. The reader never sees the tag. The practice script uses it, with no AI, to tell an idea the reader can only repeat from one they can use, to bring a wrong belief back until it is gone, and to choose what to revise.

**Hidden answers.** Every question has its answer in `<details>`, and the answer teaches: the result, the reason, and the most likely wrong answer with why it is tempting. Weak: "`B`." Better: "`B`. The inner loop's `break` ends only the inner loop, so the outer one carries on with the next row. If you said `A`, you pictured `break` leaving both loops; that needs a flag or a function return." An answer that is a program is tagged and run (`rules/book-standard.md`, `answer`).

**How a chapter project is set, by kind.**
- *Language*: a small complete program for a stated problem, with sample input and the expected output, so the reader can check it runs right.
- *Tool*: a job on a real set-up, ending in a state the reader can show (`git log --oneline --graph`, `docker ps`, a page that loads), plus one deliberate breakage to recover from.

**Break it, then fix it** (the deliberate breakage, and any lab of this kind): say what the set-up should do and let the reader see it work; break it, or have them break it, in a copy they own and can throw away, never on anything real; they find the cause themselves; they repair it and show it working again; then one question on how it would have been noticed or prevented. Give three hints before the answer, each in its own `<details>`: where to look, what to compare, then the cause. The answer comes last.

**Find it yourself** (when the brief asks for one; tag the task `look="where"`): the reader finds one operational fact in the tool's own help, documentation, logs or source, never in this book: a default, what a flag really does, the exact error for a wrong input, a limit, what a log line means. Pick one that would cost them an hour at work if they guessed it wrong. The answer says where it is found as well as what it is.
- *Framework*: a feature added to the running project, with the request and response (or the screen) that proves it works and the test that pins it.
- *System*: a trace or experiment on a new situation: fill a table, predict, then check by running where the machine allows; answer gives the full table.
- *Skill*: the practice done on the reader's own material, then judged against the chapter's checklist; the answer is a model version with its reasons, since the reader's own work cannot be marked here.

Every project states what done looks like, in a form the reader can test alone. Where a program can be run, give the model answer `check="COMMAND"` (for example `check="python3 receipt.py"` with its `stdin=`): `python3 scripts/us_practice.py check <book> N.M --in THEIR-FOLDER` then runs the reader's own program and compares what it prints with the model's real output. Where nothing can be run, put `<!-- checklist: id=NAME -->` above 3 to 10 yes/no tests the reader applies to their own work. Tell the reader that command in the project's text, with their folder's name. A project with no finish line is either skipped or never ends. When the chapter gives the reader that command, say once where to type it: in the understudy folder (the one that holds `book/`), in the terminal, not inside their own project folder.
