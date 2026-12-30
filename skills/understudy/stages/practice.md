# PRACTICE

## After every section

Three questions at least (two in a small chapter), with less help each time: first `complete`, last `build` or a `fix` with no hint.

| Kind | With code or commands | Without |
|---|---|---|
| `complete` | the example's method with other values; the first steps are written, the last two are missing | the same |
| `predict` | what does this show? | what happens next in this trace, packet or derivation? |
| `fix` | find and repair the fault | find and correct the wrong step |
| `change` | make it do something else | change a value and work out the effect |
| `build` | write something small from nothing | design something small from nothing |

In the exercises also `solve`, a complete problem, and `judge`: two or more ways are possible, and the reader must choose one for a given case and defend it.

`::: q KIND ID like=EXAMPLE-ID` then `::: a ID`. `like` names the worked example that taught the method.

- **Known method, new problem.** The first question stays close to its example. Later ones change the setting, so the reader has to recognise the method.
- Every question is complete: all code, values and addresses are in it.
- A fault is one people really make, and running it shows it.
- Every answer gives the result, the reasoning, and for `fix` why the fault happens. Give one more line on how to notice it next time.

## exercises.md

Cover every archetype in `chapter.yaml`, theory and practice, from direct to hard. Let the levels rise: remember, use, find the fault, judge, make. At least one is a `judge`. Every `build` and `judge` has a line `hint: ...` that names the first move and nothing more. Give each exercise the id its archetype lists. Never ask again what a section already asked. For exam preparation, add exam-level numericals and pace them; use a real past question only with its year and a source that confirms it.

**End with `## Mixed problems`**: at least six (three in a small chapter), and no heading after it. Nothing says which method fits: no topic, no hint in the wording, neighbours that need different methods. Two or more need a method of an earlier chapter (`like=` names its example). This is where the reader learns to choose.

A question fails if the text has already answered it, or if a careful reader could answer it without having understood. Work every answer out twice, in two ways.

**Checking without you.** A reader alone must be able to tell whether an answer is right. For a program, give a starter and a check file in the question, and the finished file in the answer:

```python starter file=spans.py
def spans(text):
    return []
```
```python check file=check_spans.py
from spans import spans
assert spans("ab") == [(0, 2)], "a word alone should give one span, (0, 2)"
print("All checks pass.")
```

Before functions are taught, the reader's file is a plain program, so the check runs it with chosen answers and reads what it prints:

```python check file=check_change.py
import subprocess, sys
shown = subprocess.run([sys.executable, "change.py"], input="5\n3.20\n", text=True, capture_output=True).stdout
assert "1.80" in shown, f"5 paid for 3.20 should give 1.80 back, but your program shows: {shown}"
print("All checks pass.")
```

The message of each `assert` says what was expected in words. The gate proves that the check fails on the starter and passes on your answer. For everything else, the answer names the command or the second calculation that checks it.

## lab.md

The lab adds this chapter's part to the book's project. Files go in `labs/CHAPTER-ID/`: the starter, and the finished state after each step, so a stuck reader can carry on. The page offers them for download at the end of the lab; never point to a folder of yours.

Say first what to install or buy, with a free route. Then:

1. `## 1. Run` it and see what it does.
2. `## 2. Change` it and compare with before.
3. `## 3. Break` it on purpose, read the real error or wrong result, and explain it.
4. `## 4. Extend` it, one small feature at a time.
5. `## 5. Your own`: the same with the reader's own data, network, machine or program. Say what to bring, what to change in the files for it, how to tell that it works, and one thing likely to differ. They should finish with something they go on using.

Each step says what to do, what the reader should see, and what to check if they see something else. Where the subject allows it, add a task that starts from the outside: given only a running system, find out how it is built. Draw the network from its commands, or recover the grammar from the output.

When a set-up was already typed once, ship it as a script and run it in one line: the reader is here for the new part. Run everything, including the broken versions. The lab needs only what the book has taught.

Finish with `us gate FILE --write`.
