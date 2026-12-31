"""Finds the code an interviewer's own question is about. BM25 over identifiers: exact names matter more than
meaning here, the repositories are small, and it needs no extra model or GPU memory."""
import math
import re
from collections import Counter

from .code import is_test, words

_STOP = set("the a an is are was were be to of in on for and or it this that you your did do does how why what when where which "
            "with if would could can i we they from by as at not have has had use used using about explain tell me project code".split())


_SIDE = re.compile(r"(^|/)(scripts?|demo\w*|bench|examples?)[/.]")


def _stem(w):
    """store, stores, stored and storing become one word. Names with an underscore stay exact."""
    if "_" in w or len(w) < 5:
        return w[:-1] if len(w) == 4 and w.endswith("s") and not w.endswith("ss") else w
    for end in ("ing", "ies", "es", "ed", "s", "e"):
        if w.endswith(end) and len(w) - len(end) >= 3 and not w.endswith("ss"):
            return w[: -len(end)]
    return w


def _terms(text):
    return [_stem(w) for w in words(text) if w not in _STOP]


class Search:
    def __init__(self, symbols):
        self.symbols = symbols
        self.docs = [Counter(_terms(s.file + " " + (s.name + " ") * 3 + s.text)) for s in symbols]
        self.size = [sum(d.values()) for d in self.docs]
        self.mean = sum(self.size) / max(1, len(self.size))
        df = Counter(w for d in self.docs for w in d)
        self.idf = {w: math.log(1 + (len(symbols) - n + 0.5) / (n + 0.5)) for w, n in df.items()}

    def top(self, text, k=3, repo=None):
        tests = "test" in words(text) or "tests" in words(text)
        q = sorted(set(_terms(text)))
        named = {m.lower() for m in re.findall(r"(\w+)(?=\s+(?:function|method)\b|\()", text)} | {w.lower() for w in re.findall(r"\w+_\w+", text)}
        out = []
        for i, d in enumerate(self.docs):
            if repo and self.symbols[i].repo != repo or is_test(self.symbols[i].file) and not tests:
                continue
            # 1.5 and 0.75 are the usual BM25 constants
            s = sum(self.idf[w] * d[w] * 2.5 / (d[w] + 1.5 * (0.25 + 0.75 * self.size[i] / self.mean)) for w in q if w in d)
            if _SIDE.search(self.symbols[i].file):
                s *= 0.6      # demos and scripts repeat the words of the real code
            # "the add function" and names such as parse_line point at exactly one function.
            if self.symbols[i].name.split("::")[-1].lower() in named:
                s += 20
            if s > 0:
                out.append((-s, i))
        return [self.symbols[i] for _, i in sorted(out)[:k]]
