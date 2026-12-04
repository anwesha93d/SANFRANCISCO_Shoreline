"""Enhance the existing lab on the open USD stage; no scene file is saved.

The gangway and hologram animation are illustrative scene geometry, not a
physics simulation or live sensor measurements. Pause playback before running.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

P=Sdf.Path('/Separate_Scientist_Podium_20261126')
LAB=P.AppendChild('Future_Research_Lab_20261126')
STATION=P.AppendChild('ResearchStation')
WATER=Sdf.Path('/World/Water')
DECK=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001')
CAM=Sdf.Path('/Waterfront_Full_View_Camera_20261123')
ROOT=Sdf.Path('/Research_Lab_Connector_And_Holograms_20261126')
HOLO=P.AppendChild('Holographic_Research_20261126')
FRAMES=tuple(range(0,1241,80))
ENDRAILS=[Sdf.Path('/World/Waterfront_Reference_Models/Overlook_end_rail'+suffix) for suffix in ('','_001','_002')]

def prim(s,p):
 q=s.GetPrimAtPath(p)
 if not q:raise RuntimeError('Required scene element is missing: '+str(p))
 return q
def bounds(s,p,t):
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(prim(s,p)).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(p))
 return b
def cube(s,path,pos,size,mat):
 c=UsdGeom.Cube.Define(s,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
def material(s,path,color,emit):
 m=UsdShade.Material.Define(s,path);sh=UsdShade.Shader.Define(s,path.AppendChild('Shader'));sh.CreateIdAttr('UsdPreviewSurface')
 for n,v in (('diffuseColor',color),('emissiveColor',emit)):sh.CreateInput(n,Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*v))
 sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.45);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
def curve(s,path,lines,mat,width):
 c=UsdGeom.BasisCurves.Define(s,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([len(x) for x in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*p) for l in lines for p in l]));c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
def hide(s,path):UsdGeom.Imageable(prim(s,path)).MakeInvisible()
def centered_cube(s,path,mat):return cube(s,path,(0,0,0),(1,1,1),mat)
def set_cube(c,mid,size,t):
 c.GetPrim().GetAttribute('xformOp:translate').Set(Gf.Vec3d(*mid),Usd.TimeCode(t));c.GetPrim().GetAttribute('xformOp:scale').Set(Gf.Vec3f(*size),Usd.TimeCode(t))
def build(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before running.')
 if s.GetPrimAtPath(ROOT) or s.GetPrimAtPath(HOLO):raise RuntimeError('This enhancement is already present.')
 if UsdGeom.GetStageUpAxis(s)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1e-8:raise RuntimeError('Expected a Y-up scene measured in centimeters.')
 for p in (LAB,P,WATER,DECK,CAM,STATION,P.AppendPath('Deck/SideRail_L'))+tuple(ENDRAILS):prim(s,p)
 names=('ScreenStand','InstrumentScreen')+tuple('Graph_%d'%i for i in range(5))
 for n in names:
  q=prim(s,STATION.AppendChild(n))
  for attr in ('xformOp:translate','xformOp:scale'):
   a=q.GetAttribute(attr)
   if not a or a.GetTimeSamples():raise RuntimeError('Unexpected worktable monitor transform: '+n)
 # The gangway follows both measured decks. Check endpoints before changing anything.
 for t in FRAMES:
  d=bounds(s,DECK,t);p=bounds(s,P.AppendPath('Deck/Platform'),t)
  if abs(d.GetMax()[1]-p.GetMax()[1])>20:raise RuntimeError('Deck elevations are incompatible at frame '+str(t))
  if d.GetMax()[0]-d.GetMin()[0]<500:raise RuntimeError('Waterfront deck layout differs from expected.')
 before=layer.ExportToString()
 try:
  UsdGeom.Xform.Define(s,ROOT);UsdGeom.Xform.Define(s,HOLO)
  looks=ROOT.AppendChild('Looks');UsdGeom.Scope.Define(s,looks)
  metal=material(s,looks.AppendChild('Metal'),(.14,.19,.23),(.0,.0,.0))
  light=material(s,looks.AppendChild('CyanLight'),(.06,.62,.69),(.02,.35,.38))
  gold=material(s,looks.AppendChild('WarmLight'),(.8,.48,.15),(.18,.07,.01))
  # Lower the existing compact screen and its graphics as a single assembly.
  for n in names:
   q=prim(s,STATION.AppendChild(n));tr=q.GetAttribute('xformOp:translate');sc=q.GetAttribute('xformOp:scale');v=tr.Get();sz=sc.Get()
   if n=='ScreenStand':y,h=90.,12.
   else:y,h=110.+(float(v[1])-134.)*.55,float(sz[1])*.55
   tr.Set(type(v)(v[0],y,v[2]));sc.Set(type(sz)(sz[0],h,sz[2]))
  # An opening on the laboratory side; the remaining rails still protect the deck.
  hide(s,P.AppendPath('Deck/SideRail_L'))
  cube(s,HOLO.AppendChild('EntryRailShort'),(-230,105,-247),(40,6,6),metal)
  cube(s,HOLO.AppendChild('EntryRailLong'),(85,105,-247),(330,6,6),metal)
  # Replace only the three waterfront end rails, leaving the existing posts intact.
  for p in ENDRAILS:hide(s,p)
  replacement=[centered_cube(s,ROOT.AppendChild('WaterfrontRail_%d'%i),metal) for i in range(3)]
  deck=UsdGeom.Mesh.Define(s,ROOT.AppendChild('Gangway'));deck.CreateFaceVertexCountsAttr(Vt.IntArray([4]*6));deck.CreateFaceVertexIndicesAttr(Vt.IntArray([0,1,2,3,4,7,6,5,0,4,5,1,1,5,6,2,2,6,7,3,3,7,4,0]));deck.CreateSubdivisionSchemeAttr('none');UsdShade.MaterialBindingAPI.Apply(deck.GetPrim()).Bind(metal)
  rails=[UsdGeom.BasisCurves.Define(s,ROOT.AppendChild('GangwayRail_%d'%i)) for i in range(2)]
  for c in rails:
   c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([2,2,2]));c.CreateWidthsAttr(Vt.FloatArray([4.]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(light)
  for t in FRAMES:
   xf=UsdGeom.XformCache(Usd.TimeCode(t)).GetLocalToWorldTransform(prim(s,P));start=xf.Transform(Gf.Vec3d(-145,0,-250));db=bounds(s,DECK,t);end=Gf.Vec3d(242,db.GetMax()[1],db.GetMax()[2]-18)
   diff=end-start;horizontal=Gf.Vec3d(diff[0],0,diff[2]);length=horizontal.GetLength()
   if not 150<length<2000:raise RuntimeError('Gangway length is unexpected at frame '+str(t))
   side=Gf.Vec3d(-horizontal[2]/length,0,horizontal[0]/length)*40.;a=start-horizontal/length*20.;b=end+horizontal/length*20.
   points=[a-side,a+side,b+side,b-side];points += [v-Gf.Vec3d(0,12,0) for v in points]
   deck.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*v) for v in points]),Usd.TimeCode(t))
   for i,sign in enumerate((-1,1)):
    x=a+side*sign;y=b+side*sign;up=Gf.Vec3d(0,100,0)
    rails[i].CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*v) for v in (x+up,y+up,x,x+up,y,y+up)]),Usd.TimeCode(t))
   for i,p in enumerate(ENDRAILS):
    rb=bounds(s,p,t);lo,hi=rb.GetMin(),rb.GetMax();stop=190.;set_cube(replacement[i],((lo[0]+stop)/2,(lo[1]+hi[1])/2,(lo[2]+hi[2])/2),(stop-lo[0],hi[1]-lo[1],hi[2]-lo[2]),t)
  # Holograms sit over the side equipment, away from both faces and the path.
  cube(s,HOLO.AppendChild('ProjectorBase'),(35,86,-135),(100,5,95),metal)
  ring=[]
  for radius,y in ((30,97),(41,100),(40,137)):
   ring.append([(35+radius*math.cos(2*math.pi*i/48),y,-135+radius*math.sin(2*math.pi*i/48)) for i in range(49)])
  curve(s,HOLO.AppendChild('ProjectorRings'),ring,light,1.4)
  globe=UsdGeom.Xform.Define(s,HOLO.AppendChild('Globe'));move=globe.AddRotateYOp()
  for t in FRAMES:move.Set(float(360*t/1240),Usd.TimeCode(t))
  lines=[];cx,cy,cz=35,177,-135;r=32
  for angle in (0,math.pi/3,2*math.pi/3):
   lines.append([(cx+r*math.cos(2*math.pi*i/48)*math.cos(angle),cy+r*math.sin(2*math.pi*i/48),cz+r*math.cos(2*math.pi*i/48)*math.sin(angle)) for i in range(49)])
  for lat in (-.5,0,.5):
   rad=r*math.cos(lat);lines.append([(cx+rad*math.cos(2*math.pi*i/48),cy+r*math.sin(lat),cz+rad*math.sin(2*math.pi*i/48)) for i in range(49)])
  # Rotate around globe center rather than the lab origin.
  gprim=globe.GetPrim();gprim.GetAttribute('xformOp:rotateY').Clear();UsdGeom.Xformable(gprim).ClearXformOpOrder();a=UsdGeom.Xformable(gprim).AddTranslateOp();a.Set(Gf.Vec3d(cx,cy,cz));rot=UsdGeom.Xformable(gprim).AddRotateYOp()
  for t in FRAMES:rot.Set(float(360*t/1240),Usd.TimeCode(t))
  lines=[[(x-cx,y-cy,z-cz) for x,y,z in line] for line in lines]
  curve(s,HOLO.AppendPath('Globe/Grid'),lines,light,1.1)
  for i in range(4):
   h=18+i*9;bar=cube(s,HOLO.AppendChild('DataColumn_%d'%i),(35,143+h/2,-195+i*15),(2,h,5),gold if i==3 else light)
   op=bar.GetPrim().GetAttribute('xformOp:scale');base=op.Get()
   for t in FRAMES:op.Set(Gf.Vec3f(base[0],max(2.,base[1]*(.65+.35*math.sin(t/160+i)**2)),base[2]),Usd.TimeCode(t))
  print('Research lab enhancements applied. Scene is not saved.')
 except Exception:
  if not layer.ImportFromString(before) or layer.ExportToString()!=before:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 build(omni.usd.get_context().get_stage())
