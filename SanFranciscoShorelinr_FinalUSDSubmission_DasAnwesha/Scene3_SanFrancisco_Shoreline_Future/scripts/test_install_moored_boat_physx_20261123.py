import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Gf,Sdf,Usd,UsdGeom
import install_moored_boat_physx_20261123 as m
source=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(source,Usd.Stage.LoadNone)
for p in ('/SeaLevelDisplay_Installed','/World/Waterfront_Reference_Models','/SanFrancisco_City_Backdrop','/World/FREE_Sandy_Rock_Hill','/World/Golden_Gate_Bridge_Connected','/World/Water','/Waterfront_Pedestrian_Preview','/SeaLevelBuoy_PhysX_Baked'):s.Load(Sdf.Path(p))
class View:pass
v=View();camera=s.GetPrimAtPath('/Waterfront_Full_View_Camera_20261123')
if not camera:camera=s.GetPrimAtPath('/Waterfront_Highlight_Camera')
c=UsdGeom.Camera(camera).GetCamera(0);c.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(camera);v.view=c.frustum.ComputeViewMatrix();v.projection=c.frustum.ComputeProjectionMatrix()
before=s.GetRootLayer().ExportToString();plan=m.preflight(s,v)
print('Boat site',plan['x'],plan['z'],'screen rectangles',plan['rects'],flush=True)
m.apply(s,plan)
root=s.GetPrimAtPath(m.BOAT);hull=s.GetPrimAtPath(m.BOAT.AppendChild('Boat'));rope=UsdGeom.BasisCurves(s.GetPrimAtPath(m.BOAT.AppendChild('MooringRope')))
assert root and hull and rope
assert len(rope.GetPointsAttr().GetTimeSamples())==1241
for frame in (0,31,160,620,960,1120,1240):
    pts=rope.GetPointsAttr().Get(frame);site=Gf.Vec3d(plan['x'],plan['water_y'],plan['z']);expected=site+Gf.Vec3d(*plan['data']['anchor_cm'])
    assert (Gf.Vec3d(pts[0])-expected).GetLength()<.01
    row=plan['rows'][frame];q=Gf.Quatd(row[3],Gf.Vec3d(*row[4:]));bow=site+Gf.Vec3d(*row[:3])+Gf.Rotation(q).TransformDir(Gf.Vec3d(-125,0,0))
    assert (Gf.Vec3d(pts[-1])-bow).GetLength()<.01
    length=sum((Gf.Vec3d(b)-Gf.Vec3d(a)).GetLength() for a,b in zip(pts,pts[1:]))
    assert abs(length-max((bow-expected).GetLength(),plan['data']['rope_length_cm']))<.03,(frame,length)
assert plan['helper']._snapshot(s)==plan['snapshot']
try:m.preflight(s,v);raise AssertionError('Duplicate was not rejected')
except RuntimeError as e:assert 'already installed' in str(e)
m.rollback(s,plan);assert s.GetRootLayer().ExportToString()==before
plan=m.preflight(s,v);plan['helper']._snapshot=lambda stage:('injected mismatch',)
try:m.apply(s,plan);raise AssertionError('Expected failure')
except RuntimeError as e:assert 'unexpectedly changed' in str(e),str(e)
assert s.GetRootLayer().ExportToString()==before
print('PASS boat position, frame-key playback, physically consistent rope endpoints and slack, existing animations, duplicate guard and exact failure rollback',flush=True)
