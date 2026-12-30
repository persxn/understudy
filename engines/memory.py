"""Names, objects and the arrows between them, drawn from a real run.

  A ```trace draws this picture by itself as soon as two names, or a name and a list, lead to the same object: two boxes
  with the same content would teach that '=' copies. 'memory: on' or 'memory: off' below the '---' decides by hand.
"""
import draw

# Runs inside the traced program. A value is a text, or {"@": id} for an object that can change.
SNAP = '''
MUTABLE = (list, dict, set, bytearray)
def look(stack):
    objs, order = {}, []
    def ref(v, deep=0):
        plain = type(v).__module__ == "builtins"
        if isinstance(v, MUTABLE) or not plain and hasattr(v, "__dict__") and not isinstance(v, type) and not callable(v):
            k = str(id(v))
            if k not in objs and deep < 4 and len(objs) < 12:
                o = objs[k] = {"type": type(v).__name__, "items": []}
                order.append(k)
                if isinstance(v, dict): o["items"] = [[show(a), ref(b, deep + 1)] for a, b in list(v.items())[:9]]
                elif isinstance(v, set): o["items"] = [["", show(a)] for a in sorted(v, key=repr)[:9]]
                elif isinstance(v, (list, bytearray)): o["items"] = [[str(i), ref(b, deep + 1)] for i, b in enumerate(list(v)[:9])]
                else: o["items"] = [[a, ref(b, deep + 1)] for a, b in list(vars(v).items())[:9]]
                o["more"] = (len(v) if hasattr(v, "__len__") else len(vars(v))) - len(o["items"])
            return {"@": k} if k in objs else show(v)
        if isinstance(v, tuple) and any(isinstance(x, MUTABLE) for x in v) and deep < 4:
            k = str(id(v))
            if k not in objs:
                objs[k] = o = {"type": "tuple", "items": []}
                order.append(k)
                o["items"] = [[str(i), ref(b, deep + 1)] for i, b in enumerate(v[:9])]
                o["more"] = len(v) - len(o["items"])
            return {"@": k}
        return show(v)
    names = [[where, [[k, ref(v)] for k, v in d.items() if named(k, v)]] for where, d in stack]
    return {"names": names, "objs": objs, "order": order}
'''


def shared(pic):
    """Is an object reached in two ways?"""
    seen = {}
    for v in [v for _, d in pic["names"] for _, v in d] + [v for o in pic["objs"].values() for _, v in o["items"]]:
        if isinstance(v, dict):
            seen[v["@"]] = seen.get(v["@"], 0) + 1
    return any(n > 1 for n in seen.values())


H, GAP = 28, 26


def _paint(svg, pic, before, narrow):
    tw, objs = draw.tw, pic["objs"]
    clip = lambda s, n=14 if narrow else 26: s if len(s) <= n else s[: n - 1] + "…"
    old = before["objs"] if before else {}
    had = {(w, k): v for w, d in (before["names"] if before else []) for k, v in d}
    # how far each object is from a name: its column
    depth, todo = {}, [(v["@"], 1) for _, d in pic["names"] for _, v in d if isinstance(v, dict)]
    while todo:
        k, n = todo.pop(0)
        if k in depth:
            continue
        depth[k] = n
        todo += [(v["@"], n + 1) for _, v in objs[k]["items"] if isinstance(v, dict)]
    # names, at the left
    label_w = max([tw(clip(k)) for _, d in pic["names"] for k, _ in d] + [30]) + 16
    value_w = max([tw(clip(v)) + 16 for _, d in pic["names"] for _, v in d if not isinstance(v, dict)] + [30])
    y, start = 0, []
    for where, d in pic["names"]:
        if len(pic["names"]) > 1:
            svg.text(0, y + 14, "in " + where if where else "main program", "t t2", "start", 13)
            y += 22
        for k, v in d:
            new = before is not None and had.get((where, k)) != v
            svg.rect(0, y, label_w, H, "box name")
            svg.text(label_w / 2, y + 19, clip(k), "t on")
            isref = isinstance(v, dict)
            svg.rect(label_w, y, H if isref else value_w, H, "box hot" if new else "box")
            if isref:
                svg.raw(f'<circle class="ref" cx="{label_w + H / 2:.0f}" cy="{y + H / 2:.0f}" r="5"/>')
                start.append((v["@"], label_w + H / 2, y + H / 2, new))
            else:
                svg.text(label_w + value_w / 2, y + 19, clip(v))
            y += H + 7
        y += 10
    left = label_w + max(value_w if any(not isinstance(v, dict) for _, d in pic["names"] for _, v in d) else 0, H)
    # objects, one column for each step away from the names
    x, place, links = left + 56, {}, []
    for col in range(1, max(depth.values(), default=0) + 1):
        y, widest = 0, 0
        for k in [k for k in pic["order"] if depth.get(k) == col]:
            o = objs[k]
            changed = before is not None and k in old and old[k]["items"] != o["items"] or before is not None and k not in old
            refs = any(isinstance(v, dict) for _, v in o["items"])
            flat = o["type"] in ("list", "tuple", "set", "bytearray") and not refs and (not narrow or len(o["items"]) <= 3)
            svg.text(x, y + 13, o["type"] + ("" if o["items"] else ", empty"), "t t2", "start", 13)
            top = y + 19
            if not o["items"]:
                svg.rect(x, top, 44, H, "box hot" if changed else "box")
                w, bottom = 44, top + H
            elif flat:
                cx = x
                for i, (key, v) in enumerate(o["items"]):
                    cw = max(tw(clip(v)) + 16, 34)
                    hot = changed and (k not in old or i >= len(old[k]["items"]) or old[k]["items"][i] != [key, v])
                    svg.rect(cx, top, cw, H, "box hot" if hot else "box")
                    svg.text(cx + cw / 2, top + 19, clip(v))
                    if key:
                        svg.text(cx + cw / 2, top + H + 14, key, "t t2", fs=12)
                    cx += cw
                if o["more"] > 0:
                    svg.text(cx + 8, top + 19, f"… {o['more']} more", "t t2", "start", 13)
                    cx += 80
                if changed and k in old and len(old[k]["items"]) > len(o["items"]):  # something was taken out: mark the whole object
                    svg.rect(x, top, cx - x, H, "frame-now")
                w, bottom = cx - x, top + H + (17 if o["type"] != "set" else 0)
            else:
                kw = max([tw(clip(a)) for a, _ in o["items"]] + [12]) + 14
                vw = max([tw(clip(v)) + 16 for _, v in o["items"] if not isinstance(v, dict)] + [H])
                for i, (key, v) in enumerate(o["items"]):
                    was = dict((a, b) if not isinstance(b, dict) else (a, b["@"]) for a, b in old[k]["items"]) if k in old else {}
                    now = v["@"] if isinstance(v, dict) else v
                    svg.rect(x, top + i * H, kw, H, "box key")
                    svg.text(x + kw / 2, top + i * H + 19, clip(key), "t t2")
                    svg.rect(x + kw, top + i * H, vw, H, "box hot" if changed and was.get(key) != now else "box")
                    if isinstance(v, dict):
                        svg.raw(f'<circle class="ref" cx="{x + kw + vw / 2:.0f}" cy="{top + i * H + H / 2:.0f}" r="5"/>')
                        links.append((v["@"], x + kw + vw / 2, top + i * H + H / 2, changed and was.get(key) != now))
                    else:
                        svg.text(x + kw + vw / 2, top + i * H + 19, clip(v))
                w, bottom = kw + vw, top + len(o["items"]) * H
                if o["more"] > 0:
                    svg.text(x, bottom + 15, f"… {o['more']} more", "t t2", "start", 13)
                    bottom += 18
            place[k] = (x, top, bottom, w)
            widest, y = max(widest, w), bottom + GAP
        x += widest + 60
    ends = {}
    for k, sx, sy, new in start + links:
        if k in place:
            ends.setdefault(k, []).append((sx, sy, new))
    for k, from_ in ends.items():
        ox, top, bottom, w = place[k]
        from_.sort(key=lambda p: p[1])
        for i, (sx, sy, new) in enumerate(from_):
            ty = top + H * (i + 1) / (len(from_) + 1)
            if ox - 3 > sx:
                svg.path([(sx, sy), (ox - 26, ty), (ox - 3, ty)] if abs(ty - sy) > 4 else [(sx, ty), (ox - 3, ty)], "edge on2" if new else "edge")
            else:  # back to an earlier column
                svg.path([(sx, sy), (sx, bottom + 12), (ox + w / 2, bottom + 12), (ox + w / 2, bottom + 2)], "edge on2" if new else "edge")


def words(pic):
    """The picture in words, for whoever cannot see it."""
    name = {k: f"{pic['objs'][k]['type']} {i}" for i, k in enumerate(pic["order"], 1)}
    out = [f"{k} leads to {name[v['@']]}" if isinstance(v, dict) else f"{k} is {v}" for _, d in pic["names"] for k, v in d]
    out += [f"{name[k]} holds " + (", ".join(name[v["@"]] if isinstance(v, dict) else str(v) for _, v in pic["objs"][k]["items"]) or "nothing") for k in pic["order"]]
    return "; ".join(out)


def picture(pic, before=None):
    out = []
    for narrow in (False, True):
        svg = draw.Svg()
        _paint(svg, pic, before, narrow)
        if not svg.parts:
            return ""
        out.append(svg.done(words(pic)))
    return f'<div class="mem">{draw.both(*out)}</div>'
