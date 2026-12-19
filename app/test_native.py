import unittest,tempfile,json
from unittest.mock import patch
from pathlib import Path
import voice_local as v

class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(v,'home',self.tmp))
        self.enterContext(patch.object(v,'available',return_value=True))
    def test_profiles(self):
        q=dict(name='Sky',voice='local0',speed=9)
        k=v.save_profile(q,self.tmp)
        self.assertEqual(v.settings(k)['speed'],1.35)
        with self.assertRaises(ValueError):v.save_profile(q,self.tmp)
        v.delete(k)
        self.assertNotIn(k,v.options())
    def test_permission(self):
        with self.assertRaisesRegex(ValueError,'permission'):v.save_profile(dict(name='Sky'),self.tmp,'sample.wav')
    def test_cast(self):
        self.assertEqual(v.cast('[Fasih] سلام\n[Studio] Hi','local2')[1],['urdu','local0'])
        with self.assertRaises(ValueError):v.cast('[Unknown] Hi','local0')
    def test_language(self):
        self.assertEqual(v.pick('سلام'),'urdu')
        self.assertEqual(v.pick('Morning'),'local0')
    def test_packs(self):
        pins=json.loads((v.ROOT/'localflows/downloads.json').read_text())
        for name in v.packs:self.assertRegex(pins[name][1],r'^[a-f0-9]{64}$')
        with patch.object(v,'models',self.tmp):
            for name in v.packs.values():
                (self.tmp/name).mkdir()
                (self.tmp/name/'ready').touch()
            self.assertEqual(set(v.setup(None,None).values()),{'installed'})
