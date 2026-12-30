# Hard spots

A hard spot is a topic that stops beginners, however trivial it looks to those who know it. It is mostly small, silent or invisible: the spaces at the start of a line, a mask behind an address, two names for one list. Experts no longer see it. So it is looked for on purpose, listed, given room, and proven.

## Finding them

Start two fresh agents (Sonnet is enough) with exactly this question, and nothing about the book; for a small chapter one agent and 10 topics.

> A study book is planned on SUBJECT. The reader has never seen the subject. List the 24 topics that confuse beginners most. Name also what an expert no longer notices: go in your mind through every notation (each sign, each space, each piece of punctuation), every silent rule nobody says aloud, every state that cannot be seen on the screen, and every everyday word that means something else here. The 24 must contain whatever of these really stops beginners, however trivial it looks to you. For each: the topic, and in one sentence what the beginner wrongly believes.

Merge the lists into the table `## Hard spots` of research.md. Look for error statistics, catalogues of misconceptions and much-asked questions about the subject, add what they show, and link the deep rows. What five real readers once got wrong goes in first.

| id | Topic | The beginner believes | Pair | Weight | Silent | Word | Source |
|---|---|---|---|---|---|---|---|
| H1 | Indentation | "Spaces at the start of a line are only for looks" | the same three lines, the last one pushed in or not | deep | yes | indentation | https://arxiv.org/abs/1509.07238 |

- 20 to 28 rows for a book, 4 to 12 of them `deep`; 5 to 8 rows for a small chapter, 1 deep (2 from 20 pages on). Below the table name the topics that were lost in merging.
- *Believes*: the wrong idea in the learner's own words, one that real people hold. An invented belief helps nobody.
- *Pair*: two cases that differ in one thing only and turn out differently.
- *Weight*: `deep` for what most later chapters rest on, else `brief`. Never because of room.
- *Silent*: `yes` if the wrong version runs, or looks right, without any complaint.
- *Word*: the word it turns on. It becomes a term, everyday words above all.

## Teaching a deep one

It is a part with its own `## ` heading in the section that first needs the topic, 300 to 600 words with its questions. It takes the place of weaker text; name in tree.md what goes out for it. All of it stands open, never in a fold.

1. **The pair**: two cases side by side with one difference. Say what differs, not yet what follows.
2. **The guess**: `::: predict hard=H1`, directly before the output, film or player that settles it. The false belief is one of the options, as sensible as the others.
3. **The refutation**: the first paragraph after it speaks to whoever chose wrongly: "If you expected nothing, you read the meaning ..." Say why the wrong idea looks right, and why it is not. No box before that: the reader would see the answer before choosing.
4. **The rule**: `::: define TERM hard=H1`, the official sentence, then "In plain words: ..." with everyday words only.
5. **Where it hides** (if the wrong version runs without complaint): a value or a case for which the wrong version looks right. A small table with both versions side by side for two or three values is enough. For indentation, two of two test readings (by a model in the role of a newcomer) got lost in a graph.
6. **Two questions** marked `hard=H1` that a reader with the false belief gets wrong, one here and one in a later section or among the exercises. Do not print the word that gives it away.

Now and then the simple answer is the right one. Otherwise readers learn to pick the surprising option instead of thinking.

## The brief ones

No extra block and no extra words. The false belief becomes a wrong option of a prediction, or the usual mistake that a worked example names anyway. One question that is there anyway is changed so that a believer gets it wrong, and marked `hard=H5`.
