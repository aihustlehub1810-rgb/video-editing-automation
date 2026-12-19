import unittest, tempfile, json, os, zipfile
from pathlib import Path
from unittest.mock import patch
import studio,crew,channels,localmodel
from fastapi.testclient import TestClient
class Local(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(studio,'home',Path(temp.name)))
        channels.init(studio)
        self.vid=studio.uid()
        folder=studio.home/self.vid;folder.mkdir()
        (folder/'wide.mp4').write_bytes(b'demo')
        with zipfile.ZipFile(folder/'delivery.zip','w') as z:z.writestr('captions.srt','Test')
        self.p=dict(id=studio.uid(),name='Sample',fees='1|100|Editing',paid='0',notes=[],versions=[dict(id=self.vid,shapes=['wide'],approved=False)],cuts=[dict(id='a',a=0,b=1)],useAI=True,autoOrder=True)
    def op(self,x):return channels.operate(dict(project=self.p,op=x))
    def save(self):studio.save(studio.home/(self.p['id']+'.json'),self.p)
    def test_local_release(self):
        self.save()
        urls=self.op('share')['links']
        self.op('arm')
        with TestClient(channels.portal,base_url=channels.root) as c:
            kw=dict(headers={'origin':channels.root,'x-review':'1'},json={'name':'reviewer','approve':True})
            self.assertEqual(c.post(urls['team']+'/feedback',**kw).status_code,403)
            self.assertEqual(c.post(urls['client']+'/feedback',**kw).status_code,200)
            channels.sweep()
            self.assertEqual(c.get(urls['client']+'/file/delivery.zip').status_code,403)
            self.p['paid']='100';self.save();channels.sweep()
            self.assertEqual(c.get(urls['client']+'/file/delivery.zip').status_code,200)
            self.op('revoke')
            self.assertEqual(c.get(urls['client']).status_code,404)
    def test_queue(self):
        with self.assertRaises(ValueError):self.op('queue')
        self.p['versions'][0]['approved']='Reviewer'
        self.p['paidOnly']=True
        with self.assertRaises(ValueError):self.op('queue')
        self.p['paid']='100'
        self.p['schedule']='2099-01-01T10:00'
        self.assertNotIn('done',self.op('queue')['queue'][0])
        self.op('cancel');self.p['schedule']=''
        file=self.op('queue')['queue'][0]['done']
        with zipfile.ZipFile(studio.home/'Outbox'/file) as z:
            self.assertEqual(set(z.namelist()),{'wide.mp4','post.txt','captions.srt'})
    def test_no_fallback(self):
        with patch.object(crew,'available',return_value=False):
            with self.assertRaises(ValueError):crew.automate(self.p,None,studio)
    def test_bad_order(self):
        with patch.object(crew,'chat',return_value='{"order":[999]}'):
            with self.assertRaises(ValueError):crew.think('Editor','pick','order',{'clips':[{}]})
    def test_private_server(self):
        self.assertEqual(localmodel.HOST,'127.0.0.1:11487')
        self.assertEqual(localmodel.env()['OLLAMA_NO_CLOUD'],'1')
        self.assertEqual(os.environ['HF_HUB_OFFLINE'],'1')
if __name__=='__main__':unittest.main()
