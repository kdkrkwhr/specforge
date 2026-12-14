# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Skills.sh からインストール](https://img.shields.io/badge/Skills.sh-Install-24292f)](https://www.skills.sh/kdkrkwhr/specforge/specforge)

[English](README.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · **日本語** · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

**「返金機能を追加して」という一言から、リポジトリの内容と照合できる作業指示書を作成します。**
Specforge がコードとドキュメントを調べ、コーディングエージェントが Markdown テンプレートに沿って指示書を作成します。
実装に入る前に、存在しないパス、保護対象ファイルの直接編集を求める指示、受け入れ基準の漏れを検出します。

[インストール](#クイックスタート) · [指示書の作成](#一言の依頼から作業指示書を作る) · [検証デモ](#検証デモを再現する) · [GPT-6.3 Astra の Persistent Mode と Claude Code の目標設定](#長時間の作業に目標を設定する) · [CLI](#cli-リファレンス)

![Unity プロジェクトのドキュメントと保護対象のアセットを特定し、作業指示書を検証する様子。](docs/specforge-demo-en.gif)

*Unity プロジェクトを想定したデモです。現在のバージョンは[最新リリース](https://github.com/kdkrkwhr/specforge/releases/latest)でご確認ください。*

## クイックスタート

次のいずれかの方法でインストールします。スキャナーと検証ツールは Python 3.10 以降の標準ライブラリだけで動作します。

**Claude Code** · v2.1.275 以降のセッションで以下を入力すると、マーケットプレイスの登録とプラグインのインストールを同時に行えます。[インストール手順](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)

```text
/plugin install specforge --marketplace kdkrkwhr/specforge
```

**Codex CLI** · Codex のチャットで、スキルのディレクトリの URL をインストーラーに渡します。

```text
$skill-installer install https://github.com/kdkrkwhr/specforge/tree/main/skills/specforge
```

**Skills CLI** · Node.js と npx が必要です。プロジェクトのルートでターミナルを開き、次のコマンドを実行して使用するエージェントを選びます。

```bash
npx skills add kdkrkwhr/specforge
```

Cursor のルールを追加する場合や、スクリプトで直接インストールする場合は[同梱のインストーラー](#同梱のインストーラー)をご利用ください。
スキルの一覧が更新されない場合は、対象のリポジトリで新しいセッションを開いてください。

### エージェントに作業指示書を依頼する

| エージェント | チャットに入力する例 |
| --- | --- |
| Claude Code プラグイン | `/specforge:specforge 返金機能の作業指示書を作成し、提出前に厳格モードで検証してください。` |
| Codex CLI | `$specforge 残高計算の根拠と二重返金のテストを含む、返金機能の作業指示書を作成してください。` |
| Cursor プロジェクトルール | `@specforge 返金機能の作業指示書に、変更してよいファイルと結果を確認するコマンドを記載してください。` |

日本語で指示書を書くときは、`受け入れ基準（Done Criteria）` のように見出しに英語を併記すると、検証ツールが各節を認識できます。対象の見出しは `Objective`、`Scope`、`Assumptions`、`Target Files`、`Done Criteria` です。

### 一言の依頼から作業指示書を作る

サンプルの台帳では、取引を合計して残高を求めます。エージェントはそのコードを読み、元の送金記録を残したまま逆仕訳を追加する方法を提案します。
全額返金だけを対象にするかどうかは、実装前に確認する前提として明記します。[返金の作業指示書を読む（英語）](examples/sample_zero_doc_output.md)

![返金の依頼から、根拠、前提、対象ファイル、二重返金テストを含む refund.md を作成する様子。](docs/draft-en.gif)

### リポジトリの文書から要件を特定する

注文にキャンセル理由を追加するときは、既存の API との互換性と、発送後のキャンセル制限を守る必要があります。
エージェントは `AGENTS.md` と設計文書の該当箇所を示し、理由を省略した場合と発送済みの場合のテストを記載します。
[注文キャンセルの作業指示書を読む（英語）](examples/sample_wiki_output.md)

![互換性の規則とキャンセル期限を根拠に、理由を任意項目とし、HTTP 409 のテストを定義する様子。](docs/sources-en.gif)

## 長時間の作業に目標を設定する

[返金機能の目標ファイル](examples/sample_autonomous_goal.md)では、既存のテスト 3 件から始め、各段階で 1 件ずつ追加します。
段階ごとに確認する内容と、作業を打ち切る条件も記載します。

![テストの合格件数を 4 件、5 件、6 件と段階的に設定し、停止条件を GOAL.md に記載する様子。](docs/goal-en.gif)

### GPT-6.3 Astra Persistent Mode (`/goal`)

[長時間の作業用テンプレート](skills/specforge/templates/autonomous_goal.md)に、各段階の目標、完了判定、変更可能なファイル、停止条件を記入します。
対応する Codex クライアントで GPT-6.3 Astra を選択すると、`/goal` または `/persistent` で Persistent Mode を有効にできます。[OpenAI のガイド](https://learn.chatgpt.com/docs/long-running-work?surface=app)

まず `$specforge` に `GOAL.md` の作成と厳格モードでの検証を依頼します。内容を確認したら、対象プロジェクトで次のように指示します。

```text
/goal GOAL.md に従って各段階の検証を行い、結果を記録してください。目標達成、作業を妨げる問題の発生、2 回連続で進展なし、24 時間経過のいずれかに該当した時点で停止し、報告してください。
```

### Claude Code に自律的な作業を依頼する

`/specforge:specforge` で目標ファイルを用意し、`/goal` に完了条件を指定します。例の 24 時間は指示書で定めた作業時間の上限です。[Claude Code のコマンド](https://code.claude.com/docs/en/commands)

```text
/goal 台帳のテスト 6 件がすべて通り、返金の受け入れ基準を満たすまで GOAL.md に従って進めてください。指定されたファイルの範囲と制限時間を守り、最後のテスト出力を報告してください。
```

## 検証デモを再現する

![60 行目の services.py を検出し、service.py に直すと FAIL 88/100 から PASS 100/100 に変わる様子。](docs/verify-refund.gif)

リポジトリにサンプルプロジェクトが含まれています。空の作業ディレクトリで次のコマンドを実行してください。

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge
python skills/specforge/scripts/scan_context.py --target tests/fixtures/zero_doc_py
python -c "import shutil; shutil.copyfile('examples/sample_zero_doc_output.md', 'refund.md')"
python skills/specforge/scripts/verify_spec.py --spec refund.md --target tests/fixtures/zero_doc_py --strict
```

1. `refund.md` の **Target Files** 表で、`src/ledger/service.py` を 1 か所だけ `src/ledger/services.py` に変更します。
2. 最後のコマンドを再実行します。`FAIL`、`88/100` とともに、60 行目のパスが存在しないことが表示されます。
3. 余分な `s` を削除し、もう一度検証します。参照先 31 件のうち 27 件は実在し、4 件には `[NEW]` が付いているため、スコアは `100/100` に戻ります。

スコアは作業指示書の検証結果です。実装後は担当エージェントがテストを実行し、その結果を報告する必要があります。

## テンプレートの選び方

[Specforge スキル](skills/specforge/SKILL.md)は、技術構成、ディレクトリ構造、ドキュメント、変更の制約、検証コマンドを調べます。コードと文書に食い違いがあれば、作業前に判断できるよう指示書に残します。

| 利用できる根拠 | 作業指示書の作り方 |
| --- | --- |
| `ZERO_DOC` | [コードとテストに基づくテンプレート](skills/specforge/templates/zero_doc_spec.md)で動作を説明し、仮定とその確認方法を明記します。[Python の例](examples/sample_zero_doc_output.md) |
| `REPO_DOCS` | [文書に基づくテンプレート](skills/specforge/templates/wiki_grounded_spec.md)でファイルパスと見出しを引用します。[TypeScript による注文キャンセルの例](examples/sample_wiki_output.md) |
| `EXTERNAL_SSOT` | 要件ごとに Wiki の URL とリビジョンを記載し、現行コードと矛盾する箇所を示します。 |
| 複数の段階がある作業 | [目標テンプレート](skills/specforge/templates/autonomous_goal.md)に根拠、時間や試行回数の上限、各段階の検証方法を記載します。 |

## 複数のプロジェクトを扱う

リポジトリのルートをスキャンし、各検証コマンドの実行ディレクトリも書くように依頼してください。クローンした Specforge のルートから、同梱のサンプルをまとめてスキャンできます。

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures
```

| 実行ディレクトリ | 検証コマンドの例 | 確認する内容 |
| --- | --- | --- |
| `zero_doc_py` | `python -m unittest discover -s tests -v` | 台帳の残高と送金処理 |
| `repo_docs_node` | `npm test` | 注文処理のテスト。プロジェクトの開発用依存関係を事前にインストールします。 |

出力の **Run from** はスキャン対象を起点とする相対パスです。JSON では `verification.commands[].cwd` に対応します。
指示書のファイルパスも `zero_doc_py/src/ledger/service.py:1` のように同じ起点で記載します。提案されたコマンドは実行前に確認してください。

スキャナーは `--max-depth` と一覧の件数制限の範囲で、2 階層下までのプロジェクトを最大 32 個検出します。
Python、Node、Go、Rust、Java、.NET、Unity のプロジェクトファイルに対応しています。
さらに深い階層や他の技術構成では、対象ディレクトリを直接指定し、ビルド手順と CI 設定を参照してください。

### Unity の二段ジャンプ

[作業指示書](examples/sample_unity_output.md)では、着地するまでのジャンプを 2 回に制限します。
[実装とプレイモードのテスト](examples/unity)では、壁に触れたときと、着地後に再びジャンプするときの挙動も確認します。
指示書自体の検証はリポジトリのルートから Python だけで行えます。

```bash
python skills/specforge/scripts/verify_spec.py --spec examples/sample_unity_output.md --target tests/fixtures/unity_project --strict
```

物理挙動も確認するには、ライセンス認証済みの Unity エディターの実行ファイルをフルパスで `UNITY_EDITOR` に設定し、`python examples/unity/run_checks.py` を実行します。
一時プロジェクトで検証が行われ、成功すると `JumpChecks PASS 7/7` が表示されます。`--before` を付けると、元のコードで 3 回目もジャンプできる問題を再現できます。
スキャン用サンプルのバージョンは 2022.3.16f1 で、別途実行したプレイモードのテストには 6000.3.30f1 を使いました。

## 同梱のインストーラー

クローンした Specforge のルートでインストール先を選びます。例のパスは実在するディレクトリに置き換えてください。

| 対象または操作 | macOS / Linux | Windows PowerShell |
| --- | --- | --- |
| 現在のユーザー | `./install.sh` | `.\install.ps1` |
| プロジェクトと Cursor ルール | `./install.sh --project ../my-app` | `.\install.ps1 -Project ..\my-app` |
| 変更内容のプレビュー | 追加オプション `--dry-run` | 追加オプション `-DryRun` |
| 同じ対象からアンインストール | 追加オプション `--uninstall` | 追加オプション `-Uninstall` |
| バージョンの表示 | `./install.sh --version` | `.\install.ps1 -Version` |

インストーラーは指定先の `.claude/skills/specforge`、`.agents/skills/specforge`、旧バージョン用の `.codex/skills/specforge` に[スキルのディレクトリ](skills/specforge)をコピーします。
プロジェクト単位でインストールすると、`.cursor/rules/specforge.mdc` に `alwaysApply: false` を設定します。
スクリプトで Claude Code に直接インストールした場合は `/specforge` で呼び出します。

## CLI リファレンス

スキャン結果には直近のコミット ID と日付が含まれます。JSON の `subject` フィールドは空文字列です。

以下のコマンドはリポジトリのルートで実行します。どちらも `--format markdown`（既定）、`--format json`、`--version`、`--help` に対応しています。
Python 3.10 以降を `python3` で起動する環境では、コマンドの `python` を置き換えてください。

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| ツール | 引数と終了コード |
| --- | --- |
| [scan_context.py](skills/specforge/scripts/scan_context.py) | `--target` は必須です。`--max-depth` でツリーの深さを 0〜12 に指定できます（既定は 3）。警告を含む成功は 0、不正な対象は 1 です。 |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | `--spec` と `--target` は必須です。合格は 0、検証失敗は 1、使い方の誤りは 2 です。`--strict` では警告も失敗として扱います。 |

<details>
<summary>検証項目を表示</summary>

| 検証項目 | 検出する問題 |
| --- | --- |
| `path-existence` | 参照したパスが対象プロジェクトに存在せず、`[NEW]` も付いていない。 |
| `protected-files` | エンジンが管理するアセットやロックファイルを直接編集するよう指示している。 |
| `done-criteria` | 受け入れ基準がない、または内容が不十分で確認できない。 |
| `verification-commands` | `pytest`、`npm test`、`Unity -batchmode` などの認識可能なコマンドがない。 |
| `vagueness` | `TBD` や `as needed` など、判断を先送りする表現がある。 |
| `placeholders` | テンプレートに未入力の項目が残っている。 |
| `structure` | 目標、範囲、仮定、対象ファイルのいずれかの節がない。 |

</details>

## 開発

リポジトリのルートで `python -m unittest discover -s tests -v` を実行してください。
[CI](.github/workflows/test.yml) は Ubuntu、Windows、macOS で Python 3.10 と 3.12 を使い、Bash または PowerShell でのインストールと同梱の指示書の厳格モード検証も行います。

[MIT](LICENSE) © 2026 kdkrkwhr
