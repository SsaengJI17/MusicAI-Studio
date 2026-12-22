# MusicAI Studio — 개발 인수인계

## 현재 기준점 (2026-12-09)
- 최신 결정: Drive 실행 방식으로 복귀. 원래 실행 파일 복구 미완료. GitHub는 코드 스냅샷/상태 기록용. 아래 과거 배포 설명보다 [DRIVE_RECOVERY.md](DRIVE_RECOVERY.md) 및 문서 마지막의 최신 복귀 결정 우선.
- v1.6 Alpha.1 UI 개편. 배포 진입점 main/notebook.py, 개발 develop.
- 현재 notebook.py Git blob: 9387e17b4713c9fcc77163742c7847fc8944ed67. develop 소스 최종 커밋 95ab4881d33a4f6e730cabb5acf97fdcadacbe34. main 배포 여부 및 최신 커밋은 실제 Git ref에서 확인한다.
- 50개 marimo 셀. 기존 v1.5 Beta.1 nav.1의 AUDIO_SOURCE, WORKER_SOURCE, collect_settings, collect_edit를 그대로 보존했다.
- 사용자 지시: 기존 편집 테스트를 수행한 상태로 넘어왔으므로 재시험을 선행하지 않고 UI 개선부터 진행한다. 세부 성공/실패 항목은 이 세션에서 받지 않았다. 여러 기능 묶음 배포 후 실제 사용 중 사후 수정. 채팅 이동에 대비해 기록을 자세히 남긴다.
- 새 UI: full-width, 좌측 탐색(음악 생성/편집/라이브러리/설정), 반응형 카드, 생성 3단계 및 70:30 지향 배치, 타임라인 A/B 파형, 선택 시간/길이, 자동/다크/라이트 작업 공간, Drive 목록 검색 및 선택 음원을 A로 불러오기. 하단 결과 플레이어는 페이지 탐색 셀과 독립.
- 검증: GitHub 원문 및 수정본 조회, 명시적 셀 반환/인자 그래프 검사 50개 셀·108개 반환 이름·254개 인자 참조, 중복/미해결/순환 없음. 내장 엔진 및 설정 수집 함수 동일. 로컬 컨테이너는 GitHub DNS 연결 실패 및 marimo 미설치로 Python compile, 실제 marimo lint/브라우저/GPU/Drive 테스트 미실시. 이 한계를 성공으로 기록하지 않는다.
- DEVLOG.md와 TESTS.md를 반드시 읽는다.

## 다음 개발
1. Alpha.1을 실제 molab에서 사용하며 화면 표시/동작 문제를 사후 수정. 특히 HTML 내 위젯 이벤트 전달, 화면 폭, 모드 전환 후 상태 유지, 테마 대비, Drive ls 경로 형식, A 불러오기, 재생 지속을 확인.
2. v1.6 후속: 선택 가능한 파형 자체 및 재생 위치 동기화, 전체/구간 재생, 더 안정적인 공통 플레이어, 작업별 관련 설정만 표시, 커버/리믹스 및 추가 CPU 처리.
3. 라이브러리 전체 세션 이력, 저장된 메타데이터/태그/즐겨찾기/프리셋은 후속. 현재 최근 작업 결과와 Drive 파일명 검색만 제공.
4. native widget 조합 및 자체 HTML/CSS 레이아웃 기반이다. 완전한 독립 프런트엔드, AnyWidget 연동은 아직 미구현. 실제 molab 확인 전 기존 엔진을 다시 쓰지 않는다.

## 이전 안정 기준 및 복구
- v1.5 Beta.1 · nav.1 main 커밋 5023148f3f47adec6f31ed07ef8a94935d1112d6, notebook.py blob 504ace06f660340d7349b84b935e9bce6d5b042a. nav.1 배포 커밋 15280285e49865d8434f387e3381ca34b30f52c3.
- main의 이전 커밋에서 notebook.py 복구 가능. 원본 음원 및 Drive 데이터는 삭제하지 않는다. 생성/저장/설치 중 업데이트 금지.
- 아래는 이전 인수인계 내용이며 현재 버전 설명과 충돌 시 위 최신 기준 및 실제 코드를 우선한다.


## 현재 기준점
- 배포: v1.5 Beta.1 · nav.1, main/notebook.py.
- 현재 코드 Git blob SHA: 504ace06f660340d7349b84b935e9bce6d5b042a (main 확인 기준). nav.1 배포 커밋: 15280285e49865d8434f387e3381ca34b30f52c3.
- 41개 marimo 셀의 단일 노트북. GitHub Mirror 연결 후 실제 몰랩 실행 및 음악 생성에 성공했다고 사용자가 보고했다. 이후 이전/다음 버튼 수정 후 사용자가 새로고침으로 적용되는 것을 확인했다.
- 사용자는 아직 v1.5 편집 전체 통합 테스트를 하지 않았다. 최신 UI에 불만족하며 향후 전면 개편을 원한다. 실제 GPU 편집과 병렬 저장 성능은 미확인.
- 이번 인수인계는 문서 정리이며 음악 엔진을 변경하지 않는다.

## 목표 및 사용 맥락
YouTube 영상(약 15~40분)용 BGM 제작을 위해 여러 짧은 음악을 대량 생성하고 편집·조합하는 도구. 연주곡 중심이지만 보컬, 가사, 커버, 리믹스, 구간 재생성, 연장, 연결, 루프, 효과음까지 확장 예정. 무한 음악은 제외한다.

## 환경
과거 사용자 실행 환경: molab RTX PRO 6000 Blackwell 96GB, 기본 Python 3.13.11, marimo 0.25.2. 현재 세션의 버전/하드웨어는 다시 확인할 것. ACE-Step은 uv로 별도 Python 3.12 환경을 사용한다. 4B LM과 선택 음악 모델을 GPU에 상주시킨다. Google Drive 인증은 gdrive-fsspec을 사용한다.

## 시작 및 배포
1. molab에서 Mirror from GitHub → https://github.com/SsaengJI17/MusicAI-Studio/blob/main/notebook.py
2. GPU 서버 시작, 기존 MusicAI 폴더가 있는 Drive 계정 인증.
3. XL Turbo 또는 XL SFT 선택. 준비/다운로드/모델 로딩 후 생성 및 편집.
4. 코드 수정은 develop에서 검사한 후 main 배포. 작업이 끝난 뒤 molab 페이지 새로고침; 이번 nav.1 업데이트는 사용자가 적용 성공을 보고했다. 항상 자동 실행 갱신 또는 GPU 유지가 보장된 것은 아니다.
5. 기존 Drive 코드 로더 3셀은 더 이상 사용하지 않는다. 기존 Drive 코드는 백업으로 남아 있다.

## 다음 작업 우선순위
1. v1.5 Beta.2: 실제 편집 탭에서 원본 업로드/Drive 경로/최근 결과 불러오기, 파형·구간 선택, CPU 편집, AI 편집을 통합 검증. 실패 시 Drive 로그와 실제 설치 API를 확인하여 수정. TESTS.md에 테스트 기준 수록.
2. v1.6: 커버·리믹스 및 고급 후처리 보완과 UI 전면 개편. 먼저 엔진과 UI의 결합을 낮추고 molab에서 자체 스타일/커스텀 컴포넌트 호환성을 작은 프로토타입으로 확인한다. 기존 기능, 상태와 모델 상주를 보존한다. AGENTS.md의 UI 요구사항을 따른다.
3. v1.7~v2.0: ROADMAP.md 참조. 후보 모델은 실제 지원과 라이선스 확인 후 통합.
사용자가 여러 기능을 묶어 진행하기를 선호하므로 검증 가능한 큰 작업 단위로 진행하되, 미검증 편집 기능을 완료로 간주하지 않는다.

## 과거 성능 참고 (사용자 실험 기록, 새 벤치마크 아님)
120초 2곡 생성: Turbo 8단계 warm 약 20.3~36.9초, Drive 저장 7.4~14.9초. SFT 50단계 warm 순수 생성 약 52.4초, 저장 25.8초; SFT 100단계 warm 약 69.6초, 저장 31.5초. 이전 버전의 수치이며 현재 병렬 처리 벤치마크는 아님. 사용자 청취 결과 SFT 고단계 오케스트라 음악은 BGM에 활용 가능했지만 Suno보다 품질이 낮고 원치 않는 합창이 섞인 적이 있다.

## 복구
main의 이전 Git 커밋에서 notebook.py 복구 가능. migration 당시 소스 blob c0be0e171320cecd4a82df1bde6771ffd08ea42a; Drive에 기존 v1.5 Beta.1과 v1.4 Beta.2 소스도 보존. 실제 음원·로그는 삭제하지 않는다.


## 임시 Mirror 실험 (banana.1)
실험 종료: 사용자는 새로고침해야 변경이 적용된다고 보고했다. 임시 셀은 제거되었으며 총 50셀로 복원했다. 커널 유지 여부는 미확인. DEVLOG.md 참조. 기존 안정 notebook blob 9387e17b4713c9fcc77163742c7847fc8944ed67.


## 2026-12-09 · Mirror 관찰 및 GPU 준비 실패
- 사용자 보고: banana.1 배포 후 현재 열린 molab 화면은 즉시 바뀌지 않음. 새로고침 없는 자동 반영 미관찰; 갱신 지연 가능성 및 커널 유지 여부는 미확인.
- Drive 최신 setup_error 3개(17:27:16/24/30 KST)를 직접 읽음. v1.6 Alpha.1, GPU 확인 단계에서 `FileNotFoundError: [Errno 2] No such file or directory: 'nvidia-smi'`. 모델 로딩 전 실패. Drive 로그 저장은 성공.
- 같은 날 15:51 KST 이전 성공 로그에는 NVIDIA RTX PRO 6000 Blackwell 및 CUDA 감지 기록이 있음. 현재 CPU 서버 또는 명령어/드라이버 경로 문제 가능성; 실제 GPU 할당 상태 미확인. GPU 환경 선택 및 nvidia-smi 재확인 권장. UI/엔진 수정은 하지 않음. 원본 로그와 개인 식별정보는 공개하지 않음.


## 2026-12-09 · Mirror 실험 종료
- 사용자 실환경 보고: 새로고침해야 GitHub 변경이 적용됨. 기존 Drive 로더는 실행 버튼만으로 갱신 가능했다는 사용자 평가. 커널 ID 비교 및 GPU 유지 여부는 미확인.
- banana.1 임시 셀 제거. notebook.py를 실험 직전 Alpha.1 소스와 정확히 동일하게 복원. 인증/엔진/UI 변경 없음.
- 후속 후보: GitHub를 코드 원본으로 유지하고, 기존 Drive 로더처럼 molab 고정 노트북에서 명시적 실행 버튼으로 신뢰된 저장소의 최신 버전을 가져오는 방식 검토. 기존 로더 구조 및 marimo embed 호환성 확인 필요. Drive 인증 재사용, 모델/작업 상태 보존은 별도 검증 과제. 현재 미구현.


## GitHub Launcher 1.0 (2026-12-09)
- 별도 고정 노트북 launcher.py 추가. 기존 main/notebook.py Alpha.1 및 Drive 데이터는 변경하지 않음. 기존 Mirror도 복구/대체 진입점으로 유지.
- molab에서 launcher.py를 처음 한 번 가져와 실행. GPU 선택 및 Drive 인증 후 '최신 코드 실행 / 갱신' 버튼 사용. 버전 확인은 GitHub main의 notebook.py blob SHA를 비교하며 새로고침/자동 실행하지 않는다. 동일 SHA는 실행 유지. 이전 버전 복구는 현재 커널에 보관한 직전 소스를 사용.
- GitHub contents API에서 지정한 공개 파일만 조회, 크기·경로·base64·Git blob SHA·Python 구문 검사 후 명시적 클릭에서 import. SHA 검사는 전송 무결성 확인이지 코드 신뢰성/서명 검증은 아님. 저장소 관리권한 보호 필요.
- 인증 셀은 별도이며 현재 커널 sys에 Drive 객체를 재사용한다. app.embed(defs={'fs': drive_fs})로 기존 인증 셀을 건너뛴다. 커널/서버 재시작 후 영구 인증 유지 기능은 아님.
- 실제 코드 갱신은 Manager 초기화를 동반하므로 GPU 모델 재로딩과 입력 상태 초기화 가능. 기존 로컬 가중치 및 Drive 파일은 삭제하지 않음. 설치·생성·저장 스레드가 동작 중이면 차단. import/검증 오류는 현재 실행 변경 전 거부. embed 실패 시 이전 버전 수동 복구 필요.
- 검사: 로컬 Python compile 성공, 실제 ReleaseLoader 클래스 추출 및 모의 HTTP/import 테스트 통과(정상/동일 SHA/새 버전/복구/작업 중 차단/해시 오류/경로 오류/문법 오류/import 실패). marimo 미설치로 실제 marimo 실행/이벤트/Drive/GPU 테스트는 미실시. 기존 Drive 로더 원본은 검색에서 발견하지 못함. marimo 공식 App.embed 문서 https://docs.marimo.io/api/app/ 참조.
- 다음: molab에서 최초 실행, 동일 버전 재실행, 새 코드 반영과 인증 프롬프트 여부 확인. 실제 GPU 작업 중 갱신 차단/모델 유지 여부 확인 후 UI 개발 재개.

- 동일 SHA는 정상 삽입 완료 상태에서만 재실행을 생략한다. 초기 삽입 실패 후에는 같은 SHA로 재시도 가능하고 직전 복구 버전은 보존된다. 이 경로도 모의 테스트 통과. 최종 launcher.py Git blob 575a420f62c0f924e9eb80ab027341bec46292e7.


## 2026-12-09 · Launcher Mirror 경로 문제
- 사용자 화면에서 주소 및 노트북 이름은 launcher.py이나 실제 최상단 인증 셀/Manager 코드는 root notebook.py와 일치. GitHub main의 launcher.py와 notebook.py는 서로 다른 정상 blob임을 직접 확인. molab이 같은 디렉터리의 notebook.py를 선택하는지 등 정확한 내부 원인은 미확인.
- 우회 실험으로 launcher/notebook.py에 launcher.py와 동일한 blob을 배치. 이 경로의 Mirror 동작은 미검증. 기존 root launcher.py 및 root notebook.py 유지. 대안: 개인 molab 노트북에서 검증된 launcher 파일을 notebook.py로 직접 업로드/교체. 인증정보는 코드/공개 로그에 기록하지 않음.


## 2026-12-09 · Alpha.1 Launcher 인증 셀 호환 수정
- 사용자 실환경: 전용 launcher/notebook.py 경로에서 버튼 정상 표시, 실행 버튼 클릭 후 IncompleteRefsError (Missing GoogleDriveFileSystem, Provided fs). 원인은 인증 셀이 fs 외에 공개 import 이름도 정의하는 점. marimo 공식 App.embed 문서와 셀 로컬 이름 규칙 확인 (https://docs.marimo.io/api/app/ , https://docs.marimo.io/guides/understanding_errors/multiple_definitions/).
- root notebook.py 인증 셀의 GoogleDriveFileSystem import를 _DriveFS로 변경해 셀 로컬 처리, 외부 정의는 fs만 남도록 수정. 기존 런처의 embed(defs={'fs': drive_fs}) 그대로 사용. 사용자에게 페이지 새로고침 없이 기존 런처 실행/갱신 버튼 재시도 안내. 엔진/UI/Drive 설정 및 두 런처 파일 변경 없음.
- 사용자 제공 기존 TradeAI 로더 구조: 1번 셀에서 fs 인증, 2번 셀에서 Drive 파일 bytes 읽기 및 SHA256 표시 후 exec(compile(source,path,'exec'), {'__name__':'__main__','__file__':path,'fs':fs}). 필요시 2번만 재실행. 현재 MusicAI는 marimo App 파일이므로 직접 exec 대신 embed로 UI와 반응성 유지. 인증 분리 목표는 동일.
- 검사: 원본 대비 인증 셀의 지정 치환 외 전체 문자열 동일, GitHub readback 확인 예정. 로컬 marimo 미설치로 실제 embed/재인증/모델 실행은 미검증. 버튼 표시는 사용자 확인, 전체 실행 성공으로 기록하지 않음.


## 2026-12-09 · Alpha.1 start.1 (Launcher 모델 시작 진단)
- 사용자 확인: 인증 셀 호환 수정 후 Launcher에서 스튜디오 초기 화면 불러오기 성공, 모델 준비 및 시작 버튼 동작하지 않는다고 보고. Drive 최신 로그 검색 결과 이전 17:27 오류 이후 새 로그 없음. 기존 로그는 준비 종료/refresh 이후에 저장되어 버튼 이벤트 미전달인지 준비 중인지 단정 불가.
- 모델 시작 버튼 on_click에서 직접 begin_prepare 및 set_stage 수행. 기존 별도 셀의 시작 이벤트 처리 제거(중복 방지), 모델 변경 로직 유지. 요청 접수 시 setup_start 로그 및 callback 예외 시 setup_request_error 로그 추가. 초기 선택 UI는 native mo.vstack 사용하고 클릭 횟수 표시. UI 버전 표기 start.1.
- 공식 marimo App.embed 및 interactivity 문서 확인. 실제 molab의 이벤트 전달/상태 갱신은 아직 미검증. 기존 엔진 스크립트 변경 없음, 명시적 셀 인자/반환 그래프에서 중복/누락/순환 없음. Python compile 및 실제 marimo 테스트 미실시. 루트 notebook.py만 기능 수정, 두 launcher 파일 그대로. 업데이트 버튼으로 새 버전 적용 후 선택 모델 준비 및 시작 재시도; 로그/클릭 카운트/준비 상태를 확인. 실패 시 embed 이벤트 전달 자체를 별도로 진단.


## 2026-12-09 · embed.1 이벤트 경로 진단
- 사용자 보고: start.1 이후에도 모델 시작 불가 및 진행 로그 미표시. Drive 검색에서 기존 17:27 오류 이후 새로운 setup_start/setup_error 파일 없음. 이벤트 전달 실패 가능성 높으나 실제 클릭 전달 또는 커널 상태 미확인. 기존 GPU 오류 재발로 단정하지 않음.
- marimo 공식 App.embed 문서 및 GitHub 0.25.2 AppKernelRunner/runtime.py 직접 확인: child context의 UI 이벤트를 부모 런타임에서 전달, 부모에서 app 전역 참조 셀 재실행. embedded runner는 stdout/stderr/stdin=None으로 구성되므로 기존 콘솔 출력이 보이지 않을 수 있음. 현 molab 설치 버전은 아직 미확인.
- root notebook.py에 엔진과 독립적인 임시 버튼/클릭 카운트, marimo 버전 및 nvidia-smi 경로 표시 2셀 추가(기존 50셀 그대로). 기존 launcher에서 새로고침 없이 갱신 후 부모 버전 확인 및 자식 테스트 버튼 비교. GPU 설치 테스트는 버튼 전달 확인 이후에만 진행.
- 별도 launcher/simple/notebook.py 추가: 사용자 기존 수동 2셀 방식에 가깝게 인증 고정, 일반 셀에서 다운로드·검증·import한 전역 studio_app을 다음 셀에서 embed. 버튼 콜백 안의 동적 import 및 state 기반 앱 교체를 제거한 대안. 업데이트는 다운로드 셀만 수동 재실행(실제 같은 SHA도 재실행 가능하므로 작업 중 금지). 런처 자체 native 테스트 버튼 포함. 기존 런처/스튜디오 엔진 유지. 이 대안도 embed 자체의 문제가 있으면 동일하게 실패할 수 있음.
- 간소화 런처 Python py_compile 성공, 로컬 Git blob de148f9876f50569ea7f33cd004c57d68aa4de12 일치 확인. root 진단 추가분 외 변경 없음. marimo 미설치 및 GitHub DNS 연결 불가로 실제 런타임 실행/모델 테스트 미실시. 원인 확인 전 추가 엔진 수정하지 않음. 정상적인 작업이 필요하면 root notebook.py 직접 Mirror 실행(기존 재인증 문제 남음).


## 2026-12-09 · Drive 실행 방식 복귀 결정 (최신 지침)
- 사용자 실환경에서 embed.1 진단 버튼의 클릭 수가 증가하지 않음. 코드 다운로드/인증/화면 출력은 성공했으나 삽입 UI 이벤트 전달 실패. 정확한 내부 원인은 확정되지 않음. 사용자가 Google Drive 실행 방식으로 돌아가고 GitHub는 주기적인 코드 스냅샷과 상태/인수인계 기록으로 사용하라고 지시.
- 실패한 launcher 경로와 실험 커밋은 이력 보존만 하고 권장 실행 경로에서 제외. main/notebook.py는 실험 직전 v1.6 Alpha.1 blob 9387e17b4713c9fcc77163742c7847fc8944ed67로 정확히 복원. 이는 UI 개발 스냅샷이며 실제 생성 성공이 확인된 버전이라는 뜻은 아님. 기존 정상 GitHub 실행 이력은 5023148f3f47adec6f31ed07ef8a94935d1112d6 (v1.5 Beta.1 nav.1).
- 연결된 Drive에서 MusicAI 폴더/직접 자식/config 및 파일명 MusicAI/.py/버전명/휴지통 검색 수행, 과거 실행용 Python 파일을 찾지 못함. GitHub migration blob c0be0e171320cecd4a82df1bde6771ffd08ea42a 직접 확인: 이미 marimo.App 데코레이터 및 app.run()을 사용하는 독립형 노트북. 원래 Drive 실행 스크립트로 간주할 수 없음. Library 제목 검색도 결과 없음. 로컬 컨테이너는 GitHub DNS 실패 및 marimo 미설치 확인.
- 사용자가 제공한 TradeAI 예시의 인증/exec 분리 구조를 참고하되 MusicAI 원래 코드와 로더를 확보하기 전에는 동작한다고 주장하거나 기존 notebook.py를 그대로 exec 배포하지 않는다. Drive의 기존 데이터, 코드 파일, 로그 변경/삭제 없음. 실행용 Drive 배포는 아직 미완료. DRIVE_RECOVERY.md의 원본 확인 단계 참조.
- 앞으로 Drive 실행 코드 수정/배포를 우선하고, 주요 변경 단위마다 GitHub에 실제 소스 스냅샷과 DEVLOG/HANDOVER/TESTS 등 기록을 함께 반영한다. 별도 자동 예약 작업은 설정하지 않음. 인증정보/개인 음원/로그 공개 금지.


## 2026-12-09 · Drive 원본 발견 (앞선 미발견 기록 정정)
- 일반 Drive search에서는 text/x-python 파일이 누락됐으나 MusicAI 폴더 list_folder_page에서 실행용 MusicAI_Molab_Run.py 및 13개 과거 버전/배포 테스트 파일을 확인. 원본 실행용 및 MusicAI_v15_beta1.py를 실제 로컬 파일로 확보하고 읽음. 두 파일 모두 79,291 bytes, SHA256 7e5573c90a6899c4f73cc2884c2ba3dd56640f3f52d5d633e794d11e013450e0, v1.5 Beta.1, 41셀. Python compile 성공. deployment_v02.py 역시 5셀 및 compile 성공.
- 중요 정정: 원래 MusicAI Drive 소스도 marimo.App/@app.cell/app.run() 구조이다. fs=None 셀에 외부에서 인증 객체를 공급하는 형태이며 deployment_v02.py도 동일한 구조에 버튼 클릭 카운트가 있다. 따라서 기존 MusicAI가 TradeAI 예시처럼 직접 exec만 했다고 단정할 수 없다. 실제 예전 외부 3셀 로더는 아직 확보하지 못했다. 원본 실행 코드 발견과 실제 로더 복구/실환경 정상작동은 구분할 것.
- Drive 원본은 변경하지 않음. 우선 기존 실행용 파일을 기반으로 예전 외부 로더를 확인하고 복구. Alpha.1 이식은 그 이후 별도 단계.


## 2026-12-09 · 원본 Drive 복구 및 Alpha.1 후보
- 원래 Drive 실행 파일 MusicAI/MusicAI_Molab_Run.py 및 v15_beta1 백업 확인: 동일 79291 bytes, SHA256 7e5573c90a6899c4f73cc2884c2ba3dd56640f3f52d5d633e794d11e013450e0. 로컬에서 두 파일 및 deployment_v02 Python compile 성공. 원본 파일은 수정하지 않음.
- 사용자의 기존 개인 molab MusicAI v2/v1 노트북이 목록에 남아 있음을 확인. 개별 노트북 내부 로더 코드는 아직 조회하지 못함. v2 기존 로더로 v1.5 실행을 먼저 복구하고, 다음에 후보 파일을 선택하여 비교. 개인 노트북 주소는 공개 repo에 기록하지 않음.
- drive/MusicAI_v16_alpha1.py 추가: Alpha.1 notebook.py에서 인증 셀만 원래 Drive 방식 fs=None으로 치환. 나머지 소스 정확히 동일. 명시적 셀 반환/인자 그래프 검사 50셀, 108개 반환 이름, 중복/누락/순환 없음. 후보는 GitHub 스냅샷이며 현재 Drive 실행 파일을 변경하지 않았음. 현재 연결 도구에는 생성한 임의 소스 바이트를 Drive에 직접 업로드할 수 있는 확인된 파일 참조가 없어 별도 배포 필요. 원본 로더로 v1.5 동작 확인 전 기존 실행 파일 교체 금지. 실제 molab 검증 및 후보 Python compile 미실시. GitHub raw 네트워크 DNS 실패와 marimo 미설치 로컬 확인.


## 2026-12-09 · Drive 복구 사용자 확인 및 nav.1 재적용
- 사용자: 기존 Drive 방식 복귀 후 다음/이전 버튼과 페이지 숫자를 제외하면 잘 작동하는 것으로 보고. 음악 편집 UI/UX는 사용하기 어렵고 나중에 개선 필요. 전체 생성·저장·편집 세부 통과로 확대 해석하지 않음.
- MusicAI 폴더 직접 목록에서 실행 원본 79,291 B 및 v15_beta1 백업 확인. 이전 nav.1 GitHub 수정(5023148f3f47adec6f31ed07ef8a94935d1112d6)의 allow_self_loops=True 및 동일 상태 재설정 방지/경계 처리 누락을 로컬 원본에서 확인. 로컬 원본/백업 SHA256 동일 7e5573c90a6899c4f73cc2884c2ba3dd56640f3f52d5d633e794d11e013450e0.
- 사용자 환경의 fs를 사용하는 1회 패치 준비: 원본 백업 SHA 검증, 변경 대상 정확히 1회씩 일치, 작업 중 차단, 기존 실행 파일과 원본 일치 검사, 컴파일, Drive 저장 후 바이트 재조회, 중복 적용 방지. 기존 백업 변경 없음. nav.1 표시 및 로그 버전 반영. 로컬 수정본 SHA256 dabd9bdf121b97642f25fb65f3fe93c0fd8da16df427c5e2d7a8c633e502741d (79,423 B), git blob c1b3c298de357d4e7cf3ba78113ee17a28e34121. Python compile, 모의 파일시스템 저장/재조회/중복/다른 파일 거부/작업 중 거부 통과; AUDIO_SOURCE/WORKER_SOURCE 문자열 불변 및 compile 통과. 실제 Drive 적용은 사용자 실행 전까지 미완료, molab 상호작용 미검증.
- GitHub에 로컬 수정본과 동일한 Git blob의 drive/MusicAI_v15_beta1_nav1.py 스냅샷 보존.
- 편집 UI 후속: 원본 선택(Drive 라이브러리/업로드/최근 음원) → 파형과 듣기/구간 지정 → 작업별 필요한 옵션만 → 결과 미리듣기·저장. AI/CPU 분리와 원본 보존, 진행 상태를 명확히 표시. 이번 패치에서 편집 기능/UI 변경하지 않음. v1.6 Alpha.1 후보 역시 기존 실행 원본에 미적용.


## 2026-12-09 · Drive 직접 배포 복구
- 사용자 요청: 이전처럼 2번 셀만 실행하여 업데이트, 별도 패치 셀 불필요.
- 로컬 nav.1 파일 SHA256 dabd9bdf121b97642f25fb65f3fe93c0fd8da16df427c5e2d7a8c633e502741d 및 Python compile 재확인. Google Drive 신규 파일 직접 업로드 성공, 다운로드한 수정본 SHA256 동일 확인.
- 기존 파일 덮어쓰기 도구 제한으로 원본 MusicAI_Molab_Run.py를 MusicAI_Molab_Run_before_nav1.py로 보존하고 수정본을 MusicAI_Molab_Run.py로 이름 변경. 폴더 재조회: 실행 파일 이름 유일, 79423 bytes, 원본/기존 v15_beta1 백업 각각 79291 bytes 보존. 파일 ID는 변경되었으나 경로는 동일. 파일 ID 및 비공개 Drive URL은 공개 GitHub에 기록하지 않음.
- 이후 실행 중인 작업 완료 후 기존 2번 셀만 재실행. 별도 셀 추가/재인증 불필요한 경로 기반 업데이트 방식 복원. 실제 molab nav.1 클릭 동작은 사용자 확인 전까지 미검증. 향후 직접 업로드를 우선하고 도구 제한 시 원본 백업 후 파일 이름 교체 및 readback을 수행.


## 2026-12-09 · v1.6 Alpha.2 Drive UI 적용
- 사용자 확인: nav.1 업데이트 적용 성공. 페이지 이동 자체와 모든 GPU 작업의 세부 성공까지 확인된 것은 아님. 다음 개발 진행 요청.
- 실제 Drive nav.1(79423 bytes, SHA256 dabd9bdf121b97642f25fb65f3fe93c0fd8da16df427c5e2d7a8c633e502741d) 기반으로 Alpha.1 설계의 일부를 안전하게 이식: marimo 기본 hstack/vstack/radio 중심 왼쪽 작업 공간(생성/편집/라이브러리/설정), 생성 70:30 카드/3단계 이동, Drive 음원 목록 수동 조회·검색·A 불러오기, 모델 변경 설정 메뉴로 이동. 기존 원본 편집 입력은 유지하고 순서 안내만 추가. 전체 편집 UX, 테마 변경, 인터랙티브 파형은 미구현. 별도 런처와 인증 셀 변경 없음. 좁은 화면 및 iframe UI 실제 검증 필요.
- Python compile, AUDIO_SOURCE/WORKER_SOURCE compile 및 원본 문자열 일치, Manager AST 로그 버전 외 일치, collect_settings/collect_edit/normalize_number AST 일치, 명시적 셀 의존 관계(49셀/104 반환 이름) 검사 통과. 모의 UI 테스트: 이전/다음 경계, 목록 필터/대소문자 검색/편집 A 중복 실행 차단 통과. 실제 marimo 및 GPU/Drive 상호작용은 미검증(로컬 marimo 미설치, raw GitHub DNS 실패). 공식 marimo layouts/tabs 문서 참고.
- Drive 신규 업로드 및 기존 nav.1 파일을 MusicAI_v15_beta1_nav1.py로 이름 변경해 백업, 수정본을 MusicAI_Molab_Run.py로 교체. 최종 목록에서 실행 파일 유일 및 85134 bytes 확인. 실제 Drive raw bytes를 Git blob으로 생성하여 로컬 git hash-object dff8f61351f6e5b7697e49bb88034311c5d0fc7c와 정확히 일치 검증. SHA256 37197859fa73d4432b09263a279223f48ee9b954e162a5bd884dd3873824e008. 파일 ID 변경; 경로 유지. GitHub drive/MusicAI_v16_alpha2.py가 현재 배포 스냅샷, root notebook.py는 과거 독립형 Alpha.1 참고용. 작업 완료 후 기존 2번 셀만 재실행. 이전 버전 백업으로 롤백 가능. 사용자 실환경 확인 후 다음 편집 UX 개발 진행.


## 2026-12-09 · v1.6 Alpha.3 통합 편집 UX 및 Drive 미리듣기
- 사용자 확인: Alpha.2의 왼쪽 메뉴, 페이지 이동, 설정 유지, 라이브러리 불러오기 모두 정상 보고. 사용자 요청에 따라 다음 변경 묶음 일괄 개발 후 1회 실환경 검사. Alpha.2의 실제 Drive/GitHub 동일 blob dff8f61351f6e5b7697e49bb88034311c5d0fc7c 기준.
- Drive 목록에서 명시적 미리듣기 준비/편집 A/B 보내기. 동일 파일의 마지막 로컬 변환 결과 재사용, 목록 갱신 시 캐시 무효화, 미리듣기만으로 A/B 미변경, 요청 중복 및 생성 중 불러오기 방지. 전체 재생용 24kHz 모노 PCM16 WAV(최대 600초/약 28.8MB), 원본 편집 48kHz stereo PCM24 유지. 원본 A/B 및 Drive 파일 변경 없음. 네트워크 직접 스트리밍이 아니라 선택한 파일을 임시 서버로 다운로드하여 변환, 최대 원본 256MB. 파형과 슬라이더 기반 선택, 버튼으로 선택 구간 WAV 생성/재생. 파형 직접 드래그/재생 커서 동기화는 미구현. 일반 위젯 및 기존 실행 구조 유지.
- 작업 우선 선택 후 원본 A, 필요한 경우만 B, 타임라인 및 필요한 옵션 표시. 작업별 10종 기존 엔진 유지, 숨긴 옵션은 엔진 스키마에 맞는 기본값 보완. 예상 길이와 실행 전 유효성 검사(0~600초, AI 최소10초). CPU fade/normalize는 기존대로 선택 구간 추출 후 적용(전체 음원 부분 수정으로 변경하지 않음). 동일 A에서 B 추가 시 선택 범위 보존 시도. 결과 플레이어에서 A/B 보내기. 작업 종류를 바꾸면 해당 옵션 기본값으로 재구성. 원본 선택 직접 입력은 접이식, 라이브러리/결과 선택 우선. 라이브러리 200개 검색 선택 제한 유지. 테마 및 고급 파형은 후속.
- 실제 로컬 Python 검사: 54셀/118 반환 정의 의존 그래프 중복/누락/순환 없음; embedded scripts compile; WORKER_SOURCE 동일, AUDIO_SOURCE의 read_audio/prepare/preserve AST 동일, collect_edit/collect_settings/normalize_number 동일, Manager는 로그 버전 및 원본 표시명 수정 외 동일. 모의 위젯: 10종 입력 표시/설정 수집/예상 길이/원본 누락 UI, 라이브러리 독립 미리듣기/캐시/갱신/중복/작업 중 차단, 결과 A/B 및 구간 변경 검증 통과. 실제 CPU 합성 음원 32초 전체 preview 24kHz mono, 5~8.5초 구간 3.5초, 범위 오류 거부, CPU 5종 결과 길이, 원본 SHA256 불변 확인. 로컬 marimo 미설치로 실제 marimo 브라우저/GPU/Drive 음원 테스트 미실시. 공식 marimo audio/range_slider/interactivity 문서 확인.
- Drive 배포: 폴더 list_folder_page가 404, Library 목록/파일별 metadata로 확인. Library raw materialize 후보 바이트 cmp 및 sha256 확인. Library rename 미지원, Drive update_file 이름 교체 성공. 기존 MusicAI_Molab_Run.py를 MusicAI_v16_alpha2.py로 보존, Alpha.3을 MusicAI_Molab_Run.py로 전환; Library 재조회 실행명 유일 95682 bytes, 기존 백업 85134 bytes 확인. 최종 Drive raw bytes Git blob 21c6d90e7ad9a0967b0208e209780ca806790f21, SHA256 a606400be3fd5728dfccb9dbd50dd55d5e7e2978a1b44e1cbf2a12498a7568d3. GitHub drive/MusicAI_v16_alpha3.py 스냅샷. 작업 완료 후 2번 셀만 재실행. 실제 molab 동작 사용자 일괄 검사 예정. 기존 인증과 worker 준비 흐름 변경 없음.


## 2026-12-09 · v1.6 Alpha.4 결과 음원 이름 지정 수동 저장
- 사용자 확인: Alpha.3 통합 테스트 모두 정상이라고 보고. 생성/편집 완료 후 이름을 지정해 Drive에 저장하는 기능 요청.
- 결과 선택 위젯별 파일 이름 입력 및 명시적 저장 버튼 추가. 자동 저장 켜기/끄기 동작 유지. 수동 저장은 현재 완료된 결과만 지원하며 실제 원본 바이트를 새 파일로 복사, 형식 유지. 한글 NFC 정규화, 경로 구분자/제어문자/빈 이름/180 UTF-8 바이트 초과/잘못된 오디오 확장자 거부. 목록 및 exists 검사로 같은 이름이면 _02 등 접미사 사용. 같은 결과/같은 이름의 완료 요청 반복은 재사용. 이미 자동 저장된 파일은 삭제하거나 이름 변경하지 않음. 외부 동시 작성자에 대한 원자적 이름 예약은 미지원.
- 모든 생성/편집 결과에 배치 설정/모델/시드/샘플레이트/생성 시간 metadata 보존, 수동 저장 시 .json 동반 저장. 음원 저장과 JSON 저장 오류 구분, 원본 유지. 작업 중 저장 차단, 재실행으로 인한 중복 이벤트 방지. 동기식 Drive 복사 중 UI가 잠시 대기할 수 있음. 라이브러리 새로고침은 수동. 현재 작업 결과만 보존하는 기존 구조 유지: 새 작업 또는 2번 셀 재실행 전에 필요한 음원 저장/다운로드 필수. 자동 저장 요약 숫자는 자동 저장만 표시.
- 로컬 py_compile 및 56셀/122 반환 이름 명시적 의존 DAG 검사 통과, AUDIO_SOURCE/WORKER_SOURCE 원본과 정확히 일치 및 compile 통과. 로컬 모의 FS와 실제 생성한 1초 WAV를 이용한 바이트 일치/JSON/한글/충돌/반복/잘못된 이름 및 경로/작업 중 차단/Drive 쓰기 실패/JSON 실패 경고/기존 자동 저장본 보존/버튼 이벤트 모의 테스트 통과. 실제 molab 및 GPU/Drive 음원 저장은 미검증(marimo 로컬 미설치).
- Drive에 후보 신규 업로드, sha256 2a46854af98f980378f9995a9ab80ea74a2162b70ecd0578b24172a634b5171e 및 102359 bytes 확인. Alpha.3을 MusicAI_v16_alpha3.py로 보존, 후보를 MusicAI_Molab_Run.py로 교체, 목록 재확인(실행 파일 하나). 실제 Drive raw bytes Git blob e5a56835963e8583a14a6ace53cc7c0590b3bc77로 로컬과 일치. GitHub drive/MusicAI_v16_alpha4.py 배포 스냅샷. 2번 셀만 재실행(현재 미저장 결과 먼저 다운로드). 원래 인증 및 런처 변경 없음.


## 2026-12-09 · v1.6 Alpha.5 로컬 결과 보관함
- 사용자 다음 개발 요청. Alpha.4 수동 저장 기능의 실제 molab 테스트 확인은 아직 없음. 기존 최신 결과만 관리하던 구조에서 여러 작업 결과 보관으로 확장.
- Manager에 작업별 UUID 및 UTC 기록, 메모리 보관함, /tmp/MusicAIStudio/result_history의 작업별 JSON 원자적 로컬 기록 추가. 완료/부분 성공 결과 보존, 중복 기록 방지, 신규 작업 시작 전 기존 결과 보존, 같은 서버에서 재실행 시 기록 읽기 및 이전 Manager 최신 결과 가져오기. 손상 기록은 경고하고 건너뜀. 오디오 파일 복사/삭제 없음. 서버 종료/임시 디스크 초기화 시 사라질 수 있음. 과거 Alpha.4에서 이미 화면이 사라진 결과를 자동 복구하는 기능은 없음.
- 결과 보관함 작업 선택 드롭다운 및 작업별 곡 선택. 선택한 과거 결과 재생/다운로드/이름 지정 Drive 저장/A·B 보내기/설정 JSON 표시. 기존 편집 메뉴의 최근 결과 번호 직접 입력은 여전히 최신 작업 기준. 생성 중 보관함 숨김 및 저장 차단. 수동 저장 후 기록 갱신. 파일 소실 시 저장 버튼 비활성화. 라이브러리에 보관 작업/곡 수 표시. 자동 저장 기존 동작 유지. 디스크 자동 정리, 영구 보관, 과거 파일 누락 복원, 고급 파형/테마는 미구현.
- 로컬 Python compile 및 명시적 57셀/124 반환 정의 그래프 검사 통과. AUDIO_SOURCE/WORKER_SOURCE 정확히 동일 및 compile 통과, collect_edit/collect_settings/normalize_number AST 동일. 모의 파일시스템/위젯 테스트: 작업 두 개 기록 및 중복 방지, 재로딩 및 수동 저장 기록 유지, 손상 manifest 경고, 과거 결과 선택/저장(실제 생성한 짧은 WAV 바이트 및 JSON 일치)/반복 저장, 과거 A/B 소스 경로 및 작업 중 차단 통과. 실제 marimo 및 GPU/Drive 음원 실환경은 미검증(marimo 로컬 미설치).
- Drive 신규 후보 106675 bytes, SHA256 8fde8225563474f55559843d6119803015086f2f17fa6ff3ef19dd6027d50271 확인. 기존 Alpha.4를 MusicAI_v16_alpha4.py로 보존, 후보를 MusicAI_Molab_Run.py로 전환, 목록 재조회 실행명 유일 확인. 실제 Drive raw bytes Git blob 6f2e0d96e8690e518806f7084a418f93dda67653 로컬과 일치. GitHub drive/MusicAI_v16_alpha5.py 스냅샷. 현재 음원 저장 및 작업 종료 후 기존 2번 셀만 재실행.


## 2026-12-09 · v1.6 Alpha.6 통합 타임라인·라이브러리·설정
- 사용자 요청: 가능한 많은 다음 작업을 묶어서 진행. Alpha.4/5의 실제 molab 테스트 결과는 아직 전달되지 않음. 배포된 Alpha.5 SHA256 8fde8225563474f55559843d6119803015086f2f17fa6ff3ef19dd6027d50271 기준.
- 기존 range_slider를 유지하면서 상태 공유, 0.01초 단위 숫자 입력 및 적용, 전체/앞10초/뒤10초/±5초 이동, 선택 시작·끝 강조 및 기존 240개 파형 샘플 확대 보기 추가. 끝점은 실제 길이 유지. 파형 직접 드래그 및 재생 커서 동기화는 미구현; 확대는 새로운 고해상도 파형 추출이 아님. 공식 marimo range_slider/state 문서 참조.
- 라이브러리 검색(파일명/태그/메모), 형식 필터, 이름순 및 즐겨찾기 우선 정렬, 페이지당 50곡으로 전체 검색 결과 탐색. 명시적 분류 저장은 MusicAI/config/library_catalog_v1.json에 저장(2MB 한도), 기존 음원과 생성 JSON 불변. 분류 저장 후 목록 새로고침 필요. 생성 설정 JSON은 선택 파일에 대해 요청 시 최대 512KB 읽기. 이미 조회한 목록은 작업 완료 및 수동 저장 상태에 따라 재조회; 페이지/선택 초기화 가능. 손상 카탈로그는 저장 거부. 설정 파일은 단일 사용자 쓰기 가정, 외부 동시 수정이나 중단에 대한 원자적 보호 없음.
- 사용자 설정은 MusicAI/config/studio_preferences_v1.json에 명시적 저장 및 읽기 검증, 초기 로드 실패 시 기본값/경고. 카드 강조색 4종, 밀도 2종, 기본 길이/곡 수/출력 형식/자동 저장. 다음 모델 준비/재실행부터 생성 초기값 반영, 기존 카드의 외관은 다시 그릴 때 반영. 전체 다크/라이트 전환 아님. 결과 선택 라벨에 저장 파일명, 보관 시간 KST 표시, 잘못된 로컬 manifest 검증 강화.
- 로컬 Python compile, 명시적 셀 DAG 65셀/149 반환 정의 검사 통과. AUDIO_SOURCE/WORKER_SOURCE 완전 동일 및 compile, Manager의 prepare/job/audio_op/begin_generation/load_edit_source/save_named_result 및 collect_edit/collect_settings/normalize_number AST 동일. 모의 FS로 태그 중복 정리, 한글/검색/필터/정렬, 301곡 검색, 원본 불변, 설정 저장 및 다시 읽기, 잘못된 경로/작업 중/손상 카탈로그 거부, 잘못된 설정 경고 확인. 구간 정밀도/끝점/경계/유효성 및 모의 위젯 클릭·상태 반영, 파형 확대 HTML 이스케이프 검사 통과. 검사 중 초기 위젯 초기화 튜플 수 불일치 수정 후 재검사 통과. 로컬 marimo 미설치로 실제 marimo 반응 그래프/GPU/Drive 음원·설정 쓰기 미검증.
- Drive 배포 123916 bytes, SHA256 4934ead03a2b544c970eedf85d15ad9c4ff51876d6afa29ffd4fe8fcce30a4ae 확인. 이전 실행 파일 MusicAI_v16_alpha5.py로 보존, 후보를 MusicAI_Molab_Run.py로 이름 전환, 목록 재확인(실행 이름 하나). 최종 Drive raw bytes Git blob ff32de94b5048f8fcc7c25125fedd6bc18b61e41 일치. GitHub drive/MusicAI_v16_alpha6.py 스냅샷. 2번 셀만 재실행. 기존 인증/실행 구조 및 모델 유지. 다음: 실제 환경 통합 검사, 파형 직접 조작/재생 동기화·공통 플레이어·전체 테마·프리셋·추가 모델은 별도 검증 후 진행.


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


## 2026-12-10 · v1.6 Beta.4 — 생성 상태 및 결과 재생 연결 보강
- 사용자 보고: 새 UI에서 생성 중인지 확인할 수 없으며 완료 음원 재생 불가. 실제 Drive 최근 generation_success 로그 두 건에서 각각 2곡 생성, 순수 생성 40.965초/39.608초, 자동 저장 0 확인. 엔진 생성 자체는 성공했으나 실제 molab 위젯 응답 전달 및 재생 실패의 정확한 원인은 미확정. Beta.3 소스 및 marimo 0.25.2 anywidget/comm 구현 확인.
- 기존 Manager/worker/오디오 엔진 유지. UI 요청 trait observer 추가 및 기존 반응 셀 fallback/순번 중복 차단 유지. 시작 시 상태 조회, 작업 중 1.8초, 유휴 시 약 5~7초 조회, 상태 응답 지연 후 재조회, 전체 배치 진행률 및 경과 시간/Drive 저장량 표시. 생성 버튼 아래 상태 및 최근 작업 결과, 완료 시 최근 결과로 내부 스크롤. 결과·라이브러리의 듣기는 미리듣기 데이터 조각 전송 후 Blob URL로 재생 시도, 자동 재생 제한 안내와 하단 수동 재생 유지. 128KiB base64 문자열 조각, 기존 30MB preview 제한 유지. 브라우저 재생 오류 표시 및 기존 UI fallback에서 작업 진행/기존 보관 결과 재조회. 대용량 원본 다운로드 방식은 변경하지 않음. 실제 molab 통신 및 호스트 CSP는 미검증.
- 로컬 Python compile, node --check, 기존 CPU unittest 14/14 통과. 실제 Chromium+모의 AnyWidget/Drive/AI 생성 테스트에서 비동기 가짜 생성, 35% 상태, 자동 결과 반영, 다중 preview_chunk 및 실제 WAV 재생 확인. 기존 전체화면/작은 화면, 설정, 파형, CPU trim, 이름 저장, 다운로드, 중복·작업 중·경로 차단 회귀 통과. 실제 GPU 사용 및 모델 다운로드 없음. 테스트 파일 tests/test_musicai_studio_beta4_browser.py. 명령: python tests/test_musicai_cpu_beta2.py drive/MusicAI_v16_beta4.py drive/MusicAI_v16_beta3.py ; python tests/test_musicai_studio_beta4_browser.py drive/MusicAI_v16_beta4.py drive/MusicAI_v16_beta3.py .
- Drive 배포 211233 bytes, SHA256 66649db7bee06f48ff01310009d8b8d93df6af27ea4e7fa92feff0a5a5b7e847, Git blob be9b894556d6a0cac5ce393cdfceac2b7623665d 일치. Beta.3 백업 및 MusicAI_Molab_Run.py 이름 교체, 목록 재확인. 기존 작업 완료 후 2번 셀만 재실행. 이미 생성한 로컬 음원은 동일 서버 보관함이 남아 있으면 재생/저장 가능. 실환경 실패 시 기존 UI 체크 해제 및 결과 확인.


## 2026-12-10 · v1.6 Beta.5 — 진행률·직접 재생·한국어 프롬프트
- 사용자 보고: Beta.4에서도 진행률이 보이지 않고 듣기 지연. 한국어 프롬프트 자동 번역 추가 요청. Beta.4 Drive/GitHub 동일 소스 기준. 새 UI 스타일 유지.
- 진행률: 상단 12px 진행 바 및 생성 버튼 아래 HTML progress, 실제 배치 합산·단계·경과 표시. 기존 marimo refresh를 새 화면에서도 표시하고 독립 live trait으로 상태 전달. 기존 요청 polling 유지. 실제 molab 통신 미검증.
- 음원: 128KiB 순차 base64 분할 요청 제거. 로컬 생성 결과는 원본 그대로 marimo 0.25.2 VirtualFile registry에 등록(100MB 개별, 최대4개/120MB 합산)하고 상대 ./@file/ URL 우선 사용. 브라우저 document.baseURI 기준으로 연결, 실제 molab의 별도 호스트/권한 경로는 미검증. URL 오류/4.5초 메타데이터 지연 시 ffmpeg 24kHz stereo 64kbps MP3 압축 미리듣기를 한 번에 전송(8MB 제한), ffmpeg 없으면 작은 원본 사용. 원본 유지. 브라우저 최근5곡 캐시, 편집용 파형/음원 정규화 유지. 서버 미디어 등록은 브리지 교체 시 해제. 브라우저 자동재생 제한 시 수동 재생 안내. Drive 저장본 복원은 필요한 때만 수행. URL 직접 재생을 실제 molab에서 보장하지 않음.
- 한국어: 새 생성 UI에서 한글 자동 감지, 기본 자동 번역, 명시적 미리보기 및 수정, 원문 사용 옵션. 생성 시 번역 완료 후 UI가 동일 원문일 때 생성 요청(페이지 닫기/변경 시 자동 생성하지 않음). 원문 메타데이터 보존, 가사 변경 없음, 로그에 원문 제외. Helsinki-NLP/opus-mt-ko-en (Apache-2.0, pytorch_model.bin 약312MB, https://huggingface.co/Helsinki-NLP/opus-mt-ko-en, revision e42d1f4) CPU 전용 subprocess(CUDA_VISIBLE_DEVICES=-1), 기존 ACE-Step venv 의존성 활용, torch>=2.6 요구, sentencepiece 부재 시 별도 translation_cache/python_deps에 uv --target 설치. 모델 파일은 별도 HF_HOME 캐시, 음악 모델/worker 변경 및 GPU 해제 없음. 480토큰 초과 거부. 번역 오류 안내, 자동 생성 중단, 원문 모드 선택 가능. 편집 프롬프트와 기존 native UI는 이번 자동 번역 적용 대상 아님. 실제 번역 모델 다운로드/추론/품질 미검증.
- 검사: Python compile, JS node --check, 79셀/170 명시적 정의 DAG, 기존 CPU unittest 14/14 통과. 실제 Chromium 브라우저와 실제 Python UI adapter 연결, 모의 AnyWidget/Drive/AI/번역 모델 사용. 가상 파일 URL 요청은 Playwright intercept로 WAV 응답하여 실제 재생 확인, 차단 URL은 실제 ffmpeg MP3 변환 및 fallback 재생 확인. 같은 곡 재생 요청 감소, 35% 양쪽 진행 바, 한국어 원문/영어 변환/가사 전달, 영어 우회·번역 오류, 기존 편집/저장/전체화면 등 회귀 통과. 초기 테스트 코드 들여쓰기 오류 및 HTTP 페이지 탐색 제한은 테스트 수정 후 통과. 실제 molab URL 라우팅/위젯 통신, GPU 및 번역 추론은 미검증. GPU 사용/모델 다운로드 없음. 테스트: python tests/test_musicai_cpu_beta2.py drive/MusicAI_v16_beta5.py drive/MusicAI_v16_beta4.py ; python tests/test_musicai_studio_beta5_browser.py drive/MusicAI_v16_beta5.py drive/MusicAI_v16_beta4.py .
- Drive 배포 226035 bytes SHA256 e127c79534aa728c32809488b8c91ec8ab992027e550fa95c9d2bcedc7654e35, Git blob 24db16af704719a326f530e6263ef3dbfd3ee274 정확히 일치. Beta.4 백업 후 MusicAI_Molab_Run.py 이름 교체 및 목록 재확인. 작업 완료 후 기존 2번 셀 재실행. 테스트 파일 Drive tests_beta2 및 GitHub tests에 보존. 실제 진행률/재생/한국어 번역은 다음 사용자 테스트에서 확인.


## 2026-12-22 · v1.6 Beta.6 안정화
- Beta.5 상태 조회 중 버튼 비활성화 반복 및 HTML 교체 문제 개선, 사용자 요청 대기 및 포커스/스크롤 유지. GPU 확인 대체 경로, 다운로드 준비 실패 시 기존 모델 보호, 명령 시간 제한 3600초, 로그 버전 및 단계 수정. 압축 미리듣기 캐시 24개/96MB 제한, 실패 임시 파일 정리, 빈 로컬 파일 복원 및 이름 지정 저장 개선.
- 배포 후보 229848 bytes, SHA256 17e2919e0b008649260225c3ea13cc4bc4701c39962634d21348fc400c6455d2, Git blob 0077cf4851f17a2f3f3063ad988fbe0b0d172bb7. 최종 배포 단계에서 Python compile 및 Drive 후보 해시/Git blob 일치 확인. 이전 단계 보고상 CPU/모의 GPU/음원 경계 테스트 26개 및 Chromium 통과; 실제 molab GPU/번역/가상 파일 통신은 미검증. 실제 모델 로딩 실패 후 자동 복구 및 ACE-Step 버전 고정은 미해결. 작업 종료 후 기존 2번 셀 재실행. 이전 Beta.5 보존 예정.
