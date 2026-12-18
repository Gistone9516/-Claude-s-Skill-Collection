# Claude 전역 설정 저장소

Claude Code의 전역 규칙과 스킬을 담아 여러 컴퓨터 사이에서 동기화하는 저장소다. `~/.claude`에 그대로 clone 해서 쓴다.

## 구조

```
CLAUDE.md          전역 규칙 19개. 매 턴 자동 로드. 나머지는 전부 스킬에 있다
manifest.json      이 설치본이 갖춰야 할 스킬, 파일, 외부 앱 경로의 단일 출처
GUIDE.ko.md        사람이 읽는 상세 안내. 스킬 목록과 선택 기준, 이식 절차
settings.hooks.example.json  훅 배선 템플릿. settings.json 자체는 컴퓨터마다 달라 넣지 않는다
scripts/
  check-manifest.ps1   세션 시작마다 매니페스트와 실제 파일을 대조하고 경고
  guard.ps1            결과를 보는 훅. 쓰여진 파일과 만들어진 커밋을 검사
  pattern-guard.sh     명령문을 보는 훅. 파괴적 구문 9종을 실행 전에 경고
  manifest-nudge.sh    상기시키는 훅. SKILL.md의 규칙 수나 크기가 매니페스트와 어긋날 때만 알림
  gen-doc-lists.py     manifest의 ko, koWhen에서 README와 GUIDE 목록을 만듦. --check는 어긋나면 1
  learn-topic.py       Claude 작업 주제를 learning-harness 과목의 개념 목차에 넣고 옮김
  recall.py            MyNAS 의미 검색에 묻는 조회 도구. 서버가 꺼져 있으면 조용히 끝남
  recall-hook.py       상기시키는 훅. 지난 결정을 기억으로 말하면 결정 기록 후보를 붙임
  verify-artifacts.py  병렬 작업 결과를 파일과 확인 명령으로 판정
  brief-nudge.sh       연결을 뺀 훅. 처음 건드리는 파일에 브리핑을 제안하던 것(2026-11-21 해제)
  skill-gate.sh        불러오는 훅. 커밋, 에이전트 실행, 코드 수정, 문서 파일 작업 앞에서 해당 스킬을 아직 안 읽었으면 한 번 막음
  featuremap-link.py   기록하는 훅. 파일을 고친 세션을 가장 가까운 features.json의 해당 기능에 잇는다
  validate_doc.py      한국어 분량 실측
workflows/         저장 워크플로우. fanout-verified.js는 병렬 작업의 상한, 소유 겹침, 보고 형식을 코드로 검사
mods/work-panel/   작업 현황판 mod. 모든 세션이 상태를 올리고 CLI의 /panel이 그린다 (그 폴더의 README)
hooks/             외부 caveman 스킬이 쓰는 런타임 9개. 규칙을 강제하는 훅이 아니라 그 스킬의 기능이라 `scripts/`와 섞지 않고 벤더 기본 경로에 그대로 둔다
skills/            스킬 25개. 직접 만든 17개와 외부 8개. 쉬는 스킬은 `_parked/`
projects/<경로키>/memory/   폴더 단위 프로젝트 메모리
```

## 설계 핵심

규칙을 세 층으로 나눈다. 기준은 **지침이 행동하는 순간에 얼마나 가까이 있느냐**다.

| 층 | 무엇이 | 왜 |
|---|---|---|
| 훅 (`scripts/`) | 기계적으로 탐지 가능한 규칙 13종 | 가장 가깝다. 어길 수가 없다 |
| 스킬 | 그 작업을 할 때만 필요한 상세 수칙 | 작업 직전에 읽으므로 가깝다. 제때 읽히지 않는 경우가 많아 `skill-gate.sh`가 그 순간에 불러온다 |
| CLAUDE.md | 스킬을 읽기 전에 이미 참이어야 하는 것만 | 항상 있지만 그만큼 희석된다 |

세 층으로 나눈 근거는 실측이다. 스킬을 전문 정독하고도 같은 규칙(cp949 stdout)을 한 세션에서 두 번 어긴 일이 있었다. 파일 위치가 아니라 거리가 문제였다. 그래서 기계적으로 잡히는 것은 훅으로 내렸고, 나머지 중 CLAUDE.md에 요약본으로 중복돼 있던 11개는 지웠다. 스킬에 더 자세히 들어 있는데 요약본이 옆에 있으면 정확도만 떨어진다.

모든 규칙에는 고정 ID가 붙는다. 전역은 `G-`, 스킬은 접두어별로 `AI`(AI 특성), `SH`(셸), `DG`(진단), `VF`(검증), `AU`(자동화), `WR`(글쓰기), `RD`(README), `DC`(문서), `KT`(킷), `AO`(위임), `DF`(deepflow), `BF`(buildflow), `FF`(fusionflow), `HX`(hwpx), `PL`(portfolio-log), `CM`(caveman)을 쓴다. 순서를 바꿔도 상호 참조가 살아 있고 어느 규칙을 어겼는지 지목할 수 있다.

각 스킬 파일 머리에는 규칙 개수가 적혀 있다. 개수가 안 맞으면 규칙이 소리 없이 추가되거나 사라진 것이다.

AI가 읽는 파일은 전부 영어로 쓴다. 사람이 읽는 파일(이 README와 `GUIDE.ko.md`)만 한국어다.

## 새 컴퓨터에서 쓰기

```bash
git clone https://github.com/Gistone9516/-Claude-s-Skill-Collection.git ~/.claude
```

그다음 훅을 등록한다. `settings.hooks.example.json`의 `hooks` 블록을 통째로 `~/.claude/settings.json`에 옮기고, 안에 있는 `<CLAUDE_HOME>` 열네 군데를 자기 경로로 바꾸면 끝이다.

```
<CLAUDE_HOME>  ->  C:/Users/<계정>/.claude
```

역슬래시가 아니라 슬래시로 적는다. PowerShell과 bash가 둘 다 이 형태를 받으므로 훅마다 경로 표기를 달리할 필요가 없다.

`settings.json` 자체는 저장소에 넣지 않는다. 모델과 권한 설정처럼 컴퓨터마다 다른 값이 함께 들어 있어서, 옮겨 가면 맞을 이유가 없는 파일이기 때문이다. 옮겨야 하는 것은 훅 배선뿐이고 그것만 예제 파일로 떼어 뒀다.

등록되는 훅은 다섯 이벤트에 걸쳐 열두 묶음, 명령 열네 개다.

| 이벤트 | 등록되는 것 |
|---|---|
| SessionStart | check-manifest.ps1, caveman-activate.js, skill-gate.sh reset(압축과 clear 직후) |
| UserPromptSubmit | caveman-mode-tracker.js |
| PreToolUse | pattern-guard.sh(셸 명령), skill-gate.sh check(셸, 에이전트, 파일 편집) |
| PostToolUse | guard.ps1(파일 편집), manifest-nudge.sh, guard.ps1(git 명령, Bash와 PowerShell 각각), skill-gate.sh record(Skill, Read) |
| PostToolUseFailure | guard.ps1(셸 실패) |

`hooks/`에 있는 둘은 성격이 다르다. 규칙을 강제하는 것이 아니라 외부 `caveman` 스킬이 모드 상태를 유지하고 `/caveman-stats`를 만들어 내는 데 쓰는 런타임이다. 위 표의 나머지와 달리 없어도 규칙은 그대로 산다.

작업 현황판 mod(`mods/work-panel`)를 쓰려면 `settings.json`의 `env`에 `"CLAUDE_CODE_PLUGIN_DIRS": "C:/Users/<계정>/.claude/mods/work-panel"`을 넣는다. CLI와 VS Code가 같은 경로로 불러와야 서로의 상태를 본다. mod는 엔진 2.1.287 이상에서 돈다.

상태 표시줄 배지(`statusLine`)는 이 예제 파일이 나르지 못한다. 검사기가 `hooks` 트리만 비교하기 때문에 갈라져도 잡히지 않으니, 배지를 쓰려면 `manifest.json`의 `settingsKeys`에 적힌 명령을 직접 넣는다. 안 넣어도 나머지는 전부 동작한다.

세션을 띄우면 검사기가 빠진 스킬, 미등록 스킬, 이름 불일치, 규칙 ID 범위 어긋남, 예산 초과, 그리고 이 예제 파일과 실제 `settings.json`이 갈라진 것까지 알려 준다. 아홉 가지 항목 전부는 [GUIDE.ko.md](GUIDE.ko.md)에 있다. 수동 확인은 아래와 같다.

```
powershell -NoProfile -File "~/.claude/scripts/check-manifest.ps1" -Mode report
```

## 현재 상태

2026년 7월 29일에 전면 재정비했다. CLAUDE.md를 17,848바이트에서 8,555바이트로 줄이면서 규칙은 하나도 버리지 않았고, 스킬 본문을 영어로 통일했으며, 매니페스트 검사 체계를 새로 넣었다. 중복이던 `custom skill docs/` 폴더와 그 동기화 훅은 폐기하고 `GUIDE.ko.md` 한 장으로 대체했다.

`discord-bridge`와 `learning-harness` 두 스킬은 이번 정비 범위에서 제외했다. 매니페스트에는 등록되어 있고 본문은 이전 상태 그대로다.

자세한 내용은 [GUIDE.ko.md](GUIDE.ko.md)를 본다.
