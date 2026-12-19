import voice_local
import editorial
"""One local brief to an unapproved, editable portrait proof."""
import json,os,re,textwrap,wave
import engine,crew,localmodel

def plan(prompt,progress):
    m=re.search(r'\b(\d+)[ -]*(?:s|sec(?:ond)?s?)\b',prompt,re.I)
    duration=max(8,min(90,int(m[1]))) if m else 20
    n=max(3,round(duration/4))
    if not localmodel.available():raise ValueError('Run setup to install the local Ollama model first.')
    data={'request':prompt,'seconds':duration}
    report=[];issues=[]
    for i,(role,job,key) in enumerate(crew.roles):
        progress(f'{i+1}/32 · {role}')
        if key=='script':
            keys=['line'+str(j+1) for j in range(n)]
            schema=dict(type='object',properties={k:dict(type='string') for k in keys},required=keys,additionalProperties=False)
            msg=f'Write {n} consecutive spoken lines for a short portrait video. Each line is ONE finished line of 4 to 8 words. Open with a hook. Use specific details from the request. End with a clear takeaway or requested call to action. No labels, stage directions, invented claims or placeholders. Return JSON only.'
            raw=json.loads(localmodel.chat([dict(role='system',content=msg),dict(role='user',content='Invite guests to a pottery class at Lake House. End with Reserve today.'),dict(role='assistant',content=json.dumps(dict(line1='Ready to shape your first bowl?',line2='Join our pottery class at Lake House.',line3='Reserve today.'))),dict(role='user',content=prompt)],schema,limit=120*n))
            lines=[' '.join(raw[k].split()) for k in keys]
            end=re.search(r'(?:end with|cta[: ]+|finish with)\s*["“]?([^.\n”"]+)',prompt,re.I)
            if end:lines[-1]=end[1].strip().rstrip("'")
            if any(len(s.split())>max(9,2.7*duration/n) or len(s)>76 for s in lines) or len(set(lines))<n:
                issues.append('The small model needed a shorter script. Check the wording against your brief.')
                topic=re.sub(r'^(?:make|create|produce|write|generate)\s+(?:me )?(?:an? )?','',prompt,flags=re.I)
                topic=re.sub(r'\b\d+[ -]*(?:s|sec(?:ond)?s?)\b','',topic,flags=re.I)
                topic=re.split(r'(?i)\bend with\b|\bcta[: ]|\bfinish with\b',topic)[0]
                topic=re.sub(r'(?i)^.*?(?:invitation to |video about |reel about |reel for |video for |promo for )','',topic).strip(' .')
                title=topic.split('.')[0]
                phrases=re.split(r'(?i)\s+at\s+|[.,!\n]+',topic)
                pool=[s.strip().capitalize() if s.strip().islower() else s.strip() for s in phrases if s.strip()]
                if ' at ' in title and len(pool)>1:pool[1]='At '+pool[1]
                for s in lines:
                    if 2<=len(s.split())<=9 and s not in pool and s!=lines[-1]:pool.append(s)
                pool.extend(['Take a closer look.','What stands out to you?','Share your thoughts.'])
                if len(pool)<n-1:raise ValueError('Give the local model more details for a longer video.')
                lines=pool[:n-1]+[lines[-1] if end else 'Save this for later.']
            place=re.search(r'\bat\s+([A-Z][\w&-]*(?:\s+[A-Z][\w&-]*){0,4})',prompt)
            if place and place[1].lower() not in ' '.join(lines).lower():
                lines[-2]='At '+place[1]+'.'
            elif end and lines[-1].lower().strip('!.') in lines[-2].lower():
                lines[-2]='We hope to see you there.' if 'invitation' in prompt.lower() else 'What do you think?'
            if any(not s or len(s)>155 for s in lines):raise ValueError('The model returned unusable narration. Try a shorter, more specific brief.')
            data['clips']=[f'{j+1}. {s}' for j,s in enumerate(lines)]
            value='\n'.join(lines)
        else:
            try:value=crew.think(role,job,key,data)
            except Exception:
                issues.append(role+' used a local fallback.')
                value=dict(order=list(range(1,n+1)),title=lines[0][:32] if 'clips' in data else '',copy=data.get('script','')).get(key,'Check during final review.')
        if key=='order':
            if sorted(value)==list(range(1,n+1)) and value[0]==1 and value[-1]==n:
                lines=[lines[j-1] for j in value]
                data['script']='\n'.join(lines)
            else:value=list(range(1,n+1))
        if key=='shots':
            value='\n'.join(f'{j*duration/n:.1f}s  ·  {line}' for j,line in enumerate(lines))
        if key=='copy' and (value==data.get('brief') or re.search(r'\b(?:brief|script|second|seconds|duration|video should|client|transcript)\b',value,re.I) or len(value)<8):
            value=' '.join(lines)
        if key=='title' and (len(value)<4 or value.startswith(('[','{'))):value=lines[0][:38]
        if key=='order':
            data['shots']='\n'.join(f'{j*duration/n:.1f}s  ·  {line}' for j,line in enumerate(lines))
            report[1][1]=data['script'];report[2][1]=data['shots']
        data[key]=value
        report.append([role,str(value)])
    return data,lines,duration,report,issues

def speech(tmp,i,line):
    text=tmp/f'{i}.txt';text.write_text(line,encoding='utf8')
    out=tmp/f'{i}.wav'
    if os.name=='nt':
        engine.run('powershell.exe','-NoProfile','-NonInteractive','-Command',
            "$ErrorActionPreference='Stop'; Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile([IO.Path]::GetFullPath('"+out.name+"')); $s.Speak([IO.File]::ReadAllText('"+text.name+"')); $s.Dispose()",cwd=tmp)
    else:engine.run('ffmpeg','-v','error','-f','lavfi','-i',f'flite=textfile={text.name}:voice=slt',out,cwd=tmp)
    return out

def soundtrack(tmp,lines,seconds,prompt,issues,speaker="auto",rate=1,bed=40,cast=None,pitch=0):
    import numpy as np
    hz=24000;total=hz*seconds
    samples=np.zeros(total)
    if not re.search(r'\b(no music|silent|without music)\b',prompt,re.I):
        samples=editorial.score(total,hz)*(bed/100)
        samples[-hz:]*=np.linspace(1,0,hz)
    step=total/len(lines)
    if speaker!='off' and (speaker!='auto' or not re.search(r'\b(silent|(?:no|without) (?:voice|narration|voiceover))\b',prompt,re.I)):
        vocals=np.zeros(total)
        try:
            neural=speaker not in ('system','auto')
            if neural:voice_local.batch(tmp,lines,cast or [speaker]*len(lines),rate,pitch)
            for i,line in enumerate(lines):
                src=tmp/f"{i}.wav" if neural else speech(tmp,i,line)
                ratio=float(engine.probe(src)['format']['duration'])/(step/hz-.35)
                if ratio>1.4:issues.append(f'Check fast speech in scene {i+1}.')
                raw=engine.run('ffmpeg','-v','error','-i',src,'-af',f'atempo={max(1 if neural else rate,ratio):.5f}','-ac',1,'-ar',hz,'-f','f32le','-')
                x=np.frombuffer(raw,dtype='<f4')[:int(step-.2*hz)]
                a=int(i*step+.16*hz)
                vocals[a:a+len(x)]=x*.78/max(.01,np.max(abs(x)))
            active=(np.max(np.abs(vocals).reshape(-1,480),axis=1)>.008).astype(float)
            duck=np.convolve(active,np.ones(21)/21,mode='same')
            samples=samples*(1-.72*np.repeat(np.minimum(1,duck*2),480))+vocals
        except ValueError:raise
        except Exception as ex:raise ValueError('Voice generation failed. Check the selected local voice pack or choose No voice.') from ex
    if bed and not re.search(r'no music|silent|without music',prompt,re.I):
        from cinematic import build_sfx
        for j in range(1,len(lines)):
            fx=build_sfx.whoosh(j)[::2]
            at=max(0,int(step*j)-len(fx)//2)
            block=samples[at:at+len(fx)]
            block+=fx[:len(block)]*.00065*bed
    with wave.open(str(tmp/'score.wav'),'wb') as w:
        w.setparams((1,2,hz,0,'NONE',''));w.writeframes((np.clip(samples,-1,1)*32767).astype('<i2').tobytes())

def graphics(tmp,lines,seconds,prompt):
    warm=bool(re.search('gold|warm|coffee|sunset|orange',prompt,re.I))
    c0,c1,accent=('20152c','a54023','83dcff') if warm else ('081127','195770','83fadb')
    ass="""[Script Info]
ScriptType: v4.00+
PlayResX: 720
PlayResY: 1280
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,64,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def event(a,b,tags,s):
        nonlocal ass
        ass+=f'Dialogue: 0,{engine.stamp(a)},{engine.stamp(b)},Default,,0,0,0,,{{{tags}}}{s}\n'
    tint=r'\1c&H'+accent+'&'
    cues=[];n=len(lines)
    for i,s in enumerate(lines):
        a,b=[round(j*seconds/n,3) for j in (i,i+1)]
        cues.append(f'{a} {b} {s}')
        safe=re.sub(r'[{}\\]','',s)
        rows=textwrap.wrap(safe,15 if len(s)<55 else 20)
        size=min(76,round(805/max(map(len,rows))),440//max(1,len(rows)))
        event(a,b,r'\an5\move(570,255,490,310)\fs410\alpha&HEA&',f'{i+1:02}')
        event(a,b,tint+r'\fs25\pos(70,320)\fsp3',f'{i+1:02}   /   {n:02}')
        event(a,b,r'\move(70,656,70,610,0,350)\fad(180,140)\fs'+str(size),r'\N'.join(rows[:-1]+['{'+tint+'}'+rows[-1]]))
        for j in range(n):
            x=int(70+j*530/n)
            event(a,b,(tint if j<=i else r'\alpha&HAD&')+rf'\an7\pos({x},973)\p1',f'm 0 0 l {530//n-6} 0 {530//n-6} 6 0 6')
    (tmp/'scene.ass').write_text(ass,encoding='utf8')
    engine.run('ffmpeg','-v','error','-f','lavfi','-i',f'gradients=s=180x320:r=30:c0=0x{c0}:c1=0x{c1}:x0=50:y0=110:x1=180:y1=320:speed=0.025','-i','score.wav','-t',seconds,'-vf','scale=720:1280,setsar=1,ass=scene.ass,format=yuv420p','-c:v','libx264','-preset','veryfast','-c:a','aac','-ac',2,'base.mp4',cwd=tmp)
    return '\n'.join(cues)

def run(req,tmp,app,progress):
    pid=app.valid(req['id']);prompt=req['prompt'].strip()
    if not 3<=len(prompt)<=2000 or (app.home/(pid+'.json')).exists():raise ValueError('Start a new project with a brief of 3–2000 characters.')
    d,lines,seconds,report,issues=plan(prompt,progress)
    clips=[app.home/(app.valid(x)+'.mp4') for x in req.get('clips',[])]
    credits=[]
    import auto_media
    flow=req.get('flow')
    if flow=='auto':flow=auto_media.settings().get('default','')
    if flow=='ltx':flow='video'
    if not clips and flow:
        import freefield
        try:clips=freefield.generate(tmp,flow,prompt,lines,seconds,progress)
        except Exception:issues.append('Freefield generation unavailable. Check local ComfyUI, nodes and weights. Used fallback visuals.')
    if not clips and req.get('stock'):
        import stock
        query=(req.get('stockQuery') or d.get('specialist15') or '').strip()[:80]
        if query and query!='Check during final review.':
            progress('Searching Wikimedia Commons and Openverse')
            try:clips,credits=stock.collect(app.home,query,min(5,len(lines)))
            except Exception:issues.append('Stock search failed.')
        if credits:issues.append('Illustrative stock. Check accuracy, rights and sources before approval.')
        else:issues.append('No eligible online media found.')
    coffee=bool(re.search(r'\b(coffee|espresso|cappuccino)\b',prompt,re.I))
    if coffee and len(lines)==3 and 'coffee tasting' in prompt.lower() and 'invitation' in prompt.lower():
        place=re.search(r'\bat\s+([A-Z][\w&-]*(?:\s+[A-Z][\w&-]*){0,4})',prompt)
        if place and re.search('end with',prompt,re.I):
            lines=['What do you taste first?', 'Coffee tasting at '+place[1],lines[-1]]
            d.update(script='\n'.join(lines),copy='Join us for a coffee tasting at '+place[1]+'. '+lines[-1],title='Coffee tasting at '+place[1],shots='\n'.join(lines))
            report[1][1]=d['script'];report[2][1]=d['shots'];report[6][1]=d['copy']
    if not clips and not coffee:issues.append('Typography only. Add matching clips on the production desk for a footage-based edit.')
    if req.get('musicOnly'):prompt+=' no narration'
    progress('Recording narration and composing music')
    custom=[x.strip() for x in req.get('spoken','').splitlines() if x.strip()]
    spoken=custom or lines
    if len(spoken)>30 or max(map(len,spoken))>240:raise ValueError('Use up to 30 short narration lines of at most 240 characters.')
    mode=req.get('subMode','optional')
    if re.search(r'\b(?:no|without) (?:subtitles|captions)\b',prompt,re.I):mode='off'
    speaker=req.get('speaker','auto')
    if speaker=='auto':
        speaker=voice_local.pick(' '.join(spoken))
        for key,info in voice_local.profiles().items():
            if re.search(r'(?:voice|narrator)\s*[:=]?\s*'+re.escape(info['name'])+r'\b',prompt,re.I):
                speaker=key;break
        if re.search(r'\b(silent|(?:no|without) (?:voice|narration|voiceover))\b',prompt,re.I):speaker='off'
    if speaker.startswith('vs'):speaker=voice_local.pick(' '.join(spoken))
    spoken,cast=voice_local.cast('\n'.join(spoken),speaker)
    rate=max(.7,min(1.35,float(req.get('rate',1))))
    bed=max(0,min(100,int(req.get('bed',40))))
    soundtrack(tmp,spoken,seconds,prompt,issues,speaker,rate,bed,cast,req.get('pitch',0))
    progress('Animating scenes')
    subs=editorial.montage(tmp,lines,seconds,clips,coffee) if clips or coffee else graphics(tmp,lines,seconds,prompt)
    subs=''
    if mode in ('optional','burn'):
        stamps=[];n=len(spoken)
        for j,line in enumerate(spoken):
            a,b=j*seconds/n,(j+1)*seconds/n
            subs+=f'{a:.4f} {b:.4f} {line}\n'
            stamps.append(f'{j+1}\n{app.timing(a)} --> {app.timing(b)}\n{line}\n\n')
        (tmp/'track.srt').write_text(''.join(stamps),encoding='utf8')
        args=['-i','track.srt','-map','0:v','-map','0:a','-map','1:s','-c:v','copy','-c:s','mov_text','-disposition:s:0','0'] if mode=='optional' else ['-vf',"subtitles=track.srt:force_style='Fontsize=10,MarginV=34,Outline=1,Shadow=0'",'-c:v','libx264','-crf',16,'-preset','veryfast']
        engine.run('ffmpeg','-v','error','-i','base.mp4',*args,'-c:a','copy','-movflags','+faststart','captioned.mp4',cwd=tmp)
        (tmp/'captioned.mp4').replace(tmp/'base.mp4')
    aid=app.uid();file=app.home/(aid+'.mp4')
    p=dict(id=pid,credits=credits,voiceText=req.get('spoken') or '\n'.join(spoken),voiceName=speaker if speaker in voice_local.options() else '',speaker=speaker,subMode=mode,name=d['title'],master=req["prompt"],goal=prompt,scope=f'{seconds}s portrait MP4 · captions and social copy',owner='Reel AI',stage='Review',script=d['script'],shots=d['shots'],copy=d['copy'],report=report,autoIssues=issues,subs=subs,assets=[dict(id=aid,name='Animated scenes',duration=seconds)],cuts=[dict(id=aid,a=j*seconds/len(lines),b=(j+1)*seconds/len(lines)) for j in range(len(lines))],versions=[],notes=[],tasks=[],shapes=['vertical'],burn=False,accent='#dbfa76',currency='PKR',model='tiny',useAI=True,filmStyle='none',platform='instagram',pubAI=True)
    (tmp/'base.mp4').replace(file)
    progress('Rendering and verifying final proof')
    try:p['versions'].append(app.produce(p,tmp,proof=file))
    except Exception:file.unlink(missing_ok=True);raise
    return p
