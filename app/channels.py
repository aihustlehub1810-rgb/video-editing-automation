import os,json,secrets,hashlib,threading,time,datetime,re
from pathlib import Path
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,HTMLResponse
from crew import balance
import shutil,zipfile

lock=threading.RLock()
portal=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
def init(studio):
    global app,root
    app=studio
    root='http://127.0.0.1:8816'
def path(vid):return app.home/app.valid(vid)/'channel.json'
def load(vid):
    f=path(vid)
    return json.loads(f.read_text(encoding='utf8')) if f.exists() else {'comments':[]}
def store(vid,v):app.save(path(vid),v)
def active(c):return c.get('expires',0)>time.time()
def get(vid,token):
    if not re.fullmatch('[a-f0-9]{20}',vid):raise HTTPException(404)
    c=load(vid)
    if not active(c):raise HTTPException(404)
    for role in ('team','client'):
        if secrets.compare_digest(token.encode(),c[role].encode()):return c,role
    raise HTTPException(404)
def link(vid,c,role):return f'{root}/r/{vid}/{c[role]}'
@portal.middleware('http')
async def guards(req,call_next):
    response=await call_next(req)
    response.headers.update({'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY','X-Robots-Tag':'noindex','Content-Security-Policy':"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'"})
    return response
@portal.get('/r/{vid}/{token}',response_class=HTMLResponse)
def page(vid:str,token:str):
    get(vid,token)
    return Path(__file__).with_name('portal.html').read_text(encoding='utf8')
@portal.get('/r/{vid}/{token}/info')
def info(vid:str,token:str):
    c,role=get(vid,token)
    return dict(role=role,name=c['name'],shapes=c['shapes'],comments=[x for x in c['comments'] if x['role']==role],approval=c.get('approval'),released=c.get('released',False))
@portal.get('/r/{vid}/{token}/file/{name}')
def file(vid:str,token:str,name:str):
    c,role=get(vid,token)
    if name not in [s+'.mp4' for s in c['shapes']] and not (name=='delivery.zip' and c.get('released')):raise HTTPException(403)
    if name!='delivery.zip' and not c.get('released'):
        folder=path(vid).parent
        proof=folder/('proof-'+name)
        with lock:
            if not proof.exists():
                tmp=folder/('draft-'+name)
                app.ff('-i',folder/name,'-vf','scale=iw/2:ih/2:force_divisible_by=2:force_original_aspect_ratio=decrease,drawbox=x=0:y=ih-36:w=iw:h=36:color=black@0.5:t=fill,drawtext=text=REVIEW:fontcolor=white:fontsize=18:x=(w-text_w)/2:y=h-28','-c:v','libx264','-preset','veryfast','-c:a','aac','-movflags','+faststart',tmp)
                tmp.replace(proof)
        return FileResponse(proof)
    return FileResponse(path(vid).parent/name)
@portal.post('/r/{vid}/{token}/feedback')
async def feedback(vid:str,token:str,request:Request):
    if request.headers.get('origin')!=root or request.headers.get('x-review')!='1':raise HTTPException(403)
    total=bytearray()
    async for chunk in request.stream():
        total.extend(chunk)
        if len(total)>12000:raise HTTPException(413)
    d=json.loads(total)
    with lock:
        c,role=get(vid,token)
        author=str(d.get('name','')).strip()[:90]
        if not author:raise HTTPException(400)
        if d.get('approve'):
            if role!='client' or c.get('approval'):raise HTTPException(403)
            c['approval']=author+' · '+datetime.date.today().isoformat()
        else:
            text=str(d.get('text','')).strip()[:1500]
            if not text or len(c['comments'])>=500:raise HTTPException(400)
            c['auto']=False
            c['queue']=[]
            c['comments'].append(dict(role=role,time=round(max(0,min(86400,float(d.get('time',0)))),2),text=author+' · '+text,id=app.uid()))
        store(vid,c)
    return {'ok':True}
def retire(p):
    for v in p.get('versions',[]):
        with lock:
            c=load(v['id'])
            if active(c) or c.get('queue'):
                c.update(expires=0,auto=False,released=False,queue=[])
                store(v['id'],c)
def export(vid,c):
    for item in c.get('queue',[]):
        if item.get('done') or item['due']>time.time():continue
        folder=app.home/'Outbox';folder.mkdir(exist_ok=True)
        name=vid+'-'+item['platform']+'-'+item['id']+'.zip'
        partial=folder/(name+'.part')
        with zipfile.ZipFile(partial,'w') as z:
            shape=item['shape']
            z.write(path(vid).parent/(shape+'.mp4'),shape+'.mp4')
            z.writestr('post.txt',item['text'])
            with zipfile.ZipFile(path(vid).parent/'delivery.zip') as src:
                for member in (shape+'-cover.jpg','captions.srt'):
                    if member in src.namelist():z.writestr(member,src.read(member))
        partial.replace(folder/name)
        item['done']=name
def operate(payload):
    action=payload['op'];p=payload['project'];v=p['versions'][0];vid=app.valid(v['id'])
    with lock:
        c=load(vid)
        if action=='share':
            c.update(team=secrets.token_urlsafe(32),client=secrets.token_urlsafe(32),expires=int(time.time())+604800,name=p['name'],shapes=v['shapes'])
        if action=='revoke':c.update(expires=0,released=False,auto=False)
        if action=='stop':c['auto']=False
        if action=='arm':
            if not active(c) or c.get('released'):raise ValueError('Issue links for an unreleased version first')
            if not p.get('fees','').strip():raise ValueError('Enter billable services in Finance')
            if any(n['id']==vid and not n.get('done') for n in p['notes']):raise ValueError('Resolve notes first')
            done={n.get('external') for n in p['notes'] if n.get('done')}
            if any(n['id'] not in done for n in c['comments']):raise ValueError('Sync and resolve comments first')
            c.update(auto=True,project=app.valid(p['id']))
        if action in ('release','queue'):
            resolved={n.get('external') for n in p['notes'] if n.get('done')}
            if any(n['id'] not in resolved for n in c['comments']):raise ValueError('Sync and resolve incoming comments first')
            if not v.get('approved') or any(n['id']==vid and not n.get('done') for n in p['notes']):raise ValueError('Resolve notes and record approval first')
            if p.get('paidOnly') and (not p.get('fees','').strip() or balance(p)>0):raise ValueError('Record full payment in Finance first')
        if action=='release':
            if not active(c):raise ValueError('Issue review links first')
            c['released']=True
        if action=='queue':
            platform=p.get('platform','youtube')
            shape=p.get('postShape') or v['shapes'][0]
            if platform not in ('instagram','tiktok','youtube','linkedin','threads','x') or shape not in v['shapes']:raise ValueError('Check destination or format')
            when=p.get('schedule')
            due=datetime.datetime.fromisoformat(when).timestamp() if when else time.time()
            c.setdefault('queue',[]).append(dict(id=app.uid(),platform=platform,shape=shape,text=p.get('copy') or p['name'],due=due))
            export(vid,c)
        if action=='cancel':c['queue']=[x for x in c.get('queue',[]) if x.get('done')]
        store(vid,c)
        return dict(auto=c.get('auto'),links={k:link(vid,c,k) for k in ('team','client')} if active(c) else {},comments=c['comments'],approval=c.get('approval'),released=c.get('released'),queue=c.get('queue',[]))
def sweep():
    for f in app.home.glob('*/channel.json'):
        try:
            with lock:
                vid=f.parent.name;c=load(vid)
                if active(c) and c.get('auto') and c.get('approval'):
                    p=json.loads((app.home/(app.valid(c['project'])+'.json')).read_text(encoding='utf8'))
                    if p['versions'][0]['id']==vid and p.get('fees','').strip() and balance(p)<=0 and not any(n['id']==vid and not n.get('done') for n in p['notes']):
                        c.update(released=True,auto=False);store(vid,c)
                if any(not x.get('done') and x['due']<=time.time() for x in c.get('queue',[])):
                    export(vid,c);store(vid,c)
        except Exception as ex:print('Outbox retry pending:',ex,flush=True)
def monitor():
    while True:
        sweep();time.sleep(15)
