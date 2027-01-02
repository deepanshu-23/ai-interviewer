"""Verdicts, levels and the final report. Rules only: the model has no say here."""
from .claims import WHOLE_PREFIX
from .config import H, h

AREAS = ("ownership", "understanding", "design_reasoning")


def _unique(evidence, limit=6):
    out = []
    for e in evidence:
        if e and e not in out:
            out.append(e)
    return out[:limit]


def proof(j):
    """Evidence of one judged answer: the words of the candidate and the code they relate to."""
    if j.contradicted:
        return [e for _, ev in j.contradicted for e in ev]
    return [e for e in (j.supported or [j.quote_evidence(), j.target.evidence]) if e]


def level_from(judged):
    """Highest level reached by an answer with checked evidence. A contradiction in the same area takes one level off."""
    good = [j for j in judged if j.level >= 1 and not j.contradicted]
    bad = [j for j in judged if j.contradicted]
    if not good:
        return None, []
    top = max(good, key=lambda j: (j.level, -j.turn))
    return max(1, top.level - (1 if bad else 0)), _unique(proof(top) + [e for j in bad for e in proof(j)])


def signals(judged):
    usable = [j for j in judged if j.level >= 0]
    good = [j for j in usable if j.good]
    failed = {j.target.id for j in usable if j.failed} - {j.target.id for j in good}
    # "What does it do?" is fully answered at level 1, so that answer counts neither for nor against in the share of good answers.
    counted = [j for j in usable if j.good or not (j.target.kind == "overview" and j.level == 1)]
    return {"judged": len(usable), "supported": len(good), "specific": sum(bool(j.details) for j in good),
            "failures": len(failed), "contradictions": sum(bool(j.contradicted or j.admission) for j in usable),
            "admitted": any(j.admission for j in usable),
            "ratio": round(len(good) / len(counted), 2) if counted else 0.0}


def conflicts(s):
    """One wrong or vague statement can be a slip or a misreading by the model, so two are needed. Admitting it needs only one."""
    return s["admitted"] or s["contradictions"] >= h("not_author_min_contradictions")


def project_verdict(judged, p):
    s = signals(judged)
    good = [j for j in judged if j.good]
    bad = [j for j in judged if j.failed and j.level >= 0]
    copied = len(p["origin"]) >= 2
    overclaim = [c for c in p["claims"] if c["status"] == "contradicted" and c["claim"].startswith(WHOLE_PREFIX)]
    origin_ev = [e for _, _, e in p["origin"]]
    if not good and s["failures"] >= 2 and (conflicts(s) or copied):
        return "Not Author", _unique([e for j in bad for e in proof(j)] + origin_ev), "failed answers on this project's own code"
    if s["supported"] >= 2 and (s["specific"] >= 1 or s["ratio"] >= 0.5 and not s["contradictions"]) and s["contradictions"] * 2 <= s["supported"]:
        ev = _unique([e for j in good for e in proof(j)])
        if copied:
            return "Inconclusive", _unique(origin_ev + ev), "good answers, but the repository credits another source"
        if overclaim:
            return "Inconclusive", _unique(ev + overclaim[0]["evidence"][1:]), "good answers, but the resume claims teammates' work"
        return "Author", ev, "specific, correct answers"
    return "Inconclusive", _unique([e for j in good + bad for e in proof(j)]), "not enough checked answers" if judged else "not asked about"


def final_report(projects, reqs, judged, extra):
    s = signals(judged)
    rows, asked = [], []
    for p in projects:
        mine = [j for j in judged if p["repo"] and j.target.repo == p["repo"].name]
        v, ev, why = project_verdict(mine, p)
        if mine:
            asked.append((v, why, p["title"]))
        rows.append({"name": p["title"], "repo": p["repo"].name if p["repo"] else None, "verdict": v, "evidence": ev, "why": why})
    good = [j for j in judged if j.good]
    bad = [j for j in judged if j.failed and j.level >= 0]
    not_author = (s["failures"] >= h("not_author_min_failures") and conflicts(s)
                  and s["ratio"] <= h("not_author_max_supported_ratio"))
    author = (s["supported"] >= h("author_min_supported_answers")
              and s["ratio"] >= h("author_min_supported_ratio")
              and (s["specific"] >= h("author_min_specific_answers")
                   or s["supported"] >= h("author_min_plain_answers") and s["ratio"] >= h("author_min_plain_ratio"))
              and s["contradictions"] * 3 <= s["supported"])
    doubts = [x for x in asked if x[0] == "Not Author" or "another source" in x[1] or "teammates" in x[1]]
    if not_author or (asked and asked[0][0] == "Not Author" and s["ratio"] <= 0.5):
        verdict = "Not Author"
        evidence = _unique([e for j in bad for e in proof(j)] + [e for r in rows if r["verdict"] == "Not Author" for e in r["evidence"]])
        text = "The candidate could not explain the code of the project they claim to have built."
    elif author and not doubts and any(x[0] == "Author" for x in asked):
        verdict, evidence = "Author", _unique([e for j in good for e in proof(j)])
        text = "The candidate explained the project correctly" + (", including points that are hard to guess without having built it." if s["specific"] else " in most answers, in plain words.")
    else:
        verdict, evidence = "Inconclusive", _unique([e for j in good + bad for e in proof(j)])
        open_points = [f"{t}: {why}" for v, why, t in asked if v != "Author"]
        text = "There is not enough evidence for a firm verdict." + ("\nStill open: " + "; ".join(open_points) + "." if open_points else "")
    if judged:
        dodged = sum(j.intent == "dodges" for j in judged)
        empty = sum(j.level == 0 and (j.intent != "explains" or not j.points) for j in judged)
        text += f"\nOf {len(judged)} answers, {len(good)} were good, {s['contradictions']} conflicted with the code and {empty} did not answer the question."
        if dodged:
            text += f"\nAnswers that avoided the question: {dodged}."
        if verdict == "Inconclusive" and not good and empty * 2 >= len(judged):
            text += "\nThe candidate showed no knowledge of the code. This does not prove that they did not write it, but nothing here supports the claim that they did."
    for j in judged:
        if j.helped:
            text += f"\nIn turn {j.turn} the candidate said they had help: \"{j.helped}\"."
    skills, gaps = {}, []
    for a in AREAS:
        here = [j for j in judged if j.target.area == a]
        level, ev = level_from(here)
        skills[a] = {"level": level, "evidence": ev}
        if level is None:
            gaps.append(f"{a.replace('_', ' ')} ({'asked, level 1 not reached' if here else 'not asked'})")
    fit = []
    for r in reqs:
        here = [j for j in judged if r["id"] in j.target.reqs]
        level, ev = level_from(here)
        fit.append({"requirement": r["text"], "level": level, "evidence": ev + ([{"type": "job_description", "quote": r["text"]}] if ev else [])})
        if level is None:
            gaps.append(f"{r['text'].split(':')[0][:60].rstrip(' .')} ({'asked, level 1 not reached' if here else 'not asked'})")
    false_claims = [c["claim"] for p in projects for c in p["claims"] if c["status"] == "contradicted"]
    if false_claims:
        text += "\nResume claims that conflict with the repositories: " + " | ".join(false_claims[:4]).rstrip(".") + "."
    if gaps:
        text += "\nNo level given for: " + ", ".join(gaps) + "."

    def row(name, raw, yes, no, hit):
        x = H[name]
        return {"name": name, "raw_value": raw, "threshold": x.value, "verdict": yes if hit else no, "source": f"{x.origin}: {x.why}"}
    table = [
        row("author_min_supported_answers", s["supported"], "enough correct answers", "too few correct answers", s["supported"] >= h("author_min_supported_answers")),
        row("author_min_specific_answers", s["specific"], "enough points that are hard to guess", "too few points that are hard to guess", s["specific"] >= h("author_min_specific_answers")),
        row("author_min_plain_answers", s["supported"], "enough good answers even without special points", "special points are needed", s["supported"] >= h("author_min_plain_answers")),
        row("author_min_supported_ratio", s["ratio"], "at least half of the answers were good", "too many answers were not good", s["ratio"] >= h("author_min_supported_ratio")),
        row("author_min_plain_ratio", s["ratio"], "most answers were good", "special points are needed", s["ratio"] >= h("author_min_plain_ratio")),
        row("not_author_min_failures", s["failures"], "many failed targets", "few failed targets", s["failures"] >= h("not_author_min_failures")),
        row("not_author_min_contradictions", s["contradictions"], "conflicts with the code", "too few conflicts with the code", conflicts(s)),
        row("not_author_max_supported_ratio", s["ratio"], "mostly failed answers", "enough good answers", s["ratio"] <= h("not_author_max_supported_ratio")),
    ]
    return {"verdict": verdict, "evidence": evidence, "summary": text, "projects": rows, "skills": skills, "job_fit": fit,
            "heuristics": table + extra}
