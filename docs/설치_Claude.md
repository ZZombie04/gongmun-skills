# Claude에 설치하기 (claude.ai 웹·데스크톱 앱·모바일)

2026년 12월 화면 기준입니다. 메뉴 이름은 영어·한국어 화면에 따라 다르게 보일 수 있어 둘 다 적었습니다.

세 가지 방법이 있습니다. **방법 1(스킬 올리기)** 을 권합니다.

| 방법 | 요금제 | 장점 |
|---|---|---|
| 1. 스킬 올리기 | Free·Pro·Max·Team·Enterprise | 가장 간단. 요청하면 자동으로 쓰이고 `/` 로 부를 수 있음 |
| 2. 플러그인(GitHub 주소로 추가) | 플러그인 메뉴가 보이는 계정 | 두 스킬을 한 번에. 저장소가 바뀌면 새 판을 받을 수 있음. Claude Code와도 공유 |
| 3. 프로젝트 | 모든 요금제 | 스킬 메뉴가 없거나 회사 정책으로 막혔을 때 |

---

## 방법 1. 스킬 올리기

### 준비(처음 한 번)

1. claude.ai 왼쪽 아래 이름을 눌러 **Settings(설정) › Capabilities(기능)** 로 갑니다.
2. **Code execution and file creation(코드 실행 및 파일 생성)** 을 켭니다. 스킬은 이 기능이 켜져 있어야 동작합니다.
3. Team·Enterprise 계정은 관리자가 조직 설정에서 사용자 스킬(User-created skills)을 허용해야 메뉴가 보입니다.

### 파일 내려받기

- [gongmun-writer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/claude/gongmun-writer.zip) — 공문 작성
- [minwon-answer.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/claude/minwon-answer.zip) — 국민신문고 답변

zip 을 **풀지 말고** 그대로 둡니다. (zip 안에 `gongmun-writer/SKILL.md` 처럼 스킬 폴더가 맨 위에 있어야 하며, 이 파일은 그렇게 만들어져 있습니다.)

### 올리기

1. 왼쪽 메뉴에서 **Customize(맞춤 설정)** 를 누르고 **Skills(스킬)** 로 갑니다. 바로 가기: <https://claude.ai/customize/skills>
2. 오른쪽 위 **Add(추가) › Upload skill(스킬 올리기)** 를 누릅니다.
3. `gongmun-writer.zip` 을 고릅니다. 같은 방법으로 `minwon-answer.zip` 도 올립니다.
4. 목록에서 두 스킬의 스위치가 **켜짐**인지 확인합니다.

### 쓰기

- **그냥 요청하면 됩니다.** ‘공문 써줘’, ‘기안해줘’, ‘국민신문고 답변 써줘’처럼 쓰면 Claude가 알맞은 스킬을 골라 씁니다.
- **직접 부르기:** 메시지 칸에 `/` 를 입력하면 스킬 목록이 뜹니다. `gongmun-writer` 또는 `minwon-answer` 를 고른 뒤 요청을 이어 씁니다.
- 데스크톱 앱·모바일 앱에서도 같은 계정이면 그대로 쓸 수 있습니다.

---

## 방법 2. 플러그인으로 한 번에(GitHub 주소)

1. **Customize(맞춤 설정) › Plugins(플러그인)** 로 갑니다.
2. **Add(추가) › Add marketplace(마켓플레이스 추가)** 를 누르고 아래 중 하나를 넣습니다.
   ```
   ZZombie04/gongmun-skills
   ```
   또는 `https://github.com/ZZombie04/gongmun-skills`
3. 마켓플레이스 목록에 나온 **gongmun-office** 를 설치(Install)합니다.
4. 메시지 칸에 `/` 를 입력하면 `gongmun-office:gongmun-writer`, `gongmun-office:minwon-answer` 로 보입니다.

**zip 으로 올리기:** 마켓플레이스 추가가 안 되면 [gongmun-office-plugin.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/plugin/gongmun-office-plugin.zip) 을 내려받아 **Plugins › Add › Upload plugin(플러그인 올리기)** 으로 올립니다.

설치한 플러그인은 같은 계정의 Claude Code에도 나타납니다(Claude Code에서 `/reload-plugins`).

---

## 방법 3. 프로젝트(스킬 메뉴가 없을 때)

1. [project-pack.zip](https://github.com/ZZombie04/gongmun-skills/raw/main/dist/project-pack.zip) 을 내려받아 풉니다.
2. 왼쪽 **Projects(프로젝트) › New project(새 프로젝트)** 를 만듭니다. 이름 예: ‘공문 도우미’.
3. 프로젝트 오른쪽 **Instructions(지침)** 의 편집을 눌러 `지침_통합.md` 의 내용을 전부 복사해 붙여 넣습니다.
   - 공문만 쓰면 `지침_공문작성.md`, 민원 답변만 쓰면 `지침_국민신문고답변.md` 를 써도 됩니다.
4. **Files(파일) › 추가** 로 `지식_공문작성.md`, `지식_국민신문고답변.md` 를 올립니다.
5. 그 프로젝트 안에서 새 대화를 시작해 요청합니다.

---

## 새 판으로 바꾸기

- 방법 1: 스킬 목록에서 옛 스킬을 지우고(또는 ••• › 바꾸기) 새 zip 을 올립니다.
- 방법 2: 플러그인 화면에서 마켓플레이스를 새로 고치거나(업데이트) 다시 설치합니다.
- 방법 3: 지침 칸 내용과 지식 파일을 새 파일로 바꿉니다.

## 잘 안 될 때

| 증상 | 확인할 것 |
|---|---|
| Skills 메뉴가 없다 | 설정에서 코드 실행 켜기. Team·Enterprise 는 관리자 허용 필요. 그래도 없으면 방법 3 |
| zip 을 올리면 오류 | zip 을 풀었다가 다시 묶지 말고 내려받은 그대로 올리기. `dist/claude/` 의 파일인지 확인 |
| 스킬이 안 쓰이는 것 같다 | 스킬 스위치가 켜졌는지 확인. `/gongmun-writer` 로 직접 부르기 |
| 요일·날짜가 틀린다 | 코드 실행이 꺼져 있으면 요일 계산·검사기가 돌지 않습니다. 설정에서 켜기 |
| 공문표시제 머리말이 안 붙는다 | ‘학교로 보내는 공문’처럼 수신이 학교임을 요청에 적기 |
