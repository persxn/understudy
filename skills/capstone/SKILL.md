---
name: capstone
description: Gives the reader of an Understudy book a project of their own, built from their life and from what they have studied so far. Use when they ask "give me a project", "what can I build now?", "I want to practise on something real", want a capstone, or have just finished a level or the last chapter of a book, or when 'us next' offers one. Not for writing chapters, exercises or labs, and not for coding projects that have nothing to do with a book here.
argument-hint: "[book]"
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/us" *)
---

# A project of their own

`us` means `sh "${CLAUDE_PLUGIN_ROOT}/us"`. If no book is named, take the one they are reading; ask only if there are several.

1. Run `us reader show`. With no progress, ask whether they have a file from "Save progress" on the page: then `us reader import FILE`. Without one, go on, and say that you assume they have read every chapter written.
2. If `reader/wishes.md` says nothing about their life, ask one question and wait: **What do you collect, argue about, or do every week?** Keep the answer: `us reader wish "THEIR WORDS"`.
3. Start this plugin's `mentor` agent with exactly: `Pitch a project. Start with this one command: cd FOLDER && us capstone BOOK`, with the full path of `us`, and `--level CHAPTER` if they named a chapter. Without agents, run it yourself and follow `stages/capstone.md` in the packet.
4. Show the three pitches as they are and let the reader choose, mix or refuse. Do not recommend one unless asked. If none pleases, ask what was missing, note it, and pitch once more.
5. Start `mentor` again: `Build this project: PITCH. Start with this one command: ...`, the same command as before.
6. When it says PASS, run `us build BOOK` and give them the page. Say one thing about it: write the plan and your own test before you open a milestone.

If it does not pass, say what remains. Do not hand over a project whose checks fail. If the level already has a project, offer to go on with that one.

When they come back with a finished project, ask them the questions under "Show it to someone", listen to the answers, and note any new interest with `us reader wish`.
