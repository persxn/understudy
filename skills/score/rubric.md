# How a chapter is scored

Two results that are never mixed. **Facts** are measured by a script and are the same every time. **Marks** are judgements by readers who did not write the chapter.

## Facts (`us score`, no AI)

| Fact | Counted from | Must be |
|---|---|---|
| Terms explained before use | every term, symbol, command and abbreviation in the term list | all |
| Steps that give their reason | every step of every worked example and derivation | all |
| Largest jump in code | new lines in one block | 10 at most |
| Programs really run | runnable blocks, with the output on the page compared to a real run | all but those marked, with a reason |
| Something real to do | sections with a hands-on part that says what to do, what to see and what to check | all |
| Practice | questions with full answers; kinds of problem that have both an example and exercises | all four kinds a section; every kind of problem |
| Figures and players | diagrams, plots and things to step through | shown, no limit |
| Code printed twice | lines of code in the text that an earlier section already showed | shown; under a third is good |
| Section patterns | how many different orders the sections use | shown; one single order is monotonous |
| Flaws | what the reviewer found, and what is still open | none open |

## Marks (four readers, 1 to 10)

Each reader reads the whole chapter once, as one kind of person: a **newcomer** who has barely programmed, a **developer** who uses the tools without knowing how they work, an **expert** who teaches the subject. A fourth, the skeptical **teacher**, judges whether a student would really learn: who does the work, what is left after three weeks. The teacher forms an opinion before seeing any other, and gives evidence for each claim.

| Mark | The question | 5 | 8 | 10 |
|---|---|---|---|---|
| Clarity | Did I understand each sentence the first time? | reread often | reread twice or less | never |
| Pacing | Was there ever more than one new thing at once? | several jumps | one or two | none |
| Depth | Do I know why it exists, how it works inside, and why it was made so? | what, not why | most whys answered | I could defend the design to an expert |
| Practical | Could I do it on real equipment or data tomorrow? | with other help | with this open beside me | and mend it when it fails |
| Textbook | Could I copy the definitions into an exam? | loose | exact, and before use | the best I know |
| Enjoyable | Did I want the next page? | I pushed myself | mostly | I lost track of time |
| Overall | Would I choose this over what I know? | an ordinary book | a book I would recommend | the best published book I know |

A mark of 9 or 10 must name the published book it is compared with. A mark below 8 must quote the passage that cost it. A wrong fact limits Overall to 6.

**The rating** is the average of the four Overall marks. **Ready** means: every fact is as it must be, every mark averages 8 or more, no single mark is under 7, and no flaw is open.

## What the rating cannot tell you

The readers are AI models (Sonnet, unless you ask for another), and they tend to like text that AI wrote. They see the words and descriptions of the figures, not the finished page. Marks from different days differ by about half a point, so do not read meaning into 8.3 against 8.5. A person who reads the chapter and then solves a new problem is worth more than all of this.
