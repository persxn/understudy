#!/usr/bin/env python3
"""Understudy's engines. Run 'us help NAME' for an engine's input format.

  us setup | us doctor         once: install what is needed; what works here
  us new SLUG "Title"          start a book in ./books/SLUG
  us next [SLUG]               what to do now, and the files to read for it
  us brief SLUG [CHAPTER]      the briefing of the next step
  us make SLUG [CHAPTER]       write the chapter: starts Claude for each step and prints what it costs ('--dry' only shows the steps, '--budget 15' in dollars)
  us known SLUG CHAPTER [N]    every term the reader has met before section N
  us symbols FILE              notation in planned code or maths that needs a term
  us gate FILE | SLUG CHAPTER  check a section or a chapter (--write pastes real output)
  us run FILE [--write]        run the programs in a file
  us teachers WORDS...         skills that could teach a subject; '--read OWNER/REPO/SKILL' saves one as text
  us audit [SLUG]              are all chapters of all books made to the same standard?
  us score SLUG CHAPTER        measured facts and the readers' marks ('--text' prints the chapter as a reader sees it, '--quiz' a closed-book quiz, '--key' its answers)
  us cards SLUG CHAPTER        draft the cheat sheet and the flashcards
  us build SLUG [--pdf]        make the pages (and PDFs)
  us reader import FILE        take in the progress a page saved; 'us reader show' says what is solid and what is fading,
                               'us reader knows [--level BOOK CHAPTER]' what this reader can use, 'us reader private' guards it before publishing
  us capstone BOOK [--level CHAPTER]   what a mentor needs to invent a project; '--check FOLDER' refuses a poor one
  us events FILE               what happens in each film of a file, tick by tick (write from this, not from memory)
  us gif FILE [N]              save the films of a file (or only film N) as GIFs beside it
  us net-setup                 once: build the container that runs network commands
  us help diagram|plot|play|scene|widgets|run|gate|format|format2|cards|make|reader|capstone
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setup  # noqa: E402  (standard library only)

if sys.argv[1:2] == ["setup"]:
    sys.exit(setup.setup())
if sys.argv[1:2] == ["doctor"]:
    sys.exit(setup.doctor())
if setup.missing():
    if sys.argv[1:2] == ["hook"]:
        sys.exit(0)
    sys.exit(f"Understudy is not set up on this machine yet (missing: {', '.join(setup.missing())}). Run 'sh {os.path.join(os.path.dirname(sys.path[0]), 'us')} setup' once. It downloads about 50 MB into {os.path.dirname(setup.HOME)}, plus a browser for PDFs if there is none.")
import book as B  # noqa: E402


def find(slug=None):
    root = B.library_root()
    all_ = B.books(root)
    if slug:
        for b in all_:
            if b.slug == slug:
                return root, b
        raise B.BookError(f"no book '{slug}'. Books here: {', '.join(b.slug for b in all_) or 'none'}")
    unfinished = [b for b in all_ if not B.load_yaml(os.path.join(b.dir, "book.yaml")).get("finished")]
    if not unfinished:
        raise B.BookError("no unfinished book. Start one with 'us new SLUG \"Title\"'.")
    return root, max(unfinished, key=lambda b: os.path.getmtime(os.path.join(b.dir, "book.yaml")))


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], [a for a in argv[1:] if not a.startswith("--")]
    flags = {a for a in argv[1:] if a.startswith("--")}
    if "--help" in flags:
        cmd, args = "help", [cmd]
    if cmd == "help":
        import build, capstone, cards, draw, drive, format2, gate, play, plot, reader, runner, scene, widgets
        docs = {"make": drive, "format2": format2, "reader": reader, "capstone": capstone, "diagram": draw, "plot": plot, "play": play, "scene": scene, "widgets": widgets, "steps": widgets, "derive": widgets,
                "trace": widgets, "try": widgets, "run": runner, "gate": gate, "build": build, "cards": cards}
        if args and args[0] == "format":
            print(B.__doc__ + "\nBlocks:\n" + "\n".join(f"  ::: {k:8} {v}" for k, v in B.BLOCKS.items()))
        elif args and args[0] in docs:
            print(docs[args[0]].__doc__ + ("\nThe catalogue:\n" + scene.catalogue() if args[0] == "scene" else ""))
        else:
            print(__doc__)
        return 0
    if cmd == "new":
        import flow
        print(flow.new(*args))
        return 0
    if cmd == "next":
        import brief
        print(brief.hand_out(find(args[0] if args else None)[1]))
        return 0
    if cmd == "brief":
        import brief
        print(brief.whole(find(args[0] if args else None)[1], args[1] if len(args) > 1 else None))
        return 0
    if cmd == "make":
        import drive
        return drive.main(argv[1:])
    if cmd == "known":
        import flow
        print(flow.known(find(args[0])[1], args[1], int(args[2]) if len(args) > 2 else None))
        return 0
    if cmd == "symbols":
        import gate
        doc = B.parse(args[0])
        code = {s for f in doc.fences for s in gate.symbols(f.body.split("\n---\n")[0], "python" if f.lang == "trace" else f.lang)}
        tex = {s for _, k, t, _ in gate.lines_of(doc) if k == "tex" for s in gate.tex_symbols(t)}
        print("code:", " ".join(sorted(code)) or "none", "\ntex: ", " ".join(sorted(tex)) or "none")
        return 0
    if cmd == "gate":
        import gate
        if len(args) == 2 and not args[0].endswith(".md"):
            _, b = find(args[0])
            ch = b.chapter(args[1])
            result = gate.check_chapter(b, ch, "--write" in flags)
            for name, errs in result.items():
                print(gate.report(name, errs))
            return int(any(result.values()))
        bad = 0
        for p in args:
            errs = gate.gate_file(p, "--write" in flags)
            print(gate.report(p, errs))
            shown = gate.printed(not errs) if "--write" in flags else ""
            if shown:
                print(shown)
            bad |= bool(errs)
        return int(bad)
    if cmd == "run":
        import runner
        bad = 0
        for p in args:
            errs, n = runner.run_doc(p, "--write" in flags)
            print(f"{p}: {n} programs run, {len(errs)} problems")
            for line, msg in errs:
                print(f"  {line}: {msg}")
            bad |= bool(errs)
        return int(bad)
    if cmd in ("events", "gif"):
        import films
        print(films.events(args[0]) if cmd == "events" else films.gifs(args[0], int(args[1]) if len(args) > 1 else None))
        return 0
    if cmd == "hook":
        import runpy
        runpy.run_path(os.path.join(os.path.dirname(sys.path[0]), "hooks", "hook.py"), run_name="__main__")
        return 0
    if cmd == "audit":
        import audit
        print(audit.audit([find(args[0])[1]] if args else B.books(B.library_root())))
        return 0
    if cmd == "score":
        import score
        _, b = find(args[0])
        if flags & {"--quiz", "--key"}:
            print(score.quiz(b.chapter(args[1]), "--key" in flags))
            return 0
        print(score.as_text(b.chapter(args[1])) if "--text" in flags else score.report(b, b.chapter(args[1])))
        return 0
    if cmd == "net-setup":
        import subprocess
        return subprocess.run(["docker", "build", "-t", "understudy-net", os.path.join(os.path.dirname(os.path.abspath(__file__)), "net")]).returncode
    if cmd == "teachers":
        import teachers
        try:
            root = B.library_root()
        except B.BookError:
            root = "."
        text, code = teachers.run(argv[1:], root)
        print(text)
        return code
    if cmd == "reader":
        import reader
        text, code = reader.run(argv[1:], B.library_root())
        print(text)
        return code
    if cmd == "capstone":
        import capstone
        root, b = find(args[0])
        if "--check" not in flags:
            print(capstone.packet(root, b, args[1] if "--level" in flags else None))
            return 0
        errs = capstone.check(root, args[1])
        print("\n".join(["REFUSED"] + [f"  {n or 'capstone.yaml'}: {m}" for n, m in errs]) if errs else "PASS  new, taught, and every milestone proves itself")
        return int(bool(errs))
    if cmd == "cards":
        import cards
        _, b = find(args[0])
        n, path = cards.draft(b.chapter(args[1]))
        print(f"{n} new cards in {path}")
        return 0
    if cmd == "build":
        import build
        root, b = find(args[0] if args else None)
        print(build.build_book(b, "--pdf" in flags))
        if "--pdf" in flags:
            print("\n".join(build.build_pdfs(b.dir)))
        print(build.build_library(root))
        return 0
    print(f"unknown command '{cmd}'.\n{__doc__}")
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except B.BookError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
    except (IndexError, TypeError) as e:
        if os.environ.get("US_DEBUG"):
            raise
        print(f"error: missing or wrong arguments ({e}).\n{__doc__}", file=sys.stderr)
        sys.exit(2)
