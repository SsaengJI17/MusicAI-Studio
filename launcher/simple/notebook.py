import marimo

app = marimo.App(width="full")

@app.cell
def _():
    import marimo as mo
    return (mo,)

@app.cell
def _(mo):
    import sys as _sys
    from gdrive_fsspec import GoogleDriveFileSystem as _DriveFS
    if not hasattr(_sys, "_musicai_launcher_drive"):
        _fs = _DriveFS(auth_kwargs={"use_local_webserver": False}, use_listings_cache=False, skip_instance_cache=True)
        if not _fs.exists("MusicAI"):
            raise RuntimeError("MusicAI 폴더가 있는 계정으로 연결하세요.")
        _sys._musicai_launcher_drive = _fs
    drive_fs = _sys._musicai_launcher_drive
    mo.md("**Google Drive 연결 완료** · 인증 셀은 다시 실행할 필요 없습니다.")
    return (drive_fs,)

@app.cell
def _(mo):
    native_probe = mo.ui.button(value=0, on_click=lambda n: n + 1, label="런처 버튼 테스트")
    native_probe
    return (native_probe,)

@app.cell
def _(mo, native_probe):
    mo.md(f"런처 버튼 클릭: **{native_probe.value}회**")
    return

@app.cell
def _(mo, drive_fs):
    # Update by running only this cell. Do not rerun the authentication cell.
    import sys as _sys
    import base64 as _base64
    import hashlib as _hashlib
    import json as _json
    import re as _re
    import importlib.util as _importlib
    import uuid as _uuid
    from pathlib import Path as _Path
    from urllib.request import Request as _Request, urlopen as _urlopen
    _manager = getattr(_sys, "_musicai_studio_manager", None)
    for _name in ("setup_thread", "gen_thread"):
        _thread = getattr(_manager, _name, None)
        if _thread is not None and _thread.is_alive():
            raise RuntimeError("설치·생성·저장이 끝난 후 갱신하세요.")
    _url = "https://api.github.com/repos/SsaengJI17/MusicAI-Studio/contents/notebook.py?ref=main"
    _request = _Request(_url, headers={"Accept": "application/vnd.github+json", "User-Agent": "MusicAI-simple-launcher/1", "Cache-Control": "no-cache"})
    with _urlopen(_request, timeout=20) as _response:
        _raw = _response.read(2_000_001)
    if len(_raw) > 2_000_000:
        raise ValueError("GitHub 응답 크기 초과")
    _data = _json.loads(_raw)
    studio_sha = _data.get("sha", "")
    if _data.get("path") != "notebook.py" or _data.get("encoding") != "base64" or _data.get("type") != "file" or not _re.fullmatch(r"[0-9a-f]{40}", studio_sha):
        raise ValueError("GitHub 파일 응답 검증 실패")
    _source = _base64.b64decode("".join(_data["content"].split()), validate=True)
    if not _source or len(_source) > 1_000_000 or _hashlib.sha1(f"blob {len(_source)}\0".encode() + _source).hexdigest() != studio_sha:
        raise ValueError("소스 크기 또는 Git blob SHA 검증 실패")
    compile(_source, "notebook.py", "exec")
    _path = _Path("/tmp/MusicAIStudio/simple_launcher") / studio_sha / "notebook.py"
    _path.parent.mkdir(parents=True, exist_ok=True)
    _path.write_bytes(_source)
    _name = "_musicai_simple_" + _uuid.uuid4().hex
    _spec = _importlib.spec_from_file_location(_name, _path)
    if _spec is None or _spec.loader is None:
        raise RuntimeError("노트북 import 실패")
    _module = _importlib.module_from_spec(_spec)
    _sys.modules[_name] = _module
    try:
        _spec.loader.exec_module(_module)
        studio_app = _module.app
    except BaseException:
        _sys.modules.pop(_name, None)
        raise
    mo.md(f"**GitHub 최신 코드 로드** · {studio_sha[:12]}\n\n다음 업데이트는 이 셀만 재실행하세요. 작업 중 재실행 금지.")
    return studio_app, studio_sha

@app.cell
async def _(studio_app, drive_fs):
    studio_result = await studio_app.embed(defs={"fs": drive_fs})
    studio_result.output
    return (studio_result,)

if __name__ == "__main__":
    app.run()
