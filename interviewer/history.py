"""What the git history says about who wrote the code. These signals choose questions and limit how sure the
verdict can be. On their own they never produce a "Not Author" verdict."""
import re
from collections import Counter

from .code import LANG, code_evidence, commit_evidence, git, words
from .config import h

_NOT = re.compile(r"\b(without|not|never|no|any)\b", re.I)
_LESSON = re.compile(r"\bas we saw\b|\bin (this|the (last|next|previous)) (video|lesson|chapter|part)\b|^\W*(chapter|lesson) \d+\b", re.I)
_COURSE = re.compile(r"\b(tutorial|(video|blog|youtube|this|the) series|online course|course (site|repo\w*|by)|boilerplate|starter code|"
                     r"finished code|follow(ing)? along|bootcamp|udemy|forked from|adapted from|copied from|based on (a|the|this) (tutorial|video|repo\w*|project|article))\b", re.I)


def is_candidate(commit, name, handles):
    """Match a commit author to the resume by name words or by account name. Used only here, never shown to the model."""
    who = set(re.findall(r"[a-z]+", name.lower()))
    author = set(re.findall(r"[a-z]+", commit.author.lower()))
    account = commit.email.split("@")[0].lower()
    return bool(who and len(who & author) >= min(2, len(who))) or account in handles


def blame(repo, name, handles):
    """Share of today's source lines written by the candidate, per file and in total."""
    mine = {c.sha for c in repo.commits if is_candidate(c, name, handles)}
    owners, lines, last = {}, Counter(), Counter()
    for f in repo.files:
        if "." + f.rsplit(".", 1)[-1].lower() not in LANG:
            continue
        shas = re.findall(r"^\^?([0-9a-f]{40}) \d+ \d+", git(repo.path, "blame", "--line-porcelain", "HEAD", "--", f), re.M)
        if shas:
            owners[f] = shas
            lines[f] = len(shas)
            last[f] = sum(s in mine for s in shas)
    total = sum(lines.values())
    return {"known": bool(mine), "share": round(sum(last.values()) / total, 3) if total else None,
            "file": {f: last[f] / lines[f] for f in lines}, "lines": owners, "mine": mine,
            "authors": len({c.author for c in repo.commits})}


def share_of(symbol, own):
    shas = own["lines"].get(symbol.file, [])[symbol.start - 1:symbol.end]
    return sum(s in own["mine"] for s in shas) / len(shas) if shas else 1.0


def origin_signals(repo, name):
    """Signs that the project may come from somewhere else: (kind, plain sentence, evidence)."""
    out = []
    who = set(re.findall(r"[a-z]+", name.lower()))
    for f, text in repo.files.items():
        if re.search(r"license|copying", f, re.I):
            for i, line in enumerate(text.split("\n"), 1):
                m = re.search(r"copyright\s*(?:\(c\)|©)?\s*[\d\-, ]*(.+)", line, re.I)
                holder = set(re.findall(r"[a-z]+", m.group(1).lower())) if m else set()
                if m and re.search(r"copyright\s*(\(c\)|©|\d)", line, re.I) and holder and who and not holder & who:
                    out.append(("licence", "The licence names another person or group as the copyright holder.", code_evidence(repo.name, f, i, i)))
                    break
    hit = None
    for f, text in repo.files.items():
        if f.lower().startswith("readme"):
            hit = next(((f, i) for i, l in enumerate(text.split("\n"), 1) if _COURSE.search(l) and not _NOT.search(l)), None)
            if hit:
                out.append(("course", "The README mentions a course, series or another source.", code_evidence(repo.name, hit[0], hit[1], hit[1])))
                break
    for f, text in sorted(repo.files.items()):
        if "." + f.rsplit(".", 1)[-1].lower() in LANG:
            i = next((i for i, l in enumerate(text.split("\n"), 1) if _LESSON.search(l) and l.lstrip()[:1] in "/#*"), None)
            if i:
                out.append(("lesson notes", "Comments in the code read like course or video material.", code_evidence(repo.name, f, i, i)))
                break
    for c in repo.commits:
        removed = [l for l in git(repo.path, "show", "--format=", "--no-ext-diff", "--no-textconv", "-U0", c.sha, "--", "README.md").splitlines()
                   if l.startswith("-") and not l.startswith("---")]
        if any(_COURSE.search(l) for l in removed):
            out.append(("removed credit", "A commit removed README text that credited a course, series or another source.", commit_evidence(repo.name, c.sha)))
            break
    added = sum(c.added for c in repo.commits)
    if added:
        top = max(repo.commits, key=lambda c: (c.added, c.sha))
        share = top.added / added
        if share >= h("single_commit_share") and added > 150:
            out.append(("bulk commit", f"One commit added {share:.0%} of the code, so the history does not show how it was built.",
                        commit_evidence(repo.name, top.sha)))
    return out


def story_commits(repo, own):
    """Commits where the author changed their mind or fixed something. Good for questions code alone cannot answer."""
    out = []
    for c in repo.commits:
        if own["known"] and c.sha not in own["mine"]:
            continue
        src = [f for f in c.files if f[2] >= 3 and f[1] >= 3 and not re.search(r"test", f[0], re.I)]
        if not src:
            continue
        s = c.subject.lower()
        score = 3 * bool(re.search(r"\b(fix|bug|wrong|revert|crash|hang|lost|reused)\b", s)) \
            + 2 * bool(re.search(r"\b(instead|replace|change|move|switch|refactor|use|keep)\b", s)) + min(sum(f[2] for f in src), 30) / 30
        f = max(src, key=lambda x: (x[2], x[0]))
        if f[0] in repo.files:
            out.append((-round(score, 4), c.date, c, f[0]))
    out.sort(key=lambda x: (x[0], x[1]))
    return [(c, f) for _, _, c, f in out]
