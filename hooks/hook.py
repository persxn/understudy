"""One hook for four events. Any fault of its own lets the work go on.

A person who edits by hand gets the quick text checks after each edit. The plugin's own agents have no shell: after each round of
saves they get the full gate once, with every program run (PostToolBatch, engines/saved.py)."""
import json
import os
import re
import signal
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "engines"))


OURS = re.compile(r"understudy:(author|writer|finisher|planner|reviewer|prover)$")
PATIENCE = 280  # seconds; hooks.json allows 300, and an answer that comes too late is thrown away


def deny(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


def stem_of(name):
    return name.rsplit(".", 1)[0]


def before(path):
    """No chapter work without approval; no section before the one ahead of it has passed."""
    import flow
    import gate
    from book import locate
    book, ch, name = locate(path)
    if not ch:
        import hard
        lacking = flow.teachers(book) or flow.jobs_missing(book) or hard.missing(book) if os.path.basename(path) == "syllabus.md" and not os.path.exists(path) else ""
        return deny(f"No syllabus yet: {lacking}. Run 'us next {book.slug}'.") if lacking else None
    if not book.meta.get("approved"):
        return deny(f"The user has not approved the syllabus. Run 'us next {book.slug}'.")
    if name == ".passed.json":
        return deny("Only the gate records a pass. Run 'us gate FILE'.")
    if not re.match(r"^(\d\d-.+|exercises|lab)\.md$", name):
        return
    plan = flow.planned_sections(ch)
    import format2
    if format2.small(book) and plan:  # one author writes it all, and mends in the order that suits them
        return None if stem_of(name) in [*plan, "exercises", "lab"] else deny(f"tree.md plans no section '{stem_of(name)}'. It plans: {', '.join(plan)}.")
    if not ch.terms or not plan:
        return deny(f"Chapter {ch.id} has no tree.md or terms.yaml yet. Run 'us next {book.slug}' and do STRUCTURE first.")
    stem = name[:-3]
    if re.match(r"^\d\d-", stem) and stem not in plan:
        return deny(f"tree.md plans no section '{stem}'. It plans: {', '.join(plan)}. Correct tree.md first if the plan changed.")
    for p in plan[: plan.index(stem)] if stem in plan else plan:
        if not gate.passed(ch, ch.path(p + ".md")):
            return deny(f"Section {p} has not passed its gate since it last changed. Finish it first: us gate {os.path.relpath(ch.path(p + '.md'))} --write")


def after(path, session, tool, agent=""):
    import gate
    from book import locate
    if "/score/" in path:  # a reader's marks: not the writer's work
        return
    book, ch, name = locate(path)
    with open(os.path.join(book.dir, ".session"), "w") as f:
        f.write(session)
    if OURS.search(agent):
        return
    if ch and name and re.match(r"^(\d\d-.+|exercises|lab)\.md$", name):
        errors = gate.check_section(book, ch, path, run=False)
        rel = os.path.relpath(path)
        if errors and tool != "Write":  # small edits: a count is enough, the full list comes from the gate
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": f"{len(errors)} left in {rel}. Finish all the fixes first, then run the gate once."}}))
        elif errors:
            print(json.dumps({"decision": "block", "reason": gate.report(rel, errors, 25) + f"\nFix all of these in as few edits as you can, or write the file again. Then run once: us gate {rel} --write"}))
        else:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": f"The text checks pass. Now run its programs and record the pass: us gate {rel} --write"}}))


def batch(data):
    """The plugin's agent has saved one or more files: check each once and answer."""
    paths = [c["tool_input"].get("file_path", "") for c in data.get("tool_calls") or [] if c.get("tool_name") in ("Write", "Edit")]
    if not OURS.search(data.get("agent_type") or "") or not paths:
        return
    say = lambda text: print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolBatch", "additionalContext": text}}), flush=True)

    def late(*_):
        say(f"The programs in these files need more than {PATIENCE} seconds. One of them waits or never ends. Find it, make it smaller or mark it norun=\"reason\", and save again.")
        os._exit(0)

    signal.signal(signal.SIGALRM, late)
    signal.alarm(PATIENCE)
    import saved
    text = saved.answer(paths)
    signal.alarm(0)
    if text:
        say(text)


def stop(data):
    """Go on to the next step, once per step, unless a person or a running task is awaited."""
    import brief
    import flow
    from book import books
    if re.search(r"(author|writer|finisher|planner|reviewer|prover|reader|teacher)$", str(data.get("agent_type") or "")):  # an agent with one job stops when it is done
        return
    if data.get("background_tasks") or data.get("last_assistant_message", "").rstrip().endswith("?"):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd", ".")
    for book in books(root):
        mark = os.path.join(book.dir, ".session")
        if not os.path.exists(mark) or open(mark).read().strip().split("\n")[0] != data.get("session_id"):
            continue
        todo = flow.next_step(book)
        if todo.startswith(("STAGE APPROVAL", "DONE")):
            continue
        told = open(mark).read().split("\n", 1)[1:] or [""]
        if told[0] == todo:
            continue
        with open(mark, "w") as f:
            f.write(data["session_id"] + "\n" + todo)
        print(json.dumps({"decision": "block", "reason": f"'{book.title}' is not finished. Unless the user asked you to stop, go on:\n{brief.hand_out(book)}"}))
        return


if __name__ == "__main__":
    data = json.load(sys.stdin)
    event, path = data.get("hook_event_name"), (data.get("tool_input") or {}).get("file_path", "")
    try:
        if event == "PreToolUse":
            before(path)
        elif event == "PostToolUse":
            after(path, data.get("session_id", ""), data.get("tool_name", "Write"), data.get("agent_type") or "")
        elif event == "PostToolBatch":
            batch(data)
        elif event == "Stop":
            stop(data)
    except Exception as e:  # a broken hook must not stop the user's work
        print(f"understudy hook: {type(e).__name__}: {e}", file=sys.stderr)
        sys.exit(1)
