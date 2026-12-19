"""Authorized single-video imports and transcript-driven highlight boundaries."""
import sys,subprocess,re
from urllib.parse import urlsplit,parse_qs
import engine,crew
def video_id(raw):
    u=urlsplit(raw.strip())
    if u.scheme!='https' or u.hostname not in ('youtube.com','www.youtube.com','m.youtube.com','youtu.be'):raise ValueError('Use an HTTPS YouTube video link.')
    v=u.path.strip('/') if u.hostname=='youtu.be' else u.path.split('/')[2] if u.path.startswith(('/shorts/','/embed/')) else parse_qs(u.query).get('v',[''])[0]
    if not re.fullmatch('[A-Za-z0-9_-]{11}',v):raise ValueError('Invalid video ID.')
    return v
def fetch(app,tmp,q):
    if q.get('rights') is not True:raise ValueError('Confirm download rights first.')
    vid=video_id(q['url'])
    out=tmp/'input.mp4'
    run=subprocess.run([sys.executable,'-m','yt_dlp','--ignore-config','--no-playlist','--no-cache-dir','--max-filesize','1500M','-f','best[ext=mp4][height<=1080]/bestvideo[ext=mp4][height<=1080]+bestaudio[ext=m4a]','--merge-output-format','mp4','-o',str(out),'https://www.youtube.com/watch?v='+vid],capture_output=True,timeout=900)
    if run.returncode or not out.exists():raise ValueError('Download unavailable. Import an authorized local file instead.')
    meta=engine.probe(out)
    if not any(x['codec_type']=='video' for x in meta['streams']):raise ValueError('Video stream missing.')
    uid=app.uid()
    out.replace(app.home/(uid+'.mp4'))
    return dict(id=uid,name=vid,duration=float(meta['format']['duration']))
def highlight(app,q):
    f=app.home/(app.valid(q['id'])+'.mp4')
    length=float(engine.probe(f)['format']['duration'])
    cues=engine.words(f,'tiny')
    if not cues:raise ValueError('No speech detected in this clip.')
    groups=[];i=0
    while i<len(cues):
        start=cues[i][0];j=i
        while j+1<len(cues) and cues[j+1][1]-start<=42:j+=1
        text=' '.join(x[2] for x in cues[i:j+1])
        groups.append(dict(a=max(0,start-.12),b=min(length,cues[j][1]+.15),speech=text[:175]))
        i=j+1
    groups=sorted(groups,key=lambda c:(int(c['b']-c['a']>=12),c['speech'].count('?')+c['speech'].count('!'),len(c['speech'])),reverse=True)[:16]
    try:
        order=crew.think('Shorts editor','Select the single most engaging self-contained segment. Return its 1-based index in a one-item array.','order',dict(clips=groups))
        clip=groups[order[0]-1]
    except Exception:clip=groups[0]
    return dict(id=q['id'],a=clip['a'],b=clip['b'])
