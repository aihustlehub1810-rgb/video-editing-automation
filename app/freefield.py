"""Submit the two fixed Freefield graphs to a local ComfyUI installation."""
import json,secrets,time,subprocess
from pathlib import Path
import httpx

def graph(mode,text,seconds):
    if mode=='wan':return wan(text,seconds)
    if mode not in ('image','video'):raise ValueError('Unknown workflow')
    video=mode in ('video','wan')
    src=Path(__file__).with_name('localflows')/('video-workflow.api.json' if video else 'workflow.api.json')
    g=json.loads(src.read_text(encoding='utf8'))
    if video:
        g['405:376']['inputs']['value']=text
        g['405:362']['inputs']['value']=max(2,min(10,round(seconds)))
        g['409']['inputs']['aspect_ratio']='9:16 (Portrait Widescreen)'
        g['405:383']['inputs']['value']=False
        for k in ['405:338','405:339']:g[k]['inputs']['noise_seed']=secrets.randbits(48)
    else:
        g['57:27']['inputs']['text']=text
        g['57:13']['inputs'].update(width=720,height=1280)
        g['57:3']['inputs']['seed']=secrets.randbits(48)
    return g

def generate(tmp,mode,prompt,lines,seconds,progress):
    import auto_media
    config=auto_media.settings()
    port=8188
    if config.get('directory'):
        progress('Starting private ComfyUI')
        auto_media.ensure(config)
        port=18188
    clips=[]
    with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False,timeout=90,follow_redirects=False) as client:
        for j,line in enumerate(lines):
            progress(f'Freefield · local {mode} {j+1}/{len(lines)}')
            body=graph(mode,prompt+'\nScene: '+line+'\nCinematic vertical composition. No lettering.',seconds/len(lines))
            r=client.post('/prompt',json={'prompt':body});r.raise_for_status()
            pid=r.json()['prompt_id']
            for _ in range(1800):
                job=client.get('/history/'+pid).json().get(pid)
                if job:break
                time.sleep(1)
            if not job or job.get('status',{}).get('status_str')=='error':raise ValueError('Check ComfyUI queue and installed model files.')
            out=job['outputs']['75' if mode in ('video','wan') else '9']
            obj=(out.get('videos') or out.get('images') or out.get('gifs'))[0]
            params={k:obj[k] for k in ('filename','subfolder','type')}
            if params['type']!='output':raise ValueError('Unexpected local output')
            inp=tmp/('plate-input.mp4' if mode in ('video','wan') else 'plate-input.png')
            with client.stream('GET','/view',params=params) as response,inp.open('wb') as f:
                response.raise_for_status()
                for chunk in response.iter_bytes(65536):
                    if f.tell()+len(chunk)>500000000:raise ValueError('Clip too large')
                    f.write(chunk)
            if mode in ('video','wan'):
                dst=tmp/f'generated-{j}.mp4';inp.replace(dst)
            else:
                dst=tmp/f'generated-{j}.mp4'
                subprocess.run(['ffmpeg','-nostdin','-v','error','-loop','1','-i',str(inp),'-t',str(seconds/len(lines)),'-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast',str(dst)],check=True)
            clips.append(dst)
    return clips

def wan(text,seconds):
    def node(kind,**inputs):return dict(class_type=kind,inputs=inputs)
    return {
      '1':node('UNETLoader',unet_name='wan2.1_t2v_1.3B_fp16.safetensors',weight_dtype='default'),
      '2':node('CLIPLoader',clip_name='umt5_xxl_fp8_e4m3fn_scaled.safetensors',type='wan',device='default'),
      '3':node('VAELoader',vae_name='wan_2.1_vae.safetensors'),
      '4':node('CLIPTextEncode',clip=['2',0],text=text),
      '5':node('CLIPTextEncode',clip=['2',0],text='blurred, watermark, titles, artifacts, still frame, distortion'),
      '6':node('EmptyHunyuanLatentVideo',width=480,height=832,length=16*min(5,max(2,round(seconds)))+1,batch_size=1),
      '7':node('ModelSamplingSD3',model=['1',0],shift=8.0),
      '8':node('KSampler',model=['7',0],positive=['4',0],negative=['5',0],latent_image=['6',0],seed=secrets.randbits(48),steps=20,cfg=6.0,sampler_name='uni_pc',scheduler='simple',denoise=1.0),
      '9':node('VAEDecode',samples=['8',0],vae=['3',0]),
      '10':node('CreateVideo',images=['9',0],fps=16.0),
      '75':node('SaveVideo',video=['10',0],filename_prefix='reel/wan',format='mp4',codec='h264')}
