import bpy,math
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\swan_model_real.glb')
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
print('MESHES',[(o.name,tuple(round(float(x),3) for x in o.dimensions)) for o in meshes])
bpy.ops.wm.usd_export(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\past_swan.usdc',selected_objects_only=False,export_materials=True,root_prim_path='/Swan')
mins=Vector((1e8,1e8,1e8));maxs=Vector((-1e8,-1e8,-1e8))
for o in meshes:
 for corner in o.bound_box:
  p=o.matrix_world@Vector(corner)
  for k in range(3):mins[k]=min(mins[k],p[k]);maxs[k]=max(maxs[k],p[k])
center=(mins+maxs)/2;size=max(maxs-mins)
bpy.ops.object.camera_add(location=center+Vector((size*2,-size*3,size*1.5)));cam=bpy.context.object;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();bpy.context.scene.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=size*1.5
bpy.ops.object.light_add(type='AREA',location=center+Vector((size,-size,size*3)));bpy.context.object.data.energy=500;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=size*4
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100;scene.world.color=(.4,.4,.4);scene.render.image_settings.file_format='PNG';scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\swan_preview.png';bpy.ops.render.render(write_still=True)
