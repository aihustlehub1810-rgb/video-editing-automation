"""Portrait montage with local footage, image sequences and separate type animation."""
from pathlib import Path
import re,textwrap,math
import engine

def score(total,hz):
    import numpy as np
    y=np.zeros(total);rng=np.random.default_rng(29)
    def note(start,midi,gain,dur):
        a=int(hz*start)
        if a>=total:return
        x=y[a:a+int(hz*dur)];t=np.arange(len(x))/hz
        phase=2*np.pi*440*2**((midi-69)/12)*t
        wave=np.sin(phase+.32*np.exp(-6*t)*np.sin(2*phase))+.2*np.sin(phase*2.003)+.08*np.sin(phase*3.01)
        x+=gain*wave*np.minimum(1,100*t)*np.exp(-3*t/dur)*np.clip((dur-t)*8,0,1)
    chords=[[38,53,57,60,64],[43,53,59,62,69],[36,52,55,59,62],[41,52,57,60,67]]
    for j in range(math.ceil(total/hz/3)):
        chord=chords[j%4]
        for k,m in enumerate(chord):note(j*3+k*.026,m,.105 if k==0 else .044,3.7)
        for k,m in enumerate(([76,72,69],[71,74,69],[67,71,76],[72,69,64])[j%4]):
            note(j*3+[.41,1.13,2.28][k],m,.047,1.9)
        for k in range(8):
            a=int((3*j+k*.375+.048*(k%2))*hz)
            x=y[a:a+hz//5];t=np.arange(len(x))/hz
            noise=rng.normal(size=len(t))
            x+=.009*np.diff(noise,prepend=0)[:len(t)]*np.exp(-35*t)
            if k in (0,5):x+=.09*np.sin(2*np.pi*(53*t-1.6*np.exp(-39*t)))*np.exp(-18*t)
    return y

def montage(tmp,lines,duration,clips,coffee):
    n=len(lines)
    ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Times New Roman,120,&H00EBF8FF,&H000000FF,&H00000000,&H60000000,0,0,0,0,100,100,0,0,1,0,2,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def event(a,b,tag,s):
        nonlocal ass
        ass+=f'Dialogue: 0,{engine.stamp(a)},{engine.stamp(b)},Default,,0,0,0,,{{{tag}}}{s}\n'
    files=[];cues=[]
    for i,line in enumerate(lines):
        a,b=[round(j*duration*30/n)/30 for j in (i,i+1)]
        frames=round((b-a)*30)
        cues.append(f'{a:.3f} {b:.3f} {line}')
        name=f'plate{i}.mp4';files.append('file '+name)
        if clips:
            src=clips[i%len(clips)]
            length=float(engine.probe(src)['format']['duration'])
            inputs=['-stream_loop','-1','-ss',round(i//len(clips)*(b-a)%length,3),'-i',src]
            vf='fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1'
        else:
            idx=2 if i==n-1 else i%3
            inputs=['-loop','1','-framerate',30,'-i',Path(__file__).with_name('coffee.png').resolve()]
            vf=f'crop=532:946:{[5,548,1093][idx]}:8,scale=1080:1920:flags=lanczos,setsar=1'
        vf+=f',format=yuv420p,fade=t=in:d=0.18,fade=t=out:st={(frames-7)/30}:d=0.23'
        engine.run('ffmpeg','-v','error',*inputs,'-vf',vf,'-an','-frames:v',frames,'-c:v','libx264','-preset','veryfast','-crf',15,name,cwd=tmp)
        safe=re.sub(r'[{}\\]','',line)
        rows=textwrap.wrap(safe,18 if len(line)<45 else 24)
        size=min(155,round(1470/max(map(len,rows))),630//len(rows))
        center=1340 if len(rows)<=3 else 1200
        top=center-size*(len(rows)-1)*.53
        if coffee:
            tag=['THE POUR','THE TASTING','THE INVITATION'][2 if i==n-1 else i%3]
            event(a+.12,b-.22,rf'\fnArial\fs28\fsp8\pos(540,{int(top-size*.94)})\1c&H99CEFA&\fad(340,200)',tag)
        for j,row in enumerate(rows):
            y=int(top+j*size*1.06)
            style=r'\i1\1c&HBBDDFF&' if j==len(rows)-1 else ''
            event(a+.16+j*.1,b-.18,rf'\fs{size}\move(540,{y+46},540,{y},0,510)\fad(350,230)'+style,row)
        event(a+.42,b-.2,rf'\an5\pos(540,{int(top+size*(len(rows)-.12))})\p1\1c&H99CEFA&\fscx0\t(0,680,\fscx100)\fad(200,200)','m 0 0 l 140 0 140 2 0 2')
    (tmp/'plates').write_text('\n'.join(files)+'\n')
    (tmp/'titles.ass').write_text(ass,encoding='utf8')
    engine.run('ffmpeg','-v','error','-f','concat','-i','plates','-i','score.wav','-vf',"format=yuv420p,drawbox=y=ih*0.46:w=iw:h=ih*0.54:color=black@0.25:t=fill,ass=titles.ass" if clips else 'ass=titles.ass','-c:v','libx264','-crf',16,'-preset','veryfast','-c:a','aac','-ar',48000,'-b:a','192k','-ac',2,'-movflags','+faststart','base.mp4',cwd=tmp)
    return '\n'.join(cues)
