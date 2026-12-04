import bpy, math
from mathutils import Vector
from pathlib import Path
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
file = str(Path(__file__).parent / 'Golden_Gate_Bridge_Connected.usda')
bpy.ops.wm.usd_import(filepath=file)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
assert len(meshes) == 4, f'Unexpected mesh count: {len(meshes)}'
assert all(len(o.data.vertices) and len(o.data.polygons) for o in meshes)
for o in meshes:
    print('VALID MESH', o.name, len(o.data.vertices), len(o.data.polygons))
bpy.ops.object.camera_add(location=(1900, -2400, 1150))
camera = bpy.context.object
camera.rotation_euler = (Vector((0, 0, 65)) - camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 2600
camera.data.clip_end = 10000
scene = bpy.context.scene
scene.camera = camera
scene.render.engine = 'BLENDER_WORKBENCH'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.display.shading.show_shadows = True
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.filepath = str(Path(__file__).parent / 'Golden_Gate_Bridge_preview.png')
bpy.ops.render.render(write_still=True)
