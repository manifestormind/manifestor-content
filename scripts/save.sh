#!/bin/bash
# Safe save for every robot (12/30/2026: two robots writing at once made the second one lose its result).
# bash scripts/save.sh "message" path [path...]   Our fresh lines win a clash; append-only lists keep both sides (.gitattributes merge=union).
m="$1"; shift
git config user.name manifestor-bot; git config user.email bot@users.noreply.github.com
git add -A -- "$@"; git diff --cached --quiet && { echo "nothing new"; exit 0; }
git commit -qm "$m"
for i in 1 2 3 4 5 6; do
  git fetch -q origin main && git rebase -q --autostash -X theirs FETCH_HEAD && git push -q origin HEAD:main && { echo "saved on try $i"; exit 0; }
  git rebase --abort 2>/dev/null; sleep $((i*4 + RANDOM % 5))
done
echo "NOT SAVED"; exit 1
