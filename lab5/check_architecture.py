import glob
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PUML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "component-diagram.puml")
SPEC = os.path.join(BASE, "spec.md")

LAYERS = {
    "Презентація (UI)": 0,
    "API": 1,
    "Сервіси застосунку": 2,
    "Доступ до даних (Data Access)": 3,
    "Сховища даних": 4,
}
SERVICE_LINKS = {
    ("LoanService", "IFineManagement"),
    ("ReservationService", "INotification"),
    ("FineService", "INotification"),
}
EXTERNAL_CLIENTS = {"AuthService", "NotificationService", "FineService"}

ENTITY_OWNER = {
    "BOOK": "BookRepository",
    "AUTHOR": "BookRepository",
    "GENRE": "BookRepository",
    "PUBLISHER": "BookRepository",
    "BOOK_COPY": "BookCopyRepository",
    "BRANCH": "BookCopyRepository",
    "LOAN": "LoanRepository",
    "RESERVATION": "ReservationRepository",
    "FINE": "FineRepository",
    "READER": "ReaderRepository",
    "LIBRARIAN": "LibrarianRepository",
}

LAB3_OPS = {
    "findBooks": ("ICatalogSearch", "CatalogService"),
    "getById": ("IReaderData", "ReaderRepository"),
    "findUnpaidByReader": ("IFineData", "FineRepository"),
    "findOverdueByReader": ("ILoanData", "LoanRepository"),
    "countOpenByReader": ("ILoanData", "LoanRepository"),
    "findFreeByBookAndBranch": ("IBookCopyData", "BookCopyRepository"),
    "countFreeByBook": ("IBookCopyData", "BookCopyRepository"),
    "findActiveByReaderAndBook": ("IReservationData", "ReservationRepository"),
    "countActiveByBookExcludingReader": ("IReservationData", "ReservationRepository"),
    "create": ("ILoanData", "LoanRepository"),
    "markFulfilled": ("IReservationData", "ReservationRepository"),
    "checkLoanEligibility": ("ILoanEligibility", "LoanService"),
    "issueLoan": ("ILoanOperations", "LoanService"),
    "beginTransaction": ("ITransaction", "TransactionManager"),
    "commit": ("ITransaction", "TransactionManager"),
}
LAB4_MESSAGES = ["searchBook", "findBooks", "books", "selectBook", "selectReader", "checkLoanEligibility",
                 "eligibilityResult", "confirmLoan", "issueLoan", "loanCreated", "loanRejected", "offerReservation"]

problems = []


def problem(text):
    if text not in problems:
        problems.append(text)



DECL = re.compile(r'^\s*(component|database|interface|actor)\s+"([^"]+)"\s*(?:<<(\w+)>>)?\s*as\s+(\w+)\s*$')
PROVIDED = re.compile(r"^(\w+)\s+-(?:up|down|left|right)?-\s+(\w+)\s*$")
REQUIRED = re.compile(r"^(\w+)\s+-(?:up|down|left|right)?-\(\s*(\w+)\s*$")

decl = {}       
provided = []   
required = [] 
stack = []
in_legend = False
in_skin = False
for i, raw in enumerate(open(PUML, encoding="utf-8").read().split("\n"), 1):
    s = raw.strip()
    if in_skin:
        if s == "}":
            in_skin = False
        continue
    if s.startswith("skinparam") and s.endswith("{"):
        in_skin = True
        continue
    if not s or s.startswith("'") or s.startswith(("@startuml", "@enduml", "title", "skinparam")):
        continue
    if s == "legend right":
        in_legend = True
        continue
    if s == "endlegend":
        in_legend = False
        continue
    if in_legend:
        continue
    m = re.match(r'^(rectangle|package)\s+"([^"]+)"\s*(?:<<(\w+)>>)?\s*\{$', s)
    if m:
        stack.append((m.group(1), m.group(2), m.group(3)))
        continue
    if s == "}":
        if stack:
            stack.pop()
        else:
            problem(f"line {i}: closing brace without opening")
        continue
    if s.startswith(("component ", "database ", "interface ", "actor ")) and re.match(r"^\w+\s+\"", s) and "{" in s:
        problem(f"line {i}: unexpected block declaration: {s}")
        continue
    m = DECL.match(raw)
    if m:
        kind, label, stereo, ident = m.groups()
        inside = any(k == "rectangle" and st == "boundary" for k, _, st in stack)
        package = next((n for k, n, _ in reversed(stack) if k == "package"), None)
        if ident in decl:
            problem(f"line {i}: {ident} declared twice")
        decl[ident] = {"kind": kind, "label": label, "stereo": stereo, "inside": inside, "package": package}
        continue
    m = PROVIDED.match(s)
    if m:
        provided.append((m.group(1), m.group(2)))
        continue
    m = REQUIRED.match(s)
    if m:
        required.append((m.group(1), m.group(2)))
        continue
if stack:
    problem("unclosed rectangle or package")

components = {k: v for k, v in decl.items() if v["kind"] in ("component", "database")}
interfaces = {k: v for k, v in decl.items() if v["kind"] == "interface"}
actors = {k: v for k, v in decl.items() if v["kind"] == "actor"}
externals = {k for k, v in components.items() if v["stereo"] == "external"}
internal = {k for k in components if k not in externals}

# ------------------------------------------------------------------ 1. межа системи
for k in internal:
    if not components[k]["inside"]:
        problem(f"boundary: {k} must be inside the system boundary")
    if components[k]["package"] is None:
        problem(f"boundary: {k} is not placed in a layer package")
    elif components[k]["package"] not in LAYERS:
        problem(f"boundary: {k} is in unknown package '{components[k]['package']}'")
for k in externals:
    if components[k]["inside"]:
        problem(f"boundary: external system {k} is drawn inside the system boundary")
for k in actors:
    if actors[k]["inside"]:
        problem(f"boundary: actor {k} is drawn inside the system boundary")
ext_ifaces = {i for c, i in provided if c in externals}
for k in interfaces:
    if k in ext_ifaces and interfaces[k]["inside"]:
        problem(f"boundary: interface {k} of an external system is inside the boundary")
    if k not in ext_ifaces and not interfaces[k]["inside"]:
        problem(f"boundary: own interface {k} is outside the boundary")

providers = {}
for c, i in provided:
    if c not in components:
        problem(f"provided: unknown component {c}")
    if i not in interfaces:
        problem(f"provided: unknown interface {i}")
    providers.setdefault(i, []).append(c)
consumers = {}
for c, i in required:
    if c not in components:
        problem(f"required: unknown component {c}")
    if i not in interfaces:
        problem(f"required: unknown interface {i}")
    consumers.setdefault(i, []).append(c)
for i in interfaces:
    p = providers.get(i, [])
    if len(p) != 1:
        problem(f"interface {i}: has {len(p)} providers, expected exactly 1")
    if not consumers.get(i):
        problem(f"interface {i}: nobody requires it")
for c in components:
    if not any(x == c for x, _ in provided) and not any(x == c for x, _ in required):
        problem(f"component {c}: has no provided or required interface")
for c, i in required:
    if providers.get(i) and c in providers[i]:
        problem(f"component {c} requires its own interface {i}")
if len(set(required)) != len(required):
    problem("duplicated required edge")

def layer(c):
    return LAYERS.get(components[c]["package"]) if c in components else None


deps = {}
for c, i in required:
    for p in providers.get(i, []):
        if c not in components or p not in components:
            continue
        deps.setdefault(c, set()).add(p)
        if p in externals:
            if c not in EXTERNAL_CLIENTS:
                problem(f"layers: {c} must not call external system {p}")
            continue
        lc, lp = layer(c), layer(p)
        if lc is None or lp is None:
            continue
        if lc == lp:
            if (c, i) not in SERVICE_LINKS:
                problem(f"layers: unexpected dependency inside one layer: {c} -> {i} ({p})")
        elif lp != lc + 1:
            problem(f"layers: {c} (layer {lc}) depends on {p} (layer {lp}) through {i}, only the next layer below is allowed")
for link in SERVICE_LINKS:
    if link not in set(required):
        problem(f"layers: expected dependency {link[0]} requires {link[1]} is missing")


def has_cycle():
    color = {}

    def visit(n):
        color[n] = 1
        for m in deps.get(n, ()):
            if color.get(m) == 1:
                return True
            if color.get(m) is None and visit(m):
                return True
        color[n] = 2
        return False

    return any(color.get(n) is None and visit(n) for n in list(deps))


if has_cycle():
    problem("layers: dependency cycle between components")

er_entities = None
for rel in ("../lab1", "../../lab1"):
    f = os.path.normpath(os.path.join(BASE, rel, "er-model.mmd"))
    if os.path.exists(f):
        text = open(f, encoding="utf-8").read()
        er_entities = set(re.findall(r"^\s{4}([A-Z_]+)\s*\{", text, re.M))
        break
if er_entities is not None:
    if er_entities != set(ENTITY_OWNER):
        problem(f"data: entities in er-model.mmd {sorted(er_entities)} differ from the owners table {sorted(ENTITY_OWNER)}")
for ent, repo in ENTITY_OWNER.items():
    if repo not in components:
        problem(f"data: repository {repo} (owner of {ent}) is not in the diagram")

lab3_text = None
for rel in ("../lab3", "../../lab3", "../lab3/diagrams"):
    folder = os.path.normpath(os.path.join(BASE, rel))
    files = glob.glob(os.path.join(folder, "*.mmd"))
    if files:
        lab3_text = "\n".join(open(f, encoding="utf-8").read() for f in sorted(files))
        break
spec = open(SPEC, encoding="utf-8").read() if os.path.exists(SPEC) else None
for op, (iface, prov) in LAB3_OPS.items():
    if iface not in interfaces:
        problem(f"lab3: interface {iface} for operation {op} is not in the diagram")
    elif providers.get(iface) != [prov]:
        problem(f"lab3: operation {op} must be provided by {prov} through {iface}, found {providers.get(iface)}")
    if lab3_text is not None and not re.search(r"\b%s\(" % re.escape(op), lab3_text):
        problem(f"lab3: operation {op} is not found in the sequence diagrams")
    if spec is not None:
        rows = [l for l in spec.split("\n") if l.startswith("|") and f"`{iface}`" in l]
        if not any(re.search(r"\b%s\(" % re.escape(op), l) for l in rows):
            problem(f"spec: operation {op}() is not listed in the row of {iface}")

if spec is None:
    problem("spec.md not found")
else:
    for name in LAB4_MESSAGES:
        if not re.search(r"`%s\b" % re.escape(name), spec):
            problem(f"spec: lab4 message {name} is not described")
    for ident in list(components) + list(interfaces):
        if ident not in spec:
            problem(f"spec: {ident} is not mentioned")
    for prefix, rng in (("FR-", range(1, 14)), ("NFR-", range(1, 12))):
        for n in rng:
            if f"{prefix}{n:02d}" not in spec:
                problem(f"spec: {prefix}{n:02d} is not traced")
    for n in range(1, 9):
        if not re.search(r"\bUC%d\b" % n, spec):
            problem(f"spec: UC{n} is not traced")
    for ent in ENTITY_OWNER:
        if f"`{ent}`" not in spec:
            problem(f"spec: entity {ent} is not mentioned")
    if "component-diagram.png" not in spec:
        problem("spec: the rendered diagram is not embedded")

def allowed(ch):
    o = ord(ch)
    return ch in "\n\t" or 0x20 <= o <= 0x7E or 0x0400 <= o <= 0x04FF


bad = []
for name in sorted(os.listdir(BASE)):
    if name.endswith((".md", ".puml", ".py")):
        for n, line in enumerate(open(os.path.join(BASE, name), encoding="utf-8").read().split("\n"), 1):
            for ch in line:
                if not allowed(ch):
                    bad.append(f"{name}:{n}: U+{ord(ch):04X}")
                    break
for b in bad:
    problem("characters: " + b)

by_layer = {}
for c in internal:
    by_layer.setdefault(components[c]["package"], []).append(c)
print(os.path.basename(PUML))
print(f"components: {len(components)} ({len(internal)} inside the boundary, {len(externals)} external), "
      f"actors: {len(actors)}")
for name in LAYERS:
    print(f"  {name}: {len(by_layer.get(name, []))}")
print(f"interfaces: {len(interfaces)}, provided edges: {len(provided)}, required edges: {len(required)}")
print(f"service-to-service dependencies: {len(SERVICE_LINKS)}, external calls: "
      f"{sum(1 for c, i in required if any(p in externals for p in providers.get(i, [])))}")
print(f"entities owned by repositories: {len(ENTITY_OWNER)}"
      + ("" if er_entities is not None else " (lab1 not found next to lab5, cross-check skipped)"))
print(f"lab3 operations checked: {len(LAB3_OPS)}" + ("" if lab3_text is not None else " (lab3 not found, cross-check skipped)"))
print(f"lab4 messages checked: {len(LAB4_MESSAGES)}")

if problems:
    print("PROBLEMS:")
    for p in problems:
        print("  - " + p)
    sys.exit(1)
print("OK")
