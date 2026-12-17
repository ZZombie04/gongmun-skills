#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""배포 묶음 만들기.

python tools/build.py

만드는 것(dist/)
  claude/claude-<스킬>.zip  Claude 스킬 올리기·ChatGPT 스킬 올리기용(zip 안 맨 위에 <스킬>/SKILL.md)
  gemini/gemini-<스킬>.zip  Gemini 스킬 올리기용(zip 맨 위에 SKILL.md)
  (내려받기 폴더에서 이름이 겹치지 않게 앞에 서비스 이름을 붙인다)
  plugin/gongmun-office-plugin.zip   Claude ‘플러그인 올리기’·ChatGPT ‘ZIP 파일 추가’용
                                     (.claude-plugin/plugin.json + plugin.json + skills/)
  project-pack/            스킬 기능이 없는 곳(프로젝트·Gem·Copilot)에 붙여 넣는 지침과 지식 파일
  project-pack.zip         위 폴더를 묶은 것
그리고 portable/통합_지침.md 를 두 지침에서 다시 만든다.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ["gongmun-writer", "minwon-answer"]
DIST = ROOT / "dist"
FIXED_TIME = (2026, 12, 17, 0, 0, 0)  # zip 안 파일 시각을 고정해 빌드할 때마다 같은 결과가 나오게 한다
SKIP = {"__pycache__", ".DS_Store", "Thumbs.db"}
LIMIT = 8000


def files_under(folder: Path):
    for p in sorted(folder.rglob("*")):
        if p.is_file() and not any(part in SKIP for part in p.parts) and p.suffix != ".pyc":
            yield p


def add(zf: zipfile.ZipFile, src: Path, arc: str):
    info = zipfile.ZipInfo(arc.replace("\\", "/"), date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (0o755 if src.suffix == ".py" else 0o644) << 16
    data = src.read_bytes()
    if src.suffix in (".md", ".py", ".json", ".txt"):
        data = data.replace(b"\r\n", b"\n")
    zf.writestr(info, data)


def build_skill_zips():
    for name in SKILLS:
        src = ROOT / "skills" / name
        (DIST / "claude").mkdir(parents=True, exist_ok=True)
        (DIST / "gemini").mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(DIST / "claude" / f"claude-{name}.zip", "w") as zf:
            for p in files_under(src):
                add(zf, p, f"{name}/{p.relative_to(src).as_posix()}")
        with zipfile.ZipFile(DIST / "gemini" / f"gemini-{name}.zip", "w") as zf:
            for p in files_under(src):
                add(zf, p, p.relative_to(src).as_posix())


def build_plugin_zip():
    (DIST / "plugin").mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(DIST / "plugin" / "gongmun-office-plugin.zip", "w") as zf:
        add(zf, ROOT / ".claude-plugin" / "plugin.json", ".claude-plugin/plugin.json")  # Claude
        add(zf, ROOT / "plugin.json", "plugin.json")  # ChatGPT·Codex(이식 가능한 Agent Plugins 형식)
        for icon in (".claude-plugin/icon.png", "assets/icon.png"):
            if (ROOT / icon).exists():
                add(zf, ROOT / icon, icon)
        add(zf, ROOT / "README.md", "README.md")
        add(zf, ROOT / "LICENSE", "LICENSE")
        for name in SKILLS:
            src = ROOT / "skills" / name
            for p in files_under(src):
                add(zf, p, f"skills/{name}/{p.relative_to(src).as_posix()}")


def merged_knowledge(skill: str, title: str) -> str:
    refs = sorted((ROOT / "skills" / skill / "references").glob("*.md"))
    parts = [f"# {title}\n\n이 파일은 `{skill}` 스킬의 참고 파일 {len(refs)}개를 한 파일로 합친 것이다.\n"]
    for p in refs:
        body = p.read_text(encoding="utf-8").strip()
        parts.append("\n\n---\n\n" + body + "\n")
    return "".join(parts)


def build_combined_instructions() -> str:
    a = (ROOT / "portable" / "공문작성_지침.md").read_text(encoding="utf-8").strip()
    b = (ROOT / "portable" / "국민신문고답변_지침.md").read_text(encoding="utf-8").strip()

    def demote(text):
        text = re.sub(r"(?m)^# .*\n+", "", text, count=1)
        return re.sub(r"(?m)^## ", "### ", text)

    head = ("# 공문·국민신문고 도우미 통합 지침\n\n"
            "국민신문고·민원 답변이면 B를, 그 밖의 공문 작성·검토면 A를 따른다.\n")
    out = head + "\n## A. 공문 작성\n\n" + demote(a) + "\n\n## B. 국민신문고 답변\n\n" + demote(b) + "\n"
    if len(out) > LIMIT:
        # 길이 제한을 넘으면 표의 구분선 공백 등 군더더기를 줄인다
        out = re.sub(r"[ \t]+\n", "\n", out)
    return out


def build_project_pack():
    pack = DIST / "project-pack"
    if pack.exists():
        shutil.rmtree(pack)
    pack.mkdir(parents=True)
    shutil.copy(ROOT / "portable" / "공문작성_지침.md", pack / "지침_공문작성.md")
    shutil.copy(ROOT / "portable" / "국민신문고답변_지침.md", pack / "지침_국민신문고답변.md")
    shutil.copy(ROOT / "portable" / "통합_지침.md", pack / "지침_통합.md")
    (pack / "지식_공문작성.md").write_text(merged_knowledge("gongmun-writer", "공문 작성 지식 파일"), encoding="utf-8")
    (pack / "지식_국민신문고답변.md").write_text(merged_knowledge("minwon-answer", "국민신문고 답변 지식 파일"),
                                             encoding="utf-8")
    (pack / "읽어보기.txt").write_text(
        "스킬 기능이 없는 AI(ChatGPT 프로젝트, Gemini Gem, Claude 프로젝트, Copilot 에이전트)에 쓰는 묶음입니다.\n"
        "1) 지침_*.md 중 하나의 내용을 전부 복사해 ‘지침(Instructions)’ 칸에 붙여 넣습니다.\n"
        "   공문만 쓰면 지침_공문작성, 민원 답변만 쓰면 지침_국민신문고답변, 둘 다 쓰면 지침_통합.\n"
        "2) 지식_*.md 파일을 ‘파일(Knowledge)’에 올립니다.\n"
        "자세한 방법: https://github.com/ZZombie04/gongmun-skills/tree/main/docs\n", encoding="utf-8")
    with zipfile.ZipFile(DIST / "project-pack.zip", "w") as zf:
        for p in sorted(pack.iterdir()):
            add(zf, p, f"project-pack/{p.name}")


def main():
    combined = build_combined_instructions()
    (ROOT / "portable" / "통합_지침.md").write_text(combined, encoding="utf-8")
    if DIST.exists():
        for sub in ("claude", "gemini", "plugin"):
            shutil.rmtree(DIST / sub, ignore_errors=True)
    build_skill_zips()
    build_plugin_zip()
    build_project_pack()
    print("만든 파일:")
    for p in sorted(DIST.rglob("*.zip")):
        print(f"  {p.relative_to(ROOT).as_posix()}  {p.stat().st_size:,} bytes")
    for p in sorted((ROOT / "portable").glob("*.md")):
        n = len(p.read_text(encoding="utf-8"))
        print(f"  {p.relative_to(ROOT).as_posix()}  {n:,}자{'  ← 8,000자 초과!' if n > LIMIT else ''}")


if __name__ == "__main__":
    sys.exit(main())
