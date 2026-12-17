#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""저장소 검사: 스킬 규격, 지침 길이, 매니페스트, 배포 zip 구조, 개인정보.

python tools/validate.py     (문제가 있으면 종료 코드 1)
"""
from __future__ import annotations

import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ["gongmun-writer", "minwon-answer"]
problems: list[str] = []
notes: list[str] = []


def bad(msg):
    problems.append(msg)


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return None
    out = {}
    for ln in m.group(1).splitlines():
        mm = re.match(r"^([A-Za-z_-]+):\s*(.*)$", ln)
        if mm and not ln.startswith(" "):
            out[mm.group(1)] = mm.group(2).strip().strip('"')
    return out


def check_skills():
    for name in SKILLS:
        d = ROOT / "skills" / name
        p = d / "SKILL.md"
        if not p.exists():
            bad(f"{name}: SKILL.md 없음")
            continue
        text = p.read_text(encoding="utf-8")
        fm = frontmatter(text)
        if not fm:
            bad(f"{name}: 머리말(frontmatter) 없음")
            continue
        if fm.get("name") != name:
            bad(f"{name}: name({fm.get('name')})이 폴더 이름과 다름")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fm.get("name", "")) or len(fm.get("name", "")) > 64:
            bad(f"{name}: name 형식(소문자·숫자·하이픈, 64자 이하) 위반")
        desc = fm.get("description", "")
        if not desc:
            bad(f"{name}: description 없음")
        if len(desc) > 200:
            bad(f"{name}: description {len(desc)}자(200자 이하 권장, claude.ai 제한 대비)")
        if "<" in desc or ">" in desc:
            bad(f"{name}: description 에 < > 문자")
        n_lines = text.count("\n") + 1
        if n_lines > 500:
            bad(f"{name}: SKILL.md {n_lines}줄(500줄 이하)")
        notes.append(f"{name}: SKILL.md {n_lines}줄, description {len(desc)}자")
        # 본문에서 언급한 참고 파일이 실제로 있는지
        for ref in sorted(set(re.findall(r"`((?:references/)?\d{2}_[^`]+?\.md)`", text))):
            rp = d / "references" / Path(ref).name
            if not rp.exists():
                bad(f"{name}: 언급한 참고 파일 없음 — {ref}")
        for script in re.findall(r"scripts/([a-z_]+\.py)", text):
            if not (d / "scripts" / script).exists():
                bad(f"{name}: 언급한 스크립트 없음 — {script}")


def check_portable():
    for p in sorted((ROOT / "portable").glob("*.md")):
        n = len(p.read_text(encoding="utf-8"))
        notes.append(f"portable/{p.name}: {n:,}자")
        if n > 8000:
            bad(f"portable/{p.name}: {n:,}자(8,000자 초과 — ChatGPT·Copilot 지침 칸 제한)")


def check_manifests():
    try:
        cp = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        mk = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(encoding="utf-8"))
        pj = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        ag = json.loads((ROOT / ".agents" / "plugins" / "marketplace.json").read_text(encoding="utf-8"))
        json.loads((ROOT / "gemini-extension.json").read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        bad(f"매니페스트 JSON 오류: {e}")
        return
    names = {cp["name"], pj["name"], mk["plugins"][0]["name"], ag["plugins"][0]["name"]}
    if len(names) != 1:
        bad(f"플러그인 이름이 매니페스트마다 다름: {names}")
    versions = {cp["version"], pj["version"], mk["plugins"][0]["version"], mk["metadata"]["version"]}
    for name in SKILLS:
        fm = frontmatter((ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))
        m = re.search(r'version:\s*"?([\d.]+)', (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8"))
        if m:
            versions.add(m.group(1))
    if len(versions) != 1:
        bad(f"버전이 서로 다름: {versions}")
    for key in ("name", "owner", "plugins"):
        if key not in mk:
            bad(f"marketplace.json 에 {key} 없음")
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix == ".json" and "dist" not in p.parts and ".git" not in p.parts:
            if not re.fullmatch(r"[\x00-\x7f]+", p.name):
                bad(f"JSON 파일 이름에 ASCII 아닌 문자: {p.name}")


def source_files(skill):
    d = ROOT / "skills" / skill
    return {p.relative_to(d).as_posix(): p.read_bytes().replace(b"\r\n", b"\n")
            for p in d.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"}


def check_dist():
    dist = ROOT / "dist"
    if not dist.exists():
        bad("dist/ 없음 — python tools/build.py 실행")
        return
    for name in SKILLS:
        src = source_files(name)
        cz = dist / "claude" / f"claude-{name}.zip"
        gz = dist / "gemini" / f"gemini-{name}.zip"
        for z, prefix in ((cz, f"{name}/"), (gz, "")):
            if not z.exists():
                bad(f"{z.relative_to(ROOT)} 없음")
                continue
            with zipfile.ZipFile(z) as zf:
                got = {i.filename[len(prefix):]: zf.read(i) for i in zf.infolist() if not i.is_dir()}
                if any(not i.filename.startswith(prefix) for i in zf.infolist()):
                    bad(f"{z.name}: 맨 위 구조가 다름(기대: '{prefix or 'SKILL.md'}')")
            if "SKILL.md" not in got:
                bad(f"{z.relative_to(ROOT)}: SKILL.md 위치가 틀림")
            if got != src:
                diff = set(got) ^ set(src) or {k for k in src if got.get(k) != src[k]}
                bad(f"{z.relative_to(ROOT)}: 원본과 다름(다시 빌드 필요) — {sorted(diff)[:3]}")
    pz = dist / "plugin" / "gongmun-office-plugin.zip"
    if pz.exists():
        with zipfile.ZipFile(pz) as zf:
            names = zf.namelist()
        if names.count(".claude-plugin/plugin.json") != 1:
            bad("플러그인 zip: .claude-plugin/plugin.json 이 정확히 하나여야 함")
        if "plugin.json" not in names:
            bad("플러그인 zip: 맨 위 plugin.json 없음(ChatGPT·Codex 용)")
        for name in SKILLS:
            if f"skills/{name}/SKILL.md" not in names:
                bad(f"플러그인 zip: skills/{name}/SKILL.md 없음")
    else:
        bad("dist/plugin/gongmun-office-plugin.zip 없음")
    if not (dist / "project-pack.zip").exists():
        bad("dist/project-pack.zip 없음")


# 공개 저장소에 들어가면 안 되는 값(사용자·지역·민원인 정보)
PRIVATE = [
    r"평택", r"강주원", r"650-1576", r"piriv", r"kcy3385", r"piriver", r"carson", r"예체능정의",
    r"험프리스", r"@gmail\.com", r"@naver\.com", r"@korea\.kr", r"@goe\.go\.kr",
]
ALLOWED_NUMBERS = re.compile(r"1[A-Z]{2}-\d{4}-000000\d")


def check_private():
    for p in ROOT.rglob("*"):
        if not p.is_file() or ".git" in p.parts or p.suffix in (".png", ".zip", ".pyc"):
            continue
        if p.name == "validate.py":
            continue
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = p.relative_to(ROOT).as_posix()
        for pat in PRIVATE:
            for m in re.finditer(pat, text):
                bad(f"개인·지역 정보 의심: {rel} — ‘{m.group(0)}’")
        for m in re.finditer(r"1[A-Z]{2}-\d{4}-\d{7}", text):
            if not ALLOWED_NUMBERS.fullmatch(m.group(0)):
                bad(f"실제 민원 번호 의심: {rel} — {m.group(0)}")
        for m in re.finditer(r"(?<!\d)0\d{1,2}-[1-9]\d{2,3}-\d{4}(?!\d)", text):
            if "tests/" in rel:
                continue
            bad(f"실제 전화번호 의심: {rel} — {m.group(0)}")
        for m in re.finditer(r"(?<!\d)01[016789]-\d{3,4}-\d{4}(?!\d)", text):
            if "tests/" in rel or "scripts/" in rel:
                continue
            bad(f"휴대전화 번호 의심: {rel} — {m.group(0)}")


def main():
    check_skills()
    check_portable()
    check_manifests()
    check_dist()
    check_private()
    for n in notes:
        print("  " + n)
    if problems:
        print(f"\n문제 {len(problems)}건")
        for p in problems:
            print(" ✘ " + p)
        return 1
    print("\n✔ 검사 통과")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
