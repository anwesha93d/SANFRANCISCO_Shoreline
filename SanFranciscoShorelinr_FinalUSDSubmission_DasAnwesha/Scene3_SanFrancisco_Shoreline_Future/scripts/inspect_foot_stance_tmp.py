import bpy
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_a.blend')
o=next(o for o in bpy.data.objects if o.type=='MESH' and 'Cesar' in o.name)
groupnames=['L_Foot','L_ToeBase','R_Foot','R_ToeBase']
ids={n:o.vertex_groups[n].index for n in groupnames}
chosen={side:[v.index for v in o.data.vertices if any(g.group in (ids[side+'_Foot'],ids[side+'_ToeBase']) and g.weight>0.3 for g in v.groups)] for side in ('L','R')}
for frame in range(1,33):
 bpy.context.scene.frame_set(frame);ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
 feet=[min((ev.matrix_world@mesh.vertices[i].co).z for i in chosen[side])*100 for side in ('L','R')]
 print(frame,round(feet[0],1),round(feet[1],1),'delta',round(abs(feet[0]-feet[1]),1));ev.to_mesh_clear()
