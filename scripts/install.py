#!/usr/bin/env python3
"""Make the same skills and system prompt visible to Codex and Gemini CLI.

    python3 scripts/install.py

Claude Code needs nothing: it reads .claude/skills/ and CLAUDE.md as they are.
This script (1) makes sure CLAUDE.md and GEMINI.md each hold the one-line import of
AGENTS.md, so all three harnesses read the same prompt with no second copy, and
(2) exposes .claude/skills/ as .agents/skills/, the folder Codex and Gemini CLI both
read. It links where the system allows and copies otherwise (pass --copy to force a copy).
(3) writes .claude/settings.json (the autopilot's allow list and the sandbox switched on) when there is
none; an existing settings file is never overwritten: the lines it lacks are printed to add by hand.
"""
import json
import os
import shutil
import sys

from us_lib import ROOT


def settings():
    """Write .claude/settings.json if missing; otherwise print what it lacks."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from us_autopilot import allow_rules
    path = os.path.join(ROOT, ".claude", "settings.json")
    want = {"permissions": {"allow": allow_rules()}, "sandbox": {"enabled": True}}
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(want, indent=2) + "\n")
        print("wrote .claude/settings.json (allow list and sandbox)")
        return
    try:
        with open(path, encoding="utf-8") as handle:
            have = json.load(handle)
    except ValueError:
        have = None
    if not isinstance(have, dict):
        print(".claude/settings.json is not valid JSON, so it was left alone; it should hold:")
        print(json.dumps(want, indent=2))
        return
    allow = (have.get("permissions") or {}).get("allow") or []
    lacking = [r for r in want["permissions"]["allow"] if r not in allow]
    box = have.get("sandbox") if isinstance(have.get("sandbox"), dict) else {}
    if not lacking and box.get("enabled") is True:
        print(".claude/settings.json already has the allow list and the sandbox")
        return
    print(".claude/settings.json exists and was left as it is; add by hand:")
    if lacking:
        print('  in "permissions": {"allow": [...]}: ' + ", ".join(json.dumps(r) for r in lacking))
    if box.get("enabled") is not True:
        print('  at the top level: "sandbox": {"enabled": true}')


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return
    for name, line in (("CLAUDE.md", "@AGENTS.md"), ("GEMINI.md", "@./AGENTS.md")):
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(line + "\n")
            print("wrote", name)
    source = os.path.join(ROOT, ".claude", "skills")
    agents = os.path.join(ROOT, ".agents")
    target = os.path.join(agents, "skills")
    os.makedirs(agents, exist_ok=True)
    if os.path.islink(target):
        os.unlink(target)
    elif os.path.isdir(target):
        shutil.rmtree(target)
    try:
        if "--copy" in sys.argv:
            raise OSError("copy requested")
        os.symlink(os.path.join("..", ".claude", "skills"), target, target_is_directory=True)
        print("linked .agents/skills -> .claude/skills")
    except OSError:
        shutil.copytree(source, target)
        print("copied .claude/skills to .agents/skills (links not available; rerun after editing skills)")
    settings()


if __name__ == "__main__":
    main()
