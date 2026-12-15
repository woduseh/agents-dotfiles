# agents-dotfiles

[English](README.md) · **한국어**

Antigravity(Gemini 4 Neon/Carbon), Claude Code, Codex에서 함께 쓰는 개인 전역 지침, OS·호스트별 런타임 프로파일(`windows`, `linux`, `oracle`), 공용 Skill, 이식 가능한 `~/bin` CLI 도우미, 그리고 Windows 네이티브 Rust 심·훅의 단일 정본 저장소예요.

- **에이전트 공통 지침 + 런타임 오버레이**: Antigravity([GEMINI.md](config/antigravity/GEMINI.md)), Claude Code([CLAUDE.md](config/claude/CLAUDE.md) + [advisor.md](config/claude/agents/advisor.md)), Codex([AGENTS.md](config/codex/AGENTS.md))의 OS 무관 본문을 단일 정본으로 두고, 설치 시 런타임 프로파일 조각([config/runtime/](config/runtime/))과 선택적 머신 로컬 오버레이(`~/.config/agents-dotfiles/local.md`)를 자동 조립해요.
- **고신호 공용 Skill**: 한 곳에서 관리해 `.agents/skills`, `.claude/skills`, `.gemini/config/skills` 3곳에 동일하게 설치하는 공용 Skill(`release-suite`, `writing-arca-html`).
- **이식 가능한 `~/bin` 도구 & Windows 네이티브 심**: 격리 워크트리 초기화(`wt-init`), 원샷 PR·CI·스쿼시 머지(`gh-ship`), 읽기 전용 Uimori Oracle DB 조회(`uimori-oracle-sql`, 오라클 호스트에서는 로컬 Docker 자동 감지·원격에서는 SSH), Windows 전용 Rust `.exe` 심(`ps-run`, `python3`, `agy-hook`).
- **크로스플랫폼 동기화 & 양대 OS CI 게이트**: 미리보기 기본값 Python 동기화 엔진([sync.py](scripts/sync.py)), 자동 백업·심볼릭 링크/정션 안전 제거, 호스트 프로파일 저장(`~/.config/agents-dotfiles/profile`), Windows·Linux 병렬 GitHub Actions 검증([quality.yml](.github/workflows/quality.yml)).

## 빠른 시작

### Windows (`windows` 프로파일 — Windows 기본값)

**준비물**: Python 3.10+, PowerShell 7(`pwsh`), Git, `rustc`(네이티브 `.exe` 심과 Antigravity 훅 빌드용).

```powershell
# 1. pre-commit 스킬 정적 검사 훅 연결 (클론당 1회)
git config core.hooksPath hooks

# 2. 드리프트 확인 후 지침·Skill·~/bin 스크립트 설치
python ./scripts/sync.py check
python ./scripts/sync.py install --apply

# 3. 네이티브 .exe 심 6종(agy-hook.exe 포함) 빌드 및 ~/.gemini/config/hooks.json 연결
pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks
```

### Oracle ARM64 Ubuntu 호스트 (`oracle` 프로파일)

```bash
# 1. pre-commit 스킬 정적 검사 훅 연결 (클론당 1회)
git config core.hooksPath hooks

# 2. 최초 1회 --profile oracle로 설치 (~/.config/agents-dotfiles/profile에 자동 저장)
python3 ./scripts/sync.py install --profile oracle --apply

# 3. 이후에는 옵션 없이 실행해도 저장된 oracle 프로파일을 자동 사용
python3 ./scripts/sync.py check
```

### Antigravity Remote Agents / 범용 Linux (`linux` 프로파일)

이 저장소를 Antigravity Remote Agents 프로젝트의 GitHub 리소스에 연결하면 [`.agents/environment.json`](.agents/environment.json)이 [`scripts/install-remote.sh`](scripts/install-remote.sh)를 자동 실행해 `sync.py install --profile linux --apply`로 전역 지침·공용 Skill·`~/bin` CLI를 설치하고 `~/.bashrc`에 `PATH`를 연결해요. 저장소가 연결되지 않은 원격 프로젝트에서는 설정 스크립트에 아래 한 줄만 넣으면 돼요.

```bash
curl -fsSL https://raw.githubusercontent.com/woduseh/agents-dotfiles/main/scripts/install-remote.sh | bash
```

오라클 호스트를 원라이너로 바로 부트스트랩할 때는 `AGENTS_DOTFILES_PROFILE=oracle`을 함께 넘기면 돼요.

## 런타임 프로파일

| 프로파일 | 플랫폼 | 상속 | 적용되는 구성 |
| --- | --- | --- | --- |
| `windows` | `windows` | — | [config/runtime/windows.md](config/runtime/windows.md) + 에이전트별 Windows 보충(`GEMINI.windows.md`, `CLAUDE.windows.md`, `AGENTS.windows.md`), `bin/<tool>.py`, Windows `PowerShell(...)` ask 규칙, 네이티브 `.exe` 심·훅 검사 |
| `linux` | `linux` | — | [config/runtime/linux.md](config/runtime/linux.md), 실행 가능 `bin/<tool>` (`0755`), `Bash(...)` ask 규칙 |
| `oracle` | `linux` | `linux` | [config/runtime/oracle.md](config/runtime/oracle.md) (`~/workspace/` 경로, 로컬 컨테이너 `uimori-oracle-sql`, 라이브 컨테이너 격리 규칙) |

어느 머신에서든 `~/.config/agents-dotfiles/local.md`를 만들어 두면 Git에 커밋하지 않고도 `install`과 `check` 시 프로파일 런타임 블록 뒤에 자동으로 합쳐져요.

## 저장소 구성

| 경로 | 역할 |
| --- | --- |
| [config/antigravity/GEMINI.md](config/antigravity/GEMINI.md) · [GEMINI.windows.md](config/antigravity/GEMINI.windows.md) · [hooks.json](config/antigravity/hooks.json) | Antigravity OS 무관 기본값, Windows 훅 보충, `antigravity-speedup` 훅 템플릿(`{{AGY_HOOK_EXE}}`) |
| [config/claude/CLAUDE.md](config/claude/CLAUDE.md) · [CLAUDE.windows.md](config/claude/CLAUDE.windows.md) · [advisor.md](config/claude/agents/advisor.md) | Claude Code OS 무관 기본값, Windows Bash 보충, 사용자가 자문을 요청할 때만 호출하는 읽기 전용 `advisor` 서브에이전트 |
| [config/codex/AGENTS.md](config/codex/AGENTS.md) · [AGENTS.windows.md](config/codex/AGENTS.windows.md) | Codex(GPT-6.3 Astra) OS 무관 기본값 및 데스크톱 포커스 보충 |
| [config/runtime/](config/runtime/) | 프로파일별로 조립되는 공용 런타임 오버레이: [windows.md](config/runtime/windows.md), [linux.md](config/runtime/linux.md), [oracle.md](config/runtime/oracle.md) |
| [skills/](skills/) | 공용 Skill: [`release-suite`](skills/release-suite/SKILL.md)(Uifumi·Uibeni·Uimori 통합 릴리스·로컬 MCP 갱신·Oracle 배포) · [`writing-arca-html`](skills/writing-arca-html/SKILL.md)(아카라이브 등 제한형 WYSIWYG 에디터용 인라인 HTML 소개글·릴리스 포스트) |
| [scripts/bin/](scripts/bin/) | 동기화되는 `~/bin` Python CLI 도우미: `wt-init`, `gh-ship`, `uimori-oracle-sql` |
| [scripts/shims/](scripts/shims/) · [build-shims.ps1](scripts/build-shims.ps1) | Windows 전용 순수 Rust 표준 라이브러리 `.exe` 심·훅 소스(`agy-hook.rs`, `ps-run.rs`, `py-shim.rs`, `python3-shim.rs`) |
| [scripts/sync.py](scripts/sync.py) · [manifest.json](manifest.json) | 크로스플랫폼 동기화 엔진(`check` / `install` / `export`), 프로파일 정의, 설치 매핑, 퇴역 Skill·경로 정리, 권한·훅 점검 |
| [.agents/environment.json](.agents/environment.json) · [scripts/install-remote.sh](scripts/install-remote.sh) | `sync.py`에 위임하는 Linux / Remote Agents용 멱등 자동 설치 및 `PATH` 연결 |
| [evals/](evals/) | 수동 라우팅·지침 회귀 평가 시드 |

## 설계 원칙

- **에이전트의 판단 범위** — 에이전트가 요청 범위와 승인 기준을 지키면서 구현·검증 방법을 직접 선택해요. 프로젝트의 필수 검사를 실행하고 검증 결과와 한계를 정확히 알려요.
- **문장보다 기계적 검사 우선**: 반복되는 실수는 지침 문장을 늘리기보다 타입·API·린트·테스트·훅(`agy-hook`, `lint-skills`, `test-repo-invariants.py`, `sync.py check`)으로 막아요.
- **단일 본문 + 얇은 런타임 오버레이**: 페르소나·보고·자율성·엔지니어링 원칙은 한 곳에서만 관리하고, 진짜 OS·호스트 차이만 `config/runtime/`에 분리해 CI에서 교차 누출 여부를 자동 검사해요.
- **고신호 Skill과 문서**: Skill에는 모델이 추측할 수 없는 개인 출력 형식과 운영 절차만 남기고, 제거한 Skill은 `removedSkills`([manifest.json](manifest.json))에 두어 오래된 머신에서도 안전하게 정리해요.

## 저장 제외 항목과 로컬 권한 규칙

비밀값, 인증·OAuth 파일, 세션 기록·SQLite·메모리, 플러그인 캐시, 머신별 `.codex/config.toml`, `.claude/settings.json` 플러그인 상태, `~/.config/agents-dotfiles/local.md`는 저장소에 넣지 않아요.

Claude Code의 `permissions.deny`·`permissions.ask` 규칙은 각 머신의 `~/.claude/settings.json`에 두며, [manifest.json](manifest.json)의 `claudePermissionRules`를 정본으로 삼아 `sync.py check`가 누락 항목(`[PERMISSION-MISSING]`)을 알려줘요.

- **`deny`**: SSH 키와 CLI 자격증명 파일 읽기를 차단해 비밀값이 대화 기록에 남지 않게 해요.
- **`ask`**: 강제 푸시, 관리자 병합, 패키지 게시 실행 전에는 반드시 확인하되(`PowerShell(...)` 규칙은 `windows` 프로파일에서만 검사), 일반 `git push`와 개인 `gh release create`는 막지 않아 자율 완주와 충돌하지 않게 해요.

## 일상 명령

`install`과 `export`는 기본적으로 미리보기만 실행하며, `--apply`를 붙여야 실제 복사·제거가 일어나요. `install --apply`는 덮어쓰거나 제거하는 항목을 `~/.agents-dotfiles-backups/<run-id>/`에 먼저 백업하고, 심볼릭 링크·NTFS 정션은 대상 폴더를 따라가지 않고 안전하게 처리해요. 전역 지침은 본문과 런타임 조각을 조립해 생성하므로 `export`에서는 건너뛰고 정적 파일·`~/bin` 스크립트·활성 Skill만 역동기화해요.

```bash
python3 ./scripts/sync.py check
python3 ./scripts/sync.py install --apply
python3 ./scripts/sync.py export --apply
```

## 검증

모든 테스트 스크립트는 통과 시 `work/` 임시 폴더를 자동으로 지우며, 디버깅을 위해 남기려면 `--keep-fixtures`(`-KeepFixtures`)를 붙이면 돼요.

```bash
# Skill 정적 검사 (Linux/macOS는 Bash, Windows는 PowerShell)
bash ./scripts/lint-skills.sh
pwsh -NoProfile -File ./scripts/lint-skills.ps1

# 크로스플랫폼 저장소 정합성, 동기화·백업·링크 안전성, PowerShell/Bash 린트 동등성
python3 ./scripts/test-repo-invariants.py
python3 ./scripts/test-sync.py
pwsh -NoProfile -File ./scripts/test-lint-skills.ps1

# Windows 네이티브 Rust 심 빌드 및 Antigravity 훅 단위 테스트
pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims
$env:AGY_HOOK_EXE = './work/ci-shims/agy-hook.exe'; python ./scripts/test-agy-hook.py
```

[evals/routing-cases.json](evals/routing-cases.json)과 [evals/instruction-cases.json](evals/instruction-cases.json)은 지침 변경 전후 모델 행동을 새 세션에서 비교할 때 쓰는 수동 평가 시드예요.
