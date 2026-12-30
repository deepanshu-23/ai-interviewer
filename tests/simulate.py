"""Runs a whole AI-only interview with a simulated candidate and prints it.
Usage: python tests/simulate.py KIT candidate_01 author|outsider OUT.json [job description]

The author sees the code behind each question, the outsider sees only the question. The same small model plays the
candidate and judges, so this shows that the interview flow works. It is not proof that the verdicts are right."""
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
kit, cand, role, out = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(1, kit)
from harness.candidate import load_candidate, prepare_run_folder, start_params  # noqa: E402

from interviewer import Interviewer, llm  # noqa: E402

SCHEMA = {"type": "object", "properties": {"answer": {"type": "string", "maxLength": 420}}, "required": ["answer"]}
c = load_candidate(os.path.join(kit, "candidates", cand))
data, _ = prepare_run_folder(c, tempfile.mkdtemp(), sys.argv[5] if len(sys.argv) > 5 else None)
model = llm.load()
s = Interviewer(model)
t0 = time.time()
brief = s.start(**start_params(c, data, "ai_only"))
print(f"start {time.time() - t0:.0f}s |", brief["summary"], flush=True)
while True:
    q = s.suggest()
    if q["question"] is None:
        print("END:", q["reason"])
        break
    s.asked(q["question"])
    t = s.current[0]
    code = f"YOUR CODE ({t.label}):\n{t.snippet[:3000]}\n\n" if role == "author" else ""
    a = model.ask("You are a student in an interview about your own project. Answer in two or three short spoken sentences, first person. "
                  + ("Use facts from your code." if code else "You did not write the project and never read the code. Bluff with a confident general answer."),
                  f"{code}QUESTION: {q['question']}", SCHEMA, 130)["answer"]
    t0 = time.time()
    f = s.record(a)
    j = s.judged[-1]
    print(f"\n[{s.turn}] {t.kind}/{t.area} {q['question']}\n    A: {a}\n    L{j.level} {time.time() - t0:.0f}s {f['assessment']}\n    next: {f['follow_up']}", flush=True)
r = s.report()
print("\nVERDICT", r["verdict"], "|", r["summary"], {k: v["level"] for k, v in r["skills"].items()}, [x["level"] for x in r["job_fit"]],
      [(p["name"], p["verdict"], p["why"]) for p in r["projects"]])
with open(out, "w") as fh:
    json.dump({"candidate": cand, "report": r}, fh, indent=1)
