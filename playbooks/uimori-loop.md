# Uimori 경량 작업 루프

재연님의 개인 셀프 호스팅 창작 웹앱 `Uimori`(`$HOME/ai-workspace/uimori`, `woduseh/Uimori`)를 Antigravity(니아 — Gemini 4 Neon/Carbon) 중심으로 가볍고 빠르게 진화시키는 운영 방식이에요.

- **단일 기준선:** 5대 보호 경계·설계 원칙·검증·릴리스 권한의 정본은 저장소 안의 `uimori/AGENTS.md`예요. 이 파일은 세션 밖에서 작업 리듬과 하네스 선택 기준만 짧게 보관해요.
- **상태 파일 없음:** `STATE.md`, `journal.md`, `backlog.md`, 90분 코디네이터 릴레이는 두지 않아요. 현재 상태는 `git log`, GitHub PR, 최근 릴리스 태그가 그대로 말해요.

## 1. 작업 리듬 (4단계)

1. **대화형 방향 합의:** 구현 전 재연님의 실제 창작·읽기 패턴에 맞춰 기능과 UX 트레이드오프를 짧게 맞추고, 큰 작업은 독립적으로 머지 가능한 **Wave 단위(PR 1개 = 기능 축 1개)**로 나눠요.
2. **`/goal` 자율 완주:** 합의가 끝나면 단일 Antigravity 세션에서 `/goal`로 Wave별 브랜치 생성(`wt-init`) → 구현·리팩터링 → 검증 → `gh-ship --merge`로 PR 생성·`quality` CI 통과·스쿼시 머지(`--delete-branch`)·`main` 동기화까지 중간 멈춤 없이 완주해요.
   - 파일 경계가 깔끔히 분리된 대규모 병렬 작업일 때만 `/teamwork` 스웜(`workspace: "share"`)을 써요.
   - 핵심 허브(DB 스키마·실행 런타임·공통 상태) 수정은 단일 세션이 처음부터 끝까지 쥐고 끝내요.
3. **실전 중심 검증:**
   - 기본: `npm run quality` (`biome check` + `tsc`) → 필요 시 `npm run build && npm test`.
   - UI 변경: `npm run doctor` + `npm run verify -- browser-smoke --visual`, 그리고 변경 화면의 **데스크톱(`1440×900`)·모바일(`390×844`) 라이트/다크 스크린샷을 에이전트가 직접 열어** 줄바꿈·잘림·대비를 눈으로 확인해요.
   - 5대 보호 경계(저장 원고·편집기 초안·백업/마이그레이션·유료 비반복·인증)를 크게 바꾸는 작업에서만 필요 시 별도 읽기 전용 감사(`claude -p` 1회)를 선택적으로 붙여요.
4. **원스톱 릴리스 & Oracle 배포:** 재연님이 배포를 명시적으로 지시하면 대상 버전과 `main` 커밋 SHA를 안내한 뒤 `npm.cmd run release:cut -- --version X.Y.Z --notes-file <temp-notes.md> --push --deploy`로 버전업·`main` `Quality` CI 확인·태그 푸시·GitHub Release 발행·Oracle 배포(`release:oracle`)까지 한 번에 마감해요.

## 2. 개인용 창작 앱으로서 지키지 않는 것

- 1인 셀프 호스팅 앱에 맞지 않는 버전 스큐 방어, 다중 운영자 락, 일반 CRUD의 과잉 상태머신·멱등성 영수증, CSS/문구 고정 테스트는 만들지 않아요.
- PR 머지 시 `--delete-branch`로 브랜치를 즉시 치우고, 작업 중 만든 임시 스크립트·스모크 산출물은 종료 전 정리해요. (미병합 브랜치나 유일한 개인 사본은 확인 후 처리해요.)
