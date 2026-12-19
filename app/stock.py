"""Optional keyless search. Only approved media hosts and permissive license labels."""
import json,re,hashlib,html
from urllib.parse import urlsplit
import httpx,engine
def plain(t):
    return html.unescape(re.sub('<[^>]*>','',t or '')).strip()[:250]
def search(client,q):
    try:
        r=client.get('https://commons.wikimedia.org/w/api.php',params=dict(action='query',format='json',generator='search',gsrsearch=q+' filetype:video',gsrnamespace=6,gsrlimit=10,prop='imageinfo',iiprop='url|extmetadata|size'))
        r.raise_for_status()
        for page in r.json()['query']['pages'].values():
            m=page['imageinfo'][0];meta=m['extmetadata']
            if m['size']>75000000 or m['width']<720:continue
            yield dict(url=m['url'],title=page['title'],author=plain(meta.get('Artist',{}).get('value')),license=plain(meta['LicenseShortName']['value']),source=m['descriptionurl'],kind='video')
    except (httpx.HTTPError,ValueError,KeyError,IndexError,TypeError):pass
    try:
        r=client.get('https://api.openverse.org/v1/images/',params=dict(q=q,license='cc0,pdm',page_size=15))
        r.raise_for_status()
        for m in r.json()['results']:
            if (m.get('width') or 0)<900:continue
            yield dict(url=m['url'],title=plain(m.get('title')),author=plain(m.get('creator')),source=m.get('foreign_landing_url'),license=m['license'],kind='photo')
    except (httpx.HTTPError,ValueError,KeyError,TypeError):pass
def allowed(item):
    u=urlsplit(item['url'])
    return (u.scheme=='https' and u.netloc in ('upload.wikimedia.org','live.staticflickr.com','images.metmuseum.org','images-assets.nasa.gov') and re.fullmatch('cc0|pdm|public domain|cc0 1.0',item['license'],re.I))
def collect(home,q,limit):
    folder=home/'Stock';folder.mkdir(exist_ok=True)
    clips=[];credits=[]
    with httpx.Client(timeout=12,trust_env=False,follow_redirects=False,headers={'User-Agent':'ReelLocal/2.0 (local video editor; manual stock query)'}) as client:
        attempts=0
        for item in search(client,q):
            if not allowed(item):continue
            url=item['url'];key=hashlib.sha256(url.encode()).hexdigest()
            out=folder/(key+'.mp4')
            if out in clips:continue
            attempts+=1
            if attempts>7:break
            try:
                if not out.exists():
                    import tempfile,subprocess
                    with tempfile.TemporaryDirectory(dir=folder) as work:
                        from pathlib import Path
                        inp=Path(work)/'original'
                        with client.stream('GET',url) as r,inp.open('wb') as f:
                            r.raise_for_status()
                            for part in r.iter_bytes(65536):
                                if f.tell()+len(part)>75000000:raise ValueError()
                                f.write(part)
                        with inp.open('rb') as f:magic=f.read(16)
                        if not (magic.startswith((b'\xff\xd8\xff',b'\x89PNG',b'\x1aE\xdf\xa3',b'OggS')) or magic[4:8]==b'ftyp'):continue
                        args=['-loop','1'] if item['kind']=='photo' else []
                        subprocess.run(['ffmpeg','-nostdin','-v','error','-protocol_whitelist','file',*args,'-i','original','-an','-vf','scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1','-t','6','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','clip.mp4'],cwd=work,check=True,timeout=60)
                        (Path(work)/'clip.mp4').replace(out)
                item.update(query=q,cache=out.name)
                out.with_suffix('.json').write_text(json.dumps(item,ensure_ascii=False),encoding='utf8')
                clips.append(out);credits.append(item)
                if len(clips)>=limit:break
            except Exception:continue
    return clips,credits
