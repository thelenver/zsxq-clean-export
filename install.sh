#!/usr/bin/env bash
set -euo pipefail

REPO_URL="https://github.com/thelenver/zsxq-clean-export.git"
SKILL_NAME="zsxq-clean-export"
PLATFORM="${1:-codex}"

case "$PLATFORM" in
  codex)
    TARGET_DIR="$HOME/.codex/skills/$SKILL_NAME"
    INVOKE_HINT="\$zsxq-clean-export"
    ;;
  claude|claude-code)
    TARGET_DIR="$HOME/.claude/skills/$SKILL_NAME"
    INVOKE_HINT="/zsxq-clean-export"
    ;;
  hermes)
    TARGET_DIR="$HOME/.hermes/skills/$SKILL_NAME"
    INVOKE_HINT="/zsxq-clean-export"
    ;;
  *)
    echo "Unsupported platform: $PLATFORM" >&2
    echo "Usage: install.sh [codex|claude|claude-code|hermes]" >&2
    exit 1
    ;;
esac

if ! command -v git >/dev/null 2>&1; then
  echo "git is required but was not found." >&2
  exit 1
fi

mkdir -p "$(dirname "$TARGET_DIR")"

if [ -e "$TARGET_DIR" ]; then
  BACKUP_DIR="${TARGET_DIR}.backup.$(date +%Y%m%d%H%M%S)"
  echo "Existing skill found. Moving it to: $BACKUP_DIR"
  mv "$TARGET_DIR" "$BACKUP_DIR"
fi

git clone --depth 1 "$REPO_URL" "$TARGET_DIR"

echo
echo "Installed $SKILL_NAME to:"
echo "  $TARGET_DIR"
echo
echo "Next steps:"
echo "  1. Restart your agent app if it is already running."
echo "  2. Make sure zsxq-cli is installed and logged in:"
echo "     zsxq-cli auth login"
echo "     zsxq-cli auth status --json"
echo "  3. Invoke the skill with: $INVOKE_HINT"
