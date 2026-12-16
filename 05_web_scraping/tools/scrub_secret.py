#!/usr/bin/env python3
"""
Remove a secret (password / token) from .ipynb or text files, in place.

    # macOS / Linux                              # Windows PowerShell
    export SCRUB_SECRET='the-password'           $env:SCRUB_SECRET = 'the-password'
    python tools/scrub_secret.py notebook1.ipynb notebook2.ipynb

The secret is read from the environment so it is not stored in your shell history or printed.
Every occurrence (code, outputs, metadata) is replaced by <REDACTED>; the file is parsed again afterwards to prove it is still valid.
A .bak copy is NOT made, because it would keep the secret on disk.
"""
import json, os, sys

secret = os.environ.get("SCRUB_SECRET")
if not secret or len(sys.argv) < 2:
    sys.exit("usage: SCRUB_SECRET=... python scrub_secret.py file [file ...]")
for path in sys.argv[1:]:
    raw = open(path, encoding="utf-8").read()
    # JSON-escaped form too (e.g. a quote or backslash in the secret appears escaped inside .ipynb files)
    variants = {secret, json.dumps(secret)[1:-1]}
    n = sum(raw.count(v) for v in variants)
    for v in variants:
        raw = raw.replace(v, "<REDACTED>")
    if path.endswith(".ipynb"):
        json.loads(raw)                                   # still valid JSON / notebook
    open(path, "w", encoding="utf-8").write(raw)
    left = sum(raw.count(v) for v in variants)
    print(f"{path}: {n} occurrence(s) replaced, {left} left")
