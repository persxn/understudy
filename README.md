<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logo-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="docs/brand/logo-light.png">
  <img src="docs/brand/logo-light.png" alt="understudy" width="420">
</picture>

**Your coding agent writes you a real textbook, teaches you from it, and never writes your code.**

Skills and scripts for Claude Code. One subject becomes one book on your own disk: numbered sections,
programs that were actually run, figures, hidden answers. When the subscription runs out, the book and
your progress stay.

It writes about five kinds of subject: a programming language, a tool, a framework, how a system works
(operating systems, networks, databases), and a professional skill with nothing to run (usability testing,
writing a bug report).

<a href="#a-page-from-a-real-chapter">See a page</a> ·
<a href="#start-in-a-minute">Start</a> ·
<a href="#how-the-parts-fit-together">How it fits</a> ·
<a href="#habits-that-grow-over-time">Habits</a> ·
<a href="#a-month-with-no-ai">No AI</a> ·
<a href="#honest-limits">Limits</a>

</div>

---

## Who this is for

A student who wants to become a developer and pays for an AI subscription one month at a time, when
there is money for it.

Most AI help is gone when the chat closes. You asked good questions, got good answers, and a month later
none of it is anywhere you can open. understudy turns the month you paid for into something you keep:

- **A textbook, written for you, in plain files.** One subject is one book. Markdown you can read in any
  editor, a reading page for your browser, and its own git repository you can push to GitHub.
- **Your progress, on your machine.** What you have learnt, what you got wrong in practice and where you
  stopped live in a `private/` folder next to the book. Nothing is kept in a conversation.
- **A month off loses nothing.** You read, you practise with spaced repetition, and a note tells you the
  one sentence to say to the agent when your subscription is back.
- **You still write every line of your projects.** The agent explains, asks, reviews and points at the
  section that covers your problem. It does not type your code.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/what-stays-with-you-dark.png">
  <img src="docs/readme/what-stays-with-you.svg" alt="A month with a subscription: the agent writes the book into book/ and records your levels and practice into private/. A month without: you read, practise and pick up the resume note from those same folders. When the subscription is back, you say one sentence to carry on." width="560">
</picture>
</p>

**How it teaches** ([`AGENTS.md`](AGENTS.md), [`rules/teaching.md`](rules/teaching.md)). The tutor teaches from
your book and sends you to the section (`§12.8`); one idea has one home. Each turn carries one idea or one
question and asks you to produce something: a prediction, a trace, a reason, the mistake in a line. A wrong answer
gets a narrower question or a case your idea gets wrong, not the right answer. A level is proved by doing (1 Use ·
2 Explain · 3 Build · 4 Design · 5 Teach); being told, or finishing a game, proves nothing. The precise word comes
after the idea: once you explain it rightly in loose words, the tutor asks for the term, and never accepts the
term in place of the explanation.

---

## A page from a real chapter

This is from [`examples/learn-c-chapter-12/12-file-handling.md`](examples/learn-c-chapter-12/12-file-handling.md),
"Chapter 12: File handling", written by the system for a C book. Section 12.8, cut down. A section opens
on a need, gives a picture, shows how the thing works, shows the real thing, shows what goes wrong, and
ends in "Check yourself" with the answers hidden. (This chapter is from an earlier version that used
fixed headings; today's headings are named after the content, and the shape follows the subject.)

> **The question.** Your program calls `fprintf(out, "hello, disk\n")`. The call returns. Then, while the
> file is still open, the program opens the same file to read and counts its bytes, using the read loop
> from §12.4. How many bytes are there?
>
> You'd expect twelve. There are none. Where did they go, and when do they arrive?

<p align="center">
<img src="examples/learn-c-chapter-12/fig/12-file-handling/buffer-tray.svg" alt="Flow chart, top to bottom. your program fprintf leads to buffer in the FILE record (fast: copy bytes). The buffer leads to operating system (when full, fflush or fclose). The operating system leads to late.txt. The buffer is highlighted." width="220"><br>
<sub><i>Figure 12.8a, drawn by <code>scripts/us_draw.py</code> from a short text description.</i></sub>
</p>

**The code.** The program writes, then counts what another reader can see after each step. The output
under it was not typed by anyone: a script compiled and ran the program and pasted what it printed.

```c
    fprintf(out, "hello, disk\n");
    printf("after fprintf: %ld bytes in late.txt\n", bytes_in("late.txt"));

    fflush(out);
    printf("after fflush:  %ld bytes in late.txt\n", bytes_in("late.txt"));

    fprintf(out, "second line\n");
    printf("after fprintf: %ld bytes in late.txt\n", bytes_in("late.txt"));

    fclose(out);
    printf("after fclose:  %ld bytes in late.txt\n", bytes_in("late.txt"));
```
```text
after fprintf: 0 bytes in late.txt
after fflush:  12 bytes in late.txt
after fprintf: 12 bytes in late.txt
after fclose:  24 bytes in late.txt
```

**Check yourself** (one of four):

> A program prints `saving...` with `printf`, then crashes. Run in a terminal, you see `saving...`. Run as
> `./prog > log.txt`, `log.txt` is empty. Explain the difference.
>
> <details>
> <summary>Answer</summary>
>
> In the terminal, `stdout` is line buffered and the line (ending with `'\n'`) was passed on before the
> crash. To a file, `stdout` is fully buffered, so the line was still in the buffer when the crash ended
> the process, and it was lost.
>
> </details>

The whole chapter has 16 sections, 45 programs, 12 figures and 75 hidden answers. The full standard a
chapter is held to is [`rules/book-standard.md`](rules/book-standard.md).

---

## Start in a minute

You need [Claude Code](https://docs.anthropic.com/en/docs/claude-code), Python 3 and git. The scripts use
only Python's standard library: nothing to install. A book about C also needs a C compiler, and so on for
other subjects.

```bash
git clone https://github.com/persxn/understudy.git
cd understudy
claude
```

Then say what you want, in your own words, for example `I want to learn Git.` There is nothing to memorise. "Teach me Docker", "quiz me on chapter 3", "I'm stuck on my project" and
"what should I learn next?" each load the right skill by themselves. On the first run the agent creates
`book/` (your book, its own git repository) and `private/` (your records, never pushed).

---

## How a chapter gets made

<table>
<tr>
<td width="44%" align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/from-wish-to-chapter-dark.png">
  <img src="docs/readme/from-wish-to-chapter.svg" alt="Flow chart: &quot;I want to learn Git&quot; leads to plan the book, then you approve (or ask for changes), then one writer writes the whole chapter, then scripts run code, paste output, draw and check, then one review (the risk list, then one read), then you read and practise." width="300">
</picture>
</td>
<td>

1. **Plan.** The agent maps the subject into parts, chapters and numbered sections, in the order a
   textbook teaches them, and shows you the contents page. Nothing is written until you approve it.
2. **Write.** One writer agent writes the whole chapter in one voice, from the book's one-page sheet, a
   short guide for the kind of subject and one sample (and, for a book planned from the curriculum, the notes
   of the chapter's steps). What it is not sure of, it marks with a hidden risk note.
3. **Run, draw, check.** Scripts then run every program and terminal session and paste the real output,
   draw the figures from short descriptions, and check the chapter: a "Check yourself" in every section,
   nothing used before the section that teaches it, every reference pointing at a real section. A book
   with nothing to run (say, usability testing) sets `run: none` and teaches through worked cases.
4. **One review.** A fresh agent settles a script-made list (the writer's risk notes, commands that can
   delete things, output that could not be run here), then reads the chapter once for what a list cannot
   show: an example that disagrees with itself, something used before you have it, too many new words at
   once. Each settled fact keeps a hidden mark saying how it was checked (your book's `FACTS.md` lists
   them), and a script re-checks every chapter against mistakes made before. After that, you are the
   reviewer: what you report is fixed in place.
5. **Read and practise.** In your browser, with the tutor, or with no AI at all.

</td>
</tr>
</table>

The model writes only the teaching. Running code, pasting output, drawing, numbering, the contents page,
key terms and the index are done by scripts, which cost no tokens.

---

## How the parts fit together

| Part | Where | What it holds | Read by |
|---|---|---|---|
| System prompt | [`AGENTS.md`](AGENTS.md) | which skill each kind of message goes to, and eleven rules that always hold | the agent, always |
| Skills | [`.claude/skills/`](.claude/skills/) | nine short lists of steps, each with a `references/` folder | the agent, one skill when a message needs it |
| Rules | [`rules/`](rules/) | how to teach, what a chapter must hold, the engineer standard, levels, security | a skill, at the step that names one |
| Curriculum cards | [`curriculum/cards/`](curriculum/cards/) | 35 subjects as steps in teaching order; for each step the question before it, one experiment with real output, the mechanism, two tasks | scripts only, which hand out the lines a plan or chapter needs |
| Track and role maps | `curriculum/<domain>/`, [`curriculum/roles/`](curriculum/roles/) | 6 routes, each goal a checked block; 5 jobs from dated adverts | scripts only |
| The shelf | [`curriculum/shelf/`](curriculum/shelf/) | 30 outside games, browser labs and interactive visuals, each tied to card steps | `us_resume.py`, `us_path.py shelf` |
| Word lists | [`curriculum/words/`](curriculum/words/) | 110 terms, each tied to the card step that teaches it | `us_plan.py brief`, `us_check.py`, `us_path.py say` |
| Scripts | [`scripts/`](scripts/) | everything mechanical: running code, checking, practice, the resume note | run, never read; no tokens |

One line joins the curriculum to your book. When a book is planned from a route, each chapter in its `PLAN.md`
gets a `from:` line naming the card steps it teaches, for example `from: git 4-5`. From that line the writer's
brief (`us_plan.py brief`) takes the notes of exactly those steps and the words due; `us_check.py` checks the
written chapter against them; `us_resume.py` finds shelf entries for them. A book planned without the
curriculum has no `from:` lines and no card notes, but it still gets words and games: it keeps its own `WORDS.md`,
and a `shelf: ID` line under a chapter's heading in `PLAN.md` names a shelf entry to suggest for that chapter.

### The skills

Claude Code loads the one that fits what you said; only that one costs tokens.

| Skill | Loads when you... |
|---|---|
| `us-start` | begin, come back, set a goal, ask about progress or what is next |
| `us-map` | need a subject planned as a book, or ask for a roadmap |
| `us-write` | ask for a chapter, several chapters, notes from your own lectures, or a cheat sheet |
| `us-draw` | ask for a diagram of something you are studying |
| `us-review` | report a mistake in your book, or a chapter has just been written |
| `us-teach` | want to study, ask a question, be quizzed or revise |
| `us-build` | build your own project, get stuck on it, or want it reviewed |
| `us-design` | practise system design or a mock interview |
| `us-compete` | practise algorithms and contest problems |

Writing and reviewing run in separate agents ([`.claude/agents/`](.claude/agents/)), so a chapter never
fills your main conversation.

A ready-made contents page ships for Git: [`plans/learn-git/PLAN.md`](plans/learn-git/PLAN.md), 6 parts,
17 chapters, 189 sections, with a [practice card](plans/learn-git/PRACTICES.md) of current Git habits and
their sources. When you ask to learn Git, the planner offers this plan first instead of drawing a new one.

### The curriculum

The cards, maps, shelf and word lists follow [`curriculum/FORMAT.md`](curriculum/FORMAT.md). Each card also names
its few deep steps and the wrong beliefs and failures to teach against. For common goals a route has a ready plan:
what the goal cannot do without, how the book opens, which steps go deep, and the order. The planner still plans
your book for your goal, your hours and your own setting, one book at a time: at most 16 chapters that reach your
goal on their own; only a goal too large for that becomes a series. A script checks that no step the goal needs
was dropped. Each chapter is one problem carried through to finished work, and its practice
ends on something the chapter has not used. In the second design's blind tests the curriculum made a better
contest-programming book and a system-design book level with one planned without it. Third design (19 and 20 November): books planned with the curriculum beat books planned without it on the contents page in all six tested subjects (system design, contest programming, web, machine learning, coding interviews, DevOps; two blind judges each, 2 of 2, the last two after one round of fixes). First chapters: ahead in system design (8.71, 8.57 against 8.43, 8.29) and contest programming (8.86, 8.86 against 8.00, 8.43), level in web, slightly behind in the short extracts for machine learning, interviews and DevOps.
28 November: three sections of a real compiler-design chapter rewritten under the new quality rules scored 8.43 against 6.86 for the old ones, and the whole chapter 8.0 against 7.6 (one blind reviewer each, who recomputed every table and ran every program). First chapters rewritten for coding interviews, DevOps and machine learning were each preferred by one blind judge to the versions planned without the curriculum, with the chapters level (8.14, 8.1 and 8.71 each side) and the plans one point ahead. Chapters 8 to 10 of that compiler book, reviewed with the new recompute rule, had about twenty errors found and fixed.

The newest card, `linux-server-administration` (12 steps), and a step on online assessments in
`interview-problem-solving` were written by one helper and verified by a second, who reran the experiments.

---

## Habits that grow over time

[`rules/engineer-standard.md`](rules/engineer-standard.md) has two parts.

**Always on, for every software learner.** Nothing to switch on, and no chapter gets a section for them:
- **the precise word** and **a game beside the chapter** (both below);
- **break it, then fix it**: the experiments the cards set and the deliberate breakage in a tool chapter's
  practice, in a copy you can throw away, with three hints before the answer; counted when you diagnose and
  repair it yourself;
- **a detail found by yourself** (tool, framework and system books, from chapter 2): a default, flag, error,
  limit or log line you look up in the tool's own help, documentation, logs or source, never in the book;
- **the words of your own book**: up to three terms a chapter go into the book's `WORDS.md` and come back later.

**When `private/goal.md` says you want to become an engineer**, two more arrive inside the books: an
**outside reading** about once every three chapters (a classic paper, a large system's own engineering
write-up, or an original outage report, with questions only that source answers), and in system and
system-design books a **design drawn by hand**, judged on a nine-rung ladder
([`drawing-ladder.md`](.claude/skills/us-design/references/drawing-ladder.md)). Projects built alone, a delivery
pipeline with at least two AI tools, and free credits looked up on the provider's own page today are briefed by
`us-build`. The rest of the thirteen long-running requirements (design ladder, mock interviews, open-source
studies, cloud projects under money rules, failure drills and more) are tracked in `private/standard.md`.

**How they arrive.** Never as an extra section. For the chapter about to be written, `us_plan.py brief` names at
most one: a reading when one is due, else a drawing (even chapters) or a find-it-yourself task. It takes the
place of one on-your-own practice task, so the practice keeps its size. The brief also asks for the chapter's
`WORDS.md` lines and lists the words due again. No reading list ships, on purpose: the writer finds one original
source at the time, opens it, and records it in the book's `LIBRARY.md`. A source it cannot open gets no entry;
when nothing fits you yet, it writes a `- none:` line and the reading comes due again later.

**What you do with it.** `python3 scripts/us_practice.py habits` counts what you have actually done: words, outside
readings, details found, repairs, drawings, and blocks waiting in `private/held.md` for you to run. It writes the
same lines to `private/habits.md`. It counts; it grants no level. Use it to see which habit has had nothing yet.
With nothing done it prints one line: `Nothing to count yet: ...`.

### Games and labs beside a chapter

Every shelf entry was opened on its `checked:` date, is free (or says which part is), and says what the step
teaches that it misses. `python3 scripts/us_path.py shelf` lists all 30 (12 games, 7 labs, 11 visuals); a word or
a card step prints matching entries in full:

```text
$ python3 scripts/us_path.py shelf html-and-css:8
### flexbox-froggy
- kind: game
- title: Flexbox Froggy
- link: https://flexboxfroggy.com/
- cost: free
- checked: 2026-11-20
[...]
- misses: normal flow, `gap`, `flex: 1`, `min-width: 0`
- after: A long word stops a flex item shrinking on a phone; which declaration fixes it, and why?
```

You do not need to look. `us_resume.py`, run at every session start, adds at most two such lines (never a paid
entry) under "Today, with no AI" in `private/RESUME.md`, for the chapter you are on. From a small test book on Git
whose chapter 2 has `from: git 4-5`:

```markdown
## Today, with no AI
- Read chapter 2, Branches.
[...]
- To play alongside chapter 2: Learn Git Branching (main levels) (free, 2 hours): https://learngitbranching.js.org/
```

When you start or come back, the assistant passes that line on in its first reply, as an offer and never a task.
Nothing else changes: not the plan, the chapter, the lesson or the checks. In a book planned without the
curriculum, a `shelf: ID` line under the chapter's heading in `PLAN.md` does the same.

### Words to say precisely

Each of the 110 terms has its plain meaning, the card step that teaches it, the term it is often confused with,
and a sentence as an engineer would say it. The tutor prints one when it asks you for the word:

```text
$ python3 scripts/us_path.py say quorum
- **quorum** | at: distributed-systems-core 6 | means: the replicas that must answer for an operation to count, chosen so any two quorums share a node (a majority, or `w + r > n`) | not: linearizability (`w + r > n` gives overlap, not that guarantee) | said: "With 5 nodes a majority quorum is 3, so we survive two crashes, not three."
```

The writer of a chapter gets the words its steps teach ("Words to say precisely") and the words due again (four
at most), to use where they fit. In the brief for chapter 3 of the Git test book above:

```text
Words due again:
- **detached HEAD** | at: git 4 | means: HEAD pointing at a commit directly instead of at a branch; [...]
- **fast-forward** | at: git 5 | means: a merge that only moves the branch pointer ahead, [...]
Use each where it fits; never force one. One Check yourself question carries term="..." and asks the reader to use the term on a new case or tell it from its neighbour, not to define it.
```

`us_check.py` notes, never fails, a chapter that leaves due words out. `python3 scripts/us_practice.py words`
prints, per term, how often a `term=` question was asked and answered right. Any book, planned from the
curriculum or not, keeps its own terms in `WORDS.md` in the same format; they come due the same way, and
`us_path.py say` finds them too.

---

## What it costs

The current version was tested on three unlike subjects. In each, one Opus agent went from the learner's first
"hi" to a planned book, a written first chapter and its review, in a clean copy:

| First chapter of a book on | Kind | Words | Programs run | Time | Tokens |
|---|---|---|---|---|---|
| Python, for a spreadsheet user | language | about 7,800 | 33 of 33 | 11.8 min | 153,280 |
| Operating systems, before an exam | system | about 13,400 | 26 of 26 | 13.1 min | 188,742 |
| Usability testing, for a design intern | skill (nothing to run) | about 11,200 | none | 8.1 min | 139,542 |

That is 12 to 20 tokens per word of finished chapter, planning and review included. The three chapters, as they
came out, are in [`examples/final-validation/`](examples/final-validation/).

Is it good? An independent reader agent, given only the chapter, the contents page and a card describing the
learner, scores eight lines from 1 to 10 ([`tests/evals/RUBRIC.md`](tests/evals/RUBRIC.md)). The three chapters
scored **8.4, 8.1 and 8.9**: 9 on depth and on exercises in all three, 9 or 10 on practical relevance, 8 or 9 on
clarity and order, and 6 to 8 on accuracy. What costs points is small and real: one statement about a case nobody
ran (false, in the operating systems chapter, and since fixed by the product's own review), examples whose details
do not quite agree with each other, and more words than a busy learner needs. The older, costlier version is kept
for comparison in [`examples/learn-git/`](examples/learn-git/) (about 290,000 tokens a chapter, rated 4.17 of 5).

**Not measured yet:** how much of a Pro plan's usage one chapter takes. Write one chapter, look at your usage
meter, and set your pace from that.

---

## A month with no AI

Everything below runs on your machine with no subscription and no internet.

**Read.** `python3 scripts/us_reader.py --serve`, then open http://localhost:8765. The reading page is a
single offline file in your book: an expandable tree of the whole book (like `tree` on Linux), a graph of
which chapters lean on which, and a reading view for chapters. It is built for a phone as much as a desk:
nothing scrolls sideways, code and tables scroll inside their own boxes, and a test fails if the page is ever
wider than a 360-pixel screen. The dark theme is near black with every text colour checked for contrast.
"Print this chapter" and "Print the whole book" give a PDF laid out as a book: a title page, a contents page,
each chapter on a new page, a running header and page numbers, serif text in one centred block, long code
lines wrapped and marked rather than cut, and every answer printed open with lines to write on.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/reading-page-dark.png">
  <img src="docs/readme/reading-page.png" alt="The reading page showing section 12.8 of a C book: the chapter's sections on the left, the section's question and picture in the middle with a figure, and the section's parts listed on the right." width="820">
</picture>
</p>

**Practise.** `python3 scripts/us_practice.py` asks the "Check yourself" questions and practice exercises
from the chapters you have, one at a time. You answer on paper or in your head, see the hidden answer, and
say honestly whether you got it. Right answers come back later and later (1, 3, 7, 14, 30, 60 days); missed
ones come back tomorrow. What is asked first is chosen for you: what you missed, what you were sure of and got
wrong, what later sections lean on, spread across all your books. The author's own 11-chapter C book gives
537 questions this way.

```text
[1/2] Learn C · §12.1 Why files: data that outlives the program · new

1. You run a program that sets `int best = 0;`, reads ten scores and keeps the
   highest in `best`. You run it again tomorrow. What is `best` when the second
   run starts, and why?

Answer:
It's 0 again. The second run is a new process with fresh memory, [...]

Did you get it? (y)es (p)artly (n)o (q)uit
```

**Pick up where you left off.** `python3 scripts/us_resume.py` writes `private/RESUME.md` from your files
alone. A real one, after one practice round:

```markdown
## Today, with no AI
- Read chapter 12, File handling.
- Practice: 0 questions due today, 73 new waiting.

## Weak spots
- §12.1 Why files: data that outlives the program (missed 1)

## When your subscription is back, start with this sentence:

> I'm back after a break. I was at my book Learn C, chapter 12, §12.1 Why files: data that
> outlives the program. Read private/RESUME.md and private/practice.json, update my levels
> from my offline practice, then go over §12.1, and pick up from there.
```

---

## Commands you might type

| Command | What it does |
|---|---|
| `python3 scripts/us_practice.py [BOOK] --due` | practise what is due today |
| `python3 scripts/us_practice.py --cards` | flashcards of your books' key terms |
| `python3 scripts/us_practice.py check BOOK 2.7 --in YOUR-FOLDER` | test your own project against the chapter's finish line, with no AI |
| `python3 scripts/us_practice.py --summary` | what you know in fifteen lines: wrong beliefs that return, weak foundations, what you can explain but not yet apply |
| `python3 scripts/us_practice.py --stats` | your practice record and weak spots |
| `python3 scripts/us_doctor.py [BOOK]` | check that this machine can do what the book teaches, before any usage is spent |
| `python3 scripts/us_plan.py cost BOOK` | hours of study and cost of writing, chapter by chapter; tokens per word are an estimate until `private/cost.jsonl` (written by the autopilot) holds three written chapters, then measured |
| `python3 scripts/us_practice.py habits [BOOK]` | what you have actually done of each habit, one line each (also `private/habits.md`) |
| `python3 scripts/us_plan.py needs BOOK 4.6 5.6` | the few sections to write when you need something now |
| `python3 scripts/us_find.py WORDS --read` | find and print the section that teaches something |
| `python3 scripts/us_plan.py status BOOK` | what is written and reviewed, chapter by chapter |
| `python3 scripts/us_autopilot.py BOOK --chapters 3` | write chapters one after another with no conversation open: it carries its own allow list, needs the sandbox on, holds any block marked risky in `private/held.md` for you, and its last log line says why it stopped and what to do |
| `python3 scripts/us_autopilot.py BOOK --review-only` | review every chapter that is written and not yet reviewed (schedule it weekly) |
| `python3 scripts/us_path.py index [DOMAIN]` | the curriculum's five domains; with one, its routes (contest programming, coding interviews, system design, full-stack web, DevOps, AI engineering) |
| `python3 scripts/us_path.py goal system-design/foundations 1` | one goal of a route as a checked plan: its steps, how the book opens, the deep steps, the order, then the outline of those steps |
| `python3 scripts/us_plan.py brief BOOK 3` | what the writer of chapter 3 is handed: its plan lines, then the curriculum's notes for each of its steps in lesson order, the words to say precisely and due again, and the one habit task due, if any |
| `python3 scripts/us_path.py ready backend-engineer` | how ready your books and practice records say you are for a job, line by line, and what to start next |
| `python3 scripts/us_path.py shelf [WORD or CARD:STEP]` | the games, labs and visuals on the shelf; with a word or step, the matching entries in full |
| `python3 scripts/us_path.py say TERM` | one term's meaning, what it is confused with, and how an engineer says it |
| `python3 scripts/us_practice.py words` | which terms you have used rightly in "Check yourself" questions |

---

## Honest limits

- **Quality:** three first chapters (a language, a system, a professional skill) scored 8.1 to 8.9 out of 10
  from independent reader agents. Accuracy is the weakest line: expect a small slip or two in a chapter, and
  report it, because what you report is fixed in place. No person has rated a chapter yet; you are the first.
- **Mostly first chapters were measured.** Chapters deep inside a book, which lean on earlier ones, were
  checked on one real book only (compiler design).
- **Tools that keep things outside a folder (Docker):** the runner tracks and removes only what a book's runs
  make in Docker, and refuses commands that would wipe your own containers; proven on small home-made images. A
  Docker chapter with real downloads has **not** been written (the build machine cannot reach Docker Hub); a
  ready-made plan is in [`plans/learn-docker/`](plans/learn-docker/). Databases, Kubernetes and cloud tools have
  no such support yet.
- **When your machine cannot run something:** the machine check stops before a chapter is written and
  says why in plain words. What still cannot run is marked "not run" and counted, never invented.
- **Autopilot:** the script is tested with a stand-in for the agent. The unattended run has never been made
  with the real assistant.
- **Other systems:** the scripts need Linux, macOS or WSL. The books try to flag commands that differ on macOS
  and Windows, but every chapter so far was written and run on Linux.
- **Other agents:** `python3 scripts/install.py` makes the skills visible to Codex and Gemini CLI. Their
  format was checked against those tools' documentation; they have not been run there.
- **The habits are tested by scripts, not by learners.** They were tested by scripts, by three scripted
  sessions and by one chapter each, not by a learner over weeks. The long-running requirements for a future
  engineer have never been tried with a real learner.
- **Outside readings need the web.** No reading list ships, on purpose: a reading is found and opened at
  writing time. Without web access then, no entry is written.
- **The shelf holds games, labs and visuals only.** Papers, case studies and outage reports are found per book,
  as above. GitHub Skills and a Docker playground could not be opened in a usable form and are not on it. A game
  never replaces a lesson and saves no writing.
- **The curriculum's word lists hold only terms a card step teaches**, so some are missing (north-south
  traffic, coupling, write amplification, defense in depth and others); a book that teaches one can keep it in
  its own `WORDS.md`.
- **Flashcards run in the terminal**, not on the reading page.
- **Two measurements need the owner's own run:** the remaining routing test with the real assistant
  (`tests/evals/route.py`), and the cost calibration from three chapters written in `private/cost.jsonl`.

Still to be done by a person: read a whole chapter and say where it lost you (the form is
[`docs/READER-NOTES.md`](docs/READER-NOTES.md)); write a Docker or Spring Boot chapter on a machine where
downloads work; run a few chapters through the autopilot; read the usage meter after one chapter on a Pro plan.

## Helping

- **Read a chapter and say where it lost you or what is wrong.** That is the review this system depends
  on. Open an issue with the section number; [`docs/READER-NOTES.md`](docs/READER-NOTES.md) is a one-page form
  to read with.
- Run the tests before and after a change to a script (850 tests in 26 suites at the last full run, 862 when `PHONE_BOOK` names a folder holding a large real book for the phone checks; a suite's
  last line says `, K skipped` when it skipped some; how to run them is in [`docs/SETUP.md`](docs/SETUP.md));
  after a change to the curriculum, `python3 scripts/us_path.py check`. After a change to a skill or a rule,
  re-run the learner cases in [`tests/evals/`](tests/evals/) and have a fresh reader score them.
  `python3 tests/evals/route.py` (opt-in, costs a little) sends the 18 routing messages through the real assistant
  and reports which skill loaded; it exits quietly when the assistant cannot be reached. [`examples/final-validation/`](examples/final-validation/README.md) records what was measured and what was found;
  [`tests/evals/README.md`](tests/evals/README.md) says how to re-test.
- Keep the agent's load small: a script beats an instruction, because a script costs no tokens.
- Before building on it, read [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) (how the parts fit and what each
  costs), [`docs/FEATURES.md`](docs/FEATURES.md) (every capability, where it lives and how it was checked),
  [`docs/SETUP.md`](docs/SETUP.md) and [`docs/OUTSTANDING.md`](docs/OUTSTANDING.md) (what is not built yet).

## Standing on

- **[persxn/learn-c-the-jojo-way](https://github.com/persxn/learn-c-the-jojo-way)**, the author's own C
  book (11 chapters, 284,695 words, 90 figures). It is the model every book here is measured against.
- **[persxn/jojocode-ui-skill](https://github.com/persxn/jojocode-ui-skill)**, the design language of the
  reading page.
- [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) for the rule of the smallest change that
  solves it; [emilkowalski/skills](https://github.com/emilkowalski/skills), [jakubkrehel/make-interfaces-feel-better](https://github.com/jakubkrehel/make-interfaces-feel-better),
  [addyosmani/web-quality-skills](https://github.com/addyosmani/web-quality-skills) and [vercel-labs/web-interface-guidelines](https://github.com/vercel-labs/web-interface-guidelines) for the interface work.
- The teaching, diagram and graph projects studied, and exactly what was and was not taken from each, are
  listed in [`docs/INTEGRATIONS.md`](docs/INTEGRATIONS.md).

---

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/brand/mark-dark.png">
  <img src="docs/brand/mark-light.png" alt="" width="48">
</picture>

For anyone learning to program on a budget · licence: to be chosen by the owner

</div>