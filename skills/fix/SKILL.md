---
name: fix
description: Mends a passage of an Understudy book that lost the reader or is wrong, and stops the same mistake from coming back.
argument-hint: "[what is wrong, and where]"
disable-model-invocation: true
allowed-tools: Bash(sh "${CLAUDE_PLUGIN_ROOT}/us" *)
---

The reader reports: $ARGUMENTS

`us` means `sh "${CLAUDE_PLUGIN_ROOT}/us"`. Read `${CLAUDE_PLUGIN_ROOT}/skills/understudy/stages/repair.md` and do what it says. If the place is not clear, search the book for the words the reader used before asking.
