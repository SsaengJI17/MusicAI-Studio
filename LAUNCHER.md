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
