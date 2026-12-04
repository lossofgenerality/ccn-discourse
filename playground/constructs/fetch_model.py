"""Fetch an open model from Docker Hub's `ai/` namespace (OCI model artefacts).

Usage: python fetch_model.py ai/gemma4:e2b-safetensors models/gemma4-e2b
Each layer carries its file name in the `org.cncf.model.filepath` annotation.
Hugging Face is not needed, which matters where it is blocked.
"""
import hashlib
import json
import os
import sys
import urllib.request

REG = "https://registry-1.docker.io/v2"


def _token(repo: str) -> str:
    url = f"https://auth.docker.io/token?service=registry.docker.io&scope=repository:{repo}:pull"
    with urllib.request.urlopen(url) as r:
        return json.load(r)["token"]


def _get(url: str, token: str, accept: str = ""):
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": accept})
    return urllib.request.urlopen(req)


def main(ref: str, out: str) -> None:
    repo, tag = ref.split(":")
    token = _token(repo)
    accept = "application/vnd.oci.image.manifest.v1+json"
    manifest = json.load(_get(f"{REG}/{repo}/manifests/{tag}", token, accept))
    os.makedirs(out, exist_ok=True)
    for layer in manifest["layers"]:
        name = layer.get("annotations", {}).get("org.cncf.model.filepath")
        if not name:
            continue
        path = os.path.join(out, name)
        if os.path.exists(path) and os.path.getsize(path) == layer["size"]:
            print("have", name)
            continue
        print(f"fetching {name} ({layer['size'] / 1e9:.2f} GB)", flush=True)
        digest = hashlib.sha256()
        with _get(f"{REG}/{repo}/blobs/{layer['digest']}", _token(repo)) as r, open(path + ".part", "wb") as f:
            while chunk := r.read(1 << 22):
                f.write(chunk)
                digest.update(chunk)
        if "sha256:" + digest.hexdigest() != layer["digest"]:
            raise SystemExit(f"digest mismatch for {name}")
        os.replace(path + ".part", path)
    print("done", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
