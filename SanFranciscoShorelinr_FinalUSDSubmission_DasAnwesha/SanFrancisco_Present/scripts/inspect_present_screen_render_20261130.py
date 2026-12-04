import carb.settings,omni.usd
from pxr import UsdGeom,UsdShade
s=carb.settings.get_settings(); stage=omni.usd.get_context().get_stage()
keys=['/rtx-transient/resourcemanager/enableTextureStreaming','/rtx-transient/resourcemanager/texturestreaming/memoryBudget','/rtx-transient/resourcemanager/maxMipCount','/rtx/resourcemanager/gpuBudgetPriority','/rtx-transient/resourcemanager/compressionMipSizeThreshold']
lines=['stage '+stage.GetRootLayer().realPath]+[k+' = '+repr(s.get(k)) for k in keys]
for p in stage.Traverse():
 if 'Readable_graph' in p.GetName() or ('Legible_Screens_And_Standing_2026' in str(p.GetPath()) and p.GetName()=='Texture'):
  if p.GetName().startswith('Readable_graph'):
   lines.append(str(p.GetPath())+' visibility '+str(UsdGeom.Imageable(p).ComputeVisibility()))
  else:
   a=p.GetAttribute('inputs:file'); lines.append(str(p.GetPath())+' texture '+str(a.Get() if a else None))
with open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\present_screen_render_audit.txt','w',encoding='utf-8') as out:out.write('\n'.join(lines))
print('Screen render inspection complete.')
