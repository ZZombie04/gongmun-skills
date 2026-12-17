#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""공문 표기 검사기 (gongmun_check.py)

파이썬 표준 라이브러리만 쓴다. 인터넷 연결이 필요 없다.
Claude·ChatGPT·Gemini의 코드 실행 환경, 개인 PC 어디서나 돈다.

사용법
    python gongmun_check.py 본문.txt                # 검사
    python gongmun_check.py 답변.md                 # 마크다운이면 코드 블록만 골라 검사
    python gongmun_check.py 본문.txt --title "[제출] 2027 ○○ 조사"
    python gongmun_check.py 본문.txt --fix 고친본문.txt   # 확실한 것만 자동 교정
    python gongmun_check.py 본문.txt --json         # 결과를 JSON으로
    echo "..." | python gongmun_check.py -          # 표준 입력

검사 결과 수준
    오류: 규정·표기법에 어긋남. 반드시 고친다.
    주의: 고치는 것이 좋음. 문맥을 보고 판단한다.
    참고: 권장 사항.
종료 코드: 오류가 있으면 1, 없으면 0
"""
from __future__ import annotations

import argparse
import datetime as _dt
import io
import json
import re
import sys

WEEK = "월화수목금토일"
SCHOOL_HEADS = ("제출", "협조", "설문", "출장", "연수", "공모")
BANNED_HEADS = ("알림", "안내", "홍보", "공지", "긴급", "필독", "중요", "공유")
TILDES = "~∼〜～"

# ---------------------------------------------------------------- 결과 형식


class Finding:
    __slots__ = ("level", "code", "line", "msg", "text", "fix", "block")

    def __init__(self, level, code, line, msg, text="", fix="", block=0):
        self.level, self.code, self.line = level, code, line
        self.msg, self.text, self.fix, self.block = msg, text, fix, block

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__slots__}


# ---------------------------------------------------------------- 한글 금액


_KDIG = {"영": 0, "공": 0, "일": 1, "이": 2, "삼": 3, "사": 4, "오": 5,
         "육": 6, "칠": 7, "팔": 8, "구": 9}
_KSMALL = {"십": 10, "백": 100, "천": 1000}
_KBIG = {"만": 10 ** 4, "억": 10 ** 8, "조": 10 ** 12}


def parse_korean_amount(s: str):
    """'일십일만삼천오백육십' → 113560. 읽을 수 없으면 None."""
    s = s.replace(" ", "")
    if not s:
        return None
    total = section = num = 0
    for ch in s:
        if ch in _KDIG:
            num = _KDIG[ch]
        elif ch in _KSMALL:
            section += (num or 1) * _KSMALL[ch]
            num = 0
        elif ch in _KBIG:
            section += num
            total += (section or 1) * _KBIG[ch]
            section = num = 0
        else:
            return None
    return total + section + num


def korean_amount(n: int) -> str:
    """113560 → '일십일만삼천오백육십' (공문 금액 표기: ‘일’을 생략하지 않음)."""
    if n == 0:
        return "영"
    digits = "영일이삼사오육칠팔구"
    units = ["", "십", "백", "천"]
    bigs = ["", "만", "억", "조"]
    out = []
    g = 0
    while n > 0:
        chunk = n % 10000
        n //= 10000
        if chunk:
            s = ""
            for i in range(3, -1, -1):
                d = (chunk // (10 ** i)) % 10
                if d:
                    s += digits[d] + units[i]
            out.append(s + bigs[g])
        g += 1
    return "".join(reversed(out))


# ---------------------------------------------------------------- 입력 나누기


FENCE = re.compile(r"^(```+|~~~+)\s*([^\n`]*)$")


def split_blocks(text: str):
    """마크다운이면 코드 블록 목록을, 아니면 전체를 한 블록으로 돌려준다.
    각 항목: (시작 줄 번호(1부터), 블록 글, 정보 문자열)"""
    lines = text.splitlines()
    blocks, cur, start, info, fence = [], None, 0, "", None
    for i, ln in enumerate(lines, 1):
        m = FENCE.match(ln.strip())
        if cur is None and m:
            fence, info, cur, start = m.group(1), m.group(2).strip(), [], i + 1
            continue
        if cur is not None and ln.strip().startswith(fence[:3]) and ln.strip().strip(fence[0]) == "":
            blocks.append((start, "\n".join(cur), info))
            cur = None
            continue
        if cur is not None:
            cur.append(ln)
    if not blocks:
        return [(1, text, "")]
    return blocks


# ---------------------------------------------------------------- 날짜·시각


FULL_DATE = re.compile(
    r"(?<![\d.])(?P<y>(?:19|20)\d{2})(?P<s1>\s*)\.(?P<s2>\s*)(?P<m>\d{1,2})(?P<s3>\s*)\.(?P<s4>\s*)"
    r"(?P<d>\d{1,2})(?![\d:])(?P<dot>\s*\.)?(?P<wk>\s*\((?P<w>[월화수목금토일])(?:요일)?\))?")
DASH_DATE = re.compile(r"(?<![\d\-])((?:19|20)\d{2})[-/](\d{1,2})[-/](\d{1,2})(?![\d\-])")
PART_DATE = re.compile(
    r"(?<![\d.])(?P<m>\d{1,2})\.(?P<s>\s*)(?P<d>\d{1,2})(?P<dot>\.?)(?P<wk>\s*\((?P<w>[월화수목금토일])\))")
PART_DATE_RANGE = re.compile(r"[∼~〜～]\s*(?P<m>\d{1,2})\.\s*(?P<d>\d{1,2})\.")
KOR_DATE = re.compile(r"((?:19|20)\d{2})년\s*(\d{1,2})월\s*(\d{1,2})일")
KOR_MD = re.compile(r"(?<![\d년])\b(\d{1,2})월\s*(\d{1,2})일(?:\s*\(([월화수목금토일])\))?")


def _valid(y, m, d):
    try:
        return _dt.date(y, m, d)
    except ValueError:
        return None


def _guess_year(lines):
    """연도를 적지 않은 글: 올해·내년·작년 중 요일이 가장 많이 맞는 해로 본다."""
    parts = [(int(m.group("m")), int(m.group("d")), m.group("w")) for ln in lines for m in PART_DATE.finditer(ln)]
    today = _dt.date.today().year
    best, score = today, -1
    for y in (today, today + 1, today - 1):
        s = sum(1 for mo, d, w in parts if _valid(y, mo, d) and WEEK[_valid(y, mo, d).weekday()] == w)
        if s > score:
            best, score = y, s
    return best


def check_dates(lines, out, ctx):
    years = []
    for ln in lines:
        years += [int(y) for y in re.findall(r"(?<!\d)((?:19|20)\d{2})\.\s*\d{1,2}\.", ln)]
    doc_year = ctx.get("year") or (max(set(years), key=years.count) if years else _guess_year(lines))

    for no, ln in lines_enum(lines):
        last_year = None
        for m in FULL_DATE.finditer(ln):
            y, mo, d = int(m.group("y")), int(m.group("m")), int(m.group("d"))
            last_year = y
            raw = m.group(0)
            canon = f"{y}. {mo}. {d}."
            if m.group("w"):
                canon += f"({m.group('w')})"
            dt = _valid(y, mo, d)
            if dt is None:
                out.append(Finding("오류", "D00", no, f"없는 날짜입니다: {raw.strip()}", raw))
                continue
            bad_space = (m.group("s1") or m.group("s3")) or m.group("s2") != " " or m.group("s4") != " "
            zero = m.group("m").startswith("0") or m.group("d").startswith("0")
            no_dot = not m.group("dot") or m.group("dot").strip() != "." or m.group("dot") != "."
            wk_space = m.group("wk") is not None and m.group("wk")[0].isspace()
            # '2027. 3.' 처럼 일이 없는 표기는 FULL_DATE에 걸리지 않는다
            if bad_space or zero or (no_dot and not _followed_by_time_only(ln, m)) or wk_space:
                why = []
                if bad_space:
                    why.append("마침표 뒤 한 칸")
                if zero:
                    why.append("월·일 앞 0 생략")
                if no_dot:
                    why.append("‘일’ 자리 마침표")
                if wk_space:
                    why.append("요일 괄호는 붙여 씀")
                out.append(Finding("오류", "D01", no, "날짜 표기: " + ", ".join(why), raw.strip(), canon))
            if m.group("w"):
                real = WEEK[dt.weekday()]
                if real != m.group("w"):
                    out.append(Finding("오류", "D02", no,
                                       f"요일이 틀렸습니다: {y}. {mo}. {d}.은 {real}요일입니다",
                                       raw.strip(), f"{y}. {mo}. {d}.({real})"))
        for m in DASH_DATE.finditer(ln):
            y, mo, d = map(int, m.groups())
            if _valid(y, mo, d):
                out.append(Finding("오류", "D01", no, "날짜는 ‘2027. 3. 2.’처럼 마침표로 씁니다",
                                   m.group(0), f"{y}. {mo}. {d}."))
        # 연도 없는 날짜(요일이 붙은 것만 검사)
        for m in PART_DATE.finditer(ln):
            if _inside_full(ln, m.start()):
                continue
            mo, d = int(m.group("m")), int(m.group("d"))
            y = _year_before(ln, m.start()) or last_year or doc_year
            dt = _valid(y, mo, d)
            if dt is None:
                continue
            raw = m.group(0)
            canon = f"{mo}. {d}.({m.group('w')})"
            if m.group("s") != " " or m.group("dot") != "." or m.group("wk")[0].isspace() or \
                    m.group("m").startswith("0") or m.group("d").startswith("0"):
                out.append(Finding("오류", "D01", no, "날짜 표기(마침표 뒤 한 칸·‘일’ 자리 마침표·괄호 붙임)",
                                   raw.strip(), canon))
            real = WEEK[dt.weekday()]
            if real != m.group("w"):
                out.append(Finding("오류", "D02", no,
                                   f"요일이 틀렸습니다: {y}. {mo}. {d}.은 {real}요일입니다(연도 {y} 기준)",
                                   raw.strip(), f"{mo}. {d}.({real})"))
        for m in KOR_DATE.finditer(ln):
            y, mo, d = map(int, m.groups())
            out.append(Finding("주의", "D03", no, "공문 날짜는 숫자와 마침표로 씁니다",
                               m.group(0), f"{y}. {mo}. {d}."))
        for m in KOR_MD.finditer(ln):
            if KOR_DATE.search(ln[max(0, m.start() - 6):m.end()]):
                continue
            mo, d = int(m.group(1)), int(m.group(2))
            if 1 <= mo <= 12 and 1 <= d <= 31:
                out.append(Finding("참고", "D03", no, "공문 본문 날짜는 ‘3. 2.’처럼 숫자와 마침표로 씁니다",
                                   m.group(0), f"{mo}. {d}."))
        # 물결표 띄어쓰기
        for m in re.finditer(r"(\S)( +)([" + TILDES + r"])( *)(\S)|(\S)([" + TILDES + r"])( +)(\S)", ln):
            seg = m.group(0)
            out.append(Finding("오류", "D04", no, "물결표(∼)는 앞뒤를 붙여 씁니다", seg,
                               re.sub(r"\s*([" + TILDES + r"])\s*", r"\1", seg)))


def _followed_by_time_only(ln, m):
    return False


def _inside_full(ln, pos):
    for m in FULL_DATE.finditer(ln):
        if m.start() <= pos < m.end():
            return True
    return False


def _year_before(ln, pos):
    ys = [int(y) for y in re.findall(r"((?:19|20)\d{2})\.\s*\d{1,2}\.", ln[:pos])]
    return ys[-1] if ys else None


TIME_AMPM = re.compile(r"(오전|오후|낮|밤|저녁|새벽)\s*(\d{1,2})시(?:\s*(\d{1,2})분|\s*반)?")
TIME_SI = re.compile(r"(?<![\d.:])(\d{1,2})시(?:\s*(\d{1,2})분)?(?![가-힣])")
TIME_SI_KO = re.compile(r"(?<![\d.:])(\d{1,2})시(\s*(\d{1,2})분)?(?=까지|부터|에|~|∼|\s|$|,|\))")
TIME_HM = re.compile(r"(?<![\d:])(\d{1,2}):(\d{2})(?![\d:])")


def check_times(lines, out):
    for no, ln in lines_enum(lines):
        for m in TIME_AMPM.finditer(ln):
            h = int(m.group(2))
            mi = int(m.group(3) or (30 if "반" in m.group(0) else 0))
            if m.group(1) in ("오후", "저녁", "밤") and h < 12:
                h += 12
            fix = f"{h:02d}:{mi:02d}"
            out.append(Finding("오류", "T01", no, "시각은 24시각제로 씁니다", m.group(0), fix))
        for m in TIME_SI_KO.finditer(ln):
            if TIME_AMPM.search(ln[max(0, m.start() - 4):m.end()]):
                continue
            h = int(m.group(1))
            mi = int(m.group(3) or 0)
            if h > 24:
                continue
            out.append(Finding("주의", "T01", no, "시각은 ‘14:00’처럼 쌍점으로 씁니다", m.group(0).strip(),
                               f"{h:02d}:{mi:02d}"))
        for m in TIME_HM.finditer(ln):
            h, mi = int(m.group(1)), int(m.group(2))
            before = ln[max(0, m.start() - 6):m.start()]
            if "http" in before or "☏" in before:
                continue
            if h > 24 or mi > 59:
                out.append(Finding("오류", "T03", no, "없는 시각입니다", m.group(0)))
            elif len(m.group(1)) == 1:
                out.append(Finding("주의", "T02", no, "시가 한 자리면 0을 붙입니다(08:30)", m.group(0),
                                   f"0{m.group(0)}"))


# ---------------------------------------------------------------- 금액


AMOUNT = re.compile(r"금(\s*)([\d,]+)원\s*\(\s*금?\s*([영공일이삼사오육칠팔구십백천만억조\s]+?)\s*원?\s*(정)?\)")


def check_amounts(lines, out):
    for no, ln in lines_enum(lines):
        for m in AMOUNT.finditer(ln):
            num = int(m.group(2).replace(",", ""))
            kor = parse_korean_amount(m.group(3))
            good = f"금{num:,}원(금{korean_amount(num)}원)"
            if kor is None or kor != num:
                out.append(Finding("오류", "M01", no,
                                   f"금액의 숫자와 한글이 다릅니다(숫자 {num:,}원)", m.group(0), good))
            elif m.group(1) or not re.match(r"금[\d,]+원\(금", m.group(0)):
                out.append(Finding("주의", "M02", no, "금액은 ‘금1,000원(금일천원)’처럼 붙여 씁니다",
                                   m.group(0), good))
            if num >= 1000 and "," not in m.group(2):
                out.append(Finding("주의", "M02", no, "금액은 세 자리마다 쉼표를 찍습니다", m.group(0), good))
        if "단위" not in ln:
            for m in re.finditer(r"(?<![\d,])(\d[\d,]*)\s?천원", ln):
                out.append(Finding("참고", "M03", no, "‘천원’ 단위는 읽기 어렵습니다. 본문에서는 ‘345,000원’처럼 씁니다",
                                   m.group(0)))


# ---------------------------------------------------------------- 쌍점·붙임·끝


def check_punct(lines, out):
    for no, ln in lines_enum(lines):
        for m in re.finditer(r"([가-힣A-Za-z\)])(\s+):", ln):
            out.append(Finding("오류", "C01", no, "쌍점(:) 앞은 붙여 씁니다", m.group(0),
                               m.group(1) + ":"))
        for m in re.finditer(r"([가-힣\)])(:)(?=[^\s/\d])", ln):
            out.append(Finding("오류", "C01", no, "쌍점(:) 뒤는 한 칸 띄웁니다", ln[m.start():m.end() + 1],
                               m.group(1) + ": " + ln[m.end():m.end() + 1]))
        for m in re.finditer(r"([가-힣\)])(:)(?=\d)", ln):
            # '일시:2027' 같은 경우(시각 14:00은 앞이 숫자라 걸리지 않음)
            out.append(Finding("오류", "C01", no, "쌍점(:) 뒤는 한 칸 띄웁니다", ln[m.start():m.end() + 2],
                               m.group(1) + ": " + ln[m.end():m.end() + 2]))
        if "**" in ln or re.match(r"^\s{0,3}#{1,6}\s", ln):
            out.append(Finding("주의", "L01", no, "본문에 마크다운 기호(**, #)가 들어 있습니다", ln.strip()[:30]))
        if re.search(r"['\"]", ln) and not re.search(r"https?://", ln):
            out.append(Finding("참고", "Q01", no, "곧은 따옴표 대신 둥근 따옴표(‘ ’ “ ”)를 씁니다",
                               ln.strip()[:40], smart_quotes(ln).strip()[:40]))
        for m in re.finditer(r"(\(\s*(?:19|20)\d{2}\.\s*\d{1,2}\.\s*\d{1,2}\.?\s*\))호", ln):
            out.append(Finding("참고", "R01", no, "관련 문서 번호 뒤 ‘호’는 쓰지 않습니다", m.group(0), m.group(1)))


ATTACH_HEAD = re.compile(r"^(\s*)붙\s*임(\s*:?\s*)(.*)$")
ITEM_QTY = re.compile(r"\d+\s?(부|매|권|개|건|점|장|식|종|편|매씩|부씩)\.\s*$")


def check_attach_end(lines, out, ctx):
    n = len(lines)
    attach_rows = []
    in_attach = False
    end_line = None
    for no, ln in lines_enum(lines):
        m = ATTACH_HEAD.match(ln)
        if m and not ln.strip().startswith("붙임과") and not re.match(r"^\s*붙임\s*\d+\s*(참조|과|의)", ln):
            in_attach = True
            sep, rest = m.group(2), m.group(3)
            if ":" in sep:
                out.append(Finding("오류", "A01", no, "‘붙임’ 뒤에는 쌍점을 쓰지 않습니다", ln.strip()[:20],
                                   "붙임  " + rest.lstrip()[:16]))
            elif sep != "  ":
                out.append(Finding("주의", "A02", no, "‘붙임’ 뒤는 2타(공백 두 칸)를 띄웁니다", ln.strip()[:20],
                                   "붙임  " + rest.lstrip()[:16]))
            attach_rows.append((no, rest.strip()))
            if "끝" in rest:
                in_attach = False
            continue
        if in_attach:
            s = ln.strip()
            if not s:
                in_attach = False
                continue
            if re.match(r"^\d+\.\s", s):
                attach_rows.append((no, s))
                if "끝" in s:
                    in_attach = False
                continue
            in_attach = False
    ctx["attach_lines"] = {r[0] for r in attach_rows}
    if attach_rows:
        numbered = [r for r in attach_rows if re.match(r"^\d+\.\s", r[1])]
        if len(attach_rows) == 1 and numbered:
            out.append(Finding("주의", "A03", attach_rows[0][0], "첨부물이 하나면 번호(1.)를 붙이지 않습니다",
                               attach_rows[0][1][:20]))
        if len(attach_rows) > 1 and len(numbered) != len(attach_rows):
            out.append(Finding("주의", "A03", attach_rows[0][0], "첨부물이 둘 이상이면 1. 2.로 번호를 붙입니다",
                               attach_rows[0][1][:20]))
        for no, row in attach_rows:
            body = re.sub(r"\s*끝\.?\s*$", "", row)
            if not ITEM_QTY.search(body):
                out.append(Finding("주의", "A04", no, "첨부물은 이름과 수량(○○ 1부.)으로 씁니다", row[:30]))

    # 끝 표시
    if ctx.get("no_end"):
        return
    end_hits = []
    for no, ln in lines_enum(lines):
        if re.search(r"(^|\s)끝\.?\s*$", ln) and not re.search(r"[가-힣]끝\.?\s*$", ln.rstrip()):
            end_hits.append(no)
        elif re.search(r"\S끝\.\s*$", ln) and re.search(r"[.)]끝\.\s*$", ln):
            end_hits.append(no)
    if not end_hits:
        if any(l.strip() for l in lines):
            out.append(Finding("오류", "E01", n, "본문 끝에 ‘끝.’ 표시가 없습니다(마지막 글자 뒤 두 칸 띄우고 ‘끝.’)",
                               ""))
        return
    no = end_hits[-1]
    end_line = no
    ln = lines[no - 1]
    stripped = ln.rstrip()
    if not stripped.endswith("끝."):
        out.append(Finding("오류", "E02", no, "‘끝’ 뒤에 마침표를 찍습니다", stripped[-12:],
                           stripped[:-1] + "끝." if stripped.endswith("끝") else ""))
    body = re.sub(r"끝\.?$", "", stripped)
    if body.strip():
        gap = len(body) - len(body.rstrip(" "))
        if gap != 2 or "\t" in body[-3:]:
            out.append(Finding("오류", "E02", no, "마지막 글자와 ‘끝.’ 사이는 두 칸(2타)을 띄웁니다",
                               stripped[-14:], body.rstrip() + "  끝."))
    else:
        prev = ""
        for k in range(no - 2, -1, -1):
            if lines[k].strip():
                prev = lines[k].strip()
                break
        after_table = prev.startswith(("[표", "|", "(표", "<표", "표 "))
        if not after_table:
            out.append(Finding("주의", "E02", no,
                               "‘끝.’은 본문(붙임) 마지막 글자 뒤에 두 칸 띄우고 같은 줄에 씁니다(표로 끝날 때만 다음 줄)",
                               stripped))
        elif len(body) != 2:
            out.append(Finding("주의", "E02", no, "표 아래 ‘끝.’은 왼쪽에서 두 칸 띄우고 씁니다", stripped,
                               "  끝."))
    # 끝 다음에 올 수 있는 것: 빈 줄, 발송 범위 문장
    for k in range(end_line, len(lines)):
        t = lines[k].strip()
        if not t:
            continue
        if t.startswith("본 문서는") or t.startswith("[학교실행표]") or t.startswith("|"):
            continue
        out.append(Finding("주의", "E03", k + 1, "‘끝.’ 아래에는 학교실행표시 말고 다른 글을 두지 않습니다",
                           t[:30]))
        break
    ctx["end_line"] = end_line


# ---------------------------------------------------------------- 항목 기호


KOR_SEQ = "가나다라마바사아자차카타파하거너더러머버서어저처커터퍼허고노도로모보소오조초코토포호"
CIRC_NUM = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
CIRC_KOR = "㉮㉯㉰㉱㉲㉳㉴㉵㉶㉷㉸㉹㉺㉻"

ITEM_PATTERNS = [
    (1, re.compile(r"^(\d{1,2})\.(\s*)(?=\S)")),
    (2, re.compile(r"^([" + KOR_SEQ + r"])\.(\s*)(?=\S)")),
    (3, re.compile(r"^(\d{1,2})\)(\s*)(?=\S)")),
    (4, re.compile(r"^([" + KOR_SEQ + r"])\)(\s*)(?=\S)")),
    (5, re.compile(r"^\((\d{1,2})\)(\s*)(?=\S)")),
    (6, re.compile(r"^\(([" + KOR_SEQ + r"])\)(\s*)(?=\S)")),
    (7, re.compile(r"^([" + CIRC_NUM + r"])(\s*)(?=\S)")),
    (8, re.compile(r"^([" + CIRC_KOR + r"])(\s*)(?=\S)")),
]


def _ordinal(level, sym):
    if level in (1, 3, 5):
        return int(sym)
    if level in (2, 4, 6):
        return KOR_SEQ.index(sym) + 1
    if level == 7:
        return CIRC_NUM.index(sym) + 1
    return CIRC_KOR.index(sym) + 1


def parse_item(ln):
    body = ln.lstrip(" ")
    indent = len(ln) - len(body)
    if body.startswith("\t"):
        return None
    # 날짜로 시작하는 줄(3. 2.(화) …)은 항목이 아니다
    if re.match(r"^\d{1,2}\.\s?\d{1,2}\.", body) or re.match(r"^(?:19|20)\d{2}\.", body):
        return None
    for level, pat in ITEM_PATTERNS:
        m = pat.match(body)
        if m:
            return level, m.group(1), m.group(2), indent, body
    return None


def check_items(lines, out, ctx):
    attach = ctx.get("attach_lines", set())
    items = []
    for no, ln in lines_enum(lines):
        if no in attach or not ln.strip():
            continue
        p = parse_item(ln)
        if p:
            items.append((no,) + p)
    if not items:
        return
    uses_indent = any(it[4] > 0 for it in items)
    # 기호 뒤 한 칸
    for no, level, sym, gap, indent, body in items:
        if gap != " ":
            mark = body[:len(body) - len(body.lstrip())] if False else body[:6]
            out.append(Finding("오류", "I01", no, "항목 기호와 내용 사이는 한 칸(1타) 띄웁니다", mark,
                               ""))
        if uses_indent and indent != 2 * (level - 1):
            out.append(Finding("주의", "I02", no,
                               f"들여쓰기: 이 단계({level}단계) 항목은 공백 {2 * (level - 1)}칸에서 시작합니다(지금 {indent}칸)",
                               body[:12]))
    # 순서·건너뜀·외톨이 항목
    stack = []  # [(level, last_ordinal, count, first_line)]

    def close_to(level):
        while stack and stack[-1][0] > level:
            lv, last, cnt, first = stack.pop()
            if cnt == 1:
                out.append(Finding("주의", "I04", first, "하위 항목이 하나뿐이면 기호를 붙이지 않습니다", ""))

    prev_level = 0
    for no, level, sym, gap, indent, body in items:
        try:
            ordv = _ordinal(level, sym)
        except ValueError:
            continue
        if level > prev_level + 1 and prev_level != 0:
            out.append(Finding("주의", "I05", no,
                               "항목 단계를 건너뛰었습니다(1. → 가. → 1) → 가) → (1) → (가) → ① → ㉮)", body[:12]))
        close_to(level)
        if stack and stack[-1][0] == level:
            lv, last, cnt, first = stack[-1]
            if ordv != last + 1:
                out.append(Finding("주의", "I03", no, f"항목 번호가 이어지지 않습니다(앞 번호 다음이어야 함)", body[:12]))
            stack[-1] = (lv, ordv, cnt + 1, first)
        else:
            if ordv != 1:
                out.append(Finding("주의", "I03", no, "항목은 첫 번호(1., 가., 1) …)부터 시작합니다", body[:12]))
            stack.append((level, ordv, 1, no))
        prev_level = level
    close_to(1)
    if stack and stack[0][0] == 1 and stack[0][2] == 1 and len(items) > 0:
        out.append(Finding("참고", "I04", stack[0][3], "본문 항목이 하나뿐이면 ‘1.’을 붙이지 않습니다", ""))


# ---------------------------------------------------------------- 띄어쓰기·표현


SPACING = [
    (r"그 동안", "그동안"), (r"수 차례", "수차례"), (r"더욱 더", "더욱더"), (r"이 날(?=[^짜개씨])", "이날"),
    (r"(\d+)일 경(?![가-힣])", r"\1일경"), (r"귀 교", "귀교"), (r"귀 댁", "귀댁"),
    (r"(?<![가-힣])제 (\d)", r"제\1"), (r"(\d+)여명", r"\1여 명"), (r"(\d+)명 당", r"\1명당"),
    (r"일주일 가량", "일주일가량"), (r"내일 쯤", "내일쯤"), (r"두가지", "두 가지"), (r"세가지", "세 가지"),
    (r"각(\d)", r"각 \1"), (r"매학교", "매 학교"), (r"(\d+%)(이상|이하|미만|초과)", r"\1 \2"),
    (r"(\d+(?:년|개월|일|명|회|시간|분))(이상|이하|미만|초과|이내)", r"\1 \2"),
    (r"변동없음", "변동 없음"), (r"사용중(?=[인이에은을]|\s|$|\.)", "사용 중"), (r"진행중(?=[인이에은을]|\s|$|\.)", "진행 중"),
    (r"기한내", "기한 내"), (r"기간내", "기간 내"), (r"용도외", "용도 외"), (r"(\d+)일내", r"\1일 내"),
    (r"(참여|참석|참가|제출|신청|발생|변경|확정|필요|미제출|위반|접수|이용|사용|도착|출발|개최|미개최|우천)시(?=[\s,.)]|$|에)", r"\1 시"),
    (r"방과후(?!학교)", "방과 후"), (r"배치전", "배치 전"), (r"학교간", "학교 간"), (r"기관간", "기관 간"),
    (r"부서간", "부서 간"), (r"공모건", "공모 건"),
    (r"(\d+)(억|만|천)(원|개|명|권|건)", r"\1\2 \3"),
    (r"(할|될|볼|갈|줄|알|올|쓸|받을|드릴|있을|없을)수(?=\s|있|없|도)", r"\1 수"),
    (r"(실시|추진|운영|제출|참여|참석|협조|검토|확인|안내|보고|신청|지원|개최|시행|작성|구성|활용) (할|하는|한|하여|하고|하오니|합니다|하기|하였|하시기|해)",
     r"\1\2"),
    (r"(\d+\.\s?\d+\.\s?(?:\([월화수목금토일]\))?) (까지|부터)", r"\1\2"),
    (r"([가-힣]{2,4})씨(?=[\s,.]|$)", None),
]

STYLE = [
    ("주의", "W01", r"할 것\.?\s*$|할 것(?=[,.])", "‘…할 것’은 권위적 표현입니다", "…하여 주시기 바랍니다"),
    ("주의", "W01", r"하기 바람|바람\.\s*$", "‘…하기 바람’은 권위적 표현입니다", "…하시기 바랍니다"),
    ("주의", "W01", r"(?<![가-힣])토록|하도록 할 것", "‘…토록’은 ‘…하도록’으로 씁니다", "…하도록"),
    ("주의", "W01", r"협조 바랍니다", "‘협조 바랍니다’보다 ‘협조하여 주시기 바랍니다’", "협조하여 주시기 바랍니다"),
    ("주의", "W01", r"요망", "‘요망’은 권위적 표현입니다", "…하여 주시기 바랍니다"),
    ("참고", "W02", r"금번|금회", "행정 투 한자어", "이번"),
    ("참고", "W02", r"금일(?![십백천만억조원])", "행정 투 한자어", "오늘"),
    ("참고", "W02", r"명일", "행정 투 한자어", "내일"),
    ("참고", "W02", r"작일", "행정 투 한자어", "어제"),
    ("참고", "W02", r"익일", "행정 투 한자어", "다음 날"),
    ("참고", "W02", r"익월", "행정 투 한자어", "다음 달"),
    ("참고", "W02", r"금년", "행정 투 한자어", "올해"),
    ("참고", "W02", r"상기(?!시|하|되|해)", "행정 투 한자어", "위"),
    ("참고", "W02", r"하기와 같이", "행정 투 한자어", "아래와 같이(다음과 같이)"),
    ("주의", "W02", r"의거", "‘의거’는 ‘따라’로 씁니다", "따라"),
    ("참고", "W02", r"기 시행", "행정 투 한자어", "이미 시행한"),
    ("참고", "W02", r"만전을 기", "행정 투 표현", "최선을 다"),
    ("참고", "W02", r"필히", "행정 투 한자어", "반드시"),
    ("참고", "W02", r"시건", "행정 투 한자어", "잠금"),
    ("참고", "W02", r"내방", "행정 투 한자어", "방문"),
    ("참고", "W02", r"적의 조치", "행정 투 표현", "알맞게 조치"),
    ("참고", "W02", r"수범 ?사례", "행정 투 한자어", "모범 사례"),
    ("참고", "W02", r"지득", "행정 투 한자어", "알게 됨"),
    ("참고", "W02", r"을 득하|를 득하|승인득", "행정 투 표현", "받다"),
    ("참고", "W02", r"첨부와 같이", "공문에서는 ‘붙임과 같이’", "붙임과 같이"),
    ("참고", "W02", r"에 있어서|함에 있어", "번역 투", "에서 / 할 때"),
    ("주의", "W02", r"되어지|되어진", "이중 피동", "되다"),
    ("참고", "W02", r"하도록 하겠습니다", "군더더기", "하겠습니다"),
    ("주의", "W03", r"맞이하는 (기관|학교|쪽)", "풀어 쓴 새 말입니다", "주관 기관·개최교"),
    ("주의", "W03", r"받는 곳|보내는 곳", "풀어 쓴 새 말입니다", "수신 기관·발신 기관"),
    ("주의", "W03", r"데리고 가는|이끄는 (교사|선생님)", "풀어 쓴 새 말입니다", "인솔교사"),
    ("주의", "W03", r"담당 선생님", "공문 용어로 씁니다", "담당교사"),
    ("주의", "W03", r"아이들", "공문에서는 ‘학생’으로 씁니다", "학생"),
    ("주의", "W03", r"(호스트|파트너|스폰서) ?(학교|기관)?", "외래어 대신 공문 용어", "개최교·교류 학교·후원 기관"),
]


def check_spacing_style(lines, out):
    for no, ln in lines_enum(lines):
        plain = _strip_quoted(ln)
        for pat, rep in SPACING:
            for m in re.finditer(pat, plain):
                if rep is None:
                    out.append(Finding("참고", "S01", no, "호칭어 ‘씨’는 띄어 씁니다", m.group(0),
                                       m.group(0)[:-1] + " 씨"))
                    continue
                fix = re.sub(pat, rep, m.group(0))
                if fix != m.group(0):
                    out.append(Finding("주의", "S01", no, "띄어쓰기", m.group(0), fix))
        for level, code, pat, msg, fix in STYLE:
            for m in re.finditer(pat, plain):
                out.append(Finding(level, code, no, msg, m.group(0), fix))


def _strip_quoted(ln):
    return re.sub(r"[‘“「『\"'][^’”」』\"']*[’”」』\"']", lambda m: " " * len(m.group(0)), ln)


# ---------------------------------------------------------------- 제목·공문표시제


def check_title(title, out, ctx):
    if not title:
        return
    t = title.strip()
    m = re.match(r"^\[([^\]]+)\](\s*)", t)
    if m:
        head = m.group(1).strip()
        if head in BANNED_HEADS:
            out.append(Finding("오류", "H01", 0, f"제목 머리말 [{head}]은 쓰지 않습니다(공문표시제 6종만)", t[:20],
                               "[제출]·[협조]·[설문]·[출장]·[연수]·[공모] 중 하나"))
        elif head not in SCHOOL_HEADS:
            out.append(Finding("주의", "H01", 0, f"[{head}]는 공문표시제 6종 머리말이 아닙니다", t[:20]))
        else:
            ctx["school"] = True
            if m.group(2) != " ":
                out.append(Finding("참고", "H02", 0, "머리말 뒤는 한 칸 띄웁니다", t[:20],
                                   f"[{head}] " + t[m.end():][:14]))
    if t.endswith("."):
        out.append(Finding("주의", "H03", 0, "제목 끝에는 마침표를 찍지 않습니다", t[-10:]))
    if len(t) > 60:
        out.append(Finding("참고", "H04", 0, f"제목이 깁니다({len(t)}자). 40자 안팎으로 줄입니다", t[:20]))


def check_school_mark(lines, out, ctx):
    if not ctx.get("school"):
        return
    has = any(l.strip().startswith("본 문서는") for l in lines)
    if not has:
        out.append(Finding("주의", "H05", len(lines),
                           "학교로 가는 공문입니다. ‘끝.’ 다음 줄에 ‘본 문서는 … 발송합니다.’와 학교실행표를 넣습니다", ""))


# ---------------------------------------------------------------- 보조


def lines_enum(lines):
    for i, ln in enumerate(lines, 1):
        yield i, ln


def smart_quotes(s: str) -> str:
    out = []
    for i, ch in enumerate(s):
        prev = s[i - 1] if i else " "
        nxt = s[i + 1] if i + 1 < len(s) else " "
        if ch == "'":
            if prev.isspace() or prev in "([{<「『“‘":
                out.append("’" if nxt.isdigit() else "‘")
            else:
                out.append("’")
        elif ch == '"':
            out.append("“" if (prev.isspace() or prev in "([{<「『‘") else "”")
        else:
            out.append(ch)
    return "".join(out)


def check_text(text, title=None, year=None, school=None, no_end=False):
    lines = text.splitlines()
    out = []
    ctx = {"year": year, "no_end": no_end}
    if school:
        ctx["school"] = True
    check_title(title, out, ctx)
    check_dates(lines, out, ctx)
    check_times(lines, out)
    check_amounts(lines, out)
    check_punct(lines, out)
    check_attach_end(lines, out, ctx)
    check_items(lines, out, ctx)
    check_spacing_style(lines, out)
    if not no_end:
        check_school_mark(lines, out, ctx)
    out.sort(key=lambda f: (f.line, {"오류": 0, "주의": 1, "참고": 2}[f.level]))
    return out


def check_document(text, title=None, year=None, school=None, attachment=False):
    """마크다운 답변 전체를 받아 코드 블록별로 검사한다.
    한 줄짜리 블록은 제목으로 보고 다음 블록(본문)의 제목으로 쓴다."""
    blocks = split_blocks(text)
    results = []
    if title:
        results += check_text("", title=title, year=year, no_end=True)
    pending_title = title
    for idx, (start, body, info) in enumerate(blocks, 1):
        nonempty = [l for l in body.splitlines() if l.strip()]
        if len(blocks) > 1 and len(nonempty) == 1 and "끝" not in nonempty[0]:
            pending_title = nonempty[0].strip()
            for f in check_text("", title=pending_title, year=year, no_end=True):
                f.block = idx
                f.line = start
                results.append(f)
            continue
        if not nonempty:
            continue
        found = check_text(body, title=None, year=year, no_end=attachment,
                           school=school or bool(pending_title and re.match(
                               r"^\[(" + "|".join(SCHOOL_HEADS) + r")\]", pending_title)))
        for f in found:
            f.block = idx
            f.line = f.line + start - 1 if f.line else start
            results.append(f)
        pending_title = title
    return results


def apply_fixes(text: str) -> str:
    """확실한 것만 고친다: 날짜 꼴, 물결표·쌍점 띄어쓰기, 붙임 쌍점, 곧은 따옴표, 자주 틀리는 띄어쓰기."""
    def fix_line(ln):
        def full(m):
            y, mo, d = int(m.group("y")), int(m.group("m")), int(m.group("d"))
            if _valid(y, mo, d) is None:
                return m.group(0)
            s = f"{y}. {mo}. {d}."
            if m.group("w"):
                s += f"({m.group('w')})"
            return s
        ln = FULL_DATE.sub(full, ln)
        ln = re.sub(r"\s*([" + TILDES + r"])\s*(?=[\d○])", r"\1", ln)
        ln = re.sub(r"([가-힣A-Za-z\)])\s+:", r"\1:", ln)
        ln = re.sub(r"([가-힣\)]):(?=[^\s/])", r"\1: ", ln)
        ln = re.sub(r"^(\s*)붙\s*임\s*:\s*", r"\1붙임  ", ln)
        ln = re.sub(r"(\(\s*(?:19|20)\d{2}\.\s*\d{1,2}\.\s*\d{1,2}\.?\s*\))호", r"\1", ln)
        if not re.search(r"https?://", ln):
            ln = smart_quotes(ln)
        for pat, rep in SPACING:
            if rep:
                ln = re.sub(pat, rep, ln)
        return ln
    return "\n".join(fix_line(l) for l in text.splitlines()) + ("\n" if text.endswith("\n") else "")


def format_report(results, name=""):
    cnt = {"오류": 0, "주의": 0, "참고": 0}
    for f in results:
        cnt[f.level] += 1
    buf = io.StringIO()
    head = f"공문 표기 검사{(' — ' + name) if name else ''}: 오류 {cnt['오류']} · 주의 {cnt['주의']} · 참고 {cnt['참고']}"
    buf.write(head + "\n")
    for f in results:
        where = f"{f.line}행" if f.line else "제목"
        if f.block:
            where = f"블록{f.block} {where}"
        s = f"[{f.level}] {where} {f.code} {f.msg}"
        if f.text:
            s += f" — ‘{f.text}’"
        if f.fix:
            s += f" → {f.fix}"
        buf.write(s + "\n")
    if not results:
        buf.write("문제를 찾지 못했습니다.\n")
    return buf.getvalue(), cnt


def main(argv=None):
    ap = argparse.ArgumentParser(description="공문 표기 검사기")
    ap.add_argument("file", help="검사할 파일(.txt/.md), 표준 입력은 -")
    ap.add_argument("--title", help="제목(머리말·마침표 검사)")
    ap.add_argument("--year", type=int, help="연도 없는 날짜의 요일 계산 기준 연도")
    ap.add_argument("--school", action="store_true", help="학교로 가는 공문(학교실행표시 확인)")
    ap.add_argument("--attachment", action="store_true", help="붙임 문서(계획서·보고서): ‘끝.’ 검사를 하지 않음")
    ap.add_argument("--whole", action="store_true", help="마크다운이어도 코드 블록으로 나누지 않고 전체를 검사")
    ap.add_argument("--fix", metavar="OUT", help="확실한 항목만 고쳐 OUT 파일로 저장")
    ap.add_argument("--json", action="store_true", help="JSON으로 출력")
    a = ap.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8-sig").read()
    if a.whole:
        results = check_text(text, title=a.title, year=a.year, school=a.school, no_end=a.attachment)
    else:
        results = check_document(text, title=a.title, year=a.year, school=a.school, attachment=a.attachment)
    if a.fix:
        with open(a.fix, "w", encoding="utf-8") as fp:
            fp.write(apply_fixes(text))
    if a.json:
        print(json.dumps([f.as_dict() for f in results], ensure_ascii=False, indent=1))
        cnt = {"오류": sum(f.level == "오류" for f in results)}
    else:
        rep, cnt = format_report(results, "" if a.file == "-" else a.file)
        print(rep, end="")
        if a.fix:
            print(f"고친 파일: {a.fix}")
    return 1 if cnt["오류"] else 0


if __name__ == "__main__":
    sys.exit(main())
