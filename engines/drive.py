"""Write a chapter without a model in charge: this script starts Claude once for each step that 'us next' names.

  us make SLUG [CHAPTER]    from where the files on disk stand to the finished chapter
  --budget 15               dollars for each chapter in this run
  --dry                     only show the steps that are left; starts nothing

Every step gets a fresh, short context, its briefing as prompt, and three tools: Read, Write, Edit. The hook checks each save.
Stop it at any time; the same command goes on where the files stand. Each step is a line in books/SLUG/costs.jsonl.
"""
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import book as B
import brief
import flow
import hard

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = {"reviewer": "sonnet", "prover": "sonnet"}  # by agent or by step; 'models: {lab: sonnet}' in book.yaml goes before it
TURNS = {"author": 60, "planner": 20, "writer": 24, "finisher": 40, "reviewer": 20, "prover": 6}
BY_HAND = "Without the command line tool, write the book inside Claude as before: ask it to go on with 'us next'."
# this run is billed as short work: the one-hour cache of a main conversation costs 8 dollars a million tokens instead of 5
ENV = {"FORCE_PROMPT_CACHING_5M": "1", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


class Stop(Exception):
    """The run cannot go on; the message says why, in plain words."""


def surroundings():
    """This environment without the marks of a Claude session that may have started us; sign-in and provider settings stay."""
    marks = r"CLAUDECODE$|CLAUDE_(PID|EFFORT)$|CLAUDE_CODE_(ENTRYPOINT|EXECPATH|SESSION|CHILD|BRIDGE|MESSAGING|STARTER|EFFORT|SUBAGENT)"
    return {**{k: v for k, v in os.environ.items() if not re.match(marks, k)}, **ENV}


def claude(agent, model, shared, own, dollars, root):
    """One step. -> the result Claude reports, as a dict."""
    exe = shutil.which("claude")
    if not exe:
        raise Stop("The program 'claude' is not installed here, or not on the PATH. Get it at https://code.claude.com/docs/en/setup and sign in once with 'claude auth login'. " + BY_HAND)
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8") as f:
        f.write(shared)
        f.flush()
        cmd = [exe, "-p", "--agent", f"understudy:{agent}", "--model", model, "--plugin-dir", ROOT, "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
               "--tools", "Read,Write,Edit", "--permission-mode", "acceptEdits", "--max-turns", str(TURNS[agent]), "--max-budget-usd", f"{dollars:.2f}", "--output-format", "json"]
        r = subprocess.run(cmd + (["--append-system-prompt-file", f.name] if shared else []), input=own, text=True, capture_output=True, cwd=root, env=surroundings())
    try:
        out = json.loads(r.stdout.strip().splitlines()[-1])
        if not isinstance(out, dict):
            raise ValueError
    except (ValueError, IndexError):
        out = {"is_error": True, "result": (r.stderr or r.stdout).strip()[-600:] or f"claude ended with code {r.returncode} and said nothing"}
    said = str(out.get("result") or out.get("subtype") or "")
    if out.get("is_error") and not str(out.get("subtype", "")).startswith("error_max"):
        if re.search(r"/login|log ?in\b|logged|sign in|authenticat|api key|oauth|\b401\b", said, re.I):
            raise Stop(f"Claude is not signed in. Run 'claude auth login', then this command again.\nClaude said: {said}")
        if re.search(r"limit|quota|credit|overloaded|\b(429|529)\b", said, re.I):
            raise Stop(f"Claude cannot go on now. Run this command again later; it goes on from here.\nClaude said: {said}")
    return out


def model_of(book, agent, name):
    import format2
    mine = {**({"cheat sheet": "sonnet"} if format2.small(book) else {}), **(book.meta.get("models") or {})}
    return mine.get(name) or mine.get(agent) or (book.meta.get("writer") if agent == "writer" else None) or MODELS.get(agent, "opus")


def left(book, c):
    """The steps of a chapter that still wait, by name."""
    import gate
    import sheet
    ok = lambda n: os.path.exists(c.path(n + ".md")) and gate.passed(c, c.path(n + ".md"))
    names = flow.planned_sections(c)
    import format2
    if format2.small(book) and not names:
        return ["the whole chapter", "review", "mending", "cheat sheet"] + (["proof"] if flow.to_prove(book, c) or hard.of(book, c, "deep") else [])
    out = [] if names and c.terms and c.meta else ["plan"]
    out += [n for n in names if not ok(n)] or ([] if names else ["4 to 6 sections"])
    out += [n for n in ("exercises", "lab") if not ok(n)]
    if not os.path.exists(c.path("flaws.md")):
        out += ["review", "mending"]
    elif re.search(r"^- \[ \]", open(c.path("flaws.md"), encoding="utf-8").read(), re.M):
        out.append("mending")
    if format2.small(book):
        out = [n for n in out if n != "lab"]
    return out + (["cheat sheet"] if sheet.is_draft(c) else []) + (["proof"] if (flow.to_prove(book, c) or hard.of(book, c, "deep")) and flow.proof(book, c)[0] is None else [])


def dry(book, chapters):
    for c in chapters:
        print(f"{c.id}: " + (", ".join(left(book, c)) or "nothing left"))
    j = brief.job(book, draft=False)
    if j:
        print(f"First: {j[1]} by the {j[0]} ({model_of(book, j[0], j[1])}). Briefing: {len(j[2]):,} characters shared, {len(j[3]):,} of its own.")
    else:
        print("First, and not a step for this script:\n" + flow.next_step(book))


def table(rows):
    total = lambda k: sum(r[k] for r in rows)
    lines = [f"{'step':34} {'min':>5} {'dollars':>8} {'turns':>5}  result"]
    lines += [f"{r['chapter'][:12] + ' ' + r['step']:34.34} {r['minutes']:5.1f} {r['dollars']:8.2f} {r['turns']:5}  {'ok' if r['ok'] else 'not finished'}" for r in rows]
    return "\n".join(lines + [f"{'together':34} {total('minutes'):5.1f} {total('dollars'):8.2f} {total('turns'):5}"])


def run(where, cid, budget, rows):
    """Step after step, until the wanted chapters are done. rows grows as we go."""
    failed, key = 0, None
    root = os.path.dirname(os.path.dirname(where))
    while True:
        book = B.Book(where)
        job = brief.job(book, cid)
        if not job:
            return flow.next_step(book)
        agent, name, shared, own = job
        chapter = book.now.id
        if key == (chapter, name) and failed >= 2:
            raise Stop(f"The step '{name}' of {chapter} has failed twice, so I stop before it costs more. {why_not(book, name)}\nMend it, or ask Claude to; then run this command again.")
        spent = sum(r["dollars"] for r in rows if r["chapter"] == chapter)
        if spent >= budget - 0.05:
            raise Stop(f"{chapter} has used ${spent:.2f} of its ${budget:.2f}. To go on, run the command again; for more room add '--budget {budget * 2:.0f}'.")
        start = time.time()
        got = claude(agent, model_of(book, agent, name), shared, own, budget - spent, root)
        after = B.Book(where)
        nxt = brief.job(after, cid, draft=False)
        ok = not nxt or (after.now.id, nxt[1]) != (chapter, name)
        use = got.get("usage") or {}
        row = {"at": time.strftime("%Y-%m-%d %H:%M"), "chapter": chapter, "step": name, "model": model_of(book, agent, name), "minutes": round((time.time() - start) / 60, 2), "dollars": round(got.get("total_cost_usd") or 0, 4),
               "turns": got.get("num_turns") or 0, "out": use.get("output_tokens", 0), "written": use.get("cache_creation_input_tokens", 0), "read": use.get("cache_read_input_tokens", 0), "briefing": len(shared) + len(own), "ok": ok}
        rows.append(row)
        with open(os.path.join(where, "costs.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        said = " ".join(str(got.get("result") or got.get("subtype") or "").split())
        print(f"{chapter}  {name:24} {row['minutes']:4.1f} min  ${row['dollars']:.2f}  {'ok' if ok else 'not finished'}: {said[:200]}", flush=True)
        if name == "proof mending" and not ok:
            flow.tried(after.now)
            ok = True
        failed = 0 if ok else failed + 1 if key == (chapter, name) else 1
        key = (chapter, name)


def why_not(book, name):
    """What still stands against a step, from the gate."""
    import gate
    path = book.now.path(name + ".md")
    if os.path.exists(path):
        errors = gate.check_section(book, book.now, path)
        if errors:
            return "The gate still says:\n" + gate.report(name + ".md", errors, 8)
    return {"plan": "The plan's files are missing or do not fit together.", "review": "It left no flaws.md.", "mending": "flaws.md still has open lines.", "cheat sheet": "The cheat sheet has not passed its gate.", "proof": "proof.yaml does not answer every task.", "proof mending": "The exercises are unchanged."}.get(name, "Its file is missing or has not passed.")


def main(argv):
    names, budget, only_look = [], 15.0, False
    args = iter(argv)
    for a in args:
        if a == "--dry":
            only_look = True
        elif a.startswith("--budget"):
            try:
                budget = float(a.partition("=")[2] or next(args, ""))
            except ValueError:
                raise B.BookError("write the limit in dollars, such as '--budget 15'.")
        elif a.startswith("--"):
            raise B.BookError(f"'us make' does not know '{a}'.\n{__doc__}")
        else:
            names.append(a)
    if not names:
        raise B.BookError("say which book: us make SLUG [CHAPTER]")
    where = os.path.join(B.library_root(), "books", names[0])
    book, cid = B.Book(where), names[1] if len(names) > 1 else None
    wanted = [book.chapter(cid)] if cid else [book.chapter(x) for x in book.meta.get("write") or [c.id for c in book.chapters]]
    if only_look:
        if cid:
            book.meta["write"] = [cid]
        dry(book, wanted)
        return 0
    with open(os.path.join(where, "costs.jsonl"), "a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise B.BookError(f"'us make {names[0]}' is already running. Two at once would write, and pay for, the same step.")
        rows, code = [], 0
        try:
            rest = run(where, cid, budget, rows)
            if rest.startswith("STAGE BUILD"):
                for again in range(3):  # a page limit is known to be kept only when the pages are there
                    print("Building the pages and the PDF ...", flush=True)
                    code = subprocess.run([sys.executable, os.path.join(ROOT, "engines", "us.py"), "build", names[0], "--pdf"]).returncode
                    if code or again == 2 or not flow.next_step(B.Book(where)).startswith("STAGE TRIM"):
                        break
                    rest = run(where, cid, budget, rows)
                    if not rest.startswith("STAGE BUILD"):
                        break
                print("\nDone. Look at the pages, then tell the reader where they are." if not code else "\nEvery step is done, but the pages could not be built; the reason stands above.")
            else:
                print("\n" + rest)
        except Stop as e:
            print(f"\nSTOPPED: {e}")
            code = 1
        except KeyboardInterrupt:
            print("\nStopped by hand. The same command goes on from here.")
            code = 130
        if rows:
            print("\n" + table(rows))
        return code
