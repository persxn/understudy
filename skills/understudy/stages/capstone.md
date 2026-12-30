# CAPSTONE

A project for one reader, at the end of a level. It starts from their life, not from the chapter. It is good when they would want the answer even if they had never opened the book.

You know the reader only from the packet. If their own words are missing, ask the one question there and stop.

## 1. Three pitches

Two sentences each. The first says what they will find out, about something they collect, argue about or do every week. The second says what they will have in their hands at the end.

- **Nobody knows the answer beforehand**, you included. "Which of my three routes to work is slowest in rain?" is a project. "Add up a list of trips" is an exercise in a costume.
- **The data is theirs**, or they can gather it in an hour. Never invent facts about them.
- **Only what the packet says they can use.** Build on their strongest methods, and let one or two fading ideas be needed without announcing it.
- The three differ in what is asked, not only in the topic. Shapes: culprit, black box, replay, audit, match, forecast, compress, choice.
- Nothing worn out, under any name. A to-do list for plants is a to-do list.

Do not name methods, chapters or shapes in a pitch. Give the three and stop: the reader chooses, mixes or refuses.

## 2. capstone.yaml

```yaml
title: The slow route
wish: "I cycle to work and argue with my brother about which way is faster"   # their words
pitch: the two sentences they chose
question: Which of my routes is slowest when it rains?
material: my own notes of rides
shape: culprit
methods: [One total or count per group, Put things in order by a number]      # names from chapter.yaml
```

## 3. capstone.md

Write the solution first, for yourself, and run it. Then the page, in this order:

1. `# Title`
2. `## The brief`: one page at most. The question, why it is open, what the finished thing takes in and shows on one small example, what is allowed, and roughly how long it takes. Data the reader needs at first goes in a `text file=NAME` fence.
3. `## Your plan and your first test`: **before any milestone.** Ask for the plan in at most eight lines: what comes in, what goes out, which parts, in which order. Then ask for one test of their own: an input so small that they can work out the answer on paper, and that answer. Say what a good test catches, not what to write. Tell them to try alone now, and to open a milestone only when stuck.
4. `## Milestones`: three to five, `::: q build m1` to `m5`. Each is a hint, not an order: it opens with what works when it is reached, carries a starter, a check file and a `hint:`, and its answer explains the choice made. The check fails on the starter and passes on the answer. Each milestone goes on from the answer of the one before. The last check also makes data by rule, such as 200 lines, and tests what must always be true: totals that agree, the order of lines not mattering. It never needs a taught-later feature from the reader.
5. `## Your own data`: how to bring theirs, what will differ (a missing value, an odd line, more data), how to tell that the result is right, and what to conclude if the answer is "I cannot tell".
6. `## Show it to someone`: three or four questions that another person asks and the reader answers aloud, such as "What would change your mind about this answer?" and "Where would it break?". Do not give answers.

```
::: q build m1 like=EXAMPLE-ID
**You can read one ride.** `minutes("7:52", "8:15")` gives 23.

(python starter file=rides.py, python check file=check_m1.py)

hint: Turn both times into minutes since midnight first.
:::

::: a m1
(python file=rides.py replace, then why it is done this way)
:::
```

Everyday words in the brief; the reader is not being tested on vocabulary. Write to `standard.md`'s voice. Personal details stay out unless the reader wants them in: the page may be published with the book.

## 4. Prove it

`us gate FILE --write`, then `us capstone BOOK --check FOLDER`. A refusal is about the project, not the wording. "Worn out" or "repeats": go back to the pitches. "Not been taught": find a way without it, or shrink the question. Never add a term to a chapter to get past the check.
