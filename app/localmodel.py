"""Local-only Ollama connection. No provider keys or configurable remote endpoints."""
import os,shutil,subprocess,time,atexit
import httpx
MODEL=os.environ.get('REEL_MODEL','qwen2.5:1.5b')
if MODEL not in ('qwen2.5:0.5b','qwen2.5:1.5b','qwen2.5:7b','qwen2.5:14b'):raise ValueError('Select an allowed local Qwen2.5 model')
HOST='127.0.0.1:11487'
def env():
    e=os.environ.copy()
    e.update(OLLAMA_HOST=HOST,OLLAMA_NO_CLOUD='1',NO_PROXY='127.0.0.1,localhost',OLLAMA_CONTEXT_LENGTH='8192')
    return e
def call(path,data=None):
    with httpx.Client(base_url='http://'+HOST,trust_env=False,timeout=600 if data else 3,follow_redirects=False) as client:
        r=client.post(path,json=data) if data else client.get(path)
        r.raise_for_status()
        return r.json()
def available():
    try:return any(m['name']==MODEL and not m.get('remote_host') for m in call('/api/tags')['models'])
    except Exception:return False
def start():
    try:call('/api/tags');return
    except httpx.HTTPError:pass
    if not shutil.which('ollama'):
        print('Install Ollama and run setup to enable AI roles.',flush=True);return
    proc=subprocess.Popen(['ollama','serve'],env=env(),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    def stop():
        if proc.poll() is None:
            proc.terminate()
            try:proc.wait(5)
            except subprocess.TimeoutExpired:proc.kill()
    atexit.register(stop)
    for _ in range(100):
        try:call('/api/tags');return
        except httpx.HTTPError:time.sleep(.15)
    raise RuntimeError('Local Ollama server did not start on '+HOST)
def chat(messages,schema,limit=320):
    if not available():raise ValueError('Local Ollama model unavailable. Run setup first.')
    result=call('/api/chat',dict(model=MODEL,messages=messages,stream=False,format=schema,options=dict(temperature=0,num_ctx=8192,num_predict=limit)))
    return result['message']['content']
