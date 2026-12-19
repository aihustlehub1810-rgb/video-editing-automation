"""Reel native voice library. No remote synthesis or external GUI."""
from pathlib import Path
import json,os,sys,re,secrets,subprocess,tempfile,threading,shutil
import engine
ROOT=Path(__file__).resolve().parent
models=Path(os.getenv('REEL_MODELS',ROOT)).resolve()
home=Path(os.environ.get('REEL_HOME',Path.home()/'ReelAgencyLocal')).resolve()/'VoiceLibrary'
packs={'kokoro':'kokoro-en-v0_19','urdu':'vits-piper-ur_PK-fasih-medium','pocket':'sherpa-onnx-pocket-tts-int8-2026-01-26'}
lock=threading.RLock()
def available(k):return (models/packs[k]/'ready').is_file()
def profiles():
    result={}
    for f in home.glob('*.json'):
        if not re.fullmatch('[0-9a-f]{20}',f.stem):continue
        try:
            data=json.loads(f.read_text(encoding='utf8'))
            if data['engine']=='pocket' and not f.with_suffix('.wav').exists():continue
            result['user'+f.stem]=data
        except (KeyError,OSError,ValueError):continue
    return result
def options():
    d={'local'+str(i):'English · '+name for i,name in enumerate(['Studio','Bella','Sarah','Adam','Michael','Emma','Isabella','George','Lewis','Nicole'])} if available('kokoro') else {}
    if available('urdu'):d['urdu']='Urdu · Fasih'
    for k,p in profiles().items():
        if available(p['engine']):d[k]='Saved · '+p['name']
    return d
def pick(text):
    if re.search(r'[\u0600-\u06ff]',text) and available('urdu'):return 'urdu'
    return 'local0' if available('kokoro') else 'system'
def limit(n,lo,hi):return max(lo,min(hi,float(n)))
def settings(key):
    if key=='urdu':return dict(engine='urdu',sid=0)
    if re.fullmatch('local[0-9]',key):return dict(engine='kokoro',sid=int(key[-1]))
    if key in profiles():return profiles()[key]
    raise ValueError('Choose an installed voice.')
def save_profile(q,tmp,sample=None):
    name=' '.join(q['name'].split())
    if not 1<=len(name)<=36 or any(c in name for c in '[]'):raise ValueError('Choose a name of 1–36 characters without brackets.')
    with lock:
        if any(v.split(' · ')[-1].casefold()==name.casefold() for v in options().values()):raise ValueError('That name is taken.')
        ident=secrets.token_hex(10);home.mkdir(parents=True,exist_ok=True)
        if sample:
            if not q.get('consent') or not available('pocket'):raise ValueError('Voice permission and the English cloning pack are required.')
            clean=tmp/'reference.wav'
            engine.run('ffmpeg','-v','error','-nostdin','-protocol_whitelist','file,pipe','-i',sample,'-t','15','-vn','-ac',1,'-ar',24000,'-af','highpass=f=70,afftdn=nf=-35,dynaudnorm=f=100:g=5',clean)
            import wave,numpy as np
            with wave.open(str(clean),'rb') as w:
                if w.getnframes()<4*24000:raise ValueError('Record at least 4 seconds of clear speech.')
                if np.std(np.frombuffer(w.readframes(w.getnframes()),dtype='<i2'))<75:raise ValueError('Recording is too quiet.')
            clean.replace(home/(ident+'.wav'))
            data=dict(engine='pocket',sid=0,consent=True)
        else:
            data=settings(q['voice'])
            if data['engine']=='pocket':raise ValueError('Use a built-in voice for a preset.')
        data.update(name=name,pitch=limit(q.get('pitch',0),-5,5),speed=limit(q.get('speed',1),.7,1.35))
        (home/(ident+'.json')).write_text(json.dumps(data),encoding='utf8')
        return 'user'+ident
def delete(key):
    if key not in profiles():raise ValueError('Choose a saved profile.')
    for suffix in ('.json','.wav'):(home/(key[4:]+suffix)).unlink(missing_ok=True)
def generate(folder,lines,key,speed=1,pitch=0):
    cfg=settings(key)
    if not available(cfg['engine']):raise ValueError('Missing voice pack. Rerun setup.')
    ref=home/(key[4:]+'.wav') if cfg['engine']=='pocket' else ''
    job=folder/'input.json'
    job.write_text(json.dumps(dict(key=cfg['engine'],sid=cfg['sid'],ref=str(ref),lines=lines)),encoding='utf8')
    with lock:
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'native_engine.py'),str(job)],check=True,timeout=1200,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    ratio=2**(limit(float(pitch)+cfg.get('pitch',0),-7,7)/12)
    tempo=limit(float(speed)*cfg.get('speed',1),.6,1.6)/ratio
    for i in range(len(lines)):
        engine.run('ffmpeg','-v','error','-y','-i',folder/f'raw{i}.wav','-af',f'aresample=24000,asetrate={round(24000*ratio)},aresample=24000,atempo={tempo:.5f},highpass=f=55,alimiter=limit=0.93',folder/f'{i}.wav')
def cast(text,default):
    ids=options()
    names={v.split(' · ')[-1].casefold():k for k,v in ids.items()}
    lines=[];voices=[]
    for row in text.splitlines():
        row=row.strip()
        if not row:continue
        m=re.match(r'^\[([^]]+)\]\s*(.*)',row)
        voice=default
        if m:
            voice=names.get(m[1].strip().casefold())
            if not voice:raise ValueError('Unknown voice tag: '+m[1])
            row=m[2]
        if not row or len(row)>600:raise ValueError('Keep each spoken line between 1 and 600 characters.')
        lines.append(row);voices.append(voice)
    if not lines or len(lines)>50 or len(text)>5000:raise ValueError('Enter up to 50 lines or 5,000 characters.')
    return lines,voices
def batch(folder,lines,voices,speed,pitch):
    for key in dict.fromkeys(voices):
        indices=[i for i,v in enumerate(voices) if v==key]
        tmp=Path(tempfile.mkdtemp(dir=folder))
        generate(tmp,[lines[i] for i in indices],key,speed,pitch)
        for j,i in enumerate(indices):(tmp/f'{j}.wav').replace(folder/f'{i}.wav')
def track(folder,q):
    import wave
    lines,voices=cast(q['text'],q['voice'])
    batch(folder,lines,voices,q.get('speed',1),q.get('pitch',0))
    pause=round(24*limit(q.get('pause',300),0,2500))
    cues=[];out=folder/'voice.wav';count=0
    with wave.open(str(out),'wb') as w:
        w.setparams((1,2,24000,0,'NONE',''))
        for i,line in enumerate(lines):
            if i:w.writeframes(b'\0\0'*pause);count+=pause
            with wave.open(str(folder/f'{i}.wav'),'rb') as f:
                n=f.getnframes();w.writeframes(f.readframes(n))
                cues.append((count/24000,(count+n)/24000,line));count+=n
    return out,cues
def setup(down,log):
    import tarfile
    pins=json.loads((ROOT/'localflows/downloads.json').read_text())
    results={}
    for kind,name in packs.items():
        try:
            dest=models/name
            if not (dest/'ready').is_file():
                log('Preparing local voice pack',kind)
                url,digest,_=pins[kind]
                arc=down(url,models/(name+'.tar.bz2'),digest)
                with tempfile.TemporaryDirectory(dir=models) as d:
                    with tarfile.open(arc) as tar:tar.extractall(d,filter='data')
                    shutil.copytree(Path(d)/name,dest,dirs_exist_ok=True)
                arc.unlink(missing_ok=True)
                (dest/'ready').touch()
            results[kind]='installed'
        except Exception as exc:results[kind]=type(exc).__name__
    return results
