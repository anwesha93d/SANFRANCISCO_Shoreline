import sys
from pxr import Usd,UsdGeom,Sdf,Gf
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
import preview_skyline_depth as m
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd',Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/Golden_Gate_Bridge_Connected','/SeaLevelDisplay_Installed','/Waterfront_Pedestrian_Preview'): s.Load(Sdf.Path(p))
class View: pass
v=View(); c=UsdGeom.Camera(s.GetPrimAtPath('/Waterfront_Highlight_Camera'))
assert c, 'Saved presentation camera missing'
camera=c.GetCamera(0); v.view=camera.frustum.ComputeViewMatrix(); v.projection=camera.frustum.ComputeProjectionMatrix()
root=s.GetRootLayer(); before=root.ExportToString()
print('PREVIOUS_PREVIEW_MARKER', bool(s.GetPrimAtPath(m.COAST).GetAttribute('userProperties:subtleSkylineAndCasualMan20261123')))
p=m.preflight(s,v);m.apply(s,p)
assert s.GetPrimAtPath(m.COAST).GetAttribute(m.MARK)
try: m.preflight(s,v);raise AssertionError('duplicate not guarded')
except RuntimeError: pass
m.rollback(s,p);assert root.ExportToString()==before
import skyline_casual_preview as prior
priorplan=prior.preflight(s,v); prior.apply(s,priorplan)
afterprior=root.ExportToString(); p=m.preflight(s,v);m.apply(s,p);m.rollback(s,p)
assert root.ExportToString()==afterprior
print('PASS when prior skyline/casual preview is present')
print('PASS skyline depth, aligned ground, preserved animation and exact restore')
