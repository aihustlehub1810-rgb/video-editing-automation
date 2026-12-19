from pathlib import Path
import os,json,runpy
root=Path(__file__).resolve().parent
os.chdir(root)
s=json.loads((root/'system.json').read_text(encoding='utf8'))
os.environ.update(REEL_MODEL=s['model'],OLLAMA_NO_CLOUD='1',HF_HUB_OFFLINE='1',PATH=os.pathsep.join(s['paths']+[os.environ['PATH']]))
print('Reel Local |',s['model'],'| Close with Ctrl+C after saving.',flush=True)
runpy.run_path(str(root/'studio.py'),run_name='__main__')
