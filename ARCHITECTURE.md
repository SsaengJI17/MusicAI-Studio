# 아키텍처 (v1.6 Alpha.1 및 기존 엔진 기준)

## 실행 구조
GitHub main/notebook.py → molab marimo (UI/상태/Manager) → 별도 Python 3.12 worker (ACE-Step/GPU) → 임시 음원 → Drive 업로드 전용 스레드 → MusicAI/outputs 및 MusicAI/logs.
현재 코드는 단일 파일이며 AUDIO_SOURCE, WORKER_SOURCE는 Python 문자열로 내장되어 있다. 아래 모듈 분리는 향후 목표이지 현재 구조가 아니다.

## 모델과 환경
| 구성 | 값 |
|---|---|
| 임시 루트 | /tmp/MusicAIStudio |
| ACE-Step 저장소 | /tmp/MusicAIStudio/ACE-Step-1.5 |
| 실행 파일 | .venv/bin/python (uv Python 3.12) |
| Turbo | acestep-v15-xl-turbo, 기본 8 / 최대 20 단계 |
| SFT | acestep-v15-xl-sft, 기본 50 / 최대 100 단계 |
| LM | acestep-5Hz-lm-4B, backend pt, cuda |
| 공통 체크포인트 | vae, Qwen3-Embedding-0.6B |
XL Base 및 나머지 registry 후보는 available=False. Manager.prepare는 git clone, uv sync, HF snapshot_download 수행. 선택 모델 및 공통 모델만 다운로드; worker 환경 HF_HUB_OFFLINE=1 / TRANSFORMERS_OFFLINE=1. 실제 clone revision은 현재 고정하지 않음.

## Manager
- prepare/begin_prepare/setup_snapshot: 준비 작업 스레드 및 진행률.
- release/switch: worker process group 종료, 선택적으로 기존 음악 가중치 삭제. 생성/저장 중 전환 금지.
- job: UUID 작업 폴더에 request.json, progress.json, result.json. stdin으로 요청 파일 경로 전달. 결과/진행 폴링, 3600초 timeout, 동일 조건 기록의 중앙값/진행률 기반 ETA. worker 오류 시 release.
- begin_generation: 별도 스레드, 반복 batch 순차 GPU 요청. ThreadPoolExecutor(max_workers=1)로 이전 배치 Drive 업로드와 다음 GPU 생성 중첩. 전체 업로드를 기다린 후 완료. 오류 발생 시 기존 트랙 보존.
- save_debug: 시작/성공/실패 및 이전 세션 로그를 Drive MusicAI/logs/에 저장, 파일별 최근 2MB 한도. Drive 실패 시 로컬 로그 유지.
- audio_op/load_edit_source: 별도 Python으로 오디오 준비·편집·보존 작업 수행. 업로드 > Drive 경로 > 최근 결과 번호 우선순위.

## GPU worker
AceStepHandler.initialize_service와 LLMHandler.initialize를 최초 한 번 호출. 모델 키가 바뀌면 새 프로세스 필요. Linux 부모 커널 PID를 watchdog으로 감시한다 (짧은 설치 스레드의 종료와 혼동하지 않는다). GenerationParams/GenerationConfig 및 generate_music 사용. 고급/편집 인자는 inspect.signature로 지원 여부 검사. 랜덤 시드 또는 연속 고정 시드 배열. 진행 JSON은 임시 파일에서 원자적으로 교체.

## 생성 UI 및 설정
marimo get_stage/set_stage, get_generation/set_generation, get_page/set_page. 기본/고급/확인 실제 탭과 이전·다음 연동. nav.1의 핵심은 mo.state('기본 설정', allow_self_loops=True) 및 동일 페이지 재설정 방지.
- 길이 10~600초, BPM 40~200 또는 자동, 한 번에 1/2/4곡, 반복 1~10회, WAV/FLAC/MP3.
- SFT DiT CFG 1~15 기본 7, Turbo는 숨김/1.0 전달.
- LM CFG 1~3 기본 2, Temperature 0~2 기본 .85, Top-P 0~1 기본 .9, Top-K 0~100 기본 0. negative prompt 기본 NO USER INPUT. thinking/caption/metas/language/constrained 기본 켬.
- 가사 모드에는 비어 있지 않은 가사 필수. 연주곡은 [Instrumental]. 자동 BPM은 use_cot_metas 필요.
- normalize_number: 유한값 검사, Decimal 반올림 및 범위 보정. 숫자 슬라이더와 텍스트 입력 양방향 상태.
- 각 UI 생성 셀은 안정된 객체를 유지하도록 분리한다. callback이 같은 셀의 상태를 변경하는 경우 marimo self-loop 규칙을 확인.

## 편집 엔진
48kHz stereo 변환, PCM24 WAV 출력. source A/B, 240개 피크 파형, 30초 mono preview. 입력 최대 600초, 브라우저 파일 100MB, Drive 원본 256MB. AI 전체 10~600초, repaint/연장/연결 구간 3~90초.
- repaint: 기존 구간 재생성. extend_start/end, bridge는 무음 패딩을 넣고 repaint 호출.
- preserve: 생성된 지정 구간만 정규화된 원본 컨텍스트에 합성. 일반 repaint 경계 0.08초 블렌드, 무음 패딩 경계 일부 제외. 결과 길이 검사. 원본 디스크 파일은 덮어쓰지 않는다. 원본 컨텍스트는 48kHz 변환 및 PCM24 저장본임.
- cover: src_audio와 audio_cover_strength 전달.
- CPU: crossfade, trim, loop(2~20회), fade, peak normalize(-1dBFS). fade/normalize는 선택 구간을 출력한다. 모든 편집 출력 최대 600초.
- 결과는 단일 선택형 플레이어 및 다운로드. 최근 작업 결과에서 재편집 가능.

## 저장
MusicAI/outputs/<UUID>_<filename>과 .json 메타데이터. 메타데이터에 요청 설정, 실제/요청 시드, 모델, sample rate, 생성 시간 등 기록. Drive 오류 시 로컬 파일 유지. 디버그 로그에는 작업 정보 및 worker 출력 포함 가능하므로 공개 GitHub에 게시하지 않는다.

## 향후 분리안
notebook.py (배포 진입점), musicai/engine, models, audio, storage, ui, tests. 멀티파일 Mirror/import 검증 후 단계적 분리. 먼저 안정적인 API 경계를 설계하고 UI 교체와 엔진 변경을 분리한다.

## v1.6 Alpha.1 UI 계층
- studio_heading/card/split/surface: 공통 HTML/CSS 및 marimo 레이아웃 조합. 단일 notebook.py 유지, 외부 JS/CSS 파일 및 새 의존성 없음.
- workspace 라디오와 studio_theme은 별도 안정 셀. generation_panel/editor_panel/library_panel/settings_panel을 별도 구성한 후 shell 셀에서 선택 화면만 표시. 엔진과 생성 입력 객체는 탐색/테마 셀에 의존하지 않는다. shell 자체는 패널 변경에 따라 재렌더링될 수 있다.
- 결과 플레이어와 진행률은 독립 출력 셀. 화면 이동에 따른 실제 재생 지속은 브라우저 검증 전 보장하지 않음.
- library_scan은 명시적 버튼으로 fs.ls('MusicAI/outputs',detail=False) 호출. 허용 확장자 및 직속 경로만 필터. 파일명 검색, 최대 200개 선택, 기존 Manager.load_edit_source로 원본 A 설정. Drive 쓰기/삭제 기능 없음. 최근 작업 결과는 기존 manager.gen_result에서 읽음.
- 다크/라이트는 shell 표면 스타일만 변경. marimo 위젯/외부 헤더와 플레이어는 호스트 스타일의 영향을 받는다.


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
