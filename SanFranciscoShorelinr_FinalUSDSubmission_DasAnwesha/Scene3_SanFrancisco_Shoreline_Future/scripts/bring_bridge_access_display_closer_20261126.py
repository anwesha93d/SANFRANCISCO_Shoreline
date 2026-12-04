"""Move the scenario access display onto a bridge-side advance-warning mount.

Only the sign and its dedicated close camera are repositioned; the floodable
approach, gate, bridge, water, and warning animation remain unchanged. The
scenario warning continues to refer to the original low access landing.
Run with the stage open and the timeline paused. Does not save the USD.
"""
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
ROAD=BRIDGE.AppendChild('road')
ROOT=Sdf.Path('/Bridge_Water_Monitor_And_Access_20261126')
SIGN=ROOT.AppendChild('AccessSign')
SENSOR=ROOT.AppendChild('PierSensor_1')
CAM=ROOT.AppendChild('Bridge_Access_Detail_Camera')
MARK=ROOT.AppendChild('Advance_Warning_Mount_20261126')

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+str(path))
 return p
def bounds(s,path,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(req(s,path)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The access display has already been moved.')
 for p in (BRIDGE,ROAD,ROOT,SIGN,SENSOR,CAM,ROOT.AppendPath('Looks/Housing')):req(s,p)
 if UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1.e-8:raise RuntimeError('Expected a Y-up scene measured in centimeters.')
 start=float(s.GetStartTimeCode());cache=UsdGeom.XformCache(Usd.TimeCode(start));r=cache.GetLocalToWorldTransform(req(s,ROOT))
 if any(abs(r[i][j]-(1. if i==j else 0.))>1e-6 for i in range(4) for j in range(4)):raise RuntimeError('Bridge response group has an unexpected transform.')
 sign=req(s,SIGN);position=sign.GetAttribute('xformOp:translate');rotation=sign.GetAttribute('xformOp:rotateY')
 camera=req(s,CAM);camera_xform=camera.GetAttribute('xformOp:transform')
 if not position or not rotation or not camera_xform or any(a.GetTimeSamples() for a in (position,rotation,camera_xform)):raise RuntimeError('Display or camera transform is animated or has changed.')
 old=position.Get();cm=camera_xform.Get()
 if old is None or cm is None or abs(float(rotation.Get())-90)>1e-3:raise RuntimeError('The access display orientation differs from the expected scene.')
 rb=bounds(s,ROAD,start);lo,hi=rb.GetMin(),rb.GetMax();sensor=bounds(s,SENSOR.AppendChild('SensorHead'),start).GetMidpoint()
 # A sign on the near side of the tower reads as an advance warning, with
 # sufficient separation from the sensor housing and a mount to the deck.
 direction=1. if old[2]>sensor[2] else -1.
 targetz=float(sensor[2])-direction*260.;decky=float(hi[1]);edge=float(hi[0]);gap=float(old[0]-edge)
 if not (float(lo[2])+100<targetz<float(hi[2])-100 and 0.<gap<150 and abs(float(old[2])-targetz)>300):raise RuntimeError('Bridge or sign layout differs from expected.')
 new=Gf.Vec3d(float(old[0]),decky,targetz);delta=new-Gf.Vec3d(*old)
 before=layer.ExportToString()
 try:
  position.Set(type(old)(*new))
  shifted=Gf.Matrix4d(cm);shifted.SetTranslateOnly(cm.ExtractTranslation()+delta);camera_xform.Set(shifted)
  group=UsdGeom.Xform.Define(s,MARK)
  group.GetPrim().SetCustomDataByKey('description','Bridge-mounted advance warning for the existing conceptual floodable approach.')
  p=UsdGeom.Cube.Define(s,MARK.AppendChild('DeckBracket'));p.CreateSizeAttr(1);p.AddTranslateOp().Set(Gf.Vec3d((edge+new[0])/2,decky+6,targetz));p.AddScaleOp().Set(Gf.Vec3f(gap+6,12,14));UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(UsdShade.Material(req(s,ROOT.AppendPath('Looks/Housing'))))
  actual=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(sign).ExtractTranslation()
  if (actual-new).GetLength()>.01:raise RuntimeError('The display did not move to the intended location.')
  print('Access display moved closer to the bridge tower; detail camera moved with it. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
