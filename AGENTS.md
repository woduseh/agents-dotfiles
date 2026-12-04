# agents-dotfiles

재연님의 개인 에이전트 전역 지침(`GEMINI.md`, `CLAUDE.md`, `AGENTS.md`), 관리 대상 공용·운영 Skill, 그리고 동기화·환경 점검 도구의 단일 정본 저장소다.

## 권한과 자율 병합 게이트

- 일반 문서·평가 시드·도우미 스크립트 정리는 로컬 검증 통과 후 브랜치 생성 → 커밋 → 푸시 → PR 생성 → `quality` 필수 CI 통과 → 스쿼시 자동 병합(`--delete-branch`)까지 자율적으로 완주한다.
- 전역 지침의 경계 그대로 **게이트 자체의 변경(`.github/workflows/`, `scripts/lint-skills.*`, 브랜치 보호) 및 지침 파일·Skill 본체 변경, 권한 규칙(`ClaudePermissionRules`) 변경**은 자동 병합 대상이 아니며 재연님의 승인을 받는다.

## 검증 기준

- 스킬·시드 정적 검사 및 OS 간 동등성: `pwsh -NoProfile -File ./scripts/lint-skills.ps1` 및 `pwsh -NoProfile -File ./scripts/test-lint-skills.ps1`
- 저장소 정합성(`manifest.psd1`·`scripts/bin`·심·훅·문서 링크): `pwsh -NoProfile -File ./scripts/test-repo-invariants.ps1`
- 동기화·백업·링크 보호: `pwsh -NoProfile -File ./scripts/test-sync.ps1` (`sync.ps1` 또는 `manifest.psd1` 변경 시)
- 도구·Node 러너(로컬 전용 — `fnm` 고정 Node 필요): `pwsh -NoProfile -File ./scripts/test-agent-tools.ps1` (`agent-doctor.ps1`, `repo-run.ps1`, `agent-tools-common.ps1` 변경 시)
- 네이티브 심 빌드 및 Antigravity 훅 단위 검증: `pwsh -NoProfile -File ./scripts/build-shims.ps1 -OutDir ./work/ci-shims` 및 `AGY_HOOK_EXE=./work/ci-shims/agy-hook.exe python ./scripts/test-agy-hook.py` (`scripts/shims/*` 또는 `config/antigravity/hooks.json` 변경 시)
- 로컬 홈 반영 후 드리프트 확인: `pwsh -NoProfile -File ./scripts/sync.ps1 -Mode Check`
