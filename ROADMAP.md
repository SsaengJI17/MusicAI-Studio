# MusicAI Roadmap

| Version | Goal | Status |
|---|---|---|
| v1.5 | GitHub migration, AI music editing and integration tests | Mirror and generation confirmed; editing integration testing pending |
| v1.6 | Cover/remix, advanced CPU audio processing and full UI redesign | Planned; some features already in v1.5 |
| v1.7 | Sound effects and additional audio models | Candidates to verify |
| v1.8 | Audio library, tags, search, favorites and saved presets | Planned |
| v1.9 | Additional music and editing models | Candidates to verify |
| v2.0 | Integrated music production studio | Planned |

## Development principles
- Keep GitHub as the source of truth for code; retain Drive audio and logs.
- One loaded music model per session; no model weights in Git.
- Preserve originals and prior working versions.
- Group related changes and test before release.
- Initially keep a single notebook until multi-file synchronization has been verified.
- Infinite music is not in the active roadmap.

## Next steps
- v1.5 Beta.2: validate and repair existing AI/CPU editing in actual molab; see TESTS.md.
- v1.6: custom, compact music studio UI with sidebar, waveform editor and shared player; verify molab compatibility before replacing working controls. Preserve the 70:30 prompt/settings layout, tab and previous/next navigation, input state, and tooltips.
- See HANDOVER.md and KNOWN_ISSUES.md for current baseline and outstanding work. Additional model names are candidates, not confirmed integrations.

## 2026-12-09 update
- User-directed priority: proceed directly to v1.6 UI redesign after user-reported prior editing tests; batch changes and fix issues after deployment.
- v1.6 Alpha.1: responsive workspace, navigation, generation/editor styling, surface theme, basic Drive library. Implementation in notebook.py; real molab validation pending.
- Next: fix UI integration issues, interactive waveform, persistent playback, richer editing controls. v1.8 advanced library metadata/tags/presets remains planned.


## GitHub Launcher 1.0 (2026-12-09)
- 별도 고정 노트북 launcher.py 추가. 기존 main/notebook.py Alpha.1 및 Drive 데이터는 변경하지 않음. 기존 Mirror도 복구/대체 진입점으로 유지.
- molab에서 launcher.py를 처음 한 번 가져와 실행. GPU 선택 및 Drive 인증 후 '최신 코드 실행 / 갱신' 버튼 사용. 버전 확인은 GitHub main의 notebook.py blob SHA를 비교하며 새로고침/자동 실행하지 않는다. 동일 SHA는 실행 유지. 이전 버전 복구는 현재 커널에 보관한 직전 소스를 사용.
- GitHub contents API에서 지정한 공개 파일만 조회, 크기·경로·base64·Git blob SHA·Python 구문 검사 후 명시적 클릭에서 import. SHA 검사는 전송 무결성 확인이지 코드 신뢰성/서명 검증은 아님. 저장소 관리권한 보호 필요.
- 인증 셀은 별도이며 현재 커널 sys에 Drive 객체를 재사용한다. app.embed(defs={'fs': drive_fs})로 기존 인증 셀을 건너뛴다. 커널/서버 재시작 후 영구 인증 유지 기능은 아님.
- 실제 코드 갱신은 Manager 초기화를 동반하므로 GPU 모델 재로딩과 입력 상태 초기화 가능. 기존 로컬 가중치 및 Drive 파일은 삭제하지 않음. 설치·생성·저장 스레드가 동작 중이면 차단. import/검증 오류는 현재 실행 변경 전 거부. embed 실패 시 이전 버전 수동 복구 필요.
- 검사: 로컬 Python compile 성공, 실제 ReleaseLoader 클래스 추출 및 모의 HTTP/import 테스트 통과(정상/동일 SHA/새 버전/복구/작업 중 차단/해시 오류/경로 오류/문법 오류/import 실패). marimo 미설치로 실제 marimo 실행/이벤트/Drive/GPU 테스트는 미실시. 기존 Drive 로더 원본은 검색에서 발견하지 못함. marimo 공식 App.embed 문서 https://docs.marimo.io/api/app/ 참조.
- 다음: molab에서 최초 실행, 동일 버전 재실행, 새 코드 반영과 인증 프롬프트 여부 확인. 실제 GPU 작업 중 갱신 차단/모델 유지 여부 확인 후 UI 개발 재개.


## 2026-12-09 · Drive 복구 사용자 확인 및 nav.1 재적용
- 사용자: 기존 Drive 방식 복귀 후 다음/이전 버튼과 페이지 숫자를 제외하면 잘 작동하는 것으로 보고. 음악 편집 UI/UX는 사용하기 어렵고 나중에 개선 필요. 전체 생성·저장·편집 세부 통과로 확대 해석하지 않음.
- MusicAI 폴더 직접 목록에서 실행 원본 79,291 B 및 v15_beta1 백업 확인. 이전 nav.1 GitHub 수정(5023148f3f47adec6f31ed07ef8a94935d1112d6)의 allow_self_loops=True 및 동일 상태 재설정 방지/경계 처리 누락을 로컬 원본에서 확인. 로컬 원본/백업 SHA256 동일 7e5573c90a6899c4f73cc2884c2ba3dd56640f3f52d5d633e794d11e013450e0.
- 사용자 환경의 fs를 사용하는 1회 패치 준비: 원본 백업 SHA 검증, 변경 대상 정확히 1회씩 일치, 작업 중 차단, 기존 실행 파일과 원본 일치 검사, 컴파일, Drive 저장 후 바이트 재조회, 중복 적용 방지. 기존 백업 변경 없음. nav.1 표시 및 로그 버전 반영. 로컬 수정본 SHA256 dabd9bdf121b97642f25fb65f3fe93c0fd8da16df427c5e2d7a8c633e502741d (79,423 B), git blob c1b3c298de357d4e7cf3ba78113ee17a28e34121. Python compile, 모의 파일시스템 저장/재조회/중복/다른 파일 거부/작업 중 거부 통과; AUDIO_SOURCE/WORKER_SOURCE 문자열 불변 및 compile 통과. 실제 Drive 적용은 사용자 실행 전까지 미완료, molab 상호작용 미검증.
- GitHub에 로컬 수정본과 동일한 Git blob의 drive/MusicAI_v15_beta1_nav1.py 스냅샷 보존.
- 편집 UI 후속: 원본 선택(Drive 라이브러리/업로드/최근 음원) → 파형과 듣기/구간 지정 → 작업별 필요한 옵션만 → 결과 미리듣기·저장. AI/CPU 분리와 원본 보존, 진행 상태를 명확히 표시. 이번 패치에서 편집 기능/UI 변경하지 않음. v1.6 Alpha.1 후보 역시 기존 실행 원본에 미적용.


## 2026-12-09 · v1.6 Alpha.2 Drive UI 적용
- 사용자 확인: nav.1 업데이트 적용 성공. 페이지 이동 자체와 모든 GPU 작업의 세부 성공까지 확인된 것은 아님. 다음 개발 진행 요청.
- 실제 Drive nav.1(79423 bytes, SHA256 dabd9bdf121b97642f25fb65f3fe93c0fd8da16df427c5e2d7a8c633e502741d) 기반으로 Alpha.1 설계의 일부를 안전하게 이식: marimo 기본 hstack/vstack/radio 중심 왼쪽 작업 공간(생성/편집/라이브러리/설정), 생성 70:30 카드/3단계 이동, Drive 음원 목록 수동 조회·검색·A 불러오기, 모델 변경 설정 메뉴로 이동. 기존 원본 편집 입력은 유지하고 순서 안내만 추가. 전체 편집 UX, 테마 변경, 인터랙티브 파형은 미구현. 별도 런처와 인증 셀 변경 없음. 좁은 화면 및 iframe UI 실제 검증 필요.
- Python compile, AUDIO_SOURCE/WORKER_SOURCE compile 및 원본 문자열 일치, Manager AST 로그 버전 외 일치, collect_settings/collect_edit/normalize_number AST 일치, 명시적 셀 의존 관계(49셀/104 반환 이름) 검사 통과. 모의 UI 테스트: 이전/다음 경계, 목록 필터/대소문자 검색/편집 A 중복 실행 차단 통과. 실제 marimo 및 GPU/Drive 상호작용은 미검증(로컬 marimo 미설치, raw GitHub DNS 실패). 공식 marimo layouts/tabs 문서 참고.
- Drive 신규 업로드 및 기존 nav.1 파일을 MusicAI_v15_beta1_nav1.py로 이름 변경해 백업, 수정본을 MusicAI_Molab_Run.py로 교체. 최종 목록에서 실행 파일 유일 및 85134 bytes 확인. 실제 Drive raw bytes를 Git blob으로 생성하여 로컬 git hash-object dff8f61351f6e5b7697e49bb88034311c5d0fc7c와 정확히 일치 검증. SHA256 37197859fa73d4432b09263a279223f48ee9b954e162a5bd884dd3873824e008. 파일 ID 변경; 경로 유지. GitHub drive/MusicAI_v16_alpha2.py가 현재 배포 스냅샷, root notebook.py는 과거 독립형 Alpha.1 참고용. 작업 완료 후 기존 2번 셀만 재실행. 이전 버전 백업으로 롤백 가능. 사용자 실환경 확인 후 다음 편집 UX 개발 진행.
