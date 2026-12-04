import bpy
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_CoastalPlanters.usdc')
def mat(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);return m
colors=[(.095,.19,.12),(.13,.25,.14),(.18,.29,.16),(.24,.32,.19)]
mats=[mat('Leaf_%d'%i,c) for i,c in enumerate(colors)]
wood=mat('Teak',(.5,.25,.09));tub=mat('Graphite',(.08,.13,.17));rim=mat('Silver',(.47,.55,.57));soil=mat('Soil',(.055,.035,.022))
for obj in bpy.context.scene.objects:
    if obj.type!='MESH':continue
    chosen=None
    for i in range(4):
        if 'CoastalBroadLeaves_%02d'%i in obj.name:chosen=mats[i]
    if 'Teak' in obj.name:chosen=wood
    if 'TubBody' in obj.name:chosen=tub
    if 'TubSoil' in obj.name:chosen=soil
    if 'Rim' in obj.name:chosen=rim
    if chosen:obj.data.materials.clear();obj.data.materials.append(chosen)
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
bpy.ops.object.camera_add(location=(-9,-10,6))
camera=bpy.context.object;camera.rotation_euler=(Vector((-2,0,2))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=10.0;scene.camera=camera
scene.render.resolution_x=1200;scene.render.resolution_y=760;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Coastal_Planters_Preview.png'
bpy.ops.render.render(write_still=True)
print('PREVIEW',scene.render.filepath)
