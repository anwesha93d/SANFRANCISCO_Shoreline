from pathlib import Path
from pxr import Usd, UsdGeom, UsdLux
import bpy
from mathutils import Vector
root=Path(__file__).parent/'San_Francisco_Skyline'
stage=Usd.Stage.Open(str(root/'Skyline_Source.usda'))
assert stage
dest=root/'San_Francisco_Skyline_Self_Contained.usda'
stage.Flatten().Export(str(dest))
check=Usd.Stage.Open(str(dest)); assert check
meshes=[p for p in check.Traverse() if p.IsA(UsdGeom.Mesh)]
lights=[p for p in check.Traverse() if p.HasAPI(UsdLux.LightAPI)]
assert len(meshes)>=20 and not lights
print('Validated flattened USD:',len(meshes),'meshes,',len(lights),'lights')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.wm.usd_import(filepath=str(dest))
objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)>=20
bpy.ops.object.camera_add(location=(1000,-1250,800))
camera=bpy.context.object;camera.rotation_euler=(Vector((0,240,80))-camera.location).to_track_quat('-Z','Y').to_euler()
camera.data.type='ORTHO';camera.data.ortho_scale=1500;camera.data.clip_end=10000
scene=bpy.context.scene;scene.camera=camera;scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True
scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
scene.render.filepath=str(root/'Skyline_Preview.png');bpy.ops.render.render(write_still=True)
