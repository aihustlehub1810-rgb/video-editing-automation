import tempfile,unittest,types,json
from pathlib import Path
from unittest.mock import patch,Mock
import social,master,studio,publish,channels

class TestMaster(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        app=self.app=types.SimpleNamespace(home=Path(tmp.name),base='http://127.0.0.1:1234',valid=studio.valid,save=lambda f,p:f.write_text(json.dumps(p)))
        self.vid='a'*20;self.pid='b'*20
        d=app.home/self.vid;d.mkdir();self.file=d/'vertical.mp4';self.file.write_bytes(b'test')
        self.v=dict(approved=True,id=self.vid,shapes=['vertical'],proofHash=publish.sha(self.file))
        self.p=dict(name='Demo',copy='Approved caption',versions=[self.v],notes=[])
        self.q=dict(id=self.pid,vid=self.vid,copy=self.p['copy'],name='Demo',targets={'direct':'test'},confirm=True,op='submit')
        self.save()
        for target,kw in [(channels,dict(app=app)),(social,dict(credentials=lambda a,k:dict(account='test')))]:
            p=patch.multiple(target,create=True,**kw);p.start();self.addCleanup(p.stop)
    def save(self):self.app.save(self.app.home/(self.pid+'.json'),self.p)
    @patch('social.request')
    def test_no_approval(self,req):
        self.v['approved']=False;self.save()
        with self.assertRaises(ValueError):social.control(self.app,self.q)
        req.assert_not_called()
    @patch('social.request')
    def test_tamper(self,req):
        self.file.write_bytes(b'changed')
        with self.assertRaises(ValueError):social.control(self.app,self.q)
        req.assert_not_called()
    @patch('social.request')
    def test_caption(self,req):
        with self.assertRaises(ValueError):social.control(self.app,dict(self.q,copy='new'))
        req.assert_not_called()
    @patch('social.youtube',return_value='demo')
    def test_send_once(self,req):
        self.assertIn('demo',social.control(self.app,self.q))
        self.assertIn('Previously',social.control(self.app,self.q))
        self.assertEqual(req.call_count,1)
    def test_state(self):
        with self.assertRaises(KeyError):social.callback(self.app,'/?state=fake&code=no')
    def test_mock_google(self):
        with patch('social.request') as r,patch('social.channel',return_value='YT'),patch('social.google',return_value={'access_token':'test'}):
            r.return_value.headers={'Location':'https://www.googleapis.com/upload/test'}
            r.return_value.json.return_value=dict(id='video123',status=dict(privacyStatus='private'))
            msg=social.youtube({'account':'YT','client_id':'a','client_secret':'b','refresh_token':'c'},self.file,self.p,dict(kids=False,ai=True),'2030-01-01T10:00:00Z')
            self.assertIn('video123',msg);self.assertEqual(r.call_args_list[0].kwargs['json']['status']['privacyStatus'],'private')
    def test_planner(self):
        with patch('localmodel.available',return_value=True),patch('localmodel.chat',return_value=json.dumps(dict(line1='Try our tea.',line2='Join us.',line3='See you there.'))),patch('crew.think',side_effect=lambda r,j,k,d:[1,2,3] if k=='order' else 'Notes'):
            d,lines,duration,report,_=master.plan('12s tea tasting at North Studio. End with Book today.',lambda x:None)
            self.assertEqual(len(report),32);self.assertEqual(duration,12)
            self.assertEqual(lines[-1],'Book today');self.assertIn('North Studio',lines[1])
