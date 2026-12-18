import re, glob, os, sys

BASE = os.path.dirname(os.path.abspath(__file__))
ARROW = re.compile(r'^\s*(\w+)\s*(-->>|->>)\s*([+-]?)(\w+)\s*:')
FRAG_OPEN = ("alt","opt","loop","par")
ok_all = True
for path in sorted(glob.glob(os.path.join(BASE, "diagrams", "*.mmd"))):
    lines = open(path, encoding="utf-8").read().split("\n")
    declared = {}
    spans = []
    stack = {}
    frags = []
    fstack = []
    used = set()
    problems = []
    for i, raw in enumerate(lines, 1):
        s = raw.strip()
        m = re.match(r'(?:participant|actor)\s+(\w+)\s+as\s+(.+)', s)
        if m: declared[m.group(1)] = m.group(2); continue
        m = re.match(r'(alt|opt|loop|par)\b', s)
        if m:
            fstack.append([m.group(1), i, [i], None]); continue
        if re.match(r'(else|and)\b', s):
            fstack[-1][2].append(i); continue
        if s == "end":
            f = fstack.pop(); f[3] = i; frags.append(f); continue
        m = re.match(r'(activate|deactivate)\s+(\w+)', s)
        if m:
            p = m.group(2)
            if m.group(1) == "activate": stack.setdefault(p, []).append(i)
            else:
                if not stack.get(p): problems.append(f"line {i}: deactivate {p} without activation")
                else: spans.append((p, stack[p].pop(), i))
            continue
        m = ARROW.match(raw)
        if m:
            src, arr, mark, dst = m.groups()
            used.update([src, dst])
            if mark == "+": stack.setdefault(dst, []).append(i)
            elif mark == "-":
                if not stack.get(src): problems.append(f"line {i}: '-' from {src} without activation")
                else: spans.append((src, stack[src].pop(), i))
            continue
        m = re.match(r'Note (?:over|right of|left of) ([\w,]+)', s)
        if m: used.update(m.group(1).split(","))
    for p, st in stack.items():
        if st: problems.append(f"{p}: activation not closed (started at {st})")

    for (p, a, b) in spans:
        for kind, o, ops, c in frags:
            if b < o or a > c:
                continue
            if a < o and b > c:
                continue

            bounds = ops + [c]
            inside = any(bounds[k] <= a and b < bounds[k+1] for k in range(len(ops)))
            if not inside:
                problems.append(f"{p}: activation {a}-{b} cuts through {kind} {o}-{c}")
    kinds = {f[0] for f in frags}
    if not kinds & {"alt","opt","loop"}: problems.append("no alt/opt/loop fragment")
    unused = [p for p in declared if p not in used]
    if unused: problems.append(f"declared but unused: {unused}")
    print(os.path.basename(path), "| participants:", len(declared), "| fragments:", sorted(kinds),
          "| spans:", len(spans), "|", "OK" if not problems else problems)
    if problems: ok_all = False
sys.exit(0 if ok_all else 1)
