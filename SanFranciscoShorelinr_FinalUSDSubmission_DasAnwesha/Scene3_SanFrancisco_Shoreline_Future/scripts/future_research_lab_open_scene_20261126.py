"""Preview a camera-facing floating climate research lab on the open stage.

Preserves the existing characters, their authored motion, and sea-level curve.
The little screen illustrates the scene's existing projection; it is not live
sensor data. Does not save the stage or change fog or render settings.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

PODIUM=Sdf.Path('/Separate_Scientist_Podium_20261126')
WATER=Sdf.Path('/World/Water')
CAMERA=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
LAB=PODIUM.AppendChild('Future_Research_Lab_20261126')
FRAMES=(0,160,320,480,640,800,960,1120,1240)

# Open monoline lettering (local YZ plane, viewed from +X).
STROKES={
 'A':[[(0,0),(.5,1),(1,0)],[(.2,.4),(.8,.4)]],
 'B':[[(0,0),(0,1),(.65,1),(.85,.85),(.65,.55),(0,.55)],[(.65,.55),(.9,.38),(.85,.13),(.65,0),(0,0)]],
 'C':[[(.9,.9),(.7,1),(.2,1),(0,.8),(0,.2),(.2,0),(.7,0),(.9,.1)]],
 'E':[[(.9,1),(0,1),(0,0),(.9,0)],[(0,.5),(.7,.5)]],
 'L':[[(0,1),(0,0),(.9,0)]],
 'R':[[(0,0),(0,1),(.65,1),(.85,.85),(.85,.65),(.65,.5),(0,.5)],[(.4,.5),(.95,0)]],
 'S':[[(.9,.9),(.7,1),(.15,1),(0,.8),(.1,.57),(.8,.43),(.9,.2),(.75,0),(.2,0),(0,.1)]],
 'V':[[(0,1),(.5,0),(1,1)]],
 '0':[[(.2,0),(.8,0),(1,.2),(1,.8),(.8,1),(.2,1),(0,.8),(0,.2),(.2,0)]],
 '1':[[(.25,.75),(.55,1),(.55,0)],[(.2,0),(.9,0)]],
 '2':[[(0,.8),(.2,1),(.8,1),(1,.8),(1,.65),(0,0),(1,0)]],
 '3':[[(0,1),(1,1),(.55,.55),(1,.4),(1,.15),(.8,0),(.1,0)]],
 ' ':[],
}

def _prim(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element missing: '+str(path))
 return p

def _bounds(stage,path,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(_prim(stage,path)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b

def _material(stage,path,color,emission=(0,0,0),metal=.0,rough=.6):
 m=UsdShade.Material.Define(stage,path);s=UsdShade.Shader.Define(stage,path.AppendChild('Surface'));s.CreateIdAttr('UsdPreviewSurface')
 for name,typ,value in (('diffuseColor',Sdf.ValueTypeNames.Color3f,Gf.Vec3f(*color)),('emissiveColor',Sdf.ValueTypeNames.Color3f,Gf.Vec3f(*emission)),('metallic',Sdf.ValueTypeNames.Float,metal),('roughness',Sdf.ValueTypeNames.Float,rough)):s.CreateInput(name,typ).Set(value)
 m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m

def _bind(prim,mat):
 if not UsdShade.MaterialBindingAPI.Apply(prim).Bind(mat):raise RuntimeError('Cannot bind lab material.')

def _cube(stage,path,pos,size,mat):
 c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));_bind(c.GetPrim(),mat);return c

def _curve(stage,path,lines,mat,width=1.2):
 c=UsdGeom.BasisCurves.Define(stage,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic')
 c.CreateCurveVertexCountsAttr(Vt.IntArray([len(l) for l in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for line in lines for p in line]))
 c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);_bind(c.GetPrim(),mat);return c

def _text(stage,path,value,x,z,y,height,mat):
 lines=[];width=height*.62;spacing=height*.82
 for i,ch in enumerate(value):
  if ch not in STROKES:raise RuntimeError('Unsupported lab label '+ch)
  for stroke in STROKES[ch]:lines.append([(x,y+sy*height,z-i*spacing-sx*width) for sx,sy in stroke])
 if lines:_curve(stage,path,lines,mat,max(.9,height*.11))

def _samples(stage):
 a=_prim(stage,WATER).GetAttribute('xformOp:translate')
 if not a or a.Get(0) is None:raise RuntimeError('Water rise animation is missing.')
 base=float(a.Get(0)[1]);values=[(t,float(a.Get(t)[1])-base) for t in FRAMES]
 if any(not math.isfinite(v) or v<-.01 for _,v in values) or values[-1][1]<1:raise RuntimeError('Unexpected water rise values.')
 return values

def apply(stage):
 if not stage:raise RuntimeError('Open the waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer.')
 if stage.GetPrimAtPath(LAB):raise RuntimeError('This lab preview is already present.')
 if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up scene measured in centimeters.')
 root=_prim(stage,PODIUM);_prim(stage,CAMERA);platform=PODIUM.AppendPath('Deck/Platform');floats=[PODIUM.AppendPath('Deck/Float_%d'%i) for i in (0,1)]
 for path in floats:
  p=_prim(stage,path)
  if not p.IsA(UsdGeom.Cube) or not p.GetAttribute('xformOp:translate') or not p.GetAttribute('xformOp:scale'):raise RuntimeError('Research deck floats differ from expected.')
 yaw=root.GetAttribute('xformOp:rotateY:workFacingWaterfront')
 if not yaw or yaw.GetTimeSamples():raise RuntimeError('Research platform orientation differs from the expected scene.')
 values=_samples(stage);water0=_bounds(stage,WATER,0).GetMax()[1];floor0=_bounds(stage,platform,0).GetMax()[1]
 # The platform and water must continue rising together so pontoons remain in contact.
 for t in FRAMES:
  if abs((_bounds(stage,platform,t).GetMax()[1]-_bounds(stage,WATER,t).GetMax()[1])-(floor0-water0))>1.5:raise RuntimeError('Deck no longer follows the water at frame '+str(t))
  if floor0-water0<30 or floor0-water0>300:raise RuntimeError('Unexpected research deck height.')
 matrix=UsdGeom.XformCache(0);eye=matrix.GetLocalToWorldTransform(_prim(stage,CAMERA)).ExtractTranslation();center=matrix.GetLocalToWorldTransform(root).ExtractTranslation()
 direction=eye-center
 if math.hypot(direction[0],direction[2])<1:raise RuntimeError('Camera orientation unavailable.')
 angle=math.degrees(math.atan2(-direction[2],direction[0]))
 # Existing platform top is local Y=0; pontoons meet its underside at -20.
 pontoon_height=floor0-20.-(water0-25.)
 if not 40.<pontoon_height<320.:raise RuntimeError('Calculated pontoon height is not suitable.')
 before=layer.ExportToString()
 try:
  yaw.Set(float(angle))
  for path in floats:
   p=_prim(stage,path);tr=p.GetAttribute('xformOp:translate');sc=p.GetAttribute('xformOp:scale');v=tr.Get();q=sc.Get()
   tr.Set(type(v)(v[0],-20.-pontoon_height/2.,v[2]));sc.Set(type(q)(q[0],pontoon_height,q[2]))
  UsdGeom.Xform.Define(stage,LAB);looks=LAB.AppendChild('Looks');UsdGeom.Scope.Define(stage,looks)
  frame=_material(stage,looks.AppendChild('Metal'),(.22,.28,.31),metal=.55,rough=.36)
  body=_material(stage,looks.AppendChild('Equipment'),(.045,.075,.09),metal=.15,rough=.42)
  screen=_material(stage,looks.AppendChild('Screen'),(.008,.026,.04),emission=(.004,.018,.028),rough=.48)
  blue=_material(stage,looks.AppendChild('Cyan'),(.04,.50,.58),emission=(.02,.24,.28),rough=.45)
  white=_material(stage,looks.AppendChild('Lettering'),(.68,.8,.81),emission=(.08,.12,.12),rough=.55)
  orange=_material(stage,looks.AppendChild('Scenario'),(.88,.40,.12),emission=(.2,.055,.01),rough=.45)
  # A compact display at the rear edge provides context without blocking people.
  _cube(stage,LAB.AppendChild('DataWall'),(-230,177,0),(10,150,370),frame)
  _cube(stage,LAB.AppendChild('DataWallFace'),(-224.2,177,0),(2,138,358),screen)
  for z in (-190,190):_cube(stage,LAB.AppendChild('Post_'+('L' if z<0 else 'R')),(-235,128,z),(9,256,9),frame)
  _cube(stage,LAB.AppendChild('TopRail'),(-235,255,0),(9,9,390),frame)
  _text(stage,LAB.AppendChild('Title'),'SEA LEVEL LAB',-222.8,115,214,22,white)
  _cube(stage,LAB.AppendChild('TitleUnderline'),(-222,207,0),(1.5,2,320),blue)
  # An honest indicator: the same authored water scenario, 2030 to 2100.
  _cube(stage,LAB.AppendChild('GraphAxisVertical'),(-221.5,155,148),(1.5,76,2),white)
  _cube(stage,LAB.AppendChild('GraphAxisHorizontal'),(-221.5,118,3),(1.5,2,292),white)
  maxrise=max(v for _,v in values);endtime=float(FRAMES[-2]);line=[]
  for t,rise in values[:-1]:line.append((-220.5,120.+min(1.,rise/maxrise)*70.,145.-290.*t/endtime))
  _curve(stage,LAB.AppendChild('ProjectionCurve'),[line],blue,2.2)
  _text(stage,LAB.AppendChild('StartYear'),'2030',-220,145,195,9,white)
  _text(stage,LAB.AppendChild('EndYear'),'2100',-220,-112,195,9,white)
  dot=UsdGeom.Sphere.Define(stage,LAB.AppendChild('ScenarioMarker'));dot.CreateRadiusAttr(4.5);move=dot.AddTranslateOp();_bind(dot.GetPrim(),orange)
  for t,rise in values:move.Set(Gf.Vec3d(-218.,120.+min(1.,rise/maxrise)*70.,145.-290.*min(1.,t/endtime)),Usd.TimeCode(t))
  # A side equipment console is separated from the scientists and main table.
  _cube(stage,LAB.AppendChild('SideConsole'),(35,40,-135),(105,80,105),body)
  _cube(stage,LAB.AppendChild('SideConsoleTrim'),(35,82,-135),(108,4,108),frame)
  _cube(stage,LAB.AppendChild('SideConsoleDisplay'),(89,109,-135),(4,54,95),screen)
  for i in range(4):
   z=-168+i*22;h=13+i*7
   _cube(stage,LAB.AppendChild('InstrumentBar_%02d'%i),(92,86+h/2,z),(2,h,6),blue)
  for z in (-232,232):_cube(stage,LAB.AppendChild('DeckLight_'+('L' if z<0 else 'R')),(0,1,z),(435,2,3),blue)
  # Validate actual surface contact over the full sea-rise timeline.
  for t in FRAMES:
   top=_bounds(stage,WATER,t).GetMax()[1]
   for path in floats:
    b=_bounds(stage,path,t)
    if not (b.GetMin()[1]<=top-20. and b.GetMax()[1]>top+20.):raise RuntimeError('A pontoon does not intersect the modeled water at frame '+str(t))
  if _bounds(stage,LAB,0).GetMax()[1]<_bounds(stage,platform,0).GetMax()[1]+200:raise RuntimeError('Research display height is unexpected.')
  print('Future research lab preview applied. Pontoons intersect the water; lab faces the presentation camera. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Could not restore scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
