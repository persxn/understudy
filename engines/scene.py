"""Films. The picture is a pure function of time, so a reader can play, pause, step, drag to any moment and change the settings.
The simulators work out what happens; never write their results from memory: 'us events FILE' prints them.

  ```scene csma                      stations share one cable or one radio channel
  title: Two stations, one cable
  alt: ...                           (optional for simulators)
  mode: csma-cd | aloha | csma-ca
  stations: {A: 0, B: 4, C: 10}      places; a signal moves 1 place in 1 tick
  ready: {A: 0, C: 4}                the tick at which each has a frame to send
  frame: 24    jam: 3    luck: 1     ticks a frame lasts; another luck, other random waits
  to: B        reach: 6              who the frames are for; how far a signal is heard (csma-ca)
  change: [mode, frame, ready.C, luck]            what the reader may change
  cases:                             two to four settings worth comparing: buttons on the page, still pictures side by side in the PDF
    - {name: Frame too short, set: {frame: 6}, say: "...", at: 12}       at: the tick to show on paper (left out: the end)

  ```scene window                    go-back-N and its relatives
  protocol: gbn | sr | stop          packets: 6   window: 4   delay: 4   timeout: 10   lose: 2   loseack: none
  change: [protocol, window, lose]

  ```scene schedule                  one processor, several processes
  rule: fcfs | sjf | srtf | rr | priority        quantum: 3
  jobs: {P1: [0, 5], P2: [1, 3], P3: [2, 8, 1]}  arrival, time needed, priority (1 goes first)
  change: [rule, quantum]

  ```scene sort                      by: bubble | insertion | selection | quick     values: [5, 2, 8, 1, 9]     change: [by, values]

  ```scene                           any other film, on a drawing from 'us help diagram'
  title: ...
  alt: ...
  kind: network | flow | tree
  base: |
    c = host: Client
    s = server: Server
    c -- s
  beats:
    - {say: "The client asks for a page.", move: "c-s: GET /", glow: [c], state: {c: waiting}}
    - {say: "The answer is lost.", lost: "s-c: 200 OK"}
  move, lost: 'from-to: text on the token', one or a list. glow: boxes that light up in this beat. state: text under a box, until changed.
"""
import html
import json
import re

import draw
import play
import widgets
from draw import DrawError

NUM = lambda label, lo, hi, step=1: {"label": label, "min": lo, "max": hi, "step": step}
PICK = lambda label, **options: {"label": label, "pick": options}
# The catalogue the planner chooses from: what each simulator is for, its settings, and what the reader may change.
CATALOGUE = {
    "csma": {"for": "sharing a cable or radio channel: carrier sensing, collisions, jamming, random waits, the shortest legal frame, hidden stations",
             "start": {"mode": "csma-cd", "stations": {"A": 0, "B": 4, "C": 10}, "ready": {"A": 0, "C": 4}, "frame": 24, "jam": 3, "luck": 1},
             "knobs": {"mode": PICK("Rule", **{"csma-cd": "CSMA/CD (Ethernet cable)", "aloha": "ALOHA (send at once)", "csma-ca": "CSMA/CA (Wi-Fi)"}),
                       "frame": NUM("Frame length, ticks", 3, 60), "jam": NUM("Jam length, ticks", 1, 8), "luck": NUM("Luck of the draw", 1, 9), "reach": NUM("A signal is heard this far", 1, 40), "ready": NUM("{} wants to send at", 0, 60)}},
    "window": {"for": "reliable delivery over a line that loses packets: acknowledgements, timers, windows, sending again",
               "start": {"protocol": "gbn", "packets": 6, "window": 4, "delay": 4, "timeout": 0, "lose": 2, "loseack": "none"},
               "knobs": {"protocol": PICK("Protocol", stop="Stop-and-wait", gbn="Go-back-N", sr="Selective repeat"), "window": NUM("Window", 1, 8), "delay": NUM("One-way delay, ticks", 1, 8), "timeout": NUM("Timer, ticks", 3, 40),
                         "lose": PICK("Packet lost once", none="none", **{str(i): str(i) for i in range(6)}), "loseack": PICK("ACK lost once", none="none", **{str(i): str(i) for i in range(6)})}},
    "schedule": {"for": "processor scheduling: waiting time, turnaround time, preemption, starvation, the quantum",
                 "start": {"rule": "fcfs", "quantum": 3, "jobs": {"P1": [0, 6], "P2": [1, 3], "P3": [2, 4]}},
                 "knobs": {"rule": PICK("Rule", fcfs="First come, first served", sjf="Shortest job first", srtf="Shortest time left first", rr="Round robin", priority="Priority"), "quantum": NUM("Quantum, ticks", 1, 10)}},
    "sort": {"for": "sorting: what is compared, what moves, and how many times", "start": {"by": "insertion", "values": [5, 2, 8, 1, 9, 3]},
             "knobs": {"by": PICK("Method", bubble="Bubble sort", insertion="Insertion sort", selection="Selection sort", quick="Quicksort"), "values": {"label": "Values", "list": True}}},
}
TITLES = {"csma": "Sharing one channel", "window": "Sending over a line that loses packets", "schedule": "One processor, several processes", "sort": "Watch it sort"}


def catalogue():
    return "\n".join(f"  scene {k}: {v['for']}. The reader may change: {', '.join(v['knobs'])}." for k, v in CATALOGUE.items()) + "\n  play kind: subnet: the bits of an address, the prefix and the mask, all to touch."


def check_range(name, value, knob, line):
    if "pick" in knob:
        if str(value) not in knob["pick"]:
            raise DrawError(line, f"{name} is one of {', '.join(knob['pick'])}, not '{value}'.")
        return str(value)
    if not isinstance(value, int) or not (knob["min"] <= value <= knob["max"] or (name == "timeout" and value == 0)):
        raise DrawError(line, f"{name} is a whole number from {knob['min']} to {knob['max']}, not '{value}'.")
    return value


def simulator(kind, d, line):
    cat = CATALOGUE[kind]
    odd = set(d) - set(cat["start"]) - set(cat["knobs"]) - {"title", "alt", "change", "to", "cases"}
    if odd:
        raise DrawError(line, f"scene {kind} has no '{sorted(odd)[0]}'. Use {', '.join([*cat['start'], 'change', 'title', 'alt'])}.")
    p = {**cat["start"], **{k: v for k, v in d.items() if k not in ("title", "alt", "change", "cases")}}
    if kind == "csma" and "stations" in d and "ready" not in d:
        raise DrawError(line, "say when the stations want to send: 'ready: {A: 0, C: 4}'.")
    for k, knob in cat["knobs"].items():
        if k in p and k not in ("ready", "values"):
            p[k] = check_range(k, p[k], knob, line)
    if kind == "csma":
        st = p["stations"]
        if not isinstance(st, dict) or not 2 <= len(st) <= 5 or not all(isinstance(v, int) and 0 <= v <= 40 for v in st.values()) or len(set(st.values())) < len(st):
            raise DrawError(line, "stations: two to five, each at its own whole number from 0 to 40, such as {A: 0, B: 4, C: 10}.")
        for k, v in p["ready"].items():
            if k not in st or not isinstance(v, int) or not 0 <= v <= 60:
                raise DrawError(line, f"ready: '{k}: {v}' does not fit. Name a station and a tick from 0 to 60.")
        if p.get("to") and p["to"] not in st:
            raise DrawError(line, f"to: '{p['to']}' is not a station.")
    if kind == "window" and (not isinstance(p["packets"], int) or not 1 <= p["packets"] <= 12):
        raise DrawError(line, "packets is a whole number from 1 to 12.")
    if kind == "schedule":
        jobs = p["jobs"]
        if not isinstance(jobs, dict) or not 1 <= len(jobs) <= 6 or not all(isinstance(v, list) and len(v) in (2, 3) and all(isinstance(x, int) for x in v) and v[0] >= 0 and v[1] > 0 for v in jobs.values()):
            raise DrawError(line, "jobs: up to six, each [arrival, time needed] or [arrival, time needed, priority], in whole ticks.")
        if sum(v[1] for v in jobs.values()) + max(v[0] for v in jobs.values()) > 80:
            raise DrawError(line, "the jobs need more than 80 ticks. Use smaller numbers.")
    if kind == "sort" and (not isinstance(p["values"], list) or not 2 <= len(p["values"]) <= 10 or not all(isinstance(v, int) and 0 < v < 100 for v in p["values"])):
        raise DrawError(line, "values: two to ten whole numbers from 1 to 99.")
    knobs = []
    for c in d.get("change") or []:
        k, _, who = str(c).partition(".")
        if k not in cat["knobs"] or (k == "ready") != bool(who) or (who and who not in p["ready"]):
            raise DrawError(line, f"the reader cannot change '{c}'. For scene {kind}: {', '.join(k + '.STATION' if k == 'ready' else k for k in cat['knobs'])}.")
        if k == "timeout" and not p["timeout"]:
            p["timeout"] = 2 * p["delay"] + 2
        if k == "reach":
            p.setdefault("reach", 40)
        knob = {**cat["knobs"][k], "path": str(c)}
        knob["label"] = knob["label"].format(who)
        if kind == "window" and k in ("lose", "loseack"):
            knob["pick"] = {x: y for x, y in knob["pick"].items() if x == "none" or int(x) < p["packets"]}
        if "pick" in knob:
            knob["pick"] = list(knob["pick"].items())
        knobs.append(knob)
    allowed = {}
    for k, knob in cat["knobs"].items():
        if k == "ready":
            allowed |= {f"ready.{s}": (0, 60) for s in p["ready"]}
        elif k != "values":
            allowed[k] = list(knob["pick"]) if "pick" in knob else (knob["min"], knob["max"])
    cases = play.read_cases(d, line, allowed)
    if any("run" in c or "times" in c for c in cases):
        raise DrawError(line, "a case of a scene has 'set' and 'at', not 'run'.")
    return {"kind": kind, "p": p, "knobs": knobs, "cases": cases}


def film(d, line, md):
    """A film the writer scripts, on a drawing the diagram engine lays out."""
    which, beats = d.get("kind", "network"), d.get("beats") or []
    if not d.get("alt"):
        raise DrawError(line, "needs 'alt:', one sentence on what the film shows.")
    if which not in ("network", "flow", "tree"):
        raise DrawError(line, f"kind is network, flow or tree, not '{which}'. For {', '.join(CATALOGUE)} write 'scene KIND'.")
    if len(beats) < 2:
        raise DrawError(line, "needs at least two beats.")
    if d.get("cases"):
        raise DrawError(line, "a film with beats needs no cases: the PDF shows every beat.")
    room = {}
    for b in beats:
        for k, v in (b.get("state") or {}).items():
            room[k] = max(room.get(k, 0), len(str(v)))
    src = [(line, s.strip()) for s in str(d.get("base", "")).splitlines() if s.strip()]
    texts = [str(m).partition(":")[2].strip() for b in beats if isinstance(b, dict) for k in ("move", "lost") for m in (b.get(k) if isinstance(b.get(k), list) else [b.get(k) or ""])]
    if which == "flow" and not any(s.startswith("dir:") for _, s in src):
        _, edges, _, groups, _ = draw.read_graph(src, which)
        ends = [(e[1], e[2]) for e in edges]
        if not groups and len(ends) < 6 and all(a[1] == b[0] for a, b in zip(ends, ends[1:])) and len({x for e in ends for x in e}) == len(ends) + 1:
            src.append((line, "dir: right"))  # a plain row of boxes lies flat; phones still get the upright one
    right = which == "network" and not any(s == "dir: down" for _, s in src) or any(s == "dir: right" for _, s in src)
    draw.GAP[0] = max(110, max(map(len, texts), default=0) * 9 + 60) if right else 84
    try:
        svg = draw.Svg()
        draw.graph(svg, src, which, {}, room)
        draw.GAP[0] = 78
        narrow = draw.slim(which, src, lambda s, ls: draw.graph(s, ls, which, {}, room)) if svg.x1 - svg.x0 > draw.SLIM_WIDTH - 40 else None
    finally:
        draw.GAP[0] = 38
    if svg.x1 - svg.x0 + 60 > draw.MAX_WIDTH:
        raise DrawError(line, f"too wide to read ({svg.x1 - svg.x0 + 60:.0f} px). Use fewer boxes or 'dir: down' in base.")
    device = {m[1] for s in str(d.get("base", "")).splitlines() if (m := re.match(r"^\s*(\w+)\s*=\s*\w+\s*:", s))}
    boxes = {t for t, *_ in svg.boxes}

    def lay(svg, pad):
        """The drawing, the way every packet takes on it, and where the text under each box goes."""
        routes = {f"{a}-{b}": [[round(x, 1), round(y, 1)] for x, y in pts] for (a, b), pts in svg.lines}
        ways = []
        for i, b in enumerate(beats, 1):
            mine = []
            for key in ("move", "lost"):
                for m in b[key] if isinstance(b.get(key), list) else [b[key]] if b.get(key) else []:
                    at, _, text = str(m).partition(":")
                    x, _, y = at.strip().partition("-")
                    pts = routes.get(f"{x}-{y}") or (routes.get(f"{y}-{x}") or [])[::-1]
                    if not pts:
                        raise DrawError(line, f"beat {i}: no line joins '{x}' and '{y}' in base.")
                    mine.append({"pts": pts, "text": text.strip(), "lost": key == "lost"})
                    if pad < 30:  # on a phone the figure is as wide as its widest packet
                        half = max(26, len(text.strip()) * 7.9 + 14) / 2
                        svg.grow(*[(px + s * half, py) for px, py in pts for s in (-1, 1)])
            ways.append(mine)
        return {"svg": svg.done(d["alt"], pad), "ways": ways, "under": {k: [round(x + w / 2, 1), round(y + h - (8 if k in device else 13), 1)] for k, x, y, w, h in svg.boxes}}
    out = []
    for i, b in enumerate(beats, 1):
        if not isinstance(b, dict) or not b.get("say"):
            raise DrawError(line, f"beat {i} has no 'say'. Tell the reader what happens and why.")
        odd = set(b) - {"say", "move", "lost", "glow", "state"}
        if odd:
            raise DrawError(line, f"beat {i}: unknown key '{sorted(odd)[0]}'. Use say, move, lost, glow, state.")
        for k in [*(b.get("glow") or []), *(b.get("state") or {})]:
            if k not in boxes:
                raise DrawError(line, f"beat {i} names '{k}', which has no box.")
        out.append({"say": md(str(b["say"])), "glow": b.get("glow") or [], "state": {k: str(v) for k, v in (b.get("state") or {}).items()}})
    return {"kind": "film", "p": {**lay(svg, 30), "beats": out, "slim": lay(narrow, 10) if narrow else None}, "knobs": []}


def render(kind, body, line, md):
    d = widgets._yaml(body, line)
    if kind and kind not in CATALOGUE:
        raise DrawError(line, f"no scene '{kind}'. There is {', '.join(CATALOGUE)}, or a plain 'scene' with base and beats.")
    data = simulator(kind, d, line) if kind else film(d, line, md)
    title = md(str(d.get("title") or TITLES.get(kind, "Watch it happen")))
    alt = str(d.get("alt") or re.sub("<.*?>", "", title))
    return f'<figure class="player film" data-scene="{html.escape(json.dumps(data, ensure_ascii=False), quote=True)}" aria-label="{html.escape(alt, quote=True)}"><figcaption class="pl-title">{title}</figcaption></figure>'
