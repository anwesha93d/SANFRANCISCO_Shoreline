"""Add two illustrative, animated water-research drones to the open scene.

Motion is authored for presentation and follows the existing water height;
it is not a fluid, buoyancy, sensor or autonomous-navigation simulation.
The script does not save or alter the existing water or data.
"""
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade
ROOT='/Future_Research_Drones_20261128'
WATER='/World/Water'
DECK='/World/Waterfront_Reference_Models/MOVING_overlook_deck'

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(ROOT):raise RuntimeError('The research drones have already been added.')
 water=stage.GetPrimAtPath(WATER);deck=stage.GetPrimAtPath(DECK)
 if not water or not deck or UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the future waterfront Y-up centimeter stage.')
 attr=water.GetAttribute('xformOp:translate');keys=attr.GetTimeSamples() if attr else []
 if len(keys)<2:raise RuntimeError('The existing water animation is unavailable.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 def bbox(p,t):return UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
 box=bbox(deck,start);wbox=bbox(water,start)
 if box.IsEmpty() or wbox.IsEmpty():raise RuntimeError('Cannot measure deck or water.')
 center=box.GetMidpoint();surface=wbox.GetMax()[1];base=attr.Get(start)[1]
 original=layer.ExportToString()
 try:
  UsdGeom.Xform.Define(stage,ROOT)
  def mat(n,c,emit=0):
   m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+n);s=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+n+'/Surface');s.CreateIdAttr('UsdPreviewSurface');s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*c));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.32);s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(v*emit for v in c)));m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m
  white=mat('Hull',(.75,.83,.83));dark=mat('Equipment',(.05,.09,.12));cyan=mat('Status',(.05,.75,.85),.7);yellow=mat('Probe',(.95,.55,.06),.3)
  def sphere(path,pos,size,material):
   o=UsdGeom.Sphere.Define(stage,path);o.CreateRadiusAttr(1);o.AddTranslateOp().Set(Gf.Vec3d(*pos));o.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(o.GetPrim()).Bind(material)
  def cube(path,pos,size,material):
   o=UsdGeom.Cube.Define(stage,path);o.CreateSizeAttr(1);o.AddTranslateOp().Set(Gf.Vec3d(*pos));o.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(o.GetPrim()).Bind(material)
  frames=sorted(set([start,end]+[float(t) for t in keys]+[start+i*10 for i in range(int((end-start)//10)+1)]))
  for n in range(2):
   path=ROOT+'/Drone_%02d'%n; drone=UsdGeom.Xform.Define(stage,path);trans=drone.AddTranslateOp();rot=drone.AddRotateXYZOp()
   sphere(path+'/Hull',(0,0,0),(64,17,32),white);sphere(path+'/LowerHull',(0,-8,0),(57,14,28),dark)
   cube(path+'/Instrument',(2,20,0),(35,14,30),dark);cube(path+'/Status',(5,28,0),(24,3,25),cyan)
   cube(path+'/Mast',(-20,38,0),(4,32,4),dark);sphere(path+'/Sensor',(-20,55,0),(9,9,9),cyan)
   probe=UsdGeom.Xform.Define(stage,path+'/Probe');pt=probe.AddTranslateOp();cube(path+'/Probe/Arm',(25,-13,0),(4,30,4),dark);sphere(path+'/Probe/Tip',(25,-29,0),(6,6,6),yellow)
   for t in frames:
    progress=(t-start)/max(1,end-start);phase=2*math.pi*(progress*2+n*.35)
    rise=float(attr.Get(Usd.TimeCode(t))[1]-base)
    # The craft stays in the water in front of the deck; slow lateral patrol.
    trans.Set(Gf.Vec3d(box.GetMax()[0]+320+n*155+45*math.sin(phase),surface+rise+8+3*math.sin(phase*2),center[2]-330+n*600+110*math.sin(phase*.5)),Usd.TimeCode(t))
    rot.Set(Gf.Vec3f(1.7*math.sin(phase*1.3),8*math.sin(phase*.5),2.5*math.sin(phase)),Usd.TimeCode(t))
    # A brief, gentle sampling dip, repeated on the presentation timeline.
    dip=max(0.,math.sin(phase-.5))**6
    pt.Set(Gf.Vec3d(0,-13*dip,0),Usd.TimeCode(t))
  if attr.GetTimeSamples()!=keys:raise RuntimeError('Existing water animation changed unexpectedly.')
  print('Two illustrative research drones added. The stage has not been saved.')
 except Exception:
  if not layer.ImportFromString(original):raise RuntimeError('Rollback failed. Do not save the stage.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
