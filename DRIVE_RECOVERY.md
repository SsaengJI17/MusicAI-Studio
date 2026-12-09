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
