# Gemini에 설치하기 (gemini.google.com 웹·Mac 앱·모바일)

2026년 12월 Gemini 앱 고객센터(한국어) 「Gemini 앱에서 스킬 만들기 및 관리하기」 기준입니다.

| 방법 | 대상 | 부르는 법 |
|---|---|---|
| 1. 스킬 업로드 | 만 18세 이상 개인 Google 계정(스킬 메뉴가 보이는 계정) | 메시지 칸에 **`/`**(단축키가 바뀐 화면은 **`@`**) → 스킬 선택. 활성화해 두면 자동 |
| 2. Gem | 스킬 메뉴가 아직 없는 학교·기관 Google Workspace 계정 | Gem 목록에서 ‘공문 도우미’ 열기 |

---

## 방법 1. 스킬 업로드

### 파일 내려받기

Gemini는 **zip 맨 위(기본 폴더)에 SKILL.md** 가 있어야 합니다. 그래서 Gemini용 zip 을 따로 만들어 두었습니다.

- [gemini-gongmun-writer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/gemini/gemini-gongmun-writer.zip) — 공문 작성
- [gemini-minwon-answer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/gemini/gemini-minwon-answer.zip) — 국민신문고 답변

### 올리기(웹 또는 Mac 앱)

1. gemini.google.com 에 로그인합니다.
2. 왼쪽 사이드바에서 **맞춤설정** 을 누릅니다. 안 보이면 먼저 **더보기** 를 누릅니다.
3. 위쪽에서 **스킬** 을 고릅니다.
4. 스킬 페이지 위쪽 **만들기 › 업로드** 를 누릅니다.
5. 내려받은 `gemini-gongmun-writer.zip` 을 고르고 **열기** 를 누릅니다.
6. 파일을 더 넣으라는 칸이 나오면 넣을 것 없이 **업로드** 를 누릅니다.
7. 스킬 내용을 검토한 뒤 위쪽 **만들기** 를 누릅니다.
8. 같은 방법으로 `gemini-minwon-answer.zip` 도 올립니다.

### 쓰기

- 메시지 칸에 `/` 를 입력하면 스킬 목록이 뜹니다. `gongmun-writer` 를 고르고 요청을 이어 씁니다. (화면이 업데이트되어 단축키가 `@` 로 바뀐 경우 `@` 를 입력합니다.)
- 스킬을 **활성화** 해 두면 ‘공문 써줘’처럼 요청할 때 Gemini가 알아서 씁니다.
- 스킬 업로드는 웹·Mac 앱에서 하고, 쓰기는 모바일 앱에서도 됩니다.

### 알아 둘 것

- 스킬 안의 파이썬 검사기는 인터넷 없이 돌아가도록 만들었습니다(Gemini 스킬 스크립트는 인터넷을 쓸 수 없습니다).
- 스킬 이름은 소문자와 하이픈만 씁니다(`gongmun-writer`, `minwon-answer`). 전체 용량은 100MB 이하여야 하며, 이 zip 은 수십 KB 입니다.

---

## 방법 2. Gem(Workspace 계정 등)

학교·기관 Google Workspace 계정은 스킬 메뉴 대신 Gem 만 보일 수 있습니다.

1. [project-pack.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/project-pack.zip) 을 내려받아 풉니다.
2. 사이드바 **Gem 관리자 › 새 Gem** 을 누릅니다.
3. 이름: ‘공문 도우미’
4. **안내(Instructions)** 칸에 `지침_통합.md` 의 내용을 전부 붙여 넣습니다.
5. **지식(Knowledge)** 에 `지식_공문작성.md`, `지식_국민신문고답변.md` 를 올립니다.
6. **저장** 한 뒤 Gem 목록에서 ‘공문 도우미’를 열어 대화합니다.

---

## 잘 안 될 때

| 증상 | 확인할 것 |
|---|---|
| 맞춤설정·스킬 메뉴가 없다 | 만 18세 이상·로그인 상태인지, 지원 지역·계정 종류인지 확인. 없으면 방법 2 |
| 업로드 오류 | 이름이 `gemini-` 로 시작하는 zip 인지 확인(맨 위에 SKILL.md). `claude-` zip 은 폴더가 한 겹 더 있어 거절될 수 있습니다 |
| 스킬이 안 쓰인다 | 스킬 목록에서 활성화 상태 확인, `/` 로 직접 부르기 |
