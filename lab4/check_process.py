"""Перевірка activity-діаграми процесу UC6 (process-activity.puml).

Що перевіряється:
  1. структура: кожне розгалуження має гілки "так" і "ні", fork має не менше двох гілок і join,
     після завершального вузла немає кроків, кожен шлях закінчується вузлом stop;
  2. повідомлення: кожне надсилання (":text>") має приймання (":text<") в іншій доріжці;
  3. таймаути: перед прийманням відповіді стоїть вузол "Спливло ... без ...?", а гілка "так" завершує процес;
  4. сценарії S1 - S6 з lab2 і додаткові шляхи X1 - X6: для кожного задано відповіді в ромбах,
     очікуваний кінець, причини відмови і порядок повідомлень;
  5. покриття: усі кроки і всі гілки ромбів досягаються хоча б одним сценарієм;
  6. звірка з lab3: назви повідомлень процесу є серед повідомлень sequence-діаграм
     (якщо папка lab3 лежить поруч).

Запуск: python3 check_process.py [шлях до .puml]
"""
import glob
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PUML = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "process-activity.puml")

LANES = ["Бібліотекар", "Екран видачі", "Сервіс каталогу", "Сервіс видачі"]
REASONS = [
    "несплачений штраф",
    "прострочена книга",
    "досягнуто ліміт видач",
    "немає вільних примірників у цій філії",
    "примірники заброньовані",
]
# повідомлення, яких немає в lab3 під такою назвою (див. розбіжності в spec.md)
LAB3_ALIASES = {"offerReservation": "пропонує забронювати"}
NEW_IN_LAB4 = {"loanRejected"}
# яке таймаутне рішення має стояти перед прийманням відповіді
GUARDS = {
    "books": "Спливло 10 с без books?",
    "eligibilityResult": "Спливло 10 с без eligibilityResult?",
    "confirmLoan": "Спливло 15 хв без confirmLoan?",
    "loanCreated": "Спливло 10 с без відповіді на issueLoan?",
    "loanRejected": "Спливло 10 с без відповіді на issueLoan?",
}

problems = []


def problem(text):
    if text not in problems:
        problems.append(text)


# ---------------------------------------------------------------- розбір .puml
class Act:
    def __init__(self, text, kind, lane, line):
        self.text, self.kind, self.lane, self.line = text, kind, lane, line

    @property
    def name(self):
        m = re.match(r"(\w+)", self.text)
        return m.group(1) if m else self.text


class Stop:
    def __init__(self, lane, line):
        self.lane, self.line = lane, line


class If:
    def __init__(self, cond, lane, line):
        self.cond, self.lane, self.line = cond, lane, line
        self.then_b, self.else_b, self.parent = [], None, None


class Fork:
    def __init__(self, lane, line):
        self.lane, self.line = lane, line
        self.branches, self.parent = [[]], None


def parse(path):
    root, cur, stack = [], None, []
    cur = root
    lane, declared, started = None, [], False
    in_legend = False
    for i, raw in enumerate(open(path, encoding="utf-8").read().split("\n"), 1):
        s = raw.strip()
        if not s or s.startswith(("@startuml", "@enduml", "title", "skinparam", "note ")):
            continue
        if s == "legend right":
            in_legend = True
            continue
        if s == "endlegend":
            in_legend = False
            continue
        if in_legend:
            continue
        m = re.match(r"^\|(?:#\w+\|)?([^|]+)\|$", s)
        if m:
            lane = m.group(1)
            if not started and lane not in declared:
                declared.append(lane)
            continue
        if s == "start":
            started = True
            continue
        if s == "stop":
            cur.append(Stop(lane, i))
            continue
        m = re.match(r"^if \((.+)\) then \((.+)\)$", s)
        if m:
            node = If(m.group(1), lane, i)
            node.parent = cur
            cur.append(node)
            stack.append(node)
            cur = node.then_b
            if m.group(2) != "так":
                problem(f"line {i}: first branch of '{m.group(1)}' is '{m.group(2)}', expected 'так'")
            continue
        m = re.match(r"^else \((.+)\)$", s)
        if m:
            if not stack or not isinstance(stack[-1], If):
                problem(f"line {i}: else outside if")
                continue
            node = stack[-1]
            node.else_b = []
            cur = node.else_b
            if m.group(1) != "ні":
                problem(f"line {i}: else branch of '{node.cond}' is '{m.group(1)}', expected 'ні'")
            continue
        if s == "endif":
            if not stack or not isinstance(stack[-1], If):
                problem(f"line {i}: endif without if")
                continue
            node = stack.pop()
            if node.else_b is None:
                problem(f"line {node.line}: decision '{node.cond}' has no else branch")
            cur = node.parent
            continue
        if s == "fork":
            node = Fork(lane, i)
            node.parent = cur
            cur.append(node)
            stack.append(node)
            cur = node.branches[0]
            continue
        if s == "fork again":
            if not stack or not isinstance(stack[-1], Fork):
                problem(f"line {i}: 'fork again' outside fork")
                continue
            stack[-1].branches.append([])
            cur = stack[-1].branches[-1]
            continue
        if s == "end fork":
            if not stack or not isinstance(stack[-1], Fork):
                problem(f"line {i}: 'end fork' without fork")
                continue
            node = stack.pop()
            if len(node.branches) < 2:
                problem(f"line {node.line}: fork has {len(node.branches)} branch (need 2 or more)")
            cur = node.parent
            continue
        m = re.match(r"^:(.+?)([;<>])$", s)
        if m:
            kind = {";": "act", ">": "send", "<": "recv"}[m.group(2)]
            cur.append(Act(m.group(1), kind, lane, i))
            continue
        problem(f"line {i}: unrecognized line: {s}")
    if stack:
        problem("unclosed construct: " + ", ".join(type(n).__name__ + f"@{n.line}" for n in stack))
    return root, declared


# ---------------------------------------------------------- структурні перевірки
def terminates(block):
    """True, якщо блок завершується stop на кожному шляху. Шукає недосяжні кроки."""
    done = False
    for n in block:
        if done:
            problem(f"line {n.line}: unreachable statement after a terminating one")
            continue
        if isinstance(n, Stop):
            done = True
        elif isinstance(n, If):
            t = terminates(n.then_b)
            e = terminates(n.else_b) if n.else_b is not None else False
            if t and e:
                done = True
        elif isinstance(n, Fork):
            for b in n.branches:
                if terminates(b):
                    problem(f"line {n.line}: stop inside a fork branch (join would never be reached)")
    return done


def walk_nodes(block):
    for n in block:
        yield n
        if isinstance(n, If):
            yield from walk_nodes(n.then_b)
            if n.else_b is not None:
                yield from walk_nodes(n.else_b)
        elif isinstance(n, Fork):
            for b in n.branches:
                yield from walk_nodes(b)


# ------------------------------------------------------------ виконання сценаріїв
class Run:
    def __init__(self):
        self.actions, self.sends, self.visited, self.branches = [], [], set(), set()
        self.passed_timeouts, self.end, self.last = set(), None, None
        self.errors = []


def execute(block, env, run, used):
    for n in block:
        if isinstance(n, Act):
            run.visited.add(id(n))
            run.actions.append(n)
            run.last = n
            if n.kind == "send":
                run.sends.append(n.name)
            if n.kind == "recv":
                guard = GUARDS.get(n.name)
                if guard and guard not in run.passed_timeouts:
                    run.errors.append(f"reply {n.name}: no timeout decision before it is accepted")
        elif isinstance(n, Stop):
            run.visited.add(id(n))
            run.end = run.last
            return True
        elif isinstance(n, If):
            run.visited.add(id(n))
            if n.cond not in env:
                run.errors.append(f"no answer given for decision '{n.cond}'")
                return True
            used.add(n.cond)
            ans = env[n.cond]
            run.branches.add((id(n), ans))
            if n.cond.startswith("Спливло") and ans == "ні":
                run.passed_timeouts.add(n.cond)
            branch = n.then_b if ans == "так" else (n.else_b or [])
            if execute(branch, env, run, used):
                return True
        elif isinstance(n, Fork):
            run.visited.add(id(n))
            for b in n.branches:
                if execute(b, env, run, used):
                    return True
    return False


HAPPY = {
    "Спливло 10 с без books?": "ні",
    "books порожній?": "ні",
    "unpaidFines не порожній?": "ні",
    "overdueLoans не порожній?": "ні",
    "openLoansCount = 5?": "ні",
    "У філії є вільний примірник?": "так",
    "Є власна активна бронь?": "ні",
    "freeTotal не більше othersActive?": "ні",
    "Спливло 10 с без eligibilityResult?": "ні",
    "allowed = true?": "так",
    "Спливло 15 хв без confirmLoan?": "ні",
    "У примірника вже є відкрита видача?": "ні",
    "Є активна бронь читача на цю книгу?": "ні",
    "Спливло 10 с без відповіді на issueLoan?": "ні",
    "Прийшла loanCreated?": "так",
}
DENIED = {"allowed = true?": "ні", "canReserve = true?": "ні"}

MAIN = ["searchBook", "findBooks", "books", "selectBook", "selectReader",
        "checkLoanEligibility", "eligibilityResult"]
ISSUE = ["confirmLoan", "issueLoan", "loanCreated"]
SCENARIOS = [
    # (назва, зміни до HAPPY, очікуваний кінець, причини, повідомлення, посилання на діаграму lab3)
    ("S1 success", {}, "Бачить дату повернення 19.02.2027", [], MAIN + ISSUE, "s1"),
    ("S2 own reservation", {"Є власна активна бронь?": "так", "Є активна бронь читача на цю книгу?": "так"},
     "Бачить дату повернення 19.02.2027", [], MAIN + ISSUE, "s2"),
    ("S3 fine", dict(DENIED, **{"unpaidFines не порожній?": "так"}),
     "Видачу відхилено, Loan не створено (FR-13)", ["несплачений штраф"], MAIN, "s3"),
    ("S3 overdue", dict(DENIED, **{"overdueLoans не порожній?": "так"}),
     "Видачу відхилено, Loan не створено (FR-13)", ["прострочена книга"], MAIN, "s3"),
    ("S3 limit", dict(DENIED, **{"openLoansCount = 5?": "так"}),
     "Видачу відхилено, Loan не створено (FR-13)", ["досягнуто ліміт видач"], MAIN, "s3"),
    ("S4 fine and limit", dict(DENIED, **{"unpaidFines не порожній?": "так", "openLoansCount = 5?": "так"}),
     "Видачу відхилено, Loan не створено (FR-13)", ["несплачений штраф", "досягнуто ліміт видач"], MAIN, "s4"),
    ("S5 no free copies, UC2", {"У філії є вільний примірник?": "ні", "allowed = true?": "ні",
                                "canReserve = true?": "так", "Бібліотекар вирішив забронювати?": "так"},
     "Переходить до UC2", ["немає вільних примірників у цій філії"], MAIN + ["offerReservation"], "s5"),
    ("S5 no free copies, declined", {"У філії є вільний примірник?": "ні", "allowed = true?": "ні",
                                     "canReserve = true?": "так", "Бібліотекар вирішив забронювати?": "ні"},
     "Закриває пропозицію, нічого не змінено (FR-13)", ["немає вільних примірників у цій філії"],
     MAIN + ["offerReservation"], "s5"),
    ("S6 reserved by other", {"freeTotal не більше othersActive?": "так", "allowed = true?": "ні",
                              "canReserve = true?": "так", "Бібліотекар вирішив забронювати?": "так"},
     "Переходить до UC2", ["примірники заброньовані"], MAIN + ["offerReservation"], "s6"),
    ("X1 catalog timeout", {"Спливло 10 с без books?": "так"}, "Каталог не відповідає", [],
     ["searchBook", "findBooks"], None),
    ("X2 empty search", {"books порожній?": "так"}, "Нічого не знайдено", [],
     ["searchBook", "findBooks", "books"], None),
    ("X3 eligibility timeout", {"Спливло 10 с без eligibilityResult?": "так"},
     "Перевірка не виконана, спробуйте ще раз", [],
     ["searchBook", "findBooks", "books", "selectBook", "selectReader", "checkLoanEligibility"], None),
    ("X4 librarian idle", {"Спливло 15 хв без confirmLoan?": "так"}, "Завершує сеанс, видачу не створено (NFR-05)", [],
     MAIN, None),
    ("X5 copy taken (conflict)", {"У примірника вже є відкрита видача?": "так", "Прийшла loanCreated?": "ні"},
     "Примірник уже видано, оберіть інший", [], MAIN + ["confirmLoan", "issueLoan", "loanRejected"], None),
    ("X6 issueLoan timeout", {"Спливло 10 с без відповіді на issueLoan?": "так"},
     "Результат невідомий, перевірте видачі читача", [], MAIN + ["confirmLoan", "issueLoan"], None),
]


def reasons_of(run):
    out = []
    for a in run.actions:
        m = re.match(r'addReason\("(.+)"\)', a.text)
        if m:
            out.append(m.group(1))
    return out


# --------------------------------------------------------------- звірка з lab3
def lab3_sequences():
    for rel in ("../lab3", "../../lab3", "../lab3/diagrams"):
        folder = os.path.normpath(os.path.join(BASE, rel))
        files = sorted(glob.glob(os.path.join(folder, "*.mmd")) + glob.glob(os.path.join(folder, "diagrams", "*.mmd")))
        if files:
            break
    else:
        return None, None
    seqs = {}
    for f in files:
        key = os.path.basename(f)[:2]
        labels = []
        for line in open(f, encoding="utf-8"):
            m = re.match(r"^\s*\w+\s*-{1,2}>>[+-]?\w+\s*:\s*(.+)$", line)
            if m:
                labels.append(m.group(1).strip())
        seqs[key] = labels
    return folder, seqs


def label_matches(label, name):
    if name in LAB3_ALIASES:
        return LAB3_ALIASES[name] in label
    return re.match(r"%s\b" % re.escape(name), label) is not None


def is_subsequence(names, labels):
    pos = 0
    for n in names:
        while pos < len(labels) and not label_matches(labels[pos], n):
            pos += 1
        if pos == len(labels):
            return False
        pos += 1
    return True


# ---------------------------------------------------------------------- main
def main():
    print(os.path.basename(PUML))
    root, declared = parse(PUML)
    if declared != LANES:
        problem(f"lanes {declared} differ from expected {LANES}")
    if not terminates(root):
        problem("not every path ends with a stop node")

    nodes = list(walk_nodes(root))
    acts = [n for n in nodes if isinstance(n, Act)]
    ifs = [n for n in nodes if isinstance(n, If)]
    forks = [n for n in nodes if isinstance(n, Fork)]
    stops = [n for n in nodes if isinstance(n, Stop)]
    for n in acts + ifs + forks + stops:
        if n.lane not in LANES:
            problem(f"line {n.line}: lane '{n.lane}' is not declared")
    print(f"nodes: {len(acts)} actions, {len(ifs)} decisions, {len(forks)} fork(s) "
          f"({', '.join(str(len(f.branches)) for f in forks)} branches), {len(stops)} final nodes, {len(declared)} lanes")
    if not ifs:
        problem("no decisions in the process")
    if not forks:
        problem("no parallel branches (fork/join) in the process")

    # повідомлення
    sends = {}
    recvs = {}
    for a in acts:
        if a.kind == "send":
            sends.setdefault(a.name, []).append(a)
        elif a.kind == "recv":
            recvs.setdefault(a.name, []).append(a)
    print("messages:")
    order = []
    for a in acts:
        if a.kind == "send" and a.name not in order:
            order.append(a.name)
    for name in order:
        s, r = sends[name], recvs.get(name, [])
        if not r:
            problem(f"message {name}: sent but never accepted")
            continue
        lanes_r = {x.lane for x in r}
        for x in s:
            if x.lane in lanes_r:
                problem(f"message {name}: sender and receiver are in the same lane '{x.lane}'")
        guard = GUARDS.get(name)
        print(f"  {name:22s} {s[0].lane} -> {r[0].lane} | timeout guard: {guard or '-'}")
    for name in recvs:
        if name not in sends:
            problem(f"message {name}: accepted but never sent")
    # таймаутні рішення мають завершувати процес гілкою "так"
    for d in ifs:
        if d.cond.startswith("Спливло") and not terminates(d.then_b):
            problem(f"line {d.line}: timeout branch of '{d.cond}' does not finish the process")
    for g in set(GUARDS.values()):
        if g not in {d.cond for d in ifs}:
            problem(f"expected timeout decision is missing: {g}")

    # причини відмови
    texts = re.findall(r'addReason\("(.+?)"\)', open(PUML, encoding="utf-8").read())
    if set(texts) != set(REASONS):
        problem(f"reason texts {sorted(set(texts))} differ from lab2 {sorted(REASONS)}")

    # сценарії
    conds = {d.cond for d in ifs}
    folder, seqs = lab3_sequences()
    print("scenarios:")
    all_visited, all_branches = set(), set()
    for name, change, end, reasons, msgs, lab3 in SCENARIOS:
        env = dict(HAPPY)
        env.update(change)
        for k in env:
            if k not in conds:
                problem(f"scenario {name}: unknown decision '{k}'")
        run, used = Run(), set()
        done = execute(root, env, run, used)
        errs = list(run.errors)
        if not done or run.end is None:
            errs.append("path does not end with stop")
        elif end not in run.end.text:
            errs.append(f"path ends with '{run.end.text}' instead of '{end}'")
        if reasons_of(run) != reasons:
            errs.append(f"reasons {reasons_of(run)} instead of {reasons}")
        if run.sends != msgs:
            errs.append(f"messages {run.sends} instead of {msgs}")
        if lab3 and seqs is not None:
            if lab3 not in seqs:
                errs.append(f"no lab3 diagram for {lab3}")
            elif not is_subsequence(run.sends, seqs[lab3]):
                errs.append(f"message order differs from lab3 diagram {lab3}")
        for e in errs:
            problem(f"scenario {name}: {e}")
        all_visited |= run.visited
        all_branches |= run.branches
        print(f"  {name:28s} steps: {len(run.actions):2d} | reasons: {len(reasons_of(run))} | "
              f"{'OK' if not errs else 'FAIL'}")

    total = len(acts) + len(ifs) + len(forks) + len(stops)
    seen = len(all_visited)
    print(f"coverage: {seen}/{total} nodes, {len(all_branches)}/{2 * len(ifs)} decision branches")
    for n in acts + ifs + forks + stops:
        if id(n) not in all_visited:
            problem(f"node at line {n.line} is not reached by any scenario")
    for d in ifs:
        for ans in ("так", "ні"):
            if (id(d), ans) not in all_branches:
                problem(f"branch '{ans}' of decision '{d.cond}' (line {d.line}) is not covered by any scenario")

    # звірка імен повідомлень з lab3
    if seqs is None:
        print("lab3: folder with .mmd files not found next to lab4, cross-check skipped")
    else:
        all_labels = [l for v in seqs.values() for l in v]
        extra = []
        for name in order:
            if not any(label_matches(l, name) for l in all_labels):
                extra.append(name)
        print(f"lab3 cross-check ({len(seqs)} diagrams): messages not found in lab3: {extra or 'none'}")
        for name in extra:
            if name not in NEW_IN_LAB4:
                problem(f"message {name} is neither in lab3 nor listed as new in lab4")

    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  - " + p)
        sys.exit(1)
    print("OK")


if __name__ == "__main__":
    main()
