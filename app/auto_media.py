"""Pinned per-user companion installers. No global Python or PATH modifications."""
import atexit,json,os,re,shutil,subprocess as sp,tarfile,tempfile,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'localflows'/'downloads.json').read_text())
GB=1024**3
def plan(spec):
    cards=' '.join(spec.get('gpu') or []).lower()
    ram=spec['ram'];v=spec.get('vram',0);disk=spec['disk']
    backend='cpu'
    if 'nvidia' in cards and re.search(r'rtx|gtx 16|quadro|tesla|a[1-9]\d{2}',cards):
        backend='nvidia' if re.search(r'rtx (?:pro )?[5-9]\d{3}',cards) else 'nvidia_cu126'
    elif re.search(r'radeon (?:rx |pro w)[79]\d{3}',cards):backend='amd'
    elif 'intel' in cards and 'arc' in cards:backend='intel'
    if v<3:backend='cpu'
    packs=[]
    if disk>=30 and ram>=15 and (backend=='cpu' or v>=4):packs.append('z')
    if backend!='cpu' and v>=8 and ram>=15 and disk>=41:packs.append('wan')
    if backend.startswith('nvidia') and ram>=47 and v>=24 and disk>=90 and os.environ.get('HF_TOKEN'):packs.append('ltx')
    return dict(backend=backend,packs=packs,portable='nvidia_cu126' if backend=='cpu' else backend)
def free():return shutil.disk_usage(ROOT).free/GB
def fetch(item,dst,down):
    url,digest,size=item
    dst.parent.mkdir(parents=True,exist_ok=True)
    if (not dst.exists() or dst.stat().st_size!=size) and free()<size/GB+3:raise RuntimeError('Insufficient disk space')
    return down(url,dst,digest)
def locate(d):
    for main in d.glob('**/ComfyUI/main.py'):
        if (main.parent.parent/'python_embeded/python.exe').is_file():return main.parent.parent
def install_comfy(cfg,down):
    key=cfg['portable'];folder=ROOT/('comfy049-'+key)
    existing=locate(folder)
    if existing:return existing
    if free()<15:raise RuntimeError('At least 15 GB free required for ComfyUI')
    tool=fetch(PINS['seven'],ROOT/'7zr.exe',down)
    package=fetch(PINS[key],ROOT/(key+'.7z'),down)
    folder.mkdir(exist_ok=True)
    sp.run([str(tool),'x','-y',str(package),'-o'+str(folder)],check=True,timeout=3600,stdout=sp.DEVNULL)
    path=locate(folder)
    if not path:raise RuntimeError('Portable package layout changed')
    package.unlink(missing_ok=True)
    return path
def install_pack(path,pack,down):
    for item in PINS[pack]:
        dest=path/'ComfyUI'/'models'/Path(item[0]).parent.name/Path(item[0]).name
        fetch(item,dest,down)
def run_server(path,device):
    env=os.environ.copy()
    for k in ['HF_TOKEN','OMNIVOICE_API_KEY','PYTHONPATH','PYTHONHOME']:env.pop(k,None)
    env.update(HF_HUB_OFFLINE='1',PYTHONNOUSERSITE='1')
    args=[str(path/'python_embeded/python.exe'),'-s','ComfyUI/main.py','--listen','127.0.0.1','--port','18188','--disable-auto-launch','--disable-all-custom-nodes','--offline']
    if device=='cpu':args+=['--cpu']
    elif device=='amd':args+=['--lowvram']
    log=open(ROOT/'comfy.log','ab')
    proc=sp.Popen(args,cwd=path,env=env,stdout=log,stderr=log)
    log.close()
    atexit.register(lambda:proc.terminate() if proc.poll() is None else None)
    return proc
def ensure(config):
    path=ROOT/config['directory']
    with httpx.Client(base_url='http://127.0.0.1:18188',trust_env=False,timeout=3) as client:
        def live():
            try:return 'system' in client.get('/system_stats').json()
            except Exception:return False
        if live():return
        for mode in dict.fromkeys([config['backend'],'cpu']):
            proc=run_server(path,mode)
            for _ in range(150):
                if proc.poll() is not None:break
                if live():return
                time.sleep(2)
            if proc.poll() is None:proc.terminate();proc.wait(timeout=20)
    raise RuntimeError('Check comfy.log')
def setup(spec,down,log):
    prev=settings()
    used=0
    if prev.get('directory'):
        models=ROOT/prev['directory']/'ComfyUI'/'models'
        used=sum(f.stat().st_size for f in models.rglob('*.safetensors') if f.is_file())/GB
    config=plan(dict(spec,disk=free()+used))
    packs=config.pop('packs');config['installed']=[]
    import voice_local
    config['Narrator']=str(voice_local.setup(down,log))
    try:
        log('Preparing ComfyUI',config['backend'])
        path=install_comfy(config,down)
        config['directory']=str(path.relative_to(ROOT))
        ensure(config)
        with httpx.Client(base_url='http://127.0.0.1:18188',trust_env=False,timeout=10) as client:
            res=client.get('/system_stats').json()['devices']
            if res and all(d.get('type')=='cpu' for d in res):
                config['backend']='cpu'
                packs=[x for x in packs if x=='z']
        for pack in packs:
            log('Installing',pack)
            try:
                install_pack(path,pack,down)
                config['installed'].append(pack)
            except Exception as exc:log(pack,'unavailable',type(exc).__name__)
        config['ComfyUI']='Ready'
    except Exception as exc:
        config['ComfyUI']='Unavailable · '+type(exc).__name__
        log('ComfyUI',config['ComfyUI'])
    config['default']='ltx' if 'ltx' in config['installed'] else 'wan' if 'wan' in config['installed'] else 'image' if 'z' in config['installed'] and config['backend']!='cpu' else ''
    if config['ComfyUI']!='Ready':config['default']=''
    return config
def settings():
    try:return json.loads((ROOT/'system.json').read_text(encoding='utf8')).get('media',{})
    except Exception:return {}
