import unittest, tempfile, json, hashlib, subprocess, sys
from pathlib import Path
from unittest.mock import patch, MagicMock
import ttsmirror as m

class Regression(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.url='https://example.org/a'
    def test_scalar_lists(self):
        obj={'list':['hello',None,3,{'MeshURL':''}]}
        self.assertEqual(m.iterate_save(obj,self.root,'https://mirror/a'),obj)
    def test_scalar(self):
        self.assertIsNone(m.iterate_save(None,self.root,'https://mirror/a'))
    @patch('ttsmirror.requests.get')
    def test_download(self,get):
        response=MagicMock(ok=True); response.__iter__.return_value=iter([b'asset']); get.return_value=response
        obj={'nested':[{'MeshURL':self.url+'{Unique}'},{'MeshURL':self.url}]}
        m.iterate_save(obj,self.root,'https://mirror/assets',True)
        name=hashlib.sha1(self.url.encode()).hexdigest()
        self.assertEqual(obj['nested'][0]['MeshURL'],'https://mirror/assets/'+name+'{Unique}')
        self.assertEqual(obj['nested'][1]['MeshURL'],'https://mirror/assets/'+name)
        self.assertEqual((self.root/name).read_bytes(),b'asset'); get.assert_called_once()
    @patch('ttsmirror.requests.get')
    def test_failure(self,get):
        get.return_value=MagicMock(ok=False,status_code=404)
        with self.assertRaises(m.MissingFileExecption): m.iterate_save({'MeshURL':self.url},self.root,'https://mirror/')
    def test_utf8(self):
        p=self.root/'save.json'; p.write_text(json.dumps({'SaveName':'火'},ensure_ascii=False),encoding='utf-8-sig'); before=p.read_bytes()
        m.process_save(str(p),self.root,'https://mirror/',False)
        out=Path(str(p).replace('.','_')+'_new.json'); self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['SaveName'],'火 - Mirrored'); self.assertEqual(p.read_bytes(),before)
    def test_bad_root(self):
        p=self.root/'save.json'; p.write_text('null',encoding='utf-8')
        with self.assertRaises(ValueError): m.process_save(str(p),self.root,'https://mirror/',False)
    def test_cli_error(self):
        p=self.root/'save.json'; p.write_text('{',encoding='utf-8')
        result=subprocess.run([sys.executable,m.__file__,str(p),str(self.root),'https://mirror/'],capture_output=True)
        self.assertEqual(result.returncode,1)
    def test_cli_help(self):
        self.assertEqual(subprocess.run([sys.executable,m.__file__,'--help'],capture_output=True).returncode,0)
    @patch('ttsmirror.requests.get')
    def test_cli_download_failure(self,get):
        p=self.root/'save.json'; p.write_text(json.dumps({'SaveName':'x','MeshURL':self.url}),encoding='utf-8'); get.return_value=MagicMock(ok=False,status_code=404)
        with patch('sys.argv',['ttsmirror',str(p),str(self.root),'https://mirror/']): self.assertEqual(m.main(),1)
