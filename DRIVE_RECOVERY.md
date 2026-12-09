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
