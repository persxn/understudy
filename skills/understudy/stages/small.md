# SMALL

One author writes the whole small chapter in one sitting. It must read like one evening with a good teacher: a straight line from a question to an answer, with the reader working on the way.

## The line

- Say the chapter in one sentence before you write it. Everything on the first path serves that sentence; the rest is folded or left out.
- **One case runs through all sections**, with the same numbers and names. Each section begins with what the last one could not do. The reader should want the next page.
- What the reader asked for, in their own words, stands open and early. Never fold it, never leave it to an exercise. If they asked where it matters today, that is a passage of its own in the open text, not a line in a history box and not the end of a derivation.
- Two to four sections, up to six if 20 pages or more are allowed, and then `NN-looking-deeper`. A newcomer reads one in 10 to 15 minutes.

## A section

1. **The problem**, two or three sentences, with real numbers.
2. **A guess** (`::: predict`) on the thing that surprises people, directly before the film, the calculator, the output or the figure that settles it. Never before a figure that only repeats.
3. **The idea**: `::: define` with the official sentence, exam-ready, then plain words. Explain a word in the sentence that needs it: `**Jam signal** means ...`. A table of words only where four or more arrive together; seven rows at most.
4. **One worked example** with the running case, each step with its reason, checked by another route. The usual mistake stands beside the step where it happens.
5. **The reader's turn**: `::: q complete`, the same method with other values, last two steps missing. Short.
6. **One line to keep.**

Not every section needs every part in this order. Leave out what adds nothing: a second figure of the same thing, a summary of what was just read, a form to fill in, a heading for two sentences.

Once in the chapter, where they fit best:
- **Why it exists** (`::: why`): what people did before, what this replaced, who made it, who uses it today, where it is the wrong choice. Told as reasons, in the running text's voice.
- **Something real** (`::: real`): one command, one measurement or one thing to look at on the reader's own machine, with what they should see.
- **A habit of professionals** (`::: craft`), as two or three sentences and the form itself. No labels such as "Purpose" or "Use 1".

## Looking deeper

The last section is always `NN-looking-deeper.md`. The lesson is over and the reader has what they came for; now show them why it is worth more. It is open, printed and never folded, and it is where the chapter earns the word *depth*. The pace of the sections before it stays as it is.

- Three or four questions that somebody who knows this for a living would ask, each as a `## ` heading in the form of a question: where the rule or formula stops being true and what measurements say against it; why the designers chose this number and what the other choice would have cost; what changes when one quantity grows ten times; the famous mistake that people repeat; what happens in the case that the lesson left out.
- Answer each completely: the reason, the numbers worked out for the running case, a source, and what follows for someone who has to decide. A sentence that only says that something is complicated is not an answer.
- One of them is a `::: example`, and one a figure, a `try` or a table that compares, if it shows more than the words.
- Take them from the research. If the research does not hold three good ones, say so in your reply instead of filling the space.
- End with one question that needs two of these answers together, and its answer.
- No new key terms unless one is needed; explain a word in its sentence.

## Folds

`::: inside` is folded on the page and not printed. At most one in a section (two if the book may have 20 pages or more), none in most. It answers one question that a curious reader has at that point, and answers it completely: a derivation is either whole, step by step, in a fold, or not there, with one honest sentence on where the number comes from. Give the reason that really produces the number; a reason that does not is worse than none. In a chance, say which cases are counted and why they are multiplied or added. Nothing outside a fold may use a word that only the fold explains.

## Exercises

`exercises.md` ends the chapter: the problems an exam would ask first, one after the other, then `## Mixed problems`, where nothing says which method fits. One of them is a case from real work with a tempting wrong answer. Each answer gives the result, the reasoning in short, and a check by another route. Name exercises by their number on the page, never by their id. If your briefing names tasks of the job, each is done in one of these exercises or in the `::: real` part, and that block carries `job=J1`.

## Files, in this order

1. `tree.md`: `## 01-name: what the reader can do after it` for each section, below it `changes: value`, `changes: movement`, both, or `changes: nothing`, the id of its worked example, and three to six lines on what it says. Nothing more.
2. `chapter.yaml`: `can`, `why` (two sentences without technical words), `summary` (120 to 200 everyday words), `thread` (one line), `archetypes: [{name, method, example, exercises: [ids]}]`.
3. `terms.yaml`: `id: {name: ..., words: [...], kind: key or support, at: 1, needs: [...], code: [...], tex: [...]}`. Key terms are the two to six ideas a card would ask for.
4. The sections, `01-name.md` and so on, then `exercises.md`.

Save each file whole. The answer to a save says what the check found and what programs, films and calculators show; write from that, not from memory. Mend a file before you go on to the next one. When all are saved, read your own chapter once in your head from start to end as the reader named above: is there a word before its meaning, a step without a reason, a sentence nobody would miss? Mend that, and stop.
