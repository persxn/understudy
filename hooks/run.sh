#!/bin/sh
# Leaves at once unless the event concerns a book, so other work is never slowed down.
in=$(cat)
case $in in
  *'"hook_event_name":"Stop"'*|*'"hook_event_name": "Stop"'*) [ -d "${CLAUDE_PROJECT_DIR:-.}/books" ] || exit 0 ;;
  *'"PostToolBatch"'*) case $in in *understudy:*/books/*|*/books/*understudy:*) ;; *) exit 0 ;; esac ;;
  */books/*/chapters/*|*/books/*/syllabus.md*) ;;
  *) exit 0 ;;
esac
printf '%s' "$in" | sh "$(dirname -- "$0")/../us" hook
