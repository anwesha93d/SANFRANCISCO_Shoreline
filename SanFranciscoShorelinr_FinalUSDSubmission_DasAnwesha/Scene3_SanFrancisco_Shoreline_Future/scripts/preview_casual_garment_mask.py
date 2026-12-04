import bpy,json
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_female.blend')
ids=json.load(open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\casual_jacket_face_indices.json'))
obj=next(o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)
mat=bpy.data.materials.new('RedJacketPreview');mat.use_nodes=True;mat.diffuse_color=(.65,.03,.03,1)
mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.65,.03,.03,1)
obj.data.materials.append(mat)
for i in ids:obj.data.polygons[i].material_index=len(obj.data.materials)-1
bpy.context.scene.frame_set(1);bpy.context.scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\casual_jacket_mask_preview2.png';bpy.ops.render.render(write_still=True)
