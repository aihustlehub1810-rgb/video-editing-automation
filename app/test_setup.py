import unittest, os, hashlib, tempfile, io
from pathlib import Path
from unittest.mock import patch, Mock
import install
class Hardware(unittest.TestCase):
    def levels(self,ram,available,threads,gpu=0):
        return install.candidates(dict(ram=ram,free=available,threads=threads,vram=gpu))
    def test_tiers(self):
        for inp,expected in [((4,2,2),'0.5b'),((8,4,4),'1.5b'),((16,10,8),'7b'),((16,7,4,8),'7b'),((32,16,12,16),'14b'),((64,2,16,16),'0.5b')]:
            with self.subTest(inp=inp):self.assertEqual(self.levels(*inp)[0],'qwen2.5:'+expected)
    def test_minimum(self):
        with self.assertRaises(RuntimeError):self.levels(2,1,2)
    def test_downshift(self):
        with patch.dict(os.environ),patch('install.shutil.disk_usage',return_value=Mock(free=45*install.GB)):
            trial=Mock(side_effect=[Mock(returncode=1),Mock(returncode=0)])
            self.assertEqual(install.choose(self.levels(32,18,16),trial),'qwen2.5:7b')
            self.assertEqual(trial.call_count,2)
    def test_disk(self):
        with patch.dict(os.environ),patch('install.shutil.disk_usage',return_value=Mock(free=5*install.GB)):
            self.assertEqual(install.choose(self.levels(32,16,16),Mock(return_value=Mock(returncode=0))),'qwen2.5:1.5b')
    def test_reject(self):
        with patch.dict(os.environ),patch('install.shutil.disk_usage',return_value=Mock(free=45*install.GB)):
            with self.assertRaises(RuntimeError):install.choose(self.levels(4,2,2),Mock(return_value=Mock(returncode=1)))
    def test_integrity(self):
        def response(*a,**kw):
            r=io.BytesIO(b'payload');r.status=200;r.headers={'Content-Length':'7'};r.geturl=lambda:'https://example.org';return r
        with tempfile.TemporaryDirectory() as d,patch('install.urllib.request.urlopen',response),patch('install.time.sleep'):
            f=Path(d)/'test.zip'
            with self.assertRaises(RuntimeError):install.download('https://example.org',f,'0'*64)
            self.assertFalse(f.exists())
            install.download('https://example.org',f,hashlib.sha256(b'payload').hexdigest())
            self.assertEqual(f.read_bytes(),b'payload')
if __name__=='__main__':unittest.main()
