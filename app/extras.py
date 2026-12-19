"""Optional connections to separately installed apps on loopback only."""
import httpx,os,re
def contact(method,url,key='',**kwargs):
    headers={'Authorization':'Bearer '+key} if key else {}
    try:
        with httpx.Client(timeout=600,trust_env=False,follow_redirects=False) as c:
            r=c.request(method,url,headers=headers,**kwargs)
            r.raise_for_status()
            return r
    except Exception:raise ValueError('Local service unavailable or request rejected. Check its port, key and configuration.') from None
def report(d):
    if not re.fullmatch('[a-zA-Z0-9_-]{1,90}',d['id']):raise ValueError('Enter a MiroFish report ID')
    return contact('GET','http://127.0.0.1:5001/api/report/'+d['id']+'/download').text[:6000]
def voice(p,tmp,app):
    text=(p.get('voiceText') or p.get('script') or '').strip()
    if not 1<=len(text)<=4096 or p.get('mute'):raise ValueError('Provide narration of 1–4096 characters and disable Mute.')
    import voice_local
    f,cues=voice_local.track(tmp,dict(text=text,voice=p.get('voiceName') or voice_local.pick(text),speed=p.get('voiceSpeed',1),pitch=p.get('voicePitch',0),pause=p.get('voicePause',300)))
    if float(app.e.probe(f)['format']['duration'])>sum(x['b']-x['a'] for x in p['cuts'])+.05:raise ValueError('Narration exceeds the timeline. Shorten it or extend the edit.')
    return cues
