import film
import json,subprocess as sp,sys,tempfile,math
from pathlib import Path
def run(*a,cwd=None):
    p=sp.run(list(map(str,a)),cwd=cwd,capture_output=True)
    if p.returncode: raise ValueError(p.stderr.decode(errors='replace')[-700:])
    return p.stdout
def probe(src):
    return json.loads(run('ffprobe','-v','error','-show_streams','-show_format','-of','json',src))
def words(src,model='tiny'):
    from faster_whisper import WhisperModel
    import numpy as np
    name='base' if model=='base' else 'tiny'
    try:m=WhisperModel(name,device='cpu',compute_type='int8',local_files_only=True)
    except Exception as ex:raise ValueError('Missing local Whisper '+name+'. Run prepare.py first. '+str(ex)) from ex
    audio=np.frombuffer(run('ffmpeg','-v','error','-i',src,'-ac','1','-ar','16000','-f','f32le','-'),dtype='<f4')
    return [[round(s.start,2),round(s.end,2),s.text.strip()] for s in m.transcribe(audio)[0] if s.text.strip()]
def stamp(t):
    n=round(t*100)
    return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'
def frame(shape,cfg):
    short={'HD':720,'Full HD':1080,'4K':2160}.get(cfg.get('quality'),1080)
    long=short*16//9
    return {'wide':(long,short),'vertical':(short,long),'square':(short,short)}[shape]
def render(src,cfg,dest):
    src=Path(src).resolve();dest=Path(dest).resolve()
    if dest.exists():raise ValueError('Choose a new output path')
    meta=probe(src);dur=float(meta['format']['duration'])
    audio=any(x['codec_type']=='audio' for x in meta['streams']) and not cfg.get('mute')
    w,h={'wide':(1280,720),'square':(720,720),'vertical':(720,1280)}[cfg.get('shape','wide')]
    events=['''[Script Info]
ScriptType: v4.00+
PlayResX: %d
PlayResY: %d
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,42,&H00FFFFFF,&H000000FF,&H00141211,&H80000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,70,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text'''%(w,h)]
    w,h=frame(cfg.get('shape','wide'),cfg)
    fps={'24':24,'25':25,'60':60}.get(str(cfg.get('fps')),30)
    def add(a,b,s):events.append(f'Dialogue: 0,{stamp(a)},{stamp(b)},Default,,0,0,0,,{s}')
    def clean(s):return str(s).translate(str.maketrans('{}\\\n\r','     '))
    filters=[];tracks='';total=0
    for i,(a,b) in enumerate(cfg.get('cuts') or [[0,dur]]):
        if not 0<=a<b<=dur+.05:raise ValueError('Check cut times')
        filters.append(f'[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps={fps}[v{i}]')
        tracks+=f'[v{i}]'
        if audio:
            filters.append(f'[0:a]atrim=start={a}:end={b},asetpts=PTS-STARTPTS[a{i}]')
            tracks+=f'[a{i}]'
        for x,y,s in cfg.get('captions',[]):
            if min(y,b)>max(x,a):add(total+max(x,a)-a,total+min(y,b)-a,clean(s))
        total+=b-a
    filters.append(tracks+f'concat=n={i+1}:v=1:a={int(audio)}[mix]'+('[sound]' if audio else ''))
    import re
    c=cfg.get('accent','#ffffff')
    if not re.fullmatch('#[a-fA-F0-9]{6}',c):raise ValueError('Invalid brand color')
    tint=r'{\1c&H'+c[5:7]+c[3:5]+c[1:3]+'&}'
    if cfg.get('brand'):add(0,total,r'{\an9\fs23\pos(%s,20)}'%(w-25)+tint+clean(cfg['brand']))
    if cfg.get('cta'):add(max(0,total-2.5),total,r'{\an5\fad(200,150)\fs48}'+tint+clean(cfg['cta']))
    if cfg.get('title'):add(0,min(total,4),r'{\an7\move(0,80,48,80,0,450)\fad(250,400)\fs56}'+tint+clean(cfg['title']))
    if cfg.get('cube'):
        for j in range(min(120,math.ceil(total*30))):
            points=[]
            for k in range(8):
                x,y,z=[1 if k&bit else -1 for bit in (1,2,4)]
                a=j*.043;u=x*math.cos(a)-z*math.sin(a);v=x*math.sin(a)+z*math.cos(a)
                scale=31/(1+.12*(v*.94+y*.34))
                points.append('%d %d'%(w-95+u*scale,95+(y*.94-v*.34)*scale))
            path=' '.join('m '+points[k]+' l '+points[k|bit] for k in range(8) for bit in (1,2,4) if not k&bit)
            add(j/30,(j+1)/30,r'{\an7\pos(0,0)\p1\bord2\shad0\3c&HAAFF88&}'+path)
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp,'overlay.ass').write_text('\n'.join(events),encoding='utf8')
        filters.append('[mix]'+film.grade(cfg)+('hue=s=0,' if cfg.get('mono') else '')+'ass=overlay.ass[out]')
        run('ffmpeg','-v','error','-n','-i',src,'-filter_complex',';'.join(filters),'-map','[out]',*(['-map','[sound]','-c:a','aac'] if audio else []),'-c:v','libx264','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',dest,cwd=tmp)
if __name__=='__main__':
    if sys.argv[1]=='transcribe':print(json.dumps(words(*sys.argv[2:]),ensure_ascii=False))
    else:render(sys.argv[1],json.loads(Path(sys.argv[2]).read_text(encoding='utf8')),sys.argv[3])
