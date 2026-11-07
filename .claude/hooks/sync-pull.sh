#!/usr/bin/env bash
# SessionStart: pull the latest changes from collaborators before working.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0
git rev-parse --abbrev-ref --symbolic-full-name @{u} >/dev/null 2>&1 || exit 0

if git pull --rebase --autostash -q 2>/dev/null; then
  echo '{"systemMessage":"Auto-sync: pulled latest changes from collaborators."}'
else
  git rebase --abort >/dev/null 2>&1
  echo '{"systemMessage":"Auto-sync: could not pull (conflict or network issue). Run git pull manually."}'
fi
exit 0
