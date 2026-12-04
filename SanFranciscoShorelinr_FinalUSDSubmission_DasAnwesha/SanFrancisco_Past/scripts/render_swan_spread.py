import bpy
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\rigged_swan_spread.usdc')
scene=bpy.context.scene;scene.frame_set(180)
bpy.ops.object.camera_add(location=(3,-4,2.6));cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,.5))-cam.location).to_track_quat('-Z','Y').to_euler();scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=3.5
bpy.ops.object.light_add(type='AREA',location=(1,-2,5));bpy.context.object.data.energy=700;bpy.context.object.data.size=7
scene.render.engine='CYCLES';scene.cycles.samples=20;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.world.color=(.4,.4,.4);scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\swan_spread_preview.png';bpy.ops.render.render(write_still=True)
