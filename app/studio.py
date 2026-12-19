from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
import os
os.environ.update(HF_HUB_OFFLINE="1",HF_HUB_DISABLE_TELEMETRY="1",OLLAMA_NO_CLOUD="1")
import engine as e
import voice_local,social,master,publish,autopilot,film,extras,prompts
import crew, channels, uvicorn, threading, socket, json, os, re, secrets, tempfile, shutil, webbrowser, sys, zipfile, datetime, mimetypes
home=Path(os.environ.get('REEL_HOME',Path.home()/'ReelAgencyLocal')).resolve()
home.mkdir(parents=True,exist_ok=True)
import hashlib
progress={}
takes={}
key='/'+secrets.token_hex(24)+'/'
def uid():return secrets.token_hex(10)
def valid(x):
    if not re.fullmatch('[a-f0-9]{20}',x):raise ValueError('Invalid ID')
    return x
def save(path,data):
    tmp=home/uid()
    tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    tmp.replace(path)
def media(asset):return home/(valid(asset['id'])+'.mp4')
def ff(*args):e.run('ffmpeg','-nostdin','-v','error','-y',*args)
def assemble(p,tmp,shape):
    w,h=e.frame(shape,p)
    fps={'24':24,'25':25,'60':60}.get(str(p.get('fps')),30)
    scale=f'scale={w}:{h}:force_original_aspect_ratio='
    scale+=f'decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2' if p.get('fit') else f'increase,crop={w}:{h}'
    files=[]
    for i,cut in enumerate(p['cuts']):
        src=media(next(x for x in p['assets'] if x['id']==cut['id']))
        meta=e.probe(src);a,b=cut['a'],cut['b']
        if not 0<=a<b<=float(meta['format']['duration'])+.05:raise ValueError(f'Check cut {i+1}')
        audio=any(x['codec_type']=='audio' for x in meta['streams'])
        file=tmp/f'{i}.mkv'
        ff('-ss',a,'-i',src,*([] if audio else ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']),'-t',b-a,'-map','0:v:0','-map','0:a:0' if audio else '1:a:0','-vf',scale+f',setsar=1,fps={fps},format=yuv420p','-af','aresample=48000,apad','-ac',2,'-c:a','pcm_s16le','-c:v','libx264','-crf',16,'-preset','veryfast',file)
        files.append('file '+file.name)
    if not files:raise ValueError('Add at least one cut in Edit')
    (tmp/'list').write_text('\n'.join(files)+'\n')
    out=tmp/'mix.mkv'
    ff('-f','concat','-i',tmp/'list','-c','copy',out)
    if (tmp/'voice.wav').exists():
        voice=tmp/'narrated.mkv'
        ff('-i',out,'-i',tmp/'voice.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-af','apad','-shortest','-c:a','pcm_s16le',voice)
        return voice
    return out
def timing(t):
    n=round(t*1000)
    return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02},{n%1000:03}'
def produce(p,tmp,proof=None):
    vid=uid();dst=home/vid;dst.mkdir()
    try:
        if p.get('voiceEnabled'):
            cues=extras.voice(p,tmp,sys.modules[__name__])
            p['subs']='\n'.join(f'{a} {b} {s}' for a,b,s in cues)
        subtitles='';caps=[];length=sum(c['b']-c['a'] for c in p['cuts'])
        for line in p.get('subs','').splitlines():
            if not line.strip():continue
            a,b,s=line.split(maxsplit=2);a=float(a);b=min(float(b),length)
            if not 0<=a<b:raise ValueError('Check subtitle times')
            caps.append([a,b,s]);subtitles+=f'{len(caps)}\n{timing(a)} --> {timing(b)}\n{s}\n\n'
        shapes=p['shapes']
        if not shapes:raise ValueError('Choose at least one format')
        with zipfile.ZipFile(dst/'delivery.zip','w') as z:
            for shape in shapes:
                out=dst/(shape+'.mp4')
                if proof is not None:shutil.copyfile(proof,out)
                else:e.render(assemble(p,tmp,shape),dict(p,shape=shape,cuts=[],captions=caps if p.get('burn') else []),out)
                ff('-i',out,'-f','null','-')
                if abs(float(e.probe(out)['format']['duration'])-length)>max(.2,.05*len(p['cuts'])):raise ValueError('Unexpected runtime. Check cut points.')
                z.write(out,out.name)
                import subprocess
                try:
                    check=subprocess.run([sys.executable,'-X','utf8',str(Path(__file__).with_name('ffkit')/'scripts'/'check.py'),str(out)],capture_output=True,timeout=180)
                    z.writestr(shape+'-inspection.txt',check.stdout or b'Inspection unavailable')
                    if check.returncode:p.setdefault('autoIssues',[]).append('Check '+shape+' export inspection in delivery archive.')
                except Exception:p.setdefault('autoIssues',[]).append('Automated format inspection unavailable.')

                ff('-ss',min(length/2,1),'-i',out,'-frames:v',1,tmp/'cover.jpg')
                z.write(tmp/'cover.jpg',shape+'-cover.jpg')
            if p.get('credits'):z.writestr('sources.json',json.dumps(p['credits'],indent=2,ensure_ascii=False))
            if subtitles:z.writestr('captions.srt',subtitles)
            z.writestr('publishing.txt',p['name']+'\n\n'+p.get('copy',''))
        save(dst/'snapshot.json',{k:v for k,v in p.items() if k not in ('versions','notes')})
        channels.retire(p)
        return dict(proofHash=publish.sha(dst/"vertical.mp4") if "vertical" in shapes else "",id=vid,shapes=shapes,date=datetime.datetime.now().strftime('%d %b %Y · %H:%M'),approved=False)
    except Exception:
        shutil.rmtree(dst);raise
class App(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def reply(self,data,status=200,mime='application/json'):
        if isinstance(data,Path):
            size=data.stat().st_size;mime=mimetypes.guess_type(data.name)[0] or 'video/mp4'
        else:
            if not isinstance(data,bytes):data=json.dumps(data).encode()
            size=len(data)
        start=0;end=size-1
        r=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if r and isinstance(data,Path):
            start=int(r[1]);end=min(end,int(r[2] or end));status=206
            if start>end:return self.send_error(416)
        self.send_response(status)
        if status==206:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        self.send_header('Content-Type',mime);self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Cache-Control','no-store');self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Length',str(end-start+1));self.end_headers()
        if isinstance(data,Path):
            with data.open('rb') as f:
                f.seek(start)
                while start<=end:
                    b=f.read(min(1048576,end-start+1))
                    if not b:break
                    self.wfile.write(b);start+=len(b)
        else:self.wfile.write(data)
    def end_headers(self):
        self.send_header('Content-Security-Policy',"default-src 'self'; media-src 'self' blob:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
        super().end_headers()
    def do_GET(self):
        if self.path.startswith('/google-callback?'):
            try:social.callback(sys.modules[__name__],self.path)
            except Exception:return self.reply(b'Sign-in failed or expired. Return to Reel and retry.',400,'text/plain')
            return self.reply(b'Connected. Return to Reel and refresh accounts.',200,'text/plain')
        if self.path==key:return self.reply(Path(__file__).with_name('studio.html').read_bytes(),200,'text/html; charset=utf-8')
        if self.path.startswith(key):
            name=self.path[len(key):]
            if name=='demo.mp4':return self.reply(Path(__file__).with_name('demo.mp4'))
            if re.fullmatch(r'[a-f0-9]{20}(\.mp4|/((wide|square|vertical)\.mp4|delivery\.zip))',name) and (home/name).is_file():return self.reply(home/name)
        self.send_error(404)
    def do_POST(self):
        if not self.path.startswith(key) or self.headers.get('Origin')!=base or self.headers.get('X-Studio')!='1':return self.send_error(403)
        action=self.path[len(key):]
        try:
            n=int(self.headers['Content-Length'])
            with tempfile.TemporaryDirectory(dir=home) as d:
                tmp=Path(d)
                if action=='voiceConvert':
                    if not 0<n<=100000000:raise ValueError('Preview too large for conversion.')
                    raw=self.rfile.read(n);keyid=hashlib.sha256(raw).hexdigest()
                    if keyid not in takes:raise ValueError('Generate a new preview.')
                    if self.headers.get('X-Format')=='srt':return self.reply(takes[keyid],200,'application/x-subrip')
                    (tmp/'take.wav').write_bytes(raw)
                    ff('-i',tmp/'take.wav','-c:a','libmp3lame','-b:a','192k',tmp/'take.mp3')
                    return self.reply((tmp/'take.mp3').read_bytes(),200,'audio/mpeg')
                if action=='voiceRecord':
                    if not 0<n<=32000000:raise ValueError('Recording must be under 32 MB.')
                    from urllib.parse import unquote
                    sample=tmp/'sample'
                    sample.write_bytes(self.rfile.read(n))
                    q=dict(name=unquote(self.headers.get('X-Name','')),consent=self.headers.get('X-Consent')=='yes')
                    return self.reply(voice_local.save_profile(q,tmp,sample))
                if action=='upload':
                    src=tmp/'source';aid=uid()
                    with src.open('wb') as f:
                        while n>0:
                            b=self.rfile.read(min(n,1048576))
                            if not b:raise ValueError('Incomplete file')
                            f.write(b);n-=len(b)
                    meta=e.probe(src)
                    if not any(x['codec_type']=='video' for x in meta['streams']):raise ValueError('Choose a video')
                    out=tmp/'clip.mp4'
                    ff('-i',src,'-map','0:v:0','-map','0:a:0?','-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2','-c:v','libx264','-crf',16,'-preset','veryfast','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',out)
                    duration=float(e.probe(out)['format']['duration']);out.replace(home/(aid+'.mp4'))
                    return self.reply(dict(id=aid,duration=duration))
                if not 0<=n<=16000000:raise ValueError('Project data too large')
                p=json.loads(self.rfile.read(n))
                if action=='igSlides':
                    import igdesk
                    return self.reply(igdesk.slides(p['images']),200,'application/zip')
                if action in ('ig','igCatalog'):
                    import igdesk
                    return self.reply(igdesk.catalog() if action=='igCatalog' else igdesk.run(p))
                if action=='research':return self.reply(extras.report(p))
                if action=='social':return self.reply(social.control(sys.modules[__name__],p))
                if action=='publisher':return self.reply(publish.control(sys.modules[__name__],p))
                if action=='prompt':return self.reply(prompts.draft(p))
                if action in ('ytImport','highlight'):
                    import shorts
                    app=sys.modules[__name__]
                    return self.reply(shorts.fetch(app,tmp,p) if action=='ytImport' else shorts.highlight(app,p))
                if action=='voiceSave':return self.reply(voice_local.save_profile(p,tmp))
                if action=='voiceDelete':voice_local.delete(p['key']);return self.reply(True)
                if action=='voicePreview':
                    out,cues=voice_local.track(tmp,p)
                    raw=out.read_bytes()
                    captions=''.join(f'{j+1}\n{timing(a)} --> {timing(b)}\n{line}\n\n' for j,(a,b,line) in enumerate(cues))
                    with voice_local.lock:
                        if len(takes)>=12:takes.pop(next(iter(takes)))
                        takes[hashlib.sha256(raw).hexdigest()]=captions.encode()
                    return self.reply(raw,200,'audio/wav')
                if action=='config':return self.reply(dict(crew.setup(),media=__import__('auto_media').settings(),cloning=voice_local.available('pocket'),voices=voice_local.options(),prompts=prompts.spec(),styles=film.catalog,roles=[x[0] for x in crew.roles]))
                if action=='progress':return self.reply(progress.get(valid(p['id']),'Preparing local run'))
                if action in ('crew','automatic','master'):
                    pid=valid(p['id'])
                    if pid in progress:raise ValueError('Project already running')
                    try:
                        result=(master.run if action=='master' else autopilot.run if action=='automatic' else crew.automate)(p,tmp,sys.modules[__name__],lambda text:progress.update({pid:text}))
                        save(home/(pid+'.json'),result)
                        return self.reply(result)
                    finally:progress.pop(pid,None)
                if action=='channel':return self.reply(channels.operate(p))
                if action=='list':return self.reply([json.loads(f.read_text(encoding='utf8')) for f in sorted(home.glob('*.json'),key=lambda f:-f.stat().st_mtime)])
                if action=='save':save(home/(valid(p['id'])+'.json'),p);return self.reply(True)
                if action=='restore':return self.reply(json.loads((home/valid(p['id'])/'snapshot.json').read_text(encoding='utf8')))
                if action=='render':return self.reply(produce(p,tmp))
                if action=='listen':return self.reply(e.words(assemble(p,tmp,'wide'),p['model']))
                self.send_error(404)
        except Exception as ex:self.reply(str(ex) or 'Check project media',400)
if __name__=='__main__':
    import localmodel
    localmodel.start()
    channels.init(sys.modules[__name__])
    threading.Thread(target=channels.monitor,daemon=True).start()
    sock=socket.socket()
    sock.bind(('127.0.0.1',8816))
    runner=uvicorn.Server(uvicorn.Config(channels.portal,access_log=False,log_level='error',proxy_headers=False))
    threading.Thread(target=runner.run,kwargs={'sockets':[sock]},daemon=True).start()
    server=ThreadingHTTPServer(('127.0.0.1',0),App);base='http://127.0.0.1:'+str(server.server_port)
    threading.Thread(target=publish.monitor,args=(sys.modules[__name__],),daemon=True).start()
    print(base+key,flush=True)
    if '--quiet' not in sys.argv:webbrowser.open(base+key)
    server.serve_forever()
