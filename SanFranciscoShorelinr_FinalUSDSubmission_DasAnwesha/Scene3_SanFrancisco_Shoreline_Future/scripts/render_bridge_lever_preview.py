import bpy
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\BridgeLever_2100_Preview.usda')
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('MESHES:',len(meshes),[o.name for o in meshes[:15]])
points=[o.matrix_world @ Vector(v) for o in meshes for v in o.bound_box]
if not points: raise RuntimeError('No bridge meshes imported')
lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
print('BOUNDS:',tuple(lo),tuple(hi))
center=(lo+hi)/2
span=hi-lo
side=0 if span.x<span.y else 1
location=center.copy()
location[side]+=max(span.x,span.y)*1.6
location.z+=max(span.x,span.y)*.22
bpy.ops.object.camera_add(location=location)
cam=bpy.context.object
target=center
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'
cam.data.ortho_scale=max(span.x,span.y,span.z)*1.25
cam.data.clip_end=max(span.x,span.y,span.z)*10
scene=bpy.context.scene
scene.camera=cam
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='MATERIAL'
scene.display.shading.show_shadows=True
scene.render.resolution_x=1500
scene.render.resolution_y=650
scene.render.resolution_percentage=100
scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\BridgeLever_2100_Preview.png'
bpy.ops.render.render(write_still=True)
