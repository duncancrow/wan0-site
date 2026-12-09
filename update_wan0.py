#!/usr/bin/env python3
import os, urllib.request, zipfile, io

BASE = os.path.dirname(os.path.abspath(__file__))
SKIP = {".db", ".env", ".sqlite", ".mp3", ".wav"}
SKIP_DIRS = {"frs_records", "vault", "frs_inbox", ".git"}
URL = "https://github.com"

print("Updating wan0 safely (no 0-byte writes, DBs safe)...")
data = urllib.request.urlopen(URL, timeout=20).read()
if len(data) < 4096:
    raise SystemExit("ABORT: Archive too small.")
zf = zipfile.ZipFile(io.BytesIO(data))
for name in zf.namelist():
    rel = name.split("/", 1)[1] if "/" in name else ""
    if not rel or rel.endswith("/"): continue
    if set(rel.split("/")) & SKIP_DIRS: continue
    if os.path.splitext(rel)[1].lower() in SKIP: continue
    raw = zf.read(name)
    if len(raw) == 0: continue
    dst = os.path.join(BASE, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tmp = dst + ".tmp"
    with open(tmp, "wb") as f:
        f.write(raw)
    os.replace(tmp, dst)
print("DONE! Zero-byte files blocked; DBs & clips untouched.")
