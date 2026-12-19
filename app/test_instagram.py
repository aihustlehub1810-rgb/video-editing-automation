import unittest,json
from unittest.mock import patch
import igdesk as ig
sample='account,views,hook,reach,sends\nshop,200,How to edit,100,9\nshop,100,Try this,100,5\nshop,900,Why you lose time,500,8'
brief='My last 4 clips were too long. I cut the first 8 seconds.'
def request(k,mode='check'):
    return ig.run(dict(key=k,mode=mode,text=sample if k in ('audit','viral') else brief,project={},checks=[i['id'] for i in ig.rubric]))
class Instagram(unittest.TestCase):
    def test_pinned(self):
        self.assertEqual(len(ig.guides),13)
        self.assertEqual(len(ig.hooks),26)
        self.assertEqual(len(ig.rubric),12)
        self.assertIn('100/100',request('profile')['text'])
    def test_tools(self):
        self.assertIn('BEAT SHEET',request('reel')['report'])
        self.assertIn('/100',request('reel','hooks')['report'])
        self.assertIn('CAPTION LINT',request('caption')['report'])
        self.assertIn('After',request('human')['report'])
        self.assertIn('4.5× median',request('viral')['text'])
        self.assertIn('9.00%',request('audit')['text'])
    def test_adapters(self):
        def reply(messages,schema,limit):
            return json.dumps({k:['How I saved 4 hours']*v['minItems'] if v['type']=='array' else brief for k,v in schema['properties'].items()})
        with patch.object(ig.localmodel,'available',return_value=True),patch.object(ig.localmodel,'chat',side_effect=reply) as call:
            for k in ig.guides:self.assertTrue(request(k,'draft')['text'])
            self.assertEqual(call.call_count,13)
    def test_crew(self):
        import crew
        p=crew.automate(dict(cuts=[dict(a=0,b=2,id='asset')],igQC=True,script=brief,copy=brief),None,None)
        self.assertIn('CAPTION LINT',p['igQCReport'])
        self.assertIn('BEAT SHEET',p['igQCReport'])
    def test_bad_input(self):
        with self.assertRaises(ValueError):request('../')
        with self.assertRaises(ValueError):ig.metrics('account,views,hook\na,100,Hello',True)
        with self.assertRaises(ValueError):ig.slides(['AAAA'])
if __name__=='__main__':unittest.main()
