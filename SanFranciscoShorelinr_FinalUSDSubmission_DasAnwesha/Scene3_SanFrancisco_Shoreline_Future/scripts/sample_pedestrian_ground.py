"""Measure the baked preview's lowest surface vertex, for foot grounding."""
import bpy, json, sys
sex='female' if 'female' in sys.argv else 'male'
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_'+('female' if sex=='female' else 'a')+'.blend'
bpy.ops.wm.open_mainfile(filepath=path)
objs=[o for o in bpy.data.objects if o.type=='MESH' and 'Beta_' not in o.name]
if not objs: raise RuntimeError('Character mesh missing')
data=[]
for frame in range(1,33):
 bpy.context.scene.frame_set(frame); dg=bpy.context.evaluated_depsgraph_get(); lows=[]
 for o in objs:
  ev=o.evaluated_get(dg); mesh=ev.to_mesh()
  lows.append(min((ev.matrix_world@v.co).z for v in mesh.vertices));ev.to_mesh_clear()
 data.append(min(lows)*100)
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\ground_'+sex+'.json'
with open(out,'w',encoding='utf8') as f:json.dump(data,f)
print('GROUND',sex,data)
