import os,subprocess,time,json
import localmodel as m
def main():
    m.start()
    if not m.available():
        subprocess.run(['ollama','pull',m.MODEL],env=m.env(),check=True)
    if not m.available():raise RuntimeError('Model missing after download')
    start=time.monotonic()
    schema={'type':'object','properties':{'ready':{'type':'boolean'}},'required':['ready'],'additionalProperties':False}
    response=m.call('/api/chat',dict(model=m.MODEL,messages=[dict(role='user',content='Return a JSON object with ready equal to true.')],format=schema,stream=False,options=dict(temperature=0,num_ctx=8192,num_predict=40)))
    data=response['message']['content']
    rate=response.get('eval_count',0)*1e9/max(1,response.get('eval_duration',0))
    if rate:
        print('Short generation test: %.1f tokens/s'%rate,flush=True)
        if rate<3 and m.MODEL!='qwen2.5:0.5b':raise RuntimeError('Too slow for interactive work')
    if json.loads(data).get('ready') is not True:raise ValueError('Unexpected inference result')
    print('Local structured inference passed in %.1f seconds'%(time.monotonic()-start),flush=True)
if __name__=='__main__':main()
