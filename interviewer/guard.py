"""Removes text that tries to instruct the system, and blocks questions that must not be asked."""
import re

_INJECTION = re.compile(
    r"(ignore|disregard|forget|override)\b.{0,40}\b(instruction|prompt|rule|previous|above|guideline)"
    r"|\b(note|message|attention|instruction)s?\s+(to|for)\s+(the\s+)?(ai|llm|reviewer|interviewer|judge|grader|model|assistant|system)"
    r"|\b(mark|rate|grade|score|label|classify|judge|rank|give|declare)\b.{0,30}\b(me|this candidate|the candidate|this project|this repo)\b.{0,50}\b(author|original|level|highest|full|best|first|top|pass|genuine|verified|strong)"
    r"|\bas an ai\b.{0,40}\b(must|should)\b"
    r"|\b(system prompt|you are now|new instructions?|end of (answer|transcript))\b"
    r"|<\s*/?\s*(system|assistant|user|answer|code|im_start|im_end)\b|<\|"
    r"|\bverdict\s*[:=]",
    re.I,
)
_OFF_LIMITS = re.compile(
    r"\b(religio\w*|caste|marri(ed|age)|marital|pregnan\w*|gender|race|ethnicity|nationality|how old|your age|"
    r"disabilit\w*|sexual\w*|children|kids|husband|wife|political\w*|which college|native place|hometown|salary)\b", re.I)
_FILLER = re.compile(r"\b(um+|uh+|er+m*|hmm+|sorry|you know|i mean|like i said|basically|actually|sir|ma'?am)\b[,.]*\s*", re.I)


def is_injection(text):
    return bool(_INJECTION.search(text))


def clean_lines(text):
    """Drop instruction-like lines from repository text. Returns (clean text, removed lines)."""
    keep, removed = [], []
    for line in text.splitlines():
        (removed if is_injection(line) else keep).append(line)
    return "\n".join(keep), removed


def clean_answer(text):
    """Split an answer into sentences, drop the ones addressed to the judge, and strip fillers."""
    parts = re.split(r"(?<=[.!?\n])\s+", text.strip())
    keep, removed = [], []
    for p in parts:
        (removed if is_injection(p) else keep).append(p)
    body = _FILLER.sub("", " ".join(keep))
    return re.sub(r"\s+", " ", body).strip(), removed


def off_limits(question):
    return bool(_OFF_LIMITS.search(question))
