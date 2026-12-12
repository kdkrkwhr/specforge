<#
.SYNOPSIS
    specforge installer for Claude Code, Codex CLI, and Cursor (Windows / PowerShell).

.DESCRIPTION
    Installs SKILL.md, scripts/, and templates/ into the user's agent skill directories.
    With -Project, installs into a repository and writes a Cursor rule.

.PARAMETER Project
    Install skills under .claude, .agents and .codex, plus .cursor\rules\specforge.mdc.

.PARAMETER Uninstall
    Remove an existing install (global by default, or the given -Project).

.PARAMETER DryRun
    Show what would be written without writing it.

.EXAMPLE
    .\install.ps1

.EXAMPLE
    .\install.ps1 -Project C:\dev\my-app

.EXAMPLE
    .\install.ps1 -Project C:\dev\my-app -Uninstall
#>

[CmdletBinding()]
param(
    [string]$Project,
    [switch]$Uninstall,
    [switch]$DryRun,
    [switch]$Help,
    [switch]$Version
)

$ErrorActionPreference = "Stop"
$SkillName = "specforge"
$Source = Join-Path $PSScriptRoot "skills\specforge"
$ReleaseVersion = (Get-Content -LiteralPath (Join-Path $Source "scripts\VERSION") -Raw).Trim()
if ($Version) {
    Write-Output "$SkillName $ReleaseVersion"
    exit 0
}

function Write-Title([string]$Text) { Write-Host ""; Write-Host $Text -ForegroundColor Blue }
function Write-Step([string]$Text) { Write-Host "  -> $Text" -ForegroundColor Cyan }
function Write-Ok([string]$Text) { Write-Host "  [ok] $Text" -ForegroundColor Green }
function Write-Warn([string]$Text) { Write-Host "  [!] $Text" -ForegroundColor Yellow }
function Write-Err([string]$Text) { Write-Host "  [x] $Text" -ForegroundColor Red }

function Show-Usage {
    @"
specforge v$ReleaseVersion - context scanner & spec verifier for AI coding agents

USAGE
  .\install.ps1                             Install globally (%USERPROFILE%\.claude\skills, .agents\skills, .codex\skills)
  .\install.ps1 -Project <path>             Install into a repository (+ Cursor rule)
  .\install.ps1 -Uninstall                  Remove the global install
  .\install.ps1 -Project <path> -Uninstall  Remove the repository install

OPTIONS
  -Project <path>   Repository to install into (.claude\skills, .agents\skills, .codex\skills, .cursor\rules)
  -Uninstall        Remove an existing install instead of installing
  -DryRun           Show what would happen without writing anything
  -Version          Show the version
  -Help             Show this help

WHAT GETS INSTALLED
  SKILL.md, scripts\ (scan_context.py, verify_spec.py), templates\ (3 spec templates)

TRY IT
  cd C:\dev\your-project
  python "$env:USERPROFILE\.claude\skills\specforge\scripts\scan_context.py" --target . --format markdown
  python "$env:USERPROFILE\.claude\skills\specforge\scripts\verify_spec.py" --spec spec.md --target . --strict

  Claude Code:  "Use the specforge skill to write a task spec for adding refunds"
  Codex CLI:    `$specforge Draft a spec for <task>, then verify it
  Cursor:       @specforge write a spec for <task> (rule installed with alwaysApply: false)
"@ | Write-Host
}

if ($Help) {
    Show-Usage
    exit 0
}

# --------------------------------------------------------------------------- validation
if (-not (Test-Path -LiteralPath (Join-Path $Source "SKILL.md")) -or
    -not (Test-Path -LiteralPath (Join-Path $Source "scripts")) -or
    -not (Test-Path -LiteralPath (Join-Path $Source "templates"))) {
    Write-Err "missing SKILL.md, scripts, or templates under $Source"
    exit 1
}

$CursorRule = $null
$BaseDir = $HOME
if ($Project) {
    if (-not (Test-Path -LiteralPath $Project -PathType Container)) {
        Write-Err "project directory does not exist: $Project"
        exit 1
    }
    $Project = (Resolve-Path -LiteralPath $Project).Path
    $BaseDir = $Project
    $CursorRule = Join-Path $Project ".cursor\rules\$SkillName.mdc"
}
$AgentDirs = @(
    (Join-Path $BaseDir ".claude\skills\$SkillName"),
    (Join-Path $BaseDir ".agents\skills\$SkillName"),
    (Join-Path $BaseDir ".codex\skills\$SkillName")
)

function Invoke-Planned([scriptblock]$Action, [string]$Description) {
    if ($DryRun) {
        Write-Host "  [dry-run] $Description" -ForegroundColor DarkGray
    } else {
        & $Action
    }
}

# --------------------------------------------------------------------------- uninstall
if ($Uninstall) {
    Write-Title "Uninstalling $SkillName $ReleaseVersion"
    foreach ($dir in $AgentDirs) {
        if (Test-Path -LiteralPath $dir) {
            Invoke-Planned { Remove-Item -LiteralPath $dir -Recurse -Force } "remove $dir"
            Write-Ok "removed $dir"
        } else {
            Write-Warn "not installed: $dir"
        }
    }
    if ($CursorRule -and (Test-Path -LiteralPath $CursorRule)) {
        Invoke-Planned { Remove-Item -LiteralPath $CursorRule -Force } "remove $CursorRule"
        Write-Ok "removed $CursorRule"
    }
    if (-not $DryRun) {
        foreach ($dir in $AgentDirs) {
            $parent = Split-Path -Parent $dir
            if ((Test-Path -LiteralPath $parent) -and -not (Get-ChildItem -LiteralPath $parent -Force)) {
                Remove-Item -LiteralPath $parent -Force -ErrorAction SilentlyContinue
            }
        }
    }
    Write-Host ""
    Write-Host "Done. Restart your agent session if it cached the skill list." -ForegroundColor Green
    exit 0
}

# --------------------------------------------------------------------------- install
Write-Title "Installing $SkillName $ReleaseVersion"
Write-Step "source: $Source"
if ($Project) { Write-Step "scope:  project -> $Project" } else { Write-Step "scope:  user (global)" }
Write-Host ""

foreach ($dir in $AgentDirs) {
    if (Test-Path -LiteralPath $dir) {
        Write-Step "updating existing install at $dir"
        Invoke-Planned { Remove-Item -LiteralPath $dir -Recurse -Force } "remove $dir"
    }
    Invoke-Planned { New-Item -ItemType Directory -Path $dir -Force | Out-Null } "create $dir"
    Invoke-Planned { Copy-Item -LiteralPath (Join-Path $Source "SKILL.md") -Destination (Join-Path $dir "SKILL.md") -Force } "copy SKILL.md"
    Invoke-Planned { Copy-Item -LiteralPath (Join-Path $Source "scripts") -Destination (Join-Path $dir "scripts") -Recurse -Force } "copy scripts"
    Invoke-Planned { Copy-Item -LiteralPath (Join-Path $Source "templates") -Destination (Join-Path $dir "templates") -Recurse -Force } "copy templates"
    if (-not $DryRun) {
        foreach ($cache in @((Join-Path $dir "scripts\__pycache__"), (Join-Path $dir "templates\__pycache__"))) {
            if (Test-Path -LiteralPath $cache) { Remove-Item -LiteralPath $cache -Recurse -Force -ErrorAction SilentlyContinue }
        }
    }
    Write-Ok "installed $dir"
}

if ($CursorRule) {
    Write-Step "writing Cursor rule: $CursorRule"
    $mdc = @'
---
description: specforge - compile repository context, local docs, or a team wiki into an executable, verified task specification for an AI coding agent
globs:
alwaysApply: false
---

# specforge

Use this rule when the user asks for a work order, task spec, implementation brief, or a safe
hand-off to an autonomous agent (Claude Code, Codex CLI, or you).

Run the bundled tools from this repository's skill directory:

```bash
python .claude/skills/specforge/scripts/scan_context.py --target . --format markdown
python .claude/skills/specforge/scripts/verify_spec.py --spec <spec>.md --target . --strict
```

Workflow:

1. **Scan** the target with `scan_context.py`; read stack, topology, docs state, guardrails,
   verification commands, and git metadata.
2. **Branch** on `docs.recommended_branch`: `EXTERNAL_SSOT` / `REPO_DOCS` -> grounded template,
   `ZERO_DOC` -> assumptions-first template.
3. **Write** the spec from `templates/` - cite evidence, mark new files `[NEW]`, put every file in
   a Target Files table, and give measurable Done Criteria.
4. **Verify** with `verify_spec.py --strict`; fix the spec until it passes, then present it.

Hard rules: never instruct direct edits to `.unity`/`.prefab`/`.mat`/`.asset`/`.meta` or
lockfiles; never invent a path; do not deliver a spec the verifier fails.
'@
    if ($DryRun) {
        Write-Host "  [dry-run] write $CursorRule" -ForegroundColor DarkGray
    } else {
        New-Item -ItemType Directory -Path (Split-Path -Parent $CursorRule) -Force | Out-Null
        $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
        [System.IO.File]::WriteAllText($CursorRule, $mdc, $utf8NoBom)
        Write-Ok "created $CursorRule"
    }
}

# --------------------------------------------------------------------------- smoke test
if (-not $DryRun) {
    $installed = $AgentDirs[0]
    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) { $python = Get-Command python3 -ErrorAction SilentlyContinue }
    if ($python) {
        $scanner = Join-Path $installed "scripts\scan_context.py"
        $fixture = Join-Path $PSScriptRoot "tests\fixtures\zero_doc_py"
        & $python.Source $scanner --target $fixture --format json | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Ok "smoke test: scanner runs from the installed path"
        } else {
            Write-Warn "smoke test failed - run the scanner manually to see why"
        }
    } else {
        Write-Warn "python not found on PATH; skipped the smoke test"
    }
}

# --------------------------------------------------------------------------- outro
Write-Host ""
Write-Host "Installed." -ForegroundColor Green
Write-Host ""
Write-Host "Next:" -ForegroundColor White
if ($Project) {
    Write-Host "  cd $Project"
    Write-Host "  python .claude\skills\$SkillName\scripts\scan_context.py --target . --format markdown"
} else {
    Write-Host "  cd C:\dev\your-project"
    Write-Host "  python `"$HOME\.claude\skills\$SkillName\scripts\scan_context.py`" --target . --format markdown"
}
Write-Host ""
Write-Host "  Claude Code: 'Use the specforge skill to write a task spec for <task>'" -ForegroundColor DarkGray
Write-Host "  Codex CLI:   `$specforge Draft a spec for <task>, then verify it" -ForegroundColor DarkGray
if ($Project) {
    Write-Host "  Cursor:      the rule is at .cursor\rules\$SkillName.mdc (alwaysApply: false)" -ForegroundColor DarkGray
}
Write-Host ""
