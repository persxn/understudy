# Setting up and running understudy

## What you need

| Need | For | Notes |
|---|---|---|
| Linux, macOS or WSL | everything | plain Windows is not supported |
| Python 3 | every script | standard library only, nothing to install; tested on Python 3.13 only |
| git | the book is its own repository | |
| Claude Code, logged in | planning, writing, tutoring | reading and practising need no AI |
| The tools of your subject | running a book's programs | a C compiler for a C book, Docker for a Docker book, and so on; the machine check tells you what is missing |

Optional: `gdb` (trace tables for C), `rsvg-convert` or Chrome (PNG copies of figures), `pdftotext` or the `pypdf`
module (notes from your own PDF slides).

## First run

```bash
unzip understudy-skills.zip          # or: git clone <your repository address>
cd skills/understudy                 # the folder that holds AGENTS.md
claude
```

Then say what you want in your own words, for example `I want to learn Git.` The agent creates `book/` (your books,
their own git repository) and `private/` (your records, never pushed), asks a few questions, plans a book and shows
you the contents page before anything is written.

## Every day

| You want to | Do |
|---|---|
| read your books in a browser | `python3 scripts/us_reader.py --serve`, then open http://localhost:8765 |
| practise what is due, with no AI | `python3 scripts/us_practice.py --due` |
| revise key terms as flashcards | `python3 scripts/us_practice.py --cards` |
| test your own project against a chapter's finish line | `python3 scripts/us_practice.py check BOOK N.M --in YOUR-FOLDER` |
| see what you know, in fifteen lines | `python3 scripts/us_practice.py --summary` |
| see your record and weak spots | `python3 scripts/us_practice.py --stats` |
| check this machine can run a book's programs | `python3 scripts/us_doctor.py BOOK` |
| see what a book will cost to write and study | `python3 scripts/us_plan.py cost BOOK` |
| find where something is taught | `python3 scripts/us_find.py WORDS --read` |
| see which facts in a book were checked, and how | open the book's `FACTS.md`, or `python3 scripts/us_check.py BOOK --facts` |
| see the routes the curriculum knows | `python3 scripts/us_path.py index`, then `python3 scripts/us_path.py map DOMAIN/TRACK` |
| see the checked plan for one goal of a route: its steps, how the book opens, the deep steps, the order, then the outline of those steps | `python3 scripts/us_path.py goal DOMAIN/TRACK N` (no N: the goals listed) |
| see what the writer of a chapter is handed: the plan's lines for it, then the curriculum's notes for each of its steps in lesson order, the words to say precisely and the words due again, the `WORDS.md` request and at most one habit task (an outside reading, a drawing by hand or a find-it-yourself task) | `python3 scripts/us_plan.py brief BOOK N` |
| see what a job asks for and what you still lack | `python3 scripts/us_path.py role ROLE --have "git:3, python-core:2"` |
| score your readiness for a job from your books and practice | `python3 scripts/us_path.py ready ROLE` |
| see the games, labs and visuals on the shelf, or the ones for a subject or a step | `python3 scripts/us_path.py shelf`, `python3 scripts/us_path.py shelf flexbox` or `python3 scripts/us_path.py shelf html-and-css:8` |
| see what a term means, what it is confused with and how an engineer says it | `python3 scripts/us_path.py say quorum` |
| see which terms you have used rightly in Check yourself questions | `python3 scripts/us_practice.py words` |
| see what you have actually done of each habit (words, outside readings, details found, repairs, drawings, blocks held for you) | `python3 scripts/us_practice.py habits [BOOK]`; also written to `private/habits.md`. With nothing done it prints one line |
| run a section's programs before the section is written | `python3 scripts/us_run.py try BOOK N` with the markers and fences on standard input (or `--file PATH`); any supported language |
| pick up after a break | open `private/RESUME.md`; it holds the sentence to say to the agent, and up to two games or labs for your chapter |

## Overnight and weekly

`python3 scripts/us_autopilot.py BOOK --chapters 3` writes chapters with no conversation open; `--review-only`
reviews what is written and not yet reviewed (put it on a weekly schedule of your own). Try `--dry-run` first: it
prints the exact commands.

- It starts the assistant with its own allow list (the product's scripts, git inside `book/`, edits inside `book/`
  and `private/`, web look-ups, the writer and reviewer agents) and refuses everything else without asking.
- The sandbox must be on. `python3 scripts/us_doctor.py` says whether it is. On Linux it needs `bubblewrap` and
  `socat` installed; macOS needs nothing extra. `--no-sandbox` runs without it, at your own risk.
- A block the writer marked risky is not run: it is listed in `private/held.md`, and the chapter stays
  "written, held" until you run it yourself in a normal session.
- Every step's output is kept in `private/autopilot/`; `private/autopilot.log` has one line per step. When it
  stops, the last line names the reason (a refused permission, the usage limit, an error, a step over its
  time) and what to do next.
- Books whose plan says `state: docker` are skipped unless you add `--allow-docker`.
- It has been tested with a stand-in for the assistant only. The first real overnight run is still to be done.
- It appends a line per step to `private/cost.jsonl`. Once that file holds three written chapters,
  `us_plan.py cost` uses the measured tokens per word instead of its estimate.

## Other agents

`python3 scripts/install.py` makes the same skills and system prompt visible to Codex and Gemini CLI. Their format
was checked against those tools' documentation; the skills have not been run there.

## Checking the install

```bash
python3 scripts/us_check.py --tokens     # must end "check ok"
python3 tests/book/run.py                # each prints "N passed, 0 failed"
python3 tests/tools/run.py
python3 tests/tools/path.py              # the curriculum loader
python3 tests/tools/stage5.py            # plans that draw on the curriculum
python3 scripts/us_path.py check         # the curriculum itself (sizes, step notes, goal blocks, shelf, words):
                                         # must end "check ok: 35 cards, 6 maps, 5 roles, 5 indexes, 30 shelf entries, 110 words"
python3 tests/offline/run.py
python3 tests/draw/run.py
python3 tests/run/run.py                 # about three minutes
python3 tests/run/state.py               # needs Docker running; skip without it
```

All suites together (25 files under `tests/`, among them the `stage2.py`, `stage3.py`, `path.py` and `stage5.py` files):
850 tests at the last full run (28 November), with a Docker daemon running (862 when `PHONE_BOOK` names a folder holding a large real book, for twelve more phone checks). Without one, those tests skip and the
suite's last line says so: `N passed, 0 failed, K skipped`. The full list and what each covers is in `docs/FEATURES.md`.

The routing test with the real assistant is opt-in and in no default suite, because it costs a little:

```bash
python3 tests/evals/route.py              # the 18 messages of tests/evals/routing.md; writes tests/evals/ROUTING-RESULTS.md
python3 tests/evals/route.py 1 7 11       # only these messages
python3 tests/evals/route.py --self-test  # the parser only; no assistant call
```

It needs a logged-in `claude`; when that is missing or cannot reach the service, it says so in one line, exits 0
and writes nothing.

## After you change something

- A script: run the suites above.
- A skill, a rule or a reference page: also re-run the three learner cases in `tests/evals/` and have a fresh reader
  score the chapters (`tests/evals/README.md`); after a change to routing or a skill description, run
  `python3 tests/evals/route.py`.
- To have a person read a chapter, give them `docs/READER-NOTES.md`, a one-page form, with it.

## If something goes wrong

- `- blocked:` in `private/machine.md`: the machine check found something the book needs and cannot reach; the line
  says what to do. The chapter can still be written; what cannot run is shown as expected output and labelled.
- A script prints an error: the agent is told to show it and stop. Read the message; most name the file, the line
  and the fix.
- Docker's service must be running before a Docker book's sessions can run.
