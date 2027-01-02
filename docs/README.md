# How the AI interviewer works

An AI interviewer that reads a candidate's project repositories before the interview, asks about what was really built, checks each answer
against the code, and backs every judgement with a quote and a line of code. It runs on one T4 GPU with a local 4B model and no network.

It works in two modes: alongside a human interviewer (`copilot`) and on its own (`ai_only`). It can also rank candidates from their reports.

## Run it

Docker:

    docker build -t submission .
    cd path/to/starter-kit
    python3 -m harness run --docker-image submission --gpus all

Without Docker:

    pip install -r requirements.txt
    python3 get_model.py model.gguf
    cd path/to/starter-kit
    MODEL_PATH=/path/to/model.gguf python3 -m harness run --class /path/to/ai-interviewer/copilot.py:Copilot

Notebook: open `notebook/ai_interviewer.ipynb` on Kaggle or Colab with a T4 GPU. After changing the code, run
`python3 notebook/build_notebook.py` to put the new code into the notebook.

## How it is organised

| File | Job |
| --- | --- |
| `interviewer/documents.py` | Reads the resume, job description and build results |
| `interviewer/code.py` | Reads code with tree-sitter, removes comments, finds decision points |
| `interviewer/history.py` | Reads git history: who wrote what, bulk uploads, signs of copied work |
| `interviewer/skills.py`, `claims.py` | Checks resume claims and job requirements against the code |
| `interviewer/plan.py` | Finds the main features and the main functions of each project, and plans questions about them in plain words |
| `interviewer/search.py` | Finds code by exact words (BM25), next to the model, which finds it by meaning |
| `interviewer/context.py` | Collects the pieces of code an answer is compared with |
| `interviewer/listen.py` | Reads what the candidate means: explaining, dodging, not knowing, or saying who did the work |
| `interviewer/judge.py` | Lists the points in an answer, compares each with the code twice, and asks if a stranger could have guessed it |
| `interviewer/report.py`, `ranking.py` | Rules for verdicts, levels and ranking |
| `interviewer/guard.py` | Finds and removes text that tries to instruct the system |
| `interviewer/config.py` | Every heuristic number and where it came from |

Measured speed and memory: `latency.md` in this folder.

The model reads meaning, compares points with code and writes follow-up questions. Plain rules decide the levels, the verdict and the ranking.

## Tests

    python -m pytest tests                                          # rules, no model needed
    python tests/run_personas.py path/to/starter-kit candidate_04   # hand-written answers, needs the model
