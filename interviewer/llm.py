"""Local model wrapper. Same input gives the same output: greedy decoding, fixed seed, and a cleared cache per call."""
import ctypes
import glob
import json
import os
import time

ANSWER_SECONDS = 15      # After this many seconds on one answer, no new model call is started, so the limit of 20 s holds. Not reached in normal runs.


def preload_cuda():
    """Loads the CUDA 12 libraries from CUDA_LIB_DIR, for machines such as Kaggle where the system has another version."""
    folder = os.environ.get("CUDA_LIB_DIR")
    for name in ("libcudart.so.12", "libcublasLt.so.12", "libcublas.so.12") if folder else ():
        for path in glob.glob(os.path.join(folder, "**", name), recursive=True)[:1]:
            ctypes.CDLL(path, mode=ctypes.RTLD_GLOBAL)


class LocalModel:
    def __init__(self, path, n_ctx=6144, gpu_layers=-1, threads=None):
        preload_cuda()
        from llama_cpp import Llama, llama_supports_gpu_offload
        self.llm = Llama(model_path=path, n_ctx=n_ctx, n_gpu_layers=gpu_layers, seed=7, n_batch=512,
                         n_threads=threads or os.cpu_count(), verbose=False)
        self.calls, self.until, self.timed = 0, None, gpu_layers != 0 and llama_supports_gpu_offload()     # a CPU is only for development, so it gets no limit

    def hurry(self, seconds):
        """Sets or clears (None) the time after which `ask` gives no answer. Every caller then takes the careful choice."""
        self.until = time.monotonic() + seconds if seconds and self.timed else None

    def ask(self, system, user, schema, max_tokens=400):
        """Returns a dict that follows the JSON schema, or None if the output was cut off."""
        if self.until and time.monotonic() > self.until:
            return None
        self.llm.reset()
        self.calls += 1
        r = self.llm.create_chat_completion(
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=0.0, top_k=1, seed=7, max_tokens=max_tokens,
            response_format={"type": "json_object", "schema": schema})
        try:
            return json.loads(r["choices"][0]["message"]["content"])
        except ValueError:
            return None


class NoModel:
    """Stands in when there is no model. Questions come from templates and answers cannot be verified."""
    calls = 0

    def hurry(self, seconds):
        pass

    def ask(self, *a, **k):
        return None


def load(path=None):
    path = path or os.environ.get("MODEL_PATH", "/models/model.gguf")
    if os.path.isfile(path):
        return LocalModel(path, gpu_layers=int(os.environ.get("GPU_LAYERS", "-1")))
    if os.environ.get("ALLOW_NO_MODEL") == "1":
        return NoModel()
    raise FileNotFoundError(f"Model file not found at {path}. Set MODEL_PATH.")
