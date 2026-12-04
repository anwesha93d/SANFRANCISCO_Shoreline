"""Clip the side-promenade glass at the modeled ocean waterline.

Run on the open Future scene with playback paused. The previous decorative
fill is hidden so it cannot contradict the actual ocean surface. This uses
the mean surface geometry, not shader-only ripples. The water is not edited.
"""
from pathlib import Path
import importlib.util
from pxr import Gf,Sdf,Usd,UsdGeom,Vt
ROOT='/Future_Side_Pavement_Glass_20261128'
MARK='/Future_Side_Glass_Waterline_20261128'
WATER='/World/Water'
PREVIOUS=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\scripts\future_side_pavement_glass.py')

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('Waterline correction has already been applied.')
 water=stage.GetPrimAtPath(WATER);wa=water.GetAttribute('xformOp:translate') if water else None
 times=wa.GetTimeSamples() if wa else []
 if len(times)<2:raise RuntimeError('The existing water animation was not found.')
 cache=UsdGeom.BBoxCache(Usd.TimeCode(times[0]),['default','render','proxy']);bound=cache.ComputeWorldBound(water).ComputeAlignedRange()
 if bound.IsEmpty():raise RuntimeError('Cannot determine ocean surface height.')
 surface0=bound.GetMax()[1];base=float(wa.Get(times[0])[1]);before=layer.ExportToString()
 try:
  if not stage.GetPrimAtPath(ROOT):
   spec=importlib.util.spec_from_file_location('side_glass_base',str(PREVIOUS));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.apply(stage)
  meshes=[]
  for side in (0,1):
   mesh=UsdGeom.Mesh(stage.GetPrimAtPath(ROOT+'/Glass_%d'%side));fill=stage.GetPrimAtPath(ROOT+'/Fill_%d'%side)
   if not mesh or not fill:raise RuntimeError('Side glass is incomplete; no changes made.')
   points=mesh.GetPointsAttr().Get()
   if not points or len(points)!=98:raise RuntimeError('Unexpected side-glass geometry.')
   bottom=float(points[0][1]);top=float(points[1][1])
   if not bottom<top:raise RuntimeError('Unexpected glass height.')
   UsdGeom.Imageable(fill).MakeInvisible();meshes.append((mesh,points,bottom,top))
  keys=set(times)
  # Insert the exact times when the nominal surface crosses glass edges so
  # interpolated mesh clipping is accurate between authored water keys.
  for _,_,bottom,top in meshes:
   for a,b in zip(times,times[1:]):
    ya=surface0+float(wa.Get(a)[1])-base;yb=surface0+float(wa.Get(b)[1])-base
    for edge in (bottom,top):
     if min(ya,yb)<edge<max(ya,yb):keys.add(a+(b-a)*(edge-ya)/(yb-ya))
  for mesh,points,bottom,top in meshes:
   for t in sorted(keys):
    surf=surface0+float(wa.Get(Usd.TimeCode(t))[1])-base;low=max(bottom,min(top,surf));arr=[]
    for i,v in enumerate(points):arr.append(Gf.Vec3f(v[0],low if i%2==0 else top,v[2]))
    mesh.GetPointsAttr().Set(Vt.Vec3fArray(arr),Usd.TimeCode(t))
  # Clip the slim vertical posts to the same waterline as the glass.
  for side in (0,1):
   for i in range(0,49,4):
    p=stage.GetPrimAtPath(ROOT+'/Post_%d_%02d'%(side,i));tr=p.GetAttribute('xformOp:translate') if p else None;sc=p.GetAttribute('xformOp:scale') if p else None
    if not tr or not sc:raise RuntimeError('Missing side-glass frame post.')
    pos=tr.Get();size=sc.Get();bottom=pos[1]-size[1]/2.;top=pos[1]+size[1]/2.
    for t in sorted(keys):
     low=max(bottom,min(top,surface0+float(wa.Get(Usd.TimeCode(t))[1])-base));h=top-low
     tr.Set(type(pos)(pos[0],(low+top)/2,pos[2]),Usd.TimeCode(t));sc.Set(type(size)(size[0],h,size[2]),Usd.TimeCode(t))
  UsdGeom.Scope.Define(stage,MARK)
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Side glass and posts shown above the nominal modeled ocean surface. Underwater glass and the old illustrative fill are hidden.')
  if wa.GetTimeSamples()!=times:raise RuntimeError('Water animation unexpectedly changed.')
  print('Side glass clipped to the scene waterline; stage not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save the scene.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
