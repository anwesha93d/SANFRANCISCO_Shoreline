"""Create a slow cinematic camera move and capture the current past scene.

Run in the past scene while the desired establishing view is in the viewport.
The shot uses the scene's existing frame rate and animation range. It creates
one MP4 in SanFrancisco_Past/animations; the USD scene is not saved.
"""
import asyncio,math
from datetime import datetime
from pathlib import Path
from pxr import Gf,Usd,UsdGeom

CAMERA_PATH='/Past_Cinematic_Shots/Camera_Approach'

def create_camera(stage,view_transform,projection,source_camera_path=None):
 if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the SanFrancisco_Past scene first.')
 layer=stage.GetRootLayer()
 if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer before recording.')
 if stage.GetPrimAtPath(CAMERA_PATH):raise RuntimeError('This camera already exists. Use it for capture, or remove it before creating a new shot.')
 start,end=stage.GetStartTimeCode(),stage.GetEndTimeCode()
 if end<=start:raise RuntimeError('The scene timeline is invalid.')
 if view_transform is None or projection is None:raise RuntimeError('The active viewport is unavailable.')
 swans=[]
 for name in ('WalkingSwan','WaterSwan'):
  p=stage.GetPrimAtPath('/Past_Cinematic_Swans_20261129/'+name)
  if p:
   m=UsdGeom.XformCache(Usd.TimeCode(start)).GetLocalToWorldTransform(p);swans.append(m.ExtractTranslation())
 if not swans:raise RuntimeError('The foreground swans were not found; no camera was created.')
 target=sum(swans,Gf.Vec3d(0,0,0))/len(swans);target[1]+=70.
 pose=Gf.Matrix4d(view_transform);eye=pose.ExtractTranslation();dist=(target-eye).GetLength()
 if not math.isfinite(dist) or dist<1000:raise RuntimeError('The current view is too close to the foreground to make a safe approach.')
 # Follow the ray toward the swans; their current composition remains stable
 # while the background and foreground grow gradually larger.
 destination=eye+(target-eye)*.48
 before=layer.ExportToString()
 try:
  UsdGeom.Scope.Define(stage,'/Past_Cinematic_Shots')
  camera=UsdGeom.Camera.Define(stage,CAMERA_PATH);p=camera.GetPrim()
  src=stage.GetPrimAtPath(str(source_camera_path)) if source_camera_path else None
  if src and src.IsA(UsdGeom.Camera):
   original=UsdGeom.Camera(src)
   for n in ('FocalLength','HorizontalAperture','ClippingRange','FocusDistance','FStop'):
    val=getattr(original,'Get'+n+'Attr')().Get(Usd.TimeCode(start))
    if val is not None:getattr(camera,'Get'+n+'Attr')().Set(val)
  else:
   # Projection horizontal scale gives the same horizontal field of view.
   camera.GetHorizontalApertureAttr().Set(36.)
   camera.GetFocalLengthAttr().Set(float(18.*projection[0][0]))
   camera.GetClippingRangeAttr().Set(Gf.Vec2f(1.,1000000.))
  horizontal=camera.GetHorizontalApertureAttr().Get()
  camera.GetVerticalApertureAttr().Set(horizontal*9./16.)
  op=UsdGeom.Xformable(p).AddTransformOp()
  for j in range(9):
   q=j/8.;e=q*q*(3-2*q);mat=Gf.Matrix4d(pose);mat.SetTranslateOnly(eye+(destination-eye)*e)
   if not op.Set(mat,Usd.TimeCode(start+(end-start)*q)):raise RuntimeError('Could not animate the cinematic camera.')
  print('Cinematic camera created. Approach distance:',round((destination-eye).GetLength()),'cm. Scene not saved.')
  return str(p.GetPath())
 except Exception:
  if not layer.ImportFromString(before):raise RuntimeError('Unable to restore the stage; do not save.')
  raise

def start_capture(stage,viewport,camera_path):
 import omni.kit.app
 app=omni.kit.app.get_app();manager=app.get_extension_manager()
 for name in ('omni.videoencoding','omni.kit.capture.viewport'):
  if not manager.is_extension_enabled(name):
   if not manager.set_extension_enabled_immediate(name,True):raise RuntimeError('Could not enable '+name+'. The cinematic camera is available; the scene was not saved.')
 from omni.kit.capture.viewport import CaptureExtension,CaptureOptions,CaptureRangeType,CaptureRenderPreset
 capture=CaptureExtension.get_instance()
 if not capture:raise RuntimeError('Movie Capture is unavailable; the camera was created but recording did not start.')
 if capture.progress.capture_status.name in ('CAPTURING','PAUSED','FINISHING','TO_START_ENCODING','ENCODING'):
  raise RuntimeError('Another capture is already running.')
 out=Path(stage.GetRootLayer().realPath).parent/'animations'
 out.mkdir(parents=True,exist_ok=True)
 fps=stage.GetTimeCodesPerSecond()
 if not fps or abs(fps-round(fps))>.001:raise RuntimeError('The scene frame rate is not a whole number; record manually using Movie Capture.')
 options=CaptureOptions();options.camera=camera_path;options.range_type=CaptureRangeType.FRAMES
 options.start_frame=int(stage.GetStartTimeCode());options.end_frame=int(stage.GetEndTimeCode())
 options.fps=int(round(fps));options.capture_every_Nth_frames=1
 options.res_width=1920;options.res_height=1080;options.render_preset=CaptureRenderPreset.REAL_TIME_PATHTRACING
 options.file_type='.mp4';options.output_folder=str(out).replace('\\','/');options.file_name='Past_Cinematic_'+datetime.now().strftime('%Y%m%d_%H%M%S')
 options.overwrite_existing_frames=False;options.real_time_settle_latency_frames=2;options.preroll_frames=30
 capture.options=options
 if not capture.start():raise RuntimeError('Movie Capture did not start; camera is ready, scene not saved.')
 print('Recording started at 1920x1080,',options.fps,'fps; destination:',out,'name:',options.file_name)
 async def monitor():
  while not capture.done and capture.progress.capture_status.name!='CANCELLED':await app.next_update_async()
  if capture.progress.capture_status.name=='CANCELLED':
   print('Movie Capture was cancelled; no finished video was produced.');return
  outputs=capture.get_outputs()
  print('Movie Capture finished. Reported outputs:',outputs)
 asyncio.ensure_future(monitor())

if __name__=='__main__':
 import omni.timeline,omni.usd
 from omni.kit.viewport.utility import get_active_viewport
 timeline=omni.timeline.get_timeline_interface()
 if timeline.is_playing():raise RuntimeError('Pause playback and frame the desired establishing shot first.')
 viewport=get_active_viewport()
 if not viewport:raise RuntimeError('Open the past scene viewport first.')
 stage=omni.usd.get_context().get_stage()
 cam=create_camera(stage,viewport.transform,viewport.projection,viewport.camera_path)
 viewport.camera_path=cam
 start_capture(stage,viewport,cam)
