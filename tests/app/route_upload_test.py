import importlib.util, json, unittest, copy, math, tempfile, sys, types, io
from unittest.mock import patch
from contextlib import redirect_stdout
from pathlib import Path
root=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('u',root/'scripts/common/route_upload.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
class RouteTest(unittest.TestCase):
 def setUp(self):
  self.route=json.loads((root/'docs/examples/routes/template.json').read_text());self.route['walked_and_reviewed']=True
 def test_round_trip_fixture(self):
  b=u.encode(self.route);self.assertEqual(len(b),39);Path('/tmp/rehber-test-route.bin').write_bytes(b)
 def test_unreviewed(self):
  self.route['walked_and_reviewed']=False
  with self.assertRaises(ValueError):u.encode(self.route)
 def test_invalid_coordinates(self):
  for value in (math.nan,math.inf,True,91):
   r=copy.deepcopy(self.route);r['points'][0]['lat']=value
   with self.assertRaises(ValueError):u.encode(r)
 def test_malformed_cues(self):
  for value in (True,0,4,255):
   r=copy.deepcopy(self.route);r['points'][0]['cue']=value
   with self.assertRaises(ValueError):u.encode(r)
 def test_spacing_and_bounds(self):
  for points in ([self.route['points'][0]]*2,self.route['points']*34,[]):
   r=copy.deepcopy(self.route);r['points']=points
   with self.assertRaises(ValueError):u.encode(r)
 def transport(self,ram,flash=False):
  writes=[]
  class Serial:
   def __init__(self,*args,**kwargs):self.lines=iter([b'READY-V10-RAM' if ram else b'READY-V10-FLASH' if flash else b'READY',b'OK-V10-RAM' if ram else b'OK-V10-FLASH' if flash else b'OK'])
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def reset_input_buffer(self):pass
   def write(self,data):writes.append(data);return len(data)
   def flush(self):pass
   def readline(self):return next(self.lines)
  with tempfile.TemporaryDirectory() as folder:
   file=Path(folder)/'simulated-route.json';file.write_text(json.dumps(self.route))
   argv=['route_upload.py',str(file),'--port','FAKE-TEST-PORT']+(['--v10-ram'] if ram else ['--v10-flash'] if flash else [])
   output=io.StringIO()
   with patch.object(sys,'argv',argv),patch.dict(sys.modules,{'serial':types.SimpleNamespace(Serial=Serial)}),patch.object(u.time,'sleep'),redirect_stdout(output):u.main()
   self.assertEqual(writes[0],b'u' if ram else b'U' if flash else b'RBR-UPLOAD\n')
   expected=u.encode(self.route);self.assertEqual(writes[1],len(expected).to_bytes(2,'little')+expected)
   self.assertIn('yalnız RAM' if ram else 'flash hafızaya',output.getvalue())
 def test_v10_ram_transport(self):self.transport(True)
 def test_v10_flash_transport(self):self.transport(False,True)
 def test_legacy_flash_transport(self):self.transport(False)
if __name__=='__main__':unittest.main()
