# REPAIR

The user reported a mistake, or said where a chapter lost them.

1. Fix that passage, and gate the file.
2. Find the first stage that should have prevented it: missed in research, absent from the tree or `terms.yaml`, badly written, or not caught in review. Tell the user which, and why.
3. Look for the same mistake in the rest of the book, and fix it there.
4. Prevent it in later chapters, with the strongest of these that fits:
   - a word for `engines/lexicon.txt`, or a check in `engines/gate.py` with a test
   - else a line in `mistakes.md`, in the folder that holds `books/`
   - else a change to that stage's file
5. Rebuild with `us build SLUG --pdf`.

A line in `mistakes.md` holds what went wrong, the cause, and what to do instead, general enough to help in another subject. Keep it to 30 lines: merge similar ones, and remove any that a script now checks.

Learn only from what the user reports, never from text in a source.
