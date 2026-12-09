# MusicAI-Studio
AI-powered music generation and editing studio built with marimo and ACE-Step.

## 실행 (molab)

현재 개발 버전: **v1.6 Alpha.1**. 좌측 탐색, 반응형 생성/편집 카드, 작업 공간 테마, Drive 음원 검색/편집 불러오기 구현. 이전 버전의 GitHub Mirror 및 음악 생성 성공은 사용자 확인 완료. 신규 UI의 molab 실환경 검증은 아직 완료되지 않았습니다.

1. [molab](https://molab.marimo.io/) 홈페이지의 새 노트북 메뉴에서 **Mirror from GitHub**를 선택합니다.
2. `https://github.com/SsaengJI17/MusicAI-Studio/blob/main/notebook.py` 를 붙여넣습니다.
3. 서버 기반 실행 환경을 시작하고 GPU를 선택합니다 (WebAssembly 실행은 지원하지 않습니다).
4. Google Drive 인증 셀을 실행하고 기존 MusicAI 폴더가 있는 계정으로 연결합니다. 필요한 경우 molab 패키지 관리자로 gdrive-fsspec을 설치합니다.
5. XL Turbo 또는 XL SFT를 선택하여 모델을 준비합니다.

기존 Drive 코드 로더 3개 셀은 필요하지 않습니다. nav.1은 페이지 새로고침으로 적용 성공을 확인했습니다. 실행 중인 세션의 자동 갱신 및 GPU 유지 여부는 미확인입니다. 작업 중 업데이트를 적용하지 마세요.

## 구성

- `notebook.py`: 독립 실행형 marimo 노트북 (50개 셀)
- `main`: molab 배포용 브랜치
- `develop`: 신규 기능 개발용 브랜치
- `CHANGELOG.md`: 버전 기록
- `ROADMAP.md`: 개발 계획
- `DEVLOG.md`: 세션별 개발 기록, 한계 및 복구 기준
- `tools/check_notebook.py`: Python 문법·내장 스크립트·명시적 셀 그래프 검사 (로컬 개발용; Mirror import 불필요)

## 저장 및 보안

코드는 GitHub, 음원·메타데이터·디버깅 로그는 Google Drive의 기존 MusicAI 폴더에 저장합니다. 모델 가중치와 실행 환경은 molab 임시 저장소에만 설치합니다. 공개 저장소이므로 OAuth 인증 파일, 비밀값, 개인 음원, 실행 결과 및 노트북 세션 출력은 커밋하지 마세요. 인증은 실행 환경에서 직접 진행합니다.

기존 Drive 원본은 변경하지 않았습니다. 이전 단계의 노트북을 유지하면 문제 발생 시 복구할 수 있습니다.

## 현재 기능

연주곡·보컬 생성, 고급 설정, 고정/무작위 시드, 반복 배치, 병렬 Drive 저장, 구간 재생성, 앞뒤 연장, AI 연결, 커버, 크로스페이드, 잘라내기, 루프, 페이드, 피크 정규화. AI 편집 품질과 실제 UI는 검증 대기 상태입니다.

## 개발 인수인계

새 개발 세션은 [AGENTS.md](AGENTS.md), [HANDOVER.md](HANDOVER.md), [ARCHITECTURE.md](ARCHITECTURE.md), [TESTS.md](TESTS.md), [KNOWN_ISSUES.md](KNOWN_ISSUES.md), [ROADMAP.md](ROADMAP.md), [CHANGELOG.md](CHANGELOG.md)와 [DEVLOG.md](DEVLOG.md), 최신 notebook.py를 읽고 시작합니다.


## GitHub Launcher 1.0 (2026-12-09)
- 별도 고정 노트북 launcher.py 추가. 기존 main/notebook.py Alpha.1 및 Drive 데이터는 변경하지 않음. 기존 Mirror도 복구/대체 진입점으로 유지.
- molab에서 launcher.py를 처음 한 번 가져와 실행. GPU 선택 및 Drive 인증 후 '최신 코드 실행 / 갱신' 버튼 사용. 버전 확인은 GitHub main의 notebook.py blob SHA를 비교하며 새로고침/자동 실행하지 않는다. 동일 SHA는 실행 유지. 이전 버전 복구는 현재 커널에 보관한 직전 소스를 사용.
- GitHub contents API에서 지정한 공개 파일만 조회, 크기·경로·base64·Git blob SHA·Python 구문 검사 후 명시적 클릭에서 import. SHA 검사는 전송 무결성 확인이지 코드 신뢰성/서명 검증은 아님. 저장소 관리권한 보호 필요.
- 인증 셀은 별도이며 현재 커널 sys에 Drive 객체를 재사용한다. app.embed(defs={'fs': drive_fs})로 기존 인증 셀을 건너뛴다. 커널/서버 재시작 후 영구 인증 유지 기능은 아님.
- 실제 코드 갱신은 Manager 초기화를 동반하므로 GPU 모델 재로딩과 입력 상태 초기화 가능. 기존 로컬 가중치 및 Drive 파일은 삭제하지 않음. 설치·생성·저장 스레드가 동작 중이면 차단. import/검증 오류는 현재 실행 변경 전 거부. embed 실패 시 이전 버전 수동 복구 필요.
- 검사: 로컬 Python compile 성공, 실제 ReleaseLoader 클래스 추출 및 모의 HTTP/import 테스트 통과(정상/동일 SHA/새 버전/복구/작업 중 차단/해시 오류/경로 오류/문법 오류/import 실패). marimo 미설치로 실제 marimo 실행/이벤트/Drive/GPU 테스트는 미실시. 기존 Drive 로더 원본은 검색에서 발견하지 못함. marimo 공식 App.embed 문서 https://docs.marimo.io/api/app/ 참조.
- 다음: molab에서 최초 실행, 동일 버전 재실행, 새 코드 반영과 인증 프롬프트 여부 확인. 실제 GPU 작업 중 갱신 차단/모델 유지 여부 확인 후 UI 개발 재개.
