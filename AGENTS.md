# MusicAI 개발 에이전트 지침

## 먼저 읽을 문서
HANDOVER.md → ARCHITECTURE.md → TESTS.md → KNOWN_ISSUES.md → ROADMAP.md → CHANGELOG.md → 최신 notebook.py. 문서보다 실제 코드와 사용자 확인 결과가 우선한다.

## 개발 원칙
- 사용자와 한국어로 대화하고 어려운 영어 기술 용어는 필요한 경우 한국어 의미를 덧붙인다.
- 관련 기능을 한 번에 묶어 개발하고 통합 테스트한다. 단순한 작은 변경마다 사용자에게 테스트를 요구하지 않는다. 실제 오류가 있으면 좁은 범위의 수정은 허용한다.
- 최신 GitHub 파일과 브랜치 상태를 직접 조회하고 수정한다. develop에서 개발·검사 후 main에 배포한다. 기존 변경을 덮어쓰지 말고 이전 커밋으로 복구할 수 있게 유지한다.
- Python 문법, marimo 셀의 변수 중복/의존성, 내장 worker/audio 스크립트, 관련 단위·모의 테스트를 가능한 범위에서 검사한다. 실제 GPU/브라우저 검증과 구분한다. 하지 않은 테스트나 자료 조회를 했다고 주장하지 않는다.
- 최신 모델·API·라이선스 정보는 공식 자료와 실제 설치 버전에서 확인한다. 모델 이름만 보고 지원 여부를 추측하지 않는다.
- 변경 시 화면 버전, CHANGELOG, TESTS, HANDOVER, KNOWN_ISSUES 등 관련 문서를 갱신한다. 테스트 결과와 한계, 변경 범위를 명시한다.
- Google Drive 실행 파일을 주 배포 대상으로 사용한다. GitHub는 주요 개발 단위 스냅샷 및 기록용으로 유지한다. 원래 Drive 실행 구조 복구 전에는 실험 Launcher 사용을 권장하지 않는다.
- 모델 설치·생성·저장 중에는 새 코드 적용 및 모델 전환을 피한다. UI 전환은 모델을 재로딩하지 않아야 한다.
- 한 세션에 하나의 음악 모델만 상주시킨다. 선택한 모델과 필요한 공통 구성만 다운로드하고 모델 변경 시 기존 가중치 삭제는 선택 가능하게 유지한다.
- 기존 음악 생성 및 편집 엔진을 보존하면서 UI를 분리한다. 원본 음원에 덮어쓰지 않고 새 파일을 생성한다. 저장 실패 시 로컬 결과를 보존한다.
- GitHub는 코드용, Google Drive는 음원·메타데이터·로그용. 공개 레포에 인증정보, 개인 음원, 개인 로그, OAuth 출력, 모델 가중치, 사용자 식별 정보 등을 올리지 않는다. 토큰을 채팅에 요청하지 않는다.
- 무한 음악은 단순 호기심 질문이었으며 현재 로드맵에 포함하지 않는다.

## UI 요구사항
기본 marimo UI가 사용자에게 만족스럽지 않다. 단순 색 변경보다 일관된 자체 디자인을 우선하되 실제 molab 호환성을 검증한다.
- 상단 제목/모델/GPU 상태를 간결하게 통합. 불필요한 스크롤을 줄인다.
- 프롬프트·가사 왼쪽 70%, 기본 슬라이더 오른쪽 30% 배치. 숫자 직접 입력 및 슬라이더 양방향 연동, 범위 초과 시 경고와 자동 보정 유지.
- 실제 탭 형태의 상단 탐색과 하단 이전·다음 버튼 모두 지원; 동일 상태를 공유하고 입력값을 유지한다.
- 고급 설정 설명은 항목명 옆 ⓘ 툴팁 위주로 제공한다. 긴 상단 도움말 목록은 피한다. 마우스 오버 및 터치/키보드 접근을 고려한다.
- 한 번에 생성할 곡 수 / 반복 생성 횟수 / 총 곡 수 명확히 구분.
- 디자인 방향: 전문 음악 제작 앱처럼 일관된 컴포넌트, 생성·편집·라이브러리·설정 탐색, 파형과 타임라인 중심 편집, 공통 플레이어, 다크/라이트 테마, 반응형 배치. 공통 플레이어의 화면 이동 시 재생 유지 등은 아직 구현되지 않은 목표다.
- 실제 작동하는 UI가 최우선이다. 시안은 시안임을 명시하고 실제 앱 화면처럼 주장하지 않는다.

## 2026-12-09 개발 방식 추가
- 사용자가 편집 테스트를 이전 세션에서 수행했다고 알렸으며, 재시험을 요구하지 않고 UI 개편으로 바로 진행하도록 지시했다. 세부 결과/로그는 이 세션에 전달되지 않았으므로 기능별 통과를 새로 기록하지 않는다.
- 큰 범위의 기능을 함께 구현하여 배포하고, 실제 사용 중 발견된 오류를 후속 수정하는 방식을 우선한다. 안전한 정적 검사와 복구 가능한 커밋은 계속 유지한다.
- 매 작업 단위마다 DEVLOG.md에 날짜, 요청, 변경 파일, 확인한 검사, 미검증 사항, 다음 과제와 복구 기준을 누적 기록한다. 채팅 이동 시 HANDOVER.md와 DEVLOG.md부터 읽는다.


## GitHub Launcher 1.0 (2026-12-09)
- 별도 고정 노트북 launcher.py 추가. 기존 main/notebook.py Alpha.1 및 Drive 데이터는 변경하지 않음. 기존 Mirror도 복구/대체 진입점으로 유지.
- molab에서 launcher.py를 처음 한 번 가져와 실행. GPU 선택 및 Drive 인증 후 '최신 코드 실행 / 갱신' 버튼 사용. 버전 확인은 GitHub main의 notebook.py blob SHA를 비교하며 새로고침/자동 실행하지 않는다. 동일 SHA는 실행 유지. 이전 버전 복구는 현재 커널에 보관한 직전 소스를 사용.
- GitHub contents API에서 지정한 공개 파일만 조회, 크기·경로·base64·Git blob SHA·Python 구문 검사 후 명시적 클릭에서 import. SHA 검사는 전송 무결성 확인이지 코드 신뢰성/서명 검증은 아님. 저장소 관리권한 보호 필요.
- 인증 셀은 별도이며 현재 커널 sys에 Drive 객체를 재사용한다. app.embed(defs={'fs': drive_fs})로 기존 인증 셀을 건너뛴다. 커널/서버 재시작 후 영구 인증 유지 기능은 아님.
- 실제 코드 갱신은 Manager 초기화를 동반하므로 GPU 모델 재로딩과 입력 상태 초기화 가능. 기존 로컬 가중치 및 Drive 파일은 삭제하지 않음. 설치·생성·저장 스레드가 동작 중이면 차단. import/검증 오류는 현재 실행 변경 전 거부. embed 실패 시 이전 버전 수동 복구 필요.
- 검사: 로컬 Python compile 성공, 실제 ReleaseLoader 클래스 추출 및 모의 HTTP/import 테스트 통과(정상/동일 SHA/새 버전/복구/작업 중 차단/해시 오류/경로 오류/문법 오류/import 실패). marimo 미설치로 실제 marimo 실행/이벤트/Drive/GPU 테스트는 미실시. 기존 Drive 로더 원본은 검색에서 발견하지 못함. marimo 공식 App.embed 문서 https://docs.marimo.io/api/app/ 참조.
- 다음: molab에서 최초 실행, 동일 버전 재실행, 새 코드 반영과 인증 프롬프트 여부 확인. 실제 GPU 작업 중 갱신 차단/모델 유지 여부 확인 후 UI 개발 재개.


## 2026-12-09 · Drive 실행 방식 복귀 결정 (최신 지침)
- 사용자 실환경에서 embed.1 진단 버튼의 클릭 수가 증가하지 않음. 코드 다운로드/인증/화면 출력은 성공했으나 삽입 UI 이벤트 전달 실패. 정확한 내부 원인은 확정되지 않음. 사용자가 Google Drive 실행 방식으로 돌아가고 GitHub는 주기적인 코드 스냅샷과 상태/인수인계 기록으로 사용하라고 지시.
- 실패한 launcher 경로와 실험 커밋은 이력 보존만 하고 권장 실행 경로에서 제외. main/notebook.py는 실험 직전 v1.6 Alpha.1 blob 9387e17b4713c9fcc77163742c7847fc8944ed67로 정확히 복원. 이는 UI 개발 스냅샷이며 실제 생성 성공이 확인된 버전이라는 뜻은 아님. 기존 정상 GitHub 실행 이력은 5023148f3f47adec6f31ed07ef8a94935d1112d6 (v1.5 Beta.1 nav.1).
- 연결된 Drive에서 MusicAI 폴더/직접 자식/config 및 파일명 MusicAI/.py/버전명/휴지통 검색 수행, 과거 실행용 Python 파일을 찾지 못함. GitHub migration blob c0be0e171320cecd4a82df1bde6771ffd08ea42a 직접 확인: 이미 marimo.App 데코레이터 및 app.run()을 사용하는 독립형 노트북. 원래 Drive 실행 스크립트로 간주할 수 없음. Library 제목 검색도 결과 없음. 로컬 컨테이너는 GitHub DNS 실패 및 marimo 미설치 확인.
- 사용자가 제공한 TradeAI 예시의 인증/exec 분리 구조를 참고하되 MusicAI 원래 코드와 로더를 확보하기 전에는 동작한다고 주장하거나 기존 notebook.py를 그대로 exec 배포하지 않는다. Drive의 기존 데이터, 코드 파일, 로그 변경/삭제 없음. 실행용 Drive 배포는 아직 미완료. DRIVE_RECOVERY.md의 원본 확인 단계 참조.
- 앞으로 Drive 실행 코드 수정/배포를 우선하고, 주요 변경 단위마다 GitHub에 실제 소스 스냅샷과 DEVLOG/HANDOVER/TESTS 등 기록을 함께 반영한다. 별도 자동 예약 작업은 설정하지 않음. 인증정보/개인 음원/로그 공개 금지.


## 2026-12-09 · v1.6 Alpha.7 GPU 모델 유지 및 로컬 체크포인트 재사용
- 사용자 요청: 코드 갱신마다 같은 모델을 다운로드/로드하지 말고 실제 다른 모델 선택 때만 기존 GPU 모델 해제. 기존 2번 셀 재실행 방식 유지. Alpha.6 실환경 전체 테스트는 아직 보고되지 않음.
- 원인: Alpha.6 Manager 초기화에서 _old_manager.release() 무조건 호출, prepare에서 release 및 snapshot_download 무조건 호출, 선택 화면 복귀 시 release/가중치 삭제 기본값 True. 실제 재다운로드 바이트/기존 molab 외부 로더 내부 동작은 확인하지 못함.
- 동일 커널에서 살아 있고 로딩 완료 증거가 있으며 모델/LM 및 기존 worker 소스가 동일한 프로세스를 새 Manager로 소유권 이전. 기존 proc 참조 제거와 atexit 콜백 교체, 모델/로그/시간 기록/최신 결과 유지. 초기 stage ready, PID 및 재사용 표시. 설치·생성·저장 중 갱신 차단 유지. 호환성 미확인 살아 있는 프로세스는 종료하지 않고 갱신 오류 안내. WORKER_SOURCE 변경 시 명시적 세션 재시작 필요. 동일 모델 선택은 다운로드/로딩 명령 없이 즉시 ready. 모델 선택 화면으로 이동만 하면 GPU 유지, 실제 다른 모델 요청 때만 release. 가중치 삭제 기본 OFF, 선택했을 때 다른 모델 로딩 성공 후 이전 음악 모델만 삭제. 오류나 커널 종료 시 정리 동작 유지.
- /tmp/MusicAIStudio/checkpoint_manifests_v1에 완료 다운로드 또는 이전 로딩 성공 확인 기반으로 파일 상대경로/크기 목록 기록, 공통 VAE/임베딩/4B LM 및 선택 모델 개별 검증. 이미 기록된 불일치 목록은 인수 시 덮어쓰지 않음. 유효 목록은 HF 호출 생략, 없는/불일치 항목만 snapshot_download. 최초 기록 없는 기존 파일은 로딩된 모델 인수 시 목록 생성하거나 최초 준비 때 HF 캐시 확인 필요. 파일 크기 검증은 전체 내용 해시 검증 아님. 로딩 실패 시 관련 목록 무효화하여 재시도 가능. 서버/커널 변경 시 GPU 모델 유지 불가, 임시 디스크가 삭제되면 파일도 다시 받아야 함. 기존 실제 molab 외부 로더는 변경하지 않음.
- 로컬 py_compile, 내장 AUDIO_SOURCE/WORKER_SOURCE 정확히 동일 및 compile, 65셀/149 반환 이름 명시적 의존 DAG 통과. 실제 경량 echo subprocess로 PID/표준입력 유지, 이전 Manager release 후 생존, 동일 모델 재사용 중 명령/해제 금지, 선택 화면 복귀/호환 불일치 보호, 파일 크기 변경 감지 및 손상 목록 덮어쓰기 방지, 모의 다운로드/모델 로딩으로 다른 모델만 다운로드, 캐시 모델 전환, 명시적 이전 파일 삭제 테스트 통과. 실제 molab GPU/브라우저/다운로드 미검증(로컬 marimo 미설치). 모의 프로세스는 실제 음악 모델 아님.
- Drive 배포 130034 bytes, SHA256 038b66f4a86ecb0dc6467d6df07e79b22e62f8e2fecd6f48e31e58d3da131bf6 확인, 이전 실행 파일 MusicAI_v16_alpha6.py 보존, 새 후보를 MusicAI_Molab_Run.py로 전환, 실행 이름 유일 확인. Drive raw bytes Git blob ca676e2521ee80a308fa14cabecd4e3444f2a8fe 로컬과 일치. GitHub drive/MusicAI_v16_alpha7.py 스냅샷. 실제 테스트: 기존 모델이 GPU에 올라간 상태에서 작업 완료 후 2번 셀만 실행, 재사용 표시 및 동일 PID 확인, 생성 확인. 새 모델을 선택하지 않는 UI 개발에서 GPU worker 소스/프로토콜 및 모델을 유지할 것.


## 2026-12-09 · v1.6 Beta.1 — 추가 모델 통합 전 UI 및 CPU 회귀 검증
- 요청: 추가 AI 음악 모델 통합 전까지 가능한 기능 개발 및 GPU 없이 최대한 직접 테스트. Alpha.7 기준. 신규 모델/가중치 다운로드 및 실제 GPU 사용 없음.
- 선택적 AnyWidget 파형 편집: 드래그, 시작/끝 숫자 입력, 전체 선택, 구간 재생/정지, 재생 커서, 명시적 적용. 기존 슬라이더 유지. AnyWidget이 없거나 준비 실패 시 기본 UI 안내. 브라우저 미리듣기 WAV를 base64로 전달하므로 30MB 이하 및 명시적 활성화; molab 통신/재마운트는 미검증. 공통 플레이어는 편집 A/B, Drive 미리듣기, 결과 선택을 독립 상태에 연결. 메뉴 이동 중 실제 재생 지속 여부는 미검증.
- 생성 프리셋 최대100개, 같은 모델 설정 적용, 입력 값 전체 검증 및 이름 중복 거부, Drive config/generation_presets_v1.json 저장. 사용자 설정에 시스템/밝은 카드/어두운 카드 추가(호스트 molab 전체 테마 변경 아님). 이전 설정 파일 호환. 로컬 결과 파일이 없을 때 Drive 저장본을 별도 로컬 파일로 복원하여 편집/공통 플레이어에 이용; 기존 보관 기록 자체 및 수동 저장 버튼의 자동 복구는 미구현. Drive 조회 캐시 및 작업 준비 중 실행 차단 강화. PID 표시 및 동일 모델 준비 경로에서 기존 로그 유지. AUDIO_SOURCE 및 WORKER_SOURCE 완전 동일, prepare/adopt_worker/release/switch/job 및 주요 설정/저장 함수 AST 동일. 기존 GPU 프로세스 승계 구조 보존.
- 실제 CPU 회귀 검사: tests/test_musicai_cpu.py의 14개 unittest 모두 통과. 75셀/166 반환 이름 의존 그래프, 초기 대기/준비 상태에서 실제 Python 셀의 모의 UI 실행(초기 인증/Manager 셀 제외), 5종 CPU 편집, 5종 AI 편집 전처리 및 가짜 출력으로 원본 보존, 프리셋 검증/왕복, 이름 지정 저장/보관/복원, 분류/테마, 실제 경량 subprocess 인수, 공통 플레이어/파형 적용 콜백, CPU 작업 스레드, 목록 캐시, 실제 worker IPC + 가짜 ACE-Step 모델로 2배치 4곡 생성/저장/시드/오류 처리, 실제 오디오 CLI. 실제 Chromium+Playwright에서 배포 소스의 JS 추출 후 모의 AnyWidget 모델을 연결해 WAV 재생, 드래그, commit, 커서, 구간 종료, 범위 검사, HTML 이스케이프 및 정리 통과(tests/test_musicai_wave_browser.py). 초기 테스트의 예상 셀 수 및 로컬 Python symlink 환경 오류는 테스트 코드 수정 후 재검사 통과. marimo==0.25.2 및 anywidget 설치 시도 실패(배포 환경에서 해당 패키지 제공되지 않음), 실제 marimo 반응성/AnyWidget 연결/실제 Drive 음원 저장/실제 GPU 모델은 미검증. 공식 marimo anywidget/state/config 문서 참고. 테스트는 합성 음원/임시 디렉터리만 사용. 테스트 실행: python tests/test_musicai_cpu.py drive/MusicAI_v16_beta1.py drive/MusicAI_v16_alpha7.py ; python tests/test_musicai_wave_browser.py drive/MusicAI_v16_beta1.py . CPU 테스트 의존 numpy/scipy/soundfile, 브라우저 테스트 playwright 및 Chromium.
- Drive 배포 파일 151597 bytes SHA256 db21eac95c4c75626b16b68b1ce8639349639226e1253b9a68eff146055d5605, Git blob a00375b39b320572d423b42a7a55e819d4698db9 일치. 기존 실행 파일 MusicAI_v16_alpha7.py로 보존, 새 파일 MusicAI_Molab_Run.py로 변경 및 폴더 목록 재확인. 테스트 파일은 Drive MusicAI/tests_beta1에도 저장, GitHub blob 각각 99d481a99401d82ec184457c92bca4e4ea2de7db, 4197bfefd01758eb3e8aa2b7f375a1ece715a11e. 실행 중 작업 종료 후 기존 2번 셀만 재실행. 다음 단계는 실제 molab에서 통합 확인, 이후 신규 모델 통합. Beta 표기는 개발 단계이며 실환경 검증 완료 또는 완전한 전체 테마/플레이어 보장을 의미하지 않음.


## 2026-12-10 · v1.6 Beta.2 — 독립 커스텀 UI 첫 통합 배포
- 사용자 요청: 기존 marimo 기본 UI를 전면적으로 개선하고 프론트엔드를 새로 작성. Beta.1의 Manager 및 AUDIO_SOURCE/WORKER_SOURCE, 생성/편집 수집기와 기존 모델 로딩/승계 로직을 보존. 새 StudioBridge는 기존 Manager API를 호출하는 UI 어댑터이며 새 모델 준비/종료/다운로드 기능 없음. 기존 2번 셀/Drive 인증 구조 유지.
- 기존 화면을 기본값으로 두고 모델 준비 후 '새 MusicAI Studio UI (Beta.2 · 실험)' 체크박스로 전환. 독립 HTML/CSS/JS AnyWidget, 외부 CDN이나 별도 웹 서버 없음. 5개 화면, 반응형 사이드바, 생성 폼·프리셋, 파형 드래그/선택 구간 재생/숫자 입력, A/B 트랙 및 CPU/AI 편집 요청, Drive 목록·검색/필터·태그/즐겨찾기, 결과 보관함·이름 저장/원본 다운로드, 테마/강조색/밀도, 공통 플레이어 구현. 새 UI 안에서 메뉴 전환 시 입력과 재생 유지. 기존 UI와 새 UI의 폼·선택 상태는 별도이며 체크박스 전환 시 새 화면 초안 및 재생 상태 초기화 가능. 모델 변경은 기존 UI에서 수행. 원본 다운로드 30MB, 직접 업로드 20MB, 미리듣기 30MB 한도(AnyWidget base64 전송); 더 큰 파일은 기존 UI 사용. 새 결과 보관함은 최근 100작업, Drive 목록은 명시적 갱신 필요. 아직 완전한 기능/성능 동등성 및 실제 molab 연결 검증 완료 아님. 요청 순번 중복 방지, 작업 중 차단, 응답 지연 시 상태 확인 전 새 작업 차단. 원본 경로는 기존 결과/조회한 라이브러리로 제한.
- 실제 검사: Python 컴파일, node --check, 79셀/170개 명시적 반환 정의 DAG 및 구 Beta.1의 Manager/embedded engine 및 수집 함수 보존 검사. 기존 CPU 회귀 테스트 14/14 통과. Chromium/Playwright에서 실제 배포 JS와 실제 Python 어댑터를 연결하되 AnyWidget 모델 및 Drive/AI 생성은 모의 처리. 실제 WAV 재생·화면 전환 중 재생 지속, 입력 유지, 테마, 생성 요청, 프리셋, 이름 이스케이프, 파형 드래그·구간 종료, 실제 CPU 자르기 2초 출력, 이름 저장 및 원본 다운로드 바이트 확인, 업로드/태그, 390px 화면 가로 넘침 검사, 중복/작업 중/잘못된 경로 차단, 정리 통과. 초기 테스트의 기존 셀 인자/Playwright wait_for_function 호출 오류 수정 후 재실행 통과. 실제 molab marimo/AnyWidget 통신·GPU·Drive 음원 작업은 미검증. CPU 테스트: python tests/test_musicai_cpu_beta2.py drive/MusicAI_v16_beta2.py drive/MusicAI_v16_beta1.py ; 브라우저: python tests/test_musicai_studio_browser.py drive/MusicAI_v16_beta2.py drive/MusicAI_v16_beta1.py . 실제 GPU 사용/가중치 다운로드 없음.
- 배포 파일 201822 bytes SHA256 51dcd17007a7875f14af1db1b255642ba69b8a35f24ef8281d8d45a233c21736, Git blob 2058d68794754ca9cccfaf555544ab0dabae1020. Drive의 Beta.1 실행 파일을 MusicAI_v16_beta1.py로 보존, 검증된 Beta.2를 MusicAI_Molab_Run.py로 이름 전환, 목록 재확인. 테스트 파일은 Drive tests_beta2 및 GitHub tests/에 저장. 작업 종료 후 2번 셀 재실행, 모델 준비 상태에서 새 UI 체크. 통신 문제 시 체크 해제. GPU 승계 로직 유지되나 실제 커널 승계는 미검증. 다음은 새 UI 실제 molab 통합 테스트와 UX 개선, 기능 동등성 점검 후 추가 모델 통합.


## 2026-12-10 · v1.6 Beta.3 — Suno 기반 디자인 및 전체화면 레이아웃
- 사용자 보고: 새 UI 전체화면에서 하단이 잘림. VoltAgent/awesome-design-md의 디자인 문서 중 하나를 적용하여 재디자인 요청. 해당 README 및 design-md/suno/DESIGN.md 원문(공개 blob a1907ea8da8641a9e6da5d0ec968c69b8add36ff)을 읽고 Suno 분석을 선택. MusicAI 전용 DESIGN.md에 출처 및 변형 규칙 기록. 상용 폰트·브랜드 로고·외부 미디어는 사용하지 않음.
- 새 UI의 CSS 전면 교체: #101012 canvas, #19191b/#252529 표면, #f7f4ef 기본 액션, 9999px pill 버튼 및 활성 메뉴, 생성 버튼만 분홍-주황 그라데이션(가독성을 위해 어두운 톤), 20px 패널, 세리프 제목(Georgia 대체), 4/8/12/16/20/24px 간격, 프롬프트 패널과 곡 썸네일 재구성. 밝은 테마·사용자 강조색 유지. 기존 system 테마는 브라우저 설정에 따름.
- 기존 root overflow:hidden + body 최소 높이 구조를 viewport 제한 grid로 교체하고 중앙 main과 nav에 min-height:0/overflow:auto 적용. 헤더/플레이어를 별도 grid 행으로 보존. 스튜디오 자체 Fullscreen API 버튼, 실패 시 안내 및 내부 스크롤 유지, 좁은 화면/짧은 높이 대응, 메뉴 전환 시 중앙 스크롤 초기화. 새 UI 체크박스 기본값 True, 끄면 기존 화면. AnyWidget Python 초기화 실패 시 기존 UI 유지. 호스트 전체화면에서의 실제 동작, iframe의 fullscreen 허용 여부는 미검증.
- 실제 로컬 검사: Python compile 및 node --check 성공, 79셀/170개 정의, Manager/StudioBridge AST 완전 동일. 기존 AUDIO_SOURCE/WORKER_SOURCE 및 주요 수집기 보존 검사 포함 CPU unittest 14/14 통과. 실제 Chromium+모의 AnyWidget/Drive/AI 생성 + 실제 Python adapter 통합 테스트 통과. 1320x900에서 실제 Fullscreen API 진입/종료, 1024x600, 390x844, 667x375에서 root/footer 위치, 내부 스크롤 및 생성 버튼 접근, 가로 넘침 검사; 기존 UI 기능 회귀 및 실제 CPU 편집/저장 검사. 첫 테스트 확장 스크립트에서 들여쓰기 기준 문자열 불일치 수정 후 통과. GPU 사용/모델 다운로드 없음. 실제 molab 브라우저 통신은 미검증. 테스트 실행: python tests/test_musicai_cpu_beta2.py drive/MusicAI_v16_beta3.py drive/MusicAI_v16_beta2.py ; python tests/test_musicai_studio_beta3_browser.py drive/MusicAI_v16_beta3.py drive/MusicAI_v16_beta2.py .
- Drive 배포 205495 bytes SHA256 e135000858faed15af88889a286bd22df0a3b15035cf04c3c6b7f2687be22adf, Git blob c3839904a7d274b45e55b0e93d408149874c4af7. 기존 Beta.2를 MusicAI_v16_beta2.py로 보존, 새 파일을 MusicAI_Molab_Run.py로 전환, 목록 재확인. 새 브라우저 테스트도 Drive tests_beta2 및 GitHub tests/에 보존. 기존 2번 셀 재실행(진행 중 작업 종료 후). GPU 승계 코드는 그대로 유지. 신규 모델 통합은 별도 단계.
