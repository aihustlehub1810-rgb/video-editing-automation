"""Run only during setup. Runtime never downloads weights or installs packages."""
import sys,os,shutil,subprocess
from pathlib import Path
import localmodel
def main():
    if sys.version_info[:3]<(3,14,2) or sys.version_info[:2]!=(3,14):raise SystemExit('Use standard 64-bit Python 3.14.2 or a newer 3.14 patch.')
    if sys.maxsize<2**32:raise SystemExit('64-bit Python required')
    for binary in ['ollama','ffprobe','ffmpeg']:
        if not shutil.which(binary):raise SystemExit('Install '+binary+' on PATH first. Check README.md.')
    for option,items in [('-filters',['drawtext','ass','silencedetect']),('-encoders',['libx264','aac'])]:
        listing=subprocess.check_output(['ffmpeg','-hide_banner',option],text=True,errors='ignore')
        for item in items:
            if item not in listing:raise SystemExit('Install a full FFmpeg build with '+item)
    print('Loading local model server...',flush=True)
    localmodel.start()
    if not localmodel.available():
        subprocess.run(['ollama','pull',localmodel.MODEL],env=localmodel.env(),check=True)
    if not localmodel.available():raise SystemExit('Ollama model not found')
    name='base' if '--base' in sys.argv else 'tiny'
    print('Preparing local speech model:',name,flush=True)
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    from faster_whisper import WhisperModel
    try:WhisperModel(name,device='cpu',compute_type='int8',local_files_only=True)
    except Exception:WhisperModel(name,device='cpu',compute_type='int8')
    print('Ready for offline use.',flush=True)
if __name__=='__main__':main()
