---
name: score
description: Scores an Understudy chapter. A script measures the facts, and four independent readers, one of them a skeptical teacher, mark it against a fixed rubric.
argument-hint: "[book] [chapter]"
disable-model-invocation: true
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/us" *)
---

Score a chapter: $ARGUMENTS

`us` means `sh "${CLAUDE_PLUGIN_ROOT}/us"`. If no book or chapter is named, take the one `us next` or the `books/` folder shows, or ask.

1. Run `us score SLUG CHAPTER`. These facts cost nothing. If a gate fact fails, report it and ask whether to go on: readers cost tokens.
2. Start three agents of this plugin at the same time: two `reader` agents, as `newcomer` and `developer`, and one `teacher`; when the newcomer has finished, start one as `expert`, who also marks the newcomer's closed-book quiz. Give each only: who it is, the book folder, SLUG and CHAPTER. Do not tell them how the chapter was made or what mark you hope for.
3. Run `us score SLUG CHAPTER` again. It now shows the marks, the rating, and whether the chapter is ready.
4. Show the user the whole table, then the faults that at least two readers name, worst first. Say that the readers are AI models. Never round the rating up.

Offer to mend the faults. Do not mend them without being asked.
