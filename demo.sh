#!/usr/bin/env bash
# Demo: dispatch one short-drama episode to the AI crew, store artifacts
# via the Box connector (local mock when BOX_CONNECTOR_URL is unset),
# and render the task board.
set -euo pipefail
cd "$(dirname "$0")"
python3 src/agent.py \
  --title "第1集《真千金回家》" \
  --brief "真千金卫昭回镇北侯府，老夫人能听见她的心声，假千金卫婉当场翻车。需要：审剧本、分镜提示词、标题文案、批量生成清单。" \
  --out output
echo
echo "Open output/board.html to see the task board."
