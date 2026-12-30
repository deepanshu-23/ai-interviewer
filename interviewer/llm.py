"""Local model wrapper. Same input gives the same output: greedy decoding, fixed seed, and a cleared cache per call."""
import json
import os


class LocalModel:
    def __init__(self, path, n_ctx=6144, gpu_layers=-1, threads=None):
        from llama_cpp import Llama
        self.llm = Llama(model_path=path, n_ctx=n_ctx, n_gpu_layers=gpu_layers, seed=7, n_batch=512,
                         n_threads=threads or os.cpu_count(), verbose=False)
        self.calls = 0

    def ask(self, system, user, schema, max_tokens=400):
        """Returns a dict that follows the JSON schema, or None if the output was cut off."""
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

    def ask(self, *a, **k):
        return None


def load(path=None):
    path = path or os.environ.get("MODEL_PATH", "/models/model.gguf")
    if os.path.isfile(path):
        return LocalModel(path, gpu_layers=int(os.environ.get("GPU_LAYERS", "-1")))
    if os.environ.get("ALLOW_NO_MODEL") == "1":
        return NoModel()
    raise FileNotFoundError(f"Model file not found at {path}. Set MODEL_PATH.")
