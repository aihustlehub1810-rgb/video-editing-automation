import unittest,os,tempfile,json
from pathlib import Path
from unittest.mock import patch,Mock
import auto_media as m,freefield,voice_local
class Tests(unittest.TestCase):
    def spec(self,gpu='NVIDIA GeForce RTX 4060',v=8,ram=32,disk=64):
        return m.plan(dict(gpu=[gpu],vram=v,ram=ram,disk=disk))
    def test_sizing(self):
        self.assertEqual(self.spec()['packs'],['z','wan'])
        self.assertEqual(self.spec('Intel Iris',0)['packs'],['z'])
        self.assertEqual(self.spec(disk=18)['packs'],[])
        self.assertEqual(self.spec(ram=8)['packs'],[])
        self.assertEqual(self.spec('NVIDIA RTX 5090',32)['portable'],'nvidia')
        self.assertEqual(self.spec('AMD Radeon RX 7900 XT',20)['backend'],'amd')
        self.assertEqual(self.spec('Intel Arc A770',16)['backend'],'intel')
    def test_no_token(self):
        with patch.dict(os.environ,{'HF_TOKEN':''}):self.assertNotIn('ltx',self.spec(v=24,ram=64,disk=150)['packs'])
    def test_model_files(self):
        for key in ['wan','z','ltx']:
            mode=dict(wan='wan',z='image',ltx='video')[key]
            g=json.dumps(freefield.graph(mode,'test',3))
            for url,digest,size in m.PINS[key]:
                self.assertIn(url.split('/')[-1],g)
                self.assertEqual(len(digest),64)
                self.assertGreater(size,1000)
    def test_portable(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)/'portable'
            for f in [folder/'ComfyUI/main.py',folder/'python_embeded/python.exe']:
                f.parent.mkdir(parents=True);f.touch()
            self.assertEqual(m.locate(Path(temp)),folder)
