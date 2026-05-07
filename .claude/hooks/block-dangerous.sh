#!/bin/bash
# Claude Code Hook — runs before every Bash tool invocation
# Blocks dangerous operations

INPUT=$(cat)

# Check for force push to main
if echo "$INPUT" | grep -qE 'git push.*(--force|-f).*main'; then
  echo "⛔ HARNESS BLOCK: Force push to main is not allowed."
  exit 2
fi

# Check for committing .env files
if echo "$INPUT" | grep -qE 'git add.*\.env\b'; then
  echo "⛔ HARNESS BLOCK: Never commit .env files (credentials)."
  exit 2
fi

# Warn on git add -A (allowed but notify)
if echo "$INPUT" | grep -qE 'git add\s+-A'; then
  echo "⚠️  HARNESS WARNING: Using 'git add -A' — verify nothing sensitive is staged."
fi

# Allow everything else
exit 0
