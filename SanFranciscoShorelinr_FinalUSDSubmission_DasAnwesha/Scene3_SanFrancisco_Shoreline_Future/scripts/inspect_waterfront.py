import bpy
from pathlib import Path
from mathutils import Vector
root=Path(__file__).parent / 'San_Francisco_Waterfront_Refined'
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=str(root/'Waterfront_Collection.usda'))
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(meshes)>=10, f'Unexpected mesh count: {len(meshes)}'
print('Imported meshes:',len(meshes),'faces:',sum(len(o.data.polygons) for o in meshes))
bpy.ops.object.camera_add(location=(340,-510,250))
camera=bpy.context.object
camera.rotation_euler=(Vector((0,0,13))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=420;camera.data.clip_end=5000
scene=bpy.context.scene;scene.camera=camera;scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.filepath=str(root/'Waterfront_Preview.png')
bpy.ops.render.render(write_still=True)
