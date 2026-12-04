import bpy,json
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse'
bpy.ops.wm.open_mainfile(filepath=out+r'\female_walkstyle_0.blend')
orig=bpy.data.objects['World']
def children(o):
    yield o
    for c in o.children: yield from children(c)
objects=list(children(orig))
rigs=[o for o in objects if o.type=='ARMATURE']
assert len(rigs)==1, [o.name for o in rigs]
bpy.ops.object.select_all(action='DESELECT')
for o in objects:o.select_set(True)
scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=32;scene.render.fps=30
clip=out+r'\female_distinct_walk.usdc'
bpy.ops.wm.usd_export(filepath=clip,selected_objects_only=True,export_animation=True,export_materials=True,export_armatures=True,export_textures_mode='NEW',relative_paths=True,root_prim_path='/Character')
meshes=[o for o in objects if o.type=='MESH']
assert meshes
ground=[]
for frame in range(1,33):
    scene.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get();lows=[]
    for o in meshes:
        ev=o.evaluated_get(dg);m=ev.to_mesh()
        lows.append(min((ev.matrix_world@v.co).z for v in m.vertices));ev.to_mesh_clear()
    ground.append(min(lows)*100)
with open(out+r'\people_assets\ground_female_distinct.json','w',encoding='utf8') as f:json.dump(ground,f)
print('EXPORT',clip,'GROUND',min(ground),max(ground))
