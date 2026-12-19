from unittest.mock import patch,Mock
from pathlib import Path
import unittest,tempfile,time,zipfile,subprocess
import studio,channels,publish,extras,film,autopilot
class Scheduling(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.enterContext(patch.object(studio,'home',Path(temp.name)))
        channels.init(studio)
        self.vid=studio.uid()
        folder=studio.home/self.vid;folder.mkdir()
        (folder/'vertical.mp4').write_bytes(b'video')
        self.p=dict(id=studio.uid(),name='Demo',notes=[],versions=[dict(id=self.vid,shapes=['vertical'],approved='Client')],copy='Caption')
        self.save()
        self.acc=dict(account='123',username='demo',token='FAKE_SECRET')
        self.enterContext(patch.object(publish,'account',return_value=self.acc))
        self.req=dict(vid=self.vid,account='123',pid=self.p['id'],approved=True,kind='reel',caption='Caption')
    def save(self):studio.save(studio.home/(self.p['id']+'.json'),self.p)
    def job(self):return publish.records(studio)[0]
    def queue(self):publish.schedule(studio,self.req,self.acc)
    def test_approval(self):
        self.p['versions'][0]['approved']=False;self.save()
        with self.assertRaises(ValueError):self.queue()
        self.req.update(kind='images',approved=False)
        with self.assertRaises(ValueError):self.queue()
    def test_cancel(self):
        self.req['due']=time.time()+500;self.queue()
        with patch.object(publish,'request') as api:
            publish.handle(studio,self.job())
            self.assertEqual(self.job()['state'],'Queued')
            publish.control(studio,dict(op='cancel',pid=self.p['id'],id=self.job()['id']))
            publish.handle(studio,self.job())
            self.assertFalse(api.called)
    def test_caption_change(self):
        self.queue();self.p['copy']='New';self.save()
        with patch.object(publish,'request') as api:
            publish.handle(studio,self.job())
            self.assertFalse(api.called);self.assertEqual(self.job()['state'],'Stopped')
    def test_changes_before_publish(self):
        self.queue()
        def change(*a):
            self.p['notes']=[dict(id=self.vid,done=False)];self.save();return '50'
        with patch.object(publish,'prepare',side_effect=change),patch.object(publish,'request') as api:
            publish.handle(studio,self.job());self.assertFalse(api.called)
    def test_reel(self):
        self.queue()
        with patch.object(publish,'request',side_effect=[{'id':'40'},{'success':True},{'status_code':'FINISHED'},{'id':'222'}]) as api:
            publish.handle(studio,self.job());self.assertEqual(api.call_count,4)
            self.assertEqual(self.job()['media'],'222');self.assertNotIn('FAKE_SECRET',str(self.job()))
            with self.assertRaises(ValueError):self.queue()
    def test_uncertain(self):
        self.queue()
        with patch.object(publish,'prepare',return_value='11'),patch.object(publish,'request',side_effect=TimeoutError()) as api:
            publish.handle(studio,self.job());publish.handle(studio,self.job())
            self.assertEqual(self.job()['state'],'Verify on Instagram');self.assertEqual(api.call_count,1)
    def test_carousel(self):
        raw='https://example.org/a.jpg\nhttps://example.org/b.jpg'
        self.req.update(kind='images',raw=raw);self.p['igURLs']=raw;self.save();self.queue()
        done=dict(status_code='FINISHED')
        with patch.object(publish,'request',side_effect=[dict(id='10'),dict(id='11'),done,done,dict(id='12'),done,dict(id='13')]) as fn:
            publish.handle(studio,self.job());self.assertEqual(self.job()['state'],'Published')
            self.assertEqual(fn.call_args_list[4].kwargs['data']['children'],'10,11')
    def test_api(self):
        with patch.object(extras,'contact',return_value=Mock(text='Findings')) as fn:
            self.assertEqual(extras.report(dict(id='report_demo')),'Findings')
            self.assertTrue(fn.call_args.args[1].endswith('/api/report/report_demo/download'))
        with self.assertRaises(ValueError):extras.report(dict(id='../x'))
    def test_styles(self):
        self.assertEqual(len(film.catalog),99)
        for x in film.catalog:self.assertTrue(film.grade(dict(filmStyle=x['slug'])))
    def test_autofallback(self):
        self.p.update(cuts=[dict(id='demo',a=0,b=2)],useAI=True,shapes=['wide'],script='Opening')
        with patch('crew.setup',return_value={'ai':'local'}),patch('crew.think',side_effect=ValueError('invalid')),patch('igdesk.run',side_effect=ValueError('bad output')),patch.object(studio,'produce',return_value=dict(id=studio.uid())):
            result=autopilot.run(self.p,None,studio,lambda s:None)
            self.assertEqual(result['stage'],'Review');self.assertEqual(result['copy'],'Caption')
            self.assertTrue(result['autoIssues'])
if __name__=='__main__':unittest.main()
