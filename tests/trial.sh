#!/bin/sh
# A fresh Claude with only this plugin and an ordinary request. usage: [MODEL=claude-sonnet-5-6] trial.sh FOLDER "request" [session-id to resume]
here=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd); d=$1; mkdir -p "$d/books" && cd "$d" || exit 1
n=$(ls run-*.json 2>/dev/null | wc -l)
claude -p "$2" ${3:+--resume "$3"} ${AGENT:+--agent "$AGENT"} --model "${MODEL:-claude-sonnet-5-6}" --setting-sources project --strict-mcp-config --plugin-dir "$here" --permission-mode acceptEdits \
  --allowedTools "Read,Write,Edit,Glob,Grep,Skill,Agent,WebSearch,WebFetch,Bash(sh $here/us *),Bash(sh \"$here/us\" *),Bash($here/us *),Bash(\"$here/us\" *),Bash(cd *),Bash(ls *),Bash(mkdir -p books/*),Bash(cp books/*)" \
  --output-format json < /dev/null > "run-$n.json" 2> "run-$n.err"
python3 - "run-$n.json" <<'P'
import json,sys
r=json.load(open(sys.argv[1]))
print("session",r.get("session_id"),"turns",r.get("num_turns"),"minutes",round(r.get("duration_ms",0)/6e4,1),"$%.2f"%r.get("total_cost_usd",0))
for m,u in r.get("modelUsage",{}).items(): print(" ",m,"$%.2f"%u["costUSD"],"out",u["outputTokens"],"reread",u["cacheReadInputTokens"])
print("denied:",[(d.get("tool_name"),str(d.get("tool_input"))[:110]) for d in r.get("permission_denials",[])][:5])
print(str(r.get("result"))[-1500:])
P
