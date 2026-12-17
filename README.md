# 공문 도우미 스킬 (gongmun-skills)

교육청·학교 업무용 AI 스킬 두 가지를 담은 저장소입니다. Claude, ChatGPT, Gemini 웹 화면과 Claude Code·Codex 같은 도구에서 함께 쓸 수 있습니다.

| 스킬 | 하는 일 |
|---|---|
| **gongmun-writer** (공문 작성) | 기안문·시행문을 「행정업무의 운영 및 혁신에 관한 규정」 표기법과 **공문표시제**(머리말 6종·학교실행표)에 맞게 쓰고 검토합니다. 내부결재, 교육지원청 → 학교, 학교 → 교육지원청, 교육지원청 → 도교육청, 도교육청 → 교육지원청·학교, 기관 간 협조·회신까지 흐름별로 수신·발신명의·문형을 맞춥니다. |
| **minwon-answer** (국민신문고 답변) | 국민신문고 민원 답변을 **답변 표준안**(도입부·전개부·종결부)과 「민원 처리에 관한 법률」에 맞게 씁니다. 질의·건의·고충·반복 민원, 이송·협조처리, 소극행정·기피신청, 서면 통지 시행문까지 다룹니다. |

두 스킬 모두 **표기 검사기**(파이썬, 표준 라이브러리만 사용)가 들어 있습니다. 코드 실행이 되는 AI에서는 결과물을 스스로 검사해 날짜·요일·금액·붙임·끝 표시·항목 기호·띄어쓰기·민원 답변 감점 요소를 고칩니다.

> AI가 만든 공문·답변은 **초안**입니다. 사실관계·문서번호·법령 조문·금액은 결재 전에 반드시 확인하세요. 민원인의 이름·연락처·주민등록번호 같은 개인정보는 AI 대화창에 넣지 마세요(`○○`로 바꿔 넣으세요).

---

## 어디에 어떻게 설치하나요?

| AI | 가장 쉬운 방법 | 부르는 법 | 자세히 |
|---|---|---|---|
| **Claude** (claude.ai 웹·데스크톱·모바일) | 설정 › 기능에서 코드 실행 켜기 → 사이드바 **플러그인 › 추가 › 플러그인 업로드** 에 `claude-gongmun-writer.zip`, `claude-minwon-answer.zip` 올리기 | 그냥 요청하면 자동. 직접 부르려면 메시지 칸에 **`/`** → `gongmun-writer` | [docs/설치_Claude.md](docs/설치_Claude.md) |
| **ChatGPT** (웹·데스크톱) | Business·Enterprise·Edu: 사이드바 **플러그인 › 스킬 탭 › 추가 › 컴퓨터에서 업로드**. 플러그인 화면에 ZIP 파일 추가가 보이면 `gongmun-office-plugin.zip` | 스킬은 자동. 플러그인은 메시지 칸에 **`@`** → ‘공문 도우미’ | [docs/설치_ChatGPT.md](docs/설치_ChatGPT.md) |
| **ChatGPT** (개인 요금제 포함 모두) | 프로젝트 만들기 › 프로젝트 설정 › 지침에 `지침_통합.md` 붙여 넣기 › 파일 2개 추가 | 그 프로젝트 안에서 대화 | [docs/설치_ChatGPT.md](docs/설치_ChatGPT.md) |
| **Gemini** (gemini.google.com) | 사이드바 **맞춤설정 › 스킬 › 만들기 › 업로드** 에 `gemini-gongmun-writer.zip`, `gemini-minwon-answer.zip` 올리기 | 메시지 칸에 **`/`**(업데이트된 화면은 **`@`**) → 스킬 선택 | [docs/설치_Gemini.md](docs/설치_Gemini.md) |
| **Gemini** (학교·기관 Workspace 계정) | Gem 만들기 › 안내에 지침 붙여 넣기 › 지식에 파일 2개 | Gem 목록에서 열기 | [docs/설치_Gemini.md](docs/설치_Gemini.md) |
| **Claude Code** | `/plugin marketplace add ZZombie04/gongmun-skills` → `/plugin install gongmun-office@gongmun-skills` | `/gongmun-office:gongmun-writer` | [docs/설치_기타.md](docs/설치_기타.md) |
| **Codex, Gemini CLI, Copilot, 그 밖의 AI** | 저장소·지침 붙여 넣기 | 도구마다 다름 | [docs/설치_기타.md](docs/설치_기타.md) |

### 내려받기(바로 가기)

| 파일 | 쓰는 곳 |
|---|---|
| [claude-gongmun-writer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/claude/claude-gongmun-writer.zip) · [claude-minwon-answer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/claude/claude-minwon-answer.zip) | Claude 스킬 올리기, ChatGPT 스킬 올리기 |
| [gemini-gongmun-writer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/gemini/gemini-gongmun-writer.zip) · [gemini-minwon-answer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/gemini/gemini-minwon-answer.zip) | Gemini 스킬 업로드(zip 맨 위에 SKILL.md) |
| [dist/plugin/gongmun-office-plugin.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/plugin/gongmun-office-plugin.zip) | Claude 플러그인 올리기, ChatGPT 플러그인 ZIP 추가(두 스킬을 한 번에) |
| [dist/project-pack.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/project-pack.zip) | 스킬 기능이 없는 곳: ChatGPT·Claude 프로젝트, Gemini Gem, Copilot 에이전트 |

---

## 이렇게 요청하세요

```text
교육지원청에서 관내 초·중학교로 보내는 공문 써줘.
2027 학교 체육시설 현황 조사, 제출 기한 3월 19일, 업무관리시스템으로 제출, 붙임은 계획 1부·서식 1부.
```

```text
이 공문 초안 검토해줘. (초안 붙여 넣기)
```

```text
국민신문고 답변 써줘. 신청번호 1AA-2703-0000000.
민원 내용: (민원 붙여 넣기)
확인한 사실: 4월 14일 학교 방문, 훈련 일지 확인 결과 정규 수업 중 훈련 2일(대회 전, 학교장 승인)
담당: ○○교육지원청 ○○과 ○○○ 장학사 031-000-0000
```

더 많은 요청 예시는 [docs/사용법.md](docs/사용법.md), AI가 실제로 낸 결과는 [docs/예시](docs/예시/README.md)에 있습니다.

### 결과는 이렇게 나옵니다(공문)

1. **문서 정보** 표 — 문서 흐름·수신·발신명의·공개 여부·붙임 파일 이름
2. **제목** — 복사 버튼이 있는 한 줄 블록(공문표시제 머리말 포함)
3. **본문** — 복사해 K-에듀파인 본문에 바로 붙여 넣는 블록(2타 들여쓰기, `끝.`, 발송 문장)
4. **표** — 본문 속 표, 학교실행표
5. **강조 권장** — 한글에서 굵게·밑줄 할 곳
6. **점검·채울 곳** — 요일 계산·공문표시제·개인정보 확인 결과와 `○○`로 남긴 값

### 결과는 이렇게 나옵니다(국민신문고)

1. **민원 분석** 표 — 신청경로·신청번호·민원 종류·처리기간(근거)·요지·소관
2. **답변** — 국민신문고 입력란에 그대로 붙여 넣는 블록
3. **확인할 것** · 4. **근거 법령** · 5. **처리 시 유의**(서면 통지·반복 민원 종결 요건 등)

---

## 무엇을 기준으로 만들었나요?

- 「행정업무의 운영 및 혁신에 관한 규정」·같은 규정 시행규칙, 행정업무운영편람(문서 작성·항목 구분·붙임·끝 표시)
- 교육청 공문서 작성 안내 자료, 국립국어원 어문규범
- 공문표시제(공문핵심용어표시제·공문학교실행표시제) 2026년 안내 — 머리말 6종 [제출]·[협조]·[설문]·[출장]·[연수]·[공모], 학교실행표 8칸
- 국민신문고 답변 표준안, 민원 답변 충실도 평가 기준
- 「민원 처리에 관한 법률」[시행 2026. 12. 3.]·같은 법 시행령[시행 2026. 5. 6.] — 국가법령정보센터에서 2026. 12. 17. 확인

공문표시제는 경기도교육청 제도입니다. 다른 시·도는 그 지역 지침이 있으면 그것을 따르도록 스킬에 적어 두었습니다.

---

## 폴더 구조

```
gongmun-skills/
├─ skills/
│  ├─ gongmun-writer/          공문 작성 스킬
│  │  ├─ SKILL.md
│  │  ├─ references/           01 표기규칙 · 02 문서흐름별 작성법 · 03 공문표시제 · 04 서식 예시(17종)
│  │  │                         05 공문용어 · 06 최종점검표 · 07 붙임문서 개조식
│  │  └─ scripts/gongmun_check.py
│  └─ minwon-answer/           국민신문고 답변 스킬
│     ├─ SKILL.md
│     ├─ references/           01 답변표준안 · 02 법령근거 · 03 유형별 답변예시(11종) · 04 문장집
│     └─ scripts/minwon_check.py
├─ portable/                   스킬 기능이 없는 AI에 붙여 넣는 지침(각 8,000자 이하)
├─ dist/                       올리기용 zip(tools/build.py 로 만듦)
├─ docs/                       플랫폼별 설치·사용 안내, 예시 결과(docs/예시)
├─ .claude-plugin/             Claude 플러그인·마켓플레이스 정보
├─ plugin.json, .agents/       ChatGPT·Codex 플러그인 정보
├─ gemini-extension.json       Gemini CLI 확장 정보
├─ tools/                      build.py(묶음 만들기), validate.py(구조·개인정보 검사)
└─ tests/                      검사기 시험, 출력 시험 기록
```

## 검사기 따로 쓰기

```bash
python skills/gongmun-writer/scripts/gongmun_check.py 공문.txt --title "[제출] 2027 학교 체육시설 현황 조사"
python skills/gongmun-writer/scripts/gongmun_check.py 공문.txt --fix 고친공문.txt
python skills/minwon-answer/scripts/minwon_check.py 답변.txt
```

`오류`(반드시 고칠 것)·`주의`(고치는 것이 좋음)·`참고`로 나눠 보여 줍니다. 오류가 있으면 종료 코드 1을 돌려줍니다.

## 시험 결과

[tests/README.md](tests/README.md)에 시험 방법과 결과를 적었습니다.

## 고치기·기여

규정이 바뀌거나 틀린 곳을 찾으면 이슈로 알려 주세요. 스킬을 고친 뒤에는 아래를 실행합니다.

```bash
python tools/build.py      # dist/ 다시 만들기
python tools/validate.py   # 구조·길이·개인정보 검사
python -m unittest discover -s tests -v
```

## 라이선스

MIT
