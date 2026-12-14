#!/usr/bin/env bash
set -euo pipefail

target_home="${HOME:?HOME must be set}"
profile="${AGENTS_DOTFILES_PROFILE:-linux}"

while [ "$#" -gt 0 ]; do
    case "$1" in
        --home)
            if [ "$#" -lt 2 ] || [ -z "$2" ]; then
                echo "[FAIL] --home requires a non-empty path" >&2
                exit 2
            fi
            target_home="$2"
            shift 2
            ;;
        --profile)
            if [ "$#" -lt 2 ] || [ -z "$2" ]; then
                echo "[FAIL] --profile requires a non-empty name (e.g. linux, oracle)" >&2
                exit 2
            fi
            profile="$2"
            shift 2
            ;;
        -h|--help)
            cat <<'EOF'
Usage: install-remote.sh [--home <path>] [--profile <linux|oracle>]

Bootstrap agents-dotfiles into a Linux/macOS home directory by delegating to
scripts/sync.py (used by .agents/environment.json in Antigravity Remote Agents
and one-liner Linux host setup).
EOF
            exit 0
            ;;
        *)
            echo "[FAIL] Unknown argument: $1" >&2
            exit 2
            ;;
    esac
done

tmp_clone=""
cleanup() {
    if [ -n "$tmp_clone" ] && [ -d "$tmp_clone" ]; then
        rm -rf "$tmp_clone"
    fi
}
trap cleanup EXIT

script_path="${BASH_SOURCE[0]:-}"
repo_root=""
if [ -n "$script_path" ] && [ -f "$script_path" ]; then
    candidate_root="$(cd "$(dirname "$script_path")/.." && pwd)"
    if [ -f "$candidate_root/manifest.json" ]; then
        repo_root="$candidate_root"
    fi
fi

if [ -z "$repo_root" ]; then
    tmp_clone="$(mktemp -d)"
    git clone --depth 1 --quiet "${AGENTS_DOTFILES_REPO:-https://github.com/woduseh/agents-dotfiles.git}" "$tmp_clone"
    repo_root="$tmp_clone"
fi

python3 "$repo_root/scripts/sync.py" install --profile "$profile" --home "$target_home" --apply

bashrc="$target_home/.bashrc"
if [ -f "$bashrc" ] && grep -q 'case \$- in' "$bashrc"; then
    # Remote Agents runs non-interactive shells via BASH_ENV; remove Debian/Ubuntu's
    # interactive-only early return so PATH exports below take effect.
    tmp_bashrc="$(mktemp)"
    sed '/case \$- in/,/esac/d' "$bashrc" > "$tmp_bashrc"
    cat "$tmp_bashrc" > "$bashrc"
    rm -f "$tmp_bashrc"
fi
touch "$bashrc"
path_line='case ":$PATH:" in *":$HOME/bin:"*) ;; *) export PATH="$HOME/bin:$PATH" ;; esac'
if ! grep -qxF "$path_line" "$bashrc"; then
    printf '\n%s\n' "$path_line" >> "$bashrc"
fi

if [ -z "$tmp_clone" ] && command -v git >/dev/null 2>&1; then
    top_level="$(git -C "$repo_root" rev-parse --show-toplevel 2>/dev/null || true)"
    if [ "$top_level" = "$repo_root" ]; then
        git -C "$repo_root" config core.hooksPath hooks
    fi
fi

echo "[OK] Installed profile '$profile' into $target_home"
