# CHEATSHEET

## cheatsheet.md

`# Title`, then `::: panel Title` blocks. One or two printed pages. It must stand alone: someone who never read the chapter should come away with a sound general idea of it, and someone who did should be able to work from it.

The page puts every `keep` line of the chapter at the top by itself; do not repeat them. Include the key definitions in one sentence each, the rules with their reasons, one small example per main idea, when to use what, the commands or formulas worth having at hand, how to diagnose the usual failures, and common mistakes. Prefer a table or an example to a sentence. Add one small figure if it carries the main idea.

## cards.yaml

Run `us cards SLUG CHAPTER`. It drafts cards from the terms and archetypes. Then:

- shorten any answer longer than two sentences
- add "why" cards: why was it designed so, why does this step come first, what breaks without it
- add "which method fits" cards that describe a situation without naming the method
- remove cards that only test spelling

Each card is `[front, back]`. Put text with a colon in quotes.
