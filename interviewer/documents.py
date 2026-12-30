"""Reads the resume, job description and build results, whatever shape the harness passes them in."""
import json
import os
import re

from .code import words
from .guard import clean_lines
from .skills import mentioned

_SECTION = re.compile(r"^\W*(education|experience|work experience|skills|technical skills|achievements?|certifications?|"
                      r"awards?|interests|hobbies|summary|objective|positions?.*|extracurricular.*|activities|volunteer\w*|leadership|coursework|projects?|personal projects|"
                      r"academic projects|key projects|selected projects|contact|languages|publications)\W*$", re.I)
_LINK = re.compile(r"(?:https?://)?[\w-]+(?:\.[\w-]+)+/[\w.-]+/([\w-]+)", re.I)
_BULLET = re.compile(r"^\s*(?:[-*•▪●◦–]|\d+[.)])\s+")


def as_text(x):
    """Accept text, a path to a file, or a JSON-like object."""
    if x is None:
        return ""
    if isinstance(x, (dict, list)):
        if isinstance(x, dict):
            for k in ("text_path", "path", "text", "pdf_path"):
                if isinstance(x.get(k), str):
                    return as_text(x[k])
        return json.dumps(x, indent=1, ensure_ascii=False)
    x = str(x)
    if len(x) < 1000 and "\n" not in x and os.path.isfile(x):
        if x.lower().endswith(".pdf"):
            from pypdf import PdfReader
            return "\n".join(p.extract_text() or "" for p in PdfReader(x).pages)
        with open(x, encoding="utf8", errors="replace") as f:
            return f.read()
    return x


def resume_projects(text):
    """Split the projects part of a resume into entries: {title, text, links}."""
    lines = clean_lines(text)[0].splitlines()
    inside, block, blocks = False, [], []
    has_section = any(_SECTION.match(l) and "project" in l.lower() for l in lines)
    for line in lines:
        if _SECTION.match(line):
            inside = "project" in line.lower()
            continue
        if not (inside or not has_section):
            continue
        s = line.strip()
        starts = bool(s) and not _BULLET.match(line) and not line.startswith(("  ", "\t"))
        # A new entry starts at a heading, or at a plain line that follows bullets or a blank line.
        if starts and (s.startswith("#") or not block or _BULLET.match(block[-1]) or not block[-1].strip()):
            if any(b.strip() for b in block):
                blocks.append(block)
            block = []
        block.append(line)
    if any(b.strip() for b in block):
        blocks.append(block)
    out = []
    for b in blocks:
        body = "\n".join(l for l in b if l.strip())
        links = [re.sub(r"\.git$", "", m) for m in _LINK.findall(body)]
        if not has_section and not links:
            continue
        head = re.sub(r"https?://\S+|[#*_`\[\]]", "", b[0] if b[0].strip() else body.splitlines()[0])
        title = re.split(r"\s+[|–—:-]\s+|\(|\|", head.strip())[0].strip(" -–|:") or (links[0] if links else "Project")
        bullets = []
        for l in body.splitlines()[1:]:
            if _BULLET.match(l):
                bullets.append(_BULLET.sub("", l).strip())
            elif bullets and not _LINK.search(l):
                bullets[-1] += " " + l.strip()
        out.append({"title": title[:80], "text": body, "links": links, "bullets": bullets})
    return out


def match_projects(projects, repos):
    """Give each resume project its repository: by the link in the resume first, then by shared name words.
    `repos` is the list given to start, with name and url."""
    pairs, free = {}, {r["name"]: str(r.get("url", "")).lower().rstrip("/") for r in repos}
    for i, p in enumerate(projects):
        text = p["text"].lower()
        for name, url in sorted(free.items(), key=lambda x: -len(x[1])):
            short = re.sub(r"^https?://", "", url)
            if short and re.search(re.escape(short) + r"(?![\w-])", text):
                pairs[i] = name
                free.pop(name)
                break
    scores = []
    for i, p in enumerate(projects):
        for name in free if i not in pairs else ():
            a, b = set(words(p["title"])), set(words(name.replace("-", " ")))
            if a & b or name.replace("-", "") == re.sub(r"\W", "", p["title"].lower()):
                scores.append((-len(a & b) / len(b), i, name))
    for _, i, name in sorted(scores):
        if i not in pairs and name in free:
            pairs[i] = name
            free.pop(name)
    return pairs


_REQ_HEAD = re.compile(r"(requirement|qualification|must.?have|what you.ll need|what we need|looking for|you should (have|know)|"
                       r"skills|good.to.have|nice.to.have|preferred|bonus)", re.I)
_NICE = re.compile(r"(good.to.have|nice.to.have|preferred|bonus|optional|would be a plus|is a plus)", re.I)


def requirements(text):
    """Concrete requirements of the job description, copied word for word so they can be quoted."""
    lines, out = [], []
    for l in clean_lines(text)[0].splitlines():
        wrapped = lines and l.startswith((" ", "\t")) and l.strip() and not _BULLET.match(l) and _BULLET.match(lines[-1])
        if wrapped:
            lines[-1] += " " + l.strip()
        else:
            lines.append(l)
    inside = nice = False
    for l in lines:
        s = l.strip()
        heading = s.startswith("#") or (s.endswith(":") and len(s) < 70) or (s.startswith("**") and s.endswith("**"))
        if heading and not _BULLET.match(l):
            if _REQ_HEAD.search(s):
                inside, nice = True, bool(_NICE.search(s))
            elif s.startswith("#") or s.startswith("**"):
                inside = False
        elif inside and _BULLET.match(l):
            t = _BULLET.sub("", l).strip()
            out.append((t, not (nice or bool(_NICE.search(t)))))
    if not out:                                          # no list: use the sentences that name a skill
        body = " ".join(l.strip() for l in lines if not l.strip().startswith("#"))
        for t in re.split(r"(?<=[.;!?])\s+", body):
            if mentioned(t):
                out.append((t, not _NICE.search(t)))
    seen, reqs = set(), []
    for t, must in out:
        if t not in seen:
            seen.add(t)
            reqs.append({"id": f"R{len(reqs) + 1}", "text": t, "skills": mentioned(t), "must": must})
    return reqs[:14]


def build_for(build_results, name):
    """Build result of one repository, with one real line from the log or run output to cite."""
    r = next((b for b in build_results or [] if b.get("repo") == name), None)
    if r is None:
        return {"status": "unknown", "line": "", "run_failed": False}
    log, run = as_text(r.get("build_log_path")), as_text(r.get("run_output_path"))
    failed = r.get("status") == "failure"
    run_failed = r.get("run_exit_code") not in (0, None)
    lines = [l.strip() for l in clean_lines(log if failed else run or log)[0].splitlines() if l.strip()]
    bad = [l for l in lines if re.search(r"error|exception|failed|cannot|not found|traceback", l, re.I)]
    line = (bad[-1] if bad and (failed or run_failed) else lines[-1] if lines else "")[:200]
    return {"status": r.get("status", "unknown"), "line": line, "run_failed": run_failed}
