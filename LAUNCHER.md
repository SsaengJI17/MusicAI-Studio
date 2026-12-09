# 사용 중단 안내

이 런처는 사용자 환경에서 삽입된 UI 상호작용 실패로 권장 실행 경로에서 제외했습니다. [DRIVE_RECOVERY.md](DRIVE_RECOVERY.md)를 참조하세요. 아래는 과거 실험 기록입니다.

# GitHub Launcher 1.0 사용법

기존 Mirror 대신 사용 가능한 고정 로더 노트북. 최초 설정 후 같은 탭에서 버튼으로 MusicAI Studio 코드를 갱신하는 것을 목표로 한다.

1. molab에서 새 노트북을 만들거나 GitHub에서 launcher.py를 가져온다. Mirror로 가져오더라도 대상은 launcher.py이며, 업데이트되는 실제 앱은 notebook.py이다. 가능하면 개인 노트북으로 복제하여 고정 로더로 사용한다.
2. GPU 서버를 선택하고 실행한다. gdrive-fsspec이 없으면 molab 패키지 관리자로 설치한다. 기존 MusicAI 폴더가 있는 계정으로 인증한다.
3. '최신 코드 실행 / 갱신'을 클릭한다. main/notebook.py가 다운로드되고 삽입된다.
4. 이후 GitHub 배포 시 페이지 새로고침 대신 버튼을 클릭한다. '버전 확인'은 소스만 확인한다. 동일 소스는 앱을 다시 실행하지 않는다. '이전 버전 복구'는 현재 커널에서 직전에 실행한 소스를 다시 적용한다.

주의: 현재 커널에서 인증을 재사용하는 방식이며 커널 재시작 후 재인증을 없애는 기능은 아니다. 새 소스 적용 시 기존 Manager가 종료되고 모델을 다시 선택해야 할 수 있다. GPU 할당이 필요하며 기존 nvidia-smi 오류가 이 로더로 자동 해결되지는 않는다. 모델 설치/생성/저장 중 업데이트 금지. 실제 molab 검증 전의 초기 릴리스이다. 오류 발생 시 기존 main/notebook.py Mirror로 돌아갈 수 있다.

- 동일 SHA는 정상 삽입 완료 상태에서만 재실행을 생략한다. 초기 삽입 실패 후에는 같은 SHA로 재시도 가능하고 직전 복구 버전은 보존된다. 이 경로도 모의 테스트 통과. 최종 launcher.py Git blob 575a420f62c0f924e9eb80ab027341bec46292e7.


## 2026-12-09 · Launcher Mirror 경로 문제
- 사용자 화면에서 주소 및 노트북 이름은 launcher.py이나 실제 최상단 인증 셀/Manager 코드는 root notebook.py와 일치. GitHub main의 launcher.py와 notebook.py는 서로 다른 정상 blob임을 직접 확인. molab이 같은 디렉터리의 notebook.py를 선택하는지 등 정확한 내부 원인은 미확인.
- 우회 실험으로 launcher/notebook.py에 launcher.py와 동일한 blob을 배치. 이 경로의 Mirror 동작은 미검증. 기존 root launcher.py 및 root notebook.py 유지. 대안: 개인 molab 노트북에서 검증된 launcher 파일을 notebook.py로 직접 업로드/교체. 인증정보는 코드/공개 로그에 기록하지 않음.


## 2026-12-09 · Alpha.1 Launcher 인증 셀 호환 수정
- 사용자 실환경: 전용 launcher/notebook.py 경로에서 버튼 정상 표시, 실행 버튼 클릭 후 IncompleteRefsError (Missing GoogleDriveFileSystem, Provided fs). 원인은 인증 셀이 fs 외에 공개 import 이름도 정의하는 점. marimo 공식 App.embed 문서와 셀 로컬 이름 규칙 확인 (https://docs.marimo.io/api/app/ , https://docs.marimo.io/guides/understanding_errors/multiple_definitions/).
- root notebook.py 인증 셀의 GoogleDriveFileSystem import를 _DriveFS로 변경해 셀 로컬 처리, 외부 정의는 fs만 남도록 수정. 기존 런처의 embed(defs={'fs': drive_fs}) 그대로 사용. 사용자에게 페이지 새로고침 없이 기존 런처 실행/갱신 버튼 재시도 안내. 엔진/UI/Drive 설정 및 두 런처 파일 변경 없음.
- 사용자 제공 기존 TradeAI 로더 구조: 1번 셀에서 fs 인증, 2번 셀에서 Drive 파일 bytes 읽기 및 SHA256 표시 후 exec(compile(source,path,'exec'), {'__name__':'__main__','__file__':path,'fs':fs}). 필요시 2번만 재실행. 현재 MusicAI는 marimo App 파일이므로 직접 exec 대신 embed로 UI와 반응성 유지. 인증 분리 목표는 동일.
- 검사: 원본 대비 인증 셀의 지정 치환 외 전체 문자열 동일, GitHub readback 확인 예정. 로컬 marimo 미설치로 실제 embed/재인증/모델 실행은 미검증. 버튼 표시는 사용자 확인, 전체 실행 성공으로 기록하지 않음.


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
