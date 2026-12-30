"""Downloads the pinned model file and checks its SHA-256. Standard library only. Usage: python get_model.py [output path]

The file is Qwen3-4B-Instruct-2507 (Apache 2.0), 4-bit Q4_K_M, as published by Docker in its public model catalogue.
It is addressed by its content hash, so it can never change to a different file."""
import hashlib
import json
import os
import sys
import urllib.request

REPO = "ai/qwen3"
SHA256 = "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"


class NoAuthOnRedirect(urllib.request.HTTPRedirectHandler):
    """The download is redirected to a storage server that refuses the registry token."""
    def redirect_request(self, *args):
        new = super().redirect_request(*args)
        if new:
            new.headers.pop("Authorization", None)
        return new


def main(out):
    if os.path.isfile(out) and digest(out) == SHA256:
        print("Model already present:", out)
        return
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    url = f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{REPO}:pull"
    token = json.load(urllib.request.urlopen(url))["token"]
    request = urllib.request.Request(f"https://registry-1.docker.io/v2/{REPO}/blobs/sha256:{SHA256}", headers={"Authorization": "Bearer " + token})
    with urllib.request.build_opener(NoAuthOnRedirect).open(request) as source, open(out + ".part", "wb") as target:
        while chunk := source.read(1 << 20):
            target.write(chunk)
    if digest(out + ".part") != SHA256:
        raise SystemExit("The downloaded model does not match its pinned hash.")
    os.replace(out + ".part", out)
    print("Model saved:", out)


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/models/model.gguf")
