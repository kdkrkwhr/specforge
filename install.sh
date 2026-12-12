#!/usr/bin/env bash
# specforge installer — Claude Code, Codex CLI, and Cursor.
#
#   ./install.sh                 install globally for the current user
#   ./install.sh --project DIR   install into a repository (plus a Cursor rule)
#   ./install.sh --uninstall     remove the global install
#   ./install.sh --project DIR --uninstall
#
# Zero dependencies beyond bash and coreutils.

set -euo pipefail

SKILL_NAME="specforge"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$SCRIPT_DIR/skills/specforge"
VERSION="$(tr -d '\r\n' < "$SKILL_DIR/scripts/VERSION")"

# --------------------------------------------------------------------------- colors
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-}" != "dumb" ]; then
  BOLD=$'\033[1m'; DIM=$'\033[2m'; RESET=$'\033[0m'
  RED=$'\033[31m'; GREEN=$'\033[32m'; YELLOW=$'\033[33m'; BLUE=$'\033[34m'; CYAN=$'\033[36m'
else
  BOLD=""; DIM=""; RESET=""; RED=""; GREEN=""; YELLOW=""; BLUE=""; CYAN=""
fi

step()  { printf "  ${CYAN}➜${RESET} %s\n" "$*"; }
ok()    { printf "  ${GREEN}✔${RESET} %s\n" "$*"; }
warn()  { printf "  ${YELLOW}⚠${RESET} %s\n" "$*"; }
fail()  { printf "  ${RED}✖${RESET} %s\n" "$*" >&2; }
title() { printf "\n${BOLD}${BLUE}%s${RESET}\n" "$*"; }

usage() {
  cat <<EOF
${BOLD}specforge${RESET} v${VERSION} — context scanner & spec verifier for AI coding agents

${BOLD}USAGE${RESET}
  ./install.sh                          Install globally (~/.claude/skills, ~/.agents/skills, ~/.codex/skills)
  ./install.sh --project <path>         Install into a repository (+ Cursor rule)
  ./install.sh --uninstall              Remove the global install
  ./install.sh --project <path> --uninstall
                                        Remove the repository install

${BOLD}OPTIONS${RESET}
  -p, --project <path>   Repository to install into (.claude/skills, .agents/skills, .codex/skills, .cursor/rules)
  -u, --uninstall        Remove an existing install instead of installing
  -n, --dry-run          Show what would happen without writing anything
  -h, --help             Show this help
  -v, --version          Show the version

${BOLD}WHAT GETS INSTALLED${RESET}
  SKILL.md, scripts/ (scan_context.py, verify_spec.py), templates/ (3 spec templates)

${BOLD}TRY IT${RESET}
  cd ~/your-project
  python ~/.claude/skills/${SKILL_NAME}/scripts/scan_context.py --target . --format markdown
  python ~/.claude/skills/${SKILL_NAME}/scripts/verify_spec.py --spec spec.md --target . --strict

  Claude Code:  "Use the specforge skill to write a task spec for adding refunds"
  Codex CLI:    \$specforge Draft a spec for <task>, then verify it
  Cursor:       @specforge write a spec for <task> (rule is installed, alwaysApply: false)
EOF
}

# --------------------------------------------------------------------------- args
PROJECT=""
UNINSTALL=0
DRY_RUN=0

while [ $# -gt 0 ]; do
  case "$1" in
    -p|--project)
      if [ $# -lt 2 ] || [ -z "${2:-}" ]; then
        fail "--project needs a directory"
        exit 2
      fi
      PROJECT="$2"
      shift 2
      ;;
    --project=*)
      PROJECT="${1#*=}"
      shift
      ;;
    -u|--uninstall) UNINSTALL=1; shift ;;
    -n|--dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    -v|--version) echo "${SKILL_NAME} ${VERSION}"; exit 0 ;;
    *)
      fail "unknown option: $1"
      echo "run './install.sh --help' for usage" >&2
      exit 2
      ;;
  esac
done

# --------------------------------------------------------------------------- validation
if [ ! -f "$SKILL_DIR/SKILL.md" ] || [ ! -d "$SKILL_DIR/scripts" ] || [ ! -d "$SKILL_DIR/templates" ]; then
  fail "missing SKILL.md, scripts, or templates under $SKILL_DIR"
  exit 1
fi

if [ -n "$PROJECT" ]; then
  if [ ! -d "$PROJECT" ]; then
    fail "project directory does not exist: $PROJECT"
    exit 1
  fi
  PROJECT="$(cd "$PROJECT" && pwd)"
  CURSOR_RULE="$PROJECT/.cursor/rules/$SKILL_NAME.mdc"
else
  CURSOR_RULE=""
fi
BASE_DIR="${PROJECT:-$HOME}"
AGENT_DIRS=(
  "$BASE_DIR/.claude/skills/$SKILL_NAME"
  "$BASE_DIR/.agents/skills/$SKILL_NAME"
  "$BASE_DIR/.codex/skills/$SKILL_NAME"
)

run() {
  if [ "$DRY_RUN" -eq 1 ]; then
    printf "  ${DIM}[dry-run]${RESET} %s\n" "$*"
  else
    "$@"
  fi
}

remove_dir() {
  if [ -d "$1" ]; then
    run rm -rf "$1"
    ok "removed ${1/#$HOME/\~}"
  else
    warn "not installed: ${1/#$HOME/\~}"
  fi
}

# --------------------------------------------------------------------------- uninstall
if [ "$UNINSTALL" -eq 1 ]; then
  title "Uninstalling ${SKILL_NAME} ${VERSION}"
  for dir in "${AGENT_DIRS[@]}"; do
    remove_dir "$dir"
  done
  if [ -n "$CURSOR_RULE" ]; then
    if [ -f "$CURSOR_RULE" ]; then
      run rm -f "$CURSOR_RULE"
      ok "removed ${CURSOR_RULE/#$HOME/\~}"
    else
      warn "not installed: ${CURSOR_RULE/#$HOME/\~}"
    fi
  fi
  # Tidy empty parent directories, but never touch a directory that still holds other skills.
  if [ "$DRY_RUN" -eq 0 ]; then
    for dir in "${AGENT_DIRS[@]}"; do
      parent="$(dirname "$dir")"
      [ -d "$parent" ] && rmdir "$parent" 2>/dev/null || true
      if [ -z "$PROJECT" ]; then
        grandparent="$(dirname "$parent")"
        [ -d "$grandparent" ] && rmdir "$grandparent" 2>/dev/null || true
      fi
    done
    if [ -n "$CURSOR_RULE" ]; then
      rmdir "$(dirname "$CURSOR_RULE")" 2>/dev/null || true
    fi
  fi
  printf "\n${GREEN}${BOLD}Done.${RESET} ${DIM}Restart your agent session if it cached the skill list.${RESET}\n\n"
  exit 0
fi

# --------------------------------------------------------------------------- install
title "Installing ${SKILL_NAME} ${VERSION}"
step "source: ${SKILL_DIR}"
if [ -n "$PROJECT" ]; then
  step "scope:  project → ${PROJECT}"
else
  step "scope:  user (global)"
fi
echo

for dir in "${AGENT_DIRS[@]}"; do
  display="${dir/#$HOME/\~}"
  if [ -d "$dir" ]; then
    step "updating existing install at ${display}"
    run rm -rf "$dir"
  fi
  run mkdir -p "$dir"
  run cp "$SKILL_DIR/SKILL.md" "$dir/SKILL.md"
  run cp -R "$SKILL_DIR/scripts" "$dir/scripts"
  run cp -R "$SKILL_DIR/templates" "$dir/templates"
  run rm -rf "$dir/scripts/__pycache__" "$dir/templates/__pycache__"
  run chmod +x "$dir/scripts/scan_context.py" "$dir/scripts/verify_spec.py" 2>/dev/null || true
  ok "installed ${display}"
done

if [ -n "$CURSOR_RULE" ]; then
  step "writing Cursor rule: ${CURSOR_RULE/#$HOME/\~}"
  run mkdir -p "$(dirname "$CURSOR_RULE")"
  if [ "$DRY_RUN" -eq 0 ]; then
    {
      cat <<'MDC'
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
2. **Branch** on `docs.recommended_branch`: `EXTERNAL_SSOT` / `REPO_DOCS` → grounded template,
   `ZERO_DOC` → assumptions-first template.
3. **Write** the spec from `templates/` — cite evidence, mark new files `[NEW]`, put every file
   in a Target Files table, and give measurable Done Criteria.
4. **Verify** with `verify_spec.py --strict`; fix the spec until it passes, then present it.

Hard rules: never instruct direct edits to `.unity`/`.prefab`/`.mat`/`.asset`/`.meta` or
lockfiles; never invent a path; do not deliver a spec the verifier fails.
MDC
    } > "$CURSOR_RULE"
    ok "created ${CURSOR_RULE/#$HOME/\~}"
  else
    printf "  ${DIM}[dry-run]${RESET} write %s\n" "$CURSOR_RULE"
  fi
fi

# --------------------------------------------------------------------------- smoke test
if [ "$DRY_RUN" -eq 0 ]; then
  installed_skill="${AGENT_DIRS[0]}"
  if command -v python3 >/dev/null 2>&1; then
    PY=python3
  elif command -v python >/dev/null 2>&1; then
    PY=python
  else
    PY=""
  fi
  if [ -n "$PY" ]; then
    if "$PY" "$installed_skill/scripts/scan_context.py" --target "$SCRIPT_DIR/tests/fixtures/zero_doc_py" --format json >/dev/null 2>&1; then
      ok "smoke test: scanner runs from the installed path"
    else
      warn "smoke test failed — run the scanner manually to see why"
    fi
  else
    warn "python not found on PATH; skipped the smoke test"
  fi
fi

# --------------------------------------------------------------------------- outro
echo
printf "${GREEN}${BOLD}Installed.${RESET}\n"
echo
printf "${BOLD}Next:${RESET}\n"
if [ -n "$PROJECT" ]; then
  printf "  cd %s\n" "$PROJECT"
  printf "  python .claude/skills/%s/scripts/scan_context.py --target . --format markdown\n" "$SKILL_NAME"
else
  printf "  cd ~/your-project\n"
  printf "  python ~/.claude/skills/%s/scripts/scan_context.py --target . --format markdown\n" "$SKILL_NAME"
fi
echo
printf "  ${DIM}Claude Code: 'Use the specforge skill to write a task spec for <task>'${RESET}\n"
printf "  ${DIM}Codex CLI:   \$specforge Draft a spec for <task>, then verify it${RESET}\n"
if [ -n "$PROJECT" ]; then
  printf "  ${DIM}Cursor:      the rule is at .cursor/rules/%s.mdc (alwaysApply: false)${RESET}\n" "$SKILL_NAME"
fi
echo
