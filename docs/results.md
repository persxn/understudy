# What we measured, and what we did not

All marks below come from AI readers. They did not know which version was which, and each pair was read in both orders. They are useful for comparing two versions. They do not show that people learn.

## The same chapter by version 1.4 and version 2

CSMA/CD, written from the same request. Four readers: a newcomer, a lone learner, a teacher, a network engineer.

| | 1.4 | 2.0 |
|---|---|---|
| Clarity | 7.0 | 8.0 |
| Pacing | 6.0 | 7.0 |
| Depth | 7.2 | 8.5 |
| Practice | 6.5 | 8.5 |
| Memory | 5.8 | 8.2 |
| Overall | 6.8 | 8.0 |
| Preferred by | 0 of 4 | 4 of 4 |

The same old text got 7.2 in another round, so differences under half a mark mean little. The first attempt of version 2, written by many agents in turn, only tied (7.2 to 7.2). One author in one sitting made the difference.

## A topic that confuses beginners

Indentation in Python, taught in passing (old) and in the form of `skills/understudy/hardspots.md` (new). Four readings.

| | Old | New |
|---|---|---|
| Pacing | 6.2 | 6.8 |
| Mastery: could you find a line at the wrong depth? | 5.0 | 7.8 |
| Overall | 6.0 | 7.8 |

The old questions reliably caught none of three false beliefs, the new ones all three. This lesson was written and revised with a person's feedback, not by the plugin alone.

## Does an exercise practise what the plan claims?

A second reader sees only the exercises. In two trials on two chapters it accepted 43 of 48 tasks that are really practised (it called the others "partly") and 0 of 56 that are not, some of them with the right words planted in an exercise. About 6 cents a chapter.

## Does a plan cover the job?

Three books were only planned, by version 2.0.0, and scored blind against lists of 25 job tasks that the planner had not seen. The rule was fixed before: at least 80 % on average, and the networking plan at least 25 points better than the old one. **It failed on both.**

| Plan | Tasks with practice |
|---|---|
| Networking, version 1 | 67 % |
| Networking, 2.0.0 | 89 % |
| Databases, 2.0.0 | 85 % |
| Compilers, 2.0.0 | 37 % |
| The three new ones together | 70 % |

Each of the three plans practised every task on its *own* list. The list is written by the same hand as the plan, so it leaves out what the book does not teach: for compilers reviewing code, looking into failed test runs, sorting bug reports. Until version 2.0.1 Understudy called its own list "the tasks of the job", which was misleading.

## Cost, at list prices

| Chapter | Pages | Dollars |
|---|---|---|
| CSMA/CD (Opus, one author) | 17 | 3.71, and 0.59 for research and plan |
| Java Collections (Opus, one author) | 30 | 4.27, and 1.10 for research and plan |
| Python, chapters 1 to 5 (version 1.x) | 106 to 159 each | 8.59 to 12.73 each |

Later repairs by hand and the readers' own cost are not in these numbers. A long chapter has not been measured with version 2.

## Not shown yet

- Whether people learn from the books. Nobody has been tested.
- Whether the revision plan works over weeks. It follows FSRS-6 and is tested by script only.
- A project invented for one reader (`capstone`) has not been made with a model yet.
- A whole book written under the rules for job tasks and hard spots. Only plans exist.
- Browsers other than Chromium and WebKit, screen readers, Codex, Windows without WSL2.
