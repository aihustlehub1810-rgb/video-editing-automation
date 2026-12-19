"""Opt-in external connections. No account passwords or model-triggered uploads."""
import base64,datetime,hashlib,json,secrets,threading,time
from urllib.parse import urlencode,parse_qs,urlsplit,quote
import httpx,publish

lock=threading.RLock()
pending={}
def private(app):
    d=app.home/'Connections';d.mkdir(exist_ok=True);return d

def write(app,name,value):
    f=private(app)/(name+'.bin')
    t=f.with_suffix('.tmp')
    t.write_bytes(publish.protect(json.dumps(value).encode()))
    t.replace(f)

def credentials(app,name):
    f=private(app)/(name+'.bin')
    return json.loads(publish.protect(f.read_bytes(),False)) if f.exists() else {}

def request(method,url,**kw):
    try:
        response=httpx.request(method,url,trust_env=False,timeout=240,follow_redirects=False,**kw)
        response.raise_for_status()
        return response
    except httpx.HTTPError:raise ValueError('Provider request failed. Check permissions and provider history before retrying.') from None

def google(**data):
    return request('POST','https://oauth2.googleapis.com/token',data=data).json()

def channel(token):
    data=request('GET','https://www.googleapis.com/youtube/v3/channels?part=snippet&mine=true',headers={'Authorization':'Bearer '+token}).json()['items']
    if len(data)!=1:raise ValueError('Select a single YouTube channel.')
    return data[0]['snippet']['title']+' ('+data[0]['id']+')'

def authorize(app,client):
    info=client['installed']
    state=secrets.token_urlsafe(32);verifier=secrets.token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    conf=dict(client_id=info['client_id'],client_secret=info['client_secret'])
    redirect=app.base+'/google-callback'
    pending.clear();pending[state]=(time.monotonic()+600,conf,redirect,verifier)
    return dict(url='https://accounts.google.com/o/oauth2/v2/auth?'+urlencode(dict(client_id=conf['client_id'],redirect_uri=redirect,response_type='code',state=state,scope='https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly',access_type='offline',prompt='consent',code_challenge=challenge,code_challenge_method='S256')))

def callback(app,path):
    q=parse_qs(urlsplit(path).query)
    with lock:
        expiry,conf,redirect,verifier=pending.pop(q['state'][0])
        if time.monotonic()>expiry:raise ValueError('Expired')
        res=google(**conf,redirect_uri=redirect,code=q['code'][0],code_verifier=verifier,grant_type='authorization_code')
        write(app,'google',dict(**conf,refresh_token=res['refresh_token'],account=channel(res['access_token'])))

def when(raw):
    if not raw:return ''
    dt=datetime.datetime.fromisoformat(raw)
    if not dt.tzinfo or dt.timestamp()<time.time()+60:raise ValueError('Choose a time at least one minute ahead.')
    return dt.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')

def youtube(c,file,p,q,due):
    token=google(**{k:c[k] for k in ('client_id','client_secret','refresh_token')},grant_type='refresh_token')['access_token']
    if channel(token)!=c['account']:raise ValueError('YouTube identity changed.')
    status=dict(privacyStatus='private' if due else 'public',selfDeclaredMadeForKids=q['kids'],containsSyntheticMedia=q['ai'])
    if due:status['publishAt']=due
    meta=dict(snippet=dict(title=p['name'],description=p['copy']),status=status)
    r=request('POST','https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status',headers={'Authorization':'Bearer '+token,'X-Upload-Content-Type':'video/mp4'},json=meta)
    url=r.headers['Location']
    if urlsplit(url).hostname!='www.googleapis.com' or not url.startswith('https://'):raise ValueError('Unexpected upload location.')
    with file.open('rb') as f:
        out=request('PUT',url,content=f,headers={'Content-Length':str(file.stat().st_size),'Content-Type':'video/mp4'}).json()
    return 'YouTube '+out['id']+' · '+out['status']['privacyStatus']+' · verify in Studio'

def control(app,q):
    with lock:
        op=q['op']
        if op=='google':return authorize(app,q['client'])
        if op=='forget':
            if q['provider'] !='google':raise ValueError('Unknown provider')
            pending.clear();(private(app)/(q['provider']+'.bin')).unlink(missing_ok=True)
            return {}
        g=credentials(app,'google')
        accounts={'direct':g['account']} if g else {}
        if op=='status':return dict(accounts=accounts)
        if op!='submit' or q.get('confirm') is not True:raise ValueError('Final approval required.')
        targets=list(q['targets'])
        if not targets or any(k not in accounts or accounts[k]!=q['targets'][k] for k in targets):raise ValueError('Refresh and select accounts again.')
        p=publish.current(app,q['id']);vid=app.valid(q['vid']);publish.approved(p,vid)
        if p['copy']!=q['copy'] or p['name']!=q['name'] or not p['copy'].strip():raise ValueError('Refresh and review the caption.')
        file=app.home/vid/'vertical.mp4'
        if p['versions'][0].get('proofHash')!=publish.sha(file):raise ValueError('Review the latest video again before posting.')
        due=when(q.get('due'));results=[]
        for group in [targets]:
            if not group:continue
            records=[private(app)/(vid+'-'+k+'.json') for k in group]
            if any(r.exists() for r in records):
                results.append('Previously attempted. Check provider before posting a new version.');continue
            for k,r in zip(group,records):app.save(r,dict(account=accounts[k],due=due,state='Attempted'))
            try:
                state=youtube(g,file,p,q,due)
            except Exception:state='Unconfirmed · check provider history before creating a new version'
            for k,r in zip(group,records):app.save(r,dict(account=accounts[k],due=due,state=state))
            results.append(state)
        return ' / '.join(results)
