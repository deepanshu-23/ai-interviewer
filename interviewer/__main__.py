"""Standard input/output mode: one JSON request per line in, one JSON reply per line out."""
import json
import os
import sys
import traceback

METHODS = ("start", "suggest", "asked", "record", "notes", "report", "rank")


def main():
    # Libraries sometimes print to standard output, which would break the protocol. Keep the real one for replies only.
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    from .system import Interviewer
    system = Interviewer()
    for line in sys.stdin:
        if not line.strip():
            continue
        try:
            request = json.loads(line)
            if request["method"] not in METHODS:
                raise ValueError("unknown method")
            reply = {"result": getattr(system, request["method"])(**request.get("params", {}))}
        except Exception as e:                           # report the error to the harness and keep running
            traceback.print_exc()
            reply = {"error": {"message": f"{type(e).__name__}: {e}"}}
        out.write(json.dumps(reply, ensure_ascii=True) + "\n")
        out.flush()


main()
