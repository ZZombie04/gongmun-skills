# -*- coding: utf-8 -*-
"""Claude Code 헤드리스(-p)로 플러그인을 실제로 불러 출력 시험을 한다.

python tests/eval/run_claude.py <claude 실행 파일> G2 G3 G6 M2 M3
결과: tests/eval/runs/claude_<id>.md
"""
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = Path(__file__).resolve().parent / "runs"
NATURAL = {"G2"}  # 슬래시 명령 없이 자연어로만 요청해 자동 선택을 시험


def run(claude, item):
    skill = "minwon-answer" if item["kind"] == "minwon" else "gongmun-writer"
    prompt = item["prompt"] if item["id"] in NATURAL else f"/gongmun-office:{skill} {item['prompt']}"
    work = Path(tempfile.mkdtemp(prefix=f"gm_{item['id']}_"))
    cmd = [claude, "-p", prompt, "--plugin-dir", str(ROOT), "--output-format", "json",
           "--allowedTools", "Bash(python *)", "Bash(python3 *)", "Read", "Write", "Edit", "Skill"]
    r = subprocess.run(cmd, cwd=work, capture_output=True, text=True, encoding="utf-8", timeout=1200)
    try:
        data = json.loads(r.stdout)
        text = data.get("result", "")
        meta = {k: data.get(k) for k in ("num_turns", "duration_ms", "total_cost_usd", "is_error")}
    except json.JSONDecodeError:
        text, meta = r.stdout, {"parse_error": True, "stderr": r.stderr[-500:]}
    out = RUNS / f"claude_{item['id']}.md"
    out.write_text(f"<!-- {json.dumps(meta, ensure_ascii=False)} -->\n<!-- prompt: {prompt} -->\n\n{text}\n",
                   encoding="utf-8")
    return item["id"], meta


def main():
    claude = sys.argv[1]
    ids = set(sys.argv[2:])
    items = [i for i in json.loads((Path(__file__).parent / "prompts.json").read_text(encoding="utf-8"))
             if i["id"] in ids]
    RUNS.mkdir(exist_ok=True)
    with cf.ThreadPoolExecutor(max_workers=len(items)) as ex:
        for fid, meta in ex.map(lambda it: run(claude, it), items):
            print(fid, meta, flush=True)


if __name__ == "__main__":
    main()
