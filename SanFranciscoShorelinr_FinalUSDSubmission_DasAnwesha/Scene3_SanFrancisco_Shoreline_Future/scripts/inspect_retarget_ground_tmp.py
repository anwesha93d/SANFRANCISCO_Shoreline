import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_a.blend')
o=next(o for o in bpy.data.objects if o.type=='MESH' and 'Cesar' in o.name)
for frame in range(1,33):
 bpy.context.scene.frame_set(frame); dg=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dg);mesh=ev.to_mesh()
 bottom=min((ev.matrix_world@v.co).z for v in mesh.vertices)
 print(frame,round(bottom,4))
 ev.to_mesh_clear()
