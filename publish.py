#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Push the site to GitHub via the REST API (git protocol is unreliable here).

Usage: py -3.11 publish.py [commit message]
Then GitHub Pages rebuilds from /docs automatically.
"""
from __future__ import annotations

import base64
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNER, REPO = "orange24893", "ielts-reading"
API = f"repos/{OWNER}/{REPO}"
SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules"}
SKIP_FILES = {"server.log", ".publish_state.json"}


def gh(method: str, path: str, payload: dict | None = None, jq: str | None = None) -> dict:
    cmd = ["gh", "api", "-X", method, path, "-H", "Accept: application/vnd.github+json"]
    tmp = None
    if payload is not None:
        tmp = ROOT / ".publish_state.json.payload"
        tmp.write_text(json.dumps(payload), encoding="utf-8")
        cmd += ["--input", str(tmp)]
    if jq:
        cmd += ["-q", jq]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=120)
    finally:
        if tmp and tmp.exists():
            tmp.unlink()
    if out.returncode != 0:
        raise RuntimeError(f"gh api {method} {path} failed: {out.stderr.strip()[:400]}")
    return json.loads(out.stdout) if out.stdout.strip() else {}


def blob_sha(data: bytes) -> str:
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(data))
    h.update(data)
    return h.hexdigest()


def local_files() -> dict[str, Path]:
    files = {}
    for p in ROOT.rglob("*"):
        if p.is_dir():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if any(part in SKIP_DIRS for part in p.relative_to(ROOT).parts):
            continue
        if rel in SKIP_FILES or rel.endswith(".pyc"):
            continue
        files[rel] = p
    return files


def main() -> int:
    msg = sys.argv[1] if len(sys.argv) > 1 else "update site"
    ref = gh("GET", f"{API}/git/ref/heads/main")
    head = ref["object"]["sha"]
    base_tree = gh("GET", f"{API}/git/commits/{head}")["tree"]["sha"]
    remote = {e["path"]: e["sha"] for e in
              gh("GET", f"{API}/git/trees/{base_tree}?recursive=1").get("tree", []) if e["type"] == "blob"}

    local = local_files()
    entries, uploads = [], []
    for rel, path in sorted(local.items()):
        data = path.read_bytes()
        sha = blob_sha(data)
        entries.append({"path": rel, "mode": "100644", "type": "blob", "sha": sha})
        if remote.get(rel) != sha:
            uploads.append((rel, data))
    deleted = [p for p in remote if p not in local]

    if not uploads and not deleted:
        print("已经是线上最新，无需推送")
        return 0

    for rel, data in uploads:
        r = gh("POST", f"{API}/git/blobs",
               {"content": base64.b64encode(data).decode(), "encoding": "base64"})
        for e in entries:
            if e["path"] == rel:
                e["sha"] = r["sha"]
        print(f"  + {rel}")
    for p in deleted:
        entries.append({"path": p, "mode": "100644", "type": "blob", "sha": None})
        print(f"  - {p}")

    tree = gh("POST", f"{API}/git/trees", {"base_tree": base_tree, "tree": entries})
    commit = gh("POST", f"{API}/git/commits",
                {"message": msg, "tree": tree["sha"], "parents": [head]})
    gh("PATCH", f"{API}/git/refs/heads/main", {"sha": commit["sha"]})
    print(f"pushed {commit['sha'][:7]} -> https://{OWNER}.github.io/{REPO}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
