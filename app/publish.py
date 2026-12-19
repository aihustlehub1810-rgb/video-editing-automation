"""Persistent Instagram queue. Only explicit scheduling creates an authorization."""
import json,re,os,ctypes,time,hashlib,threading,datetime,ipaddress
from urllib.parse import urlsplit
from pathlib import Path
import httpx
import channels
from crew import balance
lock=threading.RLock()
version='v27.0'
graph='https://graph.facebook.com/'+version
def protect(data,encrypt=True):
    if os.name!='nt':raise ValueError('Saved credentials require Windows DPAPI.')
    class Blob(ctypes.Structure):
        _fields_=[('n',ctypes.c_uint32),('data',ctypes.c_void_p)]
    buf=ctypes.create_string_buffer(data);src=Blob(len(data),ctypes.addressof(buf));out=Blob()
    fn=ctypes.windll.crypt32.CryptProtectData if encrypt else ctypes.windll.crypt32.CryptUnprotectData
    if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):raise ValueError('Windows could not access this credential. Reconnect the Page.')
    try:return ctypes.string_at(out.data,out.n)
    finally:ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(out.data))
def folder(app):
    d=app.home/'InstagramQueue';d.mkdir(exist_ok=True);return d
def read(f):return json.loads(f.read_text(encoding='utf8'))
def account(app):
    f=folder(app)/'page.bin'
    return json.loads(protect(f.read_bytes(),False)) if f.exists() else {}
def ident(s):
    if not re.fullmatch(r'\d{1,40}',str(s)):raise ValueError('Meta returned an invalid identifier.')
    return str(s)
def request(method,url,token,**kw):
    if not token:raise ValueError('Connect a Page first.')
    headers=kw.pop('headers',{})
    headers['Authorization']=('OAuth ' if url.startswith('https://rupload.facebook.com/') else 'Bearer ')+token
    try:
        with httpx.Client(timeout=300,trust_env=False,follow_redirects=False) as cl:
            r=cl.request(method,url,headers=headers,**kw)
            data=r.json()
    except Exception:raise ValueError('Meta connection interrupted. Check the account before retrying.') from None
    if not r.is_success or 'error' in data or data.get('success') is False:
        code=data.get('error',{}).get('code',r.status_code) if isinstance(data.get('error',{}),dict) else r.status_code
        raise ValueError(f'Meta error {code}. Check permissions, token, media and account status.')
    return data
def connect(app,token):
    data=request('GET',graph+'/me',token,params={'fields':'instagram_business_account{id,username}'})
    ig=data.get('instagram_business_account')
    if not ig:raise ValueError('No Instagram professional account linked to this Facebook Page.')
    record=dict(token=token,account=ident(ig['id']),username=ig['username'])
    f=folder(app)/'page.bin'
    tmp=f.with_suffix('.tmp');tmp.write_bytes(protect(json.dumps(record).encode()));tmp.replace(f)
    return record
def valid_urls(urls):
    if not 1<=len(urls)<=20:raise ValueError('Use 1 to 20 public JPEG URLs.')
    for url in urls:
        u=urlsplit(url)
        if u.scheme!='https' or not u.hostname or '.' not in u.hostname or u.username or u.password or u.fragment or u.hostname.endswith('.local'):raise ValueError('Public HTTPS image URLs only.')
        try:addr=ipaddress.ip_address(u.hostname)
        except ValueError:continue
        if not addr.is_global:raise ValueError('Use publicly hosted images.')
def current(app,pid):return read(app.home/(app.valid(pid)+'.json'))
def approved(p,vid):
    if not p.get('versions') or p['versions'][0]['id']!=vid or not p['versions'][0].get('approved'):raise ValueError('Approve the latest Reel in Review first.')
    if 'vertical' not in p['versions'][0]['shapes']:raise ValueError('Render a portrait version first.')
    done={n.get('external') for n in p.get('notes',[]) if n.get('done')}
    if any(x['id']==vid and not x.get('done') for x in p['notes']) or any(x['id'] not in done for x in channels.load(vid)['comments']):raise ValueError('Sync and resolve all review notes first.')
    if p.get('paidOnly') and (not p.get('fees','').strip() or balance(p)>0):raise ValueError('Payment gate is active.')
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ensure(app,j):
    acc=account(app)
    if acc.get('account')!=j['account']:raise ValueError('Connected account changed.')
    p=current(app,j['pid'])
    if (p.get('copy') or '')!=j['caption']:raise ValueError('Caption changed. Approve a new schedule.')
    if j['kind']=='reel':
        approved(p,j['vid'])
        if sha(app.home/app.valid(j['vid'])/'vertical.mp4')!=j['hash']:raise ValueError('Video changed. Review again.')
    elif p.get('igURLs','').strip()!=j['raw']:raise ValueError('Image list changed. Review again.')
    return acc
def records(app):
    return [read(f) for f in folder(app).glob('*.json')]
def store(app,j):app.save(folder(app)/(app.valid(j['id'])+'.json'),j)
def schedule(app,payload,acc):
    if not acc or acc.get('account')!=payload.get('account') or payload.get('approved') is not True:raise ValueError('Connect the account and confirm the exact post first.')
    p=current(app,payload['pid'])
    caption=p.get('copy') or ''
    if len(caption)>2200 or caption!=payload['caption']:raise ValueError('Check caption length and save again.')
    due=float(payload['due']) if payload.get('due') else time.time()
    if not time.time()-60<=due<=time.time()+366*86400:raise ValueError('Choose a future time within one year.')
    kind=payload['kind']
    j=dict(pid=p['id'],id=app.uid(),account=acc['account'],username=acc['username'],kind=kind,caption=caption,due=due,state='Queued',created=time.time(),ai=bool(payload.get('ai')))
    if kind=='reel':
        vid=app.valid(payload['vid']);approved(p,vid)
        j['vid']=vid;j['hash']=sha(app.home/vid/'vertical.mp4')
    elif kind=='images':
        raw=p.get('igURLs','').strip()
        if raw!=payload.get('raw'):raise ValueError('Image list changed.')
        j['raw']=raw;j['urls']=[x.strip() for x in raw.splitlines() if x.strip()]
        valid_urls(j['urls']);j['hash']=hashlib.sha256(raw.encode()).hexdigest()
    else:raise ValueError('Invalid format')
    if any(old['account']==j['account'] and old['hash']==j['hash'] and old['state'] not in ('Cancelled','Stopped','Missed') for old in records(app)):raise ValueError('This media is already queued, submitted or published. Check the queue.')
    store(app,j)
def control(app,d):
    with lock:
        op=d['op']
        if op=='disconnect':
            (folder(app)/'page.bin').unlink(missing_ok=True)
            for j in records(app):
                if j['state'] in ('Queued','Processing'):j['state']='Cancelled';store(app,j)
        if op=='connect':connect(app,d['token'].strip())
        acc=account(app)
        if op=='schedule':schedule(app,d,acc)
        if op=='cancel':
            j=read(folder(app)/(app.valid(d['id'])+'.json'))
            if j['state'] not in ('Queued','Processing'):raise ValueError('Cannot cancel after the final request.')
            j['state']='Cancelled';store(app,j)
        jobs=sorted(records(app),key=lambda x:-x['created'])
        return dict(username=acc.get('username'),account=acc.get('account'),jobs=[{k:x.get(k) for k in ('id','username','due','kind','state','reason','media','caption')} for x in jobs if x['pid']==d['pid']])
def ready(token,ids):
    for attempt in range(6):
        done=True
        for x in ids:
            status=request('GET',graph+'/'+ident(x),token,params={'fields':'status_code'}).get('status_code')
            if status in ('ERROR','EXPIRED','PUBLISHED'):raise ValueError('Container unavailable. Check Meta before retrying.')
            if status!='FINISHED':done=False
        if done:return
        if attempt<5:time.sleep(60)
    raise ValueError('Meta processing timed out. No final publish request sent.')
def prepare(j,token):
    endpoint=graph+'/'+ident(j['account'])+'/media'
    def create(fields):return ident(request('POST',endpoint,token,data=fields)['id'])
    fields={'caption':j['caption']}
    if j['ai']:fields['is_ai_generated']='true'
    if j['kind']=='reel':
        cid=create(dict(fields,media_type='REELS',upload_type='resumable',share_to_feed='true'))
        f=j['path']
        with f.open('rb') as stream:
            size=str(f.stat().st_size)
            request('POST','https://rupload.facebook.com/ig-api-upload/'+version+'/'+cid,token,headers={'offset':'0','file_size':size,'Content-Length':size,'Content-Type':'application/octet-stream'},content=stream)
    elif len(j['urls'])==1:cid=create(dict(fields,image_url=j['urls'][0]))
    else:
        ids=[create({'image_url':u,'is_carousel_item':'true'}) for u in j['urls']]
        ready(token,ids)
        cid=create(dict(fields,media_type='CAROUSEL',children=','.join(ids)))
    ready(token,[cid]);return cid
def handle(app,job):
    path=folder(app)/(job['id']+'.json')
    try:
        with lock:
            j=read(path)
            if j['state']!='Queued' or j['due']>time.time():return
            if time.time()-j['due']>900:j['state']='Missed';store(app,j);return
            acc=ensure(app,j);j['state']='Processing';store(app,j)
        work=dict(j)
        if j['kind']=='reel':work['path']=app.home/j['vid']/'vertical.mp4'
        cid=prepare(work,acc['token'])
        with lock:
            j=read(path)
            if j['state']!='Processing':return
            acc=ensure(app,j)
            j.update(state='Submitting',container=cid);store(app,j)
        data=request('POST',graph+'/'+ident(j['account'])+'/media_publish',acc['token'],data={'creation_id':cid})
        with lock:
            j.update(state='Published',media=ident(data['id']));store(app,j)
    except Exception as exc:
        with lock:
            j=read(path)
            if j['state']=='Cancelled':return
            j['state']='Verify on Instagram' if j['state']=='Submitting' else 'Stopped'
            j['reason']=str(exc)[:200] if isinstance(exc,ValueError) and not isinstance(exc,json.JSONDecodeError) else 'Check account and media.'
            store(app,j)
def monitor(app):
    with lock:
        for j in records(app):
            if j['state'] in ('Processing','Submitting'):
                j['state']='Stopped' if j['state']=='Processing' else 'Verify on Instagram';store(app,j)
    while True:
        try:
            for j in sorted(records(app),key=lambda x:x['due']):
                if j['state']=='Queued' and j['due']<=time.time():handle(app,j)
        except Exception:print('Instagram queue unavailable. Check local files.',flush=True)
        time.sleep(10)
