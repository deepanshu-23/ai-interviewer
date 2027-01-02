"""Writes notebook/ai_interviewer.ipynb with the current source code inside it. Run it after every change to interviewer/."""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(path):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return f.read()


def cell(kind, text):
    c = {"cell_type": kind, "metadata": {}, "source": text.strip("\n").splitlines(True), "id": f"c{len(cells)}"}
    if kind == "code":
        c.update(execution_count=None, outputs=[])
    cells.append(c)


cells = []
cell("markdown", """
# AI interviewer

Set the accelerator to **GPU T4** and turn **Internet on** for the setup cells. Add the starter kit as a dataset, then run all cells.
The setup downloads about 3.5 GB.
""")
cell("code", """
import os
import subprocess
import sys


def is_kit(folder):
    return os.path.isfile(os.path.join(folder, "harness", "__init__.py")) and os.path.isdir(os.path.join(folder, "candidates"))


def places():
    if os.environ.get("STARTER_KIT_DIR"):
        yield os.environ["STARTER_KIT_DIR"]
    folder = os.getcwd()
    while True:
        yield folder
        yield os.path.join(folder, "starter-kit")
        if os.path.dirname(folder) == folder:
            break
        folder = os.path.dirname(folder)
    for folder, subfolders, _ in os.walk("/kaggle/input"):
        subfolders.sort()
        yield folder
    yield "/content/starter-kit"


KIT_DIR = next((os.path.abspath(p) for p in places() if is_kit(p)), None)
if KIT_DIR is None:
    raise RuntimeError("Starter kit not found. Add it as a Kaggle dataset, or copy it to /content/starter-kit in Colab.")
WORK = os.path.abspath("ai-interviewer-app")
os.makedirs(os.path.join(WORK, "interviewer"), exist_ok=True)
sys.path[:0] = [WORK, KIT_DIR]
print("Kit:", KIT_DIR)
""")
for path in ["requirements.txt", "get_model.py", "measure.py"] + sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "interviewer", "*.py"))):
    if not path.endswith("__main__.py"):
        cell("code", f"%%writefile ai-interviewer-app/{path}\n{read(path)}")
cell("code", """
import hashlib
import shutil
import urllib.request

os.environ["CUDA_VISIBLE_DEVICES"] = "0"     # Kaggle offers two T4s, the system must fit on one
if not shutil.which("nvidia-smi"):
    raise RuntimeError("No GPU found. Set the accelerator to GPU T4 x2 and run all cells again.")


def pip(*args):
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("Install failed:" + chr(10) + (r.stdout + r.stderr)[-3000:])


# The official ready-made llama-cpp-python 0.3.16 for CUDA 12.4, checked by SHA-256. It is plain Python plus C libraries, so it works
# on any Python 3. The file is renamed because pip only accepts the Python version written in the name.
WHEEL = os.path.join(WORK, "llama_cpp_python-0.3.16-py3-none-linux_x86_64.whl")
URL = "https://github.com/abetlen/llama-cpp-python/releases/download/v0.3.16-cu124/llama_cpp_python-0.3.16-cp312-cp312-linux_x86_64.whl"
print("1/4 Downloading the model runner", flush=True)
urllib.request.urlretrieve(URL, WHEEL)
with open(WHEEL, "rb") as f:
    if hashlib.file_digest(f, "sha256").hexdigest() != "431fd9e68ff699bfa9ae6a01b05a0b6ddc0de97aa63c503e84141ae408502a11":
        raise RuntimeError("The downloaded llama-cpp-python file is not the expected one.")
print("2/4 Installing", flush=True)
with open(os.path.join(WORK, "requirements.txt")) as f:
    pip(*[line.strip() for line in f if line.strip() and not line.startswith("llama-cpp-python")])
pip("--no-deps", "--force-reinstall", WHEEL)
os.remove(WHEEL)
# Matching CUDA 12.4 libraries in their own folder, so the ones Kaggle installed stay as they are.
os.environ["CUDA_LIB_DIR"] = os.path.join(WORK, "cuda")
pip("--no-deps", "--upgrade", "--target", os.environ["CUDA_LIB_DIR"], "nvidia-cuda-runtime-cu12==12.4.127", "nvidia-cublas-cu12==12.4.5.8")
print("3/4 Downloading the model", flush=True)
MODEL = os.path.join(WORK, "model.gguf")
subprocess.run([sys.executable, os.path.join(WORK, "get_model.py"), MODEL], check=True)
os.environ["MODEL_PATH"] = MODEL
print("4/4 Checking that the GPU works", flush=True)
check = subprocess.run([sys.executable, "-c", "from interviewer.llm import preload_cuda; preload_cuda(); import llama_cpp; "
                        "print('GPU ready:', llama_cpp.llama_supports_gpu_offload())"], capture_output=True, text=True, cwd=WORK)
print(check.stdout, flush=True)
if "GPU ready: True" not in check.stdout:
    raise RuntimeError("The model runner cannot use the GPU:" + chr(10) + (check.stdout + check.stderr)[-3000:])
""")
cell("code", """
# Setup is done. Nothing below this line uses the network.
from harness import run
from interviewer import Interviewer

print("Interview script:", os.environ.get("HARNESS_SCRIPT") or "none, the interview is interactive")
""")
cell("code", """
# Optional: set this to True to time interviews on all sample candidates and write latency.md. Takes a few minutes.
MEASURE = False
if MEASURE:
    subprocess.run([sys.executable, os.path.join(WORK, "measure.py"), KIT_DIR, "latency.md"], check=True)
""")
cell("markdown", """## Choose the mode
The next cell runs in **copilot** mode: you play the interviewer, and press Enter to ask the suggested question or type your own.
For **AI-only** mode, where the system asks everything and ends the interview itself, change it to `run(Interviewer(), mode="ai_only")`.""")
cell("code", "run(Interviewer())")
book = {"cells": cells, "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                                     "accelerator": "GPU", "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 5}
with open(os.path.join(ROOT, "notebook", "ai_interviewer.ipynb"), "w", encoding="utf-8") as f:
    json.dump(book, f, indent=1, ensure_ascii=False)
    f.write("\n")


def speed_test(kit_zip, out):
    """A private notebook that only measures speed: the starter kit is inside it, and there is no live interview at the end."""
    import base64
    data = base64.b64encode(open(kit_zip, "rb").read()).decode()
    first = {**cells[0], "id": "kit", "cell_type": "code", "execution_count": None, "outputs": [], "source": [
        "# Unpacks the starter kit\n", "import base64, io, os, zipfile\n", f'DATA = "{data}"\n',
        "zipfile.ZipFile(io.BytesIO(base64.b64decode(DATA))).extractall('kit')\n",
        "os.environ['STARTER_KIT_DIR'] = next(d for d, s, _ in os.walk('kit') if 'harness' in s and 'candidates' in s)\n"]}
    rest = [{**c, "source": [line.replace("MEASURE = False", "MEASURE = True") for line in c["source"]]} for c in cells[1:-1]]
    with open(out, "w", encoding="utf-8") as f:
        json.dump({**book, "cells": [first] + rest}, f)


if len(sys.argv) == 3:
    speed_test(sys.argv[1], sys.argv[2])
