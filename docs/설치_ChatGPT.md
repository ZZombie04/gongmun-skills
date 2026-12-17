# ChatGPT에 설치하기 (chatgpt.com 웹·데스크톱 앱)

2026년 12월 OpenAI 도움말 기준입니다.

> **알아 둘 것:** 맞춤형 GPT(GPTs)는 2026. 12. 11.에 종료되었습니다. 이제 ChatGPT에서는 **스킬(Skills)**, **플러그인(Plugins)**, **프로젝트(Projects)** 로 씁니다.

| 방법 | 요금제 | 부르는 법 |
|---|---|---|
| 1. 스킬 올리기 | Business·Enterprise·Edu(Healthcare 포함). 개인 요금제는 스킬 탭이 보이면 사용 | 자동(요청 내용에 맞으면 ChatGPT가 골라 씀) |
| 2. 플러그인(ZIP 추가) | ZIP 추가 메뉴가 보이는 계정 | 자동, 또는 메시지 칸에 **`@`** 입력 → ‘공문 도우미’ |
| 3. 워크스페이스 관리자가 GitHub 마켓플레이스 가져오기 | Business·Enterprise·Edu 관리자 | 구성원이 **`@공문 도우미`** |
| 4. 프로젝트 | **모든 요금제(무료 포함)** | 그 프로젝트 안에서 대화 |

개인 요금제(Free·Go·Plus·Pro)에서 스킬·플러그인 올리기 메뉴가 보이지 않으면 **방법 4(프로젝트)** 를 쓰세요. 기능은 같고, 코드 실행 검사기만 자동으로 돌지 않을 수 있습니다.

---

## 방법 1. 스킬 올리기

1. 파일을 내려받습니다(풀지 않음).
   - [gongmun-writer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/claude/gongmun-writer.zip)
   - [minwon-answer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/claude/minwon-answer.zip)
2. 왼쪽 사이드바에서 **Plugins(플러그인)** 를 누릅니다.
3. Plugin Directory 에서 **Skills(스킬)** 탭을 고릅니다.
4. **Add(추가) › Upload from your computer(컴퓨터에서 올리기)** 를 누르고 zip 을 고릅니다. 두 파일을 하나씩 올립니다.
5. ChatGPT가 파일을 검사합니다. 대부분 바로 쓸 수 있고, **Needs Review** 가 뜨면 내용을 확인한 뒤 승인합니다.
   - 올리기가 거절되면 [Gemini용 zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/gemini/gongmun-writer.zip)(zip 맨 위에 SKILL.md)으로 다시 해 봅니다.
6. **쓰기:** 새 대화에서 ‘공문 써줘’, ‘국민신문고 답변 써줘’처럼 요청하면 ChatGPT가 설치된 스킬을 자동으로 씁니다.

Enterprise·Edu 워크스페이스는 관리자가 **Enable skills**, **Enable skill uploading** 권한을 켜야 올리기가 보입니다.

---

## 방법 2. 플러그인 ZIP 추가(`@` 로 부르기)

두 스킬을 ‘공문 도우미’ 플러그인 하나로 묶은 파일입니다. 플러그인은 메시지 칸에서 `@` 로 부를 수 있습니다.

1. [gongmun-office-plugin.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/plugin/gongmun-office-plugin.zip) 을 내려받습니다.
2. ChatGPT **웹**에서 사이드바 **Plugins(플러그인)** 를 엽니다.
3. **Add ZIP file(ZIP 파일 추가)** 또는 **Add(+) › Upload** 를 누르고 zip 을 고릅니다. (이 메뉴는 요금제·워크스페이스 설정에 따라 보이지 않을 수 있습니다.)
4. **쓰기:**
   - 메시지 칸에 `@` 를 입력하고 **공문 도우미** 를 고른 뒤 요청합니다. 예: `@공문 도우미 관내 초·중학교에 보내는 [제출] 공문 써줘 …`
   - 또는 메시지 칸의 **+ › Plugins** 에서 고릅니다.
   - 설치만 해 두면 관련 요청에 자동으로도 쓰입니다.

**직접 만들기(대안):** ZIP 추가 메뉴가 없으면 Plugin Directory 에서 **Plugin Creator** 를 설치하고, 새 대화에서 `@plugin-creator` 를 부른 뒤 `gongmun-writer.zip`, `minwon-answer.zip` 을 첨부하고 “이 두 스킬로 ‘공문 도우미’ 플러그인을 만들어 줘”라고 요청합니다. 만들어진 플러그인은 `@공문 도우미` 로 부릅니다.

---

## 방법 3. 워크스페이스 관리자: GitHub에서 가져오기

ChatGPT Business·Enterprise·Edu 관리자는 이 저장소를 그대로 가져와 구성원 전체에 배포할 수 있습니다(이 저장소에는 ChatGPT가 읽는 Claude 호환 마켓플레이스 파일과 플러그인 정보가 들어 있습니다).

1. **Admin console › Plugins › Add › Import marketplace** 를 고릅니다.
2. 저장소 주소 `https://github.com/ZZombie04/gongmun-skills` 를 넣습니다.
3. 가져온 **gongmun-office** 의 설치 정책(누가 쓸 수 있는지)을 정합니다. 기본으로 하루에 한 번 저장소와 자동 동기화됩니다.
4. 구성원은 메시지 칸에서 `@공문 도우미` 로 부릅니다.

---

## 방법 4. 프로젝트(모든 요금제)

1. [project-pack.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/project-pack.zip) 을 내려받아 풉니다.
2. 사이드바 **Projects(프로젝트)** 옆 **+(새 프로젝트)** 를 눌러 ‘공문 도우미’ 프로젝트를 만듭니다.
3. 프로젝트 이름 옆 **••• › Project settings(프로젝트 설정)** 를 열고 **Instructions(지침)** 칸에 `지침_통합.md` 의 내용을 전부 붙여 넣은 뒤 저장합니다.
   - 공문만: `지침_공문작성.md`, 민원 답변만: `지침_국민신문고답변.md`
   - 세 파일 모두 8,000자 이하라 지침 칸에 그대로 들어갑니다.
4. 프로젝트 화면의 **Add files(파일 추가)** 로 `지식_공문작성.md`, `지식_국민신문고답변.md` 두 파일을 올립니다. (무료 요금제도 파일 2개는 올릴 수 있습니다.)
5. 그 프로젝트 안에서 새 대화를 시작해 요청합니다.

---

## 잘 안 될 때

| 증상 | 확인할 것 |
|---|---|
| Plugins·Skills 메뉴가 없다 | 요금제·워크스페이스 설정에 따라 다릅니다. 방법 4(프로젝트)는 모든 요금제에서 됩니다 |
| 스킬이 Blocked 로 표시된다 | 내려받은 zip 을 그대로 올렸는지 확인. 워크스페이스 정책일 수 있어 관리자에게 문의 |
| `@` 목록에 안 나온다 | `@` 는 **플러그인**에만 쓰입니다(방법 2·3). 스킬(방법 1)은 자동으로 쓰입니다 |
| 요일이 틀린다 | 대화에 “요일은 계산해서 확인해 줘”라고 덧붙이세요. 프로젝트 방식은 지침의 월별 1일 요일표로 셉니다 |
