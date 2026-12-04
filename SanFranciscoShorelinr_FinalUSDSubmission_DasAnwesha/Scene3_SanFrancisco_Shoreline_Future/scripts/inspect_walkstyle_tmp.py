import bpy
from pathlib import Path
base=Path(r'C:\Users\anwes\OneDrive\Desktop\ELIAN\ELIAN_FINAL\Source\FBX\Walks\In_Place')
for path in base.glob('*.fbx'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(path))
    a=next((o for o in bpy.data.objects if o.type=='ARMATURE'),None)
    print('CLIP',path.name,'FRAMES',tuple(a.animation_data.action.frame_range) if a and a.animation_data and a.animation_data.action else None)
