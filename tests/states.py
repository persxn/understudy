"""Made-up progress, worked out by hand, that the page and 'us reader' must judge alike. docs/contract.md holds the rule."""
from datetime import datetime
from zoneinfo import ZoneInfo
ZONE = "Europe/Berlin"
at = lambda s: int(datetime.fromisoformat(s).replace(tzinfo=ZoneInfo(ZONE)).timestamp())
NOON, DAY = at("2026-12-29T12:00"), 86400  # a Tuesday


def learn(cards=12, extra=()):
    """Two chapters of one book. The first section is about a, the second about b (rests on a), the third, in chapter two, about c."""
    sec = lambda c, n: f"demo/{c}/{n}"
    one, two, three = sec("01-one", "01-engines"), sec("01-one", "02-more"), sec("02-two", "01-a")
    card = lambda i, s, t, core=True: {"ref": f"{s.rsplit('/', 1)[0]}/c-{t}{i}", "f": f"Question {t}{i}?", "b": f"<p>Answer {t}{i}.</p>", "terms": [f"demo/{t}"], "sec": s, "ch": s.split("/")[1], "core": core}
    task = lambda n, t, ch, m: {"ref": f"demo/{ch}/{n}", "ch": ch, "kind": "build", "method": m, "terms": [f"demo/{t}"], "mixed": False, "title": f"Problem {n}", "href": f"books/demo/index.html#/{ch}/1"}
    return {"book": "", "cards": [*(card(i, one, "a") for i in range(cards)), card(90, one, "a", False), card(0, two, "b"), card(1, two, "b"), card(0, three, "c")],
            "ideas": [{"ref": f"demo/{k}", "name": n, "html": f"The meaning of {n}.", "sec": s, "ch": s.split("/")[1], "needs": need} for k, n, s, need in (("a", "slope", one, []), ("b", "downslope", two, ["demo/a"]), ("c", "steep slope", three, ["demo/a", "demo/b"]))],
            "tasks": [task("e1", "a", "01-one", "Draw it"), task("e2", "a", "01-one", "Draw it"), task("e3", "b", "01-one", "Prove it")],
            "sections": [{"ref": r, "title": t, "ch": r.split("/")[1], "href": h} for r, t, h in ((one, "Downslope and up", "books/demo/index.html#/01-one/1"), (two, "How a slope grows", "books/demo/index.html#/01-one/2"), (three, "Slopes &lt;/script&gt; <code>x</code>", "books/demo/index.html#/02-two/1"))],
            "chapters": [{"ref": "demo/01-one", "title": "One", "book": "demo", "ideas": ["demo/a", "demo/b"]}, {"ref": "demo/02-two", "title": "Two", "book": "demo", "ideas": ["demo/c"]}], **dict(extra)}


ONE, TWO, THREE = "demo/01-one/01-engines", "demo/01-one/02-more", "demo/02-two/01-a"
C = lambda t, i, ch="01-one": f"demo/{ch}/c-{t}{i}"


def entries(*rows):
    """(days before noon, kind, ref, r, sure) -> a log"""
    return [{"i": f"n{k}", "t": NOON - round(d * DAY), "k": kind, "ref": ref, **({"r": rest[0]} if rest else {}), **({"s": rest[1]} if len(rest) > 1 else {})} for k, (d, kind, ref, *rest) in enumerate(rows)]


A0, A1, B0, B1, E1, E2 = C("a", 0), C("a", 1), C("b", 0), C("b", 1), "demo/01-one/e1", "demo/01-one/e2"
READ, KNEW, FORGOT = (9, "read", ONE), 2.3065, 0.212  # FSRS-6: the stability of a new card after "Knew it" and after "Forgot"
CASES = [  # what was done, the stability of each card after it, the state of idea a. Recall falls under 0.8 after 3.316 stabilities.
    ([], {}, "not met"),
    ([(5, "card", A0, 3)], {A0: KNEW}, "not met"),                                                  # answered, but the section is not read: the first line wins
    ([READ], {}, "read"),
    ([READ, (7.5, "card", A0, 3)], {A0: KNEW}, "remembered"),                                       # 3.316 * 2.3065 = 7.65 days
    ([READ, (7.8, "card", A0, 3)], {A0: KNEW}, "fading"),
    ([READ, (7.8, "card", A0, 3), (1, "card", A1, 3)], {A0: KNEW, A1: KNEW}, "fading"),             # the weakest card counts
    ([READ, (0.01, "card", A0, 1)], {A0: FORGOT}, "fading"),                                        # just forgotten: recall is still near 1
    ([READ, (0.02, "card", A0, 1), (0.01, "card", A1, 3)], {A0: FORGOT, A1: KNEW}, "fading"),       # any of its cards
    ([READ, (1, "task", E1, 3), (0.01, "card", A0, 1)], {A0: FORGOT}, "fading"),                    # comes before used
    ([READ, (4, "card", A0, 1), (0.4, "card", A0, 3)], {A0: 2.9939}, "remembered"),                 # only the last answer counts
    ([READ, (1, "card", A0, 1), (0.9, "undo", "n1"), (0.8, "card", A0, 3)], {A0: KNEW}, "remembered"),
    ([READ, (1, "card", A0, 3), (0.5, "task", E1, 1)], {A0: KNEW}, "fading"),
    ([READ, (3, "task", E1, 1), (1, "task", E1, 2)], {}, "remembered"),                             # solved, but with the hint
    ([READ, (3, "task", E1, 1), (1, "task", E1, 3)], {}, "used"),
    ([READ, (1, "card", A0, 3), (1, "task", E1, 3), (0.5, "task", E2, 1)], {A0: KNEW}, "fading"),
    ([READ, (1, "card", A0, 3), (0.9, "undo", "n1")], {}, "read"),
]
