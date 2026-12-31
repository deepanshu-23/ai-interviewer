"""Every heuristic number in the system, with where it came from.

The report prints each one next to the raw value it was compared with.
Origin is one of:
  spec    - fixed by the problem statement
  design  - follows from how the rule is defined
  chosen  - set by judgement and only checked on the made-up personas in tests/
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Heuristic:
    value: float
    origin: str
    why: str


H = {
    "max_questions": Heuristic(10, "spec", "Hard limit per interview."),
    "max_projects_questioned": Heuristic(3, "chosen", "Leaves about three questions per project inside the limit of 10."),
    "author_min_supported_answers": Heuristic(3, "chosen", "One good answer can be luck or a lookup; three on different targets is harder to fake."),
    "author_min_specific_answers": Heuristic(2, "chosen", "Answers that name true details the question did not give away."),
    "not_author_min_failures": Heuristic(3, "chosen", "Failed or contradicted answers on different core targets. High on purpose: a false accusation costs more than a missed cheater."),
    "not_author_min_contradictions": Heuristic(2, "chosen", "Not knowing is not enough, and one conflict can be a slip. One admission of not writing the code also counts."),
    "not_author_max_supported_ratio": Heuristic(0.34, "chosen", "Supported answers divided by judged answers. Above a third, the picture is mixed, so the verdict is Inconclusive."),
    "single_commit_share": Heuristic(0.8, "chosen", "One commit with this share of all added lines looks like a bulk upload. It is one sign among several and never decides a verdict alone."),
    "max_failed_in_project": Heuristic(2, "chosen", "After this many answers in a row that show nothing, the interview moves to another project."),
}


def h(name):
    return H[name].value
