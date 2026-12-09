import marimo

app = marimo.App(width="full")

@app.cell
def _():
    import marimo as mo
    return (mo,)

@app.cell
def _(mo):
    from gdrive_fsspec import GoogleDriveFileSystem as _DriveFS
    import sys as _sys
    if not hasattr(_sys, "_musicai_launcher_drive"):
        _fs = _DriveFS(auth_kwargs={"use_local_webserver": False}, use_listings_cache=False, skip_instance_cache=True)
        if not _fs.exists("MusicAI"):
            raise RuntimeError("MusicAI 폴더가 있는 Drive 계정으로 연결하세요.")
        _sys._musicai_launcher_drive = _fs
    drive_fs = _sys._musicai_launcher_drive
    mo.md("**Google Drive 연결 완료** · 현재 커널에서 재사용")
    return (drive_fs,)

@app.cell
def _():
    import base64 as _base64
    import hashlib as _hashlib
    import importlib.util as _importlib
    import json as _json
    import re as _re
    import sys as _sys
    import uuid as _uuid
    from pathlib import Path as _Path
    from urllib.request import Request as _Request, urlopen as _urlopen

    class ReleaseLoader:
        URL = "https://api.github.com/repos/SsaengJI17/MusicAI-Studio/contents/notebook.py?ref=main"
        LIMIT = 1_000_000

        def __init__(self):
            self.current = None
            self.previous = None
            self.remote = None
            self.embedded = None

        def fetch(self):
            request = _Request(self.URL, headers={"Accept": "application/vnd.github+json", "User-Agent": "MusicAI-Studio-Launcher/1", "Cache-Control": "no-cache"})
            with _urlopen(request, timeout=20) as response:
                raw = response.read(2 * self.LIMIT + 1)
            if len(raw) > 2 * self.LIMIT:
                raise ValueError("GitHub 응답 크기 초과")
            data = _json.loads(raw)
            sha = data.get("sha", "")
            if data.get("path") != "notebook.py" or data.get("type") != "file" or data.get("encoding") != "base64" or not _re.fullmatch(r"[0-9a-f]{40}", sha):
                raise ValueError("GitHub 파일 응답 형식이 올바르지 않습니다.")
            source = _base64.b64decode("".join(data["content"].split()), validate=True)
            if not source or len(source) > self.LIMIT:
                raise ValueError("소스 크기 범위 초과")
            actual = _hashlib.sha1(f"blob {len(source)}\0".encode() + source).hexdigest()
            if actual != sha:
                raise ValueError("Git blob 무결성 검사 실패")
            compile(source, "notebook.py", "exec")
            self.remote = sha
            return sha, source

        def assert_idle(self):
            manager = getattr(_sys, "_musicai_studio_manager", None)
            for name in ("setup_thread", "gen_thread"):
                thread = getattr(manager, name, None)
                if thread is not None and thread.is_alive():
                    raise RuntimeError("설치·생성·저장이 끝난 뒤 업데이트하세요.")

        def prepare(self, release):
            self.assert_idle()
            sha, source = release
            same = self.current is not None and self.current[0] == sha
            if same and self.embedded == sha:
                return None
            folder = _Path("/tmp/MusicAIStudio/launcher") / sha
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / "notebook.py"
            path.write_bytes(source)
            name = "_musicai_release_" + sha + "_" + _uuid.uuid4().hex
            spec = _importlib.spec_from_file_location(name, path)
            if spec is None or spec.loader is None:
                raise RuntimeError("노트북 import 실패")
            module = _importlib.module_from_spec(spec)
            _sys.modules[name] = module
            try:
                spec.loader.exec_module(module)
                child = module.app
                if not callable(getattr(child, "embed", None)):
                    raise RuntimeError("marimo App을 찾을 수 없습니다.")
                self.assert_idle()
            except BaseException:
                _sys.modules.pop(name, None)
                raise
            if not same:
                self.previous, self.current = self.current, release
            self.embedded = None
            return child, sha

        def summary(self, message):
            current = self.current[0][:12] if self.current else "미실행"
            remote = self.remote[:12] if self.remote else "미확인"
            previous = self.previous[0][:12] if self.previous else "없음"
            return f"{message}\n실행 대상: {current} · GitHub: {remote} · 이전: {previous}"

    loader = ReleaseLoader()
    return (loader,)

@app.cell
def _(mo):
    get_release, set_release = mo.state(None)
    get_notice, set_notice = mo.state("최신 코드 실행 버튼을 누르세요.")
    return get_release, set_release, get_notice, set_notice

@app.cell
def _(mo, loader, set_release, set_notice):
    def _action(kind):
        def _click(n):
            try:
                if kind == "check":
                    loader.fetch()
                    message = "최신 버전 확인 완료"
                else:
                    loader.assert_idle()
                    release = loader.previous if kind == "rollback" else loader.fetch()
                    if release is None:
                        raise RuntimeError("되돌릴 이전 버전이 없습니다.")
                    candidate = loader.prepare(release)
                    if candidate is None:
                        message = "동일 소스 · 기존 실행 유지"
                    else:
                        set_release(candidate)
                        message = "새 코드 적용 중 · 모델은 다시 선택할 수 있습니다."
                set_notice(loader.summary(message))
            except Exception as error:
                set_notice(loader.summary(f"요청 실패: {type(error).__name__}: {error}"))
            return n + 1
        return _click
    check_button = mo.ui.button(value=0, on_click=_action("check"), label="버전 확인")
    apply_button = mo.ui.button(value=0, on_click=_action("apply"), label="최신 코드 실행 / 갱신", kind="success")
    rollback_button = mo.ui.button(value=0, on_click=_action("rollback"), label="이전 버전 복구")
    mo.vstack([mo.md("# MusicAI Studio · GitHub Launcher 1.0"), mo.md("코드 갱신은 이 버튼으로만 진행하세요. 설치·생성·저장 중에는 업데이트할 수 없습니다."), mo.hstack([check_button, apply_button, rollback_button])])
    return check_button, apply_button, rollback_button

@app.cell
def _(mo, get_notice):
    mo.plain_text(get_notice())
    return

@app.cell
def _(get_release):
    _selected = get_release()
    studio_app = _selected[0] if _selected else None
    studio_sha = _selected[1] if _selected else None
    return studio_app, studio_sha

@app.cell
async def _(mo, studio_app, studio_sha, drive_fs, loader, set_notice):
    _view = mo.md("최신 코드 실행 후 스튜디오가 표시됩니다.")
    if studio_app is not None:
        try:
            _result = await studio_app.embed(defs={"fs": drive_fs})
            if "manager" not in _result.defs:
                raise RuntimeError("스튜디오 초기화에 실패했습니다. 이전 버전 복구 또는 오류 확인이 필요합니다.")
            _view = _result.output
            if loader.embedded != studio_sha:
                loader.embedded = studio_sha
                set_notice(loader.summary("스튜디오 초기화 완료"))
        except Exception as _error:
            _view = mo.plain_text(f"실행 실패: {type(_error).__name__}: {_error}").callout(kind="danger")
            set_notice(loader.summary("실행 실패 · 이전 버전 복구 가능 여부를 확인하세요."))
    _view
    return

if __name__ == "__main__":
    app.run()
