#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""국민신문고 답변 검사기 (minwon_check.py)

파이썬 표준 라이브러리만 쓴다. 인터넷 연결이 필요 없다.

사용법
    python minwon_check.py 답변.txt
    python minwon_check.py 답변.md              # 마크다운이면 코드 블록(3줄 이상)만 검사
    python minwon_check.py 답변.txt --frequent  # 빈발 민원(신청번호 미기재)
    python minwon_check.py 답변.txt --json
    echo "..." | python minwon_check.py -

검사 기준: 국민신문고 답변 표준안·답변 충실도 평가 기준, 「민원 처리에 관한 법률」 제27조,
같은 법 시행령 제31조, 공문서 표기법(날짜·요일·시각·따옴표).
종료 코드: 오류가 있으면 1, 없으면 0
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import re
import sys

WEEK = "월화수목금토일"


class Finding:
    __slots__ = ("level", "code", "line", "msg", "text", "fix", "block")

    def __init__(self, level, code, line, msg, text="", fix="", block=0):
        self.level, self.code, self.line = level, code, line
        self.msg, self.text, self.fix, self.block = msg, text, fix, block

    def as_dict(self):
        return {k: getattr(self, k) for k in self.__slots__}


FENCE = re.compile(r"^(```+|~~~+)\s*([^\n`]*)$")


def split_blocks(text):
    lines = text.splitlines()
    blocks, cur, start, fence = [], None, 0, None
    for i, ln in enumerate(lines, 1):
        st = ln.strip()
        m = FENCE.match(st)
        if cur is None and m:
            fence, cur, start = m.group(1), [], i + 1
            continue
        if cur is not None and st.startswith(fence[:3]) and st.strip(fence[0]) == "":
            blocks.append((start, "\n".join(cur)))
            cur = None
            continue
        if cur is not None:
            cur.append(ln)
    blocks = [b for b in blocks if len([l for l in b[1].splitlines() if l.strip()]) >= 3]
    return blocks or [(1, text)]


def find(pattern, text, flags=0):
    return re.search(pattern, text, flags)


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


# 금지·주의 표현: (수준, 코드, 정규식, 설명, 대안)
PHRASES = [
    ("주의", "M07", r"마음이 (아프|무겁)|얼마나 (속상|힘드|답답|괴로)|깊이 공감|진심으로 (위로|공감)|가슴이 아프|안타까운 마음을 금할",
     "감성적 공감·위로 문장은 쓰지 않습니다", "필요하면 맺음말에 ‘겪으신 어려움에 대해 안타깝게 생각하며’ 한 줄"),
    ("주의", "M07", r"아래 답변은|답변이 (길어|늦어)[^.]*(죄송|양해)|양해 부탁드립니다",
     "답변에 관한 설명(메타) 문장은 쓰지 않습니다", "바로 답합니다"),
    ("오류", "M08", r"악성|남발|무리한 (요구|민원|주장)|억지|이해 부족|이해가 부족|오해하신|오해를 하신|근거 없는 주장|도돌이표|상습적|떼를|생떼",
     "민원인을 평가·비하하는 말입니다", "사실과 근거만 씁니다"),
    ("주의", "M09", r"것으로 압니다|것으로 알고 있습니다|로 보입니다|것으로 보여|아마(도)? |인 것 같습니다|한 것 같습니다|것 같습니다",
     "추측 표현입니다", "확인한 사실만 씁니다"),
    ("주의", "M10", r"(전화|유선)(으?로|상으로|통화로)[^.]{0,20}(설명|안내)(하였|했|드렸|드린 바)",
     "전화 설명을 적은 것만으로 답변을 갈음하면 감점입니다", "설명한 내용을 답변에 씁니다"),
    ("주의", "M11", r"(첨부|붙임)\s*(파일|자료|문서)?(을|를)?\s*(참고|참조|확인)하시기 바랍니다",
     "첨부파일로 답변을 갈음하면 감점입니다", "핵심 내용을 본문에 쓰고 첨부는 보조로"),
    ("참고", "M15", r"갑질|가해\s?(교사|자|학생)|피해\s?(교사|자|학생)|폭언을 (하였|했)|부당(한)? 지시(가|를) (하였|했|있었)",
     "조사로 확정되지 않았다면 단정하지 않습니다", "‘…하였다고 보시고’, ‘…라는 취지로 말씀하셨습니다’"),
    ("참고", "M19", r"조치하겠습니다|시정하겠습니다|개선하겠습니다|할 예정입니다|할 계획입니다|약속드립니다",
     "결정·확정된 조치만 씁니다(지킬 수 있는 약속인지 확인)", ""),
    ("참고", "M21", r"하도록 하겠습니다|드리도록 하겠습니다", "군더더기 표현입니다", "…하겠습니다 / …드리겠습니다"),
    ("주의", "M23", r"[가-힣]+에 (대한|관한) (안내|답변)입니다\.", "항목 첫 문장은 결론으로 씁니다(머리 문장 없이)", "결론 문장으로 시작"),
    ("주의", "M22", r"할 것\.|하기 바람|숙지하시기|유념하시기", "권위적 표현입니다", "…하여 주시기 바랍니다"),
]

REFUSE = r"(어렵습니다|불가합니다|불가능합니다|수용하기 어려|반영하기 어려|받아들이기 어려|할 수 없습니다|드릴 수 없습니다)"
REMEDY = r"(이의신청|행정심판|행정소송|국민권익위원회|고충민원|다시 (민원을 )?신청|재신청|근거 자료를 (제시|제출)|구체적인 (사실|근거))"

FULL_DATE = re.compile(r"(?<![\d.])((?:19|20)\d{2})\.\s?(\d{1,2})\.\s?(\d{1,2})\.?(\s?\(([월화수목금토일])\))?")
PART_DATE = re.compile(r"(?<![\d.])(\d{1,2})\.\s?(\d{1,2})\.(\(([월화수목금토일])\))")


def check_answer(text, frequent=False, year=None):
    out = []
    t = text
    head = t[:400]

    # M01 인사
    if not find(r"안녕하십니까", head):
        out.append(Finding("주의", "M01", 1, "도입부 인사(‘안녕하십니까?’)가 없습니다"))
    # M02 신청번호
    if find(r"(?<![\w-])2[A-Z]{2}-\d{4}-\d{7}(?!\d)", t):
        m = find(r"(?<![\w-])2[A-Z]{2}-\d{4}-\d{7}(?!\d)", t)
        out.append(Finding("오류", "M02", line_of(t, m.start()),
                           "접수번호(2AA-)가 아니라 신청번호(1AA-) 형식으로 씁니다", m.group(0)))
    has_no = find(r"\b1[A-Z]{2}-(\d{4}|○{4})-(\d{7}|○{7})", head) or find(r"1AA-○", head)
    if not has_no and not frequent:
        out.append(Finding("주의", "M02", 1, "도입부에 신청번호(1AA-0000-0000000)가 없습니다(빈발 민원이면 --frequent)"))
    if has_no and frequent:
        out.append(Finding("참고", "M02", 1, "빈발 민원은 신청번호를 쓰지 않습니다"))
    # M03 신청경로
    if not find(r"(국민신문고|안전신문고|규제개혁신문고|소극행정|대통령비서실|누리집|전자우편|우편|방문|팩스)[^.]{0,30}(통해|이첩|신청)", head):
        out.append(Finding("주의", "M03", 1, "도입부에 신청경로(국민신문고를 통해, 안전신문고를 통해 신청하여 …이첩된 등)가 없습니다"))
    # M04 요지
    if not find(r"것으로 이해됩니다|것으로 이해하였습니다|민원\s?내용은|민원\s?요지는", t):
        out.append(Finding("주의", "M04", 1, "민원 요지(‘귀하의 민원내용은 … 것으로 이해됩니다.’)가 없습니다. 요지 누락은 감점입니다"))
    # M05 검토 결과
    if not find(r"검토(한)?\s?결과", t):
        out.append(Finding("주의", "M05", 1, "‘검토한 결과는 다음과 같습니다’ 문장이 없습니다"))
    # M06 담당자 정보
    tail = t[-700:]
    phone = find(r"(☏|전화|Tel|TEL|연락처)\s?:?\s?\(?(0\d{1,2}|○{2,3})[-)\s]?(\d{3,4}|○{3,4})-(\d{4}|○{4})", tail)
    person = find(r"(주무관|장학사|장학관|사무관|서기관|연구사|연구관|교감|교사|팀장|과장|담당자|담당관|실무관)", tail)
    dept = find(r"(교육지원청|교육청|교육원|연구원|학교|과|센터|팀)", tail)
    if not phone:
        out.append(Finding("오류", "M06", line_of(t, len(t) - len(tail)),
                           "맺음말에 담당자 전화번호(☏031-000-0000)가 없습니다(시행령 제31조, 평가 감점)"))
    if not person or not dept:
        out.append(Finding("주의", "M06", line_of(t, len(t) - len(tail)),
                           "맺음말에 담당자 소속·성명·직위를 씁니다(예: ○○교육지원청 ○○과 ○○○ 주무관)"))
    if not find(r"감사합니다", tail):
        out.append(Finding("참고", "M06", line_of(t, len(t) - 1), "맺음말 끝 인사(‘감사합니다.’)가 없습니다"))
    # M16 번호 구조
    nums = [int(m.group(1)) for m in re.finditer(r"(?m)^\s*(\d)\.\s", t)]
    if not nums or nums[:3] != [1, 2, 3]:
        out.append(Finding("참고", "M16", 1, "표준안 구조(1. 도입 → 2. 요지 → 3. 검토 결과 → 4. 맺음말)를 확인합니다"))

    lines = t.splitlines()
    for no, ln in enumerate(lines, 1):
        for level, code, pat, msg, alt in PHRASES:
            for m in re.finditer(pat, ln):
                if code == "M09" and re.search(r"다음과 같습니다|위와 같습니다|같습니다\.$", ln[m.start():m.end() + 6]) \
                        and "것 같습니다" not in m.group(0):
                    continue
                out.append(Finding(level, code, no, msg, m.group(0), alt))
        # 떠넘기기
        if re.search(r"소관(이| 사항이| 업무가)? 아[니닙님]|담당이 아[니닙님]|권한이 없", ln) and not re.search(
                r"이송|이첩|문의|☏|연락|안내받|전달", ln + (lines[no] if no < len(lines) else "")):
            out.append(Finding("주의", "M12", no, "소관이 아니라고만 하면 떠넘기기 감점입니다. 소관 기관·연락처·이송 사실을 씁니다",
                               ln.strip()[:30]))
        # 개인정보
        for m in re.finditer(r"(?<!\d)\d{6}-[1-4]\d{6}(?!\d)", ln):
            out.append(Finding("오류", "M14", no, "주민등록번호가 들어 있습니다", m.group(0)[:8] + "******"))
        for m in re.finditer(r"(?<!\d)01[016789]-?\d{3,4}-?\d{4}(?!\d)", ln):
            out.append(Finding("주의", "M14", no, "휴대전화 번호가 들어 있습니다. 담당자는 사무실 전화를 씁니다", m.group(0)[:7] + "****"))
        if re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", ln):
            out.append(Finding("참고", "M14", no, "전자우편 주소가 들어 있습니다. 개인 주소가 아닌지 확인합니다"))
        # 따옴표·마크다운
        if re.search(r"['\"]", ln) and not re.search(r"https?://", ln):
            out.append(Finding("참고", "M18", no, "곧은 따옴표 대신 둥근 따옴표(‘ ’ “ ”)를 씁니다", ln.strip()[:30]))
        if "**" in ln or re.match(r"^\s{0,3}#{1,6}\s", ln) or re.match(r"^\s*[-*]\s", ln):
            out.append(Finding("주의", "M20", no, "국민신문고 입력란에는 마크다운 기호(**, #, - 목록)가 그대로 보입니다", ln.strip()[:20]))
        # 날짜·요일
        last_year = None
        for m in FULL_DATE.finditer(ln):
            y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
            last_year = y
            try:
                dt = _dt.date(y, mo, d)
            except ValueError:
                out.append(Finding("오류", "D00", no, "없는 날짜입니다", m.group(0)))
                continue
            if m.group(5) and WEEK[dt.weekday()] != m.group(5):
                out.append(Finding("오류", "D02", no, f"요일이 틀렸습니다({y}. {mo}. {d}.은 {WEEK[dt.weekday()]}요일)",
                                   m.group(0), f"{y}. {mo}. {d}.({WEEK[dt.weekday()]})"))
            if not re.fullmatch(r"\d{4}\. [1-9]\d?\. [1-9]\d?\.(\([월화수목금토일]\))?", m.group(0)):
                out.append(Finding("주의", "D01", no, "날짜는 ‘2027. 3. 2.(화)’처럼 씁니다", m.group(0)))
        for m in PART_DATE.finditer(ln):
            if any(fm.start() <= m.start() < fm.end() for fm in FULL_DATE.finditer(ln)):
                continue
            y = last_year or year or _doc_year(t)
            try:
                dt = _dt.date(y, int(m.group(1)), int(m.group(2)))
            except ValueError:
                continue
            if WEEK[dt.weekday()] != m.group(4):
                out.append(Finding("오류", "D02", no, f"요일이 틀렸습니다({y}년 기준 {WEEK[dt.weekday()]}요일)", m.group(0)))
        for m in re.finditer(r"(오전|오후)\s?(\d{1,2})시", ln):
            out.append(Finding("주의", "T01", no, "시각은 24시각제(14:00)로 씁니다", m.group(0)))

    # M13 거부 시 구제절차
    if find(REFUSE, t) and not find(REMEDY, t) and not find(r"제23조|종결 처리", t):
        m = find(REFUSE, t)
        out.append(Finding("주의", "M13", line_of(t, m.start()),
                           "요청을 받아들이지 않는 답변에는 이유와 구제절차를 함께 안내합니다(법 제27조제3항)", m.group(0)))
    # M17 반복 민원 종결 요건
    if find(r"제23조", t) and find(r"종결 처리합니다|종결 처리하오니|종결합니다", t):
        prev = re.findall(r"1[A-Z]{2}-\d{4}-\d{7}", t)
        if len(set(prev)) < 3 and not find(r"두 차례|2회|세 차례|3회|외 \d+건", t):
            out.append(Finding("주의", "M17", 1,
                               "제23조 종결은 같은 내용 3회 이상 제출 + 처리 결과 2회 이상 통지가 요건입니다. 이전 민원 번호·통지 횟수를 적습니다"))
    out.sort(key=lambda f: (f.line, {"오류": 0, "주의": 1, "참고": 2}[f.level]))
    return out


def _doc_year(t):
    ys = re.findall(r"((?:19|20)\d{2})\.\s?\d{1,2}\.", t)
    if ys:
        return int(max(set(ys), key=ys.count))
    return _guess_year([(int(m.group(1)), int(m.group(2)), m.group(4)) for m in PART_DATE.finditer(t)])


def _guess_year(parts):
    """연도를 적지 않은 글: 올해·내년·작년 중 요일이 가장 많이 맞는 해로 본다."""
    today = _dt.date.today().year
    best, score = today, -1
    for y in (today, today + 1, today - 1):
        s = 0
        for mo, d, w in parts:
            try:
                s += WEEK[_dt.date(y, mo, d).weekday()] == w
            except ValueError:
                pass
        if s > score:
            best, score = y, s
    return best


def check_document(text, frequent=False, year=None):
    res = []
    for idx, (start, body) in enumerate(split_blocks(text), 1):
        for f in check_answer(body, frequent=frequent, year=year):
            f.block = idx
            f.line = f.line + start - 1
            res.append(f)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description="국민신문고 답변 검사기")
    ap.add_argument("file", help="검사할 파일(.txt/.md), 표준 입력은 -")
    ap.add_argument("--frequent", action="store_true", help="빈발 민원(신청번호를 쓰지 않음)")
    ap.add_argument("--year", type=int, help="연도 없는 날짜의 요일 계산 기준 연도")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    text = sys.stdin.read() if a.file == "-" else open(a.file, encoding="utf-8-sig").read()
    res = check_document(text, frequent=a.frequent, year=a.year)
    n_err = sum(f.level == "오류" for f in res)
    if a.json:
        print(json.dumps([f.as_dict() for f in res], ensure_ascii=False, indent=1))
    else:
        cnt = {k: sum(f.level == k for f in res) for k in ("오류", "주의", "참고")}
        print(f"민원 답변 검사: 오류 {cnt['오류']} · 주의 {cnt['주의']} · 참고 {cnt['참고']}")
        for f in res:
            s = f"[{f.level}] " + (f"블록{f.block} " if f.block else "") + f"{f.line}행 {f.code} {f.msg}"
            if f.text:
                s += f" — ‘{f.text}’"
            if f.fix:
                s += f" → {f.fix}"
            print(s)
        if not res:
            print("문제를 찾지 못했습니다.")
    return 1 if n_err else 0


if __name__ == "__main__":
    sys.exit(main())
