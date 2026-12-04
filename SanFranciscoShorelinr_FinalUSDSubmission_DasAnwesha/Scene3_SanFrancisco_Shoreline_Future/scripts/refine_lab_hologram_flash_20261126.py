"""Separate the lab graph from its hologram and animate the hologram glow.

Run on the open stage, with playback paused, after the lab enhancement script.
The graph and its moving marker retain their original scenario values and timing.
This script changes no water, fog, cameras, or stage files.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

P=Sdf.Path('/Separate_Scientist_Podium_20261126')
LAB=P.AppendChild('Future_Research_Lab_20261126')
HOLO=P.AppendChild('Holographic_Research_20261126')
GRID=HOLO.AppendPath('Globe/Grid')
CAM=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
MARK=HOLO.AppendChild('HologramFlash_20261126')
FACTOR=.70
ANCHOR=145.

def required(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required lab element missing: '+str(path))
 return p
def remap(v):return ANCHOR+(float(v)-ANCHOR)*FACTOR
def screen_projection(s,path,points,t):
 p=required(s,path);cache=UsdGeom.XformCache(Usd.TimeCode(t));xf=cache.GetLocalToWorldTransform(p)
 c=UsdGeom.Camera(required(s,CAM)).GetCamera(Usd.TimeCode(t));vp=c.frustum.ComputeViewMatrix()*c.frustum.ComputeProjectionMatrix();out=[]
 for v in points:
  w=xf.Transform(Gf.Vec3d(*v));q=Gf.Vec4d(w[0],w[1],w[2],1)*vp
  if q[3]<=0:raise RuntimeError('The research lab is behind the presentation camera.')
  out.append((q[0]/q[3],q[1]/q[3]))
 return out
def assert_clear(s,t):
 grid=UsdGeom.BasisCurves(required(s,GRID)).GetPointsAttr().Get(t)
 globe=screen_projection(s,GRID,grid,t)
 left=min(p[0] for p in globe)
 for n in ('ProjectionCurve','EndYear'):
  path=LAB.AppendChild(n);curve=UsdGeom.BasisCurves(required(s,path));points=curve.GetPointsAttr().Get(t)
  graph=screen_projection(s,path,points,t)
  if max(p[0] for p in graph)>left-.006:raise RuntimeError('The graph still overlaps the hologram at frame '+str(t))
 marker=required(s,LAB.AppendChild('ScenarioMarker'));point=screen_projection(s,marker.GetPath(),[(0,0,0)],t)[0]
 if point[0]>left-.010:raise RuntimeError('The moving graph marker overlaps the hologram at frame '+str(t))
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The hologram refinement is already applied.')
 for p in (LAB,HOLO,GRID,CAM,LAB.AppendChild('ProjectionCurve'),LAB.AppendChild('EndYear'),LAB.AppendChild('GraphAxisHorizontal'),LAB.AppendChild('ScenarioMarker')):required(s,p)
 attrs=[]
 for n in ('ProjectionCurve','EndYear'):
  a=UsdGeom.BasisCurves(required(s,LAB.AppendChild(n))).GetPointsAttr()
  if not a or a.GetTimeSamples() or not a.Get():raise RuntimeError('The graph layout has changed unexpectedly: '+n)
  attrs.append(a)
 axis=required(s,LAB.AppendChild('GraphAxisHorizontal'));atr=axis.GetAttribute('xformOp:translate');asc=axis.GetAttribute('xformOp:scale')
 marker=required(s,LAB.AppendChild('ScenarioMarker')).GetAttribute('xformOp:translate')
 if not atr or not asc or atr.GetTimeSamples() or asc.GetTimeSamples() or not marker or not marker.GetTimeSamples():raise RuntimeError('The graph animation differs from expected.')
 for a in attrs:
  if not 100.<max(p[2] for p in a.Get()) or min(p[2] for p in a.Get())>0:
   if a is attrs[0]:raise RuntimeError('The graph already seems to have a different layout.')
 start=float(s.GetStartTimeCode());end=float(s.GetEndTimeCode())
 if not math.isfinite(start+end) or end<=start or end-start>100000:raise RuntimeError('Unexpected timeline range.')
 before=layer.ExportToString()
 try:
  for a in attrs:a.Set(Vt.Vec3fArray([Gf.Vec3f(p[0],p[1],remap(p[2])) for p in a.Get()]))
  v=atr.Get();q=asc.Get();atr.Set(type(v)(v[0],v[1],remap(v[2])));asc.Set(type(q)(q[0],q[1],q[2]*FACTOR))
  default=marker.Get(Usd.TimeCode.Default())
  if default is not None:marker.Set(type(default)(default[0],default[1],remap(default[2])))
  for t in marker.GetTimeSamples():
   v=marker.Get(t);marker.Set(type(v)(v[0],v[1],remap(v[2])),Usd.TimeCode(t))
  # A private material ensures the globe flashes without flashing gangway rails.
  UsdGeom.Scope.Define(s,MARK);mat=UsdShade.Material.Define(s,MARK.AppendChild('GlobeGlow'));shader=UsdShade.Shader.Define(s,MARK.AppendPath('GlobeGlow/Surface'));shader.CreateIdAttr('UsdPreviewSurface')
  diffuse=shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f);emission=shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f);opacity=shader.CreateInput('opacity',Sdf.ValueTypeNames.Float)
  shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.35);mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
  def sample(t,default=False):
   # Soft pulse with a short brighter flare; it never disappears completely.
   phase=(t-start)/120.;pulse=.5+.5*math.cos(2*math.pi*phase);spark=max(0.,math.cos(2*math.pi*phase))**12
   strength=.18+.55*pulse+.27*spark;tc=Usd.TimeCode.Default() if default else Usd.TimeCode(t)
   diffuse.Set(Gf.Vec3f(.035,.30+.35*strength,.36+.40*strength),tc)
   emission.Set(Gf.Vec3f(.015*strength,.35*strength,.55*strength),tc)
   opacity.Set(float(.45+.55*strength),tc)
  sample(start,True)
  t=start
  while t<end:sample(t);t+=10.
  sample(end)
  UsdShade.MaterialBindingAPI.Apply(required(s,GRID)).Bind(mat)
  for i in range(17):assert_clear(s,start+(end-start)*i/16.)
  print('Hologram refinement applied: graph separated and globe glow animated. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Could not restore the scene. Do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
