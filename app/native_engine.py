"""Run inference in a child process to isolate the editor from native audio runtimes."""
import os,sys,json,wave
from pathlib import Path
import numpy as np
import sherpa_onnx as sh
ROOT=Path(os.getenv('REEL_MODELS',Path(__file__).resolve().parent))
def load(key):
    if key=='pocket':
        base=ROOT/'sherpa-onnx-pocket-tts-int8-2026-01-26'
        parts='lm_flow.int8.onnx lm_main.int8.onnx encoder.onnx decoder.int8.onnx text_conditioner.onnx vocab.json token_scores.json'
        kwargs={'pocket':sh.OfflineTtsPocketModelConfig(*(str(base/f) for f in parts.split()))}
    else:
        ur=key=='urdu'
        base=ROOT/('vits-piper-ur_PK-fasih-medium' if ur else 'kokoro-en-v0_19')
        d=dict(tokens=str(base/'tokens.txt'),data_dir=str(base/'espeak-ng-data'))
        kwargs={'vits':sh.OfflineTtsVitsModelConfig(model=str(base/'ur_PK-fasih-medium.onnx'),**d)} if ur else {'kokoro':sh.OfflineTtsKokoroModelConfig(model=str(base/'model.onnx'),voices=str(base/'voices.bin'),**d)}
    return sh.OfflineTts(sh.OfflineTtsConfig(model=sh.OfflineTtsModelConfig(num_threads=3,**kwargs)))
def synth(job,folder):
    model=load(job['key'])
    for idx,line in enumerate(job['lines']):
        if job['key']=='pocket':
            with wave.open(job['ref'],'rb') as f:
                cfg=sh.GenerationConfig()
                cfg.reference_audio=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype('float32')/32768
                cfg.reference_sample_rate=f.getframerate()
                cfg.num_steps=5
            x=model.generate(line,config=cfg)
        else:x=model.generate(line,sid=job['sid'],speed=1.)
        data=np.asarray(x.samples,dtype='float32')
        if not len(data) or not np.isfinite(data).all() or np.max(abs(data))<.001:raise ValueError('No audible speech')
        with wave.open(str(folder/f'raw{idx}.wav'),'wb') as out:
            out.setparams((1,2,x.sample_rate,0,'NONE',''))
            out.writeframes((np.clip(data,-1,1)*32767).astype('<i2').tobytes())
if __name__=='__main__':
    p=Path(sys.argv[1])
    synth(json.loads(p.read_text(encoding='utf8')),p.parent)
