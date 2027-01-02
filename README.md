# ai-interviewer

An AI interviewer that reads a candidate's project repositories, asks about what was really built, and checks each answer against the code.
It runs on one T4 GPU with a local 4B model and no network.

    docker build -t submission .
    cd path/to/starter-kit
    python3 -m harness run --docker-image submission --gpus all                   # copilot: a person asks, the system helps
    python3 -m harness run --docker-image submission --gpus all --mode ai_only    # AI-only: the system asks and decides when to stop

Notebook version: `notebook/ai_interviewer.ipynb`. How it is organised, tests and other ways to run it: `docs/README.md`. Speed and memory: `docs/latency.md`.
