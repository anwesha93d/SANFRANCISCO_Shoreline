"""Add a staged researcher exchange and a scanning hologram to the open scene.

This is authored animation: there is no recorded conversation or speech audio.
The existing sea-level simulation, layout, fog, and other people are unchanged.
Pause playback first. This script does not save the scene.
"""
import json,math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

P=Sdf.Path('/Separate_Scientist_Podium_20261126')
HOLO=P.AppendChild('Holographic_Research_20261126')
GLOBE=HOLO.AppendChild('Globe')
GRID=GLOBE.AppendChild('Grid')
FLASH=HOLO.AppendPath('HologramFlash_20261126/GlobeGlow/Surface')
MARK=HOLO.AppendChild('Conversation_And_Scan_20261126')

def req(s,path):
 p=s.GetPrimAtPath(path)
 if not p:raise RuntimeError('Required scene element missing: '+str(path))
 return p
def rot(axis,degrees):return Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),float(degrees)).GetQuat())
def smooth(x):
 x=max(0.,min(1.,x));return x*x*(3.-2.*x)
def gesture(t,begin,up,down,end):
 p=t%720.
 if p<begin or p>=end:return 0.
 if p<up:return smooth((p-begin)/(up-begin))
 if p<down:return 1.
 return 1.-smooth((p-down)/(end-down))
def material(s,path,color,emission):
 m=UsdShade.Material.Define(s,path);sh=UsdShade.Shader.Define(s,path.AppendChild('Surface'));sh.CreateIdAttr('UsdPreviewSurface')
 sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));sh.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.3);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');return m,sh
def curve(s,path,lines,mat,width):
 c=UsdGeom.BasisCurves.Define(s,path);c.CreateTypeAttr('linear');c.CreateWrapAttr('nonperiodic');c.CreateCurveVertexCountsAttr(Vt.IntArray([len(line) for line in lines]));c.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(*v) for line in lines for v in line]));c.CreateWidthsAttr(Vt.FloatArray([width]));c.SetWidthsInterpolation(UsdGeom.Tokens.constant);UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c
def apply(s):
 if not s:raise RuntimeError('Open the waterfront scene first.')
 layer=s.GetRootLayer()
 if s.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
 if s.GetPrimAtPath(MARK):raise RuntimeError('This lab animation is already applied.')
 for p in (P,HOLO,GLOBE,GRID,FLASH,P.AppendPath('ResearchStation/InstrumentScreen')):req(s,p)
 start,end=float(s.GetStartTimeCode()),float(s.GetEndTimeCode())
 if end<=start or end-start>10000:raise RuntimeError('Unexpected scene timeline.')
 posefile=Path(__file__).resolve().parent/'research_scientist_assets'/'male_pose.json'
 if not posefile.is_file():raise RuntimeError('The packaged neutral male pose is missing: '+str(posefile))
 pose=json.loads(posefile.read_text(encoding='utf8'))
 actors=[]
 for sex in ('Male','Female'):
  p=req(s,P.AppendChild('Researcher_'+sex));a=UsdSkel.Animation(req(s,p.GetPath().AppendChild('StandingPose')));joints=a.GetJointsAttr().Get();names={str(j).split('/')[-1]:i for i,j in enumerate(joints)}
  arm='R' if sex=='Male' else 'L'
  needed=(arm+'_Upperarm',arm+'_Forearm','Head','JawRoot','Spine02')
  if any(x not in names for x in needed):raise RuntimeError('Researcher skeleton differs from expected: '+sex)
  if sex=='Male' and list(map(str,joints))!=pose['joints']:raise RuntimeError('Neutral pose does not match male skeleton.')
  aa=[a.GetTranslationsAttr(),a.GetRotationsAttr(),a.GetScalesAttr()]
  if any(not x or not x.Get(0) for x in aa):raise RuntimeError('Researcher pose is incomplete: '+sex)
  actors.append((sex,a,names,aa))
 times=[];t=start
 while t<end:times.append(t);t+=10.
 times.append(end)
 # Sample before editing; the female keeps her existing natural idle as a base.
 female_samples={t:Vt.QuatfArray(actors[1][3][1].Get(Usd.TimeCode(t))) for t in times}
 base=Vt.QuatfArray([Gf.Quatf(v[0],Gf.Vec3f(*v[1:])) for v in pose['rotations']])
 if len(base)!=len(actors[0][1].GetJointsAttr().Get()):raise RuntimeError('Neutral pose is incomplete.')
 saved=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(s,MARK)
  male_attrs=actors[0][3]
  for a in male_attrs:
   for t in a.GetTimeSamples():a.ClearAtTime(Usd.TimeCode(t))
  male_attrs[0].Set(Vt.Vec3fArray([Gf.Vec3f(*v) for v in pose['translations']]))
  male_attrs[1].Set(base)
  male_attrs[2].Set(Vt.Vec3hArray([Gf.Vec3h(*v) for v in pose['scales']]))
  female_rotation=actors[1][3][1]
  for t in female_rotation.GetTimeSamples():female_rotation.ClearAtTime(Usd.TimeCode(t))
  for sex,a,ids,attrs in actors:
   for t in times:
    frame=t-start;is_male=sex=='Male';q=Vt.QuatfArray(base if is_male else female_samples[t]);arm='R' if is_male else 'L'
    amount=gesture(frame,40,150,235,330) if is_male else gesture(frame,370,465,545,650)
    q[ids[arm+'_Upperarm']]=q[ids[arm+'_Upperarm']]*rot((1,0,0),(72 if is_male else 35)*amount)*rot((0,0,1),(-10 if is_male else 50)*amount)
    q[ids[arm+'_Forearm']]=q[ids[arm+'_Forearm']]*rot((1,0,0),(12 if is_male else -30)*amount)
    # Alternate listening and responding with modest head and jaw movement.
    turn=(7*math.sin(2*math.pi*frame/720+(0 if is_male else 1.8)))
    nod=2.2*math.sin(2*math.pi*frame/170+(0 if is_male else 1.))
    q[ids['Head']]=q[ids['Head']]*rot((0,1,0),turn)*rot((1,0,0),nod)
    talk=(gesture(frame,40,100,260,325) if is_male else gesture(frame,365,425,575,645))
    q[ids['JawRoot']]=q[ids['JawRoot']]*rot((1,0,0),talk*2.0*(.5+.5*math.sin(2*math.pi*frame/35)))
    if is_male:q[ids['Spine02']]=q[ids['Spine02']]*rot((0,1,0),2*math.sin(2*math.pi*frame/360))
    attrs[1].Set(q,Usd.TimeCode(t))
  # A bright moving scan line and revolving accents make the hologram legible.
  mat,sh=material(s,MARK.AppendChild('ScanMaterial'),(.12,.84,1.),(.06,.65,.85))
  op=sh.CreateInput('opacity',Sdf.ValueTypeNames.Float);op.Set(.85)
  scan=UsdGeom.Xform.Define(s,GLOBE.AppendChild('AnimatedScan_20261126'));scan_op=scan.AddTranslateOp()
  line=[(32.5*math.cos(2*math.pi*i/64),0,32.5*math.sin(2*math.pi*i/64)) for i in range(65)]
  curve(s,scan.GetPath().AppendChild('BrightScan'),[line],mat,2.0)
  orbit=UsdGeom.Xform.Define(s,GLOBE.AppendChild('OrbitAccent_20261126'));orbit_op=orbit.AddRotateYOp()
  rings=[]
  for start_angle in (0,math.pi):
   rings.append([(42*math.cos(start_angle+math.pi*.62*i/30),7*math.sin(start_angle+math.pi*.62*i/30),42*math.sin(start_angle+math.pi*.62*i/30)) for i in range(31)])
  curve(s,orbit.GetPath().AppendChild('OrbitArcs'),rings,mat,1.4)
  point=UsdGeom.Sphere.Define(s,orbit.GetPath().AppendChild('Tracer'));point.CreateRadiusAttr(2.6);point.AddTranslateOp().Set(Gf.Vec3d(42,0,0));UsdShade.MaterialBindingAPI.Apply(point.GetPrim()).Bind(mat)
  glow=UsdShade.Shader(req(s,FLASH)).GetInput('emissiveColor');opacity=UsdShade.Shader(req(s,FLASH)).GetInput('opacity')
  if not glow or not opacity:raise RuntimeError('Hologram glow inputs are missing.')
  for t in times:
   f=t-start;cycle=(f%180.)/180.;height=-27.+54.*cycle
   scan_op.Set(Gf.Vec3d(0,height,0),Usd.TimeCode(t));orbit_op.Set(float(f*1.4),Usd.TimeCode(t))
   pulse=.5+.5*math.cos(2*math.pi*f/120.);flicker=max(0.,math.cos(2*math.pi*f/120.))**8;power=.25+.65*pulse+.55*flicker
   glow.Set(Gf.Vec3f(.025*power,.55*power,.75*power),Usd.TimeCode(t));opacity.Set(float(.48+.5*min(1.,power)),Usd.TimeCode(t));op.Set(float(.55+.4*pulse),Usd.TimeCode(t))
  print('Researcher exchange and hologram scan added. Scene is not saved.')
 except Exception:
  if not layer.ImportFromString(saved) or layer.ExportToString()!=saved:raise RuntimeError('Could not restore the scene; do not save it.')
  raise

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running; no changes made.')
 apply(omni.usd.get_context().get_stage())
