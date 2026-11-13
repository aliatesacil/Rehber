"""Canonical native copper and placed-pad geometry, ignoring new conductor UUID order."""
import json,hashlib,pcbnew as p
def fingerprint(b):
 xy=lambda q:[int(q.x),int(q.y)]
 rows=[]
 for f in b.GetFootprints():
  for a in f.Pads():rows.append(['pad',f.GetReference(),a.m_Uuid.AsString(),a.GetNumber(),a.GetNetname(),xy(a.GetPosition()),xy(a.GetSize()),round(a.GetOrientationDegrees()%360,6),[int(l)for l in a.GetLayerSet().Seq()],int(a.GetShape()),xy(a.GetDrillSize())])
 for t in b.GetTracks():
  if isinstance(t,p.PCB_VIA):rows.append(['via',t.GetNetname(),xy(t.GetPosition()),int(t.GetDrillValue()),[[int(l),int(t.GetWidth(l))]for l in [p.F_Cu,p.In1_Cu,p.In2_Cu,p.B_Cu]if t.IsOnLayer(l)]])
  else:rows.append(['track',t.GetNetname(),int(t.GetLayer()),sorted([xy(t.GetStart()),xy(t.GetEnd())]),int(t.GetWidth())])
 for g in b.GetDrawings():
  if g.GetLayer()==p.Edge_Cuts:rows.append(['edge',int(g.GetShape()),sorted([xy(g.GetStart()),xy(g.GetEnd())])])
 text=json.dumps(sorted(rows,key=lambda q:json.dumps(q,sort_keys=True)),sort_keys=True,separators=(',',':'))
 return hashlib.sha256(text.encode()).hexdigest()
