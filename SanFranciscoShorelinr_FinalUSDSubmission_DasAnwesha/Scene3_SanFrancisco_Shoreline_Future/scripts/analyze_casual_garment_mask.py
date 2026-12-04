"""Identify blue clothing faces from the existing model's UV/color atlas."""
import bpy, sys, json
from pathlib import Path
bpy.ops.wm.open_mainfile(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_female.blend')
tex=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Business_F_0002\Actor\business-f-0002\Materials\Textures\Character_0\Character_0_BaseColor.jpg'
img=bpy.data.images.load(tex,check_existing=False);img.scale(1024,1024)
pixels=list(img.pixels); w,h=img.size
def col(uv):
 x=max(0,min(w-1,int((uv.x%1)*w)));y=max(0,min(h-1,int((uv.y%1)*h)));i=4*(y*w+x)
 return pixels[i:i+3]
print('COLOUR TEST',col(type('V',(),{'x':.50,'y':.7})()),col(type('V',(),{'x':.25,'y':.8})()),flush=True)
for obj in bpy.data.objects:
 if obj.type!='MESH' or obj.hide_render or not obj.data.uv_layers.active:continue
 print('MESH',obj.name,len(obj.data.polygons),flush=True)
 uv=obj.data.uv_layers.active.data
 inds=[]
 for poly in obj.data.polygons:
  colors=[col(uv[li].uv) for li in poly.loop_indices]
  if all(b>r*1.055 and b>g*1.015 and b>.22 and g>.15 for r,g,b in colors): inds.append(poly.index)
 print('SELECTED',len(inds),flush=True)
 mat=bpy.data.materials.new('JacketPreview');mat.diffuse_color=(.55,.1,.13,1)
 obj.data.materials.append(mat)
 for index in inds:obj.data.polygons[index].material_index=len(obj.data.materials)-1
 Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\casual_jacket_face_indices.json').write_text(json.dumps(inds))
bpy.context.scene.display.shading.color_type='MATERIAL'
bpy.context.scene.frame_set(1);bpy.context.scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\casual_jacket_mask_preview.png';bpy.ops.render.render(write_still=True)
