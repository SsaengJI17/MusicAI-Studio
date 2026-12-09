# Changelog

## v1.6 Alpha.1 — workspace redesign (2026-12-09)
- Full-width workspace with four-page sidebar, reusable cards and responsive layouts.
- Preserve generation steps and settings; reorganize editor sources, waveform and parameter sections.
- Add automatic/dark/light workspace surface themes and separate settings page.
- Add read-only Drive audio listing, filename search, selection and load into edit source A.
- Keep progress/result player outside navigation shell. Browser playback continuity not yet verified.
- Preserve embedded audio/GPU scripts and settings collectors. Explicit cell graph checked; Python and real molab tests not run.
- Record development session and rollback reference in DEVLOG.md.

## v1.5 Beta.1 — nav.1
- Allow the generation navigation cell to react to its own page-state updates; ignore unchanged boundary navigation.
- Preserve existing generation and editing engines and all input controls.
- Python compile and mocked navigation callbacks passed; user subsequently reported that the navigation fix works after refresh. Full navigation regression remains pending.
- User confirmed GitHub-mirrored notebook starts and generates music.

## v1.5 Beta.1 — GitHub migration
- Import the existing Google Drive MusicAI v1.5 Beta.1 source into `notebook.py`.
- Replace the injected `fs = None` placeholder with a standalone Google Drive authentication cell.
- Preserve all generation and editing functionality; no new model features in this migration.
- Document molab mirroring and exclude runtime/private artifacts.
- Python syntax and GitHub blob readback verified; user subsequently confirmed molab startup and music generation. AI editing remains unverified.

## Previous milestones
- v1.5 Beta.1: AI and CPU editing, waveform selection, compact result player; actual molab testing pending.
- v1.4 Beta.2: compact tabs and parallel Drive uploads; actual molab testing pending.
- v1.4 Beta.1: lyrics, fixed seeds, automatic BPM, repeated batches; user reported all 27 checks passed.
- v1.3 Alpha.9: model management and advanced controls; user reported all 44 checks passed.

## Development handover (documentation only)
- Added AGENTS.md, HANDOVER.md, ARCHITECTURE.md, TESTS.md and KNOWN_ISSUES.md.
- Recorded user-confirmed GitHub execution and nav.1 update, remaining integration tests and requested UI overhaul.
- No changes to notebook.py or the music engine.


## GitHub Launcher 1.0 (2026-12-09)
- 별도 고정 노트북 launcher.py 추가. 기존 main/notebook.py Alpha.1 및 Drive 데이터는 변경하지 않음. 기존 Mirror도 복구/대체 진입점으로 유지.
- molab에서 launcher.py를 처음 한 번 가져와 실행. GPU 선택 및 Drive 인증 후 '최신 코드 실행 / 갱신' 버튼 사용. 버전 확인은 GitHub main의 notebook.py blob SHA를 비교하며 새로고침/자동 실행하지 않는다. 동일 SHA는 실행 유지. 이전 버전 복구는 현재 커널에 보관한 직전 소스를 사용.
- GitHub contents API에서 지정한 공개 파일만 조회, 크기·경로·base64·Git blob SHA·Python 구문 검사 후 명시적 클릭에서 import. SHA 검사는 전송 무결성 확인이지 코드 신뢰성/서명 검증은 아님. 저장소 관리권한 보호 필요.
- 인증 셀은 별도이며 현재 커널 sys에 Drive 객체를 재사용한다. app.embed(defs={'fs': drive_fs})로 기존 인증 셀을 건너뛴다. 커널/서버 재시작 후 영구 인증 유지 기능은 아님.
- 실제 코드 갱신은 Manager 초기화를 동반하므로 GPU 모델 재로딩과 입력 상태 초기화 가능. 기존 로컬 가중치 및 Drive 파일은 삭제하지 않음. 설치·생성·저장 스레드가 동작 중이면 차단. import/검증 오류는 현재 실행 변경 전 거부. embed 실패 시 이전 버전 수동 복구 필요.
- 검사: 로컬 Python compile 성공, 실제 ReleaseLoader 클래스 추출 및 모의 HTTP/import 테스트 통과(정상/동일 SHA/새 버전/복구/작업 중 차단/해시 오류/경로 오류/문법 오류/import 실패). marimo 미설치로 실제 marimo 실행/이벤트/Drive/GPU 테스트는 미실시. 기존 Drive 로더 원본은 검색에서 발견하지 못함. marimo 공식 App.embed 문서 https://docs.marimo.io/api/app/ 참조.
- 다음: molab에서 최초 실행, 동일 버전 재실행, 새 코드 반영과 인증 프롬프트 여부 확인. 실제 GPU 작업 중 갱신 차단/모델 유지 여부 확인 후 UI 개발 재개.


## 2026-12-09 · Alpha.1 Launcher 인증 셀 호환 수정
- 사용자 실환경: 전용 launcher/notebook.py 경로에서 버튼 정상 표시, 실행 버튼 클릭 후 IncompleteRefsError (Missing GoogleDriveFileSystem, Provided fs). 원인은 인증 셀이 fs 외에 공개 import 이름도 정의하는 점. marimo 공식 App.embed 문서와 셀 로컬 이름 규칙 확인 (https://docs.marimo.io/api/app/ , https://docs.marimo.io/guides/understanding_errors/multiple_definitions/).
- root notebook.py 인증 셀의 GoogleDriveFileSystem import를 _DriveFS로 변경해 셀 로컬 처리, 외부 정의는 fs만 남도록 수정. 기존 런처의 embed(defs={'fs': drive_fs}) 그대로 사용. 사용자에게 페이지 새로고침 없이 기존 런처 실행/갱신 버튼 재시도 안내. 엔진/UI/Drive 설정 및 두 런처 파일 변경 없음.
- 사용자 제공 기존 TradeAI 로더 구조: 1번 셀에서 fs 인증, 2번 셀에서 Drive 파일 bytes 읽기 및 SHA256 표시 후 exec(compile(source,path,'exec'), {'__name__':'__main__','__file__':path,'fs':fs}). 필요시 2번만 재실행. 현재 MusicAI는 marimo App 파일이므로 직접 exec 대신 embed로 UI와 반응성 유지. 인증 분리 목표는 동일.
- 검사: 원본 대비 인증 셀의 지정 치환 외 전체 문자열 동일, GitHub readback 확인 예정. 로컬 marimo 미설치로 실제 embed/재인증/모델 실행은 미검증. 버튼 표시는 사용자 확인, 전체 실행 성공으로 기록하지 않음.


## 2026-12-09 · Alpha.1 start.1 (Launcher 모델 시작 진단)
- 사용자 확인: 인증 셀 호환 수정 후 Launcher에서 스튜디오 초기 화면 불러오기 성공, 모델 준비 및 시작 버튼 동작하지 않는다고 보고. Drive 최신 로그 검색 결과 이전 17:27 오류 이후 새 로그 없음. 기존 로그는 준비 종료/refresh 이후에 저장되어 버튼 이벤트 미전달인지 준비 중인지 단정 불가.
- 모델 시작 버튼 on_click에서 직접 begin_prepare 및 set_stage 수행. 기존 별도 셀의 시작 이벤트 처리 제거(중복 방지), 모델 변경 로직 유지. 요청 접수 시 setup_start 로그 및 callback 예외 시 setup_request_error 로그 추가. 초기 선택 UI는 native mo.vstack 사용하고 클릭 횟수 표시. UI 버전 표기 start.1.
- 공식 marimo App.embed 및 interactivity 문서 확인. 실제 molab의 이벤트 전달/상태 갱신은 아직 미검증. 기존 엔진 스크립트 변경 없음, 명시적 셀 인자/반환 그래프에서 중복/누락/순환 없음. Python compile 및 실제 marimo 테스트 미실시. 루트 notebook.py만 기능 수정, 두 launcher 파일 그대로. 업데이트 버튼으로 새 버전 적용 후 선택 모델 준비 및 시작 재시도; 로그/클릭 카운트/준비 상태를 확인. 실패 시 embed 이벤트 전달 자체를 별도로 진단.


## 2026-12-09 · v1.6 Alpha.2 Drive UI 적용
- 사용자 확인: nav.1 업데이트 적용 성공. 페이지 이동 자체와 모든 GPU 작업의 세부 성공까지 확인된 것은 아님. 다음 개발 진행 요청.
- 실제 Drive nav.1(79423 bytes, SHA256 dabd9bdf121b97642f25fb65f3fe93c0fd8da16df427c5e2d7a8c633e502741d) 기반으로 Alpha.1 설계의 일부를 안전하게 이식: marimo 기본 hstack/vstack/radio 중심 왼쪽 작업 공간(생성/편집/라이브러리/설정), 생성 70:30 카드/3단계 이동, Drive 음원 목록 수동 조회·검색·A 불러오기, 모델 변경 설정 메뉴로 이동. 기존 원본 편집 입력은 유지하고 순서 안내만 추가. 전체 편집 UX, 테마 변경, 인터랙티브 파형은 미구현. 별도 런처와 인증 셀 변경 없음. 좁은 화면 및 iframe UI 실제 검증 필요.
- Python compile, AUDIO_SOURCE/WORKER_SOURCE compile 및 원본 문자열 일치, Manager AST 로그 버전 외 일치, collect_settings/collect_edit/normalize_number AST 일치, 명시적 셀 의존 관계(49셀/104 반환 이름) 검사 통과. 모의 UI 테스트: 이전/다음 경계, 목록 필터/대소문자 검색/편집 A 중복 실행 차단 통과. 실제 marimo 및 GPU/Drive 상호작용은 미검증(로컬 marimo 미설치, raw GitHub DNS 실패). 공식 marimo layouts/tabs 문서 참고.
- Drive 신규 업로드 및 기존 nav.1 파일을 MusicAI_v15_beta1_nav1.py로 이름 변경해 백업, 수정본을 MusicAI_Molab_Run.py로 교체. 최종 목록에서 실행 파일 유일 및 85134 bytes 확인. 실제 Drive raw bytes를 Git blob으로 생성하여 로컬 git hash-object dff8f61351f6e5b7697e49bb88034311c5d0fc7c와 정확히 일치 검증. SHA256 37197859fa73d4432b09263a279223f48ee9b954e162a5bd884dd3873824e008. 파일 ID 변경; 경로 유지. GitHub drive/MusicAI_v16_alpha2.py가 현재 배포 스냅샷, root notebook.py는 과거 독립형 Alpha.1 참고용. 작업 완료 후 기존 2번 셀만 재실행. 이전 버전 백업으로 롤백 가능. 사용자 실환경 확인 후 다음 편집 UX 개발 진행.
