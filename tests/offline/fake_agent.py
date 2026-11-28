"""A stand-in for a headless agent, for tests/offline/run.py.

    fake_agent.py "Use the us-writer agent for book BOOK chapter N."

Writer: appends the next unwritten section of chapter N from $FAKE_SOURCE/N.M.md through us_section.py.
Reviewer: marks chapter N reviewed. FAKE_SLEEP=S waits S seconds first. FAKE_MODE:
  noop     does nothing
  json     does the work, then prints a JSON result record as `claude -p --output-format json` does
  refuse   does nothing and prints a JSON result record with one permission denial
  limit    does nothing, prints a usage-limit message and exits 1
  hang     starts a child (its process id in $FAKE_PIDS) and waits for ever
  env      does the work and writes UNDERSTUDY_UNATTENDED to $FAKE_PIDS
FAKE_SEQ=FILE takes each run's mode from the next word of FILE; FAKE_DENY=1 adds a refusal to json mode.
"""
import json
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import us_bookfmt as bf  # noqa: E402
import us_plan  # noqa: E402

role, book, n = re.match(r"Use the us-(\w+) agent for book (.+) chapter (\d+)\.", sys.argv[1]).groups()
time.sleep(float(os.environ.get("FAKE_SLEEP", 0)))
mode = os.environ.get("FAKE_MODE", "")
if os.environ.get("FAKE_SEQ"):   # one mode per run, from the first line of this file
    with open(os.environ["FAKE_SEQ"]) as f:
        modes = f.read().split()
    mode = modes[0] if modes else ""
    with open(os.environ["FAKE_SEQ"], "w") as f:
        f.write("\n".join(modes[1:]))
if mode == "noop":
    sys.exit(0)
if mode == "refuse":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "num_turns": 3, "result": "blocked",
                      "total_cost_usd": 0.05, "usage": {"input_tokens": 100, "output_tokens": 20},
                      "permission_denials": [{"tool_name": "Bash", "tool_use_id": "t1",
                                              "tool_input": {"command": "npm install left-pad"}}]}))
    sys.exit(0)
if mode == "limit":
    print("You've hit your limit · resets 3pm (Asia/Kolkata)")
    sys.exit(1)
if mode == "hang":
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
    with open(os.environ["FAKE_PIDS"], "w") as f:
        f.write("%d %d\n" % (os.getpid(), child.pid))
    time.sleep(600)
if mode == "env":
    with open(os.environ["FAKE_PIDS"], "a") as f:
        f.write(os.environ.get("UNDERSTUDY_UNATTENDED", "unset") + "\n")
book, n = bf.resolve_book(book), int(n)
script = os.path.join(ROOT, "scripts", "us_section.py" if role == "writer" else "us_plan.py")
if role == "writer":
    done = us_plan.written_sections(book, bf.load_plan(book).chapter(n))[0]
    sec = next(s for s in bf.load_plan(book).chapter(n).sections if s.number not in done)
    args = ["append", book, str(n), "--file", os.path.join(os.environ["FAKE_SOURCE"], sec.number + ".md")]
else:
    args = ["mark", book, str(n), "reviewed"]
code = subprocess.run([sys.executable, script] + args, capture_output=True).returncode
if mode == "json":
    print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "num_turns": 7, "result": "done",
                      "total_cost_usd": 1.25, "usage": {"input_tokens": 10, "output_tokens": 5},
                      "modelUsage": {"opus": {"inputTokens": 1000, "outputTokens": 400, "cacheReadInputTokens": 500,
                                              "cacheCreationInputTokens": 0, "costUSD": 1.25}},
                      "permission_denials": [{"tool_name": "WebFetch", "tool_use_id": "t2",
                                              "tool_input": {"url": "https://example.com"}}]
                      if os.environ.get("FAKE_DENY") else []}))
sys.exit(code)
