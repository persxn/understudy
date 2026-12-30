# The standard

The same for every subject, book and writer. The subject decides *how* a part is done, never *whether* it is there. The gate checks every line marked ✓, and `us audit` compares all chapters of all books.

## Every section has
1. ✓ a **problem** the reader could meet
2. ✓ from the second section on, a `recall from=...`: one question on an earlier section, answered from memory. It reaches further back than the last section more often than not
3. ✓ a **definition** of the key idea: the official sentence, word for word usable in an exam, then plain words. Never replace the official one, never leave it alone
4. ✓ two **predictions** (`predict`): the reader chooses before the output, film or player opens
5. ✓ something to **operate**, where the plan says that a value changes or something moves
6. ✓ one **example** worked in full, with a reason in every step and a check by another route
7. ✓ **inside**, folded: the mechanism, and why it was not designed the obvious other way
8. ✓ **why**: the purpose, open; its history and limits, folded. What people did before, what this replaced, who uses it today, and where it is the wrong choice. The first section of a book does this for the whole subject, at length
9. ✓ **craft** (`craft rare` is folded), in at least every second section: what textbooks leave out. A short form, a lesser-known tool or a habit of professionals, with its purpose, its syntax, two uses and when to leave it. `teachers.md` says which skills to learn from
10. ✓ **real**: done with real tools, with what to see and what to check if it differs. What did not run on the author's machine says so, and every output shown for it names its source
11. ✓ one or two `keep` lines: at most 35 words, true without the rest of the page
12. ✓ three questions or more, with less help each time: `complete`, then others, then `build`
13. ✓ at most 2,400 words on the first way through, folds and questions not counted

A topic that confuses beginners gets the form of `hardspots.md`.

A small chapter ends with `NN-looking-deeper`: three or four questions an expert would ask, answered in full. Its other sections need 1 to 6, `keep` and two questions in every section, and `why`, `inside`, `craft` and `real` once in the chapter, with at most 1,300 words a section

For a hard idea the order is: problem, something to operate, official definition with plain words, one worked case, inside, keep. For others, let the idea choose, and do not repeat the order of the section before.

## Every chapter ends with
- ✓ exercises on every kind of problem, rising from remembering to judging: at least one `judge` question ("which would you choose here, and why?"), and a `hint:` in every `build` and `judge`
- ✓ `## Mixed problems` at the end: nothing says which method fits, and some need an earlier chapter
- ✓ a way to check every `build` and `fix` without the author: a test file for programs, a command or a second calculation for the rest
- ✓ a lab: Run, Change, Break, Extend, Your own (the reader's own data, network, machine or program)
- ✓ a cheat sheet and cards

## Choose by what the idea is, not by subject habit
| The idea is | Show it with |
|---|---|
| a number that depends on numbers | `play`; `try` when there is nothing to draw |
| something that travels, waits or takes turns | `scene` |
| a program's variables | `trace` |
| an algorithm's state | `steps`, or `scene sort` |
| a chain of formulas | `derive` |
| parts and how they connect | `diagram architecture` (rows, columns, borders), `flow`, `network`, `tree`, `layers` |
| something that is in one state at a time | `diagram state` |
| a layout in memory or in a packet | `diagram memory`, `bits`, `array` |
| messages in order | `diagram sequence` |
| measured values | `plot` |

| Subject | Operate | Do for real | Self-check |
|---|---|---|---|
| mathematics, machine learning | `play` on the formula | own data, own code | test file, second calculation |
| networks | `scene`, `play` subnet | commands in the virtual network, own router | `ping`, `ip route get`, `ipcalc` |
| Linux, operating systems | `scene` on processes and services, `play` on permissions and sizes | commands in a throwaway machine | the command that shows the state |
| programming, compilers, data structures | `trace`, `steps`, `scene sort` | the program, grown part by part | test file |
| databases, distributed systems | `scene` with beats, `diagram sequence` | a real server in a container | a query that proves it |

## Every figure
- One job. Say what to look at before it and what it showed after it.
- ✓ a caption or `alt` that says what it shows, not what it is.
- Colours mean the same everywhere: **yellow** look here, **green** done or right, **red** wrong, lost or collided. Blue, pink, orange, violet and teal only tell things apart. Never explain a figure by colour alone.
- Real values from this chapter's running example, with units. The same thing has the same name in the text, the figure and the code.
- ✓ Two to four `cases` on every `play` and simulator: buttons on the page, still pictures side by side in the printed book. Choose the ones a reader must tell apart (too small, right, too large; before, after). The text must make sense to someone who has only the paper.
- Name the parts of a figure, never their place: "the loss curve", not "the graph on the right". On a phone the parts stand below each other. Letters on points (`A (2,4)`) let the text speak of them.

## Quality
- Results come from a run, a calculation or a simulator (`us events FILE`), never from memory.
- A fact that this machine cannot show gets its source in the sentence.
- Short sentences, everyday words, one new thing at a time. No stories, hype or filler.
