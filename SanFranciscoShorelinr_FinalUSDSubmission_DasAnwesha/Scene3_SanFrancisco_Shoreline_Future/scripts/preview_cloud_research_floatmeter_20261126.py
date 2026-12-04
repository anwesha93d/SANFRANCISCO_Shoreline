"""Preview a cloud bank, separate research podium and floating rise meter.

The fog uses translucent, irregular cloud-shaped meshes, not volumetric
fluid simulation. The gauge shows the authored rise since 2030, not a live
measurement. Edits affect the open stage only; this script never saves it.
"""
import importlib.util,math,random
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,UsdSkel,Vt

FOLDER=Path(__file__).resolve().parent
CLOUD=Sdf.Path('/Shore_Cloud_Bank_20261126')
PODIUM=Sdf.Path('/Separate_Scientist_Podium_20261126')
METER=Sdf.Path('/Floating_Rise_Thermometer_20261126')
CROWD=Sdf.Path('/Waterfront_Discussion_20261126')
WATER=Sdf.Path('/World/Water')
DISPLAY=Sdf.Path('/SeaLevelDisplay_Installed')
SURFACE=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001')
MIST=Sdf.Path('/Distant_Shore_Mist_20261124')
OLDDECK=Sdf.Path('/Research_Water_Level_Deck_20261124')
SHADER=Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
TEX=FOLDER/'shore_cloud_mask_20261126.png'
KEYS=(0,160,320,480,640,800,960,1120,1240)

def _load(name):
 path=FOLDER/(name+'.py');spec=importlib.util.spec_from_file_location(name,str(path))
 if not spec or not spec.loader:raise RuntimeError('Missing helper '+str(path))
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _bounds(stage,path,t=0):
 p=stage.GetPrimAtPath(path)
 if not p:raise RuntimeError('Missing scene object: '+str(path))
 b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
 if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
 return b

def _hide(stage,path):
 p=stage.GetPrimAtPath(path)
 if p and p.IsActive():
  UsdGeom.Imageable(p).MakeInvisible()
  if UsdGeom.Imageable(p).ComputeVisibility()!=UsdGeom.Tokens.invisible:raise RuntimeError('Could not hide obsolete preview '+str(path))

def _display_animation(stage):
 result=[]
 for p in Usd.PrimRange(stage.GetPrimAtPath(DISPLAY)):
  for a in p.GetAttributes():
   if p.GetPath()==DISPLAY and a.GetName()=='xformOp:translate:displayPlacement':continue
   times=tuple(a.GetTimeSamples())
   if times:result.append((str(a.GetPath()),times,tuple(a.Get(Usd.TimeCode(t)) for t in times)))
 return tuple(result)

def preflight(stage,viewport=None):
 if not stage:raise RuntimeError('Open the waterfront scene first.')
 root=stage.GetRootLayer()
 if root!=stage.GetEditTarget().GetLayer() or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
 if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:raise RuntimeError('Expected the waterfront timeline and Y-up scene.')
 if any(stage.GetPrimAtPath(p) for p in (CLOUD,PODIUM,METER,CROWD)):raise RuntimeError('This preview has already been applied.')
 if not TEX.is_file() or TEX.read_bytes()[:8]!=b'\x89PNG\r\n\x1a\n':raise RuntimeError('Cloud texture is missing.')
 water=stage.GetPrimAtPath(WATER);display=stage.GetPrimAtPath(DISPLAY);shader=stage.GetPrimAtPath(SHADER)
 if not water or not display or not shader:raise RuntimeError('Water, display or ocean shader is missing.')
 wa=water.GetAttribute('xformOp:translate');da=display.GetAttribute('xformOp:translate:displayPlacement')
 if not wa or not da or not wa.Get(0) or not da.Get(0):raise RuntimeError('Water or display position is unavailable.')
 wt=wa.GetTimeSamples()
 if wt!=list(map(float,KEYS)):raise RuntimeError('Water rise keys have changed; cannot calibrate meter.')
 water0=wa.Get(0);samples=[(t,float(wa.Get(t)[1]-water0[1])) for t in KEYS]
 if abs(samples[-1][1]-134.112)>.05:raise RuntimeError('Unexpected water rise; gauge calibration stopped.')
 body=_bounds(stage,DISPLAY.AppendChild('Body'));deck=_bounds(stage,SURFACE);wb=_bounds(stage,WATER)
 if deck.GetMax()[0]-deck.GetMin()[0]<400:raise RuntimeError('Waterfront walking surface is unexpected.')
 # Screen faces camera from the rear of the deck. Its lower edge is on the deck.
 # Preserve its existing rotation, width, numeric animation, materials and keys.
 dy=deck.GetMax()[1]-body.GetMin()[1]
 screen0=Gf.Vec3d(-285,da.Get(0)[1]+dy,2600)
 podium=Gf.Vec3d(1050,deck.GetMax()[1],3550)
 float_pos=Gf.Vec3d(2600,wb.GetMax()[1]+35,3650)
 for p in (podium,float_pos):
  if not (wb.GetMin()[0]+350<p[0]<wb.GetMax()[0]-350 and wb.GetMin()[2]+350<p[2]<wb.GetMax()[2]-350):raise RuntimeError('The proposed podium or meter is outside the water.')
 # Keep the new separate podium away from the existing walkway and fixed flood guide.
 for path in ('/World/Waterfront_Reference_Models','/Guided_Floating_Flood_Barrier_20261123','/SeaLevelBuoy_PhysX_Baked'):
  obj=stage.GetPrimAtPath(path)
  if not obj:continue
  b=_bounds(stage,path)
  if podium[0]+250>b.GetMin()[0] and podium[0]-250<b.GetMax()[0] and podium[2]+250>b.GetMin()[2] and podium[2]-250<b.GetMax()[2]:raise RuntimeError('The separate scientist podium would overlap '+str(path))
 deck_module=_load('research_scientists_deck_safe_surface_20261124')
 poses={sex:deck_module._pose(sex) for sex in deck_module.ASSETS}
 helper=deck_module._helper();return {'stage':stage,'root':root,'before':root.ExportToString(),'water':wa,'water0':water0,'samples':samples,'screen':da,'screen0':screen0,'surface0':deck.GetMax()[1],'podium':podium,'float_pos':float_pos,'poses':poses,'helper':helper,'snapshot':helper._snapshot(stage),'display_animation':_display_animation(stage)}

def rollback(stage,plan):
 if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore the scene; do not save.')

def _material(stage,path,color,emission=None):
 m=UsdShade.Material.Define(stage,path);s=UsdShade.Shader.Define(stage,path.AppendChild('Surface'));s.CreateIdAttr('UsdPreviewSurface')
 s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color));s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.55)
 if emission is not None:s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
 m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface');return m

def _cube(stage,path,pos,size,mat):
 c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat);return c

def _person(stage,deckmod,root,sex,position,angle,pose):
 p=UsdGeom.Xform.Define(stage,root);p.AddTranslateOp().Set(Gf.Vec3d(*position));p.AddRotateYOp().Set(angle)
 actor=UsdGeom.Xform.Define(stage,root.AppendChild('Character'));rootpath=stage.GetRootLayer().realPath
 import os
 ref=os.path.relpath(str(deckmod.ASSETS[sex]),os.path.dirname(rootpath)).replace('\\','/') if rootpath else str(deckmod.ASSETS[sex]).replace('\\','/')
 if not ref.startswith('.') and not os.path.isabs(ref):ref='./'+ref
 if not actor.GetPrim().GetReferences().AddReference(ref):raise RuntimeError('Cannot add person '+sex)
 skels=[x for x in Usd.PrimRange(actor.GetPrim()) if x.IsA(UsdSkel.Skeleton)]
 if len(skels)!=1:raise RuntimeError('Unexpected person skeleton')
 anim=UsdSkel.Animation.Define(stage,root.AppendChild('Pose'));anim.CreateJointsAttr().Set(pose['joints']);anim.CreateTranslationsAttr().Set(pose['translations']);anim.CreateRotationsAttr().Set(pose['rotations']);anim.CreateScalesAttr().Set(pose['scales'])
 if not UsdSkel.BindingAPI.Apply(skels[0]).CreateAnimationSourceRel().SetTargets([anim.GetPath()]):raise RuntimeError('Cannot pose person')

def apply(stage,plan):
 if stage!=plan['stage'] or any(stage.GetPrimAtPath(p) for p in (CLOUD,PODIUM,METER,CROWD)):raise RuntimeError('Scene changed since preview check.')
 try:
  # Hide only the previously generated placeholder components; do not delete user data.
  _hide(stage,MIST);_hide(stage,OLDDECK)
  asset=stage.GetPrimAtPath(SHADER).GetAttribute('info:mdl:sourceAsset');current=asset.Get() if asset else None
  if current and current.path.lower().replace('\\','/').endswith(('/water_gentle_reflection_20261124.mdl','/water_soft_reflection.mdl')):
   original=FOLDER/'water_ocean_material_reference.mdl'
   fallback=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\water_ocean_material_reference.mdl')
   original=original if original.is_file() else fallback
   if not original.is_file():raise RuntimeError('The original reflective water material is unavailable.')
   if not asset.Set(Sdf.AssetPath(original.resolve().as_posix())):raise RuntimeError('Cannot restore reflective water.')
  # Organic cloud mask: multiple independently drifting, ellipse-shaped meshes.
  cloud=UsdGeom.Xform.Define(stage,CLOUD);cloud.GetPrim().SetCustomDataByKey('description','Layered, irregular drifting cloud-mask meshes. Illustrative, not volumetric physics.')
  mat=UsdShade.Material.Define(stage,CLOUD.AppendPath('Looks/Cloud'));sh=UsdShade.Shader.Define(stage,CLOUD.AppendPath('Looks/Cloud/Surface'));sh.CreateIdAttr('UsdPreviewSurface')
  sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.72,.76,.79));sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(1.)
  uv=UsdShade.Shader.Define(stage,CLOUD.AppendPath('Looks/Cloud/UV'));uv.CreateIdAttr('UsdPrimvarReader_float2');uv.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st');uv.CreateOutput('result',Sdf.ValueTypeNames.Float2)
  tx=UsdShade.Shader.Define(stage,CLOUD.AppendPath('Looks/Cloud/Mask'));tx.CreateIdAttr('UsdUVTexture');tx.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(TEX.resolve().as_posix()));tx.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(uv.ConnectableAPI(),'result');tx.CreateInput('sourceColorSpace',Sdf.ValueTypeNames.Token).Set('raw');tx.CreateOutput('a',Sdf.ValueTypeNames.Float);sh.CreateInput('opacity',Sdf.ValueTypeNames.Float).ConnectToSource(tx.ConnectableAPI(),'a');mat.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface')
  for i in range(9):
   node=UsdGeom.Xform.Define(stage,CLOUD.AppendChild('Drift_%02d'%i));tr=node.AddTranslateOp();x=-5100-150*(i%3);z=650+i*650;y=260+(i%3)*78
   tr.Set(Gf.Vec3d(x,y,z))
   for t in range(0,1241,62):tr.Set(Gf.Vec3d(x,y,z+170*(math.sin(2*math.pi*t/1240+i*.7)-math.sin(i*.7))),Usd.TimeCode(t))
   mesh=UsdGeom.Mesh.Define(stage,node.GetPath().AppendChild('CloudShape'));points=[Gf.Vec3f(0,0,0)];uvs=[Gf.Vec2f(.5,.5)];n=40
   for j in range(n):
    a=2*math.pi*j/n;radius=1+.07*math.sin(5*a+i*1.9)+.035*math.sin(11*a+i);u=.5+.49*radius*math.cos(a);v=.5+.49*radius*math.sin(a)
    points.append(Gf.Vec3f(0,(v-.5)*640,(u-.5)*2050));uvs.append(Gf.Vec2f(u,v))
   faces=[(0,j+1,(j+1)%n+1) for j in range(n)];mesh.CreatePointsAttr(Vt.Vec3fArray(points));mesh.CreateFaceVertexCountsAttr([3]*n);mesh.CreateFaceVertexIndicesAttr([k for f in faces for k in f]);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True);UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex).Set(Vt.Vec2fArray(uvs));UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
  # The scientists' podium is separate, to the side of the waterfront.
  dm=_load('research_scientists_deck_safe_surface_20261124');dm.GROUP=PODIUM
  heights=[float(_bounds(stage,SURFACE,t).GetMax()[1]) for t in KEYS]
  dplan={'stage':stage,'root':plan['root'],'before':plan['root'].ExportToString(),'heights':heights,'poses':plan['poses'],'helper':plan['helper'],'snapshot':plan['helper']._snapshot(stage)}
  dm.apply(stage,dplan)
  landing=stage.GetPrimAtPath(PODIUM.AppendPath('Deck/Landing'))
  if landing:stage.RemovePrim(landing.GetPath())
  group=UsdGeom.Xformable(stage.GetPrimAtPath(PODIUM)).GetOrderedXformOps()[0].GetAttr()
  group.Set(Gf.Vec3d(plan['podium'][0],heights[0],plan['podium'][2]))
  for t,h in zip(KEYS,heights):group.Set(Gf.Vec3d(plan['podium'][0],h,plan['podium'][2]),Usd.TimeCode(t))
  # Move the existing screen to the waterfront and synchronize its position
  # with the deck. Its values and all other display animations are untouched.
  da=plan['screen'];times=sorted(set(da.GetTimeSamples())|set(KEYS));base=plan['water0'][1]
  da.Set(plan['screen0'])
  for t in times:
   rise=plan['water'].Get(Usd.TimeCode(t))[1]-base
   da.Set(Gf.Vec3d(plan['screen0'][0],plan['screen0'][1]+rise,plan['screen0'][2]),Usd.TimeCode(t))
  _hide(stage,DISPLAY.AppendChild('DisplaySupportMounts'))
  # Two observers stand near the waterfront display and face its direction.
  audience=UsdGeom.Xform.Define(stage,CROWD);move=audience.AddTranslateOp()
  move.Set(Gf.Vec3d(0,heights[0],0))
  for t,h in zip(KEYS,heights):move.Set(Gf.Vec3d(0,h,0),Usd.TimeCode(t))
  for sex,loc,ang in (('male',(80,-plan['poses']['male']['ground'],2210),180.),('female',(145,-plan['poses']['female']['ground'],2290),180.)):
   _person(stage,dm,CROWD.AppendChild('Observer_'+sex.title()),sex,loc,ang,plan['poses'][sex])
  # Small alternating turns suggest the two observers are discussing the
  # display; the characters remain on their feet in one place.
  for i,sex in enumerate(('male','female')):
   obs=UsdGeom.Xformable(stage.GetPrimAtPath(CROWD.AppendChild('Observer_'+sex.title())))
   rot=[op.GetAttr() for op in obs.GetOrderedXformOps() if op.GetOpType()==UsdGeom.XformOp.TypeRotateY][0]
   for t in range(0,1241,124):rot.Set(180.+(8. if i==0 else -8.)*math.sin(2*math.pi*t/1240+i*.8),Usd.TimeCode(t))
  # Separate floating meter uses existing calibrated glyphs and 0–150 cm scale.
  floating=UsdGeom.Xform.Define(stage,METER);move=floating.AddTranslateOp()
  move.Set(plan['float_pos'])
  for t,r in plan['samples']:move.Set(Gf.Vec3d(plan['float_pos'][0],plan['float_pos'][1]+r,plan['float_pos'][2]),Usd.TimeCode(t))
  floatmat=_material(stage,METER.AppendPath('FloatLooks/Pontoon'),(.08,.18,.2));_cube(stage,METER.AppendChild('FloatBase'),(0,-20,0),(200,40,150),floatmat)
  mm=_load('preview_research_thermometer_20261124');mm.DECK=METER;mm.METER=METER.AppendChild('Calibrated_Rise_Thermometer')
  transform=Gf.Matrix4d(1);transform.SetRotate(Gf.Rotation(Gf.Vec3d(0,1,0),90.))
  mp={'stage':stage,'root':plan['root'],'before':plan['root'].ExportToString(),'local':transform,'helper':plan['helper'],'snapshot':plan['helper']._snapshot(stage),'samples':tuple(plan['samples'])}
  mm.apply(stage,mp)
  surf=stage.GetPrimAtPath(mm.METER.AppendPath('Looks/RiseCyan/Surface'));dc=surf.GetAttribute('inputs:diffuseColor');em=surf.GetAttribute('inputs:emissiveColor')
  dc.Set(Gf.Vec3f(1.,.88,.025));em.Set(Gf.Vec3f(.32,.25,.006))
  for t,r in plan['samples']:
   u=max(0.,min(1.,r/134.112));dc.Set(Gf.Vec3f(1.,.88-.47*u,.025),Usd.TimeCode(t));em.Set(Gf.Vec3f(.32,.25-.13*u,.006),Usd.TimeCode(t))
  after=plan['helper']._snapshot(stage);before=plan['snapshot']
  ignore=str(DISPLAY)
  if after[:3]!=before[:3] or tuple(x for x in after[3] if x[0]!=ignore)!=tuple(x for x in before[3] if x[0]!=ignore):raise RuntimeError('Existing water, bridge, pedestrian or waterfront animation changed unexpectedly.')
  if _display_animation(stage)!=plan['display_animation']:raise RuntimeError('Existing sea-level display values or animation changed unexpectedly.')
 except Exception:rollback(stage,plan);raise
 print('Preview ready: drifting cloud mask, reflective ocean, separate scientist podium, waterfront screen and observers, floating yellow-to-orange rise gauge. Scene not saved.')

if __name__=='__main__':
 import omni.usd,omni.timeline
 from omni.kit.viewport.utility import get_active_viewport
 if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before previewing.')
 s=omni.usd.get_context().get_stage();apply(s,preflight(s,get_active_viewport()))
