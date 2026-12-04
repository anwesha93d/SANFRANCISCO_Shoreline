"""Refine the skateboarder and show a dissolving water-rise hologram.

Run once with playback paused after the broad-sidewalk riders update. The
water-level message is an illustrative graphic, not a live measurement.
The script modifies only the open stage and does not save it.
"""
import importlib.util,math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

MARK='/Future_Skater_And_Water_Hologram_20261129'
SKATER='/Future_Broad_Sidewalk_Riders_20261129/Skateboarder'
DRONE='/Future_Aerial_And_Manta_20261128/Survey_Drone'
PATROL='/Future_Visible_Manta_Research_Robot_20261128/Craft'
OLD_ALERT='/Future_Drone_Water_Level_Alert_20261129'
CAMERA='/Waterfront_Full_View_Camera_20261123'
WATER='/World/Water'
FOLDER=Path(__file__).resolve().parent
CLIP=FOLDER/'rider_assets'/'skater_natural_20261129.usdc'

FONT={
 'A':['01110','10001','10001','11111','10001','10001','10001'],
 'C':['01111','10000','10000','10000','10000','10000','01111'],
 'E':['11111','10000','10000','11110','10000','10000','11111'],
 'F':['11111','10000','10000','11110','10000','10000','10000'],
 'G':['01111','10000','10000','10111','10001','10001','01111'],
 'I':['11111','00100','00100','00100','00100','00100','11111'],
 'L':['10000','10000','10000','10000','10000','10000','11111'],
 'N':['10001','11001','11001','10101','10011','10011','10001'],
 'R':['11110','10001','10001','11110','10100','10010','10001'],
 'S':['01111','10000','10000','01110','00001','00001','11110'],
 'T':['11111','00100','00100','00100','00100','00100','00100'],
 'V':['10001','10001','10001','10001','10001','01010','00100'],
 'W':['10001','10001','10001','10101','10101','11011','10001'],
 '!':['00100','00100','00100','00100','00100','00000','00100'],
 ' ':['00000']*7,
}

def need(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element is missing: '+path)
 return p
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3-2*x)
def hide(prim):
 attr=UsdGeom.Imageable(prim).GetVisibilityAttr();attr.Set('invisible')
 for t in attr.GetTimeSamples():attr.Set('invisible',Usd.TimeCode(t))

def apply(stage):
 if not stage:raise RuntimeError('Open the future waterfront scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if stage.GetPrimAtPath(MARK):raise RuntimeError('The skateboarder and water hologram update is already present.')
 if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter future scene.')
 skater,drone,camera,water=[need(stage,p) for p in (SKATER,DRONE,CAMERA,WATER)]
 move=skater.GetAttribute('xformOp:translate');pitch=skater.GetAttribute('xformOp:rotateX');da=drone.GetAttribute('xformOp:translate');wa=water.GetAttribute('xformOp:translate')
 pose=UsdSkel.Animation(need(stage,SKATER+'/Asset/Rig/Rig/RigAction'));rig=need(stage,SKATER+'/Asset/Rig');rig_move=rig.GetAttribute('xformOp:translate')
 if not all((move,pitch,da,wa,rig_move)) or len(move.GetTimeSamples())<10 or len(da.GetTimeSamples())<10 or len(wa.GetTimeSamples())<2:raise RuntimeError('The expected rider, drone or water animation is missing.')
 if not CLIP.is_file():raise RuntimeError('Updated skateboard motion is missing: '+str(CLIP))
 source=Usd.Stage.Open(str(CLIP));source_anim=UsdSkel.Animation(source.GetPrimAtPath('/Rider/Rig/Rig/RigAction')) if source else None
 source_rig=source.GetPrimAtPath('/Rider/Rig') if source else None
 if not source_anim or not source_rig or source_anim.GetJointsAttr().Get()!=pose.GetJointsAttr().Get():raise RuntimeError('The updated skateboard motion does not match the character.')
 updated_rig=source_rig.GetAttribute('xformOp:translate').Get(Usd.TimeCode(0))
 if updated_rig is None:raise RuntimeError('The updated skateboard stance has no rig position.')
 start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
 if end<=start or stage.GetInterpolationType()!=Usd.InterpolationTypeLinear:raise RuntimeError('A nonempty linear timeline is required.')
 times=sorted(set([start,end]+move.GetTimeSamples()+da.GetTimeSamples()+wa.GetTimeSamples()+[start+i*5 for i in range(int((end-start)//5)+1)]+[start+(end-start)*v for v in (.45,.48,.62,.72)]))
 water_keys=wa.GetTimeSamples();water_values=[wa.Get(t) for t in water_keys];drone_keys=da.GetTimeSamples();drone_values=[da.Get(t) for t in drone_keys]
 # Re-measure each wheel on the separate broad sidewalk, avoiding the
 # earlier single-point estimate on the uneven modeled bricks.
 path_module=FOLDER/'future_sidewalk_cyclist_and_skater.py'
 if not path_module.is_file():raise RuntimeError('The original sidewalk placement script is missing.')
 spec=importlib.util.spec_from_file_location('future_sidewalk_surface_for_skater',str(path_module));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);sample=module.sidewalk_sampler(stage)
 first=Gf.Vec3d(move.Get(start));last=Gf.Vec3d(move.Get(end));profile=[]
 for i in range(81):
  q=i/80.;x=first[0]+(last[0]-first[0])*q;z=first[2]+(last[2]-first[2])*q
  back=(sample(x-25,z-14)+sample(x-25,z+14))/2;front=(sample(x+25,z-14)+sample(x+25,z+14))/2
  profile.append(((front+back)/2-.5,math.degrees(-math.atan2(front-back,50.))))
 before=layer.ExportToString()
 try:
  UsdGeom.Xform.Define(stage,MARK)
  old=stage.GetPrimAtPath(OLD_ALERT)
  if old:hide(old)
  # Correct the character's actual rig offset and retime the natural pose.
  for t in rig_move.GetTimeSamples() or [start]:rig_move.Set(type(rig_move.Get(t))(*updated_rig),Usd.TimeCode(t))
  rotation=pose.GetRotationsAttr()
  for t in times:
   q=(t-start)/(end-start);previous=Gf.Vec3d(move.Get(Usd.TimeCode(t)));u=q*80;j=min(79,int(u));r=u-j;y=profile[j][0]*(1-r)+profile[j+1][0]*r;angle=profile[j][1]*(1-r)+profile[j+1][1]*r
   distance=previous[0]-first[0];phase=(distance/250.*48.)%48.
   move.Set(type(move.Get(t))(previous[0],y,previous[2]),Usd.TimeCode(t));pitch.Set(float(angle),Usd.TimeCode(t));rotation.Set(source_anim.GetRotationsAttr().Get(Usd.TimeCode(phase)),Usd.TimeCode(t))
  # Organic soft-edged graphic aligned with the established presentation
  # camera. Text and perimeter fade together during the drone's ascent.
  root=UsdGeom.Xform.Define(stage,MARK+'/WaterRiseBlob');visible=UsdGeom.Imageable(root).GetVisibilityAttr();visible.Set('invisible')
  def material(name,color,opacity,emission):
   m=UsdShade.Material.Define(stage,MARK+'/'+name);sh=UsdShade.Shader.Define(stage,MARK+'/'+name+'/Surface');sh.CreateIdAttr('UsdPreviewSurface');sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity);sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.35);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
  bg,bg_sh=material('TransparentBody',(.035,.11,.13),.28,(.005,.014,.016));edge,edge_sh=material('GlowOutline',(.85,.67,.35),.8,(.58,.31,.08));letters,text_sh=material('AlertLettering',(1.,.90,.67),1.,(.9,.66,.25));scan,scan_sh=material('ScanElements',(.95,.42,.06),.7,(.55,.16,.008))
  # One shared warm-amber material makes all drone indicators blink in
  # synchrony, including sensor lenses and the visible navigation rings.
  drone_light,drone_light_sh=material('SynchronizedDroneAmber',(1.,.42,.055),1.,(.8,.30,.025))
  light_paths=[]
  for base in (DRONE,PATROL):light_paths.extend(base+'/Blinking_Sensors_20261129/Lens_%d'%i for i in range(4))
  light_paths.extend((DRONE+'/ForwardSensor',DRONE+'/LightStrip',DRONE+'/Futuristic_Upgrade_20261129/CanopyAmber',DRONE+'/Futuristic_Upgrade_20261129/GimbalLens',PATROL+'/Sensor_Optic',PATROL+'/Left_Wing_Sensor',PATROL+'/Right_Wing_Sensor',PATROL+'/Amber_Beacon',PATROL+'/Aerial_Upgrade_20261129/CanopyStripe',PATROL+'/Aerial_Upgrade_20261129/SensorLens'))
  for i in range(4):light_paths.extend((DRONE+'/Futuristic_Upgrade_20261129/RotorAccent_%d/Rim'%i,PATROL+'/Aerial_Upgrade_20261129/LiftPod_%d/AmberRim'%i))
  bound_lights=0
  for path in light_paths:
   p=stage.GetPrimAtPath(path)
   if p:UsdShade.MaterialBindingAPI.Apply(p).Bind(drone_light);bound_lights+=1
  if bound_lights<2:raise RuntimeError('The expected drone indicators were not found.')
  blob=UsdGeom.Mesh.Define(stage,MARK+'/WaterRiseBlob/SoftBody');N=64;blob.CreateFaceVertexCountsAttr(Vt.IntArray([3]*N));blob.CreateFaceVertexIndicesAttr(Vt.IntArray([j for i in range(N) for j in (0,i+1,(i+1)%N+1)]));blob.CreateSubdivisionSchemeAttr('none');blob.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(blob.GetPrim()).Bind(bg)
  def curve(name,mat,width):
   c=UsdGeom.BasisCurves.Define(stage,MARK+'/WaterRiseBlob/'+name);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
  border=curve('Outline',edge,1.8);border.CreateCurveVertexCountsAttr(Vt.IntArray([N+1]));glyph=curve('Lettering',letters,2.2);particles=curve('DissolvingScanPixels',scan,2.)
  strokes=[]
  for row,text in enumerate(('SIGNIFICANT','WATER LEVEL','RISE!')):
   unit=2.35;left=-(len(text)*6*unit-unit)/2;top=28-row*24
   for col,ch in enumerate(text):
    for yy,pattern in enumerate(FONT[ch]):
     run=None
     for xx in range(6):
      on=xx<5 and pattern[xx]=='1'
      if on and run is None:run=xx
      if not on and run is not None:strokes.append(((left+(col*6+run)*unit,top-yy*unit),(left+(col*6+xx)*unit,top-yy*unit)));run=None
  glyph.CreateCurveVertexCountsAttr(Vt.IntArray([2]*len(strokes)));particles.CreateCurveVertexCountsAttr(Vt.IntArray([2]*16))
  for t in times:
   p=(t-start)/(end-start);c=UsdGeom.XformCache(Usd.TimeCode(t));dm=c.GetLocalToWorldTransform(drone);cm=c.GetLocalToWorldTransform(camera);right=cm.TransformDir(Gf.Vec3d(1,0,0));up=cm.TransformDir(Gf.Vec3d(0,1,0));right.Normalize();up.Normalize();origin=dm.ExtractTranslation()+Gf.Vec3d(0,150,0)-right*75
   def point(x,y):return origin+right*x+up*y
   outline=[]
   for i in range(N):
    a=2*math.pi*i/N;shape=1+.055*math.sin(3*a+2*math.pi*p*2)+.035*math.sin(7*a-2*math.pi*p*3)
    outline.append(point(114*shape*math.cos(a),65*shape*math.sin(a)))
   blob.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*origin)]+[Gf.Vec3f(*q) for q in outline]),Usd.TimeCode(t))
   border.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*q) for q in outline+[outline[0]]]),Usd.TimeCode(t))
   glyph.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*point(x,y)) for stroke in strokes for x,y in stroke]),Usd.TimeCode(t))
   dissolve=smooth((p-.62)/.10);pixels=[]
   for i in range(16):
    a=2*math.pi*i/16;rad=1+0.22*dissolve;xx=103*rad*math.cos(a);yy=57*rad*math.sin(a);pixels.extend((point(xx-2,yy),point(xx+2,yy)))
   particles.CreatePointsAttr().Set(Vt.Vec3fArray([Gf.Vec3f(*q) for q in pixels]),Usd.TimeCode(t))
   fade=smooth((p-.45)/.03)*(1-dissolve);visible.Set('inherited' if .45<=p<.72 else 'invisible',Usd.TimeCode(t))
   for sh,op in ((bg_sh,.28),(edge_sh,.8),(text_sh,1.),(scan_sh,.7)):sh.GetInput('opacity').Set(float(op*fade),Usd.TimeCode(t))
   blink=(.5+.5*math.cos(2*math.pi*(t-start)/90.))**12;brightness=.10+.80*blink
   drone_light_sh.GetInput('diffuseColor').Set(Gf.Vec3f(brightness,.42*brightness,.055*brightness),Usd.TimeCode(t))
   drone_light_sh.GetInput('emissiveColor').Set(Gf.Vec3f(1.25*brightness,.44*brightness,.035*brightness),Usd.TimeCode(t))
  if wa.GetTimeSamples()!=water_keys or [wa.Get(t) for t in water_keys]!=water_values or da.GetTimeSamples()!=drone_keys or [da.Get(t) for t in drone_keys]!=drone_values:raise RuntimeError('Water or drone motion changed unexpectedly.')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('label','Significant Water Level Rise!')
  stage.GetPrimAtPath(MARK).SetCustomDataByKey('description','Illustrative hologram; no live sensor or measured value.')
  print('Skateboard stance corrected and water-rise hologram added. Scene not saved.')
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Could not restore scene changes; do not save.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
