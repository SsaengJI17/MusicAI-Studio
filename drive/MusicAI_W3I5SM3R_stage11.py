import marimo

app = marimo.App(width="full")

@app.cell
def _():
    import marimo as mo
    return (mo,)

@app.cell
def _():
    fs = None
    return (fs,)

@app.cell
def _(mo, fs):
    import os, sys, json, time, uuid, subprocess, shutil, signal, atexit, statistics, threading, contextlib, traceback, datetime
    from concurrent.futures import ThreadPoolExecutor
    from pathlib import Path
    
    registry = {
        "acestep-v15-xl-turbo": {"name": "ACE-Step 1.5 XL Turbo", "steps": 8, "max_steps": 20, "available": True, "description": "고속 BGM 및 음악 생성"},
        "acestep-v15-xl-sft": {"name": "ACE-Step 1.5 XL SFT", "steps": 50, "max_steps": 100, "available": True, "description": "세부 설정 및 품질 우선 생성"},
        "acestep-v15-xl-base": {"name": "ACE-Step 1.5 XL Base", "available": False, "description": "고급 편집 후보"},
        "stable-audio-3-medium": {"name": "Stable Audio 3 Medium", "available": False, "description": "BGM 및 효과음 후보"},
        "stable-audio-3-sfx": {"name": "Stable Audio 3 Small SFX", "available": False, "description": "효과음 후보"},
        "yue2": {"name": "YuE2-3B", "available": False, "description": "보컬 및 커버 후보"},
        "minimax": {"name": "MiniMax Music 3", "available": False, "description": "음악 생성 후보"},
        "heartmula": {"name": "HeartMuLa 3B", "available": False, "description": "가사 및 보컬 후보"},
    }
    registry = {'ace-music-v1-flash': dict(name='ACE-Music V1 Flash', available=True, description='주력 음악 생성 모델'), **registry}
    for _key, _spec in registry.items():
        _ace = _key in ('acestep-v15-xl-turbo','acestep-v15-xl-sft')
        _spec.update(engine='ace' if _ace else _key, lyrics=_ace or _key=='ace-music-v1-flash', ai_edit=_ace, lm=_ace, min_duration=10 if _ace else 1, max_duration=380 if _key=='stable-audio-3-medium' else 600)
    class AceAdapter:
        def ready(self, manager, model):
            return manager._ace_ready(model)
        def prepare(self, manager, model, remove_weights=False):
            return manager._ace_prepare(model, remove_weights)
        def generate(self, manager, settings, loading=False):
            return manager._ace_job(settings, loading)
        def release(self, manager):
            return manager._ace_release()
    STABLE_WORKER_SOURCE = 'import sys,json,time,traceback,os\nfrom pathlib import Path\nimport threading\nparent=int(sys.argv[1])\ndef watch():\n    while os.getppid()==parent: time.sleep(2)\n    os._exit(1)\nthreading.Thread(target=watch,daemon=True).start()\nfrom stable_audio_3 import StableAudioModel\nimport torch, soundfile as sf\nmodel=None\nfor line in sys.stdin:\n    req=json.loads(Path(json.loads(line)).read_text())\n    result=Path(req[\'result_file\'])\n    start=time.monotonic()\n    tracks=[]\n    try:\n        if req.get(\'task\')==\'load\':\n            model=StableAudioModel.from_pretrained(\'medium\',device=\'cuda\')\n            out=dict(ok=True,tracks=[],generation_seconds=0)\n        else:\n            if req.get(\'seed\') is not None: raise ValueError(\'seed not verified\')\n            if not req.get(\'instrumental\',True) or req.get(\'edit_op\'): raise ValueError(\'unsupported mode\')\n            duration=float(req[\'duration\'])\n            if not 1<=duration<=380: raise ValueError(\'duration\')\n            if req.get(\'format\',\'wav\')!=\'wav\': raise ValueError(\'only wav supported\')\n            for i in range(int(req.get(\'count\',1))):\n                audio=model.generate(prompt=req[\'prompt\'],duration=duration)\n                if audio.ndim!=3 or audio.shape[0]!=1 or audio.shape[1]!=2: raise ValueError(\'unexpected audio shape\')\n                audio=audio[0].detach().float().cpu()\n                if not torch.isfinite(audio).all() or not audio.abs().max()>0: raise ValueError(\'invalid audio\')\n                path=Path(req[\'output_dir\'])/f\'track_{i+1}.wav\'\n                sf.write(str(path),audio.T.numpy(),44100,subtype=\'PCM_24\')\n                tracks.append(dict(path=str(path),sample_rate=44100,duration=audio.shape[-1]/44100,seed=None))\n            out=dict(ok=True,tracks=tracks,generation_seconds=time.monotonic()-start)\n    except Exception:\n        out=dict(ok=False,tracks=tracks,error=traceback.format_exc(),generation_seconds=time.monotonic()-start)\n        print(out["error"],file=sys.stderr,flush=True)\n    tmp=result.with_suffix(\'.tmp\');tmp.write_text(json.dumps(out));tmp.replace(result)\n'
    class StableAdapter(AceAdapter):
        def ensure_environment(self, manager):
            repo = manager.root / 'stable_audio_3'
            python = repo / '.venv/bin/python'
            probe = "import torch, torchaudio, soundfile; assert torch.__version__.split('+')[0]==torchaudio.__version__.split('+')[0]=='2.7.1'; assert torch.version.cuda=='12.8'; from stable_audio_3 import StableAudioModel; from flash_attn import flash_attn_func; q=torch.randn((1,16,2,64),device='cuda',dtype=torch.float16); assert torch.isfinite(flash_attn_func(q,q,q)).all().item(); torch.cuda.synchronize()"
            def valid():
                if not python.is_file(): return False
                try:
                    manager.command([str(python), '-c', probe], 'Stable CUDA 및 Flash Attention 검사', repo)
                    return True
                except (OSError, subprocess.SubprocessError):
                    return False
            if valid(): return python
            uv = shutil.which('uv')
            if not uv: raise RuntimeError('Stable 설치에 uv가 필요합니다.')
            manager.root.mkdir(parents=True, exist_ok=True)
            if not (repo / 'pyproject.toml').is_file():
                if repo.exists(): raise RuntimeError('불완전한 Stable 저장소: 기존 파일 보존, 수동 확인 필요')
                manager.command(['git','clone','https://github.com/Stability-AI/stable-audio-3.git',str(repo)], 'Stable 소스 설치')
            manager.command([uv,'sync','--python','3.12','--locked','--no-dev','--inexact','--no-install-package','torch','--no-install-package','torchaudio'], 'Stable 의존성 동기화', repo)
            manager.command([uv,'pip','install','--python',str(python),'--index-url','https://download.pytorch.org/whl/cu128','torch==2.7.1','torchaudio==2.7.1'], 'Stable CUDA 12.8 PyTorch 설치', repo)
            manager.command([str(python),'-c',"import torch, torchaudio; assert torch.__version__.split('+')[0]==torchaudio.__version__.split('+')[0]=='2.7.1'; assert torch.version.cuda=='12.8'; assert torch.cuda.is_available(); torch.ones(1,device='cuda'); torch.cuda.synchronize()"], 'Stable PyTorch CUDA 사전 검사', repo)
            manager.command([uv,'pip','install','--python',str(python),'ninja','packaging','setuptools','wheel','psutil'], 'Flash Attention 빌드 도구 설치', repo)
            manager.command([uv,'pip','install','--python',str(python),'--no-build-isolation','--no-deps','flash-attn==2.8.3'], 'Flash Attention 설치', repo)
            if not valid(): raise RuntimeError('Stable CUDA 검사 실패: setup.log 확인 (CUDA toolkit 및 Flash Attention GPU 호환성 확인)')
            return python
        def prepare(self, manager, model, remove_weights=False):
            if manager.ready_for(model): return
            if remove_weights: raise ValueError('Stable 캐시 삭제는 아직 지원하지 않습니다.')
            manager.check_gpu()
            python = self.ensure_environment(manager)
            manager.release()
            manager.model = model
            manager.worker_path = python.parent.parent / 'musicai_stable_worker.py'
            manager.worker_path.write_text(STABLE_WORKER_SOURCE, encoding='utf-8')
            manager.log = manager.root / ('stable_' + uuid.uuid4().hex + '.log')
            with manager.log.open('w', encoding='utf-8') as log:
                manager.proc = subprocess.Popen([str(python), '-u', str(manager.worker_path), str(os.getpid())], env=manager.env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True, encoding='utf-8', start_new_session=True)
            try:
                manager.job({'task':'load'}, loading=True)
                manager.worker_ready = True
            except BaseException:
                manager.release()
                raise
    import json, re, time, urllib.request, wave, shutil
    from pathlib import Path

    class FlashClient:
        protocol_revision = 2  # Adaptive polling; old clients must not be silently adopted.
        def __init__(self, port, timeout=900):
            if type(port) is not int or not 1<=port<=65535: raise ValueError('port')
            self.base=f'http://127.0.0.1:{port}'
            self.timeout=timeout
            self.opener=urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        def call(self,path,body=None):
            data=None if body is None else json.dumps(body,allow_nan=False).encode()
            with self.opener.open(urllib.request.Request(self.base+path,data=data,headers={'Content-Type':'application/json'}),timeout=15) as r:
                return json.loads(r.read(1024*1024))
        def generate(self, request, output):
            if self.call('/api/identity').get('service')!='acemusic': raise RuntimeError('identity')
            if self.call('/api/info').get('readiness')!='ready': raise RuntimeError('not ready')
            response=self.call('/api/sessions',request)
            return self.collect(response['id'], output)
        def collect(self, sid, output):
            if not re.fullmatch('[0-9a-f]{32}',sid): raise ValueError('session id')
            path='/api/sessions/'+sid
            deadline=time.monotonic()+self.timeout
            output=Path(output); tmp=output.with_suffix('.part')
            try:
                while True:
                    state=self.call(path)
                    status=state['status']
                    if status=='complete': break
                    if status not in ('created','queued','running','pausing'): raise RuntimeError(status)
                    if time.monotonic()>=deadline: raise TimeoutError('Flash timeout')
                    # Queue waits need fewer requests; running jobs retain low completion latency.
                    interval = 1.0 if status in ('created', 'queued', 'pausing') else .25
                    time.sleep(min(interval, max(0.0, deadline-time.monotonic())))
                with self.opener.open(self.base+path+'/wav',timeout=30) as r, tmp.open('wb') as f:
                    remaining=240*1024*1024
                    while chunk:=r.read(65536):
                        remaining-=len(chunk)
                        if remaining<0: raise ValueError('audio too large')
                        f.write(chunk)
                with wave.open(str(tmp),'rb') as w:
                    if w.getframerate()!=48000 or w.getnchannels()!=2 or not w.getnframes(): raise ValueError('invalid audio')
                    duration=w.getnframes()/48000
                    if len(w.readframes(w.getnframes()))!=w.getnframes()*2*w.getsampwidth(): raise ValueError('truncated audio')
                tmp.replace(output)
                return dict(path=str(output),duration=duration,sample_rate=48000,seed=state.get('options',{}).get('seed'))
            except BaseException:
                tmp.unlink(missing_ok=True)
                try: self.call(path+'/stop',{})
                except Exception: pass
                raise

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*args,**kwargs): return None

    """Pure request mapping; no model installation or inference."""
    import math

    def common(s, maximum):
        p=s.get('prompt'); d=s.get('duration'); seed=s.get('seed')
        if not isinstance(p,str) or not p.strip(): raise ValueError('prompt')
        if type(d) not in (int,float) or not math.isfinite(d) or not 1<=d<=maximum: raise ValueError('duration')
        if seed is not None and (type(seed) is not int or not 0<=seed<=2147483647): raise ValueError('seed')
        if s.get('edit_op') or s.get('task_type','text2music')!='text2music': raise ValueError('AI editing not enabled')
        return p,d,seed

    def flash_request(s):
        p,d,seed=common(s,600)
        lyrics='' if s.get('instrumental',True) else s.get('lyrics','')
        if not isinstance(lyrics,str) or (not s.get('instrumental',True) and not lyrics.strip()): raise ValueError('lyrics')
        out=dict(caption=p,duration=d,lyrics=lyrics)
        if seed is not None: out['seed']=seed
        return out


    class FlashTransfer:
        """Bounded, verified HTTP ranges with independent Drive checkpoints."""
        BLOCK = 32 * 1024 * 1024
        READ = 256 * 1024
        RATE = 12 * 1024 * 1024
        REPO = 'ACE-Music/ACE-Music-V1-Flash'
        HUB = 'https://huggingface.co'
        def __init__(self, manager, models):
            self.manager, self.models = manager, Path(models)
            self.fs = getattr(manager, 'debug_fs', None)
            if self.fs is None: raise RuntimeError('Flash 안전 다운로드에는 Drive 연결이 필요합니다.')
            self.lock = getattr(manager, '_flash_drive_lock', None) or threading.RLock()
            self.prefix = 'MusicAI/models/flash_chunks_v1'
        def note(self, message):
            with (self.manager.root / 'setup.log').open('a', encoding='utf-8') as out:
                out.write(f'[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] {message}\n')
                out.flush()
        @staticmethod
        def hex_digest(value, length):
            return isinstance(value, str) and len(value) == length and all(c in '0123456789abcdef' for c in value)
        def manifest(self, plan, info):
            import re
            if plan.get('source') != 'huggingface' or plan.get('repository') != self.REPO:
                raise RuntimeError('Flash 공식 Hugging Face 다운로드 계획 불일치')
            folders = plan.get('folders')
            if not isinstance(folders, list) or not folders or any(not isinstance(f, str) or not re.fullmatch(r'[A-Za-z0-9_-]+', f) for f in folders):
                raise RuntimeError('Flash 다운로드 폴더 계약 불일치')
            if not {'dit','decoder'}.issubset(folders) or not any(f == 'lm' or f.startswith('lm-') for f in folders):
                raise RuntimeError('Flash 필수 모델 폴더 누락')
            if plan.get('optional_remaining_bytes', 0) != 0:
                raise RuntimeError('추가 모델 다운로드는 지원하지 않습니다.')
            revision = info.get('sha')
            if not self.hex_digest(revision, 40): raise RuntimeError('Hub commit 확인 실패')
            files = []
            seen = set()
            for entry in info.get('siblings', []):
                name = entry.get('rfilename')
                if not isinstance(name, str) or name.split('/')[0] not in folders: continue
                if '/' not in name or any(p in ('','.','..') or '\\' in p or ':' in p for p in name.split('/')) or name in seen:
                    raise RuntimeError('Hub 경로 검증 실패')
                lfs = entry.get('lfs') or {}
                size = lfs.get('size', entry.get('size'))
                digest = lfs.get('sha256') or lfs.get('oid') or entry.get('blobId')
                kind = 'sha256' if lfs else 'git-sha1'
                if type(size) is not int or size < 0 or not self.hex_digest(digest, 64 if lfs else 40):
                    raise RuntimeError('Hub 크기/해시 누락: '+name)
                seen.add(name); files.append((name, size, digest, kind))
            if not files or {f[0].split('/')[0] for f in files} != set(folders) or sum(f[1] for f in files) != plan.get('bytes'):
                raise RuntimeError('공식 다운로드 계획과 Hub 파일 목록의 용량/폴더 불일치')
            return revision, sorted(files)
        def info(self):
            from urllib.request import urlopen, Request
            url = self.HUB+'/api/models/'+self.REPO+'/revision/main?blobs=true'
            with urlopen(Request(url, headers={'Accept':'application/json','User-Agent':'MusicAI-safe-download/7'}), timeout=30) as response:
                data = response.read(8*1024*1024+1)
            if len(data)>8*1024*1024: raise RuntimeError('Hub 목록 크기 제한 초과')
            return json.loads(data)
        def range_bytes(self, url, start, count, total):
            from urllib.request import Request, urlopen
            from urllib.error import HTTPError
            import http.client
            end = start+count-1
            for attempt in range(3):
                try:
                    req = Request(url, headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity','User-Agent':'MusicAI-safe-download/7'})
                    with urlopen(req, timeout=30) as response:
                        status = response.status
                        if status == 206:
                            if response.headers.get('Content-Range') != f'bytes {start}-{end}/{total}':
                                raise ValueError('Content-Range 불일치')
                        elif status != 200 or start != 0 or count != total:
                            raise ValueError(f'HTTP {status}: 범위 요청 미지원')
                        if response.headers.get('Content-Encoding','identity').lower() != 'identity': raise ValueError('압축된 범위 응답 거부')
                        length = response.headers.get('Content-Length')
                        if length is not None and int(length) != count: raise ValueError('Content-Length 불일치')
                        data = bytearray(); started = time.monotonic()
                        while len(data)<count:
                            piece = response.read(min(self.READ, count-len(data)))
                            if not piece: raise OSError('범위 응답 조기 종료')
                            if time.monotonic()-started>max(120,count/self.RATE*4): raise OSError('범위 응답 전체 시간 초과')
                            data.extend(piece)
                            delay = len(data)/self.RATE-(time.monotonic()-started)
                            if delay>0: time.sleep(delay)
                        if response.read(1): raise ValueError('범위 응답 길이 초과')
                        return data
                except HTTPError as exc:
                    if exc.code not in (408,429,500,502,503,504): raise RuntimeError(f'Hub HTTP {exc.code}') from None
                    self.note(f'HTTP {exc.code} 범위 재시도 {attempt+1}/3 offset={start}')
                except (OSError,http.client.HTTPException) as exc:
                    self.note(f'{type(exc).__name__} 범위 재시도 {attempt+1}/3 offset={start}')
                if attempt<2: time.sleep(2**attempt)
            raise RuntimeError(f'범위 다운로드 재시도 소진 offset={start}')
        @staticmethod
        def file_matches(path, size, digest, kind):
            import hashlib
            if not path.is_file() or path.stat().st_size != size: return False
            h = hashlib.sha256() if kind=='sha256' else hashlib.sha1(f'blob {size}\0'.encode())
            with path.open('rb') as f:
                while True:
                    data=f.read(1024*1024)
                    if not data: break
                    h.update(data)
            return h.hexdigest()==digest
        def remote_read(self, key, count):
            import hashlib
            with self.lock:
                if not self.fs.exists(key): return None
                with self.fs.open(key,'rb') as f:
                    expected=f.read(32); data=f.read(count+1)
            if len(expected)==32 and len(data)==count and hashlib.sha256(data).digest()==expected: return data
            self.note('Drive 조각 검증 실패: '+key)
            return None
        def remote_write(self, key, data):
            import hashlib
            with self.lock:
                with self.fs.open(key,'wb') as f:
                    f.write(hashlib.sha256(data).digest())
                    f.write(data)
            # A returned close is a checkpoint; restore revalidates the digest.
        def download_one(self, revision, entry):
            from urllib.parse import quote
            name,size,digest,kind=entry
            target=self.models.joinpath(*name.split('/'))
            if self.models.resolve() not in target.resolve().parents: raise RuntimeError('모델 경로 이탈')
            legacy=target.with_name(target.name+'.'+digest+'.part')
            part=target.with_name(target.name+'.'+digest+'.musicai-part')
            if part.is_symlink() or target.is_symlink(): raise RuntimeError('모델 symlink 거부')
            if self.file_matches(target,size,digest,kind):
                self.note('검증된 기존 모델 재사용: '+name); return
            target.parent.mkdir(parents=True,exist_ok=True)
            if self.file_matches(part,size,digest,kind):
                part.replace(target); self.note('검증된 이전 준비 파일 활성화: '+name); return
            if not legacy.is_symlink() and self.file_matches(legacy,size,digest,kind):
                legacy.replace(target); self.note('완전 검증된 기존 다운로드 활성화: '+name); return
            # Checkpoints are keyed by the upstream object hash, not mutable revision names.
            folder=f'{self.prefix}/{digest}-{self.BLOCK}'
            with self.lock:
                if self.fs.exists(folder+'/INVALID'): folder += '-retry'
                if self.fs.exists(folder+'/INVALID'): raise RuntimeError('두 체크포인트 세트 모두 공식 해시 불일치: '+folder)
                if not self.fs.exists(folder): self.fs.makedirs(folder,exist_ok=True)
            url=f'{self.HUB}/{self.REPO}/resolve/{revision}/{quote(name,safe="/")}'
            if part.exists() and part.stat().st_size>size:
                part.rename(part.with_name(part.name+'.oversize-'+uuid.uuid4().hex))
            with part.open('r+b' if part.exists() else 'w+b') as out:
                for start in range(0,size,self.BLOCK):
                    count=min(self.BLOCK,size-start); key=f'{folder}/{start:012d}.chunk'
                    data=self.remote_read(key,count)
                    if data is None:
                        self.note(f'HTTP 범위 시작 {name} {start}:{start+count}/{size}')
                        data=self.range_bytes(url,start,count,size)
                        # Save each block before growing the local file; no whole-file upload.
                        self.note(f'Drive 조각 저장 시작 {name} {start}:{start+count}')
                        self.remote_write(key,data)
                        self.note(f'Drive 조각 저장 완료 {name} {start}:{start+count}')
                    else:
                        self.note(f'Drive 조각 복구 {name} {start}:{start+count}')
                    out.seek(start); out.write(data); out.flush()
                    if hasattr(os,'posix_fadvise'):
                        try: os.posix_fadvise(out.fileno(),start,count,os.POSIX_FADV_DONTNEED)
                        except OSError: pass
                    self.note(f'진행 {name} {start+count}/{size} ({100*(start+count)/size:.1f}%)')
                out.truncate(size)
            if not self.file_matches(part,size,digest,kind):
                # Don't activate a corrupt file; don't repeatedly reuse the same bad chunks.
                with self.lock:
                    with self.fs.open(folder+'/INVALID','wb') as f: f.write(b'official hash mismatch')
                part.rename(part.with_name(part.name+'.bad-'+uuid.uuid4().hex))
                raise RuntimeError('최종 해시 불일치: '+name+' | 다음 실행에서 별도 검증 조각 세트 사용: '+folder)
            part.replace(target)
            self.note('공식 해시 검증 및 활성화 완료: '+name)
        def run(self, binary, repo):
            import fcntl
            self.models.mkdir(parents=True,exist_ok=True)
            # Use official selection and precision, not a guessed model file list.
            log=self.manager.root/'setup.log'
            offset=log.stat().st_size if log.exists() else 0
            self.manager.command([str(binary),'download','--models',str(self.models),'--source','huggingface','--model','flash','--dry-run','--json','--quiet'], 'Flash 다운로드 계획 확인',repo)
            with log.open('rb') as f:
                f.seek(offset); output=f.read(2*1024*1024+1)
            if len(output)>2*1024*1024: raise RuntimeError('다운로드 계획 출력 너무 큼')
            plans=[]
            for line in output.decode('utf-8','replace').splitlines():
                try:
                    obj=json.loads(line)
                    if isinstance(obj,dict) and 'folders' in obj: plans.append(obj)
                except ValueError: pass
            if len(plans)!=1: raise RuntimeError('공식 CLI JSON 계획 파싱 실패; 기본 다운로드로 자동 재시도하지 않습니다.')
            revision, files=self.manifest(plans[0],self.info())
            self.note(f'Flash revision={revision} files={len(files)} bytes={sum(f[1] for f in files)} block={self.BLOCK} rate={self.RATE}')
            self.manager.setup_phase='Flash 안전 범위 다운로드 및 Drive 체크포인트'
            with (self.models/'.acemusic-download.lock').open('a+b') as dl, (self.models/'.acemusic-models.lock').open('a+b') as use:
                fcntl.flock(dl,fcntl.LOCK_EX|fcntl.LOCK_NB)
                fcntl.flock(use,fcntl.LOCK_EX|fcntl.LOCK_NB)
                for entry in files: self.download_one(revision,entry)
            if self.info().get('sha')!=revision: raise RuntimeError('모델 Hub revision 변경: 로딩 중지')
            self.note('모든 선택 모델 파일 공식 해시 검증 완료')

    def flash_resource_snapshot(pid=None):
        """Read both cgroup generations; never substitute host memory for quota."""
        result=[]
        for process in dict.fromkeys((os.getpid(),pid)):
            if process is None: continue
            for filename in ('status','io','cgroup'):
                path=Path(f'/proc/{process}/{filename}')
                try: result.append(str(path)+'\n'+path.read_text())
                except OSError as exc: result.append(str(path)+' unavailable: '+type(exc).__name__)
        # Mount roots can differ from cgroup paths in a container namespace.
        try:
            groups=Path('/proc/self/cgroup').read_text().splitlines()
            mounts=Path('/proc/self/mountinfo').read_text().splitlines()
            found=set()
            for line in mounts:
                a,b=line.split(' - ',1); left=a.split(); right=b.split()
                if right[0] not in ('cgroup','cgroup2'): continue
                v2=right[0]=='cgroup2'
                if not v2 and 'memory' not in right[2].split(','): continue
                for group in groups:
                    _,controllers,relative=group.split(':',2)
                    if (v2 and controllers!='') or (not v2 and 'memory' not in controllers.split(',')): continue
                    mount=Path(left[4].replace('\\040',' ')); root=left[3].replace('\\040',' ')
                    suffix=relative[len(root):].lstrip('/') if root!='/' and (relative==root or relative.startswith(root+'/')) else relative.lstrip('/')
                    for directory in dict.fromkeys((mount/suffix,mount)):
                        files=('memory.current','memory.max','memory.events','memory.stat','memory.peak','memory.swap.current') if v2 else ('memory.usage_in_bytes','memory.limit_in_bytes','memory.max_usage_in_bytes','memory.failcnt','memory.oom_control','memory.stat','memory.memsw.usage_in_bytes','memory.memsw.limit_in_bytes')
                        for name in files:
                            path=directory/name
                            if path in found: continue
                            try: value=path.read_text()
                            except OSError: continue
                            found.add(path); result.append(str(path)+'\n'+value)
            if not found: result.append('cgroup memory quota/counters unavailable; /proc/meminfo is not a quota measurement')
        except (OSError,ValueError,IndexError) as exc: result.append('cgroup inspection failed: '+str(exc))
        smi=shutil.which('nvidia-smi')
        if smi:
            try:
                gpu=subprocess.run([smi,'--query-gpu=index,memory.used,memory.total,utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=3)
                result.append(f'GPU snapshot (MiB, utilization %, rc={gpu.returncode}): '+gpu.stdout+gpu.stderr)
            except (OSError,subprocess.SubprocessError) as exc: result.append('GPU snapshot unavailable: '+type(exc).__name__)
        return '\n'.join(result)+'\n'

    def flash_performance_summary(stages, samples):
        totals = {}
        for stage in stages:
            entry = totals.setdefault(stage['stage'], dict(seconds=0.0, tokens=0, observations=0))
            entry['seconds'] += stage['seconds']
            entry['tokens'] += stage.get('tokens', 0)
            entry['observations'] += 1
        for entry in totals.values():
            entry['tokens_per_second'] = entry['tokens']/entry['seconds'] if entry['tokens'] and entry['seconds'] > 0 else None
        devices = {}
        for sample in samples:
            for gpu in sample['gpus']:
                devices.setdefault(gpu['uuid'], []).append((sample['seconds'], gpu))
        summaries = {}
        for uid, rows in devices.items():
            rows.sort(key=lambda row: row[0])
            covered = idle = weighted = 0.0
            for (t, gpu), (end, _) in zip(rows, rows[1:]):
                dt = end-t
                if not 0 < dt <= 5: continue  # do not extrapolate across missing samples
                covered += dt
                idle += dt if gpu['utilization'] == 0 else 0
                weighted += dt*gpu['utilization']
            summaries[uid] = dict(samples=len(rows), peak_used_mib=max(g['used_mib'] for _,g in rows), covered_seconds=covered, estimated_idle_seconds=idle, estimated_mean_utilization=weighted/covered if covered else None)
        return dict(stage_totals=totals, gpu_by_uuid=summaries, idle_method='left sample hold; gaps over 5s excluded', stage_times_may_overlap=True)

    class FlashPerformance:
        # Bounded, job-scoped sampling; never changes generation settings.
        def __init__(self, manager):
            self.manager = manager
            self.started = time.monotonic()
            self.stop = threading.Event()
            self.samples = []
            self.errors = 0
            self.path = manager.log
            self.offset = self.path.stat().st_size if self.path and self.path.is_file() else None
            self.thread = threading.Thread(target=self.sample, daemon=True, name='MusicAI-performance')
        def sample(self):
            while not self.stop.is_set():
                try:
                    raw = subprocess.run(['nvidia-smi','--query-gpu=index,uuid,memory.used,memory.total,utilization.gpu','--format=csv,noheader,nounits'], capture_output=True, text=True, check=True, timeout=3).stdout
                    gpus = []
                    for line in raw.splitlines():
                        idx, uid, used, total, util = [x.strip() for x in line.split(',')]
                        gpus.append(dict(index=int(idx), uuid=uid, used_mib=int(used), total_mib=int(total), utilization=int(util)))
                    ram = None
                    try:
                        for line in Path('/proc/meminfo').read_text().splitlines():
                            if line.startswith('MemAvailable:'): ram = int(line.split()[1])*1024
                    except OSError: pass
                    if len(self.samples)<3600: self.samples.append(dict(seconds=time.monotonic()-self.started,gpus=gpus,ram_available_bytes=ram))
                except Exception: self.errors += 1
                if self.stop.wait(2): break
        def finish(self):
            self.stop.set()
            self.thread.join(4)
            import re
            stages = []
            workers = []
            log_status = 'unavailable'
            if self.offset is not None and self.path == self.manager.log:
                with self.path.open('rb') as f:
                    size = self.path.stat().st_size
                    if self.offset <= size and size-self.offset <= 8_000_000:
                        f.seek(self.offset)
                        for line in f.read(size-self.offset).decode('utf-8','replace').splitlines():
                            m = re.search(r'(plan|abc|music) finished \([^)]*\): (\d+) tokens in ([\d.]+) s \(([\d.]+) tok/s\)',line)
                            if m: stages.append(dict(stage=m[1],tokens=int(m[2]),seconds=float(m[3]),tokens_per_second=float(m[4])))
                            if 'worker ready:' in line: workers.append(line[:500])
                            m = re.search(r'(DiT|decoder) window .* in ([\d.]+) s',line)
                            if m: stages.append(dict(stage=m[1],seconds=float(m[2])))
                        log_status = 'job_slice'
            return dict(schema=2, summary=flash_performance_summary(stages, self.samples), last_prepare_wall_seconds=getattr(self.manager, "flash_last_setup_seconds", None), elapsed_seconds=time.monotonic()-self.started, requested_profile=getattr(self.manager,'flash_requested_profile',None), effective_profile=getattr(self.manager,'flash_effective_profile',None), observed_lm_backend=flash_backend_evidence(workers), stages=stages, workers=workers, log_status=log_status, samples=list(self.samples), sample_errors=self.errors, sampler_stopped=not self.thread.is_alive())

    def flash_backend_evidence(lines):
        import ast
        observed = []
        for line in lines:
            if 'lm worker ready: ' not in line: continue
            try:
                data = ast.literal_eval(line.split('lm worker ready: ', 1)[1].strip())
                backend = data.get('backend') if isinstance(data, dict) else None
                if backend in ('transformers', 'vllm'): observed.append(backend)
            except (ValueError, SyntaxError): pass
        return observed[-1] if observed and len(set(observed)) == 1 else 'unknown'

    class FlashAdapter:
        @staticmethod
        def profile(value):
            profiles = {'safe': ('transformers', True, True), 'async': ('transformers', True, False), 'vllm-staged': ('vllm', True, True), 'vllm-async': ('vllm', True, False), 'vllm-dspark': ('vllm', True, False), 'vllm-resident': ('vllm', False, False)}
            if value not in profiles: raise ValueError('Unsupported Flash profile: ' + str(value))
            return profiles[value]
        def launch_options(self, manager, binary, repo, python, models, port, profile_override=None):
            name = profile_override if profile_override is not None else getattr(manager, 'flash_requested_profile', 'safe')
            backend, staged, sync = self.profile(name)
            env = dict(manager.env, ACEMUSIC_PYTHON=str(python), XDG_CONFIG_HOME=str(repo/'musicai_config'))
            env.pop('ACEMUSIC_HOST', None)
            env.update(ACEMUSIC_AUTO_CONFIG='0', PYTHONUNBUFFERED='1', PYTHONFAULTHANDLER='1')
            if sync: env['CUDA_LAUNCH_BLOCKING'] = '1'
            else:
                # Explicitly disable synchronization even if a launcher supplies a default.
                env['CUDA_LAUNCH_BLOCKING'] = '0'
            args = [str(binary), 'serve', '--port', str(port), '--models', str(models), '--out', str(repo/'outputs'), '--backend', 'pytorch', '--lm-backend', backend, '--lm-device', 'cuda']
            if staged: args.append('--staged')
            version = 'unprobed'
            if name != 'safe':
                version = subprocess.run([str(binary), '--version'], cwd=repo, env=env, capture_output=True, text=True, check=True, timeout=30).stdout.strip()
                help_text = subprocess.run([str(binary), 'serve', '--help'], cwd=repo, env=env, capture_output=True, text=True, check=True, timeout=30).stdout
                if not version or not all(flag in help_text for flag in ('--lm-backend', '--lm-device', '--staged')) or backend not in help_text:
                    raise RuntimeError('Flash experimental CLI support not verified')
            precision = 'auto'
            if backend == 'vllm':
                # Fail closed rather than silently selecting a lower precision.
                import re
                if not re.search(r'(?<![\w-])--precision(?![\w-])', help_text) or not re.search(r'\bbf16\b', help_text, re.I):
                    raise RuntimeError('Flash vLLM BF16 CLI support not verified')
                args.extend(['--precision', 'bf16'])
                precision = 'bf16'
            draft_identity = None
            if name == 'vllm-dspark':
                if not re.search(r'(?<![\w-])--drafter(?![\w-])', help_text):
                    raise RuntimeError('Flash DSpark CLI support not verified')
                drafter = models / 'drafter'
                files = [drafter / 'config.json', drafter / 'model.safetensors']
                if not all(p.is_file() and p.stat().st_size > 0 for p in files):
                    raise RuntimeError('Flash DSpark assets missing; prepare compatible drafter separately')
                import json
                try:
                    config = json.loads(files[0].read_text(encoding='utf-8'))
                    if not isinstance(config, dict) or not config:
                        raise ValueError('empty or invalid config')
                    with files[1].open('rb') as stream:
                        header_size = int.from_bytes(stream.read(8), 'little')
                        if not 2 <= header_size <= min(100_000_000, files[1].stat().st_size - 8):
                            raise ValueError('invalid safetensors header length')
                        header = json.loads(stream.read(header_size))
                        if not isinstance(header, dict) or not any(k != '__metadata__' for k in header):
                            raise ValueError('no tensor entries')
                except (OSError, ValueError, TypeError) as exc:
                    raise RuntimeError('Flash DSpark assets invalid: ' + str(exc)) from exc
                args.extend(['--drafter', str(drafter)])
                draft_identity = tuple((str(p.resolve()), p.stat().st_size, p.stat().st_mtime_ns) for p in files)
            resident_budget = None
            if name == 'vllm-resident':
                # Explicit operator-supplied measured budget, never infer from GPU capacity.
                if not re.search(r'(?<![\w-])--kv-cache-memory-bytes(?![\w-])', help_text):
                    raise RuntimeError('Flash resident cache CLI support not verified')
                keys = ('MUSICAI_RESIDENT_LM_MIB', 'MUSICAI_RESIDENT_AUDIO_MIB', 'MUSICAI_RESIDENT_CACHE_MIB', 'MUSICAI_RESIDENT_HEADROOM_MIB')
                try:
                    lm, audio, cache, headroom = (int(env[k]) for k in keys)
                    if min(lm, audio, cache, headroom) <= 0: raise ValueError()
                except (KeyError, ValueError, TypeError):
                    raise RuntimeError('Flash resident requires measured positive MiB budgets')
                raw = subprocess.run(['nvidia-smi', '--query-gpu=uuid,memory.free,memory.total', '--format=csv,noheader,nounits'], env=env, capture_output=True, text=True, check=True, timeout=5).stdout
                rows = [line.split(',') for line in raw.splitlines() if line.strip()]
                if len(rows) != 1 or len(rows[0]) != 3:
                    raise RuntimeError('Flash resident requires one unambiguous GPU')
                gpu, free, total = (v.strip() for v in rows[0])
                try: free, total = int(free), int(total)
                except ValueError: raise RuntimeError('Flash resident GPU memory unavailable')
                if not gpu.startswith('GPU-') or not 0 < free <= total or lm+audio+cache+headroom > free:
                    raise RuntimeError('Flash resident insufficient measured free VRAM')
                if env.get('CUDA_VISIBLE_DEVICES') not in (None, '', '0', gpu):
                    raise RuntimeError('Flash resident ambiguous CUDA device selection')
                if env.get('CUDA_VISIBLE_DEVICES') == '':
                    raise RuntimeError('Flash resident CUDA device hidden')
                args.extend(['--kv-cache-memory-bytes', str(cache*1048576)])
                resident_budget = (gpu, lm, audio, cache, headroom)
            stat = binary.stat()
            fingerprint = (name, backend, staged, sync, str(models.resolve()), version, stat.st_size, stat.st_mtime_ns, precision)
            if draft_identity is not None: fingerprint += (draft_identity,)
            if resident_budget is not None: fingerprint += (resident_budget,)
            return args, env, fingerprint
        def ensure_environment(self, manager, allow_install=True):
            repo = manager.root / 'ace_music_flash'
            python = repo / '.venv/bin/python'
            binary = repo / 'target/release/acemusic'
            probe = "import torch, vllm, acemusic; assert torch.cuda.is_available(); x=torch.ones(1,device='cuda'); assert x.item()==1; torch.cuda.synchronize()"
            def valid():
                if not python.is_file() or not binary.is_file(): return False
                try:
                    manager.command([str(python), '-c', probe], 'Flash CUDA 환경 검사', repo)
                    manager.command([str(binary), '--help'], 'Flash 실행 파일 검사', repo)
                    return True
                except (OSError, subprocess.SubprocessError):
                    return False
            if valid(): return repo, python, binary
            if not allow_install: raise RuntimeError("Flash preflight failed; live environment preserved")
            uv = shutil.which('uv', path=manager.env.get('PATH'))
            cargo = shutil.which('cargo', path=manager.env.get('PATH'))
            if not uv: raise RuntimeError('Flash 설치에 uv가 필요합니다.')
            cargo_home = Path(manager.env.get('CARGO_HOME') or str(Path.home() / '.cargo'))
            cargo_bin = cargo_home / 'bin'
            manager.env['PATH'] = str(cargo_bin) + os.pathsep + manager.env.get('PATH', os.defpath)
            cargo = shutil.which('cargo', path=manager.env['PATH'])
            if not cargo:
                curl = shutil.which('curl', path=manager.env['PATH'])
                if not curl: raise RuntimeError('Rust 자동 설치에 curl이 필요합니다.')
                import tempfile
                with tempfile.TemporaryDirectory(prefix='musicai-rust-') as temp:
                    installer = str(Path(temp) / 'rustup.sh')
                    manager.command([curl, '--proto', '=https', '--tlsv1.2', '-fsSL', 'https://sh.rustup.rs', '-o', installer], 'Rust 설치 프로그램 다운로드')
                    manager.command(['/bin/sh', installer, '-y', '--profile', 'minimal', '--no-modify-path'], 'Rust 및 Cargo 설치')
                cargo = shutil.which('cargo', path=manager.env['PATH'])
            if not cargo: raise RuntimeError('Cargo 설치 후 실행 파일을 찾지 못했습니다.')
            manager.command([cargo, '--version'], 'Cargo 실행 검사')
            manager.root.mkdir(parents=True, exist_ok=True)
            if not (repo / 'pyproject.toml').is_file():
                if repo.exists(): raise RuntimeError('불완전한 Flash 저장소: 기존 파일 보존')
                manager.command(['git','clone','https://github.com/ACE-Music/ACE-Music-V1-Flash.git',str(repo)], 'Flash 소스 설치')
            if not (repo / 'uv.lock').is_file() or not (repo / 'Cargo.lock').is_file():
                raise RuntimeError('Flash 잠금 파일 누락')
            manager.env.update(UV_CONCURRENT_DOWNLOADS='2', UV_CONCURRENT_BUILDS='1', UV_CONCURRENT_INSTALLS='1', CARGO_BUILD_JOBS='1', MAX_JOBS='1', CMAKE_BUILD_PARALLEL_LEVEL='1')
            manager.command([uv,'sync','--locked','--extra','pytorch','--extra','vllm'], 'Flash Python 설치', repo)
            manager.command([cargo,'build','--release','--locked','--jobs','1'], 'Flash Rust 빌드', repo)
            if not valid(): raise RuntimeError('Flash 설치 검사 실패: setup.log 확인')
            return repo, python, binary
        def ready(self, manager, model):
            client = getattr(manager, 'flash_client', None)
            proc = getattr(manager, 'flash_proc', None)
            if manager.model != model or not manager.worker_ready or client is None: return False
            if proc is not None and proc.poll() is not None: return False
            try:
                return client.call('/api/identity').get('service') == 'acemusic' and client.call('/api/info').get('readiness') == 'ready'
            except Exception: return False
        def prepare(self, manager, model, remove_weights=False, _profile_override=None, _explicit_switch=False):
            if remove_weights: raise ValueError('Flash cache removal not supported')
            requested = _profile_override if _profile_override is not None else getattr(manager, 'flash_requested_profile', 'safe')
            self.profile(requested)
            if _explicit_switch and (os.environ.get("MUSICAI_FLASH_PORT") is not None or (manager.flash_client is not None and manager.flash_proc is None)):
                raise RuntimeError("External Flash service cannot be switched")
            if self.ready(manager, model) and (not _explicit_switch or (getattr(manager, 'flash_effective_profile', None) == requested and getattr(manager, 'flash_fallback_from', None) is None)):
                effective = getattr(manager, 'flash_effective_profile', None)
                if effective != requested and not (requested == 'safe' and effective in (None, 'unknown')) and not (effective == 'safe' and getattr(manager, 'flash_fallback_from', None) == requested):
                    raise RuntimeError('Flash profile change requires explicit model release first')
                manager.reused_worker = True
                manager.setup_phase = '기존 GPU 모델 재사용 · 다운로드 및 로딩 생략'
                return
            external = os.environ.get('MUSICAI_FLASH_PORT')
            if external is not None:
                if _profile_override is not None: raise RuntimeError('External service cannot be used for fallback')
                if requested != 'safe': raise RuntimeError('External Flash profile cannot be verified or changed')
                client = FlashClient(int(external))
                if client.call('/api/identity').get('service') != 'acemusic' or client.call('/api/info').get('readiness') != 'ready':
                    raise RuntimeError('Flash external service not ready')
                manager.release()
                manager.flash_last_exit = None
                manager.model, manager.flash_client, manager.worker_ready = model, client, True
                manager.flash_effective_profile = 'unknown'
                return
            manager.check_gpu()
            repo, python, binary = self.ensure_environment(manager, allow_install=False) if _explicit_switch else self.ensure_environment(manager)
            models = repo / 'models'
            manager.setup_phase = 'Flash 모델 다운로드 시작'
            FlashTransfer(manager, models).run(binary, repo)
            import socket
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            client = FlashClient(port)
            args, env, fingerprint = self.launch_options(manager, binary, repo, python, models, port, profile_override=_profile_override)
            with (manager.root / 'setup.log').open('a', encoding='utf-8') as diagnostic:
                diagnostic.write('Flash requested profile: ' + repr(fingerprint) + '\n')
            manager.release()
            manager.model = model
            manager.flash_client = None
            manager.flash_last_exit = None
            manager.worker_ready = False
            try:
                if requested == 'vllm-resident':
                    # Revalidate the measured budget after release, before allocating GPU memory.
                    fresh_args, fresh_env, fresh_fingerprint = self.launch_options(manager, binary, repo, python, models, port, profile_override=_profile_override)
                    if fresh_fingerprint != fingerprint:
                        raise RuntimeError('Flash resident launch identity changed after preflight')
                    args, env = fresh_args, fresh_env
                manager.log = repo / ('musicai_service_' + uuid.uuid4().hex + '.log')
                with manager.log.open('w') as log:
                    log.write('Flash launch: ' + repr(fingerprint) + '\n'); log.flush()
                    manager.flash_proc = subprocess.Popen(args, cwd=repo, env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                manager.setup_phase = 'Flash 서비스 및 GPU 모델 로딩'
                deadline = time.monotonic()+900
                while time.monotonic() < deadline:
                    if manager.flash_proc.poll() is not None: raise RuntimeError('Flash service exited: ' + str(manager.log))
                    try:
                        identity = client.call('/api/identity')
                        info = client.call('/api/info') if identity.get('service') == 'acemusic' else {}
                    except (OSError, ValueError):
                        time.sleep(.5); continue
                    if identity.get('service') != 'acemusic': raise RuntimeError('Flash port collision')
                    if info.get('readiness') == 'failed': raise RuntimeError('Flash model load failed')
                    if info.get('readiness') == 'ready':
                        manager.flash_client, manager.worker_ready = client, True
                        observed = flash_backend_evidence(manager.log.read_text(encoding='utf-8', errors='replace').splitlines())
                        if observed != 'unknown' and observed != fingerprint[1]:
                            raise RuntimeError('Flash worker backend mismatch: expected '+fingerprint[1]+', observed '+observed)
                        manager.flash_effective_profile = requested
                        manager.flash_fallback_from = getattr(manager, 'flash_requested_profile', None) if _profile_override is not None else None
                        manager.flash_launch_fingerprint = fingerprint
                        return
                    time.sleep(.5)
                raise TimeoutError('Flash startup timeout')
            except BaseException as exc:
                failure = traceback.format_exc()
                try:
                    self.release(manager)
                except BaseException as cleanup:
                    raise RuntimeError('Flash startup and cleanup failed; fallback blocked\n' + failure) from cleanup
                if not isinstance(exc, Exception) or requested == 'safe':
                    raise
                if manager.flash_proc is not None or manager.flash_client is not None:
                    raise RuntimeError('Flash cleanup not confirmed; fallback blocked') from exc
                with (manager.root / 'setup.log').open('a', encoding='utf-8') as diagnostic:
                    diagnostic.write('Experimental startup failed; one safe fallback\n' + failure + '\n')
                try:
                    self.prepare(manager, model, False, _profile_override='safe')
                except Exception as recovery:
                    raise RuntimeError('Flash experimental startup failed; safe recovery also failed\n'+failure) from recovery
                manager.setup_phase = '실험 모드 실패 · 안정 모드 복구 완료'
        def release(self, manager):
            manager.worker_ready = False
            manager.reused_worker = False
            proc = getattr(manager, 'flash_proc', None)
            if proc is not None:
                # Signal the owned process group even if its leader already exited.
                try: os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError: pass
                try: proc.wait(timeout=45)
                except subprocess.TimeoutExpired: pass
                try: os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError: pass
                proc.wait(timeout=10)
                deadline = time.monotonic() + 10
                while True:
                    try: os.killpg(proc.pid, 0)
                    except ProcessLookupError: break
                    if time.monotonic() >= deadline:
                        raise RuntimeError('Flash process group still exists; ownership retained')
                    time.sleep(.1)
                manager.flash_last_exit = proc.poll()
                manager.flash_proc = None
            manager.flash_client = None
            manager.flash_effective_profile = None
            manager.flash_fallback_from = None
            manager.flash_launch_fingerprint = None
        def generate(self, manager, settings, loading=False):
            monitor = None
            try:
                monitor = FlashPerformance(manager)
                monitor.thread.start()
            except Exception: monitor = None
            try:
                result = self._generate_measured(manager, settings, loading)
            finally:
                if monitor is not None:
                    try:
                        metrics = monitor.finish()
                        folder = manager.root / 'debug'
                        folder.mkdir(parents=True, exist_ok=True)
                        path = folder / ('performance_' + uuid.uuid4().hex + '.json')
                        path.write_text(json.dumps(metrics, ensure_ascii=False), encoding='utf-8')
                        if getattr(manager,'debug_fs',None) is not None:
                            fs = manager.debug_fs
                            fs.makedirs('MusicAI/logs', exist_ok=True)
                            with fs.open('MusicAI/logs/'+path.name,'wb') as dst: dst.write(path.read_bytes())
                    except Exception: pass
            return result
        def _generate_measured(self, manager, settings, loading=False):
            if loading or not self.ready(manager, manager.model): raise RuntimeError('Flash not ready')
            if settings.get('format','wav') != 'wav': raise ValueError('Flash candidate supports WAV only')
            count = settings.get('count',1)
            if type(count) is not int or not 1 <= count <= 10: raise ValueError('count')
            requests = [flash_request(dict(settings, seed=None if settings.get('seed') is None else settings['seed']+i)) for i in range(count)]
            # Only resident mode explicitly requests native streaming. Staged modes retain legacy API behavior.
            if getattr(manager, 'flash_effective_profile', None) == 'vllm-resident':
                requests = [dict(request, streaming=True) for request in requests]
            job = manager.root / 'outputs' / uuid.uuid4().hex
            job.mkdir(parents=True)
            start = time.monotonic()
            tracks = []
            # Explicit opt-in only; installed API support must be verified by operator.
            if count > 1 and os.environ.get('MUSICAI_FLASH_BATCH') == '1':
                try:
                    client = manager.flash_client
                    if getattr(manager, 'flash_effective_profile', None) not in ('vllm-staged', 'vllm-async'):
                        raise RuntimeError('Batch requires an eligible vLLM profile')
                    if getattr(manager, 'flash_proc', None) is None or manager.flash_proc.poll() is not None:
                        raise RuntimeError('Batch requires an owned live service')
                    if client.call('/api/identity').get('service') != 'acemusic' or client.call('/api/info').get('readiness') != 'ready':
                        raise RuntimeError('Flash not ready')
                    seen_sessions = set()
                    for offset in range(0, count, 2):
                        size = min(2, count-offset)
                        if size == 1:
                            track = client.generate(requests[offset], job / f'track_{offset+1}.wav')
                            if requests[offset].get('seed') is not None and track.get('seed') != requests[offset]['seed']:
                                (job / f'track_{offset+1}.wav').unlink(missing_ok=True)
                                raise RuntimeError('Unexpected returned seed')
                            tracks.append(track)
                            continue
                        response = client.call('/api/sessions', dict(requests[offset], batch=size, concurrency=size))
                        ids = response.get('batch')
                        if not isinstance(ids, list) or len(ids) != size or any(not isinstance(x,str) or not re.fullmatch('[0-9a-f]{32}',x) for x in ids) or len(set(ids)) != size or response.get('id') != ids[0]:
                            raise RuntimeError('Unexpected batch response; no automatic resubmission')
                        if seen_sessions.intersection(ids):
                            raise RuntimeError('Repeated batch session ID; no automatic resubmission')
                        seen_sessions.update(ids)
                        errors = []
                        for j, sid in enumerate(ids):
                            try:
                                track = client.collect(sid, job / f'track_{offset+j+1}.wav')
                                expected = requests[offset+j].get('seed')
                                if expected is not None and track.get('seed') != expected:
                                    (job / f'track_{offset+j+1}.wav').unlink(missing_ok=True)
                                    raise RuntimeError('Unexpected batch seed; no automatic resubmission')
                                tracks.append(track)
                            except Exception:
                                errors.append(traceback.format_exc())
                        if errors:
                            return dict(ok=False, tracks=tracks, error='\n'.join(errors), generation_seconds=time.monotonic()-start)
                    return dict(ok=True, tracks=tracks, generation_seconds=time.monotonic()-start)
                except Exception:
                    return dict(ok=False, tracks=tracks, error=traceback.format_exc(), generation_seconds=time.monotonic()-start)
            for i, request in enumerate(requests):
                try:
                    track = manager.flash_client.generate(request, job / f'track_{i+1}.wav')
                    if request.get('seed') is not None and track.get('seed') != request['seed']:
                        (job / f'track_{i+1}.wav').unlink(missing_ok=True)
                        raise RuntimeError('Unexpected returned seed; no automatic resubmission')
                    tracks.append(track)
                except Exception:
                    return dict(ok=False, tracks=tracks, error=traceback.format_exc(), generation_seconds=time.monotonic()-start)
            return dict(ok=True, tracks=tracks, generation_seconds=time.monotonic()-start)

    class Manager:
        def __init__(self):
            self.operation_lock = threading.RLock()
            self.retired = False
            self.cpu_lock = threading.RLock()
            self.adapters = {'ace': AceAdapter(), 'stable-audio-3-medium': StableAdapter(), 'ace-music-v1-flash': FlashAdapter()}
            self.root = Path('/tmp/MusicAIStudio')
            self.repo = self.root / 'ACE-Step-1.5'
            self.lm = 'acestep-5Hz-lm-4B'
            self.proc = None
            self.flash_proc = self.flash_client = None
            self.flash_requested_profile = os.environ.get("MUSICAI_FLASH_PROFILE", "safe")
            FlashAdapter.profile(self.flash_requested_profile)
            self.flash_effective_profile = self.flash_launch_fingerprint = None
            self.flash_fallback_from = None
            self.worker_ready = False
            self.reused_worker = False
            self.model = None
            self.log = None
            self.history = {}
            self.active_model = None
            self.selection_error = None
            self.setup_thread = None
            self.setup_phase = "대기"
            self.setup_started = None
            self.setup_result = None
            self.last_selection = None
            self.last_generation = None
            self.last_switch = None
            self.view = None
            self.gen_thread = None
            self.gen_status = ('대기', 0, '측정 전')
            self.gen_started = None
            self.gen_result = None
            self.result_archive = {}
            self.archive_warning = ""
            self.restore_results()
            self.preferences = dict(accent='기본', density='표준', duration='120', count='2', format='wav', auto_save=True, theme='시스템')
            self.preferences_warning = ''
            self.batch_index = 1
            self.batch_total = 1
            self.last_edit_load = None
            self.last_edit_run = None
            self.upload_status = (0, 0, 0, 0)  # saved, failed, queued, requested
            self.last_exit = None
            self.log_status = "로그 저장 대기"
            self.env = dict(os.environ)
            self.env.pop('VIRTUAL_ENV', None)
            self.env.pop('PYTHONPATH', None)
            self.env.pop('UV_PROJECT_ENVIRONMENT', None)
            self.env['UV_PYTHON_PREFERENCE'] = 'only-managed'
            self.env['PYTHONUNBUFFERED'] = '1'
        def restore_results(self):
            # Local session manifests: no audio copying and no automatic deletion.
            folder = self.root / 'result_history'
            for manifest in sorted(folder.glob('*.json')):
                try:
                    record = json.loads(manifest.read_text(encoding='utf-8'))
                    if record.get('archive_id') != manifest.stem or len(manifest.stem)!=32 or any(c not in '0123456789abcdef' for c in manifest.stem) or not isinstance(record.get('tracks'), list) or not record['tracks'] or any(k not in record for k in ('ok','generation_seconds','save_seconds','wall_seconds','saved','failed','debug','error')):
                        raise ValueError('잘못된 결과 기록')
                    for track in record['tracks']:
                        if not isinstance(track,dict) or not isinstance(track.get('path'),str) or not isinstance(track.get('storage'),str): raise ValueError('잘못된 음원 기록')
                        path = Path(track['path']).resolve()
                        if not path.is_relative_to(self.root.resolve()):
                            raise ValueError('결과 경로가 임시 저장소 밖입니다.')
                    self.result_archive[manifest.stem] = record
                except Exception:
                    self.archive_warning = '일부 로컬 결과 기록을 읽지 못했습니다. 기존 파일은 유지됩니다.'
        def remember_result(self, record):
            if not record or not record.get('tracks'): return
            key = record.get('archive_id') or uuid.uuid4().hex
            if not isinstance(key,str) or len(key)!=32 or any(c not in '0123456789abcdef' for c in key): key=uuid.uuid4().hex
            record['archive_id'] = key
            record.setdefault('archived_at', datetime.datetime.now(datetime.timezone.utc).isoformat())
            self.result_archive[key] = record
            try:
                folder = self.root / 'result_history'
                folder.mkdir(parents=True, exist_ok=True)
                dest = folder / (key + '.json')
                temp = folder / (key + '.tmp')
                temp.write_text(json.dumps(record, ensure_ascii=False, default=str), encoding='utf-8')
                temp.replace(dest)
            except Exception as exc:
                self.archive_warning = '결과 기록 저장 실패 (현재 메모리 및 음원 유지): ' + str(exc)
        def available_results(self):
            return sorted(self.result_archive.values(), key=lambda r: (r.get('archived_at',''),r['archive_id']), reverse=True)
        def read_json_file(self, fs, path, limit=2_000_000):
            if fs is None: raise RuntimeError('Google Drive 연결 없음')
            if hasattr(fs,'invalidate_cache'): fs.invalidate_cache(path.rsplit('/',1)[0])
            if not fs.exists(path): return None
            with fs.open(path,'rb') as stream: raw=stream.read(limit+1)
            if len(raw)>limit: raise ValueError('설정 파일이 너무 큽니다.')
            data=json.loads(raw.decode('utf-8'))
            if not isinstance(data,dict): raise ValueError('잘못된 JSON 설정 파일입니다.')
            return data
        def write_config(self, fs, filename, data):
            if self.gen_thread is not None and self.gen_thread.is_alive(): raise RuntimeError('작업 완료 후 저장하세요.')
            if self.setup_thread is not None and self.setup_thread.is_alive(): raise RuntimeError('모델 준비 완료 후 저장하세요.')
            if fs is None: raise RuntimeError('Google Drive 연결 없음')
            folder='MusicAI/config'
            if not fs.exists(folder): fs.makedirs(folder,exist_ok=True)
            raw=json.dumps(data,ensure_ascii=False).encode('utf-8')
            if len(raw)>2_000_000: raise ValueError('설정 파일이 너무 큽니다.')
            with fs.open(folder+'/'+filename,'wb') as stream: stream.write(raw)
            if self.read_json_file(fs,folder+'/'+filename)!=data: raise RuntimeError('설정 저장 후 확인 실패')
        def validate_preferences(self, data):
            data=dict(data,theme=data.get('theme','시스템'))
            choices={'theme':('시스템','밝은 카드','어두운 카드'),'accent':('기본','블루','민트','보라'),'density':('표준','간결'),'duration':('30','60','120','180'),'count':('1','2','4'),'format':('wav','flac','mp3')}
            if any(data.get(k) not in v for k,v in choices.items()) or type(data.get('auto_save')) is not bool: raise ValueError('지원하지 않는 사용자 설정입니다.')
            return {k:data[k] for k in (*choices,'auto_save')}
        def load_preferences(self, fs):
            try:
                data=self.read_json_file(fs,'MusicAI/config/studio_preferences_v1.json')
                if data is not None: self.preferences=self.validate_preferences(data)
            except Exception as exc: self.preferences_warning='사용자 설정 읽기 실패 · 기본값 사용: '+str(exc)
        def save_preferences(self, fs, data):
            data=self.validate_preferences(data)
            self.write_config(fs,'studio_preferences_v1.json',data)
            self.preferences=data
            self.preferences_warning=''
        def valid_library_path(self, path):
            from pathlib import PurePosixPath
            if not isinstance(path,str): return False
            p=PurePosixPath(path)
            return str(p)==path and len(p.parts)==3 and p.parts[:2]==('MusicAI','outputs') and p.suffix.lower() in ('.wav','.flac','.mp3','.ogg','.m4a','.aac') and '\\' not in path
        def load_catalog(self, fs):
            data=self.read_json_file(fs,'MusicAI/config/library_catalog_v1.json')
            if data is None: return {}
            if data.get('version')!=1 or not isinstance(data.get('entries'),dict): raise ValueError('라이브러리 분류 파일 형식 오류')
            for path,entry in data['entries'].items():
                if not self.valid_library_path(path) or not isinstance(entry,dict) or type(entry.get('favorite')) is not bool or not isinstance(entry.get('tags'),str) or not isinstance(entry.get('note'),str): raise ValueError('라이브러리 분류 항목 오류')
            return data['entries']
        def save_catalog_entry(self, fs, path, values):
            if self.gen_thread is not None and self.gen_thread.is_alive(): raise RuntimeError('작업 완료 후 저장하세요.')
            if fs is None: raise RuntimeError('Google Drive 연결 없음')
            if not self.valid_library_path(path) or not fs.exists(path): raise ValueError('라이브러리 음원 경로를 확인하세요.')
            tags=', '.join(dict.fromkeys(t.strip() for t in values['tags'].split(',') if t.strip()))
            note=values['note'].strip()
            if len(tags)>250 or len(note)>1000: raise ValueError('태그는 250자, 메모는 1000자 이하입니다.')
            entries=self.load_catalog(fs)
            entries[path]=dict(favorite=bool(values['favorite']),tags=tags,note=note)
            self.write_config(fs,'library_catalog_v1.json',dict(version=1,entries=entries))
            return entries[path]
        def tail(self, path=None):
            path = path or self.log
            if path is None or not path.exists():
                return ''
            with path.open('rb') as f:
                f.seek(max(0, path.stat().st_size - 8000))
                return f.read().decode('utf-8', 'replace')
        def save_debug(self, fs, event, detail="", include_history=False):
            stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            name = f'{stamp}_{event}_{uuid.uuid4().hex[:6]}.log'
            local = self.root / 'debug' / name
            remote = 'MusicAI/logs/' + name
            try:
                local.parent.mkdir(parents=True, exist_ok=True)
                code = self.process_exit(self.model)
                parts = [f'MusicAI v1.7 alpha.1 | {stamp} | {event}',
                         f'model={self.model} | active_model={self.active_model} | exit_code={code}',
                         f'setup_phase={self.setup_phase}', str(detail)]
                paths = [self.root / 'setup.log', self.log]
                if include_history:
                    paths += sorted(self.root.glob('worker_*.log'), key=lambda p:p.stat().st_mtime)[-3:]
                for path in dict.fromkeys(p for p in paths if p is not None):
                    if path.is_file():
                        with path.open('rb') as f:
                            size = path.stat().st_size
                            f.seek(max(0, size-2_000_000))
                            parts += [f'--- {path.name} ({size} bytes; last 2 MB max) ---', f.read().decode('utf-8','replace')]
                local.write_text('\n\n'.join(parts), encoding='utf-8')
                if fs is None: raise RuntimeError('Google Drive 연결 없음')
                if not fs.exists('MusicAI/logs'):
                    fs.makedirs('MusicAI/logs', exist_ok=True)
                with local.open('rb') as src, fs.open(remote, 'wb') as dst:
                    shutil.copyfileobj(src, dst, 1024*1024)
                self.log_status = '디버그 로그 저장: ' + remote
            except Exception as exc:
                self.log_status = f'로그 Drive 저장 실패: {exc} | 로컬: {local}'
            return self.log_status
        def command(self, args, title, cwd=None):
            self.root.mkdir(parents=True, exist_ok=True)
            log = self.root / 'setup.log'
            self.setup_phase = title
            with log.open('a', encoding='utf-8') as stream:
                stream.write('\n' + repr(args) + '\n'); stream.flush()
                if not title.startswith('Flash'):
                    subprocess.run(args, cwd=cwd, env=self.env, stdout=stream, stderr=subprocess.STDOUT, check=True, timeout=3600)
                    return
                with subprocess.Popen(args, cwd=cwd, env=self.env, stdout=stream, stderr=subprocess.STDOUT) as proc:
                    self._flash_command_pid = proc.pid
                    try:
                        code = proc.wait(timeout=3600)
                        stream.write(f"\n[command exit] {title}: {code}\n"); stream.flush()
                        if code: raise subprocess.CalledProcessError(code, args)
                    except subprocess.TimeoutExpired:
                        proc.kill(); proc.wait(); raise
                    finally:
                        self._flash_command_pid = None
        def _flash_checkpoint(self, stop, model):
            # Independent immutable chunks: no tail truncation, no repeated full-log copies.
            session = uuid.uuid4().hex
            offsets = {}
            sequence = 0
            fs = getattr(self, 'debug_fs', None)
            audit = self.root / 'debug' / ('live_' + session + '.log')
            audit.parent.mkdir(parents=True, exist_ok=True)
            while True:
                try:
                    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
                    stats = f'requested_model={model} phase={self.setup_phase} kernel_pid={os.getpid()} command_pid={getattr(self, "_flash_command_pid", None)}\n'
                    for filename in ('/proc/meminfo', '/proc/self/status', '/proc/self/cgroup', '/proc/loadavg', '/sys/fs/cgroup/memory.current', '/sys/fs/cgroup/memory.max', '/sys/fs/cgroup/memory.events'):
                        path = Path(filename)
                        if path.is_file(): stats += filename + '\n' + path.read_text() + '\n'
                    stats += flash_resource_snapshot(getattr(self, '_flash_command_pid', None) or getattr(getattr(self, 'flash_proc', None), 'pid', None))
                    stats += f'Filesystem-reported free (not sandbox quota): {shutil.disk_usage(self.root).free // 1048576} MiB\n'
                    with self._flash_drive_lock:
                        if fs is None: raise RuntimeError('Google Drive connection missing')
                        if not fs.exists('MusicAI/logs'): fs.makedirs('MusicAI/logs', exist_ok=True)
                        paths = [self.root / 'setup.log', self.log, audit]
                        paths += sorted((self.root / 'ace_music_flash').glob('musicai_service_*.log'))
                        for path in dict.fromkeys(p for p in paths if p is not None):
                            if not path.is_file(): continue
                            with path.open('rb') as src:
                                st = os.fstat(src.fileno()); key = (str(path), st.st_ino)
                                offset = offsets.get(key, 0)
                                if st.st_size < offset: offset = 0
                                src.seek(offset)
                                while offset < st.st_size:
                                    data = src.read(min(262144, st.st_size-offset))
                                    if not data: break
                                    name = f'{stamp}_flash_live_{session}_{sequence:08d}.log'
                                    header = (stats + f'file={path.name} bytes={offset}:{offset+len(data)}\n--- raw output ---\n').encode()
                                    with fs.open('MusicAI/logs/'+name, 'wb') as dst:
                                        dst.write(header); dst.write(data)
                                    offset += len(data); offsets[key] = offset; sequence += 1
                        name = f'{stamp}_flash_heartbeat_{session}_{sequence:08d}.log'
                        with fs.open('MusicAI/logs/'+name, 'wb') as dst: dst.write(stats.encode())
                        sequence += 1
                        self.log_status = 'Live log saved: ' + name
                except Exception as exc:
                    self.log_status = f'Live log failed: {exc}'
                    with audit.open('a', encoding='utf-8') as out: out.write(self.log_status+'\n')
                if stop.wait(5):
                    if getattr(self, '_flash_final_pass', False): break
                    self._flash_final_pass = True
                elif getattr(self, '_flash_final_pass', False): break
        def check_gpu(self):
            self.setup_phase = 'GPU 확인 중'
            smi = shutil.which('nvidia-smi', path=self.env.get('PATH'))
            if smi is None:
                smi = next((p for p in ('/usr/bin/nvidia-smi', '/usr/local/nvidia/bin/nvidia-smi') if os.access(p, os.X_OK)), None)
            if smi:
                try:
                    self.command([smi], 'GPU 확인 중')
                    return
                except (OSError, subprocess.SubprocessError):
                    pass
            # Probe CUDA in a separate process, without importing torch or allocating a GPU context in the notebook.
            probe = "import ctypes; d=ctypes.CDLL('libcuda.so.1'); n=ctypes.c_int(); assert d.cuInit(0)==0, 'cuInit failed'; assert d.cuDeviceGetCount(ctypes.byref(n))==0 and n.value>0, 'No CUDA device'; print('CUDA devices:',n.value)"
            try:
                self.command([sys.executable, '-c', probe], 'CUDA 드라이버 대체 확인 중')
            except (OSError, subprocess.SubprocessError) as exc:
                raise RuntimeError('GPU를 확인할 수 없습니다. molab GPU 할당 및 CUDA 드라이버를 확인하세요. nvidia-smi와 CUDA 대체 확인 모두 실패했습니다.') from exc
        def adapter_for(self, model):
            spec = registry.get(model)
            if not spec or not spec['available'] or spec['engine'] not in self.adapters:
                raise ValueError('아직 지원하지 않는 모델')
            return self.adapters[spec['engine']]
        def process_for(self, model):
            engine = registry.get(model, {}).get('engine')
            if model != self.model: return None
            if engine == 'ace-music-v1-flash': return self.flash_proc
            if engine == 'ace': return self.proc
            return None
        def process_exit(self, model):
            proc = self.process_for(model)
            if proc is not None: return proc.poll()
            if model != self.model: return None
            engine = registry.get(model, {}).get('engine')
            if engine == 'ace-music-v1-flash': return getattr(self, 'flash_last_exit', None)
            if engine == 'ace': return self.last_exit
            return None
        def ready_for(self, model):
            if self.retired: return False
            try: adapter = self.adapter_for(model)
            except ValueError: return False
            return bool(adapter.ready(self, model))
        def _ace_ready(self, model):
            return bool(self.worker_ready and self.model == model and self.proc is not None and self.proc.poll() is None and self.proc.stdin is not None and not self.proc.stdin.closed)
        def cache_inventory(self, name):
            import hashlib
            folder = self.repo / 'checkpoints' / name
            files = {}
            for p in folder.rglob('*'):
                rel = p.relative_to(folder)
                if '.cache' in rel.parts or not p.is_file(): continue
                with p.open('rb') as f:
                    digest = hashlib.file_digest(f, 'sha256').hexdigest()
                files[rel.as_posix()] = [p.stat().st_size, digest]
            return files
        def cache_marker(self, name):
            return self.root / 'checkpoint_manifests_v2' / (name + '.json')
        def cache_valid(self, name):
            try:
                expected = json.loads(self.cache_marker(name).read_text(encoding='utf-8'))
                return bool(expected and expected == self.cache_inventory(name))
            except Exception: return False
        def mark_cache(self, name):
            try:
                files = self.cache_inventory(name)
                if not any(v[0]>0 for v in files.values()): return
                marker = self.cache_marker(name)
                marker.parent.mkdir(parents=True,exist_ok=True)
                tmp = marker.with_suffix('.'+uuid.uuid4().hex+'.tmp')
                tmp.write_text(json.dumps(files,sort_keys=True),encoding='utf-8')
                tmp.replace(marker)
            except Exception as exc:
                self.cache_warning = '모델 캐시 기록 실패: '+str(exc)
        def adopt_worker(self, old):
            with old.operation_lock:
                if getattr(old, "retired", False): raise RuntimeError("이미 인계된 관리자")
                if any(t is not None and t.is_alive() for t in (old.gen_thread,old.setup_thread)):
                    raise RuntimeError('기존 작업 진행 중')
                proc = getattr(old,'proc',None)
                flash = getattr(old,'flash_proc',None)
                client = getattr(old,'flash_client',None)
                model = getattr(old,'model',None)
                if not (proc is not None and proc.poll() is None or flash is not None and flash.poll() is None or client is not None): return False
                engine = registry.get(model,{}).get('engine')
                if not registry.get(model,{}).get('available') or not getattr(old,'worker_ready',False):
                    raise RuntimeError('기존 모델 호환성 확인 실패: 프로세스 유지')
                path = getattr(old,'worker_path',None)
                if engine == 'ace-music-v1-flash':
                    if proc is not None or not self.adapters[engine].ready(old,model):
                        raise RuntimeError('Flash 서비스 호환성 확인 실패: 프로세스 유지')
                    effective = getattr(old, 'flash_effective_profile', None) or 'unknown'
                    old_requested = getattr(old, 'flash_requested_profile', None)
                    fallback = getattr(old, 'flash_fallback_from', None)
                    requested = self.flash_requested_profile
                    if 'MUSICAI_FLASH_PROFILE' not in os.environ and old_requested is not None:
                        requested = old_requested
                    FlashAdapter.profile(requested)
                    if effective != requested and not (requested == 'safe' and effective == 'unknown') and not (effective == 'safe' and fallback == requested == old_requested):
                        raise RuntimeError('Flash profile mismatch: release existing model explicitly before switching')
                    if getattr(client, 'protocol_revision', None) != FlashClient.protocol_revision:
                        raise RuntimeError('Flash 클라이언트 변경: 기존 서비스 유지')
                    self.flash_requested_profile = requested
                    self.flash_effective_profile = effective
                    self.flash_fallback_from = fallback if fallback == requested and effective == 'safe' else None
                    self.flash_launch_fingerprint = getattr(old, 'flash_launch_fingerprint', None)
                else:
                    source = WORKER_SOURCE if engine == 'ace' else STABLE_WORKER_SOURCE if engine == 'stable-audio-3-medium' else None
                    if not (source and proc is not None and proc.poll() is None and proc.stdin is not None and not proc.stdin.closed and path is not None and Path(path).read_text(encoding='utf-8')==source and (engine!='ace' or old.lm==self.lm)):
                        raise RuntimeError('기존 GPU 모델 호환성 확인 실패: 프로세스 유지')
                self.model = self.active_model = model
                self.worker_path = Path(path) if path is not None else None
                self.log = old.log
                self.history = dict(getattr(old,'history',{}))
                self.gen_result = getattr(old,'gen_result',None)
                self.proc, self.flash_proc, self.flash_client = proc, flash, client
                self.worker_ready = self.reused_worker = True
                self.setup_phase = '기존 GPU 모델 재사용 · 다운로드 및 로딩 생략'
                old.proc = old.flash_proc = old.flash_client = None
                old.worker_ready = False
                old.retired = True
                return True
        def release(self):
            with self.operation_lock:
                if self.retired: return
                current = threading.current_thread()
                if any(t is not None and t.is_alive() and t is not current for t in (self.gen_thread, self.setup_thread)):
                    raise RuntimeError('작업 중인 모델은 해제할 수 없습니다.')
                adapter = self.adapters.get(registry.get(self.model, {}).get('engine'))
                if adapter is None:
                    if self.proc is not None or self.flash_proc is not None: raise RuntimeError('알 수 없는 프로세스 소유권')
                    self.worker_ready = False
                    return
                return adapter.release(self)
        def _ace_release(self):
            self.worker_ready = False
            self.reused_worker = False
            p = self.proc
            if p is not None:
                if p.poll() is None:
                    try: os.killpg(p.pid, signal.SIGTERM)
                    except ProcessLookupError: pass
                    try: p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        try: os.killpg(p.pid, signal.SIGKILL)
                        except ProcessLookupError: pass
                        p.wait(timeout=10)
                self.last_exit = p.poll()
                self.proc = None
                if p.stdin is not None:
                    try: p.stdin.close()
                    except OSError: pass
        def prepare(self, model, remove_weights=False, _explicit_switch=False):
            if self.retired: raise RuntimeError("이전 관리자")
            adapter = self.adapter_for(model)
            if not isinstance(adapter, FlashAdapter): return adapter.prepare(self, model, remove_weights)
            previous = getattr(self, '_live_log_thread', None)
            if previous is not None and previous.is_alive():
                raise RuntimeError('이전 Flash 로그 저장 종료 대기 중')
            stop = threading.Event()
            self._flash_final_pass = False
            self._flash_drive_lock = threading.RLock()
            self._live_log_thread = threading.Thread(target=self._flash_checkpoint, args=(stop, model), daemon=True)
            self._live_log_thread.start()
            try:
                return adapter.prepare(self, model, remove_weights, _explicit_switch=_explicit_switch)
            except BaseException:
                with (self.root / "setup.log").open("a", encoding="utf-8") as out: out.write(traceback.format_exc())
                raise
            finally:
                stop.set()
        def _ace_prepare(self, model, remove_weights=False):
            if model not in registry or not registry[model]['available']:
                raise ValueError('아직 지원하지 않는 모델')
            if self.ready_for(model):
                self.reused_worker = True
                self.setup_phase = '기존 GPU 모델 재사용 · 다운로드 및 로딩 생략'
                return
            previous = self.model
            self.root.mkdir(parents=True, exist_ok=True)
            self.check_gpu()
            uv = shutil.which('uv')
            if not uv:
                self.command([sys.executable, '-m', 'pip', 'install', 'uv'], 'uv 설치 중')
                uv = shutil.which('uv')
            if not uv: raise RuntimeError('uv 실행 파일을 찾을 수 없습니다.')
            if not (self.repo / 'pyproject.toml').exists():
                self.command(['git', 'clone', 'https://github.com/ace-step/ACE-Step-1.5.git', str(self.repo)], 'ACE-Step 코드 설치 중')
            python = self.repo / '.venv/bin/python'
            if not (self.repo / '.musicai_env_ready').exists() or not python.exists():
                self.command([uv, 'python', 'install', '3.12'], 'Python 3.12 준비 중')
                self.command([uv, 'sync', '--python', '3.12'], 'ACE-Step 라이브러리 설치 중', self.repo)
                (self.repo / '.musicai_env_ready').touch()
            checkpoints = self.repo / 'checkpoints'
            checkpoints.mkdir(exist_ok=True)
            # Only download missing components; reuse successful local inventories.
            script = """from huggingface_hub import snapshot_download
import sys
from pathlib import Path
root=Path(sys.argv[1]); name=sys.argv[2]
if name in ('vae','Qwen3-Embedding-0.6B'):
    snapshot_download(repo_id='ACE-Step/Ace-Step1.5', local_dir=str(root), allow_patterns=[name+'/*'])
else:
    snapshot_download(repo_id='ACE-Step/'+name, local_dir=str(root/name))
"""
            for name in ('vae','Qwen3-Embedding-0.6B',self.lm,model):
                if not self.cache_valid(name):
                    self.command([str(python), '-c', script, str(checkpoints), name], '필요 모델 파일 다운로드 · '+name, self.repo)
                    self.mark_cache(name)
                else:
                    with (self.root/'setup.log').open('a',encoding='utf-8') as stream:
                        stream.write('로컬 모델 캐시 재사용: '+name+'\n')
            # Keep the old worker until the new environment and files are prepared.
            self.release()
            self.model = model
            self.worker_path = self.repo / 'musicai_studio_worker.py'
            self.worker_path.write_text(WORKER_SOURCE, encoding='utf-8')
            self.log = self.root / ('worker_' + uuid.uuid4().hex[:8] + '.log')
            # Disallow implicit Hugging Face downloads during generation.
            env = dict(self.env, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1')
            with self.log.open('w', encoding='utf-8') as log:
                self.proc = subprocess.Popen([str(python), '-u', str(self.worker_path), str(os.getpid())], cwd=self.repo, env=env, stdin=subprocess.PIPE, stdout=log, stderr=subprocess.STDOUT, text=True, encoding='utf-8', start_new_session=True)
            self.last_exit = None
            self.setup_phase = 'GPU 모델 로딩 시작'
            try:
                self.job({'task':'load'}, loading=True)
                if self.proc is None or self.proc.poll() is not None:
                    raise RuntimeError(f'모델 로딩 직후 종료: {self.proc.poll() if self.proc else self.last_exit}')
            except Exception:
                # A broken local checkpoint must not trap future attempts in cache-only mode.
                for name in ('vae','Qwen3-Embedding-0.6B',self.lm,model):
                    self.cache_marker(name).unlink(missing_ok=True)
                raise
            self.worker_ready = True
            self.setup_phase = 'GPU 모델 준비 완료'
            if remove_weights and previous != model and previous in registry and registry[previous]['available']:
                target = checkpoints / previous
                try:
                    if target.is_dir() and not target.is_symlink(): shutil.rmtree(target)
                    self.cache_marker(previous).unlink(missing_ok=True)
                except Exception as exc:
                    self.cache_warning = '이전 가중치 정리 실패 (새 모델 유지): '+str(exc)
        def begin_prepare(self, model, remove_weights=False):
            with self.operation_lock:
                if self.retired: raise RuntimeError("이전 관리자: 새 화면을 사용하세요.")
                return self._begin_prepare(model, remove_weights)
        def _begin_prepare(self, model, remove_weights=False, flash_profile=None):
            self.adapter_for(model)
            if self.gen_thread is not None and self.gen_thread.is_alive():
                raise RuntimeError('음악 생성 및 저장 완료 후 모델을 변경하세요.')
            if self.setup_thread is not None and self.setup_thread.is_alive():
                return False
            self.setup_started = time.monotonic()
            self.setup_phase = '시작 요청 접수 · 설치 준비 중'
            self.setup_result = None
            self.selection_error = None
            self.root.mkdir(parents=True, exist_ok=True)
            (self.root / 'setup.log').write_text('', encoding='utf-8')
            if not self.ready_for(self.model): self.log = None
            def work():
                try:
                    previous_profile = self.flash_requested_profile
                    previous_proc = self.flash_proc
                    if flash_profile is not None:
                        self.flash_requested_profile = flash_profile
                    try:
                        if flash_profile is None:
                            self.prepare(model, remove_weights)
                        else:
                            self.prepare(model, remove_weights, _explicit_switch=True)
                    except Exception:
                        if flash_profile is not None and previous_proc is not None and self.flash_proc is previous_proc and self.ready_for(self.model):
                            self.flash_requested_profile = previous_profile
                        raise
                except Exception as exc:
                    failure = traceback.format_exc()
                    try:
                        if not self.ready_for(self.model): self.release()
                    except Exception:
                        failure += '\nCleanup failure:\n' + traceback.format_exc()
                    self.setup_result = (False, failure + '\n' + self.tail(self.root / 'setup.log') + '\n' + self.tail())
                else:
                    self.setup_result = (True, model)
                finally:
                    if model == 'ace-music-v1-flash':
                        self.flash_last_setup_seconds = time.monotonic() - self.setup_started
            self.setup_thread = threading.Thread(target=work, daemon=True, name='MusicAI-setup')
            self.setup_thread.start()
            return True
        def switch_flash_profile(self, profile):
            FlashAdapter.profile(profile)
            with self.operation_lock:
                if self.retired or self.active_model != 'ace-music-v1-flash' or self.model != self.active_model:
                    raise RuntimeError('Flash 모델을 먼저 선택하세요.')
                if os.environ.get('MUSICAI_FLASH_PORT') is not None or (self.flash_client is not None and self.flash_proc is None):
                    raise RuntimeError('외부 Flash 서비스 설정 변경 불가')
                if any(t is not None and t.is_alive() for t in (self.gen_thread,self.setup_thread,getattr(self,'_live_log_thread',None))):
                    raise RuntimeError('현재 작업 완료 후 실행하세요.')
                if profile == self.flash_requested_profile == self.flash_effective_profile and self.ready_for(self.model):
                    return False
                return self._begin_prepare(self.model, False, flash_profile=profile)
        def setup_snapshot(self):
            elapsed = int(time.monotonic() - self.setup_started) if self.setup_started is not None else 0
            log = self.tail(self.root / 'setup.log')
            if self.log is not None:
                log += '\n' + self.tail()
            return self.setup_phase, elapsed, log[-3000:]
        def switch(self, remove_weights=False):
            with self.operation_lock:
                if self.retired: raise RuntimeError("이전 관리자: 새 화면을 사용하세요.")
                return self._switch(remove_weights)
        def _switch(self, remove_weights=False):
            if any(t is not None and t.is_alive() for t in (self.gen_thread,self.setup_thread)):
                raise RuntimeError('모델 준비 또는 음악 생성·저장 중에는 모델을 변경할 수 없습니다.')
            # Enter the chooser without unloading; release only on a different model request.
            self.remember_result(self.gen_result)
            self.view = None
            self.last_generation = None
        def cpu_python(self, translation=False):
            # Separate CPU environments; no changes to the GPU model environment.
            with self.cpu_lock:
                folder = self.root / ('cpu_translation_v1' if translation else 'cpu_audio_v1')
                python = folder / 'bin/python'
                marker = folder / '.musicai_ready'
                env = dict(self.env, CUDA_VISIBLE_DEVICES='-1')
                probe = ('import torch, transformers, sentencepiece; assert torch.version.cuda is None; assert tuple(map(int,torch.__version__.split("+")[0].split(".")[:2])) >= (2,6)' if translation else 'import numpy, scipy, soundfile')
                def valid():
                    return python.is_file() and subprocess.run([str(python), '-c', probe], env=env, capture_output=True, timeout=60).returncode == 0
                if marker.is_file() and valid(): return python
                marker.unlink(missing_ok=True)
                uv = shutil.which('uv')
                if not uv: raise RuntimeError('CPU 환경 준비에 uv가 필요합니다.')
                folder.parent.mkdir(parents=True, exist_ok=True)
                def install(args):
                    with (self.root / 'cpu_setup.log').open('a', encoding='utf-8') as log:
                        subprocess.run(args, env=env, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=1800)
                if not python.is_file(): install([uv, 'venv', '--python', '3.12', str(folder)])
                if translation:
                    install([uv, 'pip', 'install', '--python', str(python), '--index-url', 'https://download.pytorch.org/whl/cpu', 'torch>=2.6,<3'])
                    packages = ['transformers>=4.49,<5', 'sentencepiece==0.2.1', 'sacremoses']
                else:
                    packages = ['numpy>=1.26,<3', 'scipy>=1.12,<2', 'soundfile>=0.12,<1']
                install([uv, 'pip', 'install', '--python', str(python), *packages])
                if not valid(): raise RuntimeError('CPU 환경 검증 실패: cpu_setup.log 확인')
                marker.touch()
                return python
        def audio_op(self, command, **args):
            script = self.root / 'musicai_audio_ops.py'
            self.root.mkdir(parents=True, exist_ok=True)
            script.write_text(AUDIO_SOURCE, encoding='utf-8')
            python = self.cpu_python()
            result = subprocess.run([str(python), str(script), command, json.dumps(args, ensure_ascii=False)], capture_output=True, text=True, env=dict(self.env, CUDA_VISIBLE_DEVICES='-1'), timeout=300)
            if result.returncode: raise RuntimeError(result.stderr[-4000:] or '오디오 처리 실패')
            return json.loads(result.stdout.strip().splitlines()[-1])
        def load_presets(self, fs):
            data=self.read_json_file(fs,'MusicAI/config/generation_presets_v1.json')
            if data is None: return {}
            if data.get('version')!=1 or not isinstance(data.get('entries'),dict): raise ValueError('프리셋 파일 형식 오류')
            for name,entry in data['entries'].items():
                if not isinstance(name,str) or not name.strip() or len(name)>80: raise ValueError('프리셋 이름 오류')
                self.validate_preset(entry, allow_disabled=True)
            return data['entries']
        def validate_new_settings(self, model, values):
            import math
            if not isinstance(values, dict): raise ValueError('settings')
            v = dict(values)
            allowed = {'prompt','lyrics','duration','count','repeats','format','save','instrumental','seed','prompt_original','prompt_translation'}
            unknown = set(v) - allowed
            if unknown: raise ValueError('Unsupported settings: '+', '.join(sorted(map(str, unknown))))
            for key in ('lyrics','prompt_original','prompt_translation'):
                if key in v and not isinstance(v[key],str): raise ValueError(key)
            if len(v.get('prompt_original','')) > 12000: raise ValueError('prompt_original length')
            common(v, registry[model]['max_duration'])
            for key in ('instrumental','save'):
                if type(v.get(key)) is not bool: raise ValueError(key)
            for key in ('count','repeats'):
                if type(v.get(key)) is not int or not 1 <= v[key] <= 10: raise ValueError(key)
            if v.get('format') != 'wav': raise ValueError('WAV only')
            if len(v['prompt']) > 12000: raise ValueError('prompt length')
            seed = v.get('seed')
            if seed is not None and seed + v['count']*v['repeats']-1 > 2147483647: raise ValueError('seed overflow')
            if model == 'stable-audio-3-medium':
                if not v['instrumental'] or seed is not None or v.get('lyrics'): raise ValueError('Stable mode unsupported')
            else:
                flash_request(v)
                if len(v.get('lyrics','')) > 20000: raise ValueError('lyrics length')
            return v
        def validate_preset(self, entry, allow_disabled=False):
            import math
            if not isinstance(entry,dict): raise ValueError('프리셋 형식 오류')
            model=entry.get('model'); values=entry.get('settings')
            if model not in registry or not (registry[model]['available'] or (allow_disabled and model in ('stable-audio-3-medium','ace-music-v1-flash'))) or not isinstance(values,dict): raise ValueError('지원하지 않는 프리셋 모델')
            if model in ('stable-audio-3-medium','ace-music-v1-flash'):
                return dict(model=model, settings=self.validate_new_settings(model, values))
            for key,limit in [('prompt',12000),('lyrics',20000),('lm_negative_prompt',12000)]:
                if not isinstance(values.get(key),str) or len(values[key])>limit: raise ValueError('프리셋 텍스트 오류: '+key)
            if not values['prompt'].strip(): raise ValueError('프롬프트가 비어 있습니다.')
            for key in ('instrumental','save','thinking','use_cot_caption','use_cot_metas','use_cot_language','use_constrained_decoding'):
                if type(values.get(key)) is not bool: raise ValueError('프리셋 옵션 오류: '+key)
            bounds={'duration':(10,600),'inference_steps':(1,registry[model]['max_steps']),'cfg':(1,15),'lm_cfg_scale':(1,3),'lm_temperature':(0,2),'lm_top_p':(0,1),'lm_top_k':(0,100),'repeats':(1,10)}
            for key,(lo,hi) in bounds.items():
                v=values.get(key)
                if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError('프리셋 숫자 오류: '+key)
                if key in ('duration','inference_steps','lm_top_k','repeats') and int(v)!=v: raise ValueError('프리셋 정수 오류: '+key)
            if values.get('count') not in (1,2,4) or type(values.get('count')) is not int or values.get('format') not in ('wav','flac','mp3'): raise ValueError('프리셋 출력 옵션 오류')
            bpm=values.get('bpm'); seed=values.get('seed')
            if bpm is not None and (type(bpm) is not int or not 40<=bpm<=200): raise ValueError('프리셋 BPM 오류')
            if bpm is None and not values['use_cot_metas']: raise ValueError('자동 BPM에는 메타데이터 추론이 필요합니다.')
            if seed is not None and (type(seed) is not int or not 0<=seed<=2147483647-values['count']*values['repeats']+1): raise ValueError('프리셋 시드 오류')
            if not values['instrumental'] and not values['lyrics'].strip(): raise ValueError('보컬 프리셋 가사 누락')
            keys=set(bounds)|{'prompt','lyrics','lm_negative_prompt','instrumental','save','thinking','use_cot_caption','use_cot_metas','use_cot_language','use_constrained_decoding','count','format','bpm','seed'}
            normalized={k:values[k] for k in sorted(keys)}
            for key in ('duration','inference_steps','lm_top_k','repeats'): normalized[key]=int(normalized[key])
            return dict(model=model,settings=normalized)
        def save_preset(self, fs, name, model, values):
            import unicodedata
            name=unicodedata.normalize('NFC',str(name)).strip()
            if not name or len(name)>80 or any(unicodedata.category(c).startswith('C') for c in name): raise ValueError('프리셋 이름은 1~80자로 입력하세요.')
            entry=self.validate_preset(dict(model=model,settings=values))
            entries=self.load_presets(fs)
            if name in entries: raise ValueError('이미 같은 이름의 프리셋이 있습니다. 다른 이름을 사용하세요.')
            if len(entries)>=100: raise ValueError('프리셋은 최대 100개입니다.')
            entries[name]=entry
            self.write_config(fs,'generation_presets_v1.json',dict(version=1,entries=entries))
            return entries
        def local_result_path(self, fs, track):
            path=Path(track['path'])
            if path.is_file() and path.resolve().is_relative_to(self.root.resolve()) and path.stat().st_size>0: return path
            remote=track.get('storage','')
            if not self.valid_library_path(remote) or fs is None or not fs.exists(remote): raise FileNotFoundError('로컬 음원이 없으며 Drive 저장본도 찾을 수 없습니다.')
            if self.gen_thread is not None and self.gen_thread.is_alive(): raise RuntimeError('작업 완료 후 복원하세요.')
            folder=self.root/'restored'/uuid.uuid4().hex
            folder.mkdir(parents=True,exist_ok=True)
            out=folder/Path(remote).name
            try:
                with fs.open(remote,'rb') as src,out.open('wb') as dst:
                    total=0
                    while True:
                        chunk=src.read(1024*1024)
                        if not chunk: break
                        total+=len(chunk)
                        if total>256_000_000: raise ValueError('Drive 원본은 256MB 이하만 지원합니다.')
                        dst.write(chunk)
                if not total: raise ValueError('Drive 음원이 비어 있습니다.')
                return out
            except Exception:
                out.unlink(missing_ok=True)
                folder.rmdir()
                raise
        def load_edit_source(self, fs, upload, remote, recent_index, record=None):
            if self.gen_thread is not None and self.gen_thread.is_alive(): raise RuntimeError('생성 및 저장이 끝난 후 음원을 불러오세요.')
            folder = self.root / 'sources' / uuid.uuid4().hex
            folder.mkdir(parents=True)
            try:
                if upload:
                    entry = upload[0]
                    name = Path(entry.name).name
                    if len(entry.contents)>100_000_000: raise ValueError('브라우저 업로드는 100MB 이하입니다.')
                    path = folder / ('original' + Path(name).suffix.lower())
                    path.write_bytes(entry.contents)
                elif remote.strip():
                    remote = remote.strip()
                    if not remote.startswith('MusicAI/outputs/') or len(Path(remote).parts)!=3 or Path(remote).name in ('.','..'):
                        raise ValueError('MusicAI/outputs/ 아래의 음원 파일 경로를 입력하세요.')
                    name = Path(remote).name
                    path = folder / ('original' + Path(name).suffix.lower())
                    with fs.open(remote,'rb') as src, path.open('wb') as dst:
                        total = 0
                        while True:
                            chunk = src.read(1024*1024)
                            if not chunk: break
                            total += len(chunk)
                            if total>256_000_000: raise ValueError('Drive 원본은 256MB 이하만 지원합니다.')
                            dst.write(chunk)
                else:
                    tracks = (record if record is not None else (self.gen_result or {})).get('tracks',[])
                    i = int(recent_index)-1
                    if not 0<=i<len(tracks): raise ValueError('업로드, Drive 경로 또는 최근 결과 번호를 지정하세요.')
                    path = self.local_result_path(fs,tracks[i]); name=path.name
                if path.suffix.lower() not in ('.wav','.flac','.mp3','.ogg','.m4a','.aac'): raise ValueError('지원 오디오 형식이 아닙니다.')
                info = self.audio_op('load', src=str(path), out=str(folder))
                return dict(info,name=name,origin=remote.strip() if remote.strip() and not upload else name)
            except Exception:
                shutil.rmtree(folder,ignore_errors=True)
                raise
        def save_named_result(self, fs, index, title, record=None):
            # Save the selected completed record. Never replace a Drive file.
            if self.gen_thread is not None and self.gen_thread.is_alive():
                raise RuntimeError('생성 및 자동 저장이 끝난 후 저장하세요.')
            if self.setup_thread is not None and self.setup_thread.is_alive():
                raise RuntimeError('모델 준비가 끝난 후 저장하세요.')
            if fs is None: raise RuntimeError('Google Drive 연결 없음')
            record = record if record is not None else (self.gen_result or {})
            tracks = record.get('tracks', [])
            if not 0 <= index < len(tracks): raise ValueError('저장할 결과 음원을 선택하세요.')
            track = tracks[index]
            path = self.local_result_path(fs, track)
            suffix = path.suffix.lower()
            if suffix not in ('.wav','.flac','.mp3','.ogg','.m4a','.aac') or not path.is_file():
                raise ValueError('로컬 결과 음원이 없습니다. 다시 생성하거나 편집하세요.')
            import unicodedata
            name = unicodedata.normalize('NFC', str(title)).strip()
            if name.lower().endswith(suffix): name = name[:-len(suffix)].strip()
            if not name or name in ('.','..') or name.endswith('.') or len(name.encode('utf-8')) > 180:
                raise ValueError('파일 이름을 입력하세요. 이름은 UTF-8 180바이트 이하입니다.')
            if any(c in '/\\:*?"<>|' or unicodedata.category(c).startswith('C') for c in name):
                raise ValueError('파일 이름에 경로 구분자나 특수문자, 제어 문자를 사용할 수 없습니다.')
            if Path(name).suffix.lower() in ('.wav','.flac','.mp3','.ogg','.m4a','.aac'):
                raise ValueError('확장자는 원본 형식으로 자동 지정됩니다. 이름만 입력하세요.')
            folder = 'MusicAI/outputs'
            if not fs.exists(folder): fs.makedirs(folder, exist_ok=True)
            if hasattr(fs, 'invalidate_cache'): fs.invalidate_cache(folder)
            occupied = {str(p).rsplit('/',1)[-1].casefold() for p in fs.ls(folder, detail=False)}
            prior = track.setdefault('manual_saves', {})
            # A repeated click for a successfully saved title is idempotent.
            existing = prior.get(name)
            if existing and fs.exists(existing['path']):
                return dict(existing, repeated=True)
            for i in range(1,1001):
                filename = name + ('' if i==1 else f'_{i:02d}') + suffix
                remote = folder + '/' + filename
                if filename.casefold() not in occupied and (filename+'.json').casefold() not in occupied and not fs.exists(remote) and not fs.exists(remote+'.json'):
                    break
            else: raise RuntimeError('사용 가능한 파일 이름을 찾지 못했습니다.')
            # The UI runs one save at a time, and automatic uploads have completed.
            with path.open('rb') as src, fs.open(remote,'wb') as dst:
                shutil.copyfileobj(src,dst,1024*1024)
            track['storage'] = remote
            outcome = dict(path=remote, warning='', repeated=False)
            try:
                meta = dict(track.get('metadata', {}), saved_name=filename,
                            saved_manually=True, saved_at=datetime.datetime.now(datetime.timezone.utc).isoformat())
                with fs.open(remote+'.json','wb') as dst:
                    dst.write(json.dumps(meta, ensure_ascii=False).encode('utf-8'))
            except Exception as exc:
                outcome['warning'] = '음원은 저장됐지만 설정 정보(JSON) 저장 실패: ' + str(exc)
            prior[name] = dict(outcome)
            self.remember_result(record)
            return outcome
        def begin_generation(self, fs, settings):
            with self.operation_lock:
                if self.retired: raise RuntimeError("이전 관리자: 새 화면을 사용하세요.")
                return self._begin_generation(fs, settings)
        def _begin_generation(self, fs, settings):
            if self.gen_thread is not None and self.gen_thread.is_alive():
                return False
            if self.setup_thread is not None and self.setup_thread.is_alive():
                raise RuntimeError('모델 준비 완료 후 작업하세요.')
            if not settings.get('cpu_edit') and not self.ready_for(self.active_model):
                raise RuntimeError('모델 프로세스 종료. 모델을 다시 선택하세요.')
            settings = dict(settings)
            model = self.active_model
            if not settings.get('cpu_edit') and model in ('stable-audio-3-medium','ace-music-v1-flash'):
                settings = self.validate_new_settings(model, settings)
            self.gen_started = time.monotonic()
            self.batch_index = 1
            self.batch_total = settings.get('repeats', 1)
            self.gen_status = ('요청 접수 · 시작 로그 저장 중', 0, '측정 전')
            self.remember_result(self.gen_result)
            self.gen_result = None
            self.upload_status = (0, 0, 0, settings['count'] * self.batch_total if settings['save'] else 0)
            def work():
                tracks = []
                futures = []
                generation_seconds = 0.0
                save_seconds = 0.0
                saved = failed = queued = 0
                upload_lock = threading.Lock()
                error = None
                def upload(track, batch_settings, seconds):
                    nonlocal saved, failed, save_seconds
                    path = Path(track['path'])
                    started = time.monotonic()
                    try:
                        remote = 'MusicAI/outputs/' + path.parent.name + '_' + path.name
                        with path.open('rb') as src, fs.open(remote, 'wb') as dst:
                            shutil.copyfileobj(src, dst, 1024*1024)
                        with fs.open(remote+'.json','wb') as meta:
                            meta.write(json.dumps(dict(batch_settings, requested_seed=batch_settings.get('seed'), model=model, lm=self.lm if registry.get(model, {}).get("lm") else None, seed=track.get('seed'), sample_rate=track.get('sample_rate'), generation_seconds=seconds), ensure_ascii=False).encode())
                        track['storage'] = remote
                        ok = True
                    except Exception as exc:
                        track['storage'] = f'Drive 저장 오류: {exc} (로컬 음원 유지)'
                        ok = False
                    with upload_lock:
                        saved += int(ok)
                        failed += int(not ok)
                        save_seconds += time.monotonic()-started
                        self.upload_status = (saved, failed, queued, self.upload_status[3])
                try:
                    self.save_debug(fs, 'generation_start', json.dumps(dict(model=model, **{k:v for k,v in settings.items() if k not in ('prompt','prompt_original','lm_negative_prompt','lyrics')}), ensure_ascii=False))
                    # Only one Drive writer. GPU generation continues while completed audio uploads.
                    with ThreadPoolExecutor(max_workers=1, thread_name_prefix='MusicAI-upload') as uploader:
                        try:
                            prepared = None
                            if settings.get('edit_op'):
                                self.gen_status = ('편집 원본 준비 중', 0, '측정 중')
                                prep_start = time.monotonic()
                                prepared = self.audio_op('prepare', s=settings, out=str(self.root/'edits'/uuid.uuid4().hex))
                                if not settings.get('cpu_edit'):
                                    settings.update(prepared)
                            for batch in range(1, self.batch_total + 1):
                                self.batch_index = batch
                                batch_settings = dict(settings, batch_index=batch)
                                if settings.get('seed') is not None:
                                    batch_settings['seed'] = settings['seed'] + (batch-1)*settings['count']
                                self.gen_status = (f'배치 {batch}/{self.batch_total} · 생성 준비', 0, '측정 중')
                                if settings.get('cpu_edit'):
                                    result = dict(prepared, generation_seconds=time.monotonic()-prep_start)
                                    self.gen_status = ('CPU 편집 완료', 100, '완료')
                                else:
                                    result = self.job(batch_settings)
                                generation_seconds += result['generation_seconds']
                                if batch_settings.get('task_type') == 'repaint':
                                    self.gen_status = ('원본 구간 보존 · 결과 합성', 99, '마무리 중')
                                    for source_track in result['tracks']:
                                        raw_path = Path(source_track['path'])
                                        dest = self.root/'edits'/uuid.uuid4().hex
                                        dest.mkdir(parents=True)
                                        fixed = self.audio_op('preserve', s=batch_settings, generated=str(raw_path), out=str(dest))
                                        source_track.update(fixed)
                                for source_track in result['tracks']:
                                    track = dict(source_track, storage='로컬 임시 저장')
                                    track['metadata'] = dict(batch_settings, requested_seed=batch_settings.get('seed'), model=model, lm=self.lm if registry.get(model, {}).get("lm") else None, seed=track.get('seed'), sample_rate=track.get('sample_rate'), generation_seconds=result['generation_seconds'])
                                    tracks.append(track)
                                    if batch_settings['save']:
                                        with upload_lock:
                                            queued += 1
                                            self.upload_status = (saved, failed, queued, self.upload_status[3])
                                        futures.append(uploader.submit(upload, track, dict(batch_settings), result['generation_seconds']))
                                if not result.get('ok', True):
                                    raise RuntimeError(result.get('error') or 'Model generation failed')
                        except Exception:
                            error = traceback.format_exc()
                        self.gen_status = ('생성 중단 · 이전 음원 저장 마무리' if error else '전체 생성 완료 · 남은 Drive 저장 대기', self.gen_status[1] if error else 100, '저장 시간 미측정')
                        for future in futures:
                            future.result()
                    self.gen_status = ('디버그 로그 저장 중', self.gen_status[1], '마무리 중')
                    log_start = time.monotonic()
                    event = 'generation_error' if error else 'generation_success'
                    debug = self.save_debug(fs, event, f'count={len(tracks)}; generation_seconds={generation_seconds}; saved={saved}; failed={failed}; batches={self.batch_total}\n{error or ""}')
                    self.gen_result = dict(ok=not bool(error), error=error or '', log=self.tail() if error else '', tracks=tracks, model=model, steps=settings.get('inference_steps'), generation_seconds=generation_seconds, save_seconds=save_seconds+time.monotonic()-log_start, wall_seconds=time.monotonic()-self.gen_started, saved=saved, failed=failed, debug=debug)
                    self.gen_status = ('실패 · 부분 결과 보존' if error else '완료', self.gen_status[1], '완료')
                except Exception as exc:
                    debug = self.save_debug(fs, 'generation_error', traceback.format_exc())
                    self.gen_result = dict(ok=False, error=str(exc), log=self.tail(), debug=debug, tracks=tracks, model=model, steps=settings.get('inference_steps'), generation_seconds=generation_seconds, save_seconds=save_seconds, wall_seconds=time.monotonic()-self.gen_started, saved=saved, failed=failed)
                    self.gen_status = ('실패', self.gen_status[1], '실패')
                finally:
                    self.remember_result(self.gen_result)
            self.gen_thread = threading.Thread(target=work, daemon=True, name='MusicAI-generation')
            self.gen_thread.start()
            return True
        def job(self, settings, loading=False):
            if self.retired: raise RuntimeError("이전 관리자")
            return self.adapter_for(self.model).generate(self, settings, loading)
        def _ace_job(self, settings, loading=False):
            if self.proc is None or self.proc.poll() is not None:
                raise RuntimeError(f'모델 프로세스가 종료되었습니다. 종료 코드: {self.proc.poll() if self.proc is not None else self.last_exit}. 모델을 다시 선택하세요.')
            job = self.root / 'outputs' / uuid.uuid4().hex
            job.mkdir(parents=True)
            req, progress, result = [job / (n + '.json') for n in ('request','progress','result')]
            data = dict(settings, model=self.model, lm=self.lm, output_dir=str(job), progress_file=str(progress), result_file=str(result))
            req.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            started = time.monotonic()
            key = (self.model, settings.get('task_type','text2music'), settings.get('edit_op'), settings.get('duration'), settings.get('count'), settings.get('format'), settings.get('inference_steps'), settings.get('guidance_scale'), settings.get('thinking'), settings.get('lm_temperature'), settings.get('lm_cfg_scale'), settings.get('lm_top_p'), settings.get('lm_top_k'), settings.get('use_cot_caption'), settings.get('use_cot_metas'), settings.get('use_cot_language'), settings.get('use_constrained_decoding'))
            samples = self.history.get(key, [])
            estimate = statistics.median(samples) if samples else None
            shown = 0
            generation_start = None
            try:
                self.proc.stdin.write(json.dumps(str(req)) + '\n'); self.proc.stdin.flush()
                with contextlib.nullcontext():
                    while not result.exists():
                        if self.proc.poll() is not None:
                            if result.exists(): break
                            raise RuntimeError(f'모델 작업 프로세스 종료: {self.proc.returncode}')
                        now = time.monotonic()
                        if now - started > 3600: raise TimeoutError('작업 시간 제한 초과')
                        value, desc, phase = shown, '준비 중', 'load'
                        if progress.exists():
                            state = json.loads(progress.read_text(encoding='utf-8'))
                            value = max(shown, min(99, int(state['progress']*100)))
                            desc, phase = state['description'], state['phase']
                        eta = '모델 준비 중' if loading else '기록 수집 중'
                        if phase == 'generate' and not loading:
                            if generation_start is None: generation_start = now
                            spent = now - generation_start
                            if estimate and estimate > spent: eta = f'약 {estimate-spent:.0f}초'
                            elif 10 <= value < 95 and spent >= 3: eta = f'약 {spent*(100-value)/value:.0f}초 (진행률 기준)'
                            elif value >= 95: eta = '마무리 중'
                        if loading:
                            self.setup_phase = 'GPU 모델 로딩 · ' + desc
                        else:
                            self.gen_status = (f'배치 {self.batch_index}/{self.batch_total} · {desc}', value, eta)
                        shown = value
                        time.sleep(.4)
                    response = json.loads(result.read_text(encoding='utf-8'))
                    if not response['ok']:
                        if not loading and self.model == 'stable-audio-3-medium' and response.get('tracks'):
                            self.release()
                            return dict(response, elapsed=time.monotonic()-started)
                        raise RuntimeError(response['error'])
                    if not loading:
                        self.gen_status = ('음악 생성 완료 · 저장 준비 중', 100, '저장 시간 미측정')
                if not loading:
                    self.history[key] = (samples + [response['generation_seconds']])[-8:]
                return dict(response, elapsed=time.monotonic()-started)
            except BaseException:
                self.release()
                raise
    AUDIO_SOURCE = "import json, sys, math, shutil, subprocess\nfrom pathlib import Path\nimport numpy as np\nimport soundfile as sf\nfrom scipy.signal import resample_poly\nSR=48000\nMAX_SECONDS=600\n\ndef read_audio(path):\n    try:\n        info=sf.info(path)\n        if info.duration > MAX_SECONDS+0.01: raise ValueError('입력 음원은 600초 이하만 지원합니다.')\n        a,sr=sf.read(path,dtype='float32',always_2d=True)\n    except ValueError:\n        raise\n    except Exception:\n        ff=shutil.which('ffmpeg')\n        if not ff: raise RuntimeError('음원 디코딩 실패. WAV/FLAC 파일을 사용하세요.')\n        p=subprocess.run([ff,'-v','error','-i',str(path),'-t',str(MAX_SECONDS+1),'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True,timeout=180)\n        a=np.frombuffer(p.stdout,dtype='<f4').reshape(-1,2).copy();sr=SR\n    if not len(a) or len(a)/sr>MAX_SECONDS+0.01: raise ValueError('음원 길이는 0초 초과, 600초 이하이어야 합니다.')\n    if not np.isfinite(a).all(): raise ValueError('음원에 유효하지 않은 샘플이 있습니다.')\n    if a.shape[1]==1: a=np.repeat(a,2,axis=1)\n    elif a.shape[1]>2: a=np.repeat(a.mean(axis=1,keepdims=True),2,axis=1)\n    if sr!=SR:\n        g=math.gcd(sr,SR); a=resample_poly(a,SR//g,sr//g,axis=0).astype('float32')\n    return a\n\ndef write_audio(path,a):\n    if not len(a) or not np.isfinite(a).all(): raise ValueError('출력 음원이 비어 있거나 유효하지 않습니다.')\n    sf.write(path,np.clip(a,-1,1),SR,subtype='PCM_24')\n\ndef load(src,out):\n    a=read_audio(src); out=Path(out);out.mkdir(parents=True,exist_ok=True)\n    path=out/'source.wav';write_audio(path,a)\n    preview=out/'preview.wav';sf.write(preview,resample_poly(a.mean(axis=1),1,2),SR//2,subtype='PCM_16')\n    peaks=[round(float(np.max(np.abs(a[i:j]))),4) if j>i else 0 for i,j in zip(np.linspace(0,len(a),241,dtype=int)[:-1],np.linspace(0,len(a),241,dtype=int)[1:])]\n    return dict(path=str(path),preview=str(preview),duration=len(a)/SR,peaks=peaks)\n\ndef segment_preview(src,start,end,out):\n    info=sf.info(src)\n    if info.samplerate!=SR or info.channels!=2: raise ValueError('정규화된 편집 원본이 필요합니다.')\n    first,last=idx(start),idx(end)\n    if not 0<=first<last<=info.frames: raise ValueError('유효한 구간을 선택하세요.')\n    with sf.SoundFile(src) as f:\n        f.seek(first); a=f.read(last-first,dtype='float32',always_2d=True)\n    out=Path(out);out.mkdir(parents=True,exist_ok=True)\n    path=out/'selection.wav'\n    sf.write(path,resample_poly(a.mean(axis=1),1,2),SR//2,subtype='PCM_16')\n    return dict(preview=str(path),duration=(last-first)/SR)\n\ndef idx(t): return int(round(float(t)*SR))\ndef fade_mix(a,b):\n    n=len(a); w=np.linspace(0,1,n,dtype='float32')[:,None]\n    return a*(1-w)+b*w\n\ndef join(a,b,n):\n    if not 0<=n<min(len(a),len(b)): raise ValueError('크로스페이드 길이는 각 음원보다 짧아야 합니다.')\n    return np.concatenate([a[:-n],fade_mix(a[-n:],b[:n]),b[n:]]) if n else np.concatenate([a,b])\n\ndef prepare(s,out):\n    a=read_audio(s['source_a']); op=s['edit_op'];out=Path(out);out.mkdir(parents=True,exist_ok=True)\n    b=read_audio(s['source_b']) if op in ('bridge','crossfade') else None\n    n=idx(s.get('edit_seconds',0)); start=idx(s.get('edit_start',0));end=idx(s.get('edit_end',len(a)/SR))\n    if op in ('repaint','trim','loop','fade','normalize') and not 0<=start<end<=len(a):raise ValueError('선택 구간이 음원 범위를 벗어났습니다.')\n    if op=='extend_end': start=len(a);end=start+n; a=np.concatenate([a,np.zeros((n,2),np.float32)])\n    elif op=='extend_start': start=0;end=n;a=np.concatenate([np.zeros((n,2),np.float32),a])\n    elif op=='bridge': start=len(a);end=start+n;a=np.concatenate([a,np.zeros((n,2),np.float32),b])\n    if op in ('repaint','extend_end','extend_start','bridge'):\n        if not 3*SR<=end-start<=90*SR:raise ValueError('AI 편집 구간은 3~90초로 설정하세요.')\n        if not 10*SR<=len(a)<=MAX_SECONDS*SR:raise ValueError('AI 편집 전체 길이는 10~600초여야 합니다.')\n        path=out/'context.wav';write_audio(path,a)\n        return dict(src_audio=str(path),task_type='repaint',repainting_start=start/SR,repainting_end=end/SR,duration=len(a)/SR)\n    if op=='cover':\n        if not 10*SR<=len(a)<=MAX_SECONDS*SR:raise ValueError('커버 음원은 10~600초여야 합니다.')\n        return dict(src_audio=s['source_a'],task_type='cover',duration=len(a)/SR,audio_cover_strength=float(s['cover_strength']))\n    if op=='crossfade': a=join(a,b,n)\n    elif op=='trim': a=a[start:end]\n    elif op=='loop':\n        a=a[start:end]; repeats=int(s['loop_repeats']);\n        if not 2<=repeats<=20:raise ValueError('반복 횟수는 2~20회입니다.')\n        if not 0<=n<len(a):raise ValueError('크로스페이드 길이는 선택 구간보다 짧아야 합니다.')\n        if len(a)*repeats-n*(repeats-1)>MAX_SECONDS*SR:raise ValueError('출력 길이는 600초 이하여야 합니다.')\n        original=a\n        for _ in range(repeats-1):a=join(a,original,n)\n    elif op=='fade':\n        a=a[start:end].copy(); n=min(n,len(a)//2)\n        if n:a[:n]*=np.linspace(0,1,n,dtype='float32')[:,None];a[-n:]*=np.linspace(1,0,n,dtype='float32')[:,None]\n    elif op=='normalize':\n        a=a[start:end]; peak=float(np.max(np.abs(a)))\n        if peak>0:a=a*(10**(-1/20)/peak)\n    else:raise ValueError('지원하지 않는 편집')\n    if len(a)>MAX_SECONDS*SR:raise ValueError('출력 길이는 600초 이하여야 합니다.')\n    path=out/'edited.wav';write_audio(path,a)\n    return dict(tracks=[dict(path=str(path),seed=None,sample_rate=SR)])\n\ndef preserve(s,generated,out):\n    # Only replace the selected section; leave the canonical source outside it unchanged.\n    base=read_audio(s['src_audio']); gen=read_audio(generated)\n    start=idx(s['repainting_start']);end=idx(s['repainting_end'])\n    if len(gen)<end:raise ValueError('AI 출력 길이가 편집 구간보다 짧습니다. 원본은 유지됩니다.')\n    if abs(len(gen)-len(base))>SR:raise ValueError('AI 출력 전체 길이가 예상과 다릅니다. 원본은 유지됩니다.')\n    segment=gen[start:end].copy();n=min(idx(.08),len(segment)//2)\n    # Only blend edges where original context exists; padded silence should not fade the original away.\n    if n and start>0 and s.get('edit_op') not in ('extend_end','bridge'):\n        segment[:n]=fade_mix(base[start:start+n],segment[:n])\n    if n and end<len(base) and s.get('edit_op') not in ('extend_start','bridge'):\n        segment[-n:]=fade_mix(segment[-n:],base[end-n:end])\n    base[start:end]=segment\n    path=Path(out)/'preserved.wav';write_audio(path,base)\n    return dict(path=str(path),sample_rate=SR)\n\nif __name__=='__main__':\n    cmd=sys.argv[1]; args=json.loads(sys.argv[2]); result=globals()[cmd](**args); print(json.dumps(result))\n"
    WORKER_SOURCE = '\nimport os\nimport sys\nimport json\nimport time\nimport traceback\nfrom pathlib import Path\n\n# Watch the kernel process, not the short-lived thread that spawned us.\nif sys.platform.startswith("linux"):\n    import threading\n    import signal\n    parent = int(sys.argv[1])\n    if os.getppid() != parent:\n        sys.exit(1)\n    def watch_kernel():\n        while os.getppid() == parent:\n            time.sleep(1)\n        print("MusicAI: kernel exited; stopping worker", file=sys.stderr, flush=True)\n        os.killpg(os.getpgrp(), signal.SIGTERM)\n    threading.Thread(target=watch_kernel, daemon=True, name="kernel-watch").start()\n\nroot = Path(__file__).resolve().parent\nhandlers = None\nmodel_key = None\n\n\ndef write_json(path, data):\n    path = Path(path)\n    tmp = path.with_suffix(".tmp")\n    tmp.write_text(json.dumps(data, ensure_ascii=False, default=str), encoding="utf-8")\n    tmp.replace(path)\n\n\ndef run_job(request):\n    global handlers, model_key\n    def report(ratio, desc, phase="generate"):\n        write_json(request["progress_file"], {\n            "progress": ratio, "description": str(desc), "phase": phase\n        })\n\n    key = (request["model"], request["lm"])\n    if handlers is None:\n        report(0, "라이브러리 불러오는 중", "load")\n        from acestep.handler import AceStepHandler\n        from acestep.llm_inference import LLMHandler\n        dit = AceStepHandler()\n        llm = LLMHandler()\n        report(0, f"{key[0]} 모델 로딩 중", "load")\n        status, ok = dit.initialize_service(\n            project_root=str(root), config_path=key[0], device="cuda",\n            offload_to_cpu=False, offload_dit_to_cpu=False\n        )\n        if not ok:\n            raise RuntimeError(status)\n        report(0, "4B 언어 모델 로딩 중", "load")\n        status, ok = llm.initialize(\n            checkpoint_dir=str(root / "checkpoints"),\n            lm_model_path=key[1], backend="pt", device="cuda"\n        )\n        if not ok:\n            raise RuntimeError(status)\n        handlers = (dit, llm)\n        model_key = key\n    elif key != model_key:\n        raise RuntimeError("모델 변경 전 기존 프로세스를 해제하세요.")\n\n    if request.get("task") == "load":\n        write_json(request["result_file"], {"ok": True})\n        return\n\n    from acestep.inference import GenerationParams, GenerationConfig, generate_music\n    import inspect\n    advanced = {name: request[name] for name in (\n        "lm_cfg_scale", "lm_temperature", "lm_top_p", "lm_top_k",\n        "lm_negative_prompt", "use_cot_caption", "use_cot_metas",\n        "use_cot_language", "use_constrained_decoding"\n    ) if name in request}\n    supported = inspect.signature(GenerationParams).parameters\n    unsupported = sorted(set(advanced) - set(supported))\n    if unsupported:\n        raise RuntimeError("설치된 ACE-Step 버전에서 지원하지 않는 설정: " + ", ".join(unsupported))\n    edit_args = {name: request[name] for name in ("src_audio", "repainting_start", "repainting_end", "audio_cover_strength") if name in request}\n    if set(edit_args) - set(supported):\n        raise RuntimeError("설치된 ACE-Step API가 편집 설정을 지원하지 않습니다: " + str(sorted(set(edit_args)-set(supported))))\n    if request.get("task_type") == "repaint" and "chunk_mask_mode" in supported:\n        edit_args["chunk_mask_mode"] = "explicit"\n    params = GenerationParams(\n        task_type=request.get("task_type", "text2music"), caption=request["prompt"],\n        lyrics=request.get("lyrics", "[Instrumental]"), instrumental=request.get("instrumental", True),\n        duration=request["duration"], bpm=request["bpm"],\n        thinking=bool(request.get("thinking", True)), inference_steps=int(request["inference_steps"]),\n        guidance_scale=float(request["guidance_scale"]), **advanced, **edit_args\n    )\n    config = GenerationConfig(\n        batch_size=request["count"], audio_format=request["format"],\n        use_random_seed=request.get("seed") is None,\n        **({"seeds": [request["seed"] + i for i in range(request["count"])]} if request.get("seed") is not None else {})\n    )\n\n    def progress(ratio, desc="", **kwargs):\n        try:\n            if isinstance(ratio, (tuple, list)):\n                ratio = ratio[0] / ratio[1] if ratio[1] else 0\n            value = min(0.99, max(0.0, float(ratio)))\n        except (TypeError, ValueError, IndexError):\n            return\n        report(value, desc or "음악 생성 중")\n\n    report(0, "모델 준비 완료 · 음악 생성 시작")\n    start = time.monotonic()\n    result = generate_music(*handlers, params=params, config=config,\n                            save_dir=request["output_dir"], progress=progress)\n    if not result.success:\n        raise RuntimeError(result.status_message)\n    tracks = []\n    for audio in result.audios:\n        path = Path(audio["path"]).resolve()\n        if not path.is_file():\n            raise FileNotFoundError(path)\n        tracks.append({"path": str(path),\n                       "seed": (audio.get("params") or {}).get("seed"),\n                       "sample_rate": audio.get("sample_rate")})\n    if not tracks:\n        raise RuntimeError("생성된 음원 없음")\n    report(0.99, "결과 정리 중")\n    write_json(request["result_file"], {\n        "ok": True, "tracks": tracks, "generation_seconds": time.monotonic() - start\n    })\n\n\n# 외부 서버 없이 stdin으로 요청을 받아 순서대로 실행\nfor line in sys.stdin:\n    try:\n        request_path = json.loads(line)\n        if request_path is None:\n            break\n        request = json.loads(Path(request_path).read_text(encoding="utf-8"))\n        try:\n            run_job(request)\n        except Exception:\n            error = traceback.format_exc()\n            print(error, file=sys.stderr, flush=True)\n            write_json(request["result_file"], {"ok": False, "error": error})\n            break\n    except Exception:\n        traceback.print_exc()\n        break\n'
    _old_manager = getattr(sys, "_musicai_studio_manager", None)
    if _old_manager is not None:
        # Legacy managers predate the ownership lock. Only migrate while idle.
        if getattr(_old_manager, "operation_lock", None) is None:
            if any(t is not None and t.is_alive() for t in (getattr(_old_manager, "setup_thread", None), getattr(_old_manager, "gen_thread", None))):
                raise RuntimeError("기존 작업 진행 중: 관리자 인계 보류")
            _old_manager.operation_lock = threading.RLock()
        if not hasattr(_old_manager, "retired"):
            _old_manager.retired = False
        _pending = getattr(_old_manager, "setup_thread", None)
        if _pending is not None and _pending.is_alive():
            raise RuntimeError("기존 모델 설치가 진행 중입니다. 완료 후 다시 실행하세요.")
        _pending_generation = getattr(_old_manager, 'gen_thread', None)
        if _pending_generation is not None and _pending_generation.is_alive():
            raise RuntimeError('기존 음악 생성 또는 저장이 진행 중입니다. 완료 후 다시 실행하세요.')
    manager = Manager()
    manager.debug_fs = fs
    manager.load_preferences(fs)
    if _old_manager is not None:
        manager.remember_result(getattr(_old_manager, "gen_result", None))
        with _old_manager.operation_lock:
            if not manager.adopt_worker(_old_manager):
                _old_manager.release()
                _old_manager.retired = True
        atexit.unregister(_old_manager.release)
    sys._musicai_studio_manager = manager
    _registered_cleanup = atexit.register(manager.release)
    if not manager.reused_worker and (manager.root / 'setup.log').exists():
        _prior = manager.save_debug(fs, 'previous_session', include_history=True)
    return manager, registry


@app.cell
def _(mo, active_model):
    studio_mode = mo.ui.checkbox(value=True, label='새 MusicAI Studio UI (Alpha.1) — 끄면 기존 UI로 복귀') if active_model else None
    studio_mode
    return (studio_mode,)

@app.cell
def _(manager, fs, registry, collect_edit, edit_values, edit_output_seconds):
    TRANSLATION_SOURCE = "import json, sys, os\nos.environ['CUDA_VISIBLE_DEVICES']='-1'\nimport torch\nfrom transformers import AutoTokenizer, AutoModelForSeq2SeqLM\nname='Helsinki-NLP/opus-mt-ko-en'\nrevision='e42d1f4'\ntext=json.load(sys.stdin)['text']\ntorch.set_num_threads(2)\n# The official repository uses PyTorch bin weights; recent Transformers enforces torch safety checks.\nif tuple(int(x) for x in torch.__version__.split('+')[0].split('.')[:2]) < (2,6):\n    raise RuntimeError('CPU translation requires torch >= 2.6; use manual English or original text mode.')\ntok=AutoTokenizer.from_pretrained(name,revision=revision,trust_remote_code=False,token=False)\ninputs=tok(text,return_tensors='pt',truncation=False)\nif inputs['input_ids'].shape[1]>480: raise ValueError('Translation prompt exceeds 480 tokens; shorten the music description.')\nmodel=AutoModelForSeq2SeqLM.from_pretrained(name,revision=revision,trust_remote_code=False,token=False).to('cpu').eval()\nwith torch.inference_mode():\n    out=model.generate(**inputs,max_new_tokens=480,num_beams=4)\nprint(json.dumps({'translation':tok.decode(out[0],skip_special_tokens=True)},ensure_ascii=False))\n"
    class StudioBridge:
        """UI-only adapter. Never prepares, switches, or releases GPU workers."""
        def __init__(self, manager, fs, registry, collect_edit, edit_values, edit_output_seconds):
            self.m, self.fs, self.registry = manager, fs, registry
            self.collect_edit, self.edit_values, self.edit_output_seconds = collect_edit, edit_values, edit_output_seconds
            self.sources = [None,None,'']; self.entries=[]; self.catalog={}; self.presets={}; self.last_seq=0
            self.reply={}; self.cache={}; self.preview_transfer=None
            self.media_cache={}; self.media_paths={}; self.translation={}; self.translation_thread=None
        def translating(self):
            return self.translation_thread is not None and self.translation_thread.is_alive()
        def busy(self):
            return any(t is not None and t.is_alive() for t in (self.m.setup_thread,self.m.gen_thread))
        def translate_korean(self, text):
            # Use the independent CPU translation environment.
            import os, subprocess, json, shutil
            python=self.m.cpu_python(translation=True)
            cache=self.m.root/'translation_cache'; cache.mkdir(parents=True,exist_ok=True)
            env=dict(self.m.env,CUDA_VISIBLE_DEVICES='-1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',HF_HOME=str(cache),TOKENIZERS_PARALLELISM='false')
            for key in ('HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_TOKEN','HUGGING_FACE_HUB_TOKEN'): env.pop(key,None)
            script=TRANSLATION_SOURCE
            result=subprocess.run([str(python),'-c',script],input=json.dumps({'text':text},ensure_ascii=False),capture_output=True,text=True,env=env,timeout=600)
            if result.returncode: raise RuntimeError('CPU 번역 실패: '+(result.stderr.strip().splitlines()[-1] if result.stderr.strip() else '번역 모델 또는 라이브러리 확인 필요')[:350])
            answer=json.loads(result.stdout.strip().splitlines()[-1])['translation'].strip()
            if not answer or len(answer)>12000: raise ValueError('유효한 번역 결과가 없습니다.')
            return answer
        def start_translation(self,text):
            import re, threading
            if not isinstance(text,str) or not text.strip() or len(text)>12000: raise ValueError('음악 설명을 확인하세요.')
            if not re.search(r'[\u1100-\u11ff\u3130-\u318f\uac00-\ud7a3]',text):
                self.translation=dict(source=text,text=text,status='done',error='');return
            if self.translating(): raise RuntimeError('번역 진행 중입니다.')
            if self.translation.get('source')==text and self.translation.get('status')=='done': return
            self.translation=dict(source=text,text='',status='running',error='')
            def work():
                try: answer=self.translate_korean(text)
                except Exception as exc: self.translation=dict(source=text,text='',status='error',error=str(exc)[:500])
                else: self.translation=dict(source=text,text=answer,status='done',error='')
            self.translation_thread=threading.Thread(target=work,daemon=True,name='MusicAI-CPU-translation')
            self.translation_thread.start()
        def state(self):
            m=self.m; model=m.active_model
            records=[]
            if not self.busy():
                for r in m.available_results()[:100]:
                    tracks=[]
                    for i,t in enumerate(r['tracks']):
                        storage=t.get('storage',''); name=storage.rsplit('/',1)[-1] if m.valid_library_path(storage) else __import__('pathlib').Path(t['path']).name
                        tracks.append(dict(index=i,name=name,saved=m.valid_library_path(storage),seed=t.get('seed')))
                    records.append(dict(id=r['archive_id'],time=r.get('archived_at',''),kind='편집' if r['tracks'][0].get('metadata',{}).get('edit_op') else '생성',tracks=tracks))
            ready = m.ready_for(model)
            proc = m.process_for(model)
            return dict(flash_requested=getattr(m,"flash_requested_profile","safe"),flash_effective=getattr(m,"flash_effective_profile",None),flash_setup_error=str(m.setup_result[1])[-1500:] if model=="ace-music-v1-flash" and not self.busy() and getattr(m,"setup_result",None) and not m.setup_result[0] else "",model=model,model_name=self.registry.get(model,{}).get('name','모델 선택 필요'),ready=ready,pid=proc.pid if ready and proc is not None else None,busy=self.busy(),translating=self.translating(),translation=dict(self.translation),elapsed=int(__import__('time').monotonic()-m.gen_started) if self.busy() and m.gen_started is not None else 0,progress=list(m.gen_status),upload=list(m.upload_status),batch=[m.batch_index,m.batch_total],preferences=m.preferences,records=records,sources=[self.source_summary(s) for s in self.sources[:2]],presets=sorted(k for k,v in self.presets.items() if v['model']==model),error=(m.gen_result or {}).get('error','')[-1500:] if not self.busy() else '')
        def source_summary(self,s):
            return None if not s else {k:s[k] for k in ('name','duration','peaks')}
        def select_track(self,p):
            record=self.m.result_archive.get(p.get('record')); index=p.get('index')
            if not record or type(index) is not int or not 0<=index<len(record['tracks']): raise ValueError('결과 음원을 다시 선택하세요.')
            return record,index,record['tracks'][index]
        def close_media(self):
            for vf,reg,size in self.media_cache.values():
                try: reg.remove(vf)
                except Exception: pass
            self.media_cache.clear(); self.media_paths.clear()
        def direct_media(self,path):
            # Same virtual-file registry used by mo.audio in marimo 0.25.2.
            from marimo._runtime.context import get_context
            from marimo._runtime.virtual_file.virtual_file import VirtualFile
            ctx=get_context()
            if not ctx.virtual_files_supported: raise RuntimeError('virtual file unavailable')
            key=(str(path),path.stat().st_mtime_ns,path.stat().st_size)
            if key in self.media_cache:
                entry=self.media_cache.pop(key); self.media_cache[key]=entry
                return entry[0].url
            size=path.stat().st_size
            if not 0<size<=100_000_000: raise ValueError('직접 재생 파일 크기 제한')
            while self.media_cache and (len(self.media_cache)>=4 or sum(v[2] for v in self.media_cache.values())+size>120_000_000):
                old=next(iter(self.media_cache));v,reg,_=self.media_cache.pop(old);reg.remove(v)
            vf=VirtualFile.create_and_register(path.read_bytes(),path.suffix.lstrip('.'))
            if not vf.url.startswith('./@file/'): raise RuntimeError('direct media unavailable')
            self.media_cache[key]=(vf,ctx.virtual_file_registry,size)
            return vf.url
        def compact_media(self,path):
            import base64, subprocess, shutil, hashlib
            ff=shutil.which('ffmpeg')
            if ff:
                key=hashlib.sha256((str(path)+':'+str(path.stat().st_mtime_ns)+':'+str(path.stat().st_size)).encode()).hexdigest()
                folder=self.m.root/'browser_previews';folder.mkdir(parents=True,exist_ok=True)
                dest=folder/(key+'.mp3')
                if not dest.is_file() or not 0<dest.stat().st_size<=8_000_000:
                    temp=folder/(key+'.tmp.mp3')
                    try:
                        subprocess.run([ff,'-nostdin','-v','error','-y','-i',str(path),'-vn','-t','600','-ac','2','-ar','24000','-b:a','64k',str(temp)],capture_output=True,check=True,timeout=120)
                        temp.replace(dest)
                    finally: temp.unlink(missing_ok=True)
                # Bound disposable preview cache; never delete original audio.
                import os
                os.utime(dest,None)
                others=sorted((f for f in folder.glob('*.mp3') if f!=dest and not f.name.endswith('.tmp.mp3')),key=lambda f:f.stat().st_mtime_ns)
                total=dest.stat().st_size+sum(f.stat().st_size for f in others)
                while others and (len(others)>=24 or total>96_000_000):
                    old=others.pop(0); total-=old.stat().st_size; old.unlink(missing_ok=True)
                mime='audio/mpeg'; path=dest
            else:
                mime={'.wav':'audio/wav','.mp3':'audio/mpeg','.flac':'audio/flac','.ogg':'audio/ogg','.m4a':'audio/mp4','.aac':'audio/aac'}.get(path.suffix.lower(),'audio/wav')
            if not 0<path.stat().st_size<=8_000_000: raise ValueError('미리듣기 전송 제한 · 기존 UI에서 원본 재생을 사용하세요.')
            return dict(audio=base64.b64encode(path.read_bytes()).decode('ascii'),mime=mime)
        def media_payload(self,path,summary):
            from pathlib import Path
            import uuid
            path=Path(path).resolve()
            if not path.is_file() or not path.is_relative_to(self.m.root.resolve()): raise ValueError('재생 가능한 서버 음원이 없습니다.')
            token=uuid.uuid4().hex
            self.media_paths[token]=path
            while len(self.media_paths)>16: self.media_paths.pop(next(iter(self.media_paths)))
            result=dict(summary,token=token)
            try: result['url']=self.direct_media(path)
            except Exception: result.update(self.compact_media(path))
            return result
        def audio_payload(self,source):
            return self.media_payload(source['preview'],self.source_summary(source))
        def load_source(self,p):
            kind=p.get('kind')
            if kind=='library':
                path=p.get('path')
                if path not in self.entries or not self.m.valid_library_path(path): raise ValueError('목록에서 음원을 선택하세요.')
                key=('library',path)
                args=([],path,'0',None)
            elif kind=='result':
                r,i,t=self.select_track(p); key=('result',r['archive_id'],i); args=([],'',str(i+1),r)
            else: raise ValueError('지원하지 않는 음원 유형')
            if key not in self.cache:
                self.cache={key:self.m.load_edit_source(self.fs,*args[:3],record=args[3])}
            return self.cache[key]
        def handle(self,req):
            if not isinstance(req,dict): return self.reply
            seq=req.get('seq'); action=req.get('action'); p=req.get('payload',{})
            if type(seq) is not int or seq<=self.last_seq: return self.reply
            self.last_seq=seq
            try:
                if not isinstance(p,dict): raise ValueError('요청 오류')
                result=self.dispatch(action,p)
                self.reply=dict(seq=seq,ok=True,data=result,state=self.state())
            except Exception as exc:
                self.reply=dict(seq=seq,ok=False,error=str(exc)[:1500],state=self.state())
            return self.reply
        def dispatch(self,action,p):
            m=self.m; fs=self.fs; model=m.active_model
            if action=='status': return {}
            if action=='preview_fallback':
                path=self.media_paths.get(p.get('token'))
                if path is None: raise ValueError('재생 요청이 만료되었습니다. 다시 듣기를 선택하세요.')
                return {'fallback':self.compact_media(path)}
            if self.busy() or self.translating(): raise RuntimeError('현재 작업 완료 후 실행하세요.')
            if action=='flash_profile':
                started=m.switch_flash_profile(p.get('profile'))
                return {'message':'Flash 재시작 요청 접수' if started else '이미 적용된 실행 모드'}
            if action=='translate':
                self.start_translation(p.get('text'))
                return {'message':'CPU 번역 요청 접수'}
            if action=='generate':
                s=m.validate_preset(dict(model=model,settings=p))['settings']
                if self.registry[model]['engine']=='ace': s['guidance_scale']=1.0 if model.endswith('turbo') else s['cfg']
                original=p.get('prompt_original')
                if original is not None:
                    if not isinstance(original,str) or len(original)>12000 or self.translation.get('source')!=original or self.translation.get('status')!='done': raise ValueError('번역 원문이 변경되었습니다. 다시 번역하세요.')
                    s['prompt_original']=original
                    s['prompt_translation']='ko-en-cpu'
                if not m.begin_generation(fs,s): raise RuntimeError('이미 작업 중입니다.')
                return {'message':'생성 요청 완료'}
            if action=='edit':
                op=p.get('op'); valid=('repaint','extend_end','extend_start','bridge','cover','crossfade','trim','loop','fade','normalize')
                if op not in valid: raise ValueError('편집 작업 오류')
                if op in ('repaint','extend_end','extend_start','bridge','cover') and not self.registry[model]['ai_edit']: raise ValueError('현재 모델은 AI 편집을 지원하지 않습니다.')
                selection=p.get('selection'); values=p.get('values',{})
                if not isinstance(selection,list) or len(selection)!=2 or not isinstance(values,dict): raise ValueError('구간 설정 오류')
                import math
                if not all(type(v) in (int,float) and math.isfinite(v) for v in selection): raise ValueError('구간 숫자 오류')
                values={k:v for k,v in values.items() if k in ('prompt','lyrics','seconds','loops','strength','steps','cfg','count','seed','save')}
                s=self.collect_edit(model,tuple(self.sources),selection,self.edit_values(op,values)); length=self.edit_output_seconds(s,tuple(self.sources))
                if not 0<length<=600 or (not s['cpu_edit'] and length<10): raise ValueError('예상 결과 길이 오류')
                if not 0<=s['cover_strength']<=1 or not 2<=s['loop_repeats']<=20 or not 1<=s['guidance_scale']<=15: raise ValueError('편집 옵션 범위 오류')
                if s['count'] not in (1,2,4) or (not s['cpu_edit'] and not 1<=s['inference_steps']<=self.registry[model]['max_steps']): raise ValueError('생성 옵션 오류')
                if not m.begin_generation(fs,s): raise RuntimeError('이미 작업 중입니다.')
                return {'message':'편집 요청 완료'}
            if action=='scan':
                if hasattr(fs,'invalidate_cache'): fs.invalidate_cache('MusicAI/outputs')
                self.entries=sorted({str(x) for x in fs.ls('MusicAI/outputs',detail=False) if m.valid_library_path(str(x))}) if fs.exists('MusicAI/outputs') else []
                self.catalog=m.load_catalog(fs); self.cache={}
                return {'entries':[dict(path=x,**self.catalog.get(x,{})) for x in self.entries]}
            if action=='preview_source':
                slot=p.get('slot')
                if type(slot) is not int or slot not in (0,1) or self.sources[slot] is None: raise ValueError('먼저 음원을 불러오세요.')
                return {'preview':self.audio_payload(self.sources[slot]),'slot':slot}
            if action=='upload':
                import base64
                from types import SimpleNamespace
                from pathlib import Path
                name=p.get('name'); data=p.get('audio'); slot=p.get('slot')
                if type(slot) is not int or slot not in (0,1) or not isinstance(name,str) or len(name)>250 or Path(name).name!=name or '\\' in name or Path(name).suffix.lower() not in ('.wav','.flac','.mp3','.ogg','.m4a','.aac') or not isinstance(data,str) or len(data)>28_000_000: raise ValueError('지원되는 20MB 이하 음원을 선택하세요.')
                raw=base64.b64decode(data,validate=True)
                if not 0<len(raw)<=20_000_000: raise ValueError('업로드는 20MB 이하입니다.')
                source=m.load_edit_source(fs,[SimpleNamespace(name=name,contents=raw)],'','0')
                preview=self.audio_payload(source); self.sources[slot]=source
                return {'preview':preview,'slot':slot,'assigned':True}
            if action=='download':
                import base64
                r,i,t=self.select_track(p); path=m.local_result_path(fs,t)
                if not 0<path.stat().st_size<=30_000_000: raise ValueError('30MB 초과 원본은 기존 UI에서 다운로드하세요.')
                return {'download':{'name':path.name,'audio':base64.b64encode(path.read_bytes()).decode('ascii')}}
            if action=='preview' and p.get('kind')=='result':
                r,i,t=self.select_track(p); path=m.local_result_path(fs,t)
                name=t.get('storage','').rsplit('/',1)[-1] if m.valid_library_path(t.get('storage','')) else path.name
                return {'preview':self.media_payload(path,dict(name=name,duration=None,peaks=[])), 'slot':None,'assigned':False}
            if action in ('preview','source'):
                source=self.load_source(p)
                preview=self.audio_payload(source)
                if action=='source':
                    slot=p.get('slot');
                    if type(slot) is not int or slot not in (0,1): raise ValueError('트랙 오류')
                    self.sources[slot]=source
                return {'preview':preview,'slot':p.get('slot') if action=='source' else None,'assigned':action=='source'}
            if action=='clear_source':
                slot=p.get('slot')
                if type(slot) is not int or slot not in (0,1): raise ValueError('트랙 오류')
                self.sources[slot]=None;return {}
            if action=='save':
                r,i,t=self.select_track(p); return m.save_named_result(fs,i,p.get('name',''),record=r)
            if action=='catalog':
                path=p.get('path')
                if path not in self.entries: raise ValueError('음원을 선택하세요.')
                entry=m.save_catalog_entry(fs,path,p.get('values',{}));self.catalog[path]=entry;return {'entry':entry,'path':path}
            if action=='metadata':
                if p.get('kind')=='result': return {'metadata':self.select_track(p)[2].get('metadata',{})}
                path=p.get('path')
                if path not in self.entries: raise ValueError('음원을 선택하세요.')
                return {'metadata':m.read_json_file(fs,path+'.json',limit=512_000) or {}}
            if action=='presets': self.presets=m.load_presets(fs); return {}
            if action=='preset_save': self.presets=m.save_preset(fs,p.get('name',''),model,p.get('settings',{}));return {}
            if action=='preset_load':
                entry=m.validate_preset(self.presets[p['name']]);
                if entry['model']!=model: raise ValueError('다른 모델의 프리셋')
                return {'settings':entry['settings']}
            if action=='preferences': m.save_preferences(fs,p);return {}
            raise ValueError('지원하지 않는 요청')
    import sys as _sys
    _prior_bridge=getattr(_sys,'_musicai_studio_bridge',None)
    if _prior_bridge is not None and hasattr(_prior_bridge,'close_media'): _prior_bridge.close_media()
    studio_bridge=StudioBridge(manager,fs,registry,collect_edit,edit_values,edit_output_seconds)
    _sys._musicai_studio_bridge=studio_bridge
    return (studio_bridge,)

@app.cell
def _(mo, studio_mode, studio_bridge):
    studio_widget=None
    _failure=None
    if studio_mode is not None and studio_mode.value:
        try:
            import anywidget as _aw
            import traitlets as _tl
            class _StudioWidget(_aw.AnyWidget):
                _esm = 'function renderStudio({model,el,register}) {\n const css="/* MusicAI listening room: adapted from getdesign.md Suno analysis. */\\n.musicai-studio-v2{--bg:#101012;--surface:#19191b;--surface2:#252529;--line:#303032;--fg:#f7f4ef;--muted:#a3a3a3;--accent:#fd429c;--primary:#f7f4ef;--on-primary:#101012;--success:#02d95c;--danger:#ff9b9b;box-sizing:border-box;font-family:Inter,Arial,system-ui,sans-serif;background:#000;color:var(--fg);border:1px solid var(--line);border-radius:20px;overflow:hidden;line-height:1.45;min-width:0;width:100%;height:min(900px,calc(100vh - 80px));height:min(900px,calc(100dvh - 80px));display:grid;grid-template-rows:auto auto auto minmax(0,1fr) auto;font-size:14px;color-scheme:dark;isolation:isolate}\\n.musicai-studio-v2[data-theme=light]{--bg:#f7f4ef;--surface:#fff;--surface2:#eeeae5;--line:#d9d4ce;--fg:#101012;--muted:#615e5d;--accent:#b52a60;--primary:#101012;--on-primary:#f7f4ef;--success:#167b46;--danger:#ad2929;background:#e9e4df;color-scheme:light}\\n.musicai-studio-v2:fullscreen{height:100%;height:100dvh;width:100%;max-width:none;max-height:none;margin:0;border:0;border-radius:0}\\n.musicai-studio-v2 *{box-sizing:border-box}.musicai-studio-v2 button,.musicai-studio-v2 input,.musicai-studio-v2 select,.musicai-studio-v2 textarea{font:inherit}.musicai-studio-v2 button{cursor:pointer;border:1px solid var(--line);border-radius:9999px;background:var(--surface2);color:var(--fg);padding:8px 16px;display:inline-flex;align-items:center;justify-content:center;gap:7px;min-height:40px;transition:background .16s,border-color .16s}.musicai-studio-v2 button:hover:not(:disabled){border-color:var(--muted);background:var(--surface)}.musicai-studio-v2 button:disabled{opacity:.45;cursor:not-allowed}.musicai-studio-v2 :focus-visible{outline:2px solid var(--accent);outline-offset:2px}.musicai-studio-v2 button.primary{background:var(--primary);border-color:transparent;color:var(--on-primary);font-weight:600}.musicai-studio-v2 button[data-act=generate]{background:linear-gradient(110deg,#b92e57,#a94415);color:#fff;min-height:48px;font-size:16px;letter-spacing:.1px}.musicai-studio-v2 button.ghost{background:transparent}.musicai-studio-v2 svg.icon{width:19px;height:19px;flex-shrink:0;fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}.musicai-studio-v2 h1,.musicai-studio-v2 h2,.musicai-studio-v2 h3,.musicai-studio-v2 p{margin:0}.musicai-studio-v2 h1{font-family:Georgia,\'Times New Roman\',serif;font-size:clamp(30px,4vw,48px);font-weight:400;letter-spacing:-1.4px;line-height:1.12}.musicai-studio-v2 h2{font-size:16px;font-weight:600;letter-spacing:-.25px}.musicai-studio-v2 .muted{color:var(--muted);font-size:12px}.musicai-studio-v2 .eyebrow{color:var(--muted);font-size:10px;font-weight:600;letter-spacing:1.8px;text-transform:uppercase}.musicai-studio-v2 .top{display:flex;align-items:center;gap:8px;padding:10px 16px;background:var(--bg);border-bottom:1px solid var(--line);min-width:0}.musicai-studio-v2 .brand{display:flex;align-items:center;gap:10px;margin-right:auto;min-width:0}.musicai-studio-v2 .logo{width:36px;height:36px;background:var(--primary);border-radius:50%;display:grid;place-items:center;color:var(--on-primary);flex-shrink:0}.musicai-studio-v2 .brand b{font-size:19px;letter-spacing:-.8px}.musicai-studio-v2 .status{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:12px;min-width:0}.musicai-studio-v2 .dot{width:7px;height:7px;border-radius:50%;background:var(--success);flex-shrink:0}.musicai-studio-v2 .top button{padding:0;width:40px;height:40px;flex-shrink:0}.musicai-studio-v2 .body{display:grid;grid-template-columns:208px minmax(0,1fr);min-height:0;min-width:0;overflow:hidden;gap:8px;padding:8px}.musicai-studio-v2 nav{background:var(--bg);border-radius:12px;padding:16px 10px;display:flex;flex-direction:column;gap:4px;overflow:auto;min-height:0}.musicai-studio-v2 nav button{justify-content:flex-start;border:0;background:transparent;color:var(--muted);font-size:14px;padding:8px 14px;white-space:nowrap;min-height:48px;flex-shrink:0}.musicai-studio-v2 nav button[aria-current=page]{background:var(--primary);color:var(--on-primary);font-weight:600}.musicai-studio-v2 nav .navfoot{margin-top:auto;padding:12px 8px;overflow-wrap:anywhere}.musicai-studio-v2 main{background:var(--bg);border-radius:12px;padding:20px 24px 24px;min-width:0;min-height:0;overflow:auto;overscroll-behavior:contain;display:flex;flex-direction:column;gap:16px;scrollbar-color:var(--line) transparent}.musicai-studio-v2 main>*{flex-shrink:0}.musicai-studio-v2 .hero{padding:16px 12px;display:grid;gap:7px;isolation:isolate;position:relative;overflow:hidden;border-radius:20px}.musicai-studio-v2 main[data-page=create] .hero{background:radial-gradient(ellipse at 93% 5%,#e6612129,transparent 48%),radial-gradient(ellipse at 75% 100%,#e6446828,transparent 62%)}.musicai-studio-v2 .panel{background:var(--surface);border:1px solid var(--line);border-radius:20px;padding:20px;display:grid;gap:14px;min-width:0}.musicai-studio-v2 .row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.musicai-studio-v2 .between{justify-content:space-between}.musicai-studio-v2 .grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.musicai-studio-v2 .creategrid{display:grid;grid-template-columns:minmax(0,7fr) minmax(180px,3fr);gap:12px;align-items:stretch}.musicai-studio-v2 .composer{background:var(--surface2);align-content:start}.musicai-studio-v2 .composer textarea[data-key=prompt]{border:0;background:transparent;padding:8px 0;font-size:17px;min-height:148px;line-height:1.55}.musicai-studio-v2 .composer button[data-tag]{min-height:36px;padding:4px 12px;background:var(--surface)}.musicai-studio-v2 .stack{display:grid;gap:10px;min-width:0;align-content:start}.musicai-studio-v2 label.field{display:grid;gap:6px;font-size:13px;font-weight:500;color:var(--muted);min-width:0}.musicai-studio-v2 input:not([type=checkbox]):not([type=range]),.musicai-studio-v2 select,.musicai-studio-v2 textarea{border:1px solid var(--line);border-radius:12px;background:var(--bg);color:var(--fg);padding:10px 12px;width:100%;min-width:0}.musicai-studio-v2 textarea{resize:vertical;line-height:1.6;min-height:100px}.musicai-studio-v2 input[type=checkbox],.musicai-studio-v2 input[type=range]{accent-color:var(--primary)}.musicai-studio-v2 .check{display:flex;align-items:center;gap:8px;font-size:13px;color:var(--muted)}.musicai-studio-v2 .metric{font-family:Georgia,serif;font-size:30px;letter-spacing:-.8px;font-weight:400;font-variant-numeric:tabular-nums}.musicai-studio-v2 .summary{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.musicai-studio-v2 .summary>div{background:var(--surface2);border-radius:12px;padding:12px}.musicai-studio-v2 .pill{border:1px solid var(--line);border-radius:9999px;padding:4px 10px;color:var(--muted);font-size:11px}.musicai-studio-v2 .actions{display:flex;gap:7px;flex-wrap:wrap}.musicai-studio-v2 .track{display:flex;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line);min-width:0}.musicai-studio-v2 .track:last-child{border-bottom:0}.musicai-studio-v2 .disc{display:grid;place-items:center;flex-shrink:0;width:48px;height:48px;border-radius:12px;background:linear-gradient(145deg,#4f263a,#242126);color:#f7f4ef}.musicai-studio-v2 .track:nth-child(3n+2) .disc{background:linear-gradient(145deg,#70502e,#292526)}.musicai-studio-v2 .track:nth-child(3n+3) .disc{background:linear-gradient(145deg,#244e4a,#242629)}.musicai-studio-v2 .trackname{flex:1;min-width:0;overflow-wrap:anywhere}.musicai-studio-v2 .trackname strong{display:block;font-size:14px}.musicai-studio-v2 .track .actions button{padding:6px 10px;min-height:40px;font-size:12px}.musicai-studio-v2 .notice{padding:6px 16px;color:var(--muted);font-size:12px;background:var(--bg);border-bottom:1px solid var(--line);overflow-wrap:anywhere;max-height:68px;overflow:auto}.musicai-studio-v2 .notice[data-error=true]{color:var(--danger)}.musicai-studio-v2 .progress{height:4px;background:var(--surface2);overflow:hidden}.musicai-studio-v2 .progress>div{height:100%;background:var(--accent);transition:width .25s}.musicai-studio-v2 .player{background:var(--bg);border-top:1px solid var(--line);padding:10px 16px max(10px,env(safe-area-inset-bottom));display:grid;grid-template-columns:minmax(120px,1fr) minmax(160px,2fr);gap:12px;align-items:center;min-width:0;z-index:2}.musicai-studio-v2 .player .row{flex-wrap:nowrap;min-width:0}.musicai-studio-v2 .wave{width:100%;display:block;background:var(--bg);border-radius:12px;touch-action:none;cursor:crosshair;color:var(--accent)}.musicai-studio-v2 .empty{border:1px dashed var(--line);border-radius:12px;padding:28px 15px;text-align:center;color:var(--muted);font-size:13px}.musicai-studio-v2 details{border:1px solid var(--line);border-radius:12px;padding:12px}.musicai-studio-v2 summary{cursor:pointer;font-weight:600;color:var(--muted)}.musicai-studio-v2 details[open] summary{margin-bottom:12px}.musicai-studio-v2 pre{white-space:pre-wrap;overflow-wrap:anywhere;max-height:280px;overflow:auto;font-size:11px}.musicai-studio-v2 .pager{display:flex;align-items:center;justify-content:space-between;gap:8px}.musicai-studio-v2 .settingshint{font-size:12px;color:var(--muted)}.musicai-studio-v2 .transport{display:grid;grid-template-columns:44px minmax(40px,1fr) 65px;gap:12px;align-items:center;min-width:0}.musicai-studio-v2 .transport [data-play]{border-radius:50%;width:44px;height:44px;background:var(--primary);color:var(--on-primary);border:0;padding:0}.musicai-studio-v2 .transport input{width:100%;min-width:0}.musicai-studio-v2 audio[hidden]{display:none}.musicai-studio-v2[data-density=compact] main{padding:12px;gap:10px}.musicai-studio-v2[data-density=compact] .panel{padding:12px;gap:9px}\\n@media(max-width:820px){.musicai-studio-v2 .body{grid-template-columns:58px minmax(0,1fr)}.musicai-studio-v2 nav button span,.musicai-studio-v2 .navfoot{display:none}.musicai-studio-v2 nav{padding:8px 5px}.musicai-studio-v2 nav button{justify-content:center;padding:8px}.musicai-studio-v2 main{padding:16px}.musicai-studio-v2 .creategrid{grid-template-columns:1fr}.musicai-studio-v2 .top .modeltext{display:none}}\\n@media(max-width:530px){.musicai-studio-v2 .body{display:grid;grid-template-columns:1fr;grid-template-rows:auto minmax(0,1fr);gap:4px;padding:4px}.musicai-studio-v2 nav{flex-direction:row;justify-content:space-between;padding:4px;overflow:auto}.musicai-studio-v2 nav button{padding:8px;flex:1;min-height:40px}.musicai-studio-v2 main{padding:12px}.musicai-studio-v2 .grid{grid-template-columns:1fr}.musicai-studio-v2 .player{grid-template-columns:1fr;padding:8px 12px;gap:5px}.musicai-studio-v2 .player .disc{width:32px;height:32px}.musicai-studio-v2 .top{padding:8px;gap:4px}.musicai-studio-v2 .top .readytext{display:none}.musicai-studio-v2 .top button{width:36px;height:36px;min-height:36px}.musicai-studio-v2 .track{flex-wrap:wrap}.musicai-studio-v2 .track .actions{width:100%}.musicai-studio-v2 .panel{padding:12px}.musicai-studio-v2 .metric{font-size:21px}.musicai-studio-v2 .hero{padding:12px 4px}.musicai-studio-v2 .brand b{font-size:16px}.musicai-studio-v2 .brand{gap:5px}}\\n@media(max-height:540px){.musicai-studio-v2 .top{padding-block:4px}.musicai-studio-v2 .notice{max-height:40px;padding-block:3px}.musicai-studio-v2 .player{padding-block:4px}.musicai-studio-v2 .body{padding-block:4px}.musicai-studio-v2 .player .disc{width:32px;height:32px}}\\n@media(prefers-reduced-motion:reduce){.musicai-studio-v2 *{transition:none!important}}\\n";\n const esc=s=>String(s??\'\').replace(/[&<>"\']/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\',"\'":\'&#39;\'}[c]));\n const paths={create:\'<path d="M12 2v20M2 12h20M5 5l14 14M19 5 5 19"/>\',edit:\'<path d="M2 12h3l2-7 4 14 4-14 3 7h4"/>\',library:\'<rect x="3" y="4" width="4" height="16" rx="1"/><rect x="10" y="4" width="4" height="16" rx="1"/><path d="m17 5 4 15"/>\',history:\'<path d="M3 12a9 9 0 1 1 3 6M3 4v8h8M12 7v5l4 2"/>\',settings:\'<path d="M4 6h16M4 12h16M4 18h16"/><circle cx="8" cy="6" r="2"/><circle cx="16" cy="12" r="2"/><circle cx="10" cy="18" r="2"/>\',disc:\'<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="M5 12a7 7 0 0 1 7-7m0 14a7 7 0 0 0 7-7"/>\',play:\'<path d="m8 5 12 7-12 7Z"/>\',refresh:\'<path d="M20 7v5h-5M4 17v-5h5M5 8a8 8 0 0 1 14-2l1 6M4 12l1 6a8 8 0 0 0 14-2"/>\'};\n const icon=k=>`<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">${paths[k]||paths.disc}</svg>`;\n const root=document.createElement(\'section\');root.className=\'musicai-studio-v2\';const style=document.createElement(\'style\');style.textContent=css+`.musicai-studio-v2 .progress{height:auto;min-height:0;padding:7px 16px;background:var(--bg);display:grid;gap:4px}.musicai-studio-v2 .progress .bar{height:12px;border-radius:999px;background:var(--surface2);overflow:hidden}.musicai-studio-v2 .progress .bar>i{display:block;height:100%;background:var(--accent);transition:width .25s}.musicai-studio-v2 .progress .joblabel{display:flex;justify-content:space-between;gap:8px;font-size:12px;color:var(--fg)}.musicai-studio-v2 .jobprogress{height:14px;width:100%;accent-color:var(--accent)}.musicai-studio-v2 .progress[data-running=false]{padding-block:3px}.musicai-studio-v2 .progress[data-running=false] .bar{height:5px}.musicai-studio-v2 .translation{display:grid;gap:6px}.musicai-studio-v2 .translation textarea{min-height:75px}`;root.append(style);register(()=>root.remove());el.append(root);\n let state=model.get(\'initial\')||{},seq=Number(model.get(\'request\')?.seq)||0,pending=0,deferred=null,uncertain=false,closed=false,page=\'create\',entries=[],query=\'\',filter=\'all\',offset=0,selected=null,meta=null,selection=[0,30],lastSource=null,lastAudio=null,clipEnd=null,timeout=0,pendingAction="",lastPoll=0,transfer=null,audioURL=null,mediaKey=null,mediaCache=new Map(),directTimer=0,activePreview=null,translated=\'\',translationSource=\'\',autoTranslate=true,queuedGenerate=null;\n const preferences=()=>state.preferences||{};\n const defaults=()=>({prompt:\'Playful instrumental background music for Korean variety shows, catchy melodies, lighthearted jazz and funk, no vocals.\',lyrics:\'\',instrumental:true,duration:Number(preferences().duration||120),bpm:110,auto_bpm:false,count:Number(preferences().count||2),repeats:1,format:preferences().format||\'wav\',save:preferences().auto_save??true,seed:\'\',inference_steps:state.model?.endsWith(\'sft\')?50:8,cfg:7,lm_cfg_scale:2,lm_temperature:.85,lm_top_p:.9,lm_top_k:0,lm_negative_prompt:\'NO USER INPUT\',thinking:true,use_cot_caption:true,use_cot_metas:true,use_cot_language:true,use_constrained_decoding:true});\n let draft=defaults(),edit={op:\'repaint\',prompt:\'Continue the musical style naturally, preserve rhythm, timbre and mood, smooth transitions.\',lyrics:\'\',seconds:10,loops:3,strength:.8,steps:state.model?.endsWith(\'sft\')?50:8,cfg:7,count:1,seed:\'\',save:preferences().auto_save??true},prefs={...preferences()},presetName=\'\',saveName=\'\',catalogDraft={favorite:false,tags:\'\',note:\'\'};\n root.insertAdjacentHTML(\'beforeend\',`<header class="top"><div class="brand"><div class="logo">${icon(\'edit\')}</div><div><b>MusicAI<span style="color:var(--accent)">.</span></b><div class="eyebrow" style="font-size:9px">STUDIO / V1.7 ALPHA.1</div></div></div><div class="status"><span class="dot"></span><span class="modeltext"></span><span class="readytext"></span></div><button type="button" data-status aria-label="연결 상태 새로고침">${icon(\'refresh\')}</button><button type="button" data-fullscreen aria-label="스튜디오 전체화면" title="스튜디오 전체화면"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5"/></svg></button><button type="button" data-theme-toggle aria-label="테마 전환">◐</button></header><div class="notice" role="status" aria-live="polite">새 스튜디오 · 기존 엔진 연결</div><div class="progress" data-running="false"><div class="joblabel"><b data-job-label>생성 대기</b><span data-job-percent>0%</span></div><div class="bar" role="progressbar" aria-label="전체 생성 진행률" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i style="width:0%"></i></div></div><div class="body"><nav aria-label="작업 공간"></nav><main></main></div><footer class="player"><div class="row"><div class="disc">${icon(\'disc\')}</div><div class="trackname"><strong class="nowname">재생할 음원 선택</strong><span class="muted nowtime">공통 플레이어</span></div></div><div class="transport"><button type="button" data-play aria-label="재생 / 일시정지">${icon(\'play\')}</button><input type="range" min="0" max="1000" value="0" data-seek aria-label="재생 위치"><input type="range" min="0" max="1" step=".05" value=".8" data-volume aria-label="음량"><audio hidden preload="metadata" aria-label="공통 플레이어"></audio></div></footer>`);\n const main=root.querySelector(\'main\'),nav=root.querySelector(\'nav\'),audio=root.querySelector(\'audio\'),notice=root.querySelector(\'.notice\');\n const fsButton=root.querySelector(\'[data-fullscreen]\');\n const syncFullscreen=()=>{const active=document.fullscreenElement===root;fsButton.setAttribute(\'aria-pressed\',String(active));fsButton.title=active?\'전체화면 종료\':\'스튜디오 전체화면\';fsButton.setAttribute(\'aria-label\',fsButton.title)};\n const toggleFullscreen=async()=>{try{if(document.fullscreenElement===root){await document.exitFullscreen()}else if(root.requestFullscreen){await root.requestFullscreen()}else throw new Error(\'전체화면 API 미지원\')}catch(e){showNotice(\'이 환경에서 스튜디오 전체화면이 제한됩니다. 내부 스크롤을 이용하세요.\',true)}syncFullscreen()};\n register(()=>document.removeEventListener(\'fullscreenchange\',syncFullscreen));\n document.addEventListener(\'fullscreenchange\',syncFullscreen);\n const tabs=[[\'create\',\'음악 생성\'],[\'edit\',\'음악 편집\'],[\'library\',\'라이브러리\'],[\'history\',\'결과 보관함\'],[\'settings\',\'설정\']];\n audio.volume=.8;\n const showNotice=(s,err=false)=>{notice.textContent=s;notice.dataset.error=String(err)};\n const theme=()=>{root.dataset.theme=prefs.theme===\'밝은 카드\'?\'light\':prefs.theme===\'어두운 카드\'?\'dark\':(matchMedia(\'(prefers-color-scheme: light)\').matches?\'light\':\'dark\');root.dataset.density=prefs.density===\'간결\'?\'compact\':\'normal\';root.style.setProperty(\'--accent\',({\'블루\':root.dataset.theme===\'light\'?\'#2458a7\':\'#82b4ff\',\'민트\':root.dataset.theme===\'light\'?\'#16775f\':\'#67d9b4\',\'보라\':root.dataset.theme===\'light\'?\'#6441b5\':\'#a78bfa\'})[prefs.accent]||(root.dataset.theme===\'light\'?\'#b52a60\':\'#fd429c\'));};\n const status=()=>{const waiting=pendingAction===\'generate\'||pendingAction===\'edit\',working=state.busy||waiting||state.translating;root.querySelector(\'.modeltext\').textContent=state.model_name||\'모델 준비\';root.querySelector(\'.readytext\').textContent=state.translating?\'번역 중\':state.busy||waiting?\'작업 중\':state.ready?\'Engine ready\':\'준비 필요\';root.querySelector(\'.dot\').style.background=state.ready?\'var(--success)\':\'var(--danger)\';let progress=state.busy?Math.max(0,Math.min(100,Math.floor(100*((state.batch?.[0]||1)-1+(Number(state.progress?.[1])||0)/100)/Math.max(1,state.batch?.[1]||1)))):working?0:state.records?.length&&!state.error?100:0;const label=state.translating?\'한국어 → 영어 번역 중 · CPU (최초 다운로드 가능)\':waiting?\'작업 요청 접수 확인 중\':state.busy?`${state.progress?.[0]||\'작업 중\'} · 경과 ${state.elapsed||0}초 · ${state.progress?.[2]||\'\'}`:state.error?\'최근 작업 실패\':state.records?.length?\'최근 작업 완료\':\'음악 생성 대기\';const bar=root.querySelector(\'.progress\');bar.dataset.running=String(working);bar.querySelector(\'[data-job-label]\').textContent=label;bar.querySelector(\'[data-job-percent]\').textContent=progress+\'%\';bar.querySelector(\'.bar\').setAttribute(\'aria-valuenow\',progress);bar.querySelector(\'.bar i\').style.width=progress+\'%\';const box=main.querySelector(\'[data-job-status]\');if(box){box.querySelector(\'span\').textContent=label;const p=box.querySelector(\'progress\');if(state.translating||waiting)p.removeAttribute(\'value\');else p.value=progress;}if(state.busy&&!transfer)showNotice(`${label} · 전체 ${progress}%${state.upload?.[3]?\' · Drive \'+state.upload[0]+\'/\'+state.upload[3]:\'\'}`);if(waiting)showNotice(\'작업 요청 전송 중 · 접수 확인 대기\');root.querySelectorAll(\'[data-act]\').forEach(b=>{const disabled=((!!pending&&pendingAction!==\'status\'||!!deferred||uncertain||working)&&b.dataset.act!==\'status\')||b.dataset.invalid===\'true\'||(b.dataset.act===\'generate\'&&!state.ready);if(b.disabled!==disabled)b.disabled=disabled;});};\n const request=(action,payload={})=>{if(closed)return;if(pending){if(pendingAction===\'status\'&&action!==\'status\'&&!deferred&&!uncertain&&(!state.busy&&!state.translating||action===\'preview_fallback\')){deferred={action,payload:JSON.parse(JSON.stringify(payload))};status()}return}if((uncertain||state.busy||state.translating)&&![\'status\',\'preview_fallback\'].includes(action))return;pending=++seq;pendingAction=action;if(action===\'status\')lastPoll=Date.now();else if(action===\'preview_fallback\')showNotice(\'직접 재생 연결 불가 · 압축 미리듣기 준비 중\');else if(action===\'translate\')showNotice(\'CPU 번역 준비 중 · 처음에는 모델 다운로드가 필요할 수 있습니다.\');else showNotice(\'요청 중 · \'+action);clearTimeout(timeout);timeout=setTimeout(()=>{if(pending){pending=0;pendingAction=\'\';deferred=null;queuedGenerate=null;uncertain=true;transfer=null;showNotice(\'응답 지연 · 자동으로 연결 상태를 다시 확인합니다. 중복 실행하지 마세요.\',true);status()}},action===\'status\'?7000:90000);try{model.set(\'request\',{seq,action,payload});model.save_changes();status()}catch(err){clearTimeout(timeout);pending=0;pendingAction=\'\';deferred=null;queuedGenerate=null;uncertain=true;showNotice(\'연결 오류: \'+String(err),true);status()}};\n const hero=(n,title,desc)=>`<div class="hero"><span class="eyebrow">${n}</span><h1>${title}</h1><p class="muted">${desc}</p></div>`;\n const field=(k,label,value,type=\'text\',attrs=\'\')=>`<label class="field">${label}<input data-key="${k}" type="${type}" value="${esc(value)}" ${attrs}></label>`;\n const area=(k,label,v)=>`<label class="field">${label}<textarea data-key="${k}" rows="4">${esc(v)}</textarea></label>`;\n const check=(k,label,v)=>`<label class="check"><input type="checkbox" data-key="${k}" ${v?\'checked\':\'\'}>${label}</label>`;\n const select=(k,label,v,opts)=>`<label class="field">${label}<select data-key="${k}">${opts.map(x=>{const [a,b]=Array.isArray(x)?x:[x,x];return `<option value="${esc(a)}" ${String(v)===String(a)?\'selected\':\'\'}>${esc(b)}</option>`}).join(\'\')}</select></label>`;\n const btn=(a,label,primary=false,extra=\'\')=>`<button type="button" data-act="${a}" class="${primary?\'primary\':\'\'}" ${extra}>${label}</button>`;\n const trackRow=(t,attrs)=>`<div class="track"><div class="disc">${icon(\'disc\')}</div><div class="trackname"><strong>${esc(t.name)}</strong><span class="muted">${esc(t.sub||\'\')}</span></div><div class="actions">${btn(\'preview\',icon(\'play\')+\' 듣기\',false,attrs)}${btn(\'source\',\'A\',false,attrs+\' data-slot="0"\')}${btn(\'source\',\'B\',false,attrs+\' data-slot="1"\')}${btn(\'choose\',\'선택\',false,attrs)}</div></div>`;\n const isStable=()=>state.model===\'stable-audio-3-medium\';const isNew=()=>isStable()||state.model===\'ace-music-v1-flash\';\n const generation=()=>hero(\'01 / CREATE\',\'Create your sound.\',\'상상하는 음악을 설명하고, 원하는 결과를 만들어 보세요.\')+`<div class="creategrid"><section class="panel composer"><div class="row between"><h2>음악 설명</h2><span class="pill">${isStable()||draft.instrumental?\'Instrumental\':\'Vocal\'}</span></div>${area(\'prompt\',\'프롬프트 (한국어·영어)\',draft.prompt)}<div class="translation">${check(\'auto_translate\',\'한국어 자동 번역 (CPU)\',autoTranslate)}${btn(\'translate\',\'한국어 → 영어 번역 미리보기\')}<span class="muted">처음 번역 시 CPU 모델 다운로드가 필요할 수 있습니다. 가사는 변경하지 않습니다.</span>${translationSource===draft.prompt&&translated?area(\'translated_prompt\',\'영어 변환 결과 · 수정 가능\',translated):\'\'}${state.translation?.status===\'error\'&&state.translation.source===draft.prompt?`<span class="muted">${esc(state.translation.error)}</span>`:\'\'}</div><div class="row">${isStable()?\'연주곡 전용\':check(\'instrumental\',\'연주곡 · 보컬 없음\',draft.instrumental)}</div>${isStable()||draft.instrumental?\'\':area(\'lyrics\',\'가사\',draft.lyrics)}<div class="row"><span class="muted">추천 키워드</span>${[\'Jazz\',\'Funk\',\'Cinematic\',\'Orchestral\',\'Upbeat\',\'Ambient\'].map(t=>`<button type="button" data-tag="${t}" class="ghost">+ ${t}</button>`).join(\'\')}</div></section><section class="panel"><h2>Sound controls</h2>${field(\'duration\',\'길이 (초)\',draft.duration,\'number\',`min="${isNew()?1:10}" max="${isStable()?380:600}"`)}${isNew()?\'WAV 전용\':`${field(\'bpm\',\'BPM\',draft.bpm,\'number\',\'min="40" max="200"\')}${check(\'auto_bpm\',\'자동 BPM\',draft.auto_bpm)}${field(\'inference_steps\',\'추론 단계\',draft.inference_steps,\'number\',`min="1" max="${state.model?.endsWith(\'sft\')?100:20}"`)}${select(\'format\',\'파일 형식\',draft.format,[\'wav\',\'flac\',\'mp3\'])}`}</section></div><section class="panel"><div class="summary"><div><div class="muted">길이</div><div class="metric" data-duration>${esc(draft.duration)}s</div></div><div><div class="muted">템포</div><div class="metric" data-bpm>${isNew()?\'—\':draft.auto_bpm?\'Auto\':esc(draft.bpm)}</div></div><div><div class="muted">생성 곡 수</div><div class="metric" data-total>${draft.count*draft.repeats}</div></div></div><div class="grid">${select(\'count\',\'한 번에 생성\',draft.count,[1,2,4])}${select(\'repeats\',\'반복 횟수\',draft.repeats,Array.from({length:10},(_,i)=>i+1))}${isStable()?\'\':field(\'seed\',\'고정 시드 (공란 = 무작위)\',draft.seed,\'number\',\'min="0"\')}${check(\'save\',\'Drive 자동 저장\',draft.save)}</div>${isNew()?\'\':`<details><summary>고급 추론 설정</summary><div class="grid">${[[\'cfg\',\'DiT CFG\',1,15,.1],[\'lm_cfg_scale\',\'LM CFG\',1,3,.1],[\'lm_temperature\',\'다양성\',0,2,.01],[\'lm_top_p\',\'Top-P\',0,1,.01],[\'lm_top_k\',\'Top-K\',0,100,1]].map(([k,l,a,b,s])=>field(k,l,draft[k],\'number\',`min="${a}" max="${b}" step="${s}"`)).join(\'\')}</div>${area(\'lm_negative_prompt\',\'제외 프롬프트\',draft.lm_negative_prompt)}${[[\'thinking\',\'의미 코드 추론\'],[\'use_cot_caption\',\'설명 자동 개선\'],[\'use_cot_metas\',\'메타데이터 추론\'],[\'use_cot_language\',\'보컬 언어 감지\'],[\'use_constrained_decoding\',\'출력 형식 제약\']].map(([k,l])=>check(k,l,draft[k])).join(\'\')}</details>`}<details><summary>생성 프리셋</summary><div class="row">${btn(\'presets\',\'목록 갱신\')}${field(\'preset_name\',\'프리셋 이름\',presetName)}${btn(\'preset_save\',\'현재 설정 저장\')}</div>${(state.presets||[]).map(n=>btn(\'preset_load\',esc(n),false,`data-name="${esc(n)}"`)).join(\' \')}</details>${btn(\'generate\',icon(\'create\')+\' 음악 생성\',true)}<div data-job-status class="stack" role="status" aria-live="polite"><span></span><progress class="jobprogress" max="100" value="0" aria-label="생성 진행률"></progress></div></section>`+recentResults();\n const recentResults=()=>{const r=state.records?.[0];return `<section class="panel" data-recent-results><div class="row between"><h2>최근 작업 결과</h2><button type="button" data-nav="history">전체 결과 보관함</button></div>${r?r.tracks.map(t=>trackRow({name:t.name,sub:t.saved?\'Drive 저장\':\'임시 보관\'},`data-kind="result" data-record="${esc(r.id)}" data-index="${t.index}"`)).join(\'\'):\'<div class="empty">생성이 완료되면 여기에서 음악을 들을 수 있습니다.</div>\'}</section>`+selectionPanel()};\n const ops=[[\'repaint\',\'구간 AI 재생성\'],[\'extend_end\',\'뒤로 연장\'],[\'extend_start\',\'앞으로 연장\'],[\'bridge\',\'두 곡 AI 연결\'],[\'cover\',\'스타일 변경\'],[\'crossfade\',\'크로스페이드\'],[\'trim\',\'구간 추출\'],[\'loop\',\'루프 반복\'],[\'fade\',\'페이드\'],[\'normalize\',\'음량 정규화\']];\n const editor=()=>{if(isNew()&&ops.slice(0,5).some(x=>x[0]===edit.op))edit.op=\'trim\';let a=state.sources?.[0],b=state.sources?.[1],ai=ops.slice(0,5).some(x=>x[0]===edit.op),needB=[\'bridge\',\'crossfade\'].includes(edit.op),needRange=[\'repaint\',\'trim\',\'loop\',\'fade\',\'normalize\'].includes(edit.op);return hero(\'02 / EDIT\',\'Shape your sound.\',\'원본은 유지하고 필요한 구간만 새로운 음원으로 편집합니다.\')+`<section class="panel"><h2>작업 선택</h2>${select(\'op\',\'편집 방식\',edit.op,isNew()?ops.slice(5):ops)}<div class="grid">${[a,b].map((s,i)=>`<div class="stack"><span class="eyebrow">TRACK ${i?\'B\':\'A\'}</span>${s?`<strong>${esc(s.name)}</strong><span class="muted">${Number(s.duration).toFixed(2)}초</span><div class="actions">${btn(\'preview_source\',\'듣기\',false,`data-slot="${i}"`)}${btn(\'clear_source\',\'제거\',false,`data-slot="${i}"`)}</div>`:\'<div class="empty">라이브러리 / 결과 보관함에서 음원을 보내세요.</div>\'}<label class="field">파일 불러오기 (최대 20MB)<input type="file" data-upload="${i}" accept=".wav,.flac,.mp3,.ogg,.m4a,.aac"></label></div>`).join(\'\')}</div></section>${a?`<section class="panel"><div class="row between"><h2>Timeline / A</h2><span class="pill">${Number(a.duration).toFixed(2)}s</span></div><svg class="wave" viewBox="0 0 960 120" aria-label="파형 구간 선택"><rect class="sel" x="0" width="0" height="96" fill="currentColor" opacity=".16"/>${(a.peaks||[]).map((p,i,arr)=>{p=Math.min(1,Math.max(0,Number(p)||0));return `<rect x="${i*960/arr.length}" y="${48-43*p}" width="${960/arr.length*.7}" height="${Math.max(1,86*p)}" fill="currentColor" rx="1" opacity=".75"/>`}).join(\'\')}<line class="cursor" x1="0" x2="0" y1="0" y2="96" stroke="#f6c578" stroke-width="2"/>${Array.from({length:5},(_,i)=>`<text x="${i*240}" y="112" fill="currentColor" font-size="12" text-anchor="${i===0?\'start\':i===4?\'end\':\'middle\'}">${(a.duration*i/4).toFixed(1)}s</text>`).join(\'\')}</svg>${needRange?`<div class="grid">${field(\'start\',\'시작 (초)\',selection[0],\'number\',\'min="0" step=".01"\')}${field(\'end\',\'끝 (초)\',selection[1],\'number\',`max="${a.duration}" step=".01"`)}</div><div class="actions"><button type="button" data-range="all">전체</button><button type="button" data-range="first">앞 10초</button><button type="button" data-range="last">뒤 10초</button><button type="button" data-clip>구간 재생</button></div>`:\'<span class="muted">전체 음원을 사용하는 작업</span>\'}</section>`:\'\'}<section class="panel"><h2>편집 옵션</h2>${ai?area(\'prompt\',\'AI 음악 설명\',edit.prompt)+area(\'lyrics\',\'가사 (공란 = 연주곡)\',edit.lyrics):\'\'}<div class="grid">${[\'extend_end\',\'extend_start\',\'bridge\',\'crossfade\',\'loop\',\'fade\'].includes(edit.op)?field(\'seconds\',\'편집 길이 (초)\',edit.seconds,\'number\',\'min="0" max="90" step=".1"\'):\'\'}${edit.op===\'loop\'?field(\'loops\',\'반복 횟수\',edit.loops,\'number\',\'min="2" max="20"\'):\'\'}${edit.op===\'cover\'?field(\'strength\',\'원본 반영 강도\',edit.strength,\'number\',\'min="0" max="1" step=".05"\'):\'\'}${ai?field(\'steps\',\'추론 단계\',edit.steps,\'number\',\'min="1" max="100"\')+field(\'cfg\',\'DiT CFG\',edit.cfg,\'number\',\'min="1" max="15" step=".1"\')+select(\'count\',\'후보 수\',edit.count,[1,2,4])+field(\'seed\',\'시드\',edit.seed,\'number\',\'min="0"\'):\'\'}${check(\'save\',\'Drive 자동 저장\',edit.save)}</div>${btn(\'edit\',\'새 음원 만들기\',true,(!a||needB&&!b)?\'data-invalid="true"\':\'\')}<span class="muted">실행 결과는 결과 보관함에서 확인하세요. 20MB 초과 파일은 기존 UI에서 불러오세요.</span></section>`};\n const library=()=>{const matches=entries.filter(t=>(filter===\'all\'||filter===\'favorite\'&&t.favorite||t.path.toLowerCase().endsWith(\'.\'+filter))&&(t.path+\' \'+(t.tags||\'\')+\' \'+(t.note||\'\')).toLowerCase().includes(query.toLowerCase()));offset=Math.min(offset,Math.max(0,Math.floor((matches.length-1)/20)*20));return hero(\'03 / LIBRARY\',\'Your sound library.\',\'Drive에 저장한 음악을 찾아 듣고, 편집에 활용하세요.\')+`<section class="panel"><div class="row between"><h2>${entries.length} tracks</h2>${btn(\'scan\',icon(\'refresh\')+\' Drive 목록 읽기\')}</div><div class="grid">${field(\'query\',\'음원 · 태그 · 메모 검색\',query)}${select(\'filter\',\'필터\',filter,[[\'all\',\'전체\'],[\'favorite\',\'즐겨찾기\'],\'wav\',\'flac\',\'mp3\',\'ogg\',\'m4a\',\'aac\'])}</div><button type="button" data-search>검색 적용</button>${matches.length?matches.slice(offset,offset+20).map(t=>trackRow({name:(t.favorite?\'★ \':\'\')+t.path.split(\'/\').pop(),sub:t.tags||t.path.split(\'.\').pop().toUpperCase()},`data-kind="library" data-path="${esc(t.path)}"`)).join(\'\'):\'<div class="empty">목록을 읽거나 검색 조건을 변경하세요.</div>\'}<div class="pager"><button type="button" data-page-step="-1" ${offset===0?\'disabled\':\'\'}>이전</button><span class="muted">${matches.length?offset+1:0}–${Math.min(offset+20,matches.length)} / ${matches.length}</span><button type="button" data-page-step="1" ${offset+20>=matches.length?\'disabled\':\'\'}>다음</button></div></section>`+selectionPanel()};\n const selectionPanel=()=>{if(!selected)return \'\';return `<section class="panel"><h2>${esc(selected.label||\'선택 음원\')}</h2>${selected.kind===\'result\'?field(\'save_name\',\'Drive 저장 이름\',saveName)+btn(\'save\',\'이름 지정 저장\',true)+btn(\'download\',\'원본 다운로드\'):check(\'favorite\',\'즐겨찾기\',catalogDraft.favorite)+field(\'tags\',\'태그\',catalogDraft.tags)+area(\'note\',\'메모\',catalogDraft.note)+btn(\'catalog\',\'분류 저장\')}${btn(\'metadata\',\'생성 설정 정보 읽기\')}${meta?`<pre>${esc(JSON.stringify(meta,null,2))}</pre>`:\'\'}</section>`};\n const history=()=>hero(\'04 / HISTORY\',\'Made by you.\',\'작업 결과를 다시 듣거나 이름을 지정하여 저장하세요.\')+`<section class="panel"><div class="row between"><h2>세션 결과</h2>${btn(\'status\',\'상태 갱신\')}</div>${(state.records||[]).length?state.records.map(r=>`<div class="stack"><div class="row between"><span class="pill">${esc(r.kind)} · ${r.tracks.length}곡</span><span class="muted">${esc(r.time?.slice(0,19).replace(\'T\',\' \'))} UTC</span></div>${r.tracks.map(t=>trackRow({name:t.name,sub:(t.saved?\'Drive 저장\':\'임시 보관\')+\' · Seed \'+(t.seed??\'—\')},`data-kind="result" data-record="${esc(r.id)}" data-index="${t.index}"`)).join(\'\')}</div>`).join(\'\'):\'<div class="empty">아직 작업 결과가 없습니다.</div>\'}<span class="muted">서버 종료 전에 필요한 결과를 Drive에 저장하세요. 30MB 초과 원본은 기존 UI에서 다운로드하세요.</span></section>`+selectionPanel();\n const settings=()=>hero(\'05 / SETTINGS\',\'Make it yours.\',\'사용자 설정과 실행 상태를 관리하세요.\')+`<section class="panel"><h2>Appearance</h2><div class="grid">${select(\'theme\',\'테마\',prefs.theme,[\'시스템\',\'밝은 카드\',\'어두운 카드\'])}${select(\'accent\',\'강조색\',prefs.accent,[\'기본\',\'블루\',\'민트\',\'보라\'])}${select(\'density\',\'밀도\',prefs.density,[\'표준\',\'간결\'])}</div><h2>Generation defaults</h2><div class="grid">${select(\'duration\',\'길이\',prefs.duration,[\'30\',\'60\',\'120\',\'180\'])}${select(\'count\',\'곡 수\',prefs.count,[\'1\',\'2\',\'4\'])}${select(\'format\',\'형식\',prefs.format,[\'wav\',\'flac\',\'mp3\'])}${check(\'auto_save\',\'자동 저장\',prefs.auto_save)}</div>${btn(\'preferences\',\'Drive 설정 저장\',true)}</section><section class="panel"><h2>Engine</h2><div class="row between"><span>${esc(state.model_name)}</span><span class="pill">PID ${esc(state.pid??\'—\')}</span></div>${state.model===\'ace-music-v1-flash\'?`<p>요청 모드: ${esc(state.flash_requested||\'safe\')} · 실행 설정(엔진 실측 아님): ${esc(state.flash_effective||\'미적용\')}</p><p class="muted">실험 모드는 노트북 중단 위험이 있습니다. 선택하면 모델을 재시작합니다. DSpark는 호환 보조 모델, resident는 실측 VRAM 예산 환경변수가 필요합니다. 성능 기록은 MusicAI/logs/performance_*.json에 저장됩니다.</p>${[\'safe\',\'async\',\'vllm-staged\',\'vllm-async\',\'vllm-dspark\',\'vllm-resident\'].map(p=>`<button type="button" data-act="flash_profile" data-profile="${p}">${p}</button>`).join(\'\')}<p class="muted">${esc(state.flash_setup_error||\'\')}</p>`:\'<p class="muted">모델 변경은 기존 UI에서 실행하세요.</p>\'}</section>`;\n const drawWave=()=>{const a=state.sources?.[0],svg=main.querySelector(\'.wave\');if(!a||!svg)return;const s=svg.querySelector(\'.sel\');s.setAttribute(\'x\',960*selection[0]/a.duration);s.setAttribute(\'width\',960*(selection[1]-selection[0])/a.duration);for(const [k,v] of [[\'start\',selection[0]],[\'end\',selection[1]]]){const e=main.querySelector(`[data-key=${k}]`);if(e)e.value=Number(v.toFixed(2));}};\n let lastNav=null,lastMain=null;const renderMain=()=>{const navMarkup=tabs.map(([k,l])=>`<button type="button" data-nav="${k}" aria-label="${l}" ${k===page?\'aria-current="page"\':\'\'}>${icon(k)}<span>${l}</span></button>`).join(\'\')+`<div class="navfoot"><span class="eyebrow">WORKSPACE</span><div class="muted">${esc(state.model_name||\'ACE-Step\')}</div></div>`;if(navMarkup!==lastNav){nav.innerHTML=navMarkup;lastNav=navMarkup}const markup=({create:generation,edit:editor,library,history,settings})[page]();if(markup!==lastMain||main.dataset.page!==page){const same=main.dataset.page===page,scroll=main.scrollTop,focus=document.activeElement,key=same&&main.contains(focus)?focus.dataset.key:null,start=key?focus.selectionStart:null,end=key?focus.selectionEnd:null;main.dataset.page=page;main.innerHTML=markup;lastMain=markup;if(same){main.scrollTop=scroll;if(key){const target=[...main.querySelectorAll(\'[data-key]\')].find(e=>e.dataset.key===key);if(target){target.focus({preventScroll:true});if(start!==null&&end!==null&&typeof target.setSelectionRange===\'function\')try{target.setSelectionRange(start,end)}catch{}}}}}if(page===\'edit\')drawWave();theme();status();};\n const generationPayload=()=>{let {auto_bpm,...s}=draft;const seed=s.seed===\'\'||s.seed===null?null:Number(s.seed);if(isNew()){return {prompt:s.prompt,duration:Number(s.duration),count:Number(s.count),repeats:Number(s.repeats),format:\'wav\',save:s.save,instrumental:isStable()||s.instrumental,seed:isStable()?null:seed,lyrics:isStable()||s.instrumental?\'\':s.lyrics}}return {...s,bpm:auto_bpm?null:Number(s.bpm),seed,lyrics:s.instrumental?\'[Instrumental]\':s.lyrics}};\n const korean=s=>/[\\u1100-\\u11ff\\u3130-\\u318f\\uac00-\\ud7a3]/.test(s);\n const generateNow=()=>{const payload=generationPayload();if(autoTranslate&&korean(payload.prompt)){if(translationSource===payload.prompt&&translated.trim()){payload.prompt_original=payload.prompt;payload.prompt=translated.trim();request(\'generate\',payload)}else{queuedGenerate=payload.prompt;request(\'translate\',{text:payload.prompt})}}else request(\'generate\',payload)};\n const syncTranslation=()=>{const t=state.translation||{};if(t.status===\'done\'&&t.source===draft.prompt&&translationSource!==t.source){translationSource=t.source;translated=t.text;renderMain()}if(queuedGenerate&&t.source===queuedGenerate&&!state.translating&&!pending){const orig=queuedGenerate;queuedGenerate=null;if(t.status===\'done\'&&draft.prompt===orig&&autoTranslate){if(translationSource!==orig){translationSource=orig;translated=t.text}generateNow()}else if(t.status===\'error\')showNotice(t.error,true)}};\n const syncMetrics=()=>{for(const [sel,v] of [[\'[data-duration]\',draft.duration+\'s\'],[\'[data-bpm]\',isNew()?\'—\':draft.auto_bpm?\'Auto\':draft.bpm],[\'[data-total]\',draft.count*draft.repeats]]){const e=main.querySelector(sel);if(e)e.textContent=v}};\n root.addEventListener(\'input\',e=>{if(\'seek\'in e.target.dataset&&Number.isFinite(audio.duration)){audio.currentTime=audio.duration*Number(e.target.value)/1000;return}if(\'volume\'in e.target.dataset){audio.volume=Number(e.target.value);return}const k=e.target.dataset.key;if(!k)return;const v=e.target.type===\'checkbox\'?e.target.checked:e.target.value;if(k===\'auto_translate\'){autoTranslate=v;if(!v)queuedGenerate=null;return}if(k===\'translated_prompt\'){translated=v;return}if(k===\'prompt\'&&page===\'create\'&&v!==draft.prompt){translationSource=\'\';translated=\'\';queuedGenerate=null;const f=main.querySelector(\'[data-key=translated_prompt]\');if(f)f.closest(\'label\').remove()}if(k===\'query\'){query=v;return}if(k===\'filter\'){filter=v;return}if(k===\'preset_name\'){presetName=v;return}if(k===\'save_name\'){saveName=v;return}if([\'favorite\',\'tags\',\'note\'].includes(k)){catalogDraft[k]=v;return}if(page===\'settings\'){prefs[k]=v;theme();return}if(page===\'create\'){draft[k]=k===\'seed\'?v:typeof draft[k]===\'number\'?Number(v):v;syncMetrics();}if(page===\'edit\'&&![\'start\',\'end\'].includes(k))edit[k]=typeof edit[k]===\'number\'?Number(v):v;});\n root.addEventListener(\'change\',e=>{if(\'upload\'in e.target.dataset){const f=e.target.files?.[0],slot=Number(e.target.dataset.upload);if(!f)return;if(f.size>20_000_000){showNotice(\'업로드는 20MB 이하입니다.\',true);return}if((pending&&pendingAction!==\'status\')||deferred||state.busy||state.translating||uncertain){showNotice(\'작업 완료 후 업로드하세요.\',true);return}const reader=new FileReader();reader.onload=()=>(mediaKey=null,request(\'upload\',{name:f.name,audio:String(reader.result).split(\',\')[1],slot}));reader.onerror=()=>showNotice(\'파일 읽기 실패\',true);reader.readAsDataURL(f);return}const k=e.target.dataset.key;if(k===\'instrumental\'||k===\'op\'){if(k===\'op\'&&[\'crossfade\',\'loop\',\'fade\'].includes(edit.op))edit.seconds=.5;else if(k===\'op\')edit.seconds=10;renderMain();}if(k===\'start\'||k===\'end\'){let a=state.sources?.[0];let n=Number(e.target.value),candidate=k===\'start\'?[n,selection[1]]:[selection[0],n];if(a&&candidate[0]>=0&&candidate[1]<=a.duration&&candidate[0]<candidate[1])selection=candidate;drawWave();}});\n const item=b=>b.dataset.kind===\'library\'?{kind:\'library\',path:b.dataset.path}:{kind:\'result\',record:b.dataset.record,index:Number(b.dataset.index)};\n root.addEventListener(\'click\',e=>{const b=e.target.closest(\'button\');if(!b||b.disabled)return;const d=b.dataset;if(\'play\'in d){if(!audio.getAttribute(\'src\')){showNotice(\'최근 작업 결과 또는 보관함에서 듣기를 선택하세요.\');return}if(audio.paused){clipEnd=null;audio.play().catch(err=>showNotice(String(err),true))}else audio.pause();return}if(\'status\'in d){request(\'status\');return}if(d.nav){page=d.nav;selected=null;meta=null;renderMain();main.scrollTop=0;return}if(\'fullscreen\'in d){toggleFullscreen();return}if(\'themeToggle\'in d){prefs.theme=root.dataset.theme===\'dark\'?\'밝은 카드\':\'어두운 카드\';theme();return}if(d.tag){draft.prompt+=(draft.prompt.trim()?\', \':\'\')+d.tag;renderMain();return}if(\'search\'in d){offset=0;renderMain();return}if(d.pageStep){offset=Math.max(0,offset+20*Number(d.pageStep));renderMain();return}if(d.range){let a=state.sources?.[0];if(a){selection=d.range===\'all\'?[0,a.duration]:d.range===\'first\'?[0,Math.min(10,a.duration)]:[Math.max(0,a.duration-10),a.duration];drawWave()}return}if(\'clip\'in d){if(lastAudio&&lastAudio.slot===0){clipEnd=selection[1];audio.currentTime=selection[0];audio.play().catch(err=>showNotice(String(err),true))}else showNotice(\'A 음원을 다시 보내 공통 플레이어에 로드하세요.\',true);return}switch(d.act){case\'flash_profile\':if(confirm(\'Flash 모델을 재시작하시겠습니까? 실험 모드는 노트북 중단 위험이 있습니다.\'))request(\'flash_profile\',{profile:d.profile});break;case\'generate\':generateNow();break;case\'translate\':queuedGenerate=null;translationSource=\'\';translated=\'\';request(\'translate\',{text:draft.prompt});break;case\'edit\':request(\'edit\',{op:edit.op,selection,values:{...edit,seed:String(edit.seed),seconds:String(edit.seconds),loops:String(edit.loops),count:String(edit.count)}});break;case\'choose\':selected={...item(b),label:b.closest(\'.track\').querySelector(\'strong\').textContent};catalogDraft={favorite:false,tags:\'\',note:\'\',...entries.find(t=>t.path===selected.path)};saveName=\'\';meta=null;renderMain();break;case\'preview\':{const p=item(b),k=JSON.stringify(p),cached=mediaCache.get(k);if(cached){playMedia({...cached,play:true},k)}else{mediaKey=k;request(\'preview\',p)}break;}case\'source\':mediaKey=null;request(\'source\',{...item(b),slot:Number(d.slot)});break;case\'preview_source\':mediaKey=null;request(\'preview_source\',{slot:Number(d.slot)});break;case\'download\':request(\'download\',selected);break;case\'clear_source\':request(\'clear_source\',{slot:Number(d.slot)});break;case\'save\':request(\'save\',{...selected,name:saveName});break;case\'catalog\':request(\'catalog\',{path:selected.path,values:{favorite:!!catalogDraft.favorite,tags:catalogDraft.tags||\'\',note:catalogDraft.note||\'\'}});break;case\'metadata\':request(\'metadata\',selected);break;case\'preset_save\':request(\'preset_save\',{name:presetName,settings:generationPayload()});break;case\'preset_load\':request(\'preset_load\',{name:d.name});break;case\'preferences\':request(\'preferences\',prefs);break;default:if(d.act)request(d.act);}});\n let drag=null;const pos=e=>{const s=e.target.closest(\'.wave\'),r=s.getBoundingClientRect();return Math.max(0,Math.min(state.sources[0].duration,(e.clientX-r.left)/r.width*state.sources[0].duration))};\n main.addEventListener(\'pointerdown\',e=>{const s=e.target.closest(\'.wave\');if(!s||e.button!==0)return;drag=pos(e);s.setPointerCapture(e.pointerId);e.preventDefault()});main.addEventListener(\'pointermove\',e=>{if(drag===null||!e.target.closest(\'.wave\'))return;const t=pos(e);if(Math.abs(t-drag)>.01){selection=[Math.min(t,drag),Math.max(t,drag)];drawWave()}});main.addEventListener(\'pointerup\',()=>drag=null);main.addEventListener(\'pointercancel\',()=>drag=null);\n audio.addEventListener(\'error\',()=>{if(activePreview?.url){fallbackMedia()}else showNotice(\'음원 재생 오류 · 기존 UI에서 원본 재생을 시도하세요.\',true)});audio.addEventListener(\'loadedmetadata\',()=>{clearTimeout(directTimer);root.querySelector(\'.nowtime\').textContent=\'재생 준비 완료 · \'+Math.round(audio.duration)+\'초\'});audio.addEventListener(\'play\',()=>{root.querySelector(\'[data-play]\').textContent=\'Ⅱ\'});audio.addEventListener(\'pause\',()=>{root.querySelector(\'[data-play]\').innerHTML=icon(\'play\')});audio.addEventListener(\'timeupdate\',()=>{if(Number.isFinite(audio.duration)&&audio.duration>0)root.querySelector(\'[data-seek]\').value=Math.round(1000*audio.currentTime/audio.duration);const a=state.sources?.[0],line=main.querySelector(\'.cursor\');if(a&&line&&lastAudio?.slot===0){const x=960*audio.currentTime/a.duration;line.setAttribute(\'x1\',x);line.setAttribute(\'x2\',x)}if(clipEnd!==null&&audio.currentTime>=clipEnd){audio.pause();clipEnd=null}root.querySelector(\'.nowtime\').textContent=`${Math.floor(audio.currentTime/60)}:${String(Math.floor(audio.currentTime%60)).padStart(2,\'0\')} / ${Math.floor((audio.duration||0)/60)}:${String(Math.floor((audio.duration||0)%60)).padStart(2,\'0\')}`});\n const forgetMedia=key=>{const p=mediaCache.get(key);if(p?.blob)URL.revokeObjectURL(p.blob);mediaCache.delete(key)};\n const rememberMedia=(key,p)=>{if(!key)return;if(mediaCache.has(key)&&mediaCache.get(key).blob!==p.blob)forgetMedia(key);mediaCache.delete(key);mediaCache.set(key,p);while(mediaCache.size>5){const k=mediaCache.keys().next().value;if(k===key)break;forgetMedia(k)}};\n const fallbackMedia=()=>{clearTimeout(directTimer);if(!activePreview?.url||closed)return;if(pending){directTimer=setTimeout(fallbackMedia,400);return}const p=activePreview;activePreview={...p,url:null};transfer={...p,url:null,key:p.key};if(p.key)mediaCache.delete(p.key);request(\'preview_fallback\',{token:p.token})};\n const playMedia=(p,key=null)=>{try{clearTimeout(directTimer);audio.pause();clipEnd=null;let src;if(p.url){if(!/^\\.?\\/@file\\/[^?#]+$/.test(p.url))throw new Error(\'지원하지 않는 음원 URL\');src=new URL(p.url,document.baseURI).href;}else if(p.blob){src=p.blob;}else{const bytes=Uint8Array.from(atob(p.audio),c=>c.charCodeAt(0));src=URL.createObjectURL(new Blob([bytes],{type:p.mime||\'audio/wav\'}));p={...p,blob:src};delete p.audio;}if(audioURL&&audioURL!==src&&![...mediaCache.values()].some(v=>v.blob===audioURL))URL.revokeObjectURL(audioURL);audioURL=p.blob||null;activePreview={...p,key};rememberMedia(key,p);if(audio.getAttribute(\'src\')!==src)audio.src=src;else audio.currentTime=0;lastAudio={slot:p.slot};root.querySelector(\'.nowname\').textContent=p.name;root.querySelector(\'.nowtime\').textContent=\'재생 준비 중\';if(p.slot===0&&p.assigned){selection=[0,Math.min(30,p.duration)];lastSource=p.name}showNotice(\'음원 준비 완료 · 하단 재생 버튼\');if(p.url)directTimer=setTimeout(()=>{if(audio.readyState<1)fallbackMedia()},4500);if(p.play)audio.play().catch(err=>{if(p.url&&err.name!==\'NotAllowedError\'){fallbackMedia()}else showNotice(\'음원 준비 완료 · 하단 ▶ 버튼을 눌러 재생하세요.\')});}catch(err){showNotice(\'음원 재생 준비 실패: \'+String(err),true)}};\n const receive=()=>{const r=model.get(\'response\');if(!r||!r.seq||r.seq!==seq||!pending)return;clearTimeout(timeout);pending=0;const action=pendingAction;pendingAction=\'\';uncertain=false;const oldBusy=state.busy,oldTranslation=state.translation?.status,oldRecords=JSON.stringify(state.records||[]);state=r.state||state;const data=r.data||{};if(r.ok){if(data.entries){entries=data.entries;offset=0}if(data.preview){const p={...data.preview,slot:data.slot,assigned:data.assigned,play:action===\'preview\'||action===\'preview_source\'};playMedia(p,action===\'preview\'?mediaKey:null);mediaKey=null;}if(data.fallback&&transfer){const p={...transfer,...data.fallback};transfer=null;playMedia(p,p.key)}if(data.download){try{const bytes=Uint8Array.from(atob(data.download.audio),c=>c.charCodeAt(0)),url=URL.createObjectURL(new Blob([bytes],{type:\'application/octet-stream\'})),link=document.createElement(\'a\');link.href=url;link.download=data.download.name;root.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}catch(err){showNotice(String(err),true)}}if(data.settings){draft={...data.settings,auto_bpm:data.settings.bpm===null,bpm:data.settings.bpm??110,seed:data.settings.seed??\'\'}}if(data.metadata)meta=data.metadata;if(data.entry){entries=entries.map(t=>t.path===data.path?{...t,...data.entry}:t)}if(!data.preview&&!data.fallback&&action!==\'status\')showNotice(data.warning||data.message||(data.path?\'저장 완료: \'+data.path:\'연결됨\'));if(action===\'status\'&&!state.busy&&(oldBusy||oldRecords!==JSON.stringify(state.records||[])))showNotice(state.error?\'작업 실패 · 결과 확인\':\'작업 완료 · 최근 작업 결과에서 듣기\');}else {transfer=null;if(action===\'translate\')queuedGenerate=null;showNotice(r.error||\'요청 실패\',true)};if(action!==\'status\'||oldBusy!==state.busy||oldTranslation!==state.translation?.status||oldRecords!==JSON.stringify(state.records||[]))renderMain();else status();syncTranslation();if(oldBusy&&!state.busy&&page===\'create\'&&state.records?.length){const result=main.querySelector(\'[data-recent-results]\');if(result)main.scrollTop+=result.getBoundingClientRect().top-main.getBoundingClientRect().top;}if(state.error&&!state.busy&&oldBusy)showNotice(state.error,true);if(deferred){const next=deferred;deferred=null;if(!r.ok||pending||((state.busy||state.translating)&&next.action!==\'preview_fallback\')){queuedGenerate=null;if(next.action===\'preview_fallback\')transfer=null;showNotice(\'상태가 변경되었습니다. 작업을 다시 선택하세요.\',true);status()}else request(next.action,next.payload)}};\n const live=()=>{const x=model.get(\'live\');if(!x||!x.model||closed||pending)return;const oldBusy=state.busy,oldTranslation=state.translation?.status,oldRecords=JSON.stringify(state.records||[]);state=x;if(page===\'settings\'||oldBusy!==state.busy||oldTranslation!==state.translation?.status||oldRecords!==JSON.stringify(state.records||[]))renderMain();else status();syncTranslation();};\n register(()=>{closed=true;clearTimeout(timeout);clearTimeout(directTimer);});register(()=>model.off(\'change:response\',receive));model.on(\'change:response\',receive);register(()=>model.off(\'change:live\',live));model.on(\'change:live\',live);renderMain();const interval=setInterval(()=>{if(!pending&&!transfer&&(state.busy||state.translating||uncertain||queuedGenerate||Date.now()-lastPoll>5000))request(\'status\');if(activePreview?.url&&audio.error&&!pending)fallbackMedia()},1200);register(()=>clearInterval(interval));register(()=>{closed=true;clearTimeout(timeout);clearTimeout(directTimer);for(const key of [...mediaCache.keys()])forgetMedia(key);audio.pause();audio.removeAttribute(\'src\');audio.load();if(audioURL)URL.revokeObjectURL(audioURL);});request(\'status\');\n}\nfunction render({model,el}) {\n const report=(event,detail=\'\')=>console.info(\'[MusicAI UI]\',event,detail);\n report(\'mount\');\n const disposers=[];let disposed=false;\n const register=fn=>disposers.push(fn);\n const cleanup=()=>{if(disposed)return;disposed=true;while(disposers.length){try{disposers.pop()();}catch(e){report(\'cleanup-failed\',String(e));}}};\n try {\n   renderStudio({model,el,register});\n   const root=el.querySelector(\'.musicai-studio-v2\');\n   if(!root) throw new Error(\'Studio root missing\');\n   report(\'render-ready\');\n   return ()=>{report(\'unmount\');cleanup?.();};\n } catch(error) {\n   report(\'render-failed\',String(error));\n   try {cleanup?.();} catch(e) {report(\'cleanup-failed\',String(e));}\n   const message=document.createElement(\'p\');\n   message.setAttribute(\'role\',\'alert\');\n   message.textContent=\'MusicAI Studio 초기화 실패. 위의 새 MusicAI Studio UI 체크박스를 끄면 기존 UI로 복귀할 수 있습니다. \'+String(error);\n   el.replaceChildren(message);\n   return ()=>message.remove();\n }\n}\nexport default {render};\n'
                initial = _tl.Dict().tag(sync=True)
                request = _tl.Dict().tag(sync=True)
                response = _tl.Dict().tag(sync=True)
                live = _tl.Dict().tag(sync=True)
            _widget=_StudioWidget(initial=studio_bridge.state(),request={'seq':studio_bridge.last_seq},response={})
            def _receive_request(change):
                req=change['new']
                if isinstance(req,dict) and type(req.get('seq')) is int and req['seq']>studio_bridge.last_seq:
                    _widget.response=studio_bridge.handle(req)
            _widget.observe(_receive_request,names='request')
            studio_widget=mo.ui.anywidget(_widget)
        except Exception as _error:
            _failure=mo.plain_text('새 UI를 시작하지 못했습니다. 기존 화면을 사용하세요: '+str(_error))
    studio_active=studio_widget is not None
    mo.vstack([mo.plain_text('Studio가 표시되지 않거나 깜빡이면 위의 새 MusicAI Studio UI 체크박스를 끄세요.'), studio_widget]) if studio_active else _failure
    return studio_widget,studio_active

@app.cell
def _(active_model, studio_active):
    legacy_model = None if studio_active else active_model
    return (legacy_model,)

@app.cell
def _(studio_widget, studio_bridge, get_generation, set_generation):
    if studio_widget is not None:
        _req=studio_widget.value.get('request',{})
        if isinstance(_req,dict) and type(_req.get('seq')) is int and _req['seq']>0:
            if _req['seq']>studio_bridge.last_seq:
                studio_widget.widget.response=studio_bridge.handle(_req)
            _reply=studio_bridge.reply
            if _reply.get('seq')==_req['seq'] and _reply.get('ok') and _req.get('action') in ('generate','edit'):
                _target=('running' if studio_bridge.busy() else 'done',('studio',_req['seq']))
                if get_generation()!=_target: set_generation(_target)
            elif get_generation()[0]=='running' and not studio_bridge.busy():
                set_generation(('done',get_generation()[1]))
    return

@app.cell
def _(mo, registry, manager):
    chooser = mo.ui.dropdown(options={v['name']: k for k,v in registry.items() if v['available']}, value=registry[manager.model]['name'] if manager.model in registry and registry[manager.model]['available'] else registry['ace-music-v1-flash']['name'], label='사용 모델')
    select_button = mo.ui.button(value=0, on_click=lambda n: n+1, label='선택 모델 준비 및 시작', kind='success', full_width=True)
    change = mo.ui.button(value=0, on_click=lambda n: n+1, label='모델 선택 화면으로 돌아가기')
    remove = mo.ui.checkbox(value=False, label='다른 모델 로딩 성공 후 이전 음악 모델 가중치 삭제 (기본: 보존)')
    return chooser, select_button, change, remove

@app.cell
def _(mo, manager):
    get_stage, set_stage = mo.state(('ready', manager.model) if manager.ready_for(manager.model) else ('idle', None))
    return get_stage, set_stage

@app.cell
def _(chooser, select_button, change, remove, manager, set_stage, set_generation):
    _select = select_button.value
    _change = change.value
    if _change and manager.last_switch != _change:
        manager.last_switch = _change
        if manager.active_model is not None:
            try:
                manager.switch(remove.value)
                manager.active_model = None
                manager.selection_error = None
                set_generation(('idle', None))
                set_stage(('idle', None))
            except Exception as _error:
                manager.selection_error = str(_error)
                print(manager.selection_error, flush=True)
    elif _select and manager.last_selection != _select:
        manager.last_selection = _select
        if manager.active_model is None:
            try:
                if manager.ready_for(chooser.value):
                    manager.active_model = chooser.value
                    manager.reused_worker = True
                    set_stage(('ready', chooser.value))
                elif manager.begin_prepare(chooser.value, remove.value):
                    set_stage(('preparing', chooser.value))
            except Exception as _error:
                manager.selection_error = str(_error)
                set_stage(('error', None))
    return

@app.cell
def _(get_stage):
    _stage, _model = get_stage()
    active_model = _model if _stage == 'ready' else None
    return (active_model,)

@app.cell
def _(mo, registry, chooser, select_button, change, remove, get_stage, manager, studio_active):
    _stage, _model = get_stage()
    _rows = [{'모델':v['name'], '용도':v['description'], '현재 사용 가능': ('생성 · 편집 · 4B LM' if v['engine']=='ace' else '생성 · CPU 편집') if v['available'] else '통합 예정'} for v in registry.values()]
    _items = [mo.md('**MusicAI Studio · v1.7 Alpha.1**')]
    if _stage == 'preparing':
        _items.append(mo.md(f'## 모델 준비 중: {registry[_model]["name"]}\n요청을 받았습니다. 설치가 완료되면 음악 생성 화면으로 이동합니다.'))
    elif _stage == 'ready':
        _items = [mo.hstack([mo.vstack([mo.md('**MusicAI STUDIO** · v1.7 Alpha.1'),mo.md(f'{registry[_model]["name"]} · GPU 준비 완료')],gap=0)],justify='space-between',align='center').style({'padding':'10px 14px','border-left':'4px solid #6495c9','border-radius':'8px','background':'rgba(100,149,201,.08)'})]
        if manager.reused_worker and manager.ready_for(_model):
            _items.append(mo.md('기존 GPU 모델 재사용 · 다운로드/로딩 생략'))
        if getattr(manager,'cache_warning',''): _items.append(mo.plain_text(manager.cache_warning).callout(kind='warn'))
        if manager.selection_error:
            _items.append(mo.plain_text(manager.selection_error))
    else:
        _items.extend([mo.md('동일 모델은 GPU에서 재사용합니다. 다른 모델을 선택할 때만 기존 모델을 해제합니다.'), mo.ui.table(_rows, selection=None), chooser, remove, select_button, mo.md(f'선택한 모델: **{registry[chooser.value]["name"]}**'), mo.md('음악 생성 · 가사/보컬 · AI 편집 · CPU 편집')])
        if manager.selection_error:
            _items.extend([mo.md('**모델 준비 또는 정리 실패. 로그를 확인하세요.**'), mo.plain_text(manager.selection_error)])
    if _stage != 'ready' or '실패' in manager.log_status:
        _items.append(mo.md(manager.log_status))
    (mo.vstack(_items)) if not studio_active else None
    return

@app.cell
def _(mo, get_stage):
    setup_refresh = mo.ui.refresh(options=['1s','2s','5s'], default_interval='2s', label='설치 상태 자동 갱신') if get_stage()[0] == 'preparing' else None
    setup_refresh
    return (setup_refresh,)

@app.cell
def _(mo, fs, setup_refresh, manager, set_stage):
    _screen = None
    if setup_refresh is not None:
        _tick = setup_refresh.value
        _phase, _elapsed, _log = manager.setup_snapshot()
        _screen = mo.vstack([mo.md(f'**현재 단계:** {_phase}  \n**경과 시간:** {_elapsed//60:02d}:{_elapsed%60:02d}  \n실행 중 · 로그가 일시적으로 멈춰도 설치 중일 수 있습니다.'), mo.plain_text(_log or '로그 준비 중')])
        if manager.setup_result is not None and not manager.setup_thread.is_alive():
            _ok, _value = manager.setup_result
            if _ok and not manager.ready_for(_value):
                _ok = False
                _exit = manager.process_exit(_value)
                _value = (f'모델 준비 직후 종료: {_exit}' if _exit is not None else '모델 준비 직후 서비스 준비 상태 확인 실패 (프로세스 종료 미확인)')
            manager.setup_result = None
            if _ok:
                manager.active_model = _value
                manager.save_debug(fs, 'setup_success')
                set_stage(('ready', _value))
            else:
                manager.active_model = None
                manager.selection_error = _value
                manager.save_debug(fs, 'setup_error', _value)
                set_stage(('error', None))
    _screen
    return

@app.cell
def _(mo):
    get_preset, set_preset = mo.state(None)
    return get_preset,set_preset

@app.cell
def _(mo, legacy_model, registry, manager, get_preset):
    _preset=get_preset()
    _v=_preset['settings'] if _preset and _preset['model']==legacy_model else {}
    numeric_specs = {
        'duration': (10, 600, 1, int(manager.preferences['duration']), '길이(초)'),
        'bpm': (40, 200, 1, 110, 'BPM'),
        'steps': (1, registry[legacy_model]['max_steps'] if legacy_model else 20, 1,
                  registry[legacy_model]['steps'] if legacy_model else 8, '추론 단계'),
        'cfg': (1, 15, 0.1, 7, 'DiT CFG (음악 생성 반영 강도 · SFT)'),
        'lm_cfg': (1, 3, 0.1, 2, 'LM CFG (언어 모델 프롬프트 반영 강도)'),
        'temperature': (0, 2, 0.01, 0.85, 'LM Temperature (생성 다양성)'),
        'top_p': (0, 1, 0.01, 0.9, 'LM Top-P (1 = 제한 해제)'),
        'top_k': (0, 100, 1, 0, 'LM Top-K (0 = 제한 해제)'),
    }
    get_duration, set_duration = mo.state((_v.get('duration',numeric_specs['duration'][3]), ''), allow_self_loops=True)
    get_bpm, set_bpm = mo.state((_v.get('bpm') or 110, ''), allow_self_loops=True)
    get_steps, set_steps = mo.state((_v.get('inference_steps',numeric_specs['steps'][3]), ''), allow_self_loops=True)
    get_cfg, set_cfg = mo.state((_v.get('cfg',7), ''), allow_self_loops=True)
    get_lm_cfg, set_lm_cfg = mo.state((_v.get('lm_cfg_scale',2), ''), allow_self_loops=True)
    get_temperature, set_temperature = mo.state((_v.get('lm_temperature',0.85), ''), allow_self_loops=True)
    get_top_p, set_top_p = mo.state((_v.get('lm_top_p',0.9), ''), allow_self_loops=True)
    get_top_k, set_top_k = mo.state((_v.get('lm_top_k',0), ''), allow_self_loops=True)
    return numeric_specs, get_duration, set_duration, get_bpm, set_bpm, get_steps, set_steps, get_cfg, set_cfg, get_lm_cfg, set_lm_cfg, get_temperature, set_temperature, get_top_p, set_top_p, get_top_k, set_top_k

@app.cell
def _(mo):
    import math as _math
    from decimal import Decimal as _Decimal, ROUND_HALF_UP as _ROUND_HALF_UP

    def normalize_number(raw, spec, previous):
        lo, hi, step, default, label = spec
        try:
            n = float(str(raw).strip())
            if not _math.isfinite(n):
                raise ValueError('non-finite')
        except (TypeError, ValueError, OverflowError):
            return previous, f'숫자를 입력하세요. 기존 값 {previous:g}을 유지합니다.'
        bounded = max(lo, min(hi, n))
        # Decimal avoids binary float rounding errors at half steps.
        grid = _Decimal(str(step))
        q = (_Decimal(str(bounded)) / grid).quantize(_Decimal('1'), rounding=_ROUND_HALF_UP) * grid
        v = max(lo, min(hi, float(q)))
        v = int(v) if step == 1 else round(v, max(0, -grid.as_tuple().exponent))
        if n < lo:
            msg = f'허용 최솟값 {lo:g}으로 자동 조절했습니다.'
        elif n > hi:
            msg = f'허용 최댓값 {hi:g}으로 자동 조절했습니다.'
        elif n != v:
            msg = f'설정 단위 {step:g}에 맞춰 {v:g}으로 조절했습니다.'
        else:
            msg = ''
        return v, msg

    from html import escape as _escape
    def help_icon(description):
        text = _escape(description, quote=True)
        return mo.Html(f'<span tabindex="0" title="{text}" data-tooltip="{text}" aria-label="{text}" style="cursor:help;opacity:.75;font-size:.85em;white-space:nowrap">ⓘ</span>')

    def numeric_controls(spec, getter, setter):
        lo, hi, step, default, label = spec
        value, warning = getter()
        def from_text(raw):
            setter(normalize_number(raw, spec, getter()[0]))
        def from_slider(raw):
            setter((normalize_number(raw, spec, getter()[0])[0], ''))
        explanations = {
            'DiT CFG': '기본 7. SFT 음악 생성 모델의 조건 반영 강도. 높을수록 조건을 강조하지만 과도하면 음질 저하가 생길 수 있습니다.',
            'LM CFG': '기본 2. 언어 모델의 프롬프트 반영 강도. 1이면 CFG가 비활성화되며 높은 값이 항상 더 좋은 것은 아닙니다.',
            'LM Temperature': '기본 0.85. 낮으면 보수적인 선택, 높으면 다양성이 커지는 경향이 있습니다.',
            'LM Top-P': '기본 0.9. 누적 확률로 후보를 제한합니다. 1은 제한 해제입니다.',
            'LM Top-K': '기본 0. 후보 개수를 제한합니다. 0은 제한 해제입니다.',
        }
        short = label.split(' (')[0]
        title = mo.hstack([mo.md(f'**{short}**'), help_icon(explanations[short])], justify='start', align='center', gap=0.25) if short in explanations else mo.md(f'**{label}**')
        slider = mo.ui.slider(lo, hi, step=step, value=value, label='',
                              show_value=False, debounce=True, full_width=True, on_change=from_slider)
        entry = mo.ui.text(value=f'{value:g}', label='', debounce=True, on_change=from_text)
        items = [title, mo.hstack([slider, entry], widths=[2, 1], align='center', gap=0.25)]
        if warning:
            items.append(mo.md(warning).callout(kind='warn'))
        return slider, entry, mo.vstack(items)
    return normalize_number, numeric_controls, help_icon

@app.cell
def _(mo, legacy_model, manager, get_preset):
    _preset=get_preset()
    _v=_preset['settings'] if _preset and _preset['model']==legacy_model else {}
    if legacy_model is None:
        inputs, text_inputs = None, None
    else:
        text_inputs = mo.md('{prompt}\n{lyrics}').batch(
            prompt=mo.ui.text_area(value=_v.get('prompt','Playful instrumental background music for Korean variety shows, catchy melodies, lighthearted jazz and funk, no vocals.'), label='프롬프트', rows=4, full_width=True),
            lyrics=mo.ui.text_area(value='' if _v.get('instrumental',True) else _v.get('lyrics',''), label='가사 (보컬 모드)', rows=5, full_width=True))
        inputs = mo.md('{mode} {count} {repeats} {format}\n{seed} {auto_bpm} {save}').batch(
            mode=mo.ui.dropdown(options=['연주곡','가사·보컬'],value='연주곡' if _v.get('instrumental',True) else '가사·보컬',label='작업'),
            auto_bpm=mo.ui.checkbox(value=bool(_v and _v.get('bpm') is None),label='BPM 자동 설정'),
            repeats=mo.ui.dropdown(options=[str(i) for i in range(1,11)],value=str(_v.get('repeats',1)),label='반복 생성 횟수'),
            seed=mo.ui.text(value='' if _v.get('seed') is None else str(_v['seed']),label='고정 시드 (공란 = 무작위)',debounce=True),
            count=mo.ui.dropdown(options=['1','2','4'],value=str(_v.get('count',manager.preferences['count'])),label='한 번에 생성할 곡 수'),
            format=mo.ui.dropdown(options=['wav','flac','mp3'],value=_v.get('format',manager.preferences['format']),label='형식'),
            save=mo.ui.checkbox(value=_v.get('save',manager.preferences['auto_save']),label='Drive 자동 저장'))
    return inputs, text_inputs

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_duration, set_duration):
    if legacy_model is not None:
        duration_slider, duration_entry, _screen = numeric_controls(numeric_specs['duration'], get_duration, set_duration)
    else:
        duration_slider, duration_entry, _screen = None, None, None
    duration_panel = _screen
    return duration_slider, duration_entry, duration_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_bpm, set_bpm):
    if legacy_model is not None:
        bpm_slider, bpm_entry, _screen = numeric_controls(numeric_specs['bpm'], get_bpm, set_bpm)
    else:
        bpm_slider, bpm_entry, _screen = None, None, None
    bpm_panel = _screen
    return bpm_slider, bpm_entry, bpm_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_steps, set_steps):
    if legacy_model is not None:
        steps_slider, steps_entry, _screen = numeric_controls(numeric_specs['steps'], get_steps, set_steps)
    else:
        steps_slider, steps_entry, _screen = None, None, None
    steps_panel = _screen
    return steps_slider, steps_entry, steps_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_cfg, set_cfg):
    if legacy_model is not None and not legacy_model.endswith('turbo'):
        cfg_slider, cfg_entry, _screen = numeric_controls(numeric_specs['cfg'], get_cfg, set_cfg)
    else:
        cfg_slider, cfg_entry, _screen = None, None, None
    cfg_panel = _screen
    return cfg_slider, cfg_entry, cfg_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_lm_cfg, set_lm_cfg):
    if legacy_model is not None:
        lm_cfg_slider, lm_cfg_entry, _screen = numeric_controls(numeric_specs['lm_cfg'], get_lm_cfg, set_lm_cfg)
    else:
        lm_cfg_slider, lm_cfg_entry, _screen = None, None, None
    lm_cfg_panel = _screen
    return lm_cfg_slider, lm_cfg_entry, lm_cfg_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_temperature, set_temperature):
    if legacy_model is not None:
        temperature_slider, temperature_entry, _screen = numeric_controls(numeric_specs['temperature'], get_temperature, set_temperature)
    else:
        temperature_slider, temperature_entry, _screen = None, None, None
    temperature_panel = _screen
    return temperature_slider, temperature_entry, temperature_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_top_p, set_top_p):
    if legacy_model is not None:
        top_p_slider, top_p_entry, _screen = numeric_controls(numeric_specs['top_p'], get_top_p, set_top_p)
    else:
        top_p_slider, top_p_entry, _screen = None, None, None
    top_p_panel = _screen
    return top_p_slider, top_p_entry, top_p_panel

@app.cell
def _(legacy_model, numeric_specs, numeric_controls, get_top_k, set_top_k):
    if legacy_model is not None:
        top_k_slider, top_k_entry, _screen = numeric_controls(numeric_specs['top_k'], get_top_k, set_top_k)
    else:
        top_k_slider, top_k_entry, _screen = None, None, None
    top_k_panel = _screen
    return top_k_slider, top_k_entry, top_k_panel

@app.cell
def _(mo, legacy_model, help_icon, get_preset):
    _preset=get_preset()
    _v=_preset['settings'] if _preset and _preset['model']==legacy_model else {}
    if legacy_model is None:
        advanced_inputs = None
    else:
        _tips = {
            'negative': 'LM CFG가 1보다 클 때 제외하도록 유도할 요소. 보컬이나 소음을 반드시 제거하는 것은 아닙니다.',
            'thinking': '음악 의미 코드를 추론합니다. 꺼도 메타데이터 보완에 LM이 사용될 수 있습니다.',
            'caption': '프롬프트의 음악 설명을 자동 보완합니다.',
            'metas': 'BPM 등 음악 속성을 추론합니다. BPM 자동 설정에는 필요합니다.',
            'language': '보컬 언어 관련 정보를 추론합니다.',
            'constrained': '언어 모델 출력 형식을 제한합니다.'}
        _template = '<div>' + '<br>'.join('{' + k + '} ' + help_icon(v).text for k,v in _tips.items()) + '</div>'
        advanced_inputs = mo.Html(_template).batch(
            negative=mo.ui.text_area(value=_v.get('lm_negative_prompt','NO USER INPUT'), label='LM 제외 프롬프트', rows=2, full_width=True),
            thinking=mo.ui.checkbox(value=_v.get('thinking',True), label='Thinking · 음악 의미 코드 추론'),
            caption=mo.ui.checkbox(value=_v.get('use_cot_caption',True), label='프롬프트 자동 개선'),
            metas=mo.ui.checkbox(value=_v.get('use_cot_metas',True), label='음악 메타데이터 추론'),
            language=mo.ui.checkbox(value=_v.get('use_cot_language',True), label='보컬 언어 감지'),
            constrained=mo.ui.checkbox(value=_v.get('use_constrained_decoding',True), label='구조화된 출력 제약'))
    advanced_panel = advanced_inputs
    return advanced_inputs, advanced_panel

@app.cell
def _(mo, legacy_model, numeric_specs, set_duration, set_bpm, set_steps, set_cfg, set_lm_cfg, set_temperature, set_top_p, set_top_k):
    def _reset(n):
        set_duration((numeric_specs['duration'][3], ''))
        set_bpm((numeric_specs['bpm'][3], ''))
        set_steps((numeric_specs['steps'][3], ''))
        set_cfg((numeric_specs['cfg'][3], ''))
        set_lm_cfg((numeric_specs['lm_cfg'][3], ''))
        set_temperature((numeric_specs['temperature'][3], ''))
        set_top_p((numeric_specs['top_p'][3], ''))
        set_top_k((numeric_specs['top_k'][3], ''))
        return n+1
    if legacy_model is None:
        generate, reset_numeric, fast_preset, bgm_preset, _screen = None, None, None, None, None
    else:
        reset_numeric = mo.ui.button(value=0, on_click=_reset, label='숫자 설정 기본값 복원')
        generate = mo.ui.button(value=0,on_click=lambda n:n+1,label='음악 생성',kind='success',full_width=True)
        def _preset_fast(n):
            _reset(n)
            set_duration((60, ''))
            set_steps((8 if legacy_model.endswith('turbo') else 30, ''))
            return n+1
        def _preset_bgm(n):
            _reset(n)
            set_duration((120, ''))
            set_bpm((110, ''))
            return n+1
        fast_preset = mo.ui.button(value=0,on_click=_preset_fast,label='빠른 테스트')
        bgm_preset = mo.ui.button(value=0,on_click=_preset_bgm,label='예능 BGM')
        _screen = mo.vstack([mo.hstack([reset_numeric, fast_preset, bgm_preset]), generate])
    action_panel = _screen
    return generate, reset_numeric, fast_preset, bgm_preset, action_panel

@app.cell
def _():
    def collect_settings(active_model, inputs, text_inputs, get_duration, get_bpm, get_steps, get_cfg, get_lm_cfg, get_temperature, get_top_p, get_top_k, advanced_inputs):
        _s = dict(inputs.value, **text_inputs.value)
        _s['count'] = int(_s['count'])
        _s['repeats'] = int(_s['repeats'])
        _s['instrumental'] = _s.pop('mode') == '연주곡'
        _s['lyrics'] = '[Instrumental]' if _s['instrumental'] else _s['lyrics'].strip()
        if not _s['lyrics']:
            raise ValueError('보컬 모드에서는 가사를 입력하세요.')
        _seed = _s['seed'].strip()
        _s['seed'] = int(_seed) if _seed else None
        if _s['seed'] is not None and not 0 <= _s['seed'] <= 2147483647 - _s['count']*_s['repeats'] + 1:
            raise ValueError('시드는 0 이상의 정수이며 전체 배치 범위가 2147483647 이하여야 합니다.')
        _s['duration'] = int(get_duration()[0])
        _s['bpm'] = None if _s.pop('auto_bpm') else int(get_bpm()[0])
        _s['inference_steps'] = int(get_steps()[0])
        _s['cfg'] = float(get_cfg()[0])
        _s['guidance_scale'] = 1.0 if active_model.endswith('turbo') else _s['cfg']
        _advanced = dict(advanced_inputs.value)
        _s.update(lm_cfg_scale=float(get_lm_cfg()[0]), lm_temperature=float(get_temperature()[0]),
                  lm_top_p=float(get_top_p()[0]), lm_top_k=int(get_top_k()[0]),
                  lm_negative_prompt=_advanced['negative'].strip() or 'NO USER INPUT',
                  thinking=bool(_advanced['thinking']), use_cot_caption=bool(_advanced['caption']),
                  use_cot_metas=bool(_advanced['metas']), use_cot_language=bool(_advanced['language']),
                  use_constrained_decoding=bool(_advanced['constrained']))
        if not _s['prompt'].strip():
            raise ValueError('음악 설명을 입력하세요.')
        if _s['bpm'] is None and not _s['use_cot_metas']:
            raise ValueError('BPM 자동 설정에는 메타데이터 추론을 켜야 합니다.')
        return _s
    return (collect_settings,)

@app.cell
def _(mo, legacy_model, manager, fs):
    preset_refresh=mo.ui.button(value=0,on_click=lambda n:n+1,label='프리셋 목록 읽기') if legacy_model else None
    preset_name=mo.ui.text(value='',label='새 프리셋 이름',debounce=True) if legacy_model else None
    preset_save=mo.ui.button(value=0,on_click=lambda n:n+1,label='현재 생성 설정 저장') if legacy_model else None
    return preset_refresh,preset_name,preset_save

@app.cell
def _(fs, manager, preset_refresh, preset_save, preset_name, legacy_model, collect_settings, inputs, text_inputs, get_duration, get_bpm, get_steps, get_cfg, get_lm_cfg, get_temperature, get_top_p, get_top_k, advanced_inputs):
    preset_entries,preset_status={},''
    if preset_refresh is not None:
        _key=(id(preset_refresh),preset_refresh.value,preset_save.value)
        _prior=getattr(manager,'preset_event',None)
        manager.preset_event=_key
        if _prior is None or _prior[0]!=_key[0]: _prior=(_key[0],0,0)
        try:
            if _key[2]!=_prior[2] and _key[2]:
                _s=collect_settings(legacy_model,inputs,text_inputs,get_duration,get_bpm,get_steps,get_cfg,get_lm_cfg,get_temperature,get_top_p,get_top_k,advanced_inputs)
                manager.preset_entries=manager.save_preset(fs,preset_name.value,legacy_model,_s)
                manager.preset_status='프리셋 저장 완료'
            elif _key[1]!=_prior[1] and _key[1]:
                manager.preset_entries=manager.load_presets(fs)
                manager.preset_status='프리셋 목록 갱신 완료'
        except Exception as exc: manager.preset_status='프리셋 오류: '+str(exc)
        preset_entries=getattr(manager,'preset_entries',{})
        preset_status=getattr(manager,'preset_status','')
    return preset_entries,preset_status

@app.cell
def _(mo, manager, legacy_model, preset_entries, set_preset):
    preset_pick,preset_apply=None,None
    _options={k:k for k,v in preset_entries.items() if v['model']==legacy_model}
    if _options:
        preset_pick=mo.ui.dropdown(options=_options,value=next(iter(_options)),label='저장된 프리셋')
        def _apply(n):
            if any(t is not None and t.is_alive() for t in (manager.setup_thread,manager.gen_thread)):
                raise RuntimeError('작업 완료 후 적용하세요.')
            set_preset(manager.validate_preset(preset_entries[preset_pick.value]))
            return n+1
        preset_apply=mo.ui.button(value=0,on_click=_apply,label='선택 프리셋 적용')
    return preset_pick,preset_apply

@app.cell
def _(mo, manager):
    def studio_card(title, items, description=""):
        _head = [mo.md(f"**{title}**")]
        if description:
            _head.append(mo.md(description))
        compact=manager.preferences['density']=='간결'
        theme=manager.preferences.get('theme','시스템')
        color={'기본':'128,128,128','블루':'100,149,201','민트':'70,168,139','보라':'150,110,200'}[manager.preferences['accent']]
        return mo.vstack(_head + [x for x in items if x is not None], gap=.35 if compact else .55).style({'padding':'9px' if compact else '14px','border':f'1px solid rgba({color},.32)','border-radius':'12px','background':f'rgba({color},.065)' if theme=='시스템' else ('#f5f7fa' if theme=='밝은 카드' else '#202733'),'color':'inherit' if theme=='시스템' else ('#17212c' if theme=='밝은 카드' else '#edf2f8'),'color-scheme':'normal' if theme=='시스템' else ('light' if theme=='밝은 카드' else 'dark'),'min-width':'0'})
    return (studio_card,)

@app.cell
def _(mo, legacy_model):
    workspace = mo.ui.radio(['음악 생성','음악 편집','라이브러리','설정'], value='음악 생성', label='작업 공간') if legacy_model else None
    return (workspace,)

@app.cell
def _(mo, active_model):
    get_page, set_page = mo.state('기본 설정', allow_self_loops=True)
    return get_page, set_page

@app.cell
def _(mo, studio_card, get_page, set_page, inputs, text_inputs, duration_panel, bpm_panel, steps_panel, cfg_panel, lm_cfg_panel, temperature_panel, top_p_panel, top_k_panel, advanced_panel, action_panel, legacy_model, advanced_inputs, collect_settings, get_duration, get_bpm, get_steps, get_cfg, get_lm_cfg, get_temperature, get_top_p, get_top_k, preset_refresh, preset_name, preset_save, preset_status, preset_pick, preset_apply):
    _screen = None
    if legacy_model is not None:
        _names = ['기본 설정','고급 설정','생성 확인']
        _page = get_page()
        _index = _names.index(_page)
        _total = int(inputs.value['count'])*int(inputs.value['repeats'])
        _basic = mo.vstack([
            mo.hstack([studio_card('음악 설명과 가사',[text_inputs],'만들고 싶은 분위기, 장르, 악기와 보컬을 입력하세요.'), studio_card('길이 · 템포 · 추론',[duration_panel,bpm_panel,steps_panel])],widths=[7,3],align='start',gap=.75),
            studio_card('출력 설정',[inputs,mo.md(f'**총 {_total}곡** · 한 번에 {inputs.value["count"]}곡 × {inputs.value["repeats"]}회')]),mo.accordion({'생성 프리셋':mo.vstack([preset_refresh,mo.hstack([preset_pick,preset_apply]) if preset_pick is not None else mo.md('같은 모델의 저장된 프리셋을 읽으세요.'),mo.hstack([preset_name,preset_save]),mo.plain_text(preset_status)])})],gap=.7)
        _advanced = mo.hstack([studio_card('추론 설정',[p for p in [cfg_panel,lm_cfg_panel,temperature_panel,top_p_panel,top_k_panel] if p is not None]),studio_card('언어 모델 설정',[advanced_panel])],widths=[1,1],align='start',gap=.75)
        try:
            _settings = collect_settings(legacy_model, inputs, text_inputs, get_duration, get_bpm, get_steps, get_cfg, get_lm_cfg, get_temperature, get_top_p, get_top_k, advanced_inputs)
            _summary = mo.md(f'**{"연주곡" if _settings["instrumental"] else "가사·보컬"} · {_settings["duration"]}초 · BPM {_settings["bpm"] if _settings["bpm"] is not None else "자동"}**  \n**{_settings["count"]}곡 × {_settings["repeats"]}회 = {_total}곡** · {_settings["format"]} · Drive {"ON" if _settings["save"] else "OFF"}  \n시드: {_settings["seed"] if _settings["seed"] is not None else "무작위"} · 추론 {_settings["inference_steps"]}단계')
            _confirm = studio_card('생성 요청 확인',[_summary, mo.plain_text(_settings['prompt']), action_panel],'설정이 맞는지 확인하고 음악 생성을 시작하세요.')
        except Exception as _error:
            _confirm = mo.md(f'설정을 확인하세요: {_error}').callout(kind='warn')
        def _tab_changed(value):
            if value in _names and value != get_page():
                set_page(value)
        studio_tabs = mo.ui.tabs(dict(zip(_names, [_basic, _advanced, _confirm])), value=_page, lazy=False, on_change=_tab_changed)
        def _move(delta):
            def change(n):
                index = _names.index(get_page())
                target = _names[max(0, min(len(_names)-1, index+delta))]
                if target != get_page():
                    set_page(target)
                return n+1
            return change
        prev_page = mo.ui.button(value=0, on_click=_move(-1), label='〈 이전', disabled=_index==0)
        next_page = mo.ui.button(value=0, on_click=_move(1), label='다음 〉', disabled=_index==2)
        _screen = mo.vstack([mo.md('## 음악 생성'),mo.md('기본 설정 → 고급 설정 → 생성 확인'),studio_tabs, mo.hstack([prev_page,mo.md(f'**{_index+1} / 3**'),next_page], justify='space-between',align='center')], gap=0.5)
    else:
        studio_tabs, prev_page, next_page = None, None, None
    generation_panel = _screen
    return studio_tabs, prev_page, next_page, generation_panel

@app.cell
def _(mo, legacy_model):
    get_sources, set_sources = mo.state((None,None,''))
    if legacy_model:
        source_a_upload = mo.ui.file(filetypes=['.wav','.flac','.mp3','.ogg','.m4a','.aac'], label='음원 A 업로드')
        source_b_upload = mo.ui.file(filetypes=['.wav','.flac','.mp3','.ogg','.m4a','.aac'], label='음원 B 업로드')
        source_a_ref = mo.md('{path} {recent}').batch(path=mo.ui.text(label='Drive 음원 A 경로',placeholder='MusicAI/outputs/파일.wav'), recent=mo.ui.text(label='최근 결과 번호 A',value='1'))
        source_b_ref = mo.md('{path} {recent}').batch(path=mo.ui.text(label='Drive 음원 B 경로',placeholder='MusicAI/outputs/파일.wav'), recent=mo.ui.text(label='최근 결과 번호 B',value=''))
        load_a = mo.ui.button(value=0,on_click=lambda n:n+1,label='A 불러오기',kind='success')
        load_b = mo.ui.button(value=0,on_click=lambda n:n+1,label='B 불러오기')
        clear_b = mo.ui.button(value=0,on_click=lambda n:n+1,label='B 제거')
        clear_a = mo.ui.button(value=0,on_click=lambda n:n+1,label='A 제거')
    else:
        source_a_upload,source_b_upload,source_a_ref,source_b_ref,load_a,load_b,clear_b,clear_a = (None,)*8
    return get_sources,set_sources,source_a_upload,source_b_upload,source_a_ref,source_b_ref,load_a,load_b,clear_b,clear_a

@app.cell
def _(fs, manager, legacy_model, load_a, load_b, clear_b, clear_a, source_a_upload, source_b_upload, source_a_ref, source_b_ref, get_sources, set_sources):
    if legacy_model and load_a is not None:
        _tokens = (id(load_a),load_a.value,load_b.value,clear_b.value,clear_a.value)
        _previous = manager.last_edit_load
        manager.last_edit_load = _tokens
        if _previous is None or _previous[0]!=_tokens[0]: _previous=(_tokens[0],0,0,0,0)
        if _previous!=_tokens:
            _a,_b,_msg=get_sources()
            try:
                if _tokens[1]!=_previous[1] and _tokens[1]:
                    _a=manager.load_edit_source(fs,source_a_upload.value,source_a_ref.value['path'],source_a_ref.value['recent'] or '0')
                if _tokens[2]!=_previous[2] and _tokens[2]:
                    _b=manager.load_edit_source(fs,source_b_upload.value,source_b_ref.value['path'],source_b_ref.value['recent'] or '0')
                if _tokens[3]!=_previous[3] and _tokens[3]: _b=None
                if _tokens[4]!=_previous[4] and _tokens[4]: _a=None
                set_sources((_a,_b,''))
            except Exception as _error:
                set_sources((_a,_b,str(_error)))
    return

@app.cell
def _():
    def timeline_selection(duration, start, end):
        import math
        start,end=float(start),float(end)
        if not all(map(math.isfinite,(duration,start,end))) or not 0<=start<end<=duration:
            raise ValueError('0 ≤ 시작 < 끝 ≤ 전체 길이여야 합니다.')
        # Keep exact track endpoint; otherwise snap to 0.01 s.
        start=round(start,2) if start!=duration else duration
        end=round(end,2) if end!=duration else duration
        end=min(duration,end)
        if start>=end: raise ValueError('선택 구간은 0.01초 단위에서 유효해야 합니다.')
        return (start,end)
    def timeline_move(duration, selection, delta):
        length=selection[1]-selection[0]
        start=max(0,min(duration-length,selection[0]+delta))
        return timeline_selection(duration,start,min(duration,start+length))
    return timeline_selection,timeline_move

@app.cell
def _(mo):
    get_timeline,set_timeline=mo.state((None,None,''),allow_self_loops=True)
    return get_timeline,set_timeline

@app.cell
def _(mo, legacy_model, get_sources, manager, get_timeline, set_timeline, timeline_selection, timeline_move):
    _a,_b,_msg=get_sources()
    edit_range,timeline_controls,timeline_start,timeline_end,timeline_apply,timeline_all,timeline_first,timeline_last,timeline_back,timeline_forward=(None,)*10
    if legacy_model and _a:
        _max=float(_a['duration']); _path=_a['path']
        _key,_saved,_warn=get_timeline()
        if _key!=_path or _saved is None:
            _initial=(0,min(_max,30));_warn=''
        else: _initial=_saved
        _steps=sorted(set([i/10 for i in range(int(_max*10)+1)]+[_max,*_initial]))
        def _apply(value):
            try:
                selected=timeline_selection(_max,*value)
                if get_timeline()!=(_path,selected,''): set_timeline((_path,selected,''))
            except Exception as exc: set_timeline((_path,_initial,str(exc)))
        edit_range=mo.ui.range_slider(steps=_steps,value=list(_initial),label='선택 구간 (초)',show_value=True,full_width=True,debounce=True,on_change=_apply)
        timeline_start=mo.ui.text(value=f'{_initial[0]:.6f}'.rstrip('0').rstrip('.'),label='시작 (초)',debounce=True)
        timeline_end=mo.ui.text(value=f'{_initial[1]:.6f}'.rstrip('0').rstrip('.'),label='끝 (초)',debounce=True)
        def _exact(n):
            _apply((timeline_start.value,timeline_end.value));return n+1
        def _preset(kind):
            def _click(n):
                current=edit_range.value
                if kind=='전체': value=(0,_max)
                elif kind=='앞 10초': value=(0,min(10,_max))
                elif kind=='뒤 10초': value=(max(0,_max-10),_max)
                else: value=timeline_move(_max,current,-5 if kind=='−5초' else 5)
                _apply(value);return n+1
            return _click
        timeline_apply=mo.ui.button(value=0,on_click=_exact,label='구간 적용')
        timeline_all,timeline_first,timeline_last,timeline_back,timeline_forward=[mo.ui.button(value=0,on_click=_preset(k),label=k) for k in ('전체','앞 10초','뒤 10초','−5초','+5초')]
        _items=[mo.hstack([timeline_start,timeline_end,timeline_apply],align='end'),mo.hstack([timeline_all,timeline_first,timeline_last,timeline_back,timeline_forward],gap=.3)]
        if _warn: _items.append(mo.plain_text(_warn).callout(kind='warn'))
        timeline_controls=mo.vstack(_items,gap=.3)
    return edit_range,timeline_controls,timeline_start,timeline_end,timeline_apply,timeline_all,timeline_first,timeline_last,timeline_back,timeline_forward

@app.cell
def _(mo, legacy_model):
    edit_ops = {'구간 재생성 (AI)':'repaint','뒤에 연장 (AI)':'extend_end','앞에 연장 (AI)':'extend_start','두 곡 AI 연결':'bridge','커버·스타일 변경 (AI)':'cover','두 곡 부드럽게 연결 (CPU)':'crossfade','선택 구간 추출 (CPU)':'trim','선택 구간 반복 (CPU)':'loop','선택 구간 페이드 (CPU)':'fade','선택 구간 음량 정규화 (CPU)':'normalize'}
    edit_choice = mo.ui.dropdown(options=edit_ops,value='구간 재생성 (AI)',label='하고 싶은 작업',full_width=True) if legacy_model else None
    return edit_ops, edit_choice

@app.cell
def _(mo, legacy_model, registry, edit_choice, manager):
    edit_inputs,edit_run = None,None
    if legacy_model:
        _op=edit_choice.value
        _ai=_op in ('repaint','extend_end','extend_start','bridge','cover')
        _fields={}
        if _ai:
            _fields.update(prompt=mo.ui.text_area(value='Continue the musical style naturally, preserve rhythm, timbre and mood, smooth transitions.',label='어떻게 바꿀까요? (AI 음악 설명)',rows=3,full_width=True),lyrics=mo.ui.text_area(value='',label='가사 (공란 = 연주곡)',rows=2,full_width=True))
        if _op in ('extend_end','extend_start','bridge','crossfade','loop','fade'):
            _label={'crossfade':'겹쳐 연결할 시간 (초)','loop':'반복 사이 겹치는 시간 (초)','fade':'양쪽 페이드 길이 (초)'}.get(_op,'새로 생성할 길이 (초)')
            _fields['seconds']=mo.ui.text(value='0.5' if not _ai else '10',label=_label,debounce=True)
        if _op=='loop': _fields['loops']=mo.ui.dropdown(options=[str(i) for i in range(2,21)],value='3',label='반복 횟수')
        if _op=='cover': _fields['strength']=mo.ui.slider(0,1,step=.05,value=.8,show_value=True,label='원본 반영 강도')
        if _ai:
            _fields['steps']=mo.ui.slider(1,registry[legacy_model]['max_steps'],value=registry[legacy_model]['steps'],show_value=True,label='AI 추론 단계')
            if not legacy_model.endswith('turbo'): _fields['cfg']=mo.ui.slider(1,15,step=.1,value=7,show_value=True,label='음악 조건 반영 강도 (DiT CFG)')
            _fields['count']=mo.ui.dropdown(options=['1','2','4'],value='1',label='AI 후보 수')
            _fields['seed']=mo.ui.text(value='',label='고정 시드 (공란 = 무작위)',debounce=True)
        _fields['save']=mo.ui.checkbox(value=manager.preferences['auto_save'],label='Drive 자동 저장 (WAV)')
        edit_inputs=mo.md('\n\n'.join('{'+k+'}' for k in _fields)).batch(**_fields)
        edit_run=mo.ui.button(value=0,on_click=lambda n:n+1,label='편집 실행 · 새 음원 만들기',kind='success',full_width=True)
    return edit_inputs,edit_run

@app.cell
def _():
    def edit_values(op, values):
        # Hidden options get harmless defaults; keep the original engine's request schema.
        return dict({'prompt':'','lyrics':'','seconds':'0','loops':'3','strength':.8,'steps':8,'cfg':7,'count':'1','seed':'','save':True},**values,op=op)
    def edit_output_seconds(settings, sources):
        a,b,_=sources; op=settings['edit_op']; d=a['duration']; n=settings['edit_seconds']; span=settings['edit_end']-settings['edit_start']
        if op in ('extend_end','extend_start'): return d+n
        if op=='bridge': return d+n+b['duration']
        if op=='crossfade': return d+b['duration']-n
        if op=='loop': return span*settings['loop_repeats']-n*(settings['loop_repeats']-1)
        if op in ('trim','fade','normalize'): return span
        return d
    return edit_values, edit_output_seconds

@app.cell
def _(mo, legacy_model):
    segment_play = mo.ui.button(value=0,on_click=lambda n:n+1,label='선택 구간 미리듣기 준비') if legacy_model else None
    return (segment_play,)

@app.cell
def _(manager, segment_play, edit_range, get_sources):
    segment_audio,segment_error=None,''
    _a,_b,_msg=get_sources()
    if segment_play is not None and edit_range is not None and _a:
        _key=(_a['path'],tuple(edit_range.value))
        _token=(id(segment_play),segment_play.value)
        if segment_play.value and getattr(manager,'last_segment_play',None)!=_token:
            manager.last_segment_play=_token
            manager.segment_cache=(_key,None,'')
            try:
                if manager.gen_thread is not None and manager.gen_thread.is_alive(): raise RuntimeError('작업 완료 후 구간을 미리듣기 하세요.')
                import uuid as _uuid
                _clip=manager.audio_op('segment_preview',src=_a['path'],start=_key[1][0],end=_key[1][1],out=str(manager.root/'previews'/_uuid.uuid4().hex))
                manager.segment_cache=(_key,_clip,'')
            except Exception as _error:
                manager.segment_cache=(_key,None,str(_error))
        _cached=getattr(manager,'segment_cache',None)
        if _cached and _cached[0]==_key:
            segment_audio,segment_error=_cached[1:]
    return segment_audio,segment_error

@app.cell
def _(mo):
    from html import escape as _escape
    def waveform_panel(source, selected=None, focus=False):
        duration=source['duration']; peaks=source['peaks']; width=960
        offset=0.; total=duration
        if focus and selected and selected[1]>selected[0]:
            import math
            bucket=duration/len(peaks)
            margin=max(bucket,(selected[1]-selected[0])*.15)
            lo=max(0,int(math.floor((selected[0]-margin)/bucket)))
            hi=min(len(peaks),max(lo+1,int(math.ceil((selected[1]+margin)/bucket))))
            peaks=peaks[lo:hi];offset=lo*bucket;total=(hi-lo)*bucket
        bars=''.join(f'<rect x="{i*width/len(peaks):.2f}" y="{45-40*min(1,p):.2f}" width="{max(1, width/len(peaks)*.7):.2f}" height="{max(1,80*min(1,p)):.2f}" rx="1" fill="currentColor" opacity=".65"/>' for i,p in enumerate(peaks))
        highlight='' if selected is None else f'<rect x="{(selected[0]-offset)/total*width:.2f}" y="0" width="{(selected[1]-selected[0])/total*width:.2f}" height="90" fill="#5995ed" opacity=".27"/><path d="M{(selected[0]-offset)/total*width:.2f} 0V90 M{(selected[1]-offset)/total*width:.2f} 0V90" stroke="#5995ed" stroke-width="2"/>'
        ticks=''.join(f'<text x="{i*width/4}" y="109" text-anchor="{"start" if i==0 else "end" if i==4 else "middle"}" font-size="11" fill="currentColor">{offset+total*i/4:.1f}s</text>' for i in range(5))
        return mo.Html(f'<div style="padding:10px;border:1px solid rgba(128,128,128,.28);border-radius:10px"><div style="display:flex;justify-content:space-between;gap:10px;font-size:12px;margin-bottom:6px"><b>{_escape(source["name"])}</b><span>{duration:.2f}s · 48kHz stereo</span></div><svg viewBox="0 0 960 116" style="width:100%;color:#6495c9;background:rgba(100,149,201,.06);border-radius:6px" role="img" aria-label="음원 파형">{highlight}{bars}<line x1="0" y1="45" x2="960" y2="45" stroke="currentColor" opacity=".3"/>{ticks}</svg></div>')
    return (waveform_panel,)

@app.cell
def _(mo, legacy_model):
    waveform_enable=mo.ui.checkbox(value=False,label='실험 기능 · 파형 직접 선택 및 재생 커서') if legacy_model else None
    return (waveform_enable,)

@app.cell
def _(mo, waveform_enable, get_sources, manager, timeline_selection, set_timeline):
    direct_waveform,direct_waveform_status=None,''
    _a,_b,_msg=get_sources()
    if waveform_enable is not None and waveform_enable.value and _a:
        try:
            import anywidget as _aw
            import traitlets as _tl
            import base64 as _b64
            from pathlib import Path as _Path
            _p=_Path(_a['preview'])
            if _p.stat().st_size>30_000_000: raise ValueError('미리듣기 파일이 30MB를 초과합니다.')
            class _WaveWidget(_aw.AnyWidget):
                _esm = "function render({model,el}) {\n  const root=document.createElement('div'); root.className='musicai-wave'; root.style.cssText='border:1px solid #8793a455;border-radius:12px;padding:12px;display:grid;gap:8px;min-width:0';\n  const duration=Number(model.get('duration')); const peaks=model.get('peaks');\n  if (!(duration>0)||!Array.isArray(peaks)||!peaks.length) {root.textContent='Invalid audio';el.append(root);return;}\n  const title=document.createElement('div'); title.textContent=model.get('name'); title.style.cssText='font-weight:600;overflow-wrap:anywhere';\n  const label=document.createElement('div'); label.setAttribute('aria-live','polite'); label.style.fontVariantNumeric='tabular-nums';\n  const ns='http://www.w3.org/2000/svg'; const svg=document.createElementNS(ns,'svg'); svg.setAttribute('viewBox','0 0 960 120'); svg.setAttribute('aria-label','음원 파형, 드래그하여 구간 선택'); svg.style.cssText='width:100%;display:block;touch-action:none;cursor:crosshair;background:#8090aa18;border-radius:6px';\n  const add=(tag,attrs)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,String(v)));svg.append(n);return n;};\n  const highlight=add('rect',{x:0,y:0,width:0,height:98,fill:'#5f99f5',opacity:.24});\n  for(let i=0;i<peaks.length;i++){const p=Math.max(0,Math.min(1,Number(peaks[i])||0));add('rect',{x:i*960/peaks.length,y:49-44*p,width:Math.max(.4,960/peaks.length*.68),height:Math.max(1,88*p),fill:'#7b9cc4',rx:.7});}\n  for(let i=0;i<=4;i++){const t=add('text',{x:i*240,y:114,'text-anchor':i===0?'start':i===4?'end':'middle','font-size':12,fill:'currentColor'});t.textContent=(duration*i/4).toFixed(1)+'s';}\n  const cursor=add('line',{x1:0,x2:0,y1:0,y2:98,stroke:'#e7a344','stroke-width':2});\n  const audio=document.createElement('audio'); audio.controls=true; audio.preload='metadata'; audio.style.width='100%'; audio.src='data:audio/wav;base64,'+model.get('audio_b64');\n  const controls=document.createElement('div'); controls.style.cssText='display:flex;flex-wrap:wrap;gap:8px;align-items:center';\n  const makeBtn=(s,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=s;b.style.cssText='border:1px solid #8793a477;border-radius:6px;padding:6px 10px;color:inherit;background:transparent;cursor:pointer';b.addEventListener('click',fn);controls.append(b);return b;};\n  let start=0,end=Math.min(30,duration),anchor=null,pointer=null,clipEnd=null;\n  const clamp=t=>Math.min(duration,Math.max(0,t));\n  const fmt=t=>Number(t).toFixed(2)+'초';\n  const draw=()=>{highlight.setAttribute('x',960*start/duration);highlight.setAttribute('width',960*(end-start)/duration);label.textContent=fmt(start)+' – '+fmt(end)+' · '+fmt(end-start);};\n  const seek=t=>{try{audio.currentTime=clamp(t);}catch{}};\n  const setSelection=(a,b)=>{start=clamp(Math.min(a,b));end=clamp(Math.max(a,b));draw();};\n  const timeAt=e=>{const r=svg.getBoundingClientRect();return clamp((e.clientX-r.left)/Math.max(1,r.width)*duration);};\n  const down=e=>{if(e.button!==0)return;e.preventDefault();anchor=timeAt(e);pointer=e.pointerId;svg.setPointerCapture?.(pointer);};\n  const move=e=>{if(pointer!==e.pointerId||anchor===null)return;setSelection(anchor,timeAt(e));};\n  const up=e=>{if(pointer!==e.pointerId||anchor===null)return;const t=timeAt(e);if(Math.abs(t-anchor)<Math.min(.03,duration/20)){seek(t);setSelection(start,end>start?end:Math.min(duration,start+.1));}else setSelection(anchor,t);anchor=null;pointer=null;};\n  svg.addEventListener('pointerdown',down);svg.addEventListener('pointermove',move);svg.addEventListener('pointerup',up);svg.addEventListener('pointercancel',()=>{anchor=null;pointer=null;});\n  const startInput=document.createElement('input'),endInput=document.createElement('input');\n  for(const [input,caption] of [[startInput,'시작'],[endInput,'끝']]){input.type='number';input.min='0';input.max=String(duration);input.step='.01';input.setAttribute('aria-label',caption);input.style.cssText='width:84px;background:transparent;color:inherit;border:1px solid #8793a477;border-radius:4px;padding:4px';controls.append(input);}\n  const syncInputs=()=>{startInput.value=String(start);endInput.value=String(end);};\n  const updateInputs=()=>{const a=Number(startInput.value),b=Number(endInput.value);if(startInput.value!==''&&endInput.value!==''&&Number.isFinite(a)&&Number.isFinite(b)&&a>=0&&b<=duration&&a<b)setSelection(a,b);syncInputs();};\n  startInput.addEventListener('change',updateInputs);endInput.addEventListener('change',updateInputs);svg.addEventListener('pointerup',syncInputs);svg.addEventListener('pointercancel',syncInputs);\n  makeBtn('전체 선택',()=>{setSelection(0,duration);syncInputs();});\n  makeBtn('구간 재생',()=>{if(end<=start)return;clipEnd=end;seek(start);audio.play().catch(()=>{});});\n  makeBtn('정지',()=>{clipEnd=null;audio.pause();});\n  makeBtn('편집 구간으로 적용',()=>{if(end<=start)return;model.set('selection',[start,end]);model.set('commit',(Number(model.get('commit'))||0)+1);model.save_changes();});\n  const updateCursor=()=>{const x=960*clamp(audio.currentTime||0)/duration;cursor.setAttribute('x1',x);cursor.setAttribute('x2',x);if(clipEnd!==null&&audio.currentTime>=clipEnd){audio.pause();clipEnd=null;}};\n  let raf=0;const tick=()=>{updateCursor();if(!audio.paused)raf=requestAnimationFrame(tick);};\n  audio.addEventListener('play',()=>{cancelAnimationFrame(raf);tick();});audio.addEventListener('pause',()=>{cancelAnimationFrame(raf);updateCursor();});audio.addEventListener('seeked',updateCursor);audio.addEventListener('timeupdate',updateCursor);\n  setSelection(start,end);syncInputs();root.append(title,svg,label,audio,controls);el.append(root);\n  return ()=>{cancelAnimationFrame(raf);audio.pause();audio.removeAttribute('src');audio.load();root.remove();};\n}\nexport default { render };\n"
                name=_tl.Unicode().tag(sync=True)
                duration=_tl.Float().tag(sync=True)
                peaks=_tl.List(_tl.Float()).tag(sync=True)
                audio_b64=_tl.Unicode().tag(sync=True)
                selection=_tl.List(_tl.Float(),default_value=[0.,0.]).tag(sync=True)
                commit=_tl.Int(0).tag(sync=True)
            direct_waveform=mo.ui.anywidget(_WaveWidget(name=_a['name'],duration=float(_a['duration']),peaks=[float(p) for p in _a['peaks']],audio_b64=_b64.b64encode(_p.read_bytes()).decode('ascii')))
            direct_waveform_status='드래그한 뒤 편집 구간으로 적용을 누르세요. 아래 기본 슬라이더와 독립적인 미리듣기입니다.'
        except Exception as exc:
            direct_waveform_status='직접 파형 위젯을 사용할 수 없습니다. 기본 타임라인을 사용하세요. '+str(exc)
    return direct_waveform,direct_waveform_status

@app.cell
def _(direct_waveform, manager, get_sources, set_timeline, timeline_selection):
    if direct_waveform is not None:
        _a,_b,_msg=get_sources()
        _v=direct_waveform.value
        _token=(id(direct_waveform),_v.get('commit',0))
        if _a and _token[1] and getattr(manager,'last_wave_commit',None)!=_token:
            manager.last_wave_commit=_token
            try: set_timeline((_a['path'],timeline_selection(_a['duration'],*_v['selection']),''))
            except Exception as exc: set_timeline((_a['path'],(0,min(30,_a['duration'])),str(exc)))
    return

@app.cell
def _(mo, legacy_model, get_sources, source_a_upload, source_b_upload, source_a_ref, source_b_ref, load_a, load_b, clear_b, clear_a, edit_range, edit_inputs, edit_run, waveform_panel, edit_choice, edit_values, edit_output_seconds, collect_edit, studio_card, segment_play, segment_audio, segment_error, timeline_controls, waveform_enable, direct_waveform, direct_waveform_status):
    editor_panel=None
    if legacy_model:
        _a,_b,_msg=get_sources(); _op=edit_choice.value
        _need_b=_op in ('bridge','crossfade')
        _need_range=_op in ('repaint','trim','loop','fade','normalize')
        _tips={'repaint':'선택 구간만 AI로 다시 만들고 나머지는 유지합니다.','extend_end':'A의 끝에 새 음악을 추가합니다.','extend_start':'A의 앞에 새 음악을 추가합니다.','bridge':'A와 B 사이에 AI로 연결 구간을 만듭니다.','cover':'A 전체를 다른 스타일로 다시 생성합니다.','crossfade':'두 음원이 겹치는 부분을 부드럽게 연결합니다.','trim':'선택 구간만 새로운 음원으로 추출합니다.','loop':'선택 구간을 여러 번 반복합니다.','fade':'선택 구간만 추출하여 양쪽 음량을 서서히 조절합니다.','normalize':'선택 구간만 추출하여 최대 음량을 -1 dBFS로 맞춥니다.'}
        _items=[mo.md('## 음악 편집'),studio_card('1 · 편집 작업 선택',[edit_choice,mo.md(_tips[_op])],'AI 편집은 모델을 사용하고 CPU 편집은 기존 음원을 가공합니다.')]
        _source_a=[mo.plain_text(_a['name']) if _a else mo.md('아직 불러온 음원이 없습니다.'),mo.md('라이브러리 또는 작업 결과에서 A로 보내거나 아래에서 파일을 불러오세요.'),mo.accordion({'직접 파일 불러오기 / 경로·최근 번호':mo.vstack([source_a_upload,source_a_ref,load_a])})]
        if _a: _source_a.append(clear_a)
        _items.append(studio_card('2 · 원본 A',_source_a,'직접 불러오기는 업로드 → Drive 경로 → 최근 결과 번호 순으로 적용합니다.'))
        if _need_b:
            _source_b=[mo.plain_text(_b['name']) if _b else mo.md('이 작업에는 두 번째 음원 B가 필요합니다.'),mo.accordion({'직접 파일 불러오기 / 경로·최근 번호':mo.vstack([source_b_upload,source_b_ref,load_b])})]
            if _b: _source_b.extend([clear_b,waveform_panel(_b),mo.audio(src=_b['preview'])])
            _items.append(studio_card('연결용 B',_source_b,'라이브러리나 결과에서 B로 보낼 수도 있습니다.'))
        if _msg: _items.append(mo.plain_text(_msg).callout(kind='warn'))
        if _a and edit_range is not None:
            _selection=edit_range.value
            _timeline=[waveform_panel(_a,_selection if _need_range else None),mo.md('전체 음원 재생 · 탐색 가능'),mo.audio(src=_a['preview'])]
            if _need_range:
                _timeline.extend([waveform_enable,mo.plain_text(direct_waveform_status) if direct_waveform_status else None,direct_waveform])
                _timeline.extend([edit_range,timeline_controls,mo.md(f'선택: **{_selection[0]:.2f} – {_selection[1]:.2f}초** · 길이 {_selection[1]-_selection[0]:.2f}초'),mo.accordion({'선택 구간 확대 (기존 파형 샘플)':waveform_panel(_a,_selection,focus=True)}),segment_play])
                if segment_error: _timeline.append(mo.plain_text(segment_error).callout(kind='warn'))
                if segment_audio: _timeline.extend([mo.md('선택 구간 재생'),mo.audio(src=segment_audio['preview'])])
            else: _timeline.append(mo.md('이 작업은 전체 음원을 사용합니다.'))
            _items.append(studio_card('3 · 타임라인',_timeline,'파형은 구간 슬라이더에 따라 강조됩니다. 재생용 음원은 24kHz 모노이며 실제 편집 원본은 별도입니다.'))
            _options=[edit_inputs]
            try:
                _s=collect_edit(legacy_model,(_a,_b,_msg),_selection,edit_values(_op,edit_inputs.value))
                _length=edit_output_seconds(_s,(_a,_b,_msg))
                if not 0<_length<=600: raise ValueError('예상 결과 길이는 0초 초과, 600초 이하여야 합니다.')
                if not _s['cpu_edit'] and _length<10: raise ValueError('AI 편집 결과는 10초 이상이어야 합니다.')
                _options.extend([mo.md(f'예상 결과 길이: **{_length:.2f}초** · {_s["count"]}개 후보 · 원본 유지'),edit_run])
            except Exception as _error: _options.append(mo.plain_text(str(_error)).callout(kind='warn'))
            _items.append(studio_card('4 · 옵션 및 실행',_options,'실행하면 새 음원이 생성됩니다. 원본은 덮어쓰지 않습니다.'))
        editor_panel=mo.vstack(_items,gap=.7)
    return (editor_panel,)

@app.cell
def _(mo, legacy_model):
    library_scan = mo.ui.button(value=0,on_click=lambda n:n+1,label='Drive 음원 목록 새로고침') if legacy_model else None
    library_search = mo.ui.text(value='',label='파일명 · 태그 · 메모 검색',debounce=True,full_width=True) if legacy_model else None
    library_filters=mo.md('{format} {sort} {favorite}').batch(format=mo.ui.dropdown(['전체','wav','flac','mp3','ogg','m4a','aac'],value='전체',label='형식'),sort=mo.ui.dropdown(['이름 오름차순','이름 내림차순','즐겨찾기 우선'],value='이름 오름차순',label='정렬'),favorite=mo.ui.checkbox(value=False,label='즐겨찾기만')) if legacy_model else None
    return library_scan, library_search, library_filters

@app.cell
def _(fs, manager, library_scan, get_generation, result_save_status):
    library_entries, library_error,library_catalog = [], '', {}
    if library_scan is not None and (library_scan.value or result_save_status.startswith('저장 완료:') or getattr(manager,'library_scanned',False)):
        _scan_key=(id(library_scan),library_scan.value,get_generation(),result_save_status)
        if getattr(manager,'library_scan_key',None)==_scan_key and hasattr(manager,'last_library_listing'):
            library_entries,library_catalog=manager.last_library_listing
            library_error=getattr(manager,'last_library_error','')
        elif get_generation()[0]=='running' or (manager.gen_thread is not None and manager.gen_thread.is_alive()):
            library_entries,library_catalog=getattr(manager,'last_library_listing',([],{}))
            library_error='작업 완료 후 목록을 갱신하세요.'
        else:
            try:
                if hasattr(fs,'invalidate_cache'): fs.invalidate_cache('MusicAI/outputs')
                if fs.exists('MusicAI/outputs'):
                    library_entries=sorted({str(p) for p in fs.ls('MusicAI/outputs',detail=False) if manager.valid_library_path(str(p))})
                try: library_catalog=manager.load_catalog(fs)
                except Exception as exc: library_error='분류 정보 읽기 실패: '+str(exc)
                manager.catalog_drafts={}
                manager.last_library_listing=(library_entries,library_catalog)
                manager.library_scanned=True
                manager.library_scan_key=_scan_key
                manager.last_library_error=library_error
            except Exception as exc:
                library_entries,library_catalog=getattr(manager,'last_library_listing',([],{}))
                library_error=str(exc)
    return library_entries, library_error, library_catalog

@app.cell
def _():
    def filter_library(entries,catalog,query,values):
        from pathlib import PurePosixPath
        query=query.strip().casefold()
        def label(p): return catalog.get(p,{})
        result=[p for p in entries if query in ' '.join((PurePosixPath(p).name,label(p).get('tags',''),label(p).get('note',''))).casefold() and (values['format']=='전체' or PurePosixPath(p).suffix.lower()=='.'+values['format']) and (not values['favorite'] or label(p).get('favorite',False))]
        result.sort(key=lambda p:(p.casefold(),p),reverse=values['sort']=='이름 내림차순')
        if values['sort']=='즐겨찾기 우선': result.sort(key=lambda p:not label(p).get('favorite',False))
        return result
    return (filter_library,)

@app.cell
def _(mo, library_entries, library_search, library_filters, library_catalog, filter_library):
    library_matches=filter_library(library_entries,library_catalog,library_search.value,library_filters.value) if library_search is not None else []
    _pages={f'{i//50+1} · {i+1}–{min(i+50,len(library_matches))}곡':str(i) for i in range(0,len(library_matches),50)}
    library_page=mo.ui.dropdown(options=_pages,value=next(iter(_pages)),label='목록 페이지') if _pages else None
    return library_matches,library_page

@app.cell
def _(mo, library_matches, library_page, library_catalog):
    _offset=int(library_page.value) if library_page is not None else 0
    _options = {f'{i+_offset+1:03d} · '+('★ ' if library_catalog.get(p,{}).get('favorite') else '')+p.rsplit('/',1)[-1]:p for i,p in enumerate(library_matches[_offset:_offset+50])}
    library_pick = mo.ui.dropdown(options=_options,value=next(iter(_options)),label='Drive 음원',full_width=True) if _options else None
    library_preview = mo.ui.button(value=0,on_click=lambda n:n+1,label='미리듣기 준비') if _options else None
    library_load = mo.ui.button(value=0,on_click=lambda n:n+1,label='편집 A로 보내기',kind='success') if _options else None
    library_load_b = mo.ui.button(value=0,on_click=lambda n:n+1,label='편집 B로 보내기') if _options else None
    return library_pick, library_preview, library_load, library_load_b

@app.cell
def _(fs, manager, library_scan, library_pick, library_preview, library_load, library_load_b, get_sources, set_sources):
    library_load_status,library_audio='',None
    if library_pick is not None:
        _key=(id(library_scan),library_scan.value,library_pick.value)
        _token=(id(library_preview),library_preview.value,library_load.value,library_load_b.value)
        _previous=getattr(manager,'last_library_action',None)
        manager.last_library_action=_token
        if _previous is None or _previous[0]!=_token[0]: _previous=(_token[0],0,0,0)
        if _previous!=_token:
            try:
                if manager.gen_thread is not None and manager.gen_thread.is_alive(): raise RuntimeError('생성 및 저장 완료 후 불러오세요.')
                _cached=getattr(manager,'library_cache',None)
                if _cached and _cached[0]==_key:
                    _source=_cached[1]
                else:
                    _source=manager.load_edit_source(fs, [], library_pick.value, '0')
                    manager.library_cache=(_key,_source)
                _a,_b,_msg=get_sources()
                if _token[2]!=_previous[2]:
                    set_sources((_source,_b,'')); _message='원본 A 지정 완료 · 음악 편집 메뉴로 이동하세요.'
                elif _token[3]!=_previous[3]:
                    set_sources((_a,_source,'')); _message='원본 B 지정 완료 · 음악 편집 메뉴로 이동하세요.'
                else: _message='미리듣기 준비 완료 · 원본 A/B는 변경하지 않았습니다.'
                manager.library_message=(_key,_message)
            except Exception as _error:
                manager.library_message=(_key,'불러오기 실패: '+str(_error))
        _cached=getattr(manager,'library_cache',None)
        if _cached and _cached[0]==_key: library_audio=_cached[1]
        _message=getattr(manager,'library_message',None)
        if _message and _message[0]==_key: library_load_status=_message[1]
    return library_load_status,library_audio

@app.cell
def _(mo, library_pick, library_catalog, manager):
    library_labels,library_label_save,library_info_button=None,None,None
    if library_pick is not None:
        _entry=getattr(manager,'catalog_drafts',{}).get(library_pick.value,library_catalog.get(library_pick.value,{}))
        library_labels=mo.md('{favorite}\n{tags}\n{note}').batch(favorite=mo.ui.checkbox(value=_entry.get('favorite',False),label='즐겨찾기'),tags=mo.ui.text(value=_entry.get('tags',''),label='태그 (쉼표로 구분)',full_width=True),note=mo.ui.text_area(value=_entry.get('note',''),label='메모',rows=2,full_width=True))
        library_label_save=mo.ui.button(value=0,on_click=lambda n:n+1,label='분류 정보 저장')
        library_info_button=mo.ui.button(value=0,on_click=lambda n:n+1,label='생성 설정 정보 읽기')
    return library_labels,library_label_save,library_info_button

@app.cell
def _(fs, manager, library_pick, library_labels, library_label_save, library_info_button):
    library_label_status,library_metadata='',None
    if library_pick is not None:
        _path=library_pick.value
        _token=(id(library_label_save),library_label_save.value,library_info_button.value)
        _prior=getattr(manager,'last_catalog_action',None)
        if _prior is None or _prior[0]!=_token[0]: _prior=(_token[0],0,0)
        manager.last_catalog_action=_token
        if _token[1]!=_prior[1] and _token[1]:
            try:
                _entry=manager.save_catalog_entry(fs,_path,library_labels.value)
                if not hasattr(manager,'catalog_drafts'): manager.catalog_drafts={}
                manager.catalog_drafts[_path]=_entry
                _status='분류 정보 저장 완료 · 목록 새로고침 시 검색/정렬 반영'
            except Exception as exc: _status='분류 저장 실패: '+str(exc)
            manager.catalog_status=(_path,_status)
        if _token[2]!=_prior[2] and _token[2]:
            try:
                _data=manager.read_json_file(fs,_path+'.json',limit=512_000)
                _info=__import__('json').dumps(_data,ensure_ascii=False,indent=2) if _data is not None else '저장된 생성 설정 정보가 없습니다.'
            except Exception as exc: _info='설정 정보 읽기 실패: '+str(exc)
            manager.catalog_metadata=(_path,_info)
        _status=getattr(manager,'catalog_status',None)
        if _status and _status[0]==_path: library_label_status=_status[1]
        _meta=getattr(manager,'catalog_metadata',None)
        if _meta and _meta[0]==_path: library_metadata=_meta[1]
    return library_label_status,library_metadata

@app.cell
def _(mo, manager, legacy_model, get_generation, library_scan, library_search, library_entries, library_error, library_matches, library_pick, library_preview, library_load, library_load_b, library_load_status, library_audio, waveform_panel, studio_card, library_filters, library_page, library_labels, library_label_save, library_info_button, library_label_status, library_metadata):
    library_panel=None
    if legacy_model:
        _records=manager.available_results() if get_generation()[0]!='running' else []
        _recent=[mo.md(f'보관된 작업 **{len(_records)}개** · 결과 {sum(len(r["tracks"]) for r in _records)}곡')] if _records else []
        _items=[library_scan,library_search,library_filters,mo.md(f'전체 {len(library_entries)}개 · 검색 결과 {len(library_matches)}개 · 페이지당 50개'),library_page]
        if library_error: _items.append(mo.plain_text(library_error).callout(kind='warn'))
        if library_pick is not None: _items.extend([library_pick,mo.hstack([library_preview,library_load,library_load_b],gap=.4)])
        if library_load_status: _items.append(mo.plain_text(library_load_status))
        if library_audio: _items.extend([waveform_panel(library_audio),mo.md('전체 음원 미리듣기 · 24kHz 모노'),mo.audio(src=library_audio['preview'])])
        if library_pick is not None:
            _items.append(mo.accordion({'즐겨찾기 · 태그 · 메모':mo.vstack([library_labels,library_label_save,mo.plain_text(library_label_status)]),'생성 설정 정보':mo.vstack([library_info_button,mo.plain_text(library_metadata or '버튼으로 읽어오세요.')])}))
        library_panel=mo.vstack([mo.md('## 음악 라이브러리'),studio_card('Drive 보관함',_items,'원하는 곡을 선택하고 미리듣기 준비를 누르세요. 기존 음원 변경·삭제 없음.'),studio_card('최근 작업 결과',_recent or [mo.md('완료된 작업 결과가 아직 없습니다.')],'화면 하단 결과 보관함에서 이전 작업도 선택하여 재생·저장·편집할 수 있습니다.')],gap=.7)
    return (library_panel,)

@app.cell
def _(mo, legacy_model, manager):
    preference_inputs, preference_save=None,None
    if legacy_model:
        _p=manager.preferences
        preference_inputs=mo.md('{theme} {accent} {density}\n{duration} {count} {format}\n{auto_save}').batch(theme=mo.ui.dropdown(['시스템','밝은 카드','어두운 카드'],value=_p.get('theme','시스템'),label='스튜디오 카드 테마'),accent=mo.ui.dropdown(['기본','블루','민트','보라'],value=_p['accent'],label='카드 강조색'),density=mo.ui.dropdown(['표준','간결'],value=_p['density'],label='화면 밀도'),duration=mo.ui.dropdown(['30','60','120','180'],value=_p['duration'],label='기본 생성 길이 (초)'),count=mo.ui.dropdown(['1','2','4'],value=_p['count'],label='기본 곡 수'),format=mo.ui.dropdown(['wav','flac','mp3'],value=_p['format'],label='기본 형식'),auto_save=mo.ui.checkbox(value=_p['auto_save'],label='기본 Drive 자동 저장'))
        preference_save=mo.ui.button(value=0,on_click=lambda n:n+1,label='사용자 설정 Drive 저장',kind='success')
    return preference_inputs,preference_save

@app.cell
def _(fs, manager, preference_inputs, preference_save):
    preference_status=manager.preferences_warning
    if preference_save is not None:
        _token=(id(preference_save),preference_save.value)
        if preference_save.value and getattr(manager,'last_preference_save',None)!=_token:
            manager.last_preference_save=_token
            try:
                manager.save_preferences(fs,preference_inputs.value)
                manager.preference_status='설정 저장 완료 · 생성 기본값은 다음 모델 준비 또는 코드 재실행부터 적용됩니다.'
            except Exception as exc: manager.preference_status='설정 저장 실패: '+str(exc)
        preference_status=getattr(manager,'preference_status',preference_status)
    return (preference_status,)

@app.cell
def _(mo, legacy_model, registry, change, remove, studio_card, preference_inputs, preference_save, preference_status, manager):
    settings_panel = None
    if legacy_model:
        settings_panel = mo.vstack([mo.md('## 설정'),studio_card('사용자 기본 설정',[preference_inputs,preference_save,mo.plain_text(preference_status)],'카드 테마·강조색·밀도와 생성 기본값을 Drive에 보관합니다. molab 자체 테마는 변경하지 않습니다.'),studio_card('모델 및 실행 환경',[mo.md(f'**{registry[legacy_model]["name"]}** · 4B LM'),mo.md('Drive: MusicAI/outputs · MusicAI/logs'),mo.plain_text(f'모델 프로세스 PID: {manager.process_for(legacy_model).pid if manager.ready_for(legacy_model) and manager.process_for(legacy_model) is not None else "없음"} · 모델 재사용: {manager.reused_worker}'),change,mo.md('모델 선택 화면으로 이동해도 기존 GPU 모델은 유지합니다. 다른 모델을 실제로 선택할 때만 해제합니다.')])])
    return (settings_panel,)

@app.cell
def _(mo, legacy_model, workspace, generation_panel, editor_panel, library_panel, settings_panel, studio_card, studio_active):
    _screen = None
    if legacy_model:
        _pages = {'음악 생성':generation_panel,'음악 편집':editor_panel,'라이브러리':library_panel,'설정':settings_panel}
        _screen = mo.hstack([studio_card('WORKSPACE',[workspace]),_pages[workspace.value]],widths=[1,5],align='start',gap=.75)
    (_screen) if not studio_active else None
    return

@app.cell
def _():
    def collect_edit(active_model, sources, selection, values):
        a,b,_=sources
        if not a: raise ValueError('음원 A를 불러오세요.')
        op=values['op']; ai=op in ('repaint','extend_end','extend_start','bridge','cover')
        if op in ('bridge','crossfade') and not b: raise ValueError('연결에는 음원 B가 필요합니다.')
        start,end=map(float,selection)
        seconds=float(values['seconds']) if op in ('extend_end','extend_start','bridge','crossfade','loop','fade') else 0.0
        import math
        if not math.isfinite(seconds) or not 0<=seconds<=90: raise ValueError('편집 길이는 0~90초입니다.')
        if op in ('repaint','trim','loop','fade','normalize') and not 0<=start<end<=a['duration']+0.00001: raise ValueError('유효한 구간을 선택하세요.')
        if op=='repaint' and not 3<=end-start<=90: raise ValueError('재생성 구간은 3~90초입니다.')
        if op in ('extend_end','extend_start','bridge') and seconds<3: raise ValueError('AI 연장·연결은 3~90초입니다.')
        if op=='crossfade' and seconds>=min(a['duration'],b['duration']): raise ValueError('크로스페이드 길이는 각 원본보다 짧아야 합니다.')
        if op=='loop' and seconds>=end-start: raise ValueError('루프 크로스페이드는 구간보다 짧아야 합니다.')
        if ai and not values['prompt'].strip(): raise ValueError('AI 편집 프롬프트를 입력하세요.')
        count=int(values['count']) if ai else 1
        seed=int(values['seed']) if ai and values['seed'].strip() else None
        if seed is not None and not 0<=seed<=2147483647-count+1: raise ValueError('시드 범위를 확인하세요.')
        lyrics=values['lyrics'].strip()
        return dict(edit_op=op,cpu_edit=not ai,source_a=a['path'],source_b=b['path'] if b else None,source_a_name=a['origin'],source_b_name=b['origin'] if b else None,edit_start=start,edit_end=end,edit_seconds=seconds,loop_repeats=int(values['loops']),cover_strength=float(values['strength']),prompt=values['prompt'],lyrics=lyrics or '[Instrumental]',instrumental=not bool(lyrics),duration=a['duration'],bpm=None,thinking=False,use_cot_caption=False,use_cot_metas=False,use_cot_language=False,inference_steps=int(values['steps']) if ai else 0,guidance_scale=1.0 if active_model.endswith('turbo') else float(values['cfg']),count=count,repeats=1,seed=seed,format='wav',save=bool(values['save']))
    return (collect_edit,)

@app.cell
def _(fs, legacy_model, manager, edit_run, edit_inputs, edit_range, get_sources, collect_edit, set_generation, edit_choice, edit_values, edit_output_seconds):
    if legacy_model and edit_run is not None and edit_run.value:
        _token=(id(edit_run),edit_run.value)
        if manager.last_edit_run!=_token:
            manager.last_edit_run=_token
            if manager.gen_thread is None or not manager.gen_thread.is_alive():
                try:
                    if edit_range is None: raise ValueError('원본을 먼저 불러오세요.')
                    _s=collect_edit(legacy_model,get_sources(),edit_range.value,edit_values(edit_choice.value,edit_inputs.value))
                    _length=edit_output_seconds(_s,get_sources())
                    if not 0<_length<=600 or (not _s['cpu_edit'] and _length<10): raise ValueError('예상 결과 길이가 허용 범위를 벗어났습니다.')
                    if manager.begin_generation(fs,_s): set_generation(('running',_token))
                except Exception as _error:
                    manager.gen_result=dict(ok=False,error=str(_error),log='',debug='')
                    set_generation(('done',_token))
    return

@app.cell
def _(mo):
    get_generation, set_generation = mo.state(('idle', None))
    return get_generation, set_generation

@app.cell
def _(fs, legacy_model, inputs, text_inputs, generate, manager, set_generation, get_duration, get_bpm, get_steps, get_cfg, get_lm_cfg, get_temperature, get_top_p, get_top_k, advanced_inputs, collect_settings):
    if generate is not None and generate.value:
        _token = (id(generate), generate.value)
        if manager.last_generation != _token:
            manager.last_generation = _token
            if manager.gen_thread is None or not manager.gen_thread.is_alive():
                try:
                    _s = collect_settings(legacy_model, inputs, text_inputs, get_duration, get_bpm, get_steps, get_cfg, get_lm_cfg, get_temperature, get_top_p, get_top_k, advanced_inputs)
                    if manager.begin_generation(fs, _s):
                        set_generation(('running', _token))
                except Exception as _error:
                    manager.gen_result = dict(ok=False, error=str(_error), log='', debug='')
                    set_generation(('done', _token))
    return

@app.cell
def _(mo, get_generation, active_model, studio_active, manager):
    _phase, generation_token = get_generation()
    _busy = manager.gen_thread is not None and manager.gen_thread.is_alive()
    generation_refresh = mo.ui.refresh(options=['1s','2s','5s'], default_interval='2s', label='생성 상태 자동 갱신') if active_model is not None and not studio_active and (_phase == 'running' or _busy) else None
    # Studio uses its existing browser status protocol; only legacy UI needs reactive refresh.
    generation_refresh
    return generation_refresh, generation_token

@app.cell
def _(mo, generation_refresh, generation_token, manager, set_generation, studio_active, get_generation):
    import time as _time
    _screen = None
    if generation_refresh is not None:
        _tick = generation_refresh.value
        if not studio_active:
            _phase, _percent, _eta = manager.gen_status
            _elapsed = int(_time.monotonic() - manager.gen_started) if manager.gen_started is not None else 0
            _blocks = int(_percent / 5)
            _saved, _failed, _queued, _target = manager.upload_status
            _upload = f'{_saved}/{_target}곡 저장 완료 · 실패 {_failed} · 대기/전송 {_queued-_saved-_failed}곡' if _target else 'Drive 저장 꺼짐'
            from html import escape as _escape
            _overall = min(100, int((manager.batch_index-1+_percent/100)*100/max(1,manager.batch_total)))
            _save_percent = min(100,int(100*(_saved+_failed)/max(1,_target))) if _target else 0
            def _bar(value, color):
                return f'<div style="height:8px;background:rgba(128,128,128,.18);border-radius:5px;overflow:hidden"><div style="height:100%;width:{value}%;background:{color};border-radius:5px"></div></div>'
            _progress = mo.Html(f'<div style="border:1px solid rgba(128,128,128,.25);border-radius:12px;padding:14px"><div style="display:flex;justify-content:space-between;gap:8px"><b>{_escape(_phase)}</b><span>{_elapsed//60:02d}:{_elapsed%60:02d}</span></div><div style="margin-top:10px;font-size:12px">생성/편집 · {manager.batch_index}/{manager.batch_total} · {_overall}%</div>{_bar(_overall,"#6495c9")}<div style="margin-top:10px;font-size:12px">{_escape(_upload)}</div>{_bar(_save_percent,"#46a88b") if _target else ""}<div style="margin-top:8px;font-size:12px">현재 작업 남은 시간: {_escape(_eta)}</div></div>')
            _screen = mo.vstack([_progress,mo.accordion({'실행 로그':mo.plain_text(manager.tail()[-2000:] or '로그 준비 중')})],gap=.5)
        if manager.gen_result is not None and manager.gen_thread is not None and not manager.gen_thread.is_alive() and get_generation()[0]=='running':
            set_generation(('done', generation_token))
    (_screen) if not studio_active else None
    return

@app.cell
def _(mo, legacy_model, get_generation, manager, studio_active):
    _busy = manager.gen_thread is not None and manager.gen_thread.is_alive()
    _records = manager.available_results() if legacy_model and not _busy and (not studio_active or get_generation()[0]!='running') else []
    _options = {}
    for _i,_record in enumerate(_records):
        _stamp=_record.get('archived_at','')[:19].replace('T',' ')
        try:
            import datetime as _dt
            _stamp=_dt.datetime.fromisoformat(_record['archived_at']).astimezone(_dt.timezone(_dt.timedelta(hours=9))).strftime('%m-%d %H:%M:%S KST')
        except Exception: _stamp += ' UTC'
        _kind='편집' if _record['tracks'][0].get('metadata',{}).get('edit_op') else '생성'
        _options[f'{_i+1:02d} · {_stamp} · {_kind} · {len(_record["tracks"])}곡']=_record['archive_id']
    archive_pick = mo.ui.dropdown(options=_options,value=next(iter(_options)),label='결과 보관함 · 작업 선택',full_width=True) if _options else None
    return (archive_pick,)

@app.cell
def _(mo, manager, archive_pick):
    result_record = manager.result_archive.get(archive_pick.value) if archive_pick is not None else None
    _r = result_record
    _options={}
    if _r and _r.get('tracks'):
        from pathlib import Path as _Path
        for _i,_t in enumerate(_r['tracks']):
            _name=_t.get('storage','')
            _label=_name.rsplit('/',1)[-1] if manager.valid_library_path(_name) else _Path(_t['path']).name
            _options[f'Track {_i+1} · {_label}']=str(_i)
    result_track = mo.ui.dropdown(options=_options,value=next(iter(_options)),label='결과 음원') if _options else None
    result_to_a=mo.ui.button(value=0,on_click=lambda n:n+1,label='편집 A로 보내기',kind='success') if result_track is not None else None
    result_to_b=mo.ui.button(value=0,on_click=lambda n:n+1,label='편집 B로 보내기') if result_track is not None else None
    return result_record,result_track,result_to_a,result_to_b

@app.cell
def _(fs, manager, result_record, result_track, result_to_a, result_to_b, get_sources, set_sources):
    result_send_status=''
    if result_track is not None:
        _token=(id(result_to_a),result_to_a.value,result_to_b.value)
        _previous=getattr(manager,'last_result_send',None)
        manager.last_result_send=_token
        if _previous is None or _previous[0]!=_token[0]: _previous=(_token[0],0,0)
        if _token!=_previous:
            try:
                _source=manager.load_edit_source(fs,[],'',str(int(result_track.value)+1),record=result_record)
                _a,_b,_msg=get_sources()
                if _token[1]!=_previous[1]: set_sources((_source,_b,'')); _message='원본 A 지정 완료 · 음악 편집 메뉴로 이동하세요.'
                else: set_sources((_a,_source,'')); _message='원본 B 지정 완료 · 음악 편집 메뉴로 이동하세요.'
            except Exception as _error: _message='불러오기 실패: '+str(_error)
            manager.result_send_message=(_token[0],result_track.value,_message)
        _cached=getattr(manager,'result_send_message',None)
        if _cached and _cached[:2]==(_token[0],result_track.value): result_send_status=_cached[2]
    return (result_send_status,)

@app.cell
def _(mo, result_record, result_track):
    from pathlib import Path as _Path
    result_save_name, result_save_button = None, None
    if result_track is not None:
        _track=result_record['tracks'][int(result_track.value)]
        _path=_Path(_track['path'])
        result_save_name=mo.ui.text(value='',placeholder=_path.stem,label=f'저장할 이름 (확장자 {_path.suffix} 자동)',debounce=True,full_width=True)
        result_save_button=mo.ui.button(value=0,on_click=lambda n:n+1,label='선택 음원 Drive 저장',kind='success',full_width=True,disabled=not _path.is_file())
    return result_save_name,result_save_button

@app.cell
def _(fs, manager, result_record, result_track, result_save_name, result_save_button):
    result_save_status, result_save_warning = '', ''
    if result_save_button is not None and result_track is not None:
        _token=(id(result_save_button),result_save_button.value)
        _track=result_record['tracks'][int(result_track.value)]
        _key=(id(result_save_button),_track['path'])
        if result_save_button.value and getattr(manager,'last_named_save',None)!=_token:
            manager.last_named_save=_token
            try:
                _outcome=manager.save_named_result(fs,int(result_track.value),result_save_name.value,record=result_record)
                _message=('이미 저장된 음원: ' if _outcome['repeated'] else '저장 완료: ')+_outcome['path']+' · 라이브러리에서 목록 새로고침'
                manager.named_save_message=(_key,_message,_outcome['warning'])
            except Exception as _error:
                manager.named_save_message=(_key,'','저장 실패: '+str(_error)+' · 로컬 원본 유지')
        _cached=getattr(manager,'named_save_message',None)
        if _cached and _cached[0]==_key:
            result_save_status,result_save_warning=_cached[1:]
    return result_save_status,result_save_warning

@app.cell
def _(mo):
    get_shared_player,set_shared_player=mo.state(None)
    return get_shared_player,set_shared_player

@app.cell
def _(mo, legacy_model, manager, get_sources, library_audio, result_record, result_track, set_shared_player, fs, studio_active):
    shared_pick,shared_load,shared_clear=None,None,None
    _screen=None
    if legacy_model:
        _a,_b,_msg=get_sources(); _sources={}
        for _label,_src in [('편집 A',_a),('편집 B',_b),('Drive 미리듣기',library_audio)]:
            if _src: _sources[_label+' · '+_src['name']]=('preview',_src)
        if result_track is not None and result_record is not None:
            _track=result_record['tracks'][int(result_track.value)]
            _sources['선택 결과 음원']=('result',_track)
        if _sources:
            shared_pick=mo.ui.dropdown(options={k:k for k in _sources},value=next(iter(_sources)),label='공통 플레이어 음원')
            def _load(n):
                try:
                    _kind,_entry=_sources[shared_pick.value]
                    if _kind=='preview': _path=_entry['preview'];_name=_entry['name']
                    else: _path=str(manager.local_result_path(fs,_entry));_name=__import__('pathlib').Path(_path).name
                    set_shared_player((_path,_name,''))
                except Exception as exc: set_shared_player((None,'',str(exc)))
                return n+1
            shared_load=mo.ui.button(value=0,on_click=_load,label='공통 플레이어로 보내기')
        shared_clear=mo.ui.button(value=0,on_click=lambda n:(set_shared_player(None),n+1)[1],label='플레이어 비우기')
        _screen=mo.vstack([mo.md('**공통 플레이어**'),mo.hstack([v for v in (shared_pick,shared_load,shared_clear) if v is not None])])
    (_screen) if not studio_active else None
    return shared_pick,shared_load,shared_clear

@app.cell
def _(mo, get_shared_player, studio_active):
    _selection=get_shared_player(); _screen=None
    if _selection:
        _path,_name,_error=_selection
        if _error: _screen=mo.plain_text(_error).callout(kind='warn')
        else:
            try: _screen=mo.vstack([mo.plain_text(_name),mo.audio(src=_path)],gap=.3)
            except Exception as exc: _screen=mo.plain_text('재생 실패: '+str(exc)).callout(kind='warn')
    (_screen) if not studio_active else None
    return

@app.cell
def _(mo, legacy_model, get_generation, manager, archive_pick, result_record, result_track, result_to_a, result_to_b, result_send_status, result_save_name, result_save_button, result_save_status, result_save_warning, studio_card, studio_active):
    from pathlib import Path as _Path
    _screen = None
    if legacy_model is not None and get_generation()[0] != 'running' and (result_record is not None or (get_generation()[0]=='done' and manager.gen_result is not None)):
        _r = result_record if result_record is not None else manager.gen_result
        if _r['ok'] or _r.get('tracks'):
            _title = '작업 완료' if _r['ok'] else '작업 중단 · 부분 결과 보존'
            _summary = mo.md(f'**{_title} · {len(_r["tracks"])}곡**  \n생성/편집 {_r["generation_seconds"]:.1f}초 · 저장/로그 {_r["save_seconds"]:.1f}초 · 전체 {_r["wall_seconds"]:.1f}초  \nDrive 자동 저장 성공 {_r["saved"]} / 실패 {_r["failed"]}')
            _cards = [mo.md('## 결과 보관함'),archive_pick,mo.md('현재 서버의 임시 보관함입니다. 서버가 종료되면 미저장 음원이 사라질 수 있습니다.'),_summary]
            if manager.archive_warning: _cards.append(mo.plain_text(manager.archive_warning).callout(kind='warn'))
            _latest=manager.gen_result
            if _latest and not _latest.get('ok') and not _latest.get('tracks'):
                _cards.append(mo.plain_text('최근 작업 실패: '+_latest.get('error','')).callout(kind='warn'))
            if not _r['ok']:
                _cards.append(mo.plain_text(_r['error']))
            if result_track is not None:
                _i=int(result_track.value);_track=_r['tracks'][_i];_path=_Path(_track['path'])
                try:
                    _cards.extend([result_track, mo.audio(src=str(_path)), mo.download(data=_path.read_bytes(), filename=_path.name, label='선택 음원 다운로드'), mo.plain_text(_track['storage']),mo.hstack([result_to_a,result_to_b]),mo.plain_text(result_send_status)])
                except Exception as _error:
                    _cards.extend([result_track,mo.plain_text(f'Track {_i+1} 미리보기 실패: {_error} · {_track["storage"]}')])
                _meta=_track.get('metadata',{})
                if _meta: _cards.append(mo.accordion({'생성 및 편집 설정':mo.plain_text(__import__('json').dumps(_meta,ensure_ascii=False,indent=2,default=str))}))
                _save_items=[result_save_name,result_save_button,mo.md('이름을 입력하고 저장하세요. 같은 이름이 존재하면 번호를 붙여 별도 저장합니다. 자동 저장본도 그대로 유지됩니다.')]
                if result_save_status: _save_items.append(mo.plain_text(result_save_status))
                if result_save_warning: _save_items.append(mo.plain_text(result_save_warning).callout(kind='warn'))
                _cards.append(studio_card('이름 지정 · Drive에 저장',_save_items,'자동 저장을 꺼도 보관함에서 선택한 결과를 저장할 수 있습니다. 서버 종료 전에 저장하세요.'))
            _cards.append(mo.accordion({'디버그 로그 위치':mo.plain_text(_r['debug'])}))
            _screen = mo.vstack(_cards,gap=.5).style({'padding':'12px','border':'1px solid rgba(128,128,128,.25)','border-radius':'12px'})
        else:
            _screen = mo.vstack([mo.md('**작업 실패**'), mo.plain_text(_r['error']), mo.plain_text(_r['log']), mo.plain_text(_r['debug'])])
    (_screen) if not studio_active else None
    return

if __name__ == '__main__':
    app.run()
