# Google Drive 실행 구조 복구

현재 합의: Google Drive는 실제 실행용 소스 및 음원/로그 저장소, GitHub는 주요 개발 단위 스냅샷 및 작업 기록이다. 기존 embed 런처는 사용하지 않는다. 실행 원본을 찾지 못했으므로 복구 완료 상태가 아니다.

## 원래 MusicAI 실행 파일 찾기
이전 정상 molab 노트북이 남아 있으면 코드 다운로드/실행 셀의 내용과 파일 경로를 확인한다. 사용자가 제공한 TradeAI 예시는 구조 참고 자료이며 MusicAI 원본은 아니다.
현재 Launcher에서 이미 인증된 경우 아래 읽기 전용 진단 셀을 실행한다 (새 인증 불필요):

```python
def _():
    for path in ("MusicAI", "MusicAI/config"):
        try:
            print(path)
            for item in drive_fs.ls(path, detail=False):
                print(" ", item)
        except Exception as error:
            print(type(error).__name__, str(error))
_()
````

기존 인증 변수명이 fs이면 drive_fs 대신 fs를 쓴다. 파일을 삭제하거나 실행하지 않는다. 예전 MusicAI 노트북의 실행 셀 또는 실제 소스 파일을 확보한 뒤, 원래 동작 구조를 기준으로 UI 개발 내용을 이식한다. 기존 원본은 보존하고 별도 실행 파일로 검증한다.


## 2026-12-09 · Drive 원본 발견 (앞선 미발견 기록 정정)
- 일반 Drive search에서는 text/x-python 파일이 누락됐으나 MusicAI 폴더 list_folder_page에서 실행용 MusicAI_Molab_Run.py 및 13개 과거 버전/배포 테스트 파일을 확인. 원본 실행용 및 MusicAI_v15_beta1.py를 실제 로컬 파일로 확보하고 읽음. 두 파일 모두 79,291 bytes, SHA256 7e5573c90a6899c4f73cc2884c2ba3dd56640f3f52d5d633e794d11e013450e0, v1.5 Beta.1, 41셀. Python compile 성공. deployment_v02.py 역시 5셀 및 compile 성공.
- 중요 정정: 원래 MusicAI Drive 소스도 marimo.App/@app.cell/app.run() 구조이다. fs=None 셀에 외부에서 인증 객체를 공급하는 형태이며 deployment_v02.py도 동일한 구조에 버튼 클릭 카운트가 있다. 따라서 기존 MusicAI가 TradeAI 예시처럼 직접 exec만 했다고 단정할 수 없다. 실제 예전 외부 3셀 로더는 아직 확보하지 못했다. 원본 실행 코드 발견과 실제 로더 복구/실환경 정상작동은 구분할 것.
- Drive 원본은 변경하지 않음. 우선 기존 실행용 파일을 기반으로 예전 외부 로더를 확인하고 복구. Alpha.1 이식은 그 이후 별도 단계.


## 2026-12-09 · 원본 Drive 복구 및 Alpha.1 후보
- 원래 Drive 실행 파일 MusicAI/MusicAI_Molab_Run.py 및 v15_beta1 백업 확인: 동일 79291 bytes, SHA256 7e5573c90a6899c4f73cc2884c2ba3dd56640f3f52d5d633e794d11e013450e0. 로컬에서 두 파일 및 deployment_v02 Python compile 성공. 원본 파일은 수정하지 않음.
- 사용자의 기존 개인 molab MusicAI v2/v1 노트북이 목록에 남아 있음을 확인. 개별 노트북 내부 로더 코드는 아직 조회하지 못함. v2 기존 로더로 v1.5 실행을 먼저 복구하고, 다음에 후보 파일을 선택하여 비교. 개인 노트북 주소는 공개 repo에 기록하지 않음.
- drive/MusicAI_v16_alpha1.py 추가: Alpha.1 notebook.py에서 인증 셀만 원래 Drive 방식 fs=None으로 치환. 나머지 소스 정확히 동일. 명시적 셀 반환/인자 그래프 검사 50셀, 108개 반환 이름, 중복/누락/순환 없음. 후보는 GitHub 스냅샷이며 현재 Drive 실행 파일을 변경하지 않았음. 현재 연결 도구에는 생성한 임의 소스 바이트를 Drive에 직접 업로드할 수 있는 확인된 파일 참조가 없어 별도 배포 필요. 원본 로더로 v1.5 동작 확인 전 기존 실행 파일 교체 금지. 실제 molab 검증 및 후보 Python compile 미실시. GitHub raw 네트워크 DNS 실패와 marimo 미설치 로컬 확인.
