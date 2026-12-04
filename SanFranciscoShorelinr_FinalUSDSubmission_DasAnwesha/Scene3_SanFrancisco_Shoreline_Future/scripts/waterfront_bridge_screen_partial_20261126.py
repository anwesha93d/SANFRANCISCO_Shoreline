"""PARTIAL WORK: fixed bridge and a raised screen; not a full-scene preview.

Run only on a duplicate of the user's stage for development. Does not save.
The scientist, fog and foreground gauge revisions are not implemented here.
"""
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
WATER=Sdf.Path('/World/Water')
DISPLAY=Sdf.Path('/SeaLevelDisplay_Installed')
GUIDE=Sdf.Path('/Concept_GoldenGate_LeverLift/ActualBridgeRiseGuide')
MARK=Sdf.Path('/Waterfront_Bridge_Screen_Working_20261126')

def _required(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p: raise RuntimeError('Required prim not found: '+str(path))
 return p

def _cube(stage,path,position,size,material):
 obj=UsdGeom.Cube.Define(stage,path);obj.CreateSizeAttr(1)
 obj.AddTranslateOp().Set(Gf.Vec3d(*position));obj.AddScaleOp().Set(Gf.Vec3f(*size))
 UsdShade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(material)

def apply(stage):
 if not stage:raise RuntimeError('Open the scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Set the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('This development pass was already applied.')
 bridge=_required(stage,BRIDGE);water=_required(stage,WATER);display=_required(stage,DISPLAY);_required(stage,GUIDE)
 ba=bridge.GetAttribute('xformOp:translate');wa=water.GetAttribute('xformOp:translate');da=display.GetAttribute('xformOp:translate:displayPlacement')
 if any(not a for a in (ba,wa,da)) or not ba.Get(0) or not wa.Get(0) or not da.Get(0):raise RuntimeError('Required animated transforms are not available.')
 if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up stage measured in centimeters.')
 scale=display.GetAttribute('xformOp:scale:displaySize').Get()
 if not scale or scale[1]<=0:raise RuntimeError('Screen scale unavailable.')
 bt=sorted(set(ba.GetTimeSamples()) | set(wa.GetTimeSamples()) | {0.,1240.})
 dt=sorted(set(da.GetTimeSamples()) | set(wa.GetTimeSamples()) | {0.,1240.})
 b0=ba.Get(0);initial={t:da.Get(Usd.TimeCode(t)) for t in dt};ddefault=da.Get()
 if any(x is None for x in initial.values()):raise RuntimeError('Display placement is incomplete.')
 rise0=wa.Get(0)[1];before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,MARK)
  for t in bt:ba.Set(b0,Usd.TimeCode(t))
  for t,v in initial.items():da.Set(type(v)(v[0],v[1]+100.,v[2]),Usd.TimeCode(t))
  if ddefault is not None:da.Set(type(ddefault)(ddefault[0],ddefault[1]+100.,ddefault[2]))
  # Hide formerly bridge-attached markers/links; the original content remains recoverable.
  for p in [BRIDGE.AppendChild('ActualBridgeRiseMarker'),GUIDE.AppendChild('Title')]+[Sdf.Path('/Concept_GoldenGate_LeverLift/TowerLever_%02d/%s'%(i,n)) for i in (1,2) for n in ('BridgeAttachment','SlidingLink')]:
   prim=stage.GetPrimAtPath(p)
   if prim:UsdGeom.Imageable(prim).MakeInvisible()
  # Existing guide remains fixed in world space; indicator follows water rise.
  marker=UsdGeom.Sphere.Define(stage,GUIDE.AppendChild('WaterRiseIndicator_20261126'));marker.CreateRadiusAttr(11.)
  tr=marker.AddTranslateOp();tr.Set(Gf.Vec3d(-8,0,5))
  for t in wa.GetTimeSamples():tr.Set(Gf.Vec3d(-8,wa.Get(t)[1]-rise0,5),Usd.TimeCode(t))
  matpath=GUIDE.AppendPath('Looks/Marker');material=UsdShade.Material(_required(stage,matpath));UsdShade.MaterialBindingAPI.Apply(marker.GetPrim()).Bind(material)
  support=DISPLAY.AppendChild('RaisedScreenSupports_20261126');UsdGeom.Scope.Define(stage,support)
  metal=UsdShade.Material(_required(stage,DISPLAY.AppendPath('Looks/SilverTrim')))
  localheight=100./float(scale[1]);
  for n,x in enumerate((-155,105)):_cube(stage,support.AppendChild('Post_%d'%n),(x,40-localheight/2,0),(12,localheight,12),metal)
  _cube(stage,support.AppendChild('Crossbar'),(-25,40-localheight+4,0),(280,8,18),metal)
  for t in bt:
   if (ba.Get(t)-b0).GetLength()>1e-6:raise RuntimeError('Bridge failed to stay fixed.')
  for t in dt:
   if abs(da.Get(t)[1]-initial[t][1]-100)>1e-5:raise RuntimeError('Display height was not preserved.')
  print('PARTIAL DEVELOPMENT PASS: fixed bridge, indicator marker, raised screen and support; no fog or character work; scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Rollback failed; do not save this scene.')
  raise
 return before
