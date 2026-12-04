import bpy
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parent
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=str(root/'San_Francisco_Shoreline_Concept.usda'))
bpy.ops.object.camera_add(location=(4200,-4300,2700));cam=bpy.context.object
cam.rotation_euler=(Vector((400,0,50))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=5300;cam.data.clip_end=30000
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.render.resolution_x=1400;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.filepath=str(root/'San_Francisco_Shoreline_Concept_Preview.png');bpy.ops.render.render(write_still=True)
