import bpy,json
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_a.blend')
o=next(o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)
uv=o.data.uv_layers.active.data
def good(v):
 x,y=v.x,1-v.y
 return (.03<x<.53 and .68<y<.97) or (.57<x<.73 and .40<y<.98) or (.89<x<.985 and .37<y<.65)
ids=[p.index for p in o.data.polygons if all(good(uv[i].uv) for i in p.loop_indices)]
print('JACKET_COUNT',len(ids), 'FACES',len(o.data.polygons),flush=True)
mat=bpy.data.materials.new('JacketTest');mat.use_nodes=True;mat.diffuse_color=(.55,.12,.03,1);mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.55,.12,.03,1)
o.data.materials.append(mat)
for i in ids:o.data.polygons[i].material_index=len(o.data.materials)-1
with open(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\male_jacket_indices.json','w') as f:json.dump(ids,f)
bpy.context.scene.frame_set(1);bpy.context.scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\male_jacket_inspection.png';bpy.ops.render.render(write_still=True)
