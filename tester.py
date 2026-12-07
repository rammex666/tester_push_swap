#!/usr/bin/env python3
"""
Testeur visuel pour push_swap (+ checker bonus).

  python3 tester/tester.py                 # batterie complete
  python3 tester/tester.py -n 50           # 50 runs par taille
  python3 tester/tester.py --only 100      # une seule section
  python3 tester/tester.py visu 5 3 8 1 2  # animation des piles
  python3 tester/tester.py visu -r 20      # animation sur 20 nombres aleatoires
  python3 tester/tester.py visu -r 10 --step   # pas a pas (Entree)
"""
import argparse
import os
import random
import shutil
import subprocess
import sys
import time

# --------------------------------------------------------------------------- #
#  Couleurs                                                                    #
# --------------------------------------------------------------------------- #
USE_COLOR = sys.stdout.isatty() and os.environ.get("NO_COLOR") is None


def c(code, s):
    return f"\033[{code}m{s}\033[0m" if USE_COLOR else str(s)


def green(s): return c("32;1", s)
def red(s): return c("31;1", s)
def yellow(s): return c("33;1", s)
def cyan(s): return c("36;1", s)
def dim(s): return c("2", s)
def bold(s): return c("1", s)


OK_MARK = green("✔")
KO_MARK = red("✘")
WARN_MARK = yellow("!")

TIMEOUT = 3
OPS = ("sa", "sb", "ss", "pa", "pb", "ra", "rb", "rr", "rra", "rrb", "rrr")
THRESHOLDS = {100: (700, 1500, 2000), 500: (5500, 8000, 12000)}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# --------------------------------------------------------------------------- #
#  Simulation                                                                  #
# --------------------------------------------------------------------------- #
def apply(op, a, b):
    def swap(s):
        if len(s) > 1:
            s[0], s[1] = s[1], s[0]

    def rot(s):
        if len(s) > 1:
            s.append(s.pop(0))

    def rrot(s):
        if len(s) > 1:
            s.insert(0, s.pop())

    if op in ("sa", "ss"):
        swap(a)
    if op in ("sb", "ss"):
        swap(b)
    if op == "pa" and b:
        a.insert(0, b.pop(0))
    if op == "pb" and a:
        b.insert(0, a.pop(0))
    if op in ("ra", "rr"):
        rot(a)
    if op in ("rb", "rr"):
        rot(b)
    if op in ("rra", "rrr"):
        rrot(a)
    if op in ("rrb", "rrr"):
        rrot(b)


def parse_ops(out):
    """Renvoie (liste_ops, erreur_ou_None)."""
    if out == "":
        return [], None
    if not out.endswith("\n"):
        return None, "la sortie ne finit pas par '\\n'"
    lines = out[:-1].split("\n")
    for i, line in enumerate(lines, 1):
        if line not in OPS:
            return None, f"ligne {i} invalide : {line!r}"
    return lines, None


def simulate(nums, ops):
    """Renvoie (ok, diagnostic)."""
    a, b = list(nums), []
    for op in ops:
        apply(op, a, b)
    if b:
        return False, f"pile b non vide a la fin ({len(b)} element(s))"
    for i in range(len(a) - 1):
        if a[i] > a[i + 1]:
            return False, (f"pile a non triee : position {i} -> "
                           f"{a[i]} > {a[i + 1]}")
    return True, "pile a triee, pile b vide"


# --------------------------------------------------------------------------- #
#  Execution                                                                   #
# --------------------------------------------------------------------------- #
class Run:
    def __init__(self, cmd, stdin=None):
        self.timeout = False
        self.crash = None
        self.out = self.err = ""
        self.code = None
        try:
            p = subprocess.run(cmd, input=stdin, capture_output=True,
                               text=True, timeout=TIMEOUT)
            self.out, self.err, self.code = p.stdout, p.stderr, p.returncode
            if p.returncode < 0:
                self.crash = signal_name(-p.returncode)
        except subprocess.TimeoutExpired:
            self.timeout = True

    def problem(self):
        if self.timeout:
            return f"TIMEOUT > {TIMEOUT}s (boucle infinie ?)"
        if self.crash:
            return f"CRASH ({self.crash})"
        return None


def signal_name(sig):
    import signal
    try:
        return signal.Signals(sig).name
    except ValueError:
        return f"signal {sig}"


def fmt_args(args, limit=60):
    s = " ".join(repr(a) if (a == "" or " " in a) else a for a in args)
    return s if len(s) <= limit else s[:limit] + dim(" ...")


class Stats:
    def __init__(self):
        self.ok = 0
        self.ko = 0
        self.fails = []

    def add(self, good, label=None, detail=None, args=None):
        if good:
            self.ok += 1
        else:
            self.ko += 1
            self.fails.append((label, detail, args))


def section(title):
    width = min(shutil.get_terminal_size().columns, 78)
    print()
    print(cyan("━" * width))
    print(cyan(f"  {title}"))
    print(cyan("━" * width))


def line(mark, label, detail=""):
    print(f"  {mark} {label:<44} {detail}")


# --------------------------------------------------------------------------- #
#  Tests push_swap                                                             #
# --------------------------------------------------------------------------- #
PS_ERRORS = [
    ["1", "a"], ["3", "2", "one", "0"], ["1", "1"], ["5", "3", "5"],
    ["2147483648"], ["-2147483649"], ["99999999999999999999"],
    [""], ["", "1"], ["-"], ["+"], ["--1"], ["1-2"], ["1", "2", "3a"],
    ["--simple", "3", "2", "3"], ["--adaptive", "0", "one", "2", "3"],
    ["--nimporte", "3", "2"],
]


def test_ps_errors(ps, st):
    section("push_swap : gestion d'erreurs  (attendu : \"Error\\n\" sur stderr)")
    for args in PS_ERRORS:
        r = Run([ps] + args)
        label = fmt_args(args, 42)
        pb = r.problem()
        if pb:
            line(KO_MARK, label, red(pb))
            st.add(False, label, pb, args)
        elif r.err == "Error\n" and r.out == "":
            line(OK_MARK, label, dim("Error"))
            st.add(True)
        else:
            why = []
            if r.err != "Error\n":
                why.append(f"stderr={r.err[:30]!r}")
            if r.out:
                why.append(f"stdout={r.out[:30]!r}")
            line(KO_MARK, label, red(", ".join(why)))
            st.add(False, label, ", ".join(why), args)


def check_sort(ps, args, nums):
    """Lance push_swap, valide la sortie. Renvoie (ok, nb_ops, detail)."""
    r = Run([ps] + args)
    pb = r.problem()
    if pb:
        return False, None, pb
    if r.err:
        return False, None, f"stderr non vide : {r.err[:40]!r}"
    ops, err = parse_ops(r.out)
    if err:
        return False, None, err
    ok, diag = simulate(nums, ops)
    return ok, len(ops), diag


def test_ps_edge(ps, st):
    section("push_swap : cas limites")
    r = Run([ps])
    good = r.out == "" and r.err == "" and not r.problem()
    line(OK_MARK if good else KO_MARK, "(aucun argument)",
         dim("rien affiche") if good else red(
             r.problem() or f"stdout={r.out!r} stderr={r.err!r}"))
    st.add(good, "(aucun argument)", "doit ne rien afficher", [])

    cases = [
        ["42"], ["1", "2"], ["1", "2", "3", "4", "5"],
        ["0", "1", "2"], ["-2147483648", "2147483647"],
        ["0"], ["-5", "-3", "0", "7"],
    ]
    for args in cases:
        nums = [int(x) for x in args]
        ok, n, diag = check_sort(ps, args, nums)
        label = fmt_args(args, 42) + dim("  (deja trie)")
        if ok and n == 0:
            line(OK_MARK, label, dim("0 op"))
        elif ok:
            line(WARN_MARK, label, yellow(f"{n} ops (devrait etre 0)"))
        else:
            line(KO_MARK, label, red(diag))
        st.add(ok and n == 0, label, diag if not ok else f"{n} ops", args)

    for args in (["2", "1"], ["2147483647", "-2147483648"], ["0", "-1"]):
        nums = [int(x) for x in args]
        ok, n, diag = check_sort(ps, args, nums)
        line(OK_MARK if ok else KO_MARK, fmt_args(args, 42),
             dim(f"{n} op(s)") if ok else red(diag))
        st.add(ok, fmt_args(args), diag, args)

    args = ["3 2 1"]
    ok, n, diag = check_sort(ps, args, [3, 2, 1])
    line(OK_MARK if ok else WARN_MARK, "'3 2 1'  (une seule chaine)",
         dim(f"{n} ops") if ok else yellow(f"non gere : {diag}"))


def test_ps_small(ps, st):
    section("push_swap : petites tailles (toutes permutations)")
    from itertools import permutations
    for size, limit in ((3, 3), (4, 12), (5, 12)):
        worst, total, fails = 0, 0, 0
        perms = list(permutations(range(1, size + 1)))
        for p in perms:
            args = [str(x) for x in p]
            ok, n, diag = check_sort(ps, args, list(p))
            if not ok:
                fails += 1
                st.add(False, f"taille {size}", diag, args)
                if fails == 1:
                    first = (args, diag)
                continue
            st.add(True)
            worst = max(worst, n)
            total += n
        good = len(perms) - fails
        label = f"{size} nombres  ({len(perms)} permutations)"
        if fails:
            line(KO_MARK, label, red(f"{fails} echec(s)  ex: "
                                     f"{' '.join(first[0])} -> {first[1]}"))
        else:
            mark = OK_MARK if worst <= limit else WARN_MARK
            col = dim if worst <= limit else yellow
            line(mark, label, col(f"max {worst} ops, moy "
                                  f"{total / max(good, 1):.1f}"
                                  f"  (conseil <= {limit})"))


def grade(size, n):
    if size not in THRESHOLDS:
        return dim("")
    exc, good, ok = THRESHOLDS[size]
    if n < exc:
        return green("EXCELLENT")
    if n < good:
        return cyan("BON")
    if n < ok:
        return yellow("PASSE")
    return red("ECHEC")


def bar(n, size):
    if size not in THRESHOLDS:
        return ""
    lim = THRESHOLDS[size][2]
    w = 24
    fill = min(w, int(n / lim * w))
    exc, good, _ = THRESHOLDS[size]
    col = green if n < exc else cyan if n < good else yellow if n < lim else red
    return col("█" * fill) + dim("░" * (w - fill))


def test_ps_random(ps, st, size, runs, flag=None):
    title = f"push_swap : {size} nombres aleatoires x{runs}"
    if flag:
        title += f"  [{flag}]"
    section(title)
    counts = []
    worst_args = None
    for i in range(runs):
        nums = random.sample(range(-100000, 100000), size)
        args = ([flag] if flag else []) + [str(x) for x in nums]
        ok, n, diag = check_sort(ps, args, nums)
        if not ok:
            st.add(False, f"{size} nombres", diag, args)
            print(f"  {KO_MARK} run {i + 1:>3}: {red(diag)}")
            save_fail(args)
            continue
        st.add(True)
        counts.append(n)
        if n == max(counts):
            worst_args = args
        if not sys.stdout.isatty():
            continue
        sys.stdout.write(f"\r  run {i + 1:>3}/{runs}  {n:>6} ops  "
                         f"{bar(n, size)} {grade(size, n)}      ")
        sys.stdout.flush()
    if sys.stdout.isatty():
        print("\r" + " " * 70 + "\r", end="")
    if not counts:
        line(KO_MARK, "aucun run valide")
        return
    mn, mx = min(counts), max(counts)
    avg = sum(counts) / len(counts)
    print(f"  min {mn:>6}   {bar(mn, size)} {grade(size, mn)}")
    print(f"  moy {avg:>6.0f}   {bar(avg, size)} {grade(size, avg)}")
    print(f"  max {mx:>6}   {bar(mx, size)} {grade(size, mx)}")
    if size in THRESHOLDS:
        exc, good, lim = THRESHOLDS[size]
        print(dim(f"  seuils : excellent < {exc}, bon < {good}, "
                  f"passe < {lim}"))
        if mx >= lim:
            st.add(False, f"{size} nombres", f"max {mx} >= {lim}", worst_args)
            save_fail(worst_args)


def save_fail(args):
    path = os.path.join(ROOT, "tester", "last_fail.txt")
    with open(path, "w") as f:
        f.write(" ".join(args) + "\n")


# --------------------------------------------------------------------------- #
#  Tests checker                                                               #
# --------------------------------------------------------------------------- #
def test_checker(ck, st):
    section("checker (bonus)")
    cases = [
        ([], "", "", "", "aucun argument -> rien"),
        (["3", "2", "1", "0"], "rra\npb\nsa\nrra\npa\n", "OK\n", "",
         "exemple du sujet -> OK"),
        (["3", "2", "1", "0"], "sa\nrra\npb\n", "KO\n", "",
         "exemple du sujet -> KO"),
        (["1", "2", "3"], "", "OK\n", "", "deja trie, aucune op -> OK"),
        (["1", "2"], "pb\n", "KO\n", "", "b non vide -> KO"),
        (["3", "2", "one", "0"], "", "", "Error\n", "argument invalide"),
        (["", "1"], "", "", "Error\n", "argument vide"),
        (["1", "1"], "", "", "Error\n", "doublon"),
        (["2147483648"], "", "", "Error\n", "depassement int"),
        (["2", "1"], "sa", "", "Error\n", "op sans '\\n'"),
        (["2", "1"], "sa\n\n", "", "Error\n", "ligne vide"),
        (["2", "1"], "sa \n", "", "Error\n", "espace en trop"),
        (["2", "1"], "SA\n", "", "Error\n", "majuscules"),
        (["2", "1"], "rrrr\n", "", "Error\n", "op inconnue"),
    ]
    for args, stdin, exp_out, exp_err, label in cases:
        r = Run([ck] + args, stdin)
        pb = r.problem()
        if pb:
            line(KO_MARK, label, red(pb))
            st.add(False, "checker " + label, pb, args)
            continue
        good = r.out == exp_out and r.err == exp_err
        got = (r.out or r.err).strip() or "(rien)"
        line(OK_MARK if good else KO_MARK, label,
             dim(got) if good else red(f"obtenu {got!r}, attendu "
                                       f"{(exp_out or exp_err).strip()!r}"))
        st.add(good, "checker " + label, f"obtenu {got!r}", args)


def test_ps_vs_checker(ps, ck, st, runs=5):
    section("push_swap | checker  (concordance)")
    for size in (3, 5, 100, 500):
        agree = 0
        for _ in range(runs):
            nums = random.sample(range(-100000, 100000), size)
            args = [str(x) for x in nums]
            r = Run([ps] + args)
            if r.problem():
                continue
            ops, err = parse_ops(r.out)
            mine = "KO"
            if not err:
                mine = "OK" if simulate(nums, ops)[0] else "KO"
            rc = Run([ck] + args, r.out)
            if rc.out.strip() == mine:
                agree += 1
        good = agree == runs
        line(OK_MARK if good else KO_MARK, f"{size} nombres",
             dim(f"{agree}/{runs} verdicts identiques") if good else
             red(f"{agree}/{runs} verdicts identiques"))
        st.add(good, f"concordance {size}", f"{agree}/{runs}", None)


# --------------------------------------------------------------------------- #
#  Visualiseur                                                                 #
# --------------------------------------------------------------------------- #
GRADIENT = [196, 202, 208, 214, 220, 226, 190, 154, 118, 82, 46, 47, 48, 49,
            50, 51, 45, 39, 33, 27, 21, 57, 93, 129, 165, 201]


def rank_map(nums):
    order = sorted(nums)
    return {v: i for i, v in enumerate(order)}


def render(a, b, ranks, n, op, step, total, counts, width):
    col_w = max(8, (width - 20) // 2)
    rows = max(len(a), len(b), 1)
    out = ["\033[H\033[2J" if USE_COLOR else ""]
    head = f" etape {step}/{total}"
    if op:
        head += f"   op : {bold(op)}"
    out.append(bold(head))
    out.append(dim(" " + "─" * (col_w * 2 + 10)))
    out.append(f" {bold('A'):<{col_w + 8}}   {bold('B')}")
    for i in range(rows):
        cells = []
        for s in (a, b):
            if i < len(s):
                r = ranks[s[i]]
                w = 1 + int(r / max(n - 1, 1) * (col_w - 9))
                color = GRADIENT[int(r / max(n, 1) * (len(GRADIENT) - 1))]
                blk = (f"\033[38;5;{color}m" + "▇" * w + "\033[0m"
                       if USE_COLOR else "#" * w)
                txt = f"{s[i]:>7} {blk}" + " " * (col_w - 8 - w)
            else:
                txt = " " * (col_w)
            cells.append(txt)
        out.append(f" {cells[0]}  │ {cells[1]}")
    out.append(dim(" " + "─" * (col_w * 2 + 10)))
    used = "  ".join(f"{k}:{v}" for k, v in counts.items() if v)
    out.append(dim(" " + (used or "aucune op")))
    print("\n".join(out))


def visu(ps, nums, delay, step_mode, ops_file):
    if ops_file:
        with open(ops_file) as f:
            raw = f.read()
    else:
        r = Run([ps] + [str(x) for x in nums])
        if r.problem():
            print(red(f"push_swap : {r.problem()}"))
            return 1
        if r.err:
            print(yellow(f"stderr de push_swap : {r.err.strip()!r}"))
        raw = r.out
    ops, err = parse_ops(raw)
    if err:
        print(red(f"Sortie invalide : {err}"))
        return 1
    a, b = list(nums), []
    ranks = rank_map(nums)
    n = len(nums)
    width = shutil.get_terminal_size().columns
    counts = {o: 0 for o in OPS}
    if delay is None:
        delay = max(0.005, min(0.4, 6 / max(len(ops), 1)))
    render(a, b, ranks, n, None, 0, len(ops), counts, width)
    try:
        for i, op in enumerate(ops, 1):
            if step_mode:
                input(dim(" [Entree] etape suivante, Ctrl+C pour quitter"))
            else:
                time.sleep(delay)
            apply(op, a, b)
            counts[op] += 1
            render(a, b, ranks, n, op, i, len(ops), counts, width)
    except KeyboardInterrupt:
        print()
        return 130
    ok, diag = simulate(nums, ops)
    print()
    verdict = green(" OK ") if ok else red(" KO ")
    print(f" {verdict}  {len(ops)} operations  {dim('-')} {diag}")
    for size in THRESHOLDS:
        if n == size:
            print(f" note : {grade(size, len(ops))}")
    return 0 if ok else 1


# --------------------------------------------------------------------------- #
#  Main                                                                        #
# --------------------------------------------------------------------------- #
def build(target):
    r = subprocess.run(["make", "-s", "-C", ROOT] + ([target] if target else []),
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(red(f"make {target or ''} a echoue :"))
        print(r.stdout + r.stderr)
        return False
    return True


def summary(st):
    section("RESUME")
    total = st.ok + st.ko
    if st.ko == 0:
        print(green(f"  Tous les tests passent ({total}/{total})"))
        return 0
    print(red(f"  {st.ko} echec(s) sur {total} tests"))
    seen = set()
    for label, detail, args in st.fails:
        key = (label, detail)
        if key in seen:
            continue
        seen.add(key)
        print(f"  {KO_MARK} {label} : {detail}")
        if args and len(args) <= 12:
            print(dim(f"      ./push_swap {fmt_args(args, 200)}"))
    if os.path.exists(os.path.join(ROOT, "tester", "last_fail.txt")):
        print(dim("  Dernier input en echec : tester/last_fail.txt"))
    return 1


def main():
    p = argparse.ArgumentParser(description="Testeur visuel push_swap")
    p.add_argument("--push-swap", default=os.path.join(ROOT, "push_swap"))
    p.add_argument("--checker", default=os.path.join(ROOT, "checker"))
    p.add_argument("--timeout", type=float, default=3,
                   help="secondes max par execution (defaut 3)")
    p.add_argument("--no-build", action="store_true",
                   help="ne pas lancer make avant")
    sub = p.add_subparsers(dest="cmd")

    p.add_argument("-n", type=int, default=20,
                   help="runs par taille (test)")
    p.add_argument("--only", choices=["errors", "small", "100", "500",
                                      "flags", "checker"])
    sub.add_parser("test", help="batterie de tests (defaut)")

    v = sub.add_parser("visu", help="animation des piles")
    v.add_argument("nums", nargs="*", type=int)
    v.add_argument("-r", "--random", type=int, metavar="N",
                   help="N nombres aleatoires")
    v.add_argument("-d", "--delay", type=float, help="secondes par op")
    v.add_argument("--step", action="store_true", help="pas a pas")
    v.add_argument("--ops", help="lire les ops depuis un fichier")

    args = p.parse_args()
    global TIMEOUT
    TIMEOUT = args.timeout

    if not args.no_build:
        if not build(None):
            return 1
        build("bonus")
    ps, ck = args.push_swap, args.checker
    if not os.access(ps, os.X_OK):
        print(red(f"introuvable : {ps}"))
        return 1

    if args.cmd == "visu":
        nums = args.nums
        if args.random:
            nums = random.sample(range(-99, 100) if args.random < 150
                                 else range(-10**6, 10**6), args.random)
        if not nums:
            print(red("donne des nombres ou -r N"))
            return 1
        if len(set(nums)) != len(nums):
            print(red("doublons dans l'entree"))
            return 1
        return visu(ps, nums, args.delay, args.step, args.ops)

    st = Stats()
    only = args.only
    if only in (None, "errors"):
        test_ps_errors(ps, st)
    if only in (None, "small"):
        test_ps_edge(ps, st)
        test_ps_small(ps, st)
    if only in (None, "100"):
        test_ps_random(ps, st, 100, args.n)
    if only in (None, "500"):
        test_ps_random(ps, st, 500, max(1, args.n // 2))
    if only in (None, "flags"):
        for flag in ("--simple", "--medium", "--complex", "--adaptive"):
            test_ps_random(ps, st, 100, max(1, args.n // 4), flag)
    if only in (None, "checker"):
        if os.access(ck, os.X_OK):
            test_checker(ck, st)
            test_ps_vs_checker(ps, ck, st)
        else:
            section("checker (bonus)")
            line(WARN_MARK, "pas de ./checker", dim("lance make bonus"))
    return summary(st)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print()
        sys.exit(130)
