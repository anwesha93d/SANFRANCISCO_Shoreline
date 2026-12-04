"""Add curved glass beneath the existing future-scene side promenade.

The fill is an illustrative half-scale indication of the authored rise since
2030. It is not water inside a tank. No existing scene data is modified or
saved. Run with the existing future scene open and playback paused.
"""
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

ROOT='/Future_Side_Pavement_Glass_20261128'
PAVING='/World/Waterfront_Reference_Models/FIXED_curved_promenade/Curved_paving_mesh'
WATER='/World/Water'

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(ROOT):raise RuntimeError('Side-pavement glass is already present.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 paving=stage.GetPrimAtPath(PAVING);water=stage.GetPrimAtPath(WATER)
 if not paving or not paving.IsA(UsdGeom.Mesh) or not water:raise RuntimeError('The curved promenade or water was not found.')
 points=UsdGeom.Mesh(paving).GetPointsAttr().Get();wa=water.GetAttribute('xformOp:translate');times=wa.GetTimeSamples() if wa else []
 if not points or len(points)!=98 or len(times)<2:raise RuntimeError('The promenade geometry or water timeline differs from the expected scene.')
 matrix=UsdGeom.XformCache(Usd.TimeCode(times[0])).GetLocalToWorldTransform(paving)
 for t in times:
  other=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(paving)
  if any(abs(matrix[i][j]-other[i][j])>1e-5 for i in range(4) for j in range(4)):raise RuntimeError('The promenade moves; inspect it before adding glass.')
 verts=[matrix.Transform(Gf.Vec3d(p)) for p in points]
 y=sum(v[1] for v in verts)/len(verts);bottom=y-130.;top=y-3.
 if any(abs(v[1]-y)>.1 for v in verts):raise RuntimeError('The pavement is not level; no glass was added.')
 initial=wa.Get(times[0]);rises=[float(wa.Get(t)[1]-initial[1]) for t in times]
 if min(rises)<-.1 or max(rises)>.5+170:raise RuntimeError('The water rise is outside the glass visualization range.')
 before=layer.ExportToString()
 try:
  UsdGeom.Xform.Define(stage,ROOT)
  def mat(name,color,opacity,emit):
   m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+name);s=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+name+'/Shader');s.CreateIdAttr('UsdPreviewSurface')
   s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.3);s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(v*emit for v in color)));m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m
  glass=mat('Glass',(.44,.77,.83),.23,0);fillmat=mat('IllustrativeFill',(.035,.35,.50),.65,.12);metal=mat('Frame',(.1,.18,.22),1,0)
  def mesh(name,edge,material,height):
   m=UsdGeom.Mesh.Define(stage,ROOT+'/'+name);m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True)
   p=[]
   for v in edge:p.extend([Gf.Vec3f(v[0],bottom,v[2]),Gf.Vec3f(v[0],bottom+height,v[2])])
   m.CreatePointsAttr(Vt.Vec3fArray(p));m.CreateFaceVertexCountsAttr(Vt.IntArray([4]*(len(edge)-1)));idx=[]
   for i in range(len(edge)-1):idx.extend([2*i,2*i+1,2*i+3,2*i+2])
   m.CreateFaceVertexIndicesAttr(Vt.IntArray(idx));UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(material);return m
  for side in (0,1):
   edge=verts[side::2];mesh('Glass_%d'%side,edge,glass,top-bottom)
   opposite=verts[1-side::2];inside=[]
   for v,o in zip(edge,opposite):
    direction=Gf.Vec3d(o[0]-v[0],0,o[2]-v[2]);direction.Normalize();inside.append(v+direction*3.)
   fill=mesh('Fill_%d'%side,inside,fillmat,15)
   for t,r in zip(times,rises):
    h=15+r*.5
    if not 0<h<top-bottom:raise RuntimeError('Fill extends outside the side glass.')
    arr=[]
    for v in inside:arr.extend([Gf.Vec3f(v[0],bottom,v[2]),Gf.Vec3f(v[0],bottom+h,v[2])])
    fill.GetPointsAttr().Set(Vt.Vec3fArray(arr),Usd.TimeCode(t))
   for i in range(0,len(edge),4):
    v=edge[i];c=UsdGeom.Cube.Define(stage,ROOT+'/Post_%d_%02d'%(side,i));c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(v[0],(top+bottom)/2,v[2]));c.AddScaleOp().Set(Gf.Vec3f(4,top-bottom,4));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(metal)
  stage.GetPrimAtPath(ROOT).SetCustomDataByKey('description','Illustrative glass fill: 0.5x change in modeled water height since 2030; not physical water.')
  if wa.GetTimeSamples()!=times or any(abs(wa.Get(t)[1]-initial[1]-r)>.0001 for t,r in zip(times,rises)):raise RuntimeError('Existing water animation unexpectedly changed.')
  print('Curved side-pavement glass added; stage is not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Rollback failed; do not save the stage.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running the script.')
 apply(omni.usd.get_context().get_stage())
