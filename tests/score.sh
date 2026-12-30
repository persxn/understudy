#!/bin/sh
# Three readers score a chapter without a person present. usage: [MODEL=claude-sonnet-5-6] score.sh FOLDER BOOK CHAPTER
here=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd); d=$1; mkdir -p "$d/books/$2/chapters/$3/score"; cd "$d" || exit 1
for w in newcomer developer expert; do
  claude -p "You are the $w. Folder: $d. Book: $2. Chapter: $3. The us command is $here/us and the rubric is $here/skills/score/rubric.md" --agent understudy:reader --model "${MODEL:-claude-sonnet-5-6}" \
    --setting-sources project --strict-mcp-config --plugin-dir "$here" --permission-mode acceptEdits --allowedTools "Read,Write,Bash(sh $here/us *),Bash(sh \"$here/us\" *),Bash($here/us *),Bash(\"$here/us\" *),Bash(cd *)" \
    --no-session-persistence --output-format json < /dev/null > "score-$w.json" 2>/dev/null &
done
wait
python3 -c "
import json
for w in ('newcomer','developer','expert'):
    r=json.load(open('score-'+w+'.json')); print(w,'\$%.2f'%r['total_cost_usd'],r['num_turns'],'turns')"
"$here/us" score "$2" "$3"
