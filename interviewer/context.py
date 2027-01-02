"""Decides which code an answer is compared with. One function is rarely the whole story, so an answer is checked
against a small pack: the code the question is about, the functions it calls, and code the answer itself talks about."""
import re
from dataclasses import dataclass

from .code import code_evidence, is_test
from .guard import clean_lines

PACK_CHARS = 6500       # about 2,000 tokens; the model reads 6,144 in total
PIECE_CHARS = 2600      # one long function must not push out all the others


@dataclass
class Piece:
    label: str
    text: str
    evidence: dict
    start: int = 1
    end: int = 0
    lines: tuple = ()


def piece(repo, s):
    return Piece(f"{s.name} in {s.file}", clean_lines(s.text)[0], s.ref, s.start, s.end, tuple(repo.files[s.file].split("\n")))


def constants(repo, symbols, limit=4):
    """Tables and limits kept outside functions, such as NEXT_STATUS = {...}. Without them many rules in the code can't be seen."""
    out = []
    for s in symbols:
        lines = repo.files[s.file].split("\n")
        for name in dict.fromkeys(re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", s.text)):
            i = next((i for i, l in enumerate(lines) if re.match(rf"\s*(?:#define\s+|(?:[\w:<>*]+\s+){{0,4}}){name}\b\s*(?:\[[^\]]*\])?(?:\s*:[^=]+)?\s*(=|\d)", l)), None)
            if i is None or s.start <= i + 1 <= s.end or any(p.evidence["path"] == s.file and p.start == i + 1 for p in out):
                continue
            j = i
            while j < min(i + 14, len(lines) - 1) and sum(l.count(a) for l in lines[i:j + 1] for a in "([{") > sum(l.count(a) for l in lines[i:j + 1] for a in ")]}"):
                j += 1
            out.append(Piece(f"{name} in {s.file}", clean_lines("\n".join(lines[i:j + 1]))[0], code_evidence(repo.name, s.file, i + 1, j + 1), i + 1, j + 1, tuple(lines)))
    return out[:limit]


def helpers(repo, symbols, limit=3):
    """Functions of the same project that these functions call, in the order they appear."""
    by_name = {}
    for s in repo.symbols:
        if not is_test(s.file):
            by_name.setdefault(s.name.split("::")[-1], s)
    out = []
    for s in symbols:
        for name in re.findall(r"[A-Za-z_]\w+(?=\s*\()", s.text):
            x = by_name.get(name)
            if x and x not in symbols and x not in out:
                out.append(x)
    return out[:limit]


def pack(pieces, limit=PACK_CHARS):
    """Joins pieces, most important first, until the budget is full. Returns (pieces used, text for the model)."""
    used, out, left = [], [], limit
    for p in pieces:
        if any(p.evidence == x.evidence for x in used):
            continue
        body = p.text[:PIECE_CHARS]
        if used and len(body) > left:
            continue
        used.append(p)
        out.append(f"[{p.label}]\n{body}")
        left -= len(body)
    return used, "\n\n".join(out)


def function_list(repo, limit=80):
    """Names only, grouped by file. This is the map the model uses to find code by meaning."""
    files = {}
    for s in [s for s in repo.symbols if not is_test(s.file)][:limit]:
        files.setdefault(s.file, []).append(s.name)
    return "\n".join(f"{f}: {', '.join(names)}" for f, names in sorted(files.items()))


def find_names(repo, names):
    """The real functions behind names the model gave. Names that do not exist are dropped."""
    out = []
    for n in names:
        n = re.split(r"\(", n)[0].strip()
        n = next((x for x in (n, re.split(r"[.:/]\s*", n)[-1].strip()) if any(x in (s.name, s.name.split("::")[-1]) for s in repo.symbols)), "")
        s = next((s for s in repo.symbols if s.name == n or s.name.split("::")[-1] == n), None)
        if s and s not in out:
            out.append(s)
    return out
