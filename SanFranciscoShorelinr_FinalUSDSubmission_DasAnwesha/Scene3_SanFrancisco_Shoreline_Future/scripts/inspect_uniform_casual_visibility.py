import bpy, sys
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:]
src,out=args
bpy.ops.wm.open_mainfile(filepath=src)
for o in bpy.data.objects:
    if o.type=='MESH':
        print('MESH',o.name,'visible',not o.hide_render,flush=True)
        if ('Safety_vest' in o.name or 'Work_gloves' in o.name) and not o.hide_render:
            o.hide_render=True
bpy.context.scene.render.filepath=out
bpy.ops.render.render(write_still=True)
