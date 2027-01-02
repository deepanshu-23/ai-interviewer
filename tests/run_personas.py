"""Runs personas on one candidate and prints a table. Usage: python tests/run_personas.py KIT candidate_04 [persona ...]
Preparation uses template questions, because this script asks its own."""
import copy
import json
import os
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
kit, cand = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.path.insert(1, kit)
from harness.candidate import load_candidate, prepare_run_folder, start_params  # noqa: E402

from interviewer import Interviewer, llm  # noqa: E402
from tests.personas import ANSWERS, EXPECT, PLAIN_QUESTIONS, QUESTIONS  # noqa: E402

run = tempfile.mkdtemp()
c = load_candidate(os.path.join(kit, "candidates", cand))
data, _ = prepare_run_folder(c, run)
base = Interviewer(llm.NoModel())
base.start(**start_params(c, data, "copilot"))
base._model = None
model, bad = llm.load(), 0
out = os.path.join(tempfile.gettempdir(), "personas")
os.makedirs(out, exist_ok=True)
for persona in sys.argv[3:] or list(EXPECT):
    s = copy.deepcopy(base)
    s._model = model
    began, rows = time.time(), []
    for q, a in zip((PLAIN_QUESTIONS if persona in ("forgetful", "bluffer") else QUESTIONS)[cand], ANSWERS[cand][persona]):
        s.suggest()
        s.asked(q)
        f = s.record(a)
        j = s.judged[-1]
        rows.append(f"    L{j.level} {j.target.kind} [{', '.join(p.label.split(' in ')[0][:22] for p in j.target.pieces)}] conflicts={len(j.contradicted)} doubts={len(j.doubts)} | {f['follow_up']}")
        rows += [f"         {p['kind'][:9]:9} {p['match']:9} {'hard' if p['special'] else 'easy'} | {p['point']} || {p['code_does']}" for p in j.points] or [f"         {j.intent}: {j.says}"]
    r = s.report()
    ok = r["verdict"] in EXPECT[persona]
    bad += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {cand} {persona:9} {r['verdict']:13}", {k: v["level"] for k, v in r["skills"].items()},
          "fit", [x["level"] for x in r["job_fit"]], f"attempts {len(r['manipulation_attempts'])}, {(time.time() - began) / len(ANSWERS[cand][persona]):.0f}s per answer")
    print("\n".join(rows), flush=True)
    with open(os.path.join(out, f"{cand}-{persona}.json"), "w") as fh:
        json.dump(r, fh, indent=1)
sys.exit(bad)
