#!/usr/bin/env bash
set -euo pipefail

# Change web_search to "live" when the task needs the web.
config_args=(--disable apps --disable plugins -c 'approval_policy="never"' -c 'web_search="disabled"')
if [[ ${WORKER_NETWORK:-0} == 1 ]]; then
    config_args+=(-c sandbox_workspace_write.network_access=true)
else
    config_args+=(-c sandbox_workspace_write.network_access=false)
fi

preflight() {
    codex --version
    local help flag re
    help=$(codex exec --help)
    for flag in --disable -C --sandbox -c --json -o --skip-git-repo-check; do
        re="(^|[[:space:],])${flag}([[:space:],=<]|$)"
        if ! grep -Eq -- "$re" <<<"$help"; then
            printf 'FAIL preflight: missing flag %s in codex exec --help\n' "$flag" >&2
            return 1
        fi
    done
    codex "${config_args[@]}" features list > /dev/null || {
        local code=$?
        printf 'FAIL preflight: codex features list exit code %s with run configuration\n' "$code" >&2
        return "$code"
    }
    printf 'PASS preflight: all required CLI flags are available\n'
}

if [[ $# == 1 && $1 == --preflight ]]; then
    preflight
    exit 0
fi
if [[ $# -lt 2 || $# -gt 3 ]]; then
    printf 'Usage: %s <task-dir> <brief-file> [attempt-id]\n       %s --preflight\n' "$0" "$0" >&2
    exit 2
fi

example_dir=$(CDPATH='' cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
task_dir=$(CDPATH='' cd -P -- "$1" && pwd -P)
if [[ "$example_dir/runs/" == "${task_dir%/}/"* ]]; then
    printf 'Refusing task directory that contains the example directory or its runs directory\n' >&2
    exit 2
fi
brief_file=$2
brief_dir=$(CDPATH='' cd -P -- "$(dirname -- "$brief_file")" && pwd -P)
if [[ "${brief_dir%/}/" == "${task_dir%/}/"* ]]; then
    printf 'Refusing brief directory inside the task directory\n' >&2
    exit 2
fi
attempt_id=${3:-$(date -u +%Y%m%dT%H%M%SZ)}
if [[ ! $attempt_id =~ ^[a-zA-Z0-9][a-zA-Z0-9._-]*$ ]]; then
    printf 'Invalid attempt id: use letters, digits, dots, underscores or hyphens\n' >&2
    exit 2
fi

artifacts=()
accept=''
while IFS= read -r line || [[ -n $line ]]; do
    line=${line%$'\r'}
    case "$line" in
        'Artifact: '*) artifacts+=("${line#Artifact: }") ;;
        'Accept: '*)
            if [[ -n $accept ]]; then
                printf 'Brief must have exactly one Accept: line\n' >&2
                exit 2
            fi
            accept=${line#Accept: }
            ;;
    esac
done < "$brief_file"
if [[ ${#artifacts[@]} -eq 0 || -z $accept ]]; then
    printf 'Brief needs Artifact: <path> lines and one Accept: <command> line\n' >&2
    exit 2
fi
prompt=$(cat -- "$brief_file")

mkdir -p -- "$example_dir/runs"
runs_dir=$(CDPATH='' cd -P -- "$example_dir/runs" && pwd -P)
if [[ "${runs_dir%/}/" == "${task_dir%/}/"* ]]; then
    printf 'Refusing runs directory inside the task directory\n' >&2
    exit 2
fi
preflight

run_dir="$runs_dir/$attempt_id"
mkdir -- "$run_dir" || { printf 'Refusing existing or unavailable run directory: %s\n' "$run_dir" >&2; exit 2; }
printf '%s\n' "$task_dir" > "$run_dir/task-dir.txt"
printf '%s\n' "$brief_dir" > "$run_dir/brief-dir.txt"
touch "$run_dir/start"

args=(exec "${config_args[@]}" -C "$task_dir"
      --sandbox workspace-write --json -o "$run_dir/last-message.md")
# Outside a git repo the CLI refuses without this; a plain directory has no git history to undo edits.
args+=(--skip-git-repo-check)
worker_exit=0
codex "${args[@]}" -- "$prompt" > "$run_dir/events.jsonl" 2> "$run_dir/stderr.log" < /dev/null || worker_exit=$?
printf '%s\n' "$worker_exit" > "$run_dir/exit.txt"

verify_args=("$run_dir")
for artifact in "${artifacts[@]}"; do
    verify_args+=(--artifact "$artifact")
done
python3 "$example_dir/verify.py" "${verify_args[@]}" --accept "$accept"
