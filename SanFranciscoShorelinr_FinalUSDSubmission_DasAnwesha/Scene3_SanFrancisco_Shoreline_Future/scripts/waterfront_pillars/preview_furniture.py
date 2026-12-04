import bpy
from mathutils import Vector
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Waterfront_Reference_Models_Telescoping_Furniture.usdc')
def viewport_mat(name,color):
    material=bpy.data.materials.new(name);material.diffuse_color=(*color,1)
    return material
leaf=viewport_mat('Preview Foliage',(.075,.27,.095))
bark=viewport_mat('Preview Bark',(.23,.12,.06))
wood=viewport_mat('Preview Teak',(.50,.25,.09))
graphite=viewport_mat('Preview Planter',(.08,.13,.17))
silver=viewport_mat('Preview Trim',(.47,.55,.57))
for ob in bpy.context.scene.objects:
    if ob.type!='MESH': continue
    for name,material in [('TreeLeafClusters',leaf),('TreeTrunk',bark),('Teak',wood),('TubBody',graphite),('TubSoil',bark),('Rim',silver)]:
        if name in ob.name:
            ob.data.materials.clear();ob.data.materials.append(material);break
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='MATERIAL'
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
bpy.ops.object.camera_add(location=(-13,-20,7.0))
camera=bpy.context.object
camera.rotation_euler=(Vector((0,0,1.5))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=17.5;scene.camera=camera
scene.render.resolution_x=1200;scene.render.resolution_y=760;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_pillars\Furniture_Concept_Preview.png'
bpy.ops.render.render(write_still=True)
print('PREVIEW_SUCCESS',scene.render.filepath)
