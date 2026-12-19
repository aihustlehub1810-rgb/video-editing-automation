from unittest import TestCase
from unittest.mock import patch
import prompts,json
class Drafts(TestCase):
    def run_case(self,scope,target,reply,cmd='A simple campaign',current=None):
        with patch.object(prompts.localmodel,'available',return_value=True),patch.object(prompts.localmodel,'chat',return_value=json.dumps(reply)) as fn:
            r=prompts.draft(dict(scope=scope,target=target,current=current or {},prompt=cmd,context={'token':'secret','paid':1000}))
            self.assertNotIn('secret',str(fn.call_args))
            return r['values']
    def test_scope(self):
        self.assertEqual(self.run_case('Creative plan','script',dict(script='Try this.',copy='wrong',approved=True,paid='100')),dict(script='Try this.'))
        for k in ['paid','approved','stage','token','publish','pubWhen','autoRender','igURLs']:
            with self.assertRaises(ValueError):self.run_case('Project',k,{k:'x'})
    def test_master(self):
        r=self.run_case('Project','',dict(client='Demo',name='Project name',goal='Book a call',shapes='vertical,wide',cta='Book now'))
        self.assertEqual(r,dict(goal='Book a call',shapes=['vertical','wide'],cta='Book now'))
    def test_billing(self):
        with self.assertRaises(ValueError):self.run_case('Project billing','fees',dict(fees='3 | 500 | Video'))
        self.assertEqual(self.run_case('Project billing','fees',dict(fees='3 | 500 | Video'),'3 videos at 500 PKR')['fees'],'3 | 500 | Video')
    def test_time(self):
        with self.assertRaises(ValueError):self.run_case('Sequence captions','subs',dict(subs='0 3 Hi'),current={'subs':'0 4 Hello'})
    def test_help(self):
        self.assertEqual(self.run_case('Instagram account','',dict(answer='Review',token='x')),dict(answer='Review'))
    def test_hashtags(self):
        self.assertEqual(self.run_case('Creative plan','copy',dict(copy='Try coffee #tasting'),'No hashtags'),dict(copy='Try coffee'))
