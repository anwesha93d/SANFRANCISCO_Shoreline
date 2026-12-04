"""Show a water-level alert after the survey drone lifts off the water.

Illustrative story graphic; it does not imply a real sensor measurement.
Run once with playback paused. The open scene is never saved automatically.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Drone_Water_Level_Alert_20261129'
DRONE='/Future_Aerial_And_Manta_20261128/Survey_Drone'
CAMERA='/Waterfront_Full_View_Camera_20261123'
WATER='/World/Water'

FONT={
 'A':['01110','10001','10001','11111','10001','10001','10001'],
 'E':['11111','10000','10000','11110','10000','10000','11111'],
 'G':['01111','10000','10000','10111','10001','10001','01111'],
 'I':['11111','00100','00100','00100','00100','00100','11111'],
 'L':['10000','10000','10000','10000','10000','10000','11111'],
 'N':['10001','11001','11001','10101','10011','10011','10001'],
 'R':['11110','10001','10001','11110','10100','10010','10001'],
 'S':['01111','10000','10000','01110','00001','00001','11110'],
 'T':['11111','00100','00100','00100','00100','00100','00100'],
 'V':['10001','10001','10001','10001','10001','01010','00100'],
 'W':['10001','10001','10001','10101','10101','11011','10001'],
 ' ':['00000']*7,
}

def need(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def apply(s):
 if not s:raise RuntimeError('Open the future scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('The drone water-level alert is already present.')
 if UsdGeom.GetStageUpAxis(s)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(s)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 drone,cam,water=[need(s,p) for p in (DRONE,CAMERA,WATER)];motion=drone.GetAttribute('xformOp:translate');wa=water.GetAttribute('xformOp:translate')
 if not motion or len(motion.GetTimeSamples())<10 or not wa or len(wa.GetTimeSamples())<2:raise RuntimeError('The existing drone or water animation is missing.')
 start,end=float(s.GetStartTimeCode()),float(s.GetEndTimeCode())
 if end<=start:raise RuntimeError('The timeline is empty.')
 keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in keys];dk=motion.GetTimeSamples();drone_values=[motion.Get(t) for t in dk]
 times=sorted(set([start,end]+dk+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*p for p in (.78,.79,.93,.94)]))
 before=layer.ExportToString()
 try:
  root=UsdGeom.Xform.Define(s,MARK);visible=UsdGeom.Imageable(root).GetVisibilityAttr();visible.Set('invisible')
  def mat(name,color,emission,opacity):
   m=UsdShade.Material.Define(s,MARK+'/'+name);sh=UsdShade.Shader.Define(s,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.35);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m
  panel=mat('DarkGlass',(.012,.035,.045),(.002,.006,.008),.80);gold=mat('AmberGlyphs',(1.,.52,.12),(.95,.34,.035),1.);red=mat('AlertAccent',(1.,.10,.015),(.8,.045,.004),1.)
  mesh=UsdGeom.Mesh.Define(s,MARK+'/Panel');mesh.CreateFaceVertexCountsAttr(Vt.IntArray([4]));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([0,1,2,3]));mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(panel)
  def lines(name,material):
   c=UsdGeom.BasisCurves.Define(s,MARK+'/'+name);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateWidthsAttr(Vt.FloatArray([2.2]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(material);return c
  glyph=lines('Lettering',gold);frame=lines('Border',red)
  # Pixel glyphs are short horizontal segments; they remain readable at a
  # distance and are not a live measurement or dynamically calculated alert.
  strokes=[]
  for row,text in enumerate(('WATER LEVEL','RISING ALERT')):
   unit=2.25;total=len(text)*6*unit-unit;left=-total/2;top=25-row*25
   for col,ch in enumerate(text):
    for yy,pattern in enumerate(FONT[ch]):
     run=None
     for xx in range(6):
      on=xx<5 and pattern[xx]=='1'
      if on and run is None:run=xx
      if not on and run is not None:
       strokes.append(((left+(col*6+run)*unit,top-yy*unit),(left+(col*6+xx)*unit,top-yy*unit)));run=None
  glyph.CreateCurveVertexCountsAttr(Vt.IntArray([2]*len(strokes)));frame.CreateCurveVertexCountsAttr(Vt.IntArray([5]))
  for t in times:
   p=(t-start)/(end-start);c=UsdGeom.XformCache(Usd.TimeCode(t));origin=c.GetLocalToWorldTransform(drone).ExtractTranslation()+Gf.Vec3d(0,130,0);cm=c.GetLocalToWorldTransform(cam);right=cm.TransformDir(Gf.Vec3d(1,0,0));up=cm.TransformDir(Gf.Vec3d(0,1,0));right.Normalize();up.Normalize()
   def point(x,y):return origin+right*x+up*y
   corners=[point(-93,-30),point(93,-30),point(93,34),point(-93,34)]
   mesh.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*x) for x in corners]),Usd.TimeCode(t))
   frame.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*x) for x in corners+[corners[0]]]),Usd.TimeCode(t))
   glyph.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*point(x,y)) for stroke in strokes for x,y in stroke]),Usd.TimeCode(t))
   visible.Set('inherited' if .79<=p<.94 else 'invisible',Usd.TimeCode(t))
  if wa.GetTimeSamples()!=keys or [wa.Get(t) for t in keys]!=water_values or motion.GetTimeSamples()!=dk or [motion.Get(t) for t in dk]!=drone_values:raise RuntimeError('Water or drone motion changed unexpectedly.')
  root.GetPrim().SetCustomDataByKey('description','Illustrative water level rising alert; not a live sensor or real-time measurement.')
  print('Drone water-level alert is ready. The scene has not been saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
