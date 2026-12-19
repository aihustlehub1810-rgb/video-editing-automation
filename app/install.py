"""Per-user Windows installer, run by the native bootstrap."""
from pathlib import Path
import ctypes, os, sys, hashlib, json, subprocess as sp, shutil, time, urllib.request, zipfile
ROOT=Path(__file__).resolve().parent
GB=1024**3
PS=Path(os.environ.get('SystemRoot','C:/Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
FF=('https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip','b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd')
OLL=('https://github.com/ollama/ollama/releases/download/v0.40.24/ollama-windows-amd64.zip','facd06d85ff7375a14e8f32a0b32295357a8325500090b7768ab3d3b05dbda7d')
def log(*args):print(*args,flush=True)
def ps(script):
    result=sp.run([str(PS),'-NoProfile','-NonInteractive','-Command',"$ErrorActionPreference='Stop'; [Console]::OutputEncoding=[Text.UTF8Encoding]::new();"+script],capture_output=True,encoding='utf-8',errors='replace',timeout=60)
    if result.returncode:raise RuntimeError(result.stderr[:450])
    return result.stdout.strip()
def detect():
    if sys.getwindowsversion().build<19041:raise RuntimeError('Requires Windows 10 2004 or later, x64')
    class Memory(ctypes.Structure):
        _fields_=[('size',ctypes.c_uint32),('load',ctypes.c_uint32)]+[(x,ctypes.c_uint64) for x in 'total free pf apf virt av ext'.split()]
    m=Memory();m.size=ctypes.sizeof(m)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):raise ctypes.WinError()
    result=dict(windows=sys.getwindowsversion().build,ram=round(m.total/GB,1),free=round(m.free/GB,1),disk=round(shutil.disk_usage(ROOT).free/GB,1),cpu=os.environ.get('PROCESSOR_IDENTIFIER','x64'),threads=os.cpu_count() or 1,gpu=[],vram=0)
    try:
        more=json.loads(ps(r"""
$cards=@(Get-CimInstance Win32_VideoController | ForEach-Object {$_.Name})
$mem=0
Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}' -ErrorAction SilentlyContinue | Where-Object {$_.PSChildName -match '^\d{4}$'} | ForEach-Object {
 $q=Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
 if (($cards -contains $q.DriverDesc) -and ($q.'HardwareInformation.qwMemorySize' -gt $mem)) {$mem=$q.'HardwareInformation.qwMemorySize'}
}
@{cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name;gpu=$cards;vram=[math]::Round($mem/1GB,1)} | ConvertTo-Json -Compress
"""))
        result.update(more)
    except Exception:log('GPU details unavailable. Using conservative CPU and RAM estimates.')
    nvidia=shutil.which('nvidia-smi.exe')
    if nvidia:
        try:
            rows=sp.check_output([nvidia,'--query-gpu=memory.free','--format=csv,noheader,nounits'],text=True,timeout=12).splitlines()
            result['nvidia_free']=round(max(int(x) for x in rows)/1024,1)
        except Exception:pass
    return result
def candidates(spec):
    ram,free,threads=spec['ram'],spec['free'],spec['threads']
    if ram<3.5:raise RuntimeError('Less than 4 GB RAM. The local stack is unlikely to run.')
    gpu=spec.get('nvidia_free',spec.get('vram',0))
    levels=[]
    if ram>=30 and free>=13 and (gpu>=12 or threads>=16):levels.append('14b')
    if ram>=14 and free>=6 and (gpu>=6 or (threads>=8 and free>=9)):levels.append('7b')
    if ram>=7 and free>=3:levels.append('1.5b')
    levels.append('0.5b')
    return ['qwen2.5:'+n for n in levels]
def download(url,dst,digest=None):
    dst=Path(dst)
    for attempt in range(3):
        try:
            if dst.exists() and digest:
                with dst.open('rb') as f:
                    if hashlib.file_digest(f,'sha256').hexdigest()==digest:return dst
            tmp=dst.with_name(dst.name+'.part')
            start=tmp.stat().st_size if tmp.exists() else 0
            req=urllib.request.Request(url,headers={'User-Agent':'ReelLocal-Setup/1.0',**({'Range':f'bytes={start}-'} if start else {})})
            if url.startswith('https://huggingface.co/Lightricks/LTX-2.5/') and os.environ.get('HF_TOKEN'):
                req.add_unredirected_header('Authorization','Bearer '+os.environ['HF_TOKEN'])
            with urllib.request.urlopen(req,timeout=120) as r:
                if not r.geturl().startswith('https://'):raise RuntimeError('Expected HTTPS')
                if r.status!=206:start=0
                total=int(r.headers.get('Content-Length',0))+start
                with tmp.open('ab' if start else 'wb') as f:
                    last=0
                    while chunk:=r.read(1024*1024):
                        f.write(chunk)
                        if time.monotonic()-last>=5:
                            log(dst.name, f'{f.tell()/GB:.2f} GB', f'of {total/GB:.2f} GB' if total else '')
                            last=time.monotonic()
            if total>start and tmp.stat().st_size!=total:raise IOError('Download incomplete')
            if digest:
                with tmp.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
                if actual!=digest:
                    tmp.unlink()
                    raise RuntimeError('SHA-256 mismatch. File rejected.')
            tmp.replace(dst);return dst
        except Exception as exc:
            if getattr(exc,'code',None)==416:dst.with_name(dst.name+'.part').unlink(missing_ok=True)
            if attempt==2:raise
            log('Retrying download:',str(exc)[:130]);time.sleep(3)
def runtime():
    try:
        for n in ('vcruntime140_1.dll','msvcp140.dll'):ctypes.WinDLL(n)
    except OSError:
        log('Installing Microsoft Visual C++ x64 runtime. Windows may request approval.')
        exe=download('https://aka.ms/vc14/vc_redist.x64.exe',ROOT/'vc_redist.x64.exe')
        ps("""$s=Get-AuthenticodeSignature -LiteralPath '.\\vc_redist.x64.exe'; if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation,'){throw 'Microsoft signature check failed'}; $p=Start-Process -FilePath '.\\vc_redist.x64.exe' -Verb RunAs -ArgumentList '/install /passive /norestart' -Wait -PassThru; if ($p.ExitCode -notin 0,1638,3010){throw "Runtime installer exit $($p.ExitCode)"}""")
        exe.unlink()
def capable(exe):
    if not exe or not Path(exe).is_file():return False
    try:
        if Path(exe).stem.lower()=='ollama':
            info=sp.run([str(exe),'--version'],timeout=15,capture_output=True)
            import re
            match=re.search(rb'(\d+)\.(\d+)\.(\d+)',info.stdout+info.stderr)
            return bool(match and tuple(map(int,match.groups()))>=(0,15,0))
        for flag,terms in [('-filters',['drawtext',' ass ','silencedetect','gradients','subtitles']),('-encoders',['libx264',' aac '])]:
            data=sp.check_output([str(exe),'-hide_banner',flag],stderr=sp.STDOUT,timeout=30).decode(errors='replace')
            if any(k not in data for k in terms):return False
        sp.run([str(Path(exe).with_name('ffprobe.exe')),'-version'],capture_output=True,timeout=10,check=True)
        return True
    except (OSError,sp.SubprocessError):return False
def binary(name,pair):
    folder=ROOT/('tools-'+name+'-'+pair[1][:10])
    for found in [*folder.rglob(name+'.exe'),shutil.which(name+'.exe'),Path(os.environ['LOCALAPPDATA'])/'Programs/Ollama'/(name+'.exe')]:
        if capable(found):
            log('Using',found)
            return str(Path(found).parent)
    log('Installing',name)
    archive=download(pair[0],ROOT/(name+'.zip'),pair[1])
    with zipfile.ZipFile(archive) as z:
        if sum(x.file_size for x in z.infolist())>shutil.disk_usage(ROOT).free:raise RuntimeError('Insufficient space for '+name)
        z.extractall(folder)
    archive.unlink()
    for found in folder.rglob(name+'.exe'):
        if name=='ollama' or capable(found):return str(found.parent)
    raise RuntimeError(name+' failed its capability check. Check setup.log and Windows runtime.')
def shortcuts():
    ps(r"""
$w=New-Object -ComObject WScript.Shell
foreach ($kind in @('DesktopDirectory','Programs')){
 $folder=[Environment]::GetFolderPath($kind)
 if ($folder -and (Test-Path $folder)){
  $s=$w.CreateShortcut((Join-Path $folder 'Reel Local.lnk'))
  $s.TargetPath=(Join-Path $pwd.Path 'ReelLocal.exe')
  $s.WorkingDirectory=$pwd.Path
  $s.Description='Reel Local - offline video agency'
  $s.Save()
 }
}
""")
def choose(levels,run=sp.run):
    for tag in levels:
        size={'14b':10,'7b':5.5,'1.5b':1.5,'0.5b':.65}[tag.split(':')[1]]
        if shutil.disk_usage(ROOT).free/GB < size+1.5:
            log('Skipping',tag,'due to free space');continue
        log('Trying',tag)
        os.environ['REEL_MODEL']=tag
        try:
            result=run([sys.executable,'-X','utf8','probe_model.py'])
            if result.returncode==0:return tag
        except OSError as e:log(e)
        log('Model did not pass the local test. Trying a smaller model.')
    raise RuntimeError('No model passed. Check available memory, internet access and port 11487. Run setup again.')
def main():
    os.chdir(ROOT)
    log('[2/6] Inspecting PC')
    spec=detect()
    log(json.dumps(spec,indent=2))
    levels=candidates(spec)
    if spec['disk']<7:raise RuntimeError('Free at least 7 GB on the installation drive and rerun setup.')
    runtime()
    log('[3/6] Checking FFmpeg and Ollama')
    paths=[binary('ffmpeg',FF),binary('ollama',OLL)]
    os.environ['PATH']=os.pathsep.join(paths+[os.environ['PATH']])
    log('[4/6] Installing verified Python packages')
    sp.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--only-binary=:all:','--require-hashes','-r','windows.lock'],check=True)
    log('[5/6] Selecting and testing a local AI model')
    os.environ['OLLAMA_NO_CLOUD']='1'
    tag=choose(levels)
    log('[6/6] Preparing offline transcription, testing the app and creating shortcuts')
    sp.run([sys.executable,'-X','utf8','prepare.py'],check=True)
    sp.run([sys.executable,'-X','utf8','-m','unittest','test_local'],check=True)
    import auto_media
    log('Configuring local graphics and speech. Large downloads can take a while.')
    try:media=auto_media.setup(spec,download,log)
    except Exception as ex:
        media={'status':'Companion setup incomplete · '+type(ex).__name__}
        log(media['status'])
    log('Local engines:',json.dumps(media))
    conf=dict(model=tag,paths=paths,hardware=spec,media=media)
    (ROOT/'system.tmp').write_text(json.dumps(conf,indent=2),encoding='utf8')
    (ROOT/'system.tmp').replace(ROOT/'system.json')
    try:shortcuts()
    except Exception as e:log('Shortcut creation failed. Open',ROOT/'ReelLocal.exe',e)
    log('Selected',tag,'for all 32 roles. Hardware report:',ROOT/'system.json')
if __name__=='__main__':main()
