# -*- coding: utf-8 -*-
"""검사기 시험: python -m unittest discover -s tests -v"""
import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GW = ROOT / "skills" / "gongmun-writer"
MA = ROOT / "skills" / "minwon-answer"


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gc = load(GW / "scripts" / "gongmun_check.py", "gongmun_check")
mc = load(MA / "scripts" / "minwon_check.py", "minwon_check")


def codes(findings, level=None):
    return {f.code for f in findings if level is None or f.level == level}


BAD_GONGMUN = """1. 관련 : ○○교육청 ○○과-1234(2027.03.05)호
2. 금번 2027 학교 체육시설 현황 조사를 하기와 같이 실시하오니 기한내 제출 할 것.
  가. 일시: 2027. 3. 19.(목) 오후 2시
  나. 장소:○○교육지원청 대회의실
  다. 기간: 2027. 3. 2. ~ 3. 5.
  라. 소요예산: 금1,200,000원(금일백만원)
  마. 담당 선생님은 아이들을 데리고 가는 교사로 하여 주시기 바랍니다.
   1) 세부 내용
  사. 일정: 3월 2일
3. 참여시 '반드시' 협조 바랍니다

붙임: 1. 조사 서식
끝
"""

GOOD_GONGMUN = """1. 관련: ○○교육청 ○○과-2345(2027. 3. 5.)
2. 학교 체육시설 현황을 다음과 같이 조사하오니, 기한 내 제출하여 주시기 바랍니다.
  가. 조사 대상: 관내 초·중학교
  나. 제출 기한: 2027. 3. 19.(금) 17:00까지
  다. 소요 예산: 금1,200,000원(금일백이십만원)

붙임  1. 조사 계획 1부.
      2. 조사 서식 1부.  끝.

본 문서는 관내 초·중학교에 발송합니다.
"""


class GongmunCheckerTest(unittest.TestCase):
    def test_examples_are_clean(self):
        text = (GW / "references" / "04_서식_예시.md").read_text(encoding="utf-8")
        res = gc.check_document(text)
        self.assertEqual([], [(f.level, f.code, f.line, f.msg) for f in res])

    def test_attachment_template_is_clean(self):
        text = (GW / "references" / "07_붙임문서_개조식.md").read_text(encoding="utf-8")
        res = gc.check_document(text, attachment=True)
        self.assertEqual([], [(f.code, f.line) for f in res])

    def test_good_document(self):
        res = gc.check_text(GOOD_GONGMUN, title="[제출] 2027 학교 체육시설 현황 조사")
        self.assertEqual(set(), codes(res, "오류"))

    def test_bad_document_errors(self):
        res = gc.check_text(BAD_GONGMUN, title="[알림] 2027 학교 체육시설 현황 조사.")
        errs = codes(res, "오류")
        for c in ("D01", "D02", "T01", "C01", "D04", "M01", "A01", "E02", "H01"):
            self.assertIn(c, errs, c)
        allc = codes(res)
        for c in ("S01", "W01", "W02", "W03", "I02", "I03", "I04", "A03", "A04", "H03", "R01", "Q01", "D03"):
            self.assertIn(c, allc, c)

    def test_weekday_fix_value(self):
        res = gc.check_text("가. 일시: 2027. 3. 19.(목) 14:00  끝.")
        d02 = [f for f in res if f.code == "D02"]
        self.assertEqual(1, len(d02))
        self.assertEqual("2027. 3. 19.(금)", d02[0].fix)

    def test_partial_date_weekday_uses_year(self):
        res = gc.check_text("가. 기간: 2027. 4. 5.(월)∼4. 16.(목)  끝.")
        self.assertIn("D02", codes(res))
        res = gc.check_text("가. 기간: 2027. 4. 5.(월)∼4. 16.(금)  끝.")
        self.assertNotIn("D02", codes(res))

    def test_korean_amount(self):
        cases = {1200000: "일백이십만", 2640000: "이백육십사만", 10000: "일만", 113560: "일십일만삼천오백육십",
                 16500000: "일천육백오십만", 1000000000: "일십억", 305000: "삼십만오천"}
        for n, k in cases.items():
            self.assertEqual(k, gc.korean_amount(n))
            self.assertEqual(n, gc.parse_korean_amount(k))
        self.assertEqual(1250000, gc.parse_korean_amount("일백이십오만"))

    def test_school_mark_required(self):
        body = "1. 조사를 다음과 같이 실시하오니 제출하여 주시기 바랍니다.\n  가. 기한: 2027. 3. 19.(금)\n  나. 방법: 공문 제출\n\n붙임  조사 서식 1부.  끝.\n"
        res = gc.check_text(body, school=True)
        self.assertIn("H05", codes(res))
        res = gc.check_text(body + "\n본 문서는 관내 초·중학교에 발송합니다.\n", school=True)
        self.assertNotIn("H05", codes(res))

    def test_end_after_table(self):
        body = "1. 일정을 다음과 같이 알립니다.\n\n[표 1]\n  끝.\n"
        self.assertFalse([f for f in gc.check_text(body) if f.code.startswith("E")])

    def test_fix(self):
        fixed = gc.apply_fixes("1. 관련 : ○○과-1(2027.03.05)호\n붙임: 서식 1부.\n일시:2027. 3. 2.(화) ~ 3. 5.(금)\n참여시 '꼭'\n")
        self.assertIn("1. 관련: ○○과-1(2027. 3. 5.)\n", fixed)
        self.assertIn("붙임  서식 1부.", fixed)
        self.assertIn("일시: 2027. 3. 2.(화)~3. 5.(금)", fixed)  # 물결표 글자는 그대로, 띄어쓰기만 고침
        self.assertIn("참여 시 ‘꼭’", fixed)

    def test_cli_exit_code(self):
        tmp = ROOT / "tests" / "_tmp_bad.txt"
        tmp.write_text(BAD_GONGMUN, encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, str(GW / "scripts" / "gongmun_check.py"), str(tmp), "--json"],
                               capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(1, r.returncode)
            self.assertTrue(json.loads(r.stdout))
        finally:
            tmp.unlink()


BAD_MINWON = """귀하께서 신청하신 민원(2AA-2703-1234567)에 대한 답변입니다.

얼마나 속상하셨을지 마음이 아픕니다. 아래 답변은 일부 내용이 포함되지 않은 점 양해 부탁드립니다.

**검토 내용**
- 해당 교사는 갑질을 한 것으로 보입니다.
- 민원인께서 오해하신 부분이 있어 요청하신 사항은 수용하기 어렵습니다.
- 해당 사항은 우리 소관이 아닙니다.
- 자세한 내용은 담당자가 전화로 충분히 설명드렸습니다.
- 2027. 3. 19.(목) 오후 2시에 학교를 방문하였습니다.

담당자 휴대전화 010-1234-5678로 연락하세요.
"""


class MinwonCheckerTest(unittest.TestCase):
    def test_examples_are_clean(self):
        text = (MA / "references" / "03_유형별_답변예시.md").read_text(encoding="utf-8")
        res = mc.check_document(text)
        self.assertEqual([], [(f.level, f.code, f.line, f.msg) for f in res])

    def test_bad_answer(self):
        res = mc.check_answer(BAD_MINWON)
        allc = codes(res)
        for c in ("M01", "M02", "M03", "M04", "M05", "M07", "M08", "M09", "M10", "M12", "M13", "M14", "M15",
                  "M20", "D02", "T01"):
            self.assertIn(c, allc, c)
        self.assertIn("M08", codes(res, "오류"))
        self.assertIn("D02", codes(res, "오류"))

    def test_frequent_without_number(self):
        ans = ("1. 안녕하십니까? 귀하께서 국민신문고를 통해 신청하신 민원에 대해 다음과 같이 안내드립니다.\n\n"
               "2. 귀하의 민원내용은 ○○을 알려 달라는 것으로 이해됩니다.\n\n"
               "3. 귀하의 민원에 대해 검토한 결과는 다음과 같습니다.\n  가. ○○입니다.\n\n"
               "4. 추가 설명이 필요한 경우 ○○교육지원청 ○○과 ○○○ 주무관(☏031-○○○-○○○○)에게 연락 주시면 "
               "친절히 안내해 드리겠습니다. 감사합니다.\n")
        self.assertEqual([], [f.code for f in mc.check_answer(ans, frequent=True)])
        self.assertIn("M02", codes(mc.check_answer(ans)))

    def test_refusal_needs_remedy(self):
        base = ("1. 안녕하십니까? 귀하께서 국민신문고를 통해 신청하신 민원(1AA-2704-0000000)에 대해 다음과 같이 안내드립니다.\n\n"
                "2. 귀하의 민원내용은 ○○을 연장하여 달라는 것으로 이해됩니다.\n\n"
                "3. 귀하의 민원에 대해 검토한 결과는 다음과 같습니다.\n  가. 신청 기간은 연장하기 어렵습니다.\n{extra}\n"
                "4. 추가 설명이 필요한 경우 ○○교육지원청 ○○과 ○○○ 주무관(☏031-○○○-○○○○)에게 연락 주시면 "
                "친절히 안내해 드리겠습니다. 감사합니다.\n")
        self.assertIn("M13", codes(mc.check_answer(base.format(extra=""))))
        ok = base.format(extra="  나. 의견이 있으시면 다시 민원을 신청하시거나 국민권익위원회에 고충민원을 신청하실 수 있습니다.\n")
        self.assertNotIn("M13", codes(mc.check_answer(ok)))

    def test_repeat_closing_requires_history(self):
        ans = ("1. 안녕하십니까? 귀하께서 국민신문고를 통해 신청하신 민원(1AA-2706-0000003)에 대해 다음과 같이 안내드립니다.\n\n"
               "2. 귀하의 민원내용은 ○○을 다시 확인하여 달라는 것으로 이해됩니다.\n\n"
               "3. 귀하의 민원에 대해 검토한 결과는 다음과 같습니다.\n  가. 「민원 처리에 관한 법률」 제23조제1항에 따라 종결 처리합니다.\n\n"
               "4. 추가 설명이 필요한 경우 ○○교육지원청 ○○과 ○○○ 주무관(☏031-○○○-○○○○)에게 연락 주시면 "
               "친절히 안내해 드리겠습니다. 감사합니다.\n")
        self.assertIn("M17", codes(mc.check_answer(ans)))


class RepositoryTest(unittest.TestCase):
    def test_validate_script_passes(self):
        r = subprocess.run([sys.executable, str(ROOT / "tools" / "validate.py")], capture_output=True, text=True,
                           encoding="utf-8")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
