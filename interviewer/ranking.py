"""Ranks candidates from their final reports only. Plain arithmetic, so the same reports always give the same order."""
from .documents import as_text, requirements

ORDER = {"Author": 2, "Inconclusive": 1, "Not Author": 0}


def _facts(item, must):
    r = item["report"]
    fit = [(j, 2 if j["requirement"] in must else 1) for j in r.get("job_fit", [])]     # must-haves count double
    total = sum(w for _, w in fit) or 1
    skills = [r.get("skills", {}).get(a, {}).get("level") or 0 for a in ("ownership", "understanding", "design_reasoning")]
    return {"id": item["candidate"], "verdict": r["verdict"], "own": skills[0], "skills": sum(skills),
            "fit": round(sum((j["level"] or 0) * w for j, w in fit) / total, 3),
            "best": round(sum((j["level"] or 4) * w for j, w in fit) / total, 3),        # if every open requirement went well
            "shown": sum(1 for j, _ in fit if j["level"]), "reqs": len(fit)}


def rank(job_description, reports):
    must = {r["text"] for r in requirements(as_text(job_description)) if r["must"]}
    rows = sorted((_facts(x, must) for x in reports),
                  key=lambda f: (-ORDER[f["verdict"]], -f["fit"], -f["own"], -f["skills"], f["id"]))
    out = []
    for n, f in enumerate(rows, 1):
        text = (f"Verdict {f['verdict']}, ownership level {f['own'] or 'not shown'}, job fit {f['fit']:.1f} out of 4 "
                f"with {f['shown']} of {f['reqs']} requirements shown in the interview.")
        if f["verdict"] == "Inconclusive":
            top = 1 + sum(1 for g in rows if g is not f and g["verdict"] == "Author" and g["fit"] >= f["best"])
            text += (f" Not treated as Not Author: if ownership and the open requirements were confirmed, position {top} would be possible."
                     if top < n else " Ownership is still open, but settling it would not move this candidate up.")
        elif n > 1 and rows[n - 2]["verdict"] == f["verdict"]:
            g = rows[n - 2]
            why = ("lower job fit" if g["fit"] > f["fit"] else "a lower ownership level" if g["own"] > f["own"]
                   else "lower skill levels" if g["skills"] > f["skills"] else "a tie, ordered by candidate id")
            text += f" Below {g['id']} because of {why}."
        out.append({"candidate": f["id"], "reason": text})
    return {"ranking": out}
