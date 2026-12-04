import sys,traceback
from pathlib import Path
import omni.kit.app
from pxr import Usd,UsdGeom,Gf
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
import skyline_casual_preview as m
out=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\skyline_saved_camera_test.log')
try:
    s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd')
    cams=[x for x in s.Traverse() if x.IsA(UsdGeom.Camera) and 'Waterfront_Highlight' in x.GetName()]
    if not cams: raise RuntimeError('Highlight camera not in saved stage.')
    camera=UsdGeom.Camera(cams[0]).GetCamera(0);camera.transform=UsdGeom.XformCache(0).GetLocalToWorldTransform(cams[0])
    class V: pass
    v=V();v.view=camera.frustum.ComputeViewMatrix();v.projection=camera.frustum.ComputeProjectionMatrix()
    plan=m.preflight(s,v);m.apply(s,plan);m.rollback(s,plan)
    out.write_text('PASS camera '+str(cams[0].GetPath()),encoding='utf8')
except Exception:
    out.write_text('FAIL\n'+traceback.format_exc(),encoding='utf8')
finally: omni.kit.app.get_app().post_quit()
