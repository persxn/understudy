# Contributing

Run the tests: `.venv/bin/pip install pytest pytest-xdist pillow` once, then `.venv/bin/python -m pytest -q -n 8 tests`.

- **A chapter failed a reader.** Prefer a check in `engines/gate.py`, with a test in `tests/test_gate.py` that breaks a good section in that one way. If a script cannot see the fault, change the stage file that should have prevented it.
- **Stage files stay short**: `SKILL.md` 400 words, each stage 500, `compose.md` 700. To add a rule, show a chapter that failed without it.
- **An engine** gives the same output for the same input, explains its format in its first lines, and names the line and the fix when the input is wrong.
- **After changing a page or a figure**, look at it: `.venv/bin/python tests/look.py OUT_DIR books/SLUG/index.html#/CHAPTER/1`.

`tests/trial.sh` starts a fresh Claude that has only this plugin, which is the honest test of a change to the skill.

**After changing print styles**, build a long chapter with `--pdf`, then run `tests/breaks.py` (do the planned page breaks match the browser's?) and `tests/contact.py` (all pages side by side).
