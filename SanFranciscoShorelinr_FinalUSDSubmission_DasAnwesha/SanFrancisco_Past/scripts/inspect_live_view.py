import json
from pathlib import Path
import omni.usd
from omni.kit.viewport.utility import get_active_viewport
from pxr import UsdGeom
stage=omni.usd.get_context().get_stage();vp=get_active_viewport()
out=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
data={'view':[[float(vp.view[i][j]) for j in range(4)] for i in range(4)],'projection':[[float(vp.projection[i][j]) for j in range(4)] for i in range(4)],'camera_path':str(vp.camera_path),'root':stage.GetRootLayer().realPath,'end':stage.GetEndTimeCode()}
for name in ('WaterSwan','WalkingSwan'):
 p=stage.GetPrimAtPath('/Past_Cinematic_Swans_20261129/'+name);a=p.GetAttribute('xformOp:translate');r=p.GetAttribute('xformOp:rotateY')
 data[name]={'position':list(a.Get(0)),'heading':r.Get(0),'visibility':str(UsdGeom.Imageable(p).ComputeVisibility(0))}
(out/'live_past_view_tmp.json').write_text(json.dumps(data,indent=2));stage.GetRootLayer().Export(str(out/'live_past_layer_tmp.usda'))
print('Live scene diagnostics captured; no scene edits were made.')
