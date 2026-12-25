# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Skills.sh에서 설치](https://img.shields.io/badge/Skills.sh-Install-24292f)](https://www.skills.sh/kdkrkwhr/specforge/specforge)

[English](README.md) · **한국어** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

**“환불 기능 추가해 줘”라는 요청을 저장소와 대조해 검증할 수 있는 작업지시서로 만듭니다.**
Specforge가 코드와 문서를 스캔하면 에이전트가 그 근거로 작업지시서를 작성합니다.
구현에 들어가기 전에 검증기가 없는 파일 경로, 보호 파일 수정 지시, 빠진 완료 기준을 찾아냅니다.

[빠른 설치](#빠른-설치) · [작업지시서 작성](#한-줄-요청으로-작업지시서-작성하기) · [검증 데모](#데모-따라-하기) · [GPT-6.3 Astra Persistent Mode와 Claude Code 목표 설정](#장기-작업-목표-설정) · [CLI](#cli-사용법)

![Unity 프로젝트의 문서와 보호 파일을 확인한 뒤 작업지시서를 검증하는 터미널 데모](docs/specforge-demo-ko.gif)

*Unity 프로젝트를 가정한 시연 화면입니다. 배포 버전은 [최신 릴리스](https://github.com/kdkrkwhr/specforge/releases/latest)에서 확인하세요.*

## 빠른 설치

아래에서 한 가지 방법을 골라 설치하세요. 스캐너와 검증기는 Python 3.10 이상에서 표준 라이브러리만으로 실행됩니다.

**Claude Code** · v2.1.275 이상에서 다음 한 줄을 채팅창에 입력하면 마켓플레이스 등록과 플러그인 설치를 한 번에 할 수 있습니다. [공식 설치 안내](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)

```text
/plugin install specforge --marketplace kdkrkwhr/specforge
```

**Codex CLI** · Codex 대화창에 스킬 폴더 주소를 포함한 다음 문장을 입력하세요.

```text
$skill-installer install https://github.com/kdkrkwhr/specforge/tree/main/skills/specforge
```

**Skills CLI** · Node.js와 npx가 있다면 대상 프로젝트의 터미널에서 실행하고 사용할 에이전트를 선택하세요.

```bash
npx skills add kdkrkwhr/specforge
```

Cursor 규칙이 필요하거나 직접 설치하려면 [저장소의 설치 스크립트](#설치-스크립트)를 사용하세요.
설치한 스킬이 목록에 보이지 않으면 대상 프로젝트에서 새 세션을 여세요.

### 에이전트에 작업지시서 요청하기

| 에이전트 | 대화창에 입력할 예시 |
|---|---|
| Claude Code 플러그인 | `/specforge:specforge 환불 기능 작업지시서를 작성하고 엄격 모드로 검증해 줘.` |
| Codex CLI | `$specforge 환불 작업지시서를 작성해 줘. 잔액 계산의 근거와 중복 환불 테스트를 포함해 줘.` |
| Cursor 프로젝트 규칙 | `@specforge 환불 작업지시서에 수정할 파일과 결과를 확인할 명령을 적어 줘.` |

### 한 줄 요청으로 작업지시서 작성하기

예제 원장은 거래 내역을 합산해 잔액을 계산합니다. 에이전트는 이 코드를 읽고 원거래를 보존하는 환불 방식을 제안합니다.
전액 환불만 지원할지는 구현 전에 확인할 가정으로 남깁니다. [한국어 작업지시서 전문](examples/sample_zero_doc_output.ko.md)

![환불 요청에서 출발해 잔액 계산 근거와 가정, 대상 파일, 중복 환불 테스트를 refund.md에 작성하는 과정](docs/draft-ko.gif)

### 문서에서 구현 조건 찾기

주문 취소 사유를 추가하려면 기존 API 응답과 배송 후 취소 규칙을 지켜야 합니다.
에이전트는 각 조건 옆에 근거 문서를 적고, 사유를 생략한 경우와 배송이 시작된 경우를 테스트에 포함합니다.
[주문 취소 작업지시서](examples/sample_wiki_output.md)

![AGENTS.md의 호환성 규칙과 아키텍처 문서의 HTTP 409 규칙을 주문 취소 작업지시서에 인용하는 과정](docs/sources-ko.gif)

## 장기 작업 목표 설정

[환불 목표 파일](examples/sample_autonomous_goal.md)은 기존 테스트 3개에서 시작해 잔액 복원, 중복 환불 거절, 잘못된 ID 거절을 차례로 검증합니다.
각 단계의 통과 조건과 작업을 멈출 조건을 함께 적어 두세요.

![기존 테스트 3개에서 목표 6개까지 단계별 검증과 중단 조건을 GOAL.md에 작성하는 과정](docs/goal-ko.gif)

### GPT-6.3 Astra Persistent Mode (`/goal`)

[장기 작업 템플릿](skills/specforge/templates/autonomous_goal.md)에 단계별 목표, 검증 명령, 수정할 파일과 중단 조건을 적습니다.
지원되는 Codex 환경에서 GPT-6.3 Astra를 선택하면 `/goal` 또는 `/persistent`로 Persistent Mode를 켤 수 있습니다. [OpenAI 공식 안내](https://learn.chatgpt.com/docs/long-running-work?surface=app)

먼저 `$specforge`에 `GOAL.md` 작성과 엄격 모드 검증을 요청하세요. 목표 파일을 검토한 뒤 대상 프로젝트에서 다음 명령으로 실행합니다.

```text
/goal GOAL.md에 따라 각 단계의 검증 명령을 실행하고 결과를 기록해 줘. 목표 달성, 작업을 막는 문제 발생, 두 번 연속 진전 없음, 24시간 경과 중 하나라도 해당하면 멈추고 보고해 줘.
```

### Claude Code 자율 작업

`/specforge:specforge`로 목표 파일을 준비한 뒤 `/goal`에 완료 조건을 적으세요.
예시의 24시간은 작업지시서에 정한 시간 상한입니다. [Claude Code 명령 안내](https://code.claude.com/docs/en/commands)

```text
/goal GOAL.md에 따라 원장 테스트 6개와 환불 완료 기준을 모두 통과할 때까지 진행해 줘. 파일 범위와 시간 상한을 지키고 최종 테스트 출력을 보고해 줘.
```

## 데모 따라 하기

![검증기가 60번째 줄의 services.py를 찾지 못해 88점으로 실패합니다. service.py로 고치면 100점으로 통과합니다.](docs/verify-refund.gif)

예제 프로젝트가 저장소에 포함되어 있습니다. 빈 작업 폴더에서 아래 명령을 실행하세요.

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge
python skills/specforge/scripts/scan_context.py --target tests/fixtures/zero_doc_py
python -c "import shutil; shutil.copyfile('examples/sample_zero_doc_output.md', 'refund.md')"
python skills/specforge/scripts/verify_spec.py --spec refund.md --target tests/fixtures/zero_doc_py --strict
```

1. `refund.md`의 **Target Files** 표에서 `src/ledger/service.py` 한 곳만 `src/ledger/services.py`로 바꿉니다.
2. 마지막 명령을 다시 실행하면 `FAIL`과 `88/100`이 표시되고 60번째 줄에서 잘못된 경로를 찾습니다.
3. 파일명에서 마지막 `s`를 지우고 다시 실행합니다. 경로 참조 31개 중 27개는 실제 파일과 일치하고 4개는 `[NEW]`로 표시되어 `100/100`으로 통과합니다.

이 점수는 작업지시서의 검증 결과입니다. 구현을 마친 에이전트는 작업지시서에 적힌 테스트를 실행하고 결과를 보고해야 합니다.

## 템플릿 선택

[Specforge 스킬](skills/specforge/SKILL.md)은 프로젝트의 기술 스택, 디렉터리 구조, 문서, 수정 제한과 검증 명령부터 확인합니다.
코드와 문서가 충돌하는 지점은 작업지시서에 기록해 구현 전에 검토할 수 있게 합니다.

| 근거 | 작업지시서 작성 방법 |
|---|---|
| `ZERO_DOC` | [코드와 테스트](skills/specforge/templates/zero_doc_spec.md)를 근거로 동작을 설명하고 가정과 확인 방법을 적습니다. [Python 예제](examples/sample_zero_doc_output.ko.md) |
| `REPO_DOCS` | [문서 기반 템플릿](skills/specforge/templates/wiki_grounded_spec.md)에 파일 경로와 섹션 제목을 인용합니다. [TypeScript 주문 취소 예제](examples/sample_wiki_output.md) |
| `EXTERNAL_SSOT` | 각 요구사항에 위키 URL과 리비전을 적고 현재 코드와의 차이를 기록합니다. |
| 여러 단계의 작업 | 같은 근거를 [목표 템플릿](skills/specforge/templates/autonomous_goal.md)에 담고 단계별 검증 방법과 작업 한도를 정합니다. |

## 여러 프로젝트를 함께 다루기

에이전트에게 저장소 루트를 스캔한 뒤 각 검증 명령을 실행할 폴더도 적어 달라고 요청하세요.
Specforge 저장소 루트에서 다음 명령으로 예제 프로젝트들을 한 번에 스캔할 수 있습니다.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures
```

| 실행 폴더 | 검증 명령 예시 | 확인 대상 |
|---|---|---|
| `zero_doc_py` | `python -m unittest discover -s tests -v` | 원장 잔액과 이체 동작 |
| `repo_docs_node` | `npm test` | 개발 의존성이 설치된 환경의 주문 테스트 |

출력의 **Run from**은 스캔 대상 기준 상대 경로이며 JSON에서는 `verification.commands[].cwd`로 확인합니다.
작업지시서의 파일 경로도 같은 기준을 씁니다. `zero_doc_py/src/ledger/service.py:1`처럼 줄 번호도 붙일 수 있습니다.
제안된 명령은 실행 전에 내용을 확인하세요.

스캐너는 `--max-depth`와 디렉터리 목록 한도 안에서 두 단계 아래까지 최대 32개 프로젝트 폴더를 찾습니다.
Python, Node, Go, Rust, Java, .NET, Unity의 프로젝트 파일을 인식합니다.
더 깊은 구조나 다른 기술 스택은 해당 폴더를 직접 지정하고 프로젝트의 빌드 안내와 CI를 근거로 사용하세요.

### Unity 2단 점프

[작업지시서](examples/sample_unity_output.ko.md)는 착지 전 점프를 두 번까지 허용합니다.
[구현 코드와 플레이 모드 검사](examples/unity)는 벽 접촉과 착지 후의 점프 횟수도 확인합니다.
작업지시서 자체는 Python만으로 검증할 수 있습니다.

```bash
python skills/specforge/scripts/verify_spec.py --spec examples/sample_unity_output.ko.md --target tests/fixtures/unity_project --strict
```

물리 검사까지 실행하려면 `UNITY_EDITOR`에 라이선스가 활성화된 Unity 에디터 실행 파일의 전체 경로를 지정하고
`python examples/unity/run_checks.py`를 실행하세요. 임시 프로젝트에서 `JumpChecks PASS 7/7`이 출력됩니다.
`--before`를 붙이면 원본에서 세 번째 점프가 허용되는 오류를 재현할 수 있습니다.
스캔용 예제의 버전은 2022.3.16f1이고, 별도 플레이 모드 검사는 6000.3.30f1에서 실행했습니다.

## 설치 스크립트

복제한 Specforge 저장소에서 설치 범위를 선택하세요. 예제 경로는 실제 프로젝트 폴더로 바꾸세요.

| 범위 | macOS / Linux | Windows PowerShell |
|---|---|---|
| 현재 사용자 | `./install.sh` | `.\install.ps1` |
| 프로젝트와 Cursor 규칙 | `./install.sh --project ../my-app` | `.\install.ps1 -Project ..\my-app` |
| 변경 내용 미리 보기 | `--dry-run` 추가 | `-DryRun` 추가 |
| 같은 범위에서 제거 | `--uninstall` 추가 | `-Uninstall` 추가 |
| 버전 확인 | `./install.sh --version` | `.\install.ps1 -Version` |

설치 스크립트는 지정한 위치 아래 `.claude/skills/specforge`, `.agents/skills/specforge`와
이전 버전 호환용 `.codex/skills/specforge`에 [스킬 폴더](skills/specforge)를 복사합니다.
프로젝트에 설치하면 `alwaysApply: false`가 설정된 `.cursor/rules/specforge.mdc`도 생성합니다.
설치 스크립트로 스킬을 직접 설치한 Claude Code에서는 `/specforge`를 사용합니다.

## CLI 사용법

Git 이력에는 최근 커밋의 ID와 날짜를 표시합니다. JSON의 `subject` 값은 빈 문자열입니다.

저장소 루트에서 실행하세요. 각 도구는 `--format markdown`(기본값), `--format json`, `--version`, `--help`를 해당되는 범위에서 지원합니다.
Python 3.10 이상을 `python3`로 실행하는 환경에서는 명령 앞의 `python`을 바꾸세요.

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| 도구 | 입력과 종료 코드 |
|---|---|
| [scan_context.py](skills/specforge/scripts/scan_context.py) | `--target`은 필수입니다. `--max-depth`로 디렉터리 표시 깊이를 0~12로 조정합니다(기본값 3). 경고를 포함한 성공은 0, 잘못된 대상은 1입니다. |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | `--spec`과 `--target`은 필수입니다. 통과는 0, 검증 실패는 1, 사용 오류는 2입니다. `--strict`에서는 경고도 실패로 처리합니다. |
| [eval_spec_quality.py](skills/specforge/scripts/eval_spec_quality.py) | `--benchmark`의 기본값은 [benchmarks/spec_quality](benchmarks/spec_quality)입니다. `OPENAI_API_KEY`가 필요하며, `--canned`로 녹음한 판정을 오프라인 재생할 수 있습니다. 채점 완료는 0, 사용·벤치마크 오류는 2, `--min-accuracy` 미달은 3, 모든 호출 실패는 4입니다. |

<details>
<summary>검증 항목 보기</summary>

| 항목 | 발견하는 문제 |
|---|---|
| `path-existence` | 대상 프로젝트에 경로가 없고 `[NEW]` 표시도 없음 |
| `protected-files` | 엔진 에셋이나 잠금 파일을 직접 수정하라는 지시 |
| `done-criteria` | 완료 기준이 빠졌거나 확인하기 어려울 정도로 내용이 부족함 |
| `verification-commands` | `pytest`, `npm test`, `Unity -batchmode` 등 검증기가 인식하는 명령이 없음 |
| `vagueness` | “적절히”, “TBD” 등 결정을 미루는 표현 |
| `placeholders` | 템플릿에 채우지 않은 항목이 남아 있음 |
| `structure` | 목표, 범위, 가정, 대상 파일 중 빠진 섹션이 있음 |

</details>

## 작업지시서 품질 측정

검증기는 결정론적이라 경로가 존재하고 명령이 실행 가능한지는 증명하지만, 완료 기준이 목표에 닿는지는 알지 못합니다. 그 검증기에서 100/100을 받으면서도 아무것도 바뀌지 않은 작업을 통과시키는 스펙이 있습니다.
`eval_spec_quality.py`는 그 층을 모델을 심사자로 세워 측정합니다. 벤치마크 [benchmarks/spec_quality](benchmarks/spec_quality)는 근거 방식 세 가지마다 좋은 스펙과 나쁜 스펙을 한 쌍씩 두었고, **나쁜 스펙 전부가 일부러 `verify_spec.py --strict`를 통과합니다.**

```bash
export OPENAI_API_KEY=...   # 환경변수에서만 읽고 파일로 저장하지 않습니다
python skills/specforge/scripts/eval_spec_quality.py --repeat 3 --model gpt-5.4-mini

# 오프라인: 녹음한 판정을 재생합니다. 키도 네트워크도 필요 없습니다
python skills/specforge/scripts/eval_spec_quality.py --canned tests/fixtures/spec_quality/canned_mini.json --repeat 1 --out /tmp/eval.json
```

심사자는 판정, 점수, 그리고 다섯 축의 지적을 돌려줍니다. 축은 목표 정합성, 판정 가능한 기준, 실패 경로, 근거의 정직성, 범위 규율입니다.
실행 결과에는 레이블 대비 정확도, 잘못된 통과·잘못된 차단 비율, 주입 결함 재현율, 반복 간 일치도, 입출력 토큰, 지연, 모델별 단가표로 계산한 1,000건당 비용이 담깁니다. 단가표는 `--price model=입력,캐시,출력`으로 덮어쓸 수 있고, 결과 JSON은 git이 무시하는 `reports/`에 남습니다.

## 개발

저장소 루트에서 `python -m unittest discover -s tests -v`를 실행하세요.
[CI](.github/workflows/test.yml)는 Ubuntu·Windows·macOS에서 Python 3.10과 3.12로 테스트하며,
각 운영체제의 Bash 또는 PowerShell 설치 과정과 한·영 예제의 엄격 모드 통과 여부를 확인합니다.

[MIT](LICENSE) © 2026 kdkrkwhr
