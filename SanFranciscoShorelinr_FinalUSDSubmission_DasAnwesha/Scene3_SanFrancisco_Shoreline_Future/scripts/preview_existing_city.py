import bpy
from mathutils import Vector
asset=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\assets\San_Francisco_California_USA.usdz'
out=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\San_Francisco_City_Asset_Preview.png'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=asset)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
coords=[o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
low=Vector(tuple(min(v[i] for v in coords) for i in range(3))); high=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
center=(low+high)/2; d=max(high.x-low.x,high.y-low.y)
print('MESHES',len(meshes),'BOUNDS',low,high)
bpy.ops.object.camera_add(location=center+Vector((d*.95,-d*1.2,d*.58)))
camera=bpy.context.object; camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.type='ORTHO';camera.data.ortho_scale=d*1.65
scene=bpy.context.scene;scene.camera=camera;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100;scene.render.filepath=out
bpy.ops.render.render(write_still=True)
print('PREVIEW:',out)
