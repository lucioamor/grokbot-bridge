#!/usr/bin/env bash
set -euo pipefail
source_name=claude-code
if [[ ${1:-} == --source ]]; then
  source_name=${2:?missing source}
  shift 2
fi
options=()
if [[ ${1:-} == --dry-run ]]; then options+=(--dry-run); shift; fi
if [[ ${1:-} == -- ]]; then shift; fi
root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec python3 -I -X utf8 "$root/bridge.py" send --source "$source_name" "${options[@]}" -- "$@"
