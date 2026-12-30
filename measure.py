"""Times real interviews and writes the numbers as a Markdown table. Usage: python measure.py path/to/starter-kit [latency.md]

Runs the kit's demo script on every sample candidate and reads the times the harness recorded. Set MODEL_PATH first."""
import glob
import json
import os
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
peak = {"mib": None}
done = threading.Event()


def gpu(query):
    try:
        out = subprocess.run(["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"], capture_output=True, text=True, check=True)
        return out.stdout.splitlines()[0].strip()
    except (OSError, subprocess.CalledProcessError, IndexError):
        return None


def watch_gpu():
    while not done.wait(0.5):
        used = gpu("memory.used")
        if used:
            peak["mib"] = max(peak["mib"] or 0, int(used))


def main():
    kit = os.path.abspath(sys.argv[1])
    out = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "latency.md")
    system = os.path.join(tempfile.mkdtemp(), "system.py")
    with open(system, "w") as f:
        f.write(f"import sys\nsys.path.insert(0, {HERE!r})\nfrom interviewer import Interviewer\n")
    before = gpu("memory.used")
    threading.Thread(target=watch_gpu, daemon=True).start()
    script = glob.glob(os.path.join(kit, "examples", "scripts", "*.json"))[0]
    rows, failed = [], []
    for folder in sorted(glob.glob(os.path.join(kit, "candidates", "candidate_*"))):
        run = os.path.join(tempfile.mkdtemp(), "run")
        code = subprocess.run([sys.executable, "-m", "harness", "run", "--class", f"{system}:Interviewer", "--candidate", folder,
                               "--script", script, "--lenient", "--out", run], cwd=kit, stdout=subprocess.DEVNULL).returncode
        name = os.path.basename(folder)
        print(name, "exit code", code, flush=True)
        if code:
            failed.append(f"{name} (exit code {code})")
        if os.path.isfile(os.path.join(run, "latency.json")):
            with open(os.path.join(run, "latency.json")) as f:
                m = json.load(f)["methods"]
            cells = [f"{m['start']['max_seconds']:.1f}"]
            for method in ("suggest", "record", "report"):
                t = m.get(method)
                cells.append(f"{t['mean_seconds']:.2f} / {t['max_seconds']:.2f}" if t else "not called")
            rows.append([name] + cells)
    done.set()
    text = ["# Latency report", "", f"GPU: {gpu('name') or 'none (CPU only)'}. Times in seconds, recorded by the harness.", "",
            "| Candidate | Preparation (start) | Suggestion, mean / max | Checking an answer, mean / max | Report, mean / max |",
            "| --- | --- | --- | --- | --- |"] + ["| " + " | ".join(r) + " |" for r in rows]
    if peak["mib"] is not None:
        text += ["", f"Peak GPU memory: {peak['mib']} MiB in use, of which {before} MiB was already in use before the first run."]
    text += ["", "Runs with problems: " + (", ".join(failed) if failed else "none") + "."]
    with open(out, "w") as f:
        f.write("\n".join(text) + "\n")
    print("\n".join(text))


main()
