"""Replace the drone blob with a transparent HUD and isolate its blink lights.

Run once on the open Future scene after the skater/water-hologram update, with
playback paused. The alert is illustrative, not a sensor measurement. This
does not save the stage or change the sea-level data or drone flight paths.
"""
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

MARK='/Future_Transparent_Drone_Screen_Subtle_Lights_20261129'
PREV='/Future_Skater_And_Water_Hologram_20261129'
OLD_BLOB=PREV+'/WaterRiseBlob'
OLD_ALERT='/Future_Drone_Water_Level_Alert_20261129'
OLD_LIGHT=PREV+'/SynchronizedDroneAmber'
DRONE='/Future_Aerial_And_Manta_20261128/Survey_Drone'
PATROL='/Future_Visible_Manta_Research_Robot_20261128/Craft'
CAMERA='/Waterfront_Full_View_Camera_20261123'
WATER='/World/Water'
SKATER='/Future_Broad_Sidewalk_Riders_20261129/Skateboarder'

# Narrow, single-stroke glyphs to match the linework on the lab screens.
FONT={
 'A':[[(0,0),(.5,1),(1,0)],[(.2,.4),(.8,.4)]],
 'C':[[(1,.9),(.8,1),(.2,1),(0,.8),(0,.2),(.2,0),(.8,0),(1,.1)]],
 'E':[[(1,1),(0,1),(0,0),(1,0)],[(0,.5),(.8,.5)]],
 'F':[[(0,0),(0,1),(1,1)],[(0,.5),(.8,.5)]],
 'G':[[(1,.85),(.8,1),(.2,1),(0,.8),(0,.2),(.2,0),(.9,0),(.9,.45),(.55,.45)]],
 'I':[[(.15,1),(.85,1)],[(.5,1),(.5,0)],[(.15,0),(.85,0)]],
 'L':[[(0,1),(0,0),(1,0)]],
 'N':[[(0,0),(0,1),(1,0),(1,1)]],
 'R':[[(0,0),(0,1),(.75,1),(1,.8),(.75,.52),(0,.52)],[(.5,.52),(1,0)]],
 'S':[[(1,.9),(.8,1),(.2,1),(0,.8),(.15,.55),(.85,.45),(1,.2),(.8,0),(.2,0),(0,.1)]],
 'T':[[(0,1),(1,1)],[(.5,1),(.5,0)]],
 'V':[[(0,1),(.5,0),(1,1)]],
 'W':[[(0,1),(.15,0),(.5,.5),(.85,0),(1,1)]],
 '!':[[(.5,1),(.5,.25)],[(.5,.04),(.5,0)]],
 ' ':[],
}

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def hide(prim):
 a=UsdGeom.Imageable(prim).GetVisibilityAttr();a.Set('invisible')
 for t in a.GetTimeSamples():a.Set('invisible',Usd.TimeCode(t))

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The transparent drone screen update is already present.')
 if not stage.GetPrimAtPath(PREV):raise RuntimeError('Apply the skateboarder and water-hologram update first.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 drone,patrol,camera,water,skater=[need(stage,p) for p in (DRONE,PATROL,CAMERA,WATER,SKATER)]
 need(stage,OLD_BLOB)
 wa=water.GetAttribute('xformOp:translate');skmove=skater.GetAttribute('xformOp:translate')
 if not wa or len(wa.GetTimeSamples())<2 or not skmove:raise RuntimeError('The water or skater animation is missing.')
 water_keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_keys];skater_keys=skmove.GetTimeSamples();skater_values=[skmove.Get(t) for t in skater_keys]
 drone_attrs=[]
 for p in (drone,patrol):
  for op in UsdGeom.Xformable(p).GetOrderedXformOps():
   a=op.GetAttr();keys=a.GetTimeSamples();drone_attrs.append((a,keys,[a.Get(t) for t in keys]))
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 times=sorted(set([start,end]+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*v for v in (.45,.48,.62,.72)]+drone.GetAttribute('xformOp:translate').GetTimeSamples()))
 # Capture only geometry using the old synchronized shader. Rebinding the
 # larger pieces to a steady material stops the whole craft pulsing.
 all_lenses=[];steady=[]
 for base,prim in ((DRONE,drone),(PATROL,patrol)):
  for i in range(4):all_lenses.append(need(stage,base+'/Blinking_Sensors_20261129/Lens_%d'%i))
  for p in Usd.PrimRange(prim):
   if not p.IsA(UsdGeom.Gprim):continue
   mat=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
   if mat and str(mat.GetPath())==OLD_LIGHT and '/Blinking_Sensors_20261129/Lens_' not in str(p.GetPath()):steady.append(p)
 if len(steady)<2:raise RuntimeError('The previous drone indicators were not found; no changes made.')
 before=layer.ExportToString()
 try:
  root=UsdGeom.Xform.Define(stage,MARK);visible=UsdGeom.Imageable(root).GetVisibilityAttr();visible.Set('invisible')
  hide(need(stage,OLD_BLOB));old=stage.GetPrimAtPath(OLD_ALERT)
  if old:hide(old)
  def material(name,color,opacity,emission,rough=.4,metal=0.):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);sh=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface')
   sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(float(opacity));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(float(rough));sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(float(metal));m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  panel,panel_sh=material('TransparentNavyGlass',(.012,.055,.075),.26,(.002,.009,.012),.32)
  outline,out_sh=material('ScreenCyan',(.08,.65,.72),.85,(.035,.23,.26))
  text_mat,text_sh=material('ScreenText',(.78,.88,.86),1.,(.30,.37,.34))
  accent,accent_sh=material('AlertAmber',(.9,.44,.08),.85,(.24,.08,.008))
  steady_mat,_=material('SteadyAmberTrim',(.33,.17,.045),1.,(.018,.006,.0005),.32,.45)
  blink_mat,blink_sh=material('SmallSynchronizedAmberLights',(.55,.22,.025),1.,(.09,.024,.002),.22,.15)
  for p in steady:UsdShade.MaterialBindingAPI.Apply(p).Bind(steady_mat)
  for i,p in enumerate(all_lenses):
   UsdShade.MaterialBindingAPI.Apply(p).Bind(blink_mat)
   radius=UsdGeom.Sphere(p).GetRadiusAttr();radius.Set(3. if i<4 else 4.)
  mesh=UsdGeom.Mesh.Define(stage,MARK+'/Panel');mesh.CreateFaceVertexCountsAttr(Vt.IntArray([4]));mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([0,1,2,3]));mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(panel)
  def lines(name,mat,width):
   c=UsdGeom.BasisCurves.Define(stage,MARK+'/'+name);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
  frame=lines('ScreenFrame',outline,1.4);lettering=lines('Lettering',text_mat,1.15);detail=lines('InterfaceDetails',accent,1.4)
  text_strokes=[]
  def label(value,y,height,center_x):
   step=height*.72;width=height*.55;left=center_x-(len(value)-1)*step/2-width/2
   for i,ch in enumerate(value):
    for stroke in FONT[ch]:text_strokes.append([(left+i*step+x*width,y+sy*height) for x,sy in stroke])
  label('SEA LEVEL',32,8,-38)
  label('SIGNIFICANT',6,13,-10)
  label('WATER LEVEL',-14,13,-10)
  label('RISE!',-34,13,-10)
  lettering.CreateCurveVertexCountsAttr(Vt.IntArray([len(line) for line in text_strokes]));frame.CreateCurveVertexCountsAttr(Vt.IntArray([5,2]));detail.CreateCurveVertexCountsAttr(Vt.IntArray([2,2,2,2]))
  detail_lines=[[(72,-31),(72,9)],[(76,-31),(76,-15)],[(81,-31),(81,-6)],[(86,-31),(86,4)]]
  for t in times:
   p=(t-start)/(end-start);cache=UsdGeom.XformCache(Usd.TimeCode(t));dm=cache.GetLocalToWorldTransform(drone);cm=cache.GetLocalToWorldTransform(camera);right=cm.TransformDir(Gf.Vec3d(1,0,0));up=cm.TransformDir(Gf.Vec3d(0,1,0));front=cm.TransformDir(Gf.Vec3d(0,0,1));right.Normalize();up.Normalize();front.Normalize();origin=dm.ExtractTranslation()+Gf.Vec3d(0,150,0)-right*75
   def point(x,y,forward=0.):return origin+right*x+up*y+front*forward
   corners=[point(-95,-46),point(95,-46),point(95,46),point(-95,46)]
   mesh.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*v) for v in corners]),Usd.TimeCode(t))
   border=[point(-95,-46,1.5),point(95,-46,1.5),point(95,46,1.5),point(-95,46,1.5),point(-95,-46,1.5),point(-91,26,1.5),point(91,26,1.5)]
   frame.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*v) for v in border]),Usd.TimeCode(t))
   lettering.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*point(x,y,2)) for line in text_strokes for x,y in line]),Usd.TimeCode(t))
   detail.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*point(x,y,2)) for line in detail_lines for x,y in line]),Usd.TimeCode(t))
   fade=smooth((p-.45)/.03)*(1-smooth((p-.62)/.10));visible.Set('inherited' if .45<=p<.72 else 'invisible',Usd.TimeCode(t))
   for shader,opacity in ((panel_sh,.26),(out_sh,.85),(text_sh,1.),(accent_sh,.85)):shader.GetInput('opacity').Set(float(opacity*fade),Usd.TimeCode(t))
   blink=(.5+.5*math.cos(2*math.pi*(t-start)/90.))**12;strength=.06+.55*blink
   blink_sh.GetInput('emissiveColor').Set(Gf.Vec3f(strength,.32*strength,.028*strength),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_values or skmove.GetTimeSamples()!=skater_keys or [skmove.Get(t) for t in skater_keys]!=skater_values:raise RuntimeError('The water or skater animation changed unexpectedly.')
  for attr,keys,values in drone_attrs:
   if attr.GetTimeSamples()!=keys or [attr.Get(t) for t in keys]!=values:raise RuntimeError('A drone flight path changed unexpectedly.')
  root.GetPrim().SetCustomDataByKey('label','Significant Water Level Rise!')
  root.GetPrim().SetCustomDataByKey('description','Illustrative transparent water-rise alert; not a real-time measurement.')
  print('Transparent water-rise screen and subtle synchronized drone lights are ready. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore the scene; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
