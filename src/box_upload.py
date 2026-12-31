#!/usr/bin/env python3
"""Upload one artifact to Box through the Sprites connector gateway.
Run INSIDE the Sprite after granting it access to the Box connector in
the dashboard. The gateway injects Box credentials; no key enters the
Sprite. Usage: python3 src/box_upload.py <file>

sprite-env usage (verified in-Sprite 2026-12-31):
  sprite-env connectors find <service or host>   # no --json flag; JSON by default
Upload endpoint per connector usage_snippet: POST <gateway>/upload/files/content
(attributes part must precede file part; 50 MiB total limit)."""
import json, mimetypes, subprocess, sys, urllib.request, uuid
from pathlib import Path

def gateway():
    out = subprocess.check_output(["sprite-env", "connectors", "find", "box"], text=True)
    d = json.loads(out)
    conn = d.get("connector") or {}
    url = conn.get("gateway_base_url")
    if not url or d.get("match") != "connected":
        raise SystemExit(f"Box connector not usable yet: {d.get('next_step') or conn.get('access_reason')}")
    return url.rstrip("/")

def upload(path: Path):
    base = gateway()
    boundary = uuid.uuid4().hex
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"attributes\"\r\n\r\n"
            + json.dumps({"name": path.name, "parent": {"id": "0"}})
            + f"\r\n--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{path.name}\"\r\n"
              f"Content-Type: {ctype}\r\n\r\n").encode() + path.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(base + "/upload/files/content", data=body, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        print(r.status, r.read().decode()[:2000])

if __name__ == "__main__":
    upload(Path(sys.argv[1]))
