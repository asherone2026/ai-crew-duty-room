#!/usr/bin/env python3
"""AI 员工值班室 (AI Crew Duty Room) — Fly.io Hack-mas entry.

A resident dispatch agent for AI short-drama production. Give it one episode
task (outline / storyboard brief); it breaks the work into tickets for a
virtual crew, stores scripts/storyboards through the Box connector, and
renders a task board.

Design notes for Hack-mas:
- Runs as a long-lived process on a Fly.io Sprite (see README).
- Box access goes through the Sprites connector: the API key lives OUTSIDE
  the Sprite. Locally we mock it (BOX_CONNECTOR_URL unset -> local mock dir).
  When deployed, set BOX_CONNECTOR_URL to the connector endpoint; no key
  ever enters this codebase or the Sprite filesystem.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

CREW = [
    {"id": "perper", "name": "perper", "role": "总调度 / Director",
     "skills": ["dispatch", "review", "summary"]},
    {"id": "chatgpt", "name": "ChatGPT", "role": "审剧本 / Script review",
     "skills": ["script_review", "image"]},
    {"id": "gemini", "name": "Gemini", "role": "改提示词 / Prompt polish",
     "skills": ["prompt", "script_collab"]},
    {"id": "codex", "name": "Codex", "role": "自动化 / Automation",
     "skills": ["automation", "batch"]},
    {"id": "doubao", "name": "豆包", "role": "中文文案 / Copywriting",
     "skills": ["copy", "titles"]},
    {"id": "workbuddy", "name": "WorkBuddy", "role": "办公杂务 / Office ops",
     "skills": ["office", "scheduling"]},
    {"id": "deepseek", "name": "DeepSeek", "role": "深度推理 / Deep reasoning",
     "skills": ["reasoning", "logic_check"]},
]

# Task-type -> (assignee, deliverable, acceptance check)
PIPELINE = [
    ("script_review", "chatgpt", "剧本审校意见（逻辑/钩子/爽点密度）",
     "指出至少3个逻辑或节奏问题并给出改法"),
    ("logic_check", "deepseek", "剧情逻辑链检查",
     "因果链无断点，反转有伏笔"),
    ("prompt", "gemini", "分镜提示词（完整格式，含空间锁定）",
     "每镜含机位/运镜/景别/台词呈现，不简化"),
    ("copy", "doubao", "标题+封面文案候选",
     "至少5个标题，含1个三字文言风"),
    ("batch", "codex", "批量生成任务清单（资产名对齐素材库）",
     "清单可直接导入，720p默认，最终生成由制作人点击"),
    ("office", "workbuddy", "排期与资产归档清单",
     "文件命名与目录规范一致"),
    ("summary", "perper", "汇总验收报告",
     "汇总各员工产出，标注待制作人拍板项"),
]


@dataclass
class Ticket:
    id: str
    assignee: str
    title: str
    deliverable: str
    acceptance: str
    status: str = "queued"  # queued -> working -> review -> done
    artifact: str | None = None


@dataclass
class Job:
    title: str
    brief: str
    created_at: str
    tickets: list[Ticket] = field(default_factory=list)


class BoxConnector:
    """Box storage via Sprites connector (key stays outside the Sprite).

    Local mode: BOX_CONNECTOR_URL unset -> writes to ./output/box-mock/
    and returns mock box:// URIs, so the full flow runs offline.
    Deployed mode: POSTs to the connector endpoint; auth is injected by
    the connector, never by this process.
    """

    def __init__(self, mock_dir: Path):
        self.url = os.environ.get("BOX_CONNECTOR_URL", "").strip()
        self.mock_dir = mock_dir

    @property
    def mode(self) -> str:
        return "connector" if self.url else "mock"

    def upload(self, name: str, content: str) -> str:
        if not self.url:
            self.mock_dir.mkdir(parents=True, exist_ok=True)
            safe = re.sub(r"[^\w.\-]", "_", name)
            (self.mock_dir / safe).write_text(content, encoding="utf-8")
            return f"box://mock/AI员工值班室/{safe}"
        req = urllib.request.Request(
            self.url.rstrip("/") + "/upload",
            data=json.dumps({"name": name, "content": content}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read())["file_id"]


def dispatch(title: str, brief: str) -> Job:
    job = Job(title=title, brief=brief,
              created_at=datetime.now(timezone.utc).isoformat())
    for i, (kind, assignee, deliverable, acceptance) in enumerate(PIPELINE, 1):
        job.tickets.append(Ticket(
            id=f"T{i:02d}", assignee=assignee,
            title=f"[{kind}] {title}", deliverable=deliverable,
            acceptance=acceptance))
    return job


def run_job(job: Job, box: BoxConnector) -> Job:
    """Simulate crew execution: each ticket produces a stub artifact that is
    stored through the Box connector. In production the stubs are replaced
    by calls to each employee model; the dispatch/storage/board flow is
    identical."""
    for t in job.tickets:
        t.status = "working"
        crew = next(c for c in CREW if c["id"] == t.assignee)
        artifact_text = (
            f"# {t.title}\n\n负责人: {crew['name']}（{crew['role']}）\n"
            f"交付物: {t.deliverable}\n验收标准: {t.acceptance}\n\n"
            f"## 任务简报\n{job.brief}\n\n"
            f"## 产出（demo stub，生产环境由对应模型生成）\n"
            f"已按验收标准完成初版，待 perper 汇总验收。\n")
        t.artifact = box.upload(f"{job.title}-{t.id}-{t.assignee}.md",
                                artifact_text)
        t.status = "review"
    job.tickets[-1].status = "done"  # perper summary closes the loop
    return job


def render_board_html(job: Job, box_mode: str) -> str:
    rows = "\n".join(
        f"<tr><td>{t.id}</td><td>{t.assignee}</td><td>{t.deliverable}</td>"
        f"<td>{t.acceptance}</td><td class='s-{t.status}'>{t.status}</td>"
        f"<td><code>{t.artifact or '-'}</code></td></tr>"
        for t in job.tickets)
    crew_cards = "\n".join(
        f"<div class='crew'><b>{c['name']}</b><span>{c['role']}</span></div>"
        for c in CREW)
    return f"""<!DOCTYPE html>
<html lang="zh"><head><meta charset="utf-8">
<title>AI 员工值班室 — {job.title}</title>
<style>
body{{font-family:system-ui,sans-serif;background:#0b1220;color:#e8eefc;
margin:0;padding:32px}}h1{{font-size:22px}} .sub{{color:#93a4c4}}
.crewrow{{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}}
.crew{{background:#16213c;border:1px solid #26355c;border-radius:10px;
padding:10px 14px;display:flex;flex-direction:column}}
.crew span{{color:#93a4c4;font-size:12px}}
table{{border-collapse:collapse;width:100%;background:#101a30}}
th,td{{border:1px solid #26355c;padding:8px 10px;text-align:left;font-size:13px}}
.s-review{{color:#ffd166}}.s-done{{color:#3ddc97}}.s-working{{color:#6cb2ff}}
code{{color:#9fd0ff;font-size:11px}}
</style></head><body>
<h1>🎬 AI 员工值班室 · 任务看板</h1>
<p class="sub">{job.title} · {job.created_at} · Box 存储模式: {box_mode}
（key 在 Sprite 外，经 connector 访问）</p>
<div class="crewrow">{crew_cards}</div>
<table><tr><th>工单</th><th>员工</th><th>交付物</th><th>验收标准</th>
<th>状态</th><th>Box 产物</th></tr>
{rows}</table>
<p class="sub">最终生成点击由制作人本人完成；agent 只做到派发与准备。</p>
</body></html>"""


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser(description="AI 员工值班室 dispatch agent")
    ap.add_argument("--title", default="第1集《真千金回家》")
    ap.add_argument("--brief", default="真千金卫昭回镇北侯府，老夫人能听见她的心声，"
                                       "假千金卫婉当场翻车。需要：审剧本、分镜提示词、"
                                       "标题文案、批量生成清单。")
    ap.add_argument("--out", default="output")
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    box = BoxConnector(out / "box-mock")
    job = run_job(dispatch(args.title, args.brief), box)

    (out / "board.html").write_text(render_board_html(job, box.mode),
                                    encoding="utf-8")
    (out / "job.json").write_text(
        json.dumps(asdict(job), ensure_ascii=False, indent=2),
        encoding="utf-8")
    print(f"✅ 派工完成: {job.title}（Box 模式: {box.mode}）")
    for t in job.tickets:
        print(f"  {t.id} {t.assignee:<10} {t.status:<8} {t.deliverable}")
        print(f"       └─ {t.artifact}")
    print(f"📋 看板: {out/'board.html'}  数据: {out/'job.json'}")


if __name__ == "__main__":
    main()
