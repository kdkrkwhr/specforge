# specforge

**코드베이스를 AI 코딩 에이전트가 바로 실행할 수 있는, 검증된 작업지시서로 컴파일합니다.**

[![tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![dependencies](https://img.shields.io/badge/runtime%20dependencies-0-brightgreen)](SKILL.md)
[![license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

[English](README.md) | **한국어**

---

## 문제

AI 코딩 에이전트는 자신감은 넘치지만 근거가 없습니다. 모호한 요청을 주면 존재하지 않는 파일을
만들어내고, Unity 프리팹을 손으로 고치고, `package-lock.json`을 건드린 뒤, 아무것도 실행하지 않고
"완료"라고 보고합니다. 프롬프트를 더 세게 쓰는 것으로는 고쳐지지 않습니다. 빠진 것은 컨텍스트와
증명이지, 공손함이 아니기 때문입니다.

## 해결

`specforge`는 에이전트가 무엇을 믿어도 되는지를 바꾸는 두 개의 명령입니다.

1. **`scan_context.py`** 가 실제 저장소를 읽어 스택, 디렉터리 구조, 문서 상태, 안전 가드레일,
   검증 커맨드, git 메타데이터를 담은 컨텍스트 번들을 만듭니다.
2. **템플릿** 이 그 번들을 근거 인용, 명시적 가정 목록, 수정해도 되는 파일 표, 측정 가능한
   완료 기준을 갖춘 작업지시서로 바꿉니다.
3. **`verify_spec.py`** 가 에이전트가 보기 전에 스펙을 검문합니다. 없는 경로, 금지된 수정, 모호한
   표현, 빠진 검증은 모두 실패합니다.

만들지 않는 것:

- 존재하지 않는데 `[NEW]`로도 표시되지 않은 경로
- 엔진이 소유한 YAML이나 lock 파일을 고치라는 지시
- 실행 가능한 커맨드와 확인 가능한 결과가 없는 "완료"
- `적절히`, `TBD`, `as needed`, `etc.`로 가득한 스펙

## 아키텍처

```text
대상 저장소
      │
      ▼
scan_context.py ──► 컨텍스트 번들 (json | markdown)
      │                    │
      │                    ├── ZERO_DOC ─────────► templates/zero_doc_spec.md
      │                    ├── REPO_DOCS ────────► templates/wiki_grounded_spec.md
      │                    └── EXTERNAL_SSOT ────► templates/wiki_grounded_spec.md
      │                                                  │
      │                                                  ▼
      │                                             spec.md
      │                                                  │
      └──────────────────────────────────────────► verify_spec.py
                                                         │
                                              FAIL ◄─────┤
                                                │        │
                                                └──► 수정 │
                                                         ▼
                                                   PASS ──► AI 코딩 에이전트
```

```mermaid
flowchart LR
    A[대상 저장소] --> B[scan_context.py]
    B --> C[컨텍스트 번들]
    C -->|ZERO_DOC| D[zero_doc_spec.md]
    C -->|REPO_DOCS 또는 EXTERNAL_SSOT| E[wiki_grounded_spec.md]
    C -->|다단계 목표| F[autonomous_goal.md]
    D --> G[spec.md]
    E --> G
    F --> G
    G --> H[verify_spec.py]
    H -->|FAIL| G
    H -->|PASS| I[AI 코딩 에이전트]
```

## 30초 퀵 스타트

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge

./install.sh                 # Windows: .\install.ps1
cd ~/your-project

python ~/.claude/skills/specforge/scripts/scan_context.py --target . --format markdown
```

그다음 에이전트에게 물으면 됩니다.

> specforge 스킬로 이 서비스에 환불 기능을 추가하는 작업지시서를 써 줘.

Claude Code, Codex CLI, Cursor 모두 됩니다. 스킬은 표준 `SKILL.md`이고, 저장소에 설치하면
`.cursor/rules/specforge.mdc`가 함께 생성됩니다.

## 실제 동작

Unity 프로젝트에 `scan_context.py`를 실행한 결과(일부):

```text
# specforge context — SkyRunner
> mode: ZERO_DOC · branch: ZERO_DOC
> engine: Unity 2022.3.16f1
> primary language: C# · files: 15

## 4. Safety Guardrails
- Unity project: never edit .unity, .prefab, .mat, .asset, or .meta YAML files directly.
  Serialized YAML carries fileIDs/guids that corrupt the project when hand-patched.
- Implement behaviour through runtime C# scripts injected or attached at runtime ...
- Protected patterns: *.unity, *.prefab, *.mat, *.asset, *.meta

## 5. Verification Commands
| compile | Unity -batchmode -nographics -quit -projectPath . -logFile - | ... |
```

실제 스펙에 `verify_spec.py`를 실행한 결과(일부):

```text
# specforge verification — PASS
- errors: 0 · warnings: 0 · score: 100/100 · strict: True

| Check | Status | Summary |
| path-existence | pass | 31 referenced path(s) checked; all resolve (4 marked [NEW]) |
| protected-files | pass | No unsafe protected-file instruction |
| done-criteria | pass | Done Criteria present (6 checklist item(s)) |
| verification-commands | pass | 1 executable verification command(s) found |
```

## 예전엔 잘못되던 세 가지 프롬프트

### 1. 문서가 없는 Python 서비스 — "환불 추가해 줘"

저장소에 README도, docs도, `AGENTS.md`도 없습니다. 스펙이 인용할 것이 없으므로 코드에서 동작을
재구성하고, 모든 추측을 가정으로 표시합니다.

> "잔액은 저장되지 않고 엔트리 합계로 계산된다(`src/ledger/service.py`). 가정 A2: 환불은 원본을
> 지우지 않고 반대 엔트리를 추가한다."

→ 검증된 결과: [`examples/sample_zero_doc_output.md`](examples/sample_zero_doc_output.md)
(100/100, strict)

### 2. 문서가 있는 TypeScript API — "취소 사유 기록"

`AGENTS.md`에는 *"공개 API 응답은 하위 호환이 유지되어야 하며, 필드를 추가할 뿐 이름을 바꾸지
않는다"*가 있고 `docs/architecture.md`에는 취소 가능 시점이 정의되어 있습니다. 둘 다 인용된 요구사항이
되고, 문서가 다루지 않는 부분은 충돌 표에 남습니다.

→ 검증된 결과: [`examples/sample_wiki_output.md`](examples/sample_wiki_output.md)
(100/100, strict)

### 3. Unity 게임플레이 변경 — "2단 점프 추가"

specforge 없이는 `Player.prefab` YAML을 고쳐 씬을 깨뜨립니다. specforge가 있으면 스캐너가 Unity
2022.3.16f1을 감지하고, 스펙은 안전한 경로로 강제됩니다. 런타임 C# 스크립트로 동작을 추가하고,
`.prefab` / `.unity` / `.mat` / `.asset` / `.meta`는 절대 건드리지 않으며, 로그에 `error CS`가 없는지
배치모드 컴파일로 검증합니다.

→ 형태: [`templates/zero_doc_spec.md`](templates/zero_doc_spec.md)

오래 도는 작업에는 [`templates/autonomous_goal.md`](templates/autonomous_goal.md)를 씁니다. 성공 지표,
종료 검사를 가진 마일스톤, 루프 프로토콜, 그리고 멈춰야 하는 조건이 들어 있습니다.

## 설치

| 명령 | 하는 일 |
|---|---|
| `./install.sh` | 전역 설치: `~/.claude/skills/specforge`, `~/.codex/skills/specforge` |
| `./install.sh --project <path>` | 저장소 설치: `<path>/.claude/skills`, `<path>/.codex/skills`, 그리고 `<path>/.cursor/rules/specforge.mdc` |
| `./install.sh --uninstall` | 전역 설치 제거 |
| `./install.sh --project <path> --uninstall` | 저장소 설치와 Cursor 규칙 제거 |
| `./install.sh --dry-run` | 쓰지 않고 계획만 출력 |
| `.\install.ps1 [-Project <path>] [-Uninstall] [-DryRun]` | Windows PowerShell에서 동일 |

두 설치 스크립트 모두 `SKILL.md`, `scripts/`, `templates/`를 복사하고, `__pycache__`를 제외하며,
설치된 경로에서 스캐너를 스모크 테스트합니다. Cursor 규칙은 UTF-8 **BOM 없이**,
`alwaysApply: false`로 생성되어 참조할 때만 동작합니다.

## CLI 레퍼런스

### `scripts/scan_context.py`

| 플래그 | 기본값 | 설명 |
|---|---|---|
| `--target <path>` | 필수 | 스캔할 프로젝트 디렉터리 |
| `--format json\|markdown` | `markdown` | 기계용 번들 또는 에이전트용 요약 |
| `--max-depth <n>` | `3` | 디렉터리 표시 깊이 (0–12) |
| `--version` | — | 버전 출력 |

출력 섹션: 프로젝트 정체성과 스택 · 디렉터리 구조 · SSoT/문서 · 안전 가드레일 · 검증 커맨드 ·
git 메타데이터 · 경고.

종료 코드: `0` 스캔 완료(품질 저하는 경고로 보고), `1` 잘못된 대상 또는 치명적 오류.

### `scripts/verify_spec.py`

| 플래그 | 기본값 | 설명 |
|---|---|---|
| `--spec <file>` | 필수 | 검증할 마크다운 스펙 |
| `--target <path>` | 필수 | 스펙이 대상으로 하는 프로젝트 |
| `--strict` | 꺼짐 | 경고도 실패로 처리 |
| `--format json\|markdown` | `markdown` | 보고서 형식 |
| `--version` | — | 버전 출력 |

| 검사 | 실패 조건 |
|---|---|
| `path-existence` | 참조한 경로가 없고 `[NEW]`로 표시되지 않음 |
| `protected-files` | `.unity` / `.prefab` / `.mat` / `.asset` / `.meta` / lock 파일을 고치라고 지시 |
| `done-criteria` | 완료 기준 섹션이 없거나 비어 있음 |
| `verification-commands` | 실행 가능한 커맨드(`pytest`, `npm test`, `cargo test`, `go test`, `Unity -batchmode` 등)가 없음 |
| `vagueness` | `적절히`, `TBD`, `as needed`, `etc.` 등 모호 표현 (경고, `--strict`에서 실패) |
| `placeholders` | 채워지지 않은 `{{...}}`, `<PLACEHOLDER>`, `INSERT`, `YOUR_...` (경고) |
| `structure` | 목표 / 범위 / 가정 / 대상 파일 섹션 누락 (경고) |

종료 코드: `0` 통과, `1` 실패, `2` 사용 오류(스펙 또는 대상 경로 오류).

## 그라운딩 방식

스캐너가 문서 상태를 분류하고, 스펙은 가장 정직한 가지를 따릅니다.

| 모드 | 감지 조건 | 템플릿 | 규칙 |
|---|---|---|---|
| `EXTERNAL_SSOT` | 문서가 링크만 있거나, 사용자가 위키 / Notion / Confluence 페이지를 지정 | `wiki_grounded_spec.md` | 모든 요구사항에 URL + 리비전 인용 |
| `REPO_DOCS` | `README`, `docs/`, `ADR/`, `AGENTS.md`, `CLAUDE.md`에 내용이 있음 | `wiki_grounded_spec.md` | 모든 요구사항에 경로 + 헤딩 인용 |
| `ZERO_DOC` | 문서가 전혀 없음 | `zero_doc_spec.md` | 모든 주장은 근거 또는 반증 가능한 가정 |

출처가 충돌할 때의 우선순위: **코드와 테스트 > 현재 문서 > 외부 위키 > 주석**.
충돌은 표에 기록하며, 조용히 해결하지 않습니다.

## '완료'의 기준

스펙은 다음을 갖추어야 전달됩니다.

- 모든 경로가 존재하거나 `[NEW]`인 대상 파일 표
- 최소 하나의 실행 가능한 검증 커맨드
- 기계나 리뷰어가 체크할 수 있는 완료 기준: 커맨드 + 기대 출력, 입력 → 출력, 오류 경로
- 스캐너가 준 가드레일(엔진별 규칙 포함) 복사
- `verify_spec.py --strict`가 `PASS`를 반환

## 저장소 구조

```text
specforge/
├── SKILL.md                     에이전트 스킬 정의 (Claude Code / Codex / Cursor)
├── scripts/
│   ├── scan_context.py          저장소 → 컨텍스트 번들
│   └── verify_spec.py           스펙 → 통과/실패
├── templates/
│   ├── zero_doc_spec.md
│   ├── wiki_grounded_spec.md
│   └── autonomous_goal.md
├── examples/
│   ├── sample_zero_doc_output.md
│   └── sample_wiki_output.md
├── tests/
│   ├── test_scan_context.py
│   ├── test_verify_spec.py
│   ├── test_install_and_examples.py
│   └── fixtures/                문서 없는 Python, 문서 있는 Node/TS, Unity 프로젝트
├── install.sh / install.ps1
└── .github/workflows/test.yml   Ubuntu · Windows · macOS × Python 3.10 · 3.12
```

## 설계 원칙

- **의존성 0.** Python 표준 라이브러리만 사용합니다. 잠긴 CI를 포함해 에이전트가 도는 곳이면 어디서든 돕니다.
- **Windows 안전.** 모든 읽기는 `utf-8` + `errors="replace"`, stdout/stderr는 UTF-8로 재설정되어
  `cp1252`·`cp949` 콘솔에서도 스캔이 죽지 않습니다.
- **죽지 않고 저하.** 깨진 `package.json`, 잘못된 TOML, 읽을 수 없는 디렉터리, git이 아닌 폴더,
  깨진 인코딩은 트레이스백이 아니라 경고가 됩니다.
- **검증기가 제품이다.** 실패할 수 없는 예쁜 템플릿은 제안일 뿐입니다. 스펙을 실행 가능하게 만드는
  것은 관문입니다.

## 개발

```bash
python -m unittest discover -s tests -v
python scripts/scan_context.py --target tests/fixtures/unity_project --format markdown
python scripts/verify_spec.py --spec examples/sample_wiki_output.md --target tests/fixtures/repo_docs_node --strict
```

테스트 스위트는 `install.sh`도 실제로 실행하며(Windows에서는 건너뜀), 두 예시가 계속 검증을
통과하는지 확인합니다. 그래서 문서가 동작과 어긋날 수 없습니다.

## 라이선스

[MIT](LICENSE) © 2026 kdkrkwhr
