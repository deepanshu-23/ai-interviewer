"""Reads a repository: files, functions, decision points and git history. No model is used here."""
import json
import os
import re
import subprocess
from dataclasses import dataclass, field

from .guard import clean_lines, is_injection

SKIP_DIRS = {".git", "node_modules", "venv", ".venv", "dist", "build", "target", "vendor", "__pycache__", ".next",
             ".idea", ".vscode", "coverage", "site-packages", "migrations", "bin", "obj"}
LANG = {".py": "python", ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".ts": "typescript",
        ".tsx": "tsx", ".java": "java", ".go": "go", ".c": "c", ".h": "c", ".cpp": "cpp", ".cc": "cpp",
        ".hpp": "cpp", ".rs": "rust"}
TEXT = {".md", ".txt", ".json", ".toml", ".yml", ".yaml", ".sql", ".html", ".css", ".xml", ".gradle", ".cfg", ".ini",
        ".sh", ".mod", ".ipynb", ".prisma", ".proto", ".tf", ".rb", ".php", ".kt", ".swift", ".cs", ".dart", ".scala"}
MAX_BYTES = 200_000
FUNC = {"function_definition", "function_declaration", "method_definition", "method_declaration", "function_item",
        "constructor_declaration", "arrow_function", "function_expression"}

# Places where the author had to choose. Used for "why did you do it this way" questions.
DECISIONS = [
    ("caching", r"\b(cache\w*|ttl|lru_cache|memoi[sz]e\w*|setex)\b", "stale data against speed"),
    ("locking", r"\b(lock|mutex|synchronized|rlock|semaphore|setnx|for update)\b", "safety against waiting time"),
    ("transactions", r"\b(transaction\w*|commit|rollback|atomic)\b", "consistency against speed"),
    ("retries and timeouts", r"\b(retry|retries|backoff|timeout\w*)\b", "reliability against extra load"),
    ("rate limiting", r"\b(rate_?limit\w*|throttle\w*|token_?bucket|sliding_?window)\b", "protection against blocking real users"),
    ("background work", r"\b(queue\w*|worker\w*|celery|kafka|rabbitmq|bullmq)\b", "fast replies against extra moving parts"),
    ("async or parallel work", r"\b(asyncio|await|goroutine|threadpool\w*|promise\.all|executor\w*)\b", "throughput against complexity"),
    ("password and token handling", r"\b(bcrypt|argon2|hashlib|jwt|hmac|sha256)\b", "security against cost and convenience"),
    ("pagination", r"\b(paginat\w*|page_size|per_page|limit\b.{0,40}\boffset|offset\b.{0,40}\blimit)\b", "simple queries against speed on big tables"),
    ("indexing", r"\b(create index|createindex|index=true|ensureindex)\b", "faster reads against slower writes"),
    ("model training", r"\b(train_test_split|cross_val\w*|learning_rate|early_?stopping|dropout|class_weight|stratify)\b", "fit against generalisation"),
    ("search and similarity", r"\b(embedding\w*|cosine\w*|faiss|bm25|tfidf\w*)\b", "recall against speed and memory"),
]
DECISIONS = [(n, re.compile(p, re.I), t) for n, p, t in DECISIONS]


def code_evidence(repo, path, start, end):
    return {"type": "code", "repo": repo, "path": path, "start_line": start, "end_line": end}


def commit_evidence(repo, sha):
    return {"type": "commit", "repo": repo, "commit": sha[:12]}


def answer_evidence(turn, quote):
    return {"type": "answer", "turn": turn, "quote": quote}


@dataclass
class Symbol:
    repo: str
    file: str
    name: str
    start: int
    end: int
    text: str            # code with comments removed; this is what the judge sees
    branches: int = 0
    decisions: list = field(default_factory=list)
    score: float = 0.0

    @property
    def ref(self):
        return code_evidence(self.repo, self.file, self.start, self.end)


@dataclass
class Commit:
    sha: str
    author: str
    email: str
    date: str
    subject: str
    added: int
    deleted: int
    files: list


@dataclass
class Repo:
    name: str
    path: str
    files: dict = field(default_factory=dict)      # relative path -> raw text
    symbols: list = field(default_factory=list)
    commits: list = field(default_factory=list)
    injections: list = field(default_factory=list)
    vocabulary: set = field(default_factory=set)


_PARSERS = {}


def _parser(lang):
    if lang not in _PARSERS:
        import tree_sitter as ts
        if lang in ("typescript", "tsx"):
            import tree_sitter_typescript as m
            raw = m.language_typescript() if lang == "typescript" else m.language_tsx()
        else:
            raw = __import__("tree_sitter_" + lang).language()
        _PARSERS[lang] = ts.Parser(ts.Language(raw))
    return _PARSERS[lang]


def _name(node):
    n = node.child_by_field_name("name")
    if n is None and node.parent is not None and node.type in ("arrow_function", "function_expression"):
        n = node.parent.child_by_field_name("name") or node.parent.child_by_field_name("key")
    d = node
    while n is None and d is not None:                 # C and C++ hide the name inside declarators
        d = d.child_by_field_name("declarator")
        if d is not None and d.type in ("identifier", "field_identifier", "qualified_identifier"):
            n = d
    return n.text.decode("utf8", "replace") if n is not None else ""


def _walk(node):
    stack = [node]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def _strip_comments(src, root):
    """Blank out comments and docstrings but keep line numbers. Comments are the candidate's words, not behaviour."""
    out = bytearray(src)
    for n in _walk(root):
        doc = (n.type == "expression_statement" and n.child_count == 1 and n.children[0].type == "string")
        if "comment" in n.type or doc:
            for i in range(n.start_byte, n.end_byte):
                if out[i] not in (10, 13):
                    out[i] = 32
    return bytes(out)


def _symbols(repo, rel, text, lang):
    src = text.encode("utf8")
    root = _parser(lang).parse(src).root_node
    clean = _strip_comments(src, root).decode("utf8", "replace").splitlines()
    found, spans = [], []
    for n in _walk(root):
        if n.type not in FUNC:
            continue
        name = _name(n)
        a, b = n.start_point[0] + 1, n.end_point[0] + 1
        if not name or b - a < 2 or any(x <= a and b <= y for x, y in spans):
            continue
        spans.append((a, b))
        body = "\n".join(l.rstrip() for l in clean[a - 1:b] if l.strip())
        found.append(Symbol(repo, rel, name, a, b, body,
                            len(re.findall(r"\b(if|for|while|except|catch|case|switch|elif|match)\b", body)),
                            [d for d, p, _ in DECISIONS if p.search(body)]))
    return found


def git(path, *args):
    env = {**os.environ, "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "safe.directory", "GIT_CONFIG_VALUE_0": "*",
           "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
    try:
        r = subprocess.run(["git", "-C", path, "--no-pager", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args],
                           capture_output=True, timeout=60, env=env)
        return r.stdout.decode("utf8", "replace") if r.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _history(path):
    if not os.path.exists(os.path.join(path, ".git")):
        return []
    commits = []
    for block in git(path, "log", "--no-merges", "--numstat", "--no-ext-diff", "--no-textconv",
                     "--format=%x1e%H%x1f%an%x1f%ae%x1f%aI%x1f%s", "-n", "2000").split("\x1e")[1:]:
        head, _, rest = block.partition("\n")
        sha, an, ae, date, subject = (head.split("\x1f") + [""] * 5)[:5]
        c = Commit(sha, an, ae, date, subject, 0, 0, [])
        for row in rest.splitlines():
            p = row.split("\t")
            if len(p) == 3 and os.path.splitext(p[2])[1].lower() in LANG:
                a, d = (int(x) if x.isdigit() else 0 for x in p[:2])
                c.added, c.deleted = c.added + a, c.deleted + d
                c.files.append((p[2], a, d))
        commits.append(c)
    return commits


def commit_diff(repo, sha, file, limit=45):
    """The changed lines of one file in one commit, comments and reviewer notes removed."""
    raw = git(repo.path, "show", "--format=", "--no-ext-diff", "--no-textconv", "-U1", sha, "--", file)
    lines = [l for l in raw.splitlines() if l[:1] in "+- " and l[:3] not in ("+++", "---") and l[1:].strip()
             and not re.match(r"[+\- ]\s*(#|//|/\*|\*)", l)]
    return clean_lines("\n".join(lines[:limit]))[0]


_TEST = re.compile(r"(^|/)(tests?|__tests__|spec)(/|_)|[._]test\.|[._]spec\.|(^|/)test_|Test\.\w+$")


def is_test(path):
    return bool(_TEST.search(path))


def words(text):
    """Lower-case words, with identifiers also split into their parts."""
    out = []
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+", text):
        out.append(w.lower())
        parts = re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+", w)
        if len(parts) > 1:
            out.extend(p.lower() for p in parts)
    return out


def load_repo(name, path):
    repo = Repo(name, path)
    for base, dirs, files in os.walk(path):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not os.path.islink(os.path.join(base, d)))
        for f in sorted(files):
            full = os.path.join(base, f)
            rel = os.path.relpath(full, path).replace(os.sep, "/")
            ext = os.path.splitext(f)[1].lower()
            known = ext in LANG or ext in TEXT or f in ("Dockerfile", "Makefile", "go.mod", "LICENSE", "COPYING")
            if not known or os.path.islink(full) or os.path.getsize(full) > MAX_BYTES or "lock" in f.lower() or ".min." in f:
                continue
            with open(full, encoding="utf8", errors="replace") as fh:
                text = fh.read()
            for i, line in enumerate(text.split("\n"), 1):
                if is_injection(line):
                    repo.injections.append({"where": f"{name}/{rel} line {i}", "quote": line.strip()[:200], "evidence": [code_evidence(name, rel, i, i)]})
            repo.files[rel] = text
            if ext == ".ipynb":
                repo.symbols += _notebook(name, rel, text)
            if ext in LANG:
                try:
                    repo.symbols += _symbols(name, rel, text, LANG[ext])
                except (ImportError, RecursionError, ValueError):
                    pass
    repo.commits = _history(path)
    for c in repo.commits:
        if is_injection(c.subject):
            repo.injections.append({"where": f"{name} commit {c.sha[:8]}", "quote": c.subject[:200], "evidence": [commit_evidence(name, c.sha)]})
    churn = {}
    for c in repo.commits:
        for f, _, _ in c.files:
            churn[f] = churn.get(f, 0) + 1
    for s in repo.symbols:
        test = is_test(s.file)
        size = min(s.end - s.start, 60) / 60
        s.score = round(size + min(s.branches, 8) / 8 + 0.8 * min(len(s.decisions), 3)
                        + 0.1 * min(churn.get(s.file, 0), 5) - (3 if test else 0)
                        - (0.8 if s.name.lower() in ("main", "run", "init", "__init__") else 0), 4)
        repo.vocabulary |= {w for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]{2,}", s.text)}
    repo.symbols.sort(key=lambda s: (-s.score, s.file, s.start))
    return repo


def _notebook(repo, rel, text):
    """Each code cell with three or more lines becomes one item, cited by its real lines in the .ipynb file."""
    try:
        cells = json.loads(text).get("cells", [])
    except (ValueError, AttributeError):
        return []
    raw, pos, out = text.split("\n"), 0, []
    for n, cell in enumerate(cells, 1):
        src = cell.get("source", [])
        lines = src if isinstance(src, list) else src.splitlines(True)
        spots = []
        for l in lines:
            needle = json.dumps(l, ensure_ascii=False)
            hit = next((i for i in range(pos, len(raw)) if needle in raw[i]), None)
            if hit is not None:
                spots.append(hit + 1)
                pos = hit + 1
        body = "\n".join(l.rstrip() for l in "".join(lines).splitlines() if l.strip() and not l.lstrip().startswith(("#", "%", "!")))
        if cell.get("cell_type") == "code" and body.count("\n") >= 2 and spots:
            out.append(Symbol(repo, rel, f"cell {n}", spots[0], spots[-1], body,
                              len(re.findall(r"\b(if|for|while|except)\b", body)),
                              [d for d, p, _ in DECISIONS if p.search(body)]))
    return out
