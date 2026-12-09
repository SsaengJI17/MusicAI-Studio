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
