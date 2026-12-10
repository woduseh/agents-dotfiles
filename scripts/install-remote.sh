#!/usr/bin/env bash
set -euo pipefail

target_home="${HOME:?HOME must be set}"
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
        -h|--help)
            cat <<'EOF'
Usage: install-remote.sh [--home <path>]

Install cross-platform Antigravity instructions, shared skills, and ~/bin Python
CLI helpers from agents-dotfiles into a Linux/macOS home directory (used by
.agents/environment.json in Antigravity Remote Agents).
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
    if [ -f "$candidate_root/manifest.psd1" ]; then
        repo_root="$candidate_root"
    fi
fi

if [ -z "$repo_root" ]; then
    tmp_clone="$(mktemp -d)"
    git clone --depth 1 --quiet "${AGENTS_DOTFILES_REPO:-https://github.com/woduseh/agents-dotfiles.git}" "$tmp_clone"
    repo_root="$tmp_clone"
fi

manifest="$repo_root/manifest.psd1"

manifest_list() {
    awk -v key="$1" '
        !inside && $0 ~ "^[[:space:]]*" key "[[:space:]]*=[[:space:]]*@\\(" { inside = 1 }
        inside {
            line = $0
            sub(/#.*/, "", line)
            while (match(line, /\047[^\047]*\047/)) {
                print substr(line, RSTART + 1, RLENGTH - 2)
                line = substr(line, RSTART + RLENGTH)
            }
            if ($0 ~ /\)/) { exit }
        }
    ' "$manifest"
}

mkdir -p "$target_home/.gemini" "$target_home/bin"

# Copy rather than symlink so ~/.gemini/GEMINI.md remains valid if ~/.gemini persists
# into remote conversations that do not attach agents-dotfiles.
rm -f "$target_home/.gemini/GEMINI.md"
install -m 644 "$repo_root/config/antigravity/GEMINI.md" "$target_home/.gemini/GEMINI.md"

active_skills="$(manifest_list Skills)"
removed_skills="$(manifest_list RemovedSkills)"
skill_roots=(
    ".gemini/config/skills"
    ".agents/skills"
)

skill_count=0
for root in "${skill_roots[@]}"; do
    mkdir -p "$target_home/$root"
    while IFS= read -r skill; do
        [ -n "$skill" ] || continue
        rm -rf "$target_home/$root/$skill"
        cp -R "$repo_root/skills/$skill" "$target_home/$root/$skill"
    done <<EOF
$active_skills
EOF
    while IFS= read -r skill; do
        [ -n "$skill" ] || continue
        rm -rf "$target_home/$root/$skill"
    done <<EOF
$removed_skills
EOF
done
while IFS= read -r skill; do
    [ -n "$skill" ] || continue
    skill_count=$((skill_count + 1))
done <<EOF
$active_skills
EOF

bin_count=0
for script in "$repo_root"/scripts/bin/*.py; do
    [ -f "$script" ] || continue
    stem="$(basename "$script" .py)"
    rm -f "$target_home/bin/$stem" "$target_home/bin/$stem.py"
    install -m 755 "$script" "$target_home/bin/$stem"
    install -m 644 "$script" "$target_home/bin/$stem.py"
    bin_count=$((bin_count + 1))
done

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

echo "[OK] Installed GEMINI.md, $skill_count skill(s), and $bin_count bin CLI tool(s) into $target_home"
