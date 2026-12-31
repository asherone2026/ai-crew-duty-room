#!/usr/bin/env python3
"""Resident HTTP service for AI Crew Duty Room on a Fly.io Sprite.
GET / renders the task board; POST /dispatch {title, brief} runs a job.
Box artifacts go through the Sprites connector gateway when available
(see box_upload.py); otherwise local mock."""
import json, os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from agent import dispatch, run_job, render_board_html, BoxConnector

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"; OUT.mkdir(exist_ok=True)

def run(title, brief):
    box = BoxConnector(OUT / "box-mock")
    job = run_job(dispatch(title, brief), box)
    (OUT / "board.html").write_text(render_board_html(job, box.mode), encoding="utf-8")
    (OUT / "job.json").write_text(json.dumps(job.__dict__, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return job, box.mode

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if not (OUT / "board.html").exists():
            run("第1集《真千金回家》", "真千金卫昭回镇北侯府，老夫人能听见她的心声，假千金卫婉当场翻车。")
        body = (OUT / "board.html").read_bytes()
        self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(n) or b"{}")
        job, mode = run(data.get("title", "新任务"), data.get("brief", ""))
        body = json.dumps({"title": job.title, "box_mode": mode,
                           "tickets": [t.__dict__ for t in job.tickets]}, ensure_ascii=False).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"AI Crew Duty Room listening on :{port}", flush=True)
    HTTPServer(("0.0.0.0", port), H).serve_forever()
