import bpy
f=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\retarget_preview_a.blend'
bpy.ops.wm.open_mainfile(filepath=f)
scene=bpy.context.scene
for o in bpy.data.objects:
 if o.type=='MESH':o.hide_render=('Beta_' not in o.name)
for n in (1,9,17,25):
 scene.frame_set(n);scene.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\source_preview_%02d.png'%n;bpy.ops.render.render(write_still=True)
