# agents-dotfiles

[English](README.md) · **한국어**

Antigravity(Gemini 4 Neon/Carbon), Claude Code, Codex에서 함께 쓰는 개인 전역 지침, 공용 Skill, Windows `~/bin` CLI 가속 도구, 그리고 순수 Rust 네이티브 심·훅의 단일 정본 저장소예요.

- **에이전트별 전역 지침**: Antigravity([GEMINI.md](config/antigravity/GEMINI.md)), Claude Code([CLAUDE.md](config/claude/CLAUDE.md) + [advisor.md](config/claude/agents/advisor.md)), Codex([AGENTS.md](config/codex/AGENTS.md)) 성향에 맞춘 개인 기본값.
- **고신호 공용 Skill**: 한 곳에서 관리해 `.agents/skills`, `.claude/skills`, `.gemini/config/skills` 3곳에 동일하게 설치하는 핵심 Skill 3종.
- **이식 가능한 `~/bin` 도구 & 네이티브 심**: UTF-8 빠른 검색, 격리 워크트리 초기화, 원샷 PR·CI·스쿼시 머지, 프로젝트 Node 고정 실행기, 외부 의존성 없는 Rust `.exe` 심과 Antigravity 런타임 훅.
- **백업 우선 동기화 & CI 게이트**: 미리보기 기본값(`sync.ps1`), 자동 백업·정션 안전 제거, PowerShell·Bash 린트 동등성, GitHub Actions 필수 검증([quality.yml](.github/workflows/quality.yml)).

## 빠른 시작 (Windows)

**준비물**: PowerShell 7(`pwsh`), Git, Python 3.15+ (프로젝트 도구 점검용 `fnm`·`uv`·`jq`, 네이티브 `.exe` 심과 Antigravity 훅 빌드용 `rustc` 선택).

```powershell
# 1. pre-commit 스킬 정적 검사 훅 연결 (클론당 1회)
git config core.hooksPath hooks

# 2. 드리프트 확인 후 지침·Skill·~/bin 스크립트 설치
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Check
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Install -Apply

# 3. 네이티브 .exe 심 9종(agy-hook.exe 포함) 빌드 및 ~/.gemini/config/hooks.json 연결
pwsh -NoProfile -File ./scripts/build-shims.ps1 -InstallHooks
```

## 저장소 구성

| 경로 | 역할 |
| --- | --- |
| [config/antigravity/GEMINI.md](config/antigravity/GEMINI.md) · [hooks.json](config/antigravity/hooks.json) | Antigravity 전역 지침 및 `antigravity-speedup` 훅 템플릿(`{{AGY_HOOK_EXE}}`) |
| [config/claude/CLAUDE.md](config/claude/CLAUDE.md) · [advisor.md](config/claude/agents/advisor.md) | Claude Code 전역 지침 및 고비용 결정용 읽기 전용 `advisor` 서브에이전트 |
| [config/codex/AGENTS.md](config/codex/AGENTS.md) | Codex(GPT-6.2 Astra) 전역 지침 |
| [skills/](skills/) | 공용 Skill 3종: [`pre-compact`](skills/pre-compact/SKILL.md)(세션 압축·핸드오프 점검), [`writing-for-readers`](skills/writing-for-readers/SKILL.md)(2계층 PR·릴리스 노트), [`release-suite`](skills/release-suite/SKILL.md)(Uifumi·Uibeni·Uimori 통합 릴리스·배포) |
| [scripts/bin/](scripts/bin/) | `~/bin`에 동기화되는 CLI 도우미 + `.cmd` 폴백 래퍼: `fast-search`, `fast-find`, `repo-map`, `wt-init`, `gh-ship`, `uimori-oracle-sql`, `ps-run`, `agy-fast` |
| [scripts/shims/](scripts/shims/) · [build-shims.ps1](scripts/build-shims.ps1) | `.pdb` 없이 `cmd.exe` 메타문자 깨짐과 `#< CLIXML` 출력을 없애는 순수 Rust 표준 라이브러리 소스(`agy-hook.rs`, `ps-run.rs`, `py-shim.rs`, `python3-shim.rs`) |
| [scripts/sync.ps1](scripts/sync.ps1) · [manifest.psd1](manifest.psd1) | 동기화 엔진(`Check` / `Export` / `Install`), 설치 매핑, 퇴역 Skill·경로 정리 목록, 권한·훅 점검 |
| [scripts/agent-doctor.ps1](scripts/agent-doctor.ps1) · [repo-run.ps1](scripts/repo-run.ps1) | 도구·환경 준비 상태 점검기 및 `.node-version`/`.nvmrc` 고정 Node 실행기 |
| [playbooks/uimori-loop.md](playbooks/uimori-loop.md) · [evals/](evals/) | Uimori 경량 Wave 운영 방식 및 수동 라우팅·지침 회귀 평가 시드 |

## 설계 원칙

- **절대 경계와 기본값 분리**: 승인 목록·작업 범위·검증 정직성은 절대 경계로 두고, 코딩·설계 기본값은 더 나은 대안이 분명할 때 보고하고 유연하게 벗어날 수 있어요.
- **문장보다 기계적 검사 우선**: 반복되는 실수는 지침 문장을 늘리기보다 타입·API·린트·테스트·훅(`agy-hook`, `lint-skills`, `sync.ps1 -Mode Check`)으로 막아요.
- **고신호 Skill과 문서**: Skill에는 모델이 추측할 수 없는 개인 출력 형식과 운영 절차만 남기고, 제거한 Skill은 `RemovedSkills`([manifest.psd1](manifest.psd1))에 두어 오래된 PC에서도 안전하게 정리해요. 문서는 스키마나 코드를 되풀이하지 않고 이유·경계·정의 파일만 기록해요.
- **필수 CI 기반 자율 병합 게이트**: 프로젝트가 자율 병합을 선언하고 `main`에 필수 체크를 강제하는 저장소에서는 브랜치→PR→CI 통과→스쿼시 병합(`gh-ship --merge`)까지 자율 완주하고, 게이트·지침·Skill·권한·릴리스·배포 변경은 항상 승인을 받아요.

## 저장 제외 항목과 로컬 권한 규칙

비밀값, 인증·OAuth 파일, 세션 기록·SQLite·메모리, 플러그인 캐시, 머신별 `.codex/config.toml`과 `.claude/settings.json`의 플러그인 상태는 저장소에 넣지 않아요.

Claude Code의 `permissions.deny`·`permissions.ask` 규칙은 각 PC의 `~/.claude/settings.json`에 두며, [manifest.psd1](manifest.psd1)의 `ClaudePermissionRules`를 정본으로 삼아 `sync.ps1 -Mode Check`가 누락 항목(`[PERMISSION-MISSING]`)을 알려줘요.

- **`deny`**: SSH 키와 CLI 자격증명 파일 읽기를 차단해 비밀값이 대화 기록에 남지 않게 해요.
- **`ask`**: 강제 푸시, 관리자 병합, GitHub 릴리스, 패키지 게시 실행 전에는 반드시 확인하되, 일반 `git push`는 막지 않아 병합 게이트 저장소의 자율 완주와 충돌하지 않게 해요.

## 일상 명령

### 동기화와 백업

`Export`와 `Install`은 기본적으로 미리보기만 실행하며, `-Apply`를 붙여야 실제 복사·제거가 일어나요. `Install -Apply`는 덮어쓰거나 제거하는 항목을 `~/.agents-dotfiles-backups/<run-id>/`에 먼저 백업하고, 정션·심볼릭 링크는 대상 폴더를 따라가지 않고 안전하게 처리해요.

```powershell
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Check
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Export -Apply
pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Install -Apply
```

### 환경 점검과 고정 Node 실행

```powershell
# PATH 도구·심·프로젝트 Node 준비 상태 점검 (읽기 전용, -Json 지원)
pwsh -NoProfile -File ./scripts/agent-doctor.ps1 -ProjectPath C:\src\my-project

# 프로젝트의 .node-version / .nvmrc 버전으로 fnm을 통해 실행
pwsh -NoProfile -File ./scripts/repo-run.ps1 C:\src\my-project npm run check
```

## 검증

모든 테스트 스크립트는 통과 시 `work/` 임시 폴더를 자동으로 지우며, 디버깅을 위해 남기려면 `-KeepFixtures`를 붙이면 돼요.

```powershell
# Skill 정적 검사 (Windows는 PowerShell, macOS/Linux는 Bash)
pwsh -NoProfile -File ./scripts/lint-skills.ps1
bash ./scripts/lint-skills.sh

# PowerShell/Bash 린트 동등성, 동기화·백업·링크 안전성, 도구 검증
pwsh -NoProfile -File ./scripts/test-lint-skills.ps1
pwsh -NoProfile -File ./scripts/test-sync.ps1
pwsh -NoProfile -File ./scripts/test-agent-tools.ps1

# 네이티브 Rust 심 빌드 및 Antigravity 훅 단위 테스트
pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims
$env:AGY_HOOK_EXE = './work/ci-shims/agy-hook.exe'; python ./scripts/test-agy-hook.py
```

[evals/routing-cases.json](evals/routing-cases.json)과 [evals/instruction-cases.json](evals/instruction-cases.json)은 지침 변경 전후 모델 행동을 새 세션에서 비교할 때 쓰는 수동 평가 시드예요.
