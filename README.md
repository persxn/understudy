<div align="center">

<img src=".github/readme/icons/app-icon.svg" alt="Understudy logo: an open book on a stage, lit from above, with a play button on its right page" width="120">

# Understudy

**A Claude plugin that writes computer science books you can play with.**
You guess before you see, drag the graph, stop the film, and end by doing the real thing.
Claude writes; scripts run every program and refuse a section that would lose you!

<p>
<img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude%20Code-plugin-D97757?logo=claude&logoColor=white">
<img alt="Python 3.10 or newer" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white">
<img alt="React 19" src="https://img.shields.io/badge/React-19-111111?logo=react&logoColor=61DAFB">
<img alt="KaTeX" src="https://img.shields.io/badge/KaTeX-maths-329894?logo=katex&logoColor=white">
<img alt="FSRS 6" src="https://img.shields.io/badge/FSRS--6-spaced%20repetition-7C3AED">
<img alt="Playwright" src="https://img.shields.io/badge/PDF%20and%20tests-Playwright-2EAD33?logo=playwright&logoColor=white">
<img alt="922 tests" src="https://img.shields.io/badge/tests-922-111111">
<img alt="MIT license" src="https://img.shields.io/badge/license-MIT-F59E0B">
</p>

<a href="#-see-it-in-action">See it</a> ·
<a href="#-why-it-exists">Why</a> ·
<a href="#-how-a-topic-is-taught">Teaching</a> ·
<a href="#-architecture">Architecture</a> ·
<a href="#-run-it-yourself">Run it</a> ·
<a href="#-what-we-measured">Results</a> ·
<a href="#-repository-map">Code map</a>

<br><br>

<img src=".github/readme/demo/lesson.gif" alt="A reader compares two Python files that differ by four spaces, guesses that the second one shows nothing, is told 'Not this time', and reads why the wrong idea looked right and what the rule is." width="900">

<sub>Real recording of a Python book made with Understudy. The answer, the explanation and the rule stay covered until the reader chooses. This lesson was revised after a reader said that indentation needed more room.</sub>

</div>

---

## <img src=".github/readme/icons/why.svg" width="26" align="top"> Why it exists

Ask a chatbot for a study book and you get pages that sound right. Three things usually go wrong:

| What goes wrong | What Understudy does |
|---|---|
| **You nod along.** Everything is explained, nothing is asked. | You commit to a guess before the output opens. Help fades from a worked example to a half-finished one to none. |
| **The book invents.** Program output and commands were typed from memory. | Every program is run, and its real output is pasted in. What could not run here says so and names its source. |
| **The hard part gets one line.** An expert no longer notices what stops a beginner. | Confusing topics are looked for on purpose, get room of their own, and need questions that a wrong idea gets wrong. |

A book is one HTML file. It works from disk, offline, without an account, and prints as a clean PDF.

---

## <img src=".github/readme/icons/play.svg" width="26" align="top"> See it in action

Every recording and picture shows a real page of a book that Understudy made.

<table>
<tr>
<td width="55%"><img src=".github/readme/demo/film.gif" alt="A film of two computers sharing one cable: their signals travel towards each other, meet, and both stations stop."></td>
<td>

### Films you can stop

Networks, processor scheduling, sorting and lossy lines are **simulated**, not drawn by the writer. Play, step, or change when station B starts to send, and the film follows.

In print, the cases worth comparing stand side by side as still pictures.

</td>
</tr>
<tr>
<td><img src=".github/readme/demo/slider.gif" alt="A slider changes the frame size from 64 to 1518 bytes; the dot climbs the curve from 0.44 to 0.95 and the goal turns green."></td>
<td>

### Graphs with a goal

Drag a value and the curve answers. Each graph sets a goal that you reach only by understanding it: *"Keep 2000 m and bring the efficiency above 0.9."*

</td>
</tr>
<tr>
<td><img src=".github/readme/demo/palette.gif" alt="Ctrl+K opens a search window; typing 'alias' lists the idea and the places where it is used, and Enter jumps to its definition."></td>
<td>

### Everything one key away

**Ctrl+K** finds ideas, sections and actions. **Revise today** brings a card back just before you would forget it. **My map** shows what you know across all your books, idea by idea.

</td>
</tr>
</table>

| Your shelf | A cheat sheet for each chapter |
|---|---|
| <img src=".github/readme/screenshots/shelf.png" alt="The start page: a button to read the first section and a shelf of coloured books"> | <img src=".github/readme/screenshots/cheatsheet.png" alt="A cheat sheet with the lines to keep on black, definitions, a flow chart and a formula"> |

<table>
<tr>
<td width="33%" align="center"><img src=".github/readme/screenshots/phone-lesson.png" alt="A guess with three buttons on a phone; the answer below is covered" width="240"><br><sub>Guess first</sub></td>
<td width="33%" align="center"><img src=".github/readme/screenshots/phone-play.png" alt="A live graph with sliders on a phone" width="240"><br><sub>Play on a phone</sub></td>
<td width="33%" align="center"><img src=".github/readme/screenshots/phone-deep.png" alt="Measured times of ArrayList and LinkedList on a phone" width="240"><br><sub>"Looking deeper": famous claims, measured</sub></td>
</tr>
</table>

<img src=".github/readme/screenshots/paper.png" alt="Four pages of the same chapter as a PDF: films as pairs of still pictures, definitions, a worked example">

---

## <img src=".github/readme/icons/guess.svg" width="26" align="top"> How a topic is taught

1. **A problem** with real numbers, before any theory.
2. **A guess.** The common wrong idea is one of the options.
3. **A word to whoever guessed wrong:** why it looks right, and why it is not.
4. **The official definition**, fit for an exam, then the same in plain words.
5. **A worked example.** Each step says why, and the result is checked by another route.
6. **Your turn:** first with the last steps missing, then changed, then alone, then mixed with older topics.
7. **Something real:** your own data, network, machine or program.
8. **Looking deeper** (short books): the questions an expert would ask, answered with measurements and sources.

What Understudy also asks of every new book:

- **The tasks of the job.** Research lists what people are paid to do with the subject. Each task it finds gets a chapter, or you see it on the list of what is left out *before* you approve the plan. The list itself has gaps: see [what we measured](docs/results.md).
- **The hard spots.** Topics that confuse beginners get their own part. Lack of space is not a reason to drop one.
- **Why things exist:** what people did before, what it replaced, where it is the wrong choice.

---

## <img src=".github/readme/icons/parts.svg" width="26" align="top"> Architecture

<img src=".github/readme/screenshots/architecture.png" alt="Your wish goes to research, then to the plan that you approve, then to the writer. Every save goes through the gate, which runs the programs in a locked runner and sends back what is wrong. A reviewer and a prover read the result, and the page builder makes the page and the PDF." width="900">

<sub>Drawn by Understudy's own diagram engine from 28 lines of text.</sub>

| Who | Does | Costs tokens? |
|---|---|---|
| **Agents** (`agents/`) | plan, write, review, prove. Each gets a fresh, short briefing and three tools: read, write, edit | yes |
| **The gate** (`engines/gate.py`) | refuses words used before they are explained, steps without a reason, output that differs from the real run, sections that are too long | no |
| **The runner** (`engines/runner.py`, `cage.py`) | runs Python, Bash, C, C++, Java and JavaScript, locked into an empty folder; network commands run in a container | no |
| **The engines** (`engines/`) | 12 kinds of diagram, plots, live graphs, films, stepped derivations, page and PDF | no |

Design points that matter:

- **A script decides what comes next**, not a model's memory. Stop at any time; `us next` goes on where the files stand.
- **A claim is not proof.** A second reader sees *only the exercises* and says which tasks a reader really practises.
- **One author for a short chapter.** Written by many agents in turn, the same chapter only tied with the old version.
- **Mended stays mended.** The words that fixed a flaw are protected, so a later cut cannot remove them.

---

## <img src=".github/readme/icons/run.svg" width="26" align="top"> Run it yourself

You need [Claude Code](https://code.claude.com/docs/en/setup) and Python 3.10 or newer. In Claude Code:

```
/plugin marketplace add persxn/understudy
/plugin install understudy@understudy
```

Then ask for a book:

> Make me a short chapter on CSMA/CD, about 12 pages. I know what a network and a bit are. I want to explain it to a friend and pass the exam.

The first time, Claude says what it has to download (a few small Python libraries, and a browser for PDFs if you have none) and runs `us setup`. Your books land in `books/` in the folder you work in. Open `index.html`.

| You say | What happens |
|---|---|
| "Make me a book on databases, I want to work with them" | Research, then a list of chapters. Claude waits for your yes, then writes, checks and builds |
| `/understudy:fix the part about masks lost me` | The passage is mended, and the cause is written down for later chapters |
| `/understudy:score networks 02-ip-subnetting` | Measured facts, and marks from independent readers |
| `/understudy:revise` | What is about to fade, from the progress you saved |
| `/understudy:capstone python` | A project for *you*, buildable with only what you have studied (new, little tried) |
| `/understudy:publish` | Your books on GitHub Pages, after you have seen what becomes public and said yes |

Useful on the command line: `./us doctor` says what works on your machine, `./us make SLUG CHAPTER --budget 5` writes a planned chapter with a limit in dollars, `./us build SLUG --pdf` makes the PDFs, `./us net-setup` prepares the network lab (needs Docker).

**Programs of a book run locked in** (Landlock, Linux 5.13 or later, or bwrap): they write only in their own folder, do not see your home folder, and get no network except a port from 8080 to 8089 that they name. They could still change the rights or date of a file whose name they know. Where no lock works, such as on macOS, programs are not run unless you allow it.

---

## <img src=".github/readme/icons/proof.svg" width="26" align="top"> What we measured

Blind AI readers compared versions of the same text, in both orders. This compares versions; it does **not** show that people learn.

| | Before | Now |
|---|---|---|
| CSMA/CD chapter, overall (version 1.4 against 2) | 6.8 | **8.0**, preferred by 4 of 4 |
| Indentation lesson, "could you find a wrong line yourself?" | 5.0 | **7.8** |
| Tasks claimed but not practised that the check let through | – | **0 of 56** |
| Cost of that CSMA/CD chapter, with research | $8.54 | **$4.30** |

Tables, conditions and costs are in [docs/results.md](docs/results.md).

---

## <img src=".github/readme/icons/limits.svg" width="26" align="top"> What it does not promise

- **No proof yet that people learn better.** Nobody has been tested. If you try a chapter, open an issue and say where you stopped.
- **A script sees whether a term was explained, not whether the explanation is good.** The reviewer reads for that, and can miss things.
- **Books can be wrong.** Numbers and programs are checked; facts depend on the research and its sources.
- **No job, promotion or passed exam.** A book tells you which tasks you practised, and which only on paper.
- **Tried on Linux** with Chromium, and in part with WebKit. Codex and Windows are untested.

---

## <img src=".github/readme/icons/map.svg" width="26" align="top"> Repository map

```
understudy/
├── skills/            what to do, stage by stage; standard.md holds for every subject
│   └── understudy/    research, syllabus, structure, writing, practice, review, hardspots.md
├── agents/            planner, author, writer, finisher, reviewer, prover, mentor, judges
├── hooks/             checks each file when an agent saves it
├── engines/           the gate, runner, diagrams, plots, films, page and PDF builder
├── app/               React sources of the search, revision and map; built into site/
├── site/              the look and the page script; DESIGN.md explains both
├── tests/             922 tests, many in a real browser
├── docs/              results.md, and contract.md: the data that page, app and scripts share
└── us                 the command line; ./us help lists it all
```

Run the tests:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt pytest pytest-xdist
.venv/bin/python -m playwright install chromium
.venv/bin/python -m pytest -q -n 8 tests
```

[CONTRIBUTING.md](CONTRIBUTING.md) says how a rule gets in: show a chapter that failed without it.

---

## <img src=".github/readme/icons/credits.svg" width="26" align="top"> Credits and licence

Built on [KaTeX](https://katex.org), [React](https://react.dev), [Base UI](https://base-ui.com), [cmdk](https://github.com/pacocoursey/cmdk), [sonner](https://github.com/emilkowalski/sonner), [number-flow](https://github.com/barvian/number-flow) and [ts-fsrs](https://github.com/open-spaced-repetition/ts-fsrs), with the fonts Archivo, Source Serif 4 and JetBrains Mono. [CREDITS.md](CREDITS.md) names every project whose ideas helped.

[MIT](LICENSE) © persxn
