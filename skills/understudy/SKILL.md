---
name: understudy
description: Writes complete study books and chapters on any computer science or engineering subject, from the basics to mastery, with worked examples, stepped derivations, diagrams, labs, practice and answers, then publishes them as a web page and PDF. Use whenever the user wants to learn a subject, or asks for a book, chapter, study material, notes, a course, a tutorial series, a cheat sheet, flashcards or GATE preparation; also to continue, correct or rebuild an Understudy book.
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/us" *)
---

# Understudy

Walk the reader through the basics, and make them a top player in the field.

`us` means `sh "${CLAUDE_PLUGIN_ROOT}/us"`. If it says it is not set up, tell the user what it will download and run `us setup`. Stage files are in `${CLAUDE_SKILL_DIR}/stages/`. `${CLAUDE_SKILL_DIR}/standard.md` holds what every chapter of every subject has in common; `us audit` shows where a chapter falls short of it. If those names were not filled in, `us` is two folders above this file.

## How to work

1. New book: `us new SLUG "Title"`, in the folder that holds `books/`. Old book: start at 2.
2. Run `us next SLUG`. It prints one step: the stage, the files to read, the file to write.
3. For a chapter: run `us make SLUG CHAPTER` in the background and wait for it. It starts Claude once for each step, checks the result and prints minutes and dollars. Tell the user the budget first (`--budget`, 15 dollars a chapter unless they say otherwise); `--dry` shows the steps that are left and costs nothing. Do not read the chapter while it runs. `STOPPED` gives the reason in plain words: mend what it names, or ask the user, then run the same command; it goes on where the files stand. If `claude` is not installed or not signed in, go on by hand, as follows.
4. Read that stage's file and the files it names, and nothing else. Where it names an agent, start that agent instead and read nothing yourself: each piece is written in a fresh, short context, which costs far less than one long conversation. Run `us next SLUG` again.
5. Repeat until it prints `DONE`. Stop only at `APPROVAL`, or when the user's answer is needed.

The order comes from the script, not from memory. Never write a later file early, never mark something passed by hand, and never edit `.passed.json`.

| Stage | Runs | Result |
|---|---|---|
| RESEARCH | once | what the field expects, and the real work |
| SYLLABUS | once | chapters, what each needs, one project through the book |
| STRUCTURE | per chapter | the tree of leaves and the full list of terms |
| COMPOSE | per section | one section that passes its gate |
| PRACTICE | per chapter | exercises on every kind of problem, and a lab |
| REVIEW | per chapter | a fresh reader's list of flaws, all fixed |
| CHEATSHEET | per chapter | one sheet that stands alone, and flashcards |
| PROOF | per chapter | a reader who sees only the exercises says which tasks of the job they really practise |

`us help format` shows how a section is written. `us help diagram`, `plot` and `widgets` show the engines. Never draw SVG or type program output by hand.

## Who it is for

Someone with no background, who should finish able to do the work. Experts keep reading because each section also goes inside the idea. Every section says why its idea exists, and teaches the forms and habits of professionals that textbooks leave out; `${CLAUDE_SKILL_DIR}/teachers.md` lists skills to learn them from.

## Other requests

- A mistake, or a place that lost the reader: read `stages/repair.md`.
- "How good is it?": read `${CLAUDE_PLUGIN_ROOT}/skills/score/SKILL.md`.
- "Put it online": read `${CLAUDE_PLUGIN_ROOT}/skills/publish/SKILL.md`.
- One chapter or topic only: do RESEARCH and SYLLABUS for that topic, then list only the chapters wanted under `write:` in `book.yaml`.
