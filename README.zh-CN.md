# <img src=".claude-plugin/icon.png" width="36" height="36" alt=""> Specforge

[![Tests](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml/badge.svg)](https://github.com/kdkrkwhr/specforge/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/kdkrkwhr/specforge)](https://github.com/kdkrkwhr/specforge/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![通过 Skills.sh 安装](https://img.shields.io/badge/Skills.sh-Install-24292f)](https://www.skills.sh/kdkrkwhr/specforge/specforge)

[English](README.md) · [한국어](README.ko.md) · **简体中文** · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

**只需说一句“加个退款功能”，就能得到一份可对照代码仓库核验的任务说明书。**
Specforge 扫描代码和文档，引导编程助手按 Markdown 模板起草任务说明书。
在动手实现之前，验证器会找出不存在的路径、要求直接修改受保护文件的指令，以及验收标准中的缺漏。

[安装](#快速安装) · [编写任务说明书](#从一句需求到任务说明书) · [验证演示](#复现验证演示) · [GPT-6.3 Astra 持续模式与 Claude Code 目标](#设置长期任务目标) · [命令行](#命令行参考)

![编程助手扫描 Unity 项目，识别仓库文档和受保护的资源，然后验证任务说明书。](docs/specforge-demo-en.gif)

*图中以 Unity 项目为例。当前版本见[最新发布](https://github.com/kdkrkwhr/specforge/releases/latest)。*

## 快速安装

任选一种方式安装。扫描器和验证器仅依赖 Python 3.10 及以上版本的标准库。

**Claude Code** · 在 v2.1.275 或更高版本的会话中输入以下命令，即可添加插件市场并安装插件。[安装指南](https://code.claude.com/docs/en/plugins/install#add-a-marketplace-and-install-in-one-command)

```text
/plugin install specforge --marketplace kdkrkwhr/specforge
```

**Codex CLI** · 在 Codex 对话中输入以下内容，将技能目录的网址交给安装器。

```text
$skill-installer install https://github.com/kdkrkwhr/specforge/tree/main/skills/specforge
```

**Skills CLI** · 需要 Node.js 和 npx。在项目根目录的终端中运行以下命令，按提示选择要使用的编程助手。

```bash
npx skills add kdkrkwhr/specforge
```

如需安装 Cursor 规则或直接使用安装脚本，请参阅[仓库自带的安装脚本](#仓库自带的安装脚本)。
若技能列表尚未刷新，请在目标项目中重新打开会话。

### 让编程助手起草任务说明书

| 工具 | 可直接发送的请求 |
| --- | --- |
| Claude Code 插件 | `/specforge:specforge 请编写退款功能的任务说明书，交付前用严格模式验证。` |
| Codex CLI | `$specforge 请编写退款功能的任务说明书，引用余额计算的代码，并说明如何测试重复退款。` |
| Cursor 项目规则 | `@specforge 请编写退款功能的任务说明书，列出允许修改的文件和用来验证结果的命令。` |

用中文写任务说明书时，请在章节标题中保留 `Objective`、`Scope`、`Assumptions`、`Target Files` 和 `Done Criteria`，例如 `验收标准（Done Criteria）`，方便验证器识别。

### 从一句需求到任务说明书

示例账本通过累计交易记录计算余额。助手读过代码后，建议新增冲销记录，保留原始转账记录。
是否只支持全额退款，则列为实施前需要确认的假设。[阅读退款任务说明书（英文）](examples/sample_zero_doc_output.md)

![从退款请求生成 refund.md，列明依据、假设、目标文件和重复退款测试。](docs/draft-en.gif)

### 从仓库文档追溯需求

给订单增加取消原因时，需要兼顾 API 兼容性和发货后的取消限制。助手引用 `AGENTS.md` 和架构文档中的对应条款，
并分别为省略取消原因和订单已发货的情况设计测试。[阅读订单取消任务说明书（英文）](examples/sample_wiki_output.md)

![助手根据兼容性规则和取消时限，将原因设为可选字段，并设计 HTTP 409 测试。](docs/sources-en.gif)

## 设置长期任务目标

[退款目标文件](examples/sample_autonomous_goal.md)从现有的三个测试开始，每个里程碑增加一个用例。
文件中列出了每一步要验证的结果和停止执行的条件。

![助手编写 GOAL.md，设定依次通过 4、5、6 个测试的阶段目标，并列出停止条件。](docs/goal-en.gif)

### GPT-6.3 Astra Persistent Mode (`/goal`)

用[长期任务模板](skills/specforge/templates/autonomous_goal.md)写明里程碑、验收检查、可修改的文件和停止条件。
在支持此功能的 Codex 客户端中，选择 GPT-6.3 Astra 后可用 `/goal` 或 `/persistent` 启用持续模式。[OpenAI 指南](https://learn.chatgpt.com/docs/long-running-work?surface=app)

先让 `$specforge` 起草 `GOAL.md` 并进行严格验证。检查文件内容后，在目标项目中输入以下指令。

```text
/goal 按 GOAL.md 逐步执行各里程碑的检查并记录结果。达到目标、遇到阻碍、连续两次没有进展或已运行 24 小时，只要满足其中一项就停止并报告。
```

### 使用 Claude Code 自主执行任务

先用 `/specforge:specforge` 准备目标文件，再通过 `/goal` 指定完成条件。示例中的 24 小时是任务说明书设定的时间上限。[Claude Code 命令](https://code.claude.com/docs/en/commands)

```text
/goal 按 GOAL.md 执行，直到六个账本测试全部通过且满足退款验收标准。遵守文件范围和时间限制，报告最后一次测试的输出。
```

## 复现验证演示

![验证器在第 60 行发现 services.py。改为 service.py 后，结果从 FAIL 88/100 变为 PASS 100/100。](docs/verify-refund.gif)

仓库中已包含示例项目。在空目录中执行以下命令即可复现演示。

```bash
git clone https://github.com/kdkrkwhr/specforge.git
cd specforge
python skills/specforge/scripts/scan_context.py --target tests/fixtures/zero_doc_py
python -c "import shutil; shutil.copyfile('examples/sample_zero_doc_output.md', 'refund.md')"
python skills/specforge/scripts/verify_spec.py --spec refund.md --target tests/fixtures/zero_doc_py --strict
```

1. 在 `refund.md` 的 **Target Files** 表格中，只将一处 `src/ledger/service.py` 改成 `src/ledger/services.py`。
2. 再次运行最后一条命令。结果应为 `FAIL`、`88/100`，并指出第 60 行的路径不存在。
3. 删除多余的 `s` 后再次验证。31 处路径引用中有 27 处与实际文件匹配，另 4 处标有 `[NEW]`，得分恢复为 `100/100`。

分数反映任务说明书的验证结果。完成功能后，负责实现的助手还需运行测试并报告结果。

## 选择模板

[Specforge 技能](skills/specforge/SKILL.md)先识别技术栈、目录结构、文档、修改限制和验证命令。如果代码与文档有出入，助手会记录分歧，供实施前核对。

| 依据 | 编写方法 |
| --- | --- |
| `ZERO_DOC` | 用[代码和测试模板](skills/specforge/templates/zero_doc_spec.md)说明现有行为，列出假设和验证方法。[Python 示例](examples/sample_zero_doc_output.md) |
| `REPO_DOCS` | 在[文档模板](skills/specforge/templates/wiki_grounded_spec.md)中引用文件路径和章节标题。[TypeScript 订单取消示例](examples/sample_wiki_output.md) |
| `EXTERNAL_SSOT` | 为每条需求注明 Wiki 网址和修订版本，并指出与当前代码冲突的内容。 |
| 多个里程碑 | 在[目标模板](skills/specforge/templates/autonomous_goal.md)中保留依据，写明时间或迭代上限，以及各阶段的验收方法。 |

## 在同一仓库中处理多个项目

让助手扫描仓库根目录，并标明每条验证命令的工作目录。可在克隆的 Specforge 仓库根目录下扫描所有示例项目。

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures
```

| 工作目录 | 验证命令示例 | 验证内容 |
| --- | --- | --- |
| `zero_doc_py` | `python -m unittest discover -s tests -v` | 账本余额和转账行为 |
| `repo_docs_node` | `npm test` | 订单测试，需先安装该项目的开发依赖 |

输出中的 **Run from** 是相对于扫描目标的工作目录，JSON 中对应 `verification.commands[].cwd`。
任务说明书中的路径也应以同一扫描目标为基准，例如 `zero_doc_py/src/ledger/service.py:1`。请先检查扫描器建议的命令再运行。

在 `--max-depth` 和目录列表上限允许的范围内，扫描器会在前两层子目录中查找最多 32 个项目文件夹。
它能识别 Python、Node、Go、Rust、Java、.NET 和 Unity 的项目文件。对于更深层的目录或其他技术栈，请直接扫描相应文件夹，并参考构建说明和 CI 配置。

### Unity 二段跳

[任务说明书](examples/sample_unity_output.md)要求玩家落地前最多跳两次。[实现代码和运行模式测试](examples/unity)还会检查触墙和落地后再次起跳的情况。
在仓库根目录中，只用 Python 就能验证任务说明书。

```bash
python skills/specforge/scripts/verify_spec.py --spec examples/sample_unity_output.md --target tests/fixtures/unity_project --strict
```

如需运行物理测试，请将 `UNITY_EDITOR` 设为已激活许可证的 Unity 编辑器可执行文件的完整路径，再运行 `python examples/unity/run_checks.py`。
程序会创建临时项目，预期输出为 `JumpChecks PASS 7/7`。加上 `--before` 可复现原始代码允许第三次跳跃的问题。
扫描示例记录的版本为 2022.3.16f1，独立的运行模式测试使用了 6000.3.30f1。

## 仓库自带的安装脚本

在克隆的 Specforge 仓库根目录中选择安装范围。请将示例路径替换为实际存在的目录。

| 安装范围或操作 | macOS / Linux | Windows PowerShell |
| --- | --- | --- |
| 当前用户 | `./install.sh` | `.\install.ps1` |
| 项目和 Cursor 规则 | `./install.sh --project ../my-app` | `.\install.ps1 -Project ..\my-app` |
| 预览更改 | 添加 `--dry-run` | 添加 `-DryRun` |
| 从同一范围卸载 | 添加 `--uninstall` | 添加 `-Uninstall` |
| 查看版本 | `./install.sh --version` | `.\install.ps1 -Version` |

脚本将[技能目录](skills/specforge)复制到所选根目录下的 `.claude/skills/specforge`、`.agents/skills/specforge` 和兼容旧版的 `.codex/skills/specforge`。
项目级安装还会写入 `.cursor/rules/specforge.mdc`，其中 `alwaysApply: false`。直接用脚本安装到 Claude Code 后，可通过 `/specforge` 调用。

## 命令行参考

扫描结果包含最近提交的 ID 和日期。JSON 的 `subject` 字段为空字符串。

请在仓库根目录中运行以下命令。两个工具均支持 `--format markdown`（默认）、`--format json`、`--version` 和 `--help`。
如果系统使用 `python3` 启动 Python 3.10 或更高版本，请相应替换命令中的 `python`。

```bash
python skills/specforge/scripts/scan_context.py --target tests/fixtures/unity_project --max-depth 3 --format json
python skills/specforge/scripts/verify_spec.py --spec examples/sample_autonomous_goal.md --target tests/fixtures/zero_doc_py --strict
```

| 工具 | 参数和退出码 |
| --- | --- |
| [scan_context.py](skills/specforge/scripts/scan_context.py) | 必须提供 `--target`。`--max-depth` 设置目录树深度，范围为 0 到 12，默认为 3。成功时返回 0（可含警告），目标无效时返回 1。 |
| [verify_spec.py](skills/specforge/scripts/verify_spec.py) | 必须提供 `--spec` 和 `--target`。通过时返回 0，验证失败时返回 1，用法错误时返回 2。启用 `--strict` 后，警告也会导致失败。 |

<details>
<summary>查看验证项目</summary>

| 检查项 | 发现的问题 |
| --- | --- |
| `path-existence` | 目标项目中不存在引用的路径，且未标记 `[NEW]`。 |
| `protected-files` | 指令要求直接修改引擎资源或锁文件。 |
| `done-criteria` | 缺少验收标准，或标准过于简略，难以核验。 |
| `verification-commands` | 未提供可识别的命令，例如 `pytest`、`npm test` 或 `Unity -batchmode`。 |
| `vagueness` | 用“待定”“视情况而定”等含糊措辞回避决策，例如 `TBD` 或 `as needed`。 |
| `placeholders` | 模板中仍有未填写的占位符。 |
| `structure` | 缺少目标、范围、假设或目标文件章节。 |

</details>

## 参与开发

在仓库根目录中运行 `python -m unittest discover -s tests -v`。
[CI](.github/workflows/test.yml) 在 Ubuntu、Windows 和 macOS 上使用 Python 3.10 和 3.12 测试，检查 Bash 或 PowerShell 安装流程，并以严格模式验证随附的示例。

[MIT](LICENSE) © 2026 kdkrkwhr
