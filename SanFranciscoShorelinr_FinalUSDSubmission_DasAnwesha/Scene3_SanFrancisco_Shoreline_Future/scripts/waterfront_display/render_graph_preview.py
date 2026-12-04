import bpy, math
from mathutils import Vector
from pathlib import Path
root=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display')
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=str(root/'Sea_Level_2030_2100_Display_Graph.usdc'))
bpy.context.view_layer.update()
objects=list(bpy.context.scene.objects)
digits={'0':'abcdef','2':'abdeg','3':'abcdg'}
for o in objects:
    if o.type not in ('MESH','CURVE'): continue
    name=o.name
    if name.startswith(('Year_', 'Rise_')):
        prefix,i,seg=name.split('_')
        value='2030' if prefix=='Year' else '0000'
        o.hide_render=seg not in digits[value[int(i)]]
    if name in ('Body','Footing'): color=(.025,.045,.065,1)
    elif name=='Face': color=(.009,.025,.036,1)
    elif name=='GaugeTrack': color=(.008,.06,.09,1)
    elif name.startswith(('Year_','Rise_')) or name in ('DecimalPoint','HeaderAccent','LeftAccent','RightAccent'): color=(.08,.8,.95,1)
    elif name in ('GaugeBaseline','GaugeRise'): color=(.015,.35,.55,1)
    elif name.startswith('GaugeTick') or name in ('Gauge0','Gauge50','Gauge100','Gauge150','GaugeLabel','Title','Subtitle','Scenario','YearLabel','RiseLabel','ZeroNote','SourceNote','ProjectedNote'): color=(.85,.91,.91,1)
    else: color=(.58,.64,.67,1)
    o.color=color
allpoints=[o.matrix_world @ Vector(corner) for o in objects if o.type=='MESH' for corner in o.bound_box]
lo=Vector((min(v[i] for v in allpoints) for i in range(3)))
hi=Vector((max(v[i] for v in allpoints) for i in range(3)))
print('BOUNDS',lo[:],hi[:])
scene=bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO'
scene.display.shading.color_type='OBJECT'
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.world.color=(.035,.035,.035)
scene.render.resolution_x=1500; scene.render.resolution_y=1300; scene.render.resolution_percentage=100
scene.camera=None
bpy.ops.object.camera_add()
cam=bpy.context.object
# Blender USD import converts Y-up to Z-up; inspect bounds to aim horizontally.
center=(lo+hi)/2
size=hi-lo
axis=min(range(3),key=lambda i:size[i])
offset=Vector((0,0,0));offset[axis]=-max(size)*3
cam.location=center+offset
direction=center-cam.location
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=max(size.x,size.y,size.z)*1.20
scene.camera=cam
scene.frame_set(0)
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(root/'Sea_Level_Graph_Preview.png')
bpy.ops.render.render(write_still=True)
print('PREVIEW',scene.render.filepath)

