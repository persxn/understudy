---
name: revise
description: Tells the reader of an Understudy book what they know firmly, what is fading and what to read again, from the progress their pages saved. Use when they ask "what should I revise?", "what have I forgotten?", "what do I know?" or "where was I?", say that they finished a chapter or came back after a break, or give a file named understudy-progress.json. Not for writing or mending a book.
argument-hint: "[understudy-progress.json]"
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/us" *)
---

# What to revise

`us` means `sh "${CLAUDE_PLUGIN_ROOT}/us"`. Work in the folder that holds `books/`.

1. **Get the progress.** If they gave a file, run `us reader import FILE`. If not, run `us reader show`; when its progress is more than a few days old, or there is none, ask them to choose "Save progress" on the page and give you the file. Look for it in the folder they name, never through their whole disk.
2. **Say it in plain words**, short, in this order:
   - what is solid, in terms of what they can do, not as a list of terms
   - what is fading, weakest first
   - one to three sections to read again, by title, and why those
   - then ten minutes of "Today's revision" on the page, which picks the cards itself
3. **Stay honest.** The percentages are estimates. "Only read" means nobody knows yet. If there is no file, say that you cannot tell; do not guess from the chapters written. Do not praise a number, and do not scold a gap.
4. **Answer from here if they want to try something now.** Ask one question on the weakest idea, wait, then mend what was wrong. This leaves no trace in their progress: tell them to answer the card on the page as well.
5. **A level is reached:** offer a project in one sentence. On a yes, follow `${CLAUDE_PLUGIN_ROOT}/skills/capstone/SKILL.md`.
6. **Keep what they tell you** about what they do, like or want to learn next: `us reader wish "THEIR WORDS"`. A wish for a new chapter or book goes to the `understudy` skill.

"I finished chapter 5" without a file: be glad with them in half a sentence, ask for the file, and offer the project if that chapter ends a level.

`reader/` is private. Never copy it into a book, a commit or a web search.
