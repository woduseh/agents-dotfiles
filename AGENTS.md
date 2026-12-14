# agents-dotfiles

재연님의 개인 에이전트 전역 지침(`GEMINI.md`, `CLAUDE.md`, `AGENTS.md`), OS/호스트별 런타임 프로파일(`windows`, `linux`, `oracle`), 공용 Skill, `~/bin` CLI 도우미, 그리고 Windows 네이티브 심·훅의 단일 정본 저장소다.

## 권한과 자율 병합 게이트

- 일반 문서·평가 시드·도우미 스크립트·네이티브 심/훅·전역 지침 문구 정비는 로컬 검증 통과 후 브랜치 생성 → 커밋 → 푸시 → PR 생성 → `quality` 필수 CI 통과 → 스쿼시 자동 병합(`--delete-branch`) 및 로컬 홈 동기화까지 자율적으로 완주한다.
- 전역 지침의 안전선 그대로 **CI 게이트 자체의 변경(`.github/workflows/`, `scripts/lint-skills.*`, 브랜치 보호), 권한 규칙(`claudePermissionRules`) 변경, 파괴적 제거**는 자동 병합 대상이 아니며 재연님의 승인을 받는다.

## 검증 기준

- 스킬·시드 정적 검사 및 OS 간 동등성:
  - Linux/macOS: `bash ./scripts/lint-skills.sh`
  - Windows: `pwsh -NoProfile -File ./scripts/lint-skills.ps1` 및 `pwsh -NoProfile -File ./scripts/test-lint-skills.ps1`
- 저장소 정합성(`manifest.json`·프로파일 조립·`scripts/bin`·심·훅·문서 링크): `python3 ./scripts/test-repo-invariants.py` (Windows는 `python`)
- 동기화·백업·링크/정션 보호·프로파일 영속화: `python3 ./scripts/test-sync.py` (`sync.py` 또는 `manifest.json` 변경 시)
- 네이티브 심 빌드 및 Antigravity 훅 단위 검증 (Windows): `pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims` 및 `AGY_HOOK_EXE=./work/ci-shims/agy-hook.exe python ./scripts/test-agy-hook.py` (`scripts/shims/*` 또는 `config/antigravity/hooks.json` 변경 시)
- 로컬 홈 반영 후 드리프트 확인: `python3 ./scripts/sync.py check` (Windows는 `python ./scripts/sync.py check`; 오라클 호스트 최초 1회는 `python3 ./scripts/sync.py install --profile oracle --apply`)
