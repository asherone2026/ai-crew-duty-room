# AI Crew Duty Room（AI 员工值班室）

A resident dispatch agent for AI short-drama production: give it one episode
brief and it splits the work into tickets for a virtual crew (script review,
prompt polish, automation, copywriting), stores every script/storyboard
artifact in Box through a Sprites connector — so the API key never enters
the Sprite — and renders a live task board.

Built for **Fly.io Hack-mas** (Dec 26, 2026 – Jan 1, 2027). Runs as a
long-lived process on a Fly.io Sprite; uses the **Box connector**.

## How it works

1. **Input** — one episode task: outline / storyboard brief.
2. **Dispatch** — perper (the director agent) breaks it into tickets with
   deliverables + acceptance checks, assigned by crew specialty:
   ChatGPT reviews the script, DeepSeek checks plot logic, Gemini polishes
   storyboard prompts, 豆包 writes titles/copy, Codex builds the batch
   generation list, WorkBuddy handles scheduling/archiving, perper
   summarizes for final approval.
3. **Store** — each artifact is uploaded via the Box connector
   (`BOX_CONNECTOR_URL`); the Box API key lives outside the Sprite.
   Locally, with no connector URL set, it falls back to a mock Box folder
   so the whole flow runs offline.
4. **Board** — an HTML task board shows crew, tickets, statuses and the
   Box URI of every artifact. The final "generate" click always stays
   with the human producer.

## Run locally

```bash
./demo.sh            # or: python3 src/agent.py --title "..." --brief "..."
open output/board.html
python3 -m pytest tests/ -q
```

No dependencies beyond Python 3.10+ stdlib.

## Run on a Fly.io Sprite

```bash
# Inside the Sprite (created during Hack-mas):
git clone <this-repo> && cd flyio-hackmas
export BOX_CONNECTOR_URL=<box connector endpoint>   # key stays outside
python3 src/agent.py --title "EP1" --brief "..."
```

## Layout

- `src/agent.py` — dispatch engine, Box connector client, board renderer
- `demo.sh` — one-command demo
- `tests/test_agent.py` — dispatch / storage / board tests
- `SUBMISSION.md` — Hack-mas submission drafts (post copy, form fields)
