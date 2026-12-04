import bpy, json, sys
from mathutils import Vector
file=('retarget_preview_female.blend' if '--female' in sys.argv else 'routes_retarget_prototype.blend')
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'+'\\'+file)
root=bpy.data.objects['World']; pieces=[]
def walk(o):
 if o.type=='MESH': pieces.append(o)
 for c in o.children: walk(c)
walk(root)
vals=[]
for t in range(1,33):
 bpy.context.scene.frame_set(t); dg=bpy.context.evaluated_depsgraph_get(); low=1e9
 for p in pieces:
  e=p.evaluated_get(dg); low=min(low,min((e.matrix_world@Vector(c)).z for c in e.bound_box))
 vals.append(round(low*100,3))
print('FOOT_CYCLE_CM',json.dumps(vals))
