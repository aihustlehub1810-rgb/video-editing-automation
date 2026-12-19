import unittest,freefield,stock,shorts,engine,crew,json
from unittest.mock import patch
class Release(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(len({role for role,job,key in crew.roles}),32)
        self.assertEqual(engine.frame('wide',dict(quality='4K')),(3840,2160))
        self.assertEqual(engine.frame('vertical',{}),(1080,1920))
    def test_freefield(self):
        self.assertEqual(freefield.graph('image','sunrise',3)['57:27']['inputs']['text'],'sunrise')
        g=freefield.graph('video','rain',6)
        self.assertEqual(g['405:376']['inputs']['value'],'rain')
        self.assertEqual(g['405:362']['inputs']['value'],6)
    def test_url(self):
        self.assertEqual(shorts.video_id('https://youtu.be/abcdefghijk'),'abcdefghijk')
        with self.assertRaises(ValueError):shorts.video_id('http://localhost/abcdefghijk')
    def test_rights(self):
        self.assertFalse(stock.allowed(dict(url='https://upload.wikimedia.org/video',license='CC BY NC')))
        self.assertFalse(stock.allowed(dict(url='https://localhost/video',license='cc0')))
        self.assertTrue(stock.allowed(dict(url='https://upload.wikimedia.org/video',license='cc0')))
