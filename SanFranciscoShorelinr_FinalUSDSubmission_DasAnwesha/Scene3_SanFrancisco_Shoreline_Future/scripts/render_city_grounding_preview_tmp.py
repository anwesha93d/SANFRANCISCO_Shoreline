import bpy,sys,math
from mathutils import Vector
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Sdf
path=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\city_grounding\preview_scene.usda'
saved=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
asset=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\city_grounding\city_grounding_28a62fec4d0745a79d1d6fa7ed3d51dc.usdc'
s=Usd.Stage.CreateNew(path);UsdGeom.SetStageUpAxis(s,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(s,.01)
p=UsdGeom.Xform.Define(s,'/City').GetPrim();p.GetReferences().AddReference(saved,'/SanFrancisco_City_Backdrop/ColoredWaterfront')
g=UsdGeom.Xform.Define(s,'/City/CityGrounding').GetPrim();g.GetReferences().AddReference(asset)
s.SetDefaultPrim(p);s.GetRootLayer().Save()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=path,import_visible_only=True,import_cameras=False,import_lights=False)
ob=[o for o in bpy.context.scene.objects if o.type=='MESH']
if len(ob)<20: raise RuntimeError('City did not import')
pts=[o.matrix_world@Vector(v) for o in ob for v in o.bound_box]
lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
center=(lo+hi)/2;size=hi-lo
bpy.ops.object.camera_add(location=(center.x+size.x*1.3,center.y-size.y*1.8,center.z+size.z*.9));cam=bpy.context.object
cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=max(size.x,size.y)*1.4;cam.data.clip_end=1e7
sc=bpy.context.scene;sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_shadows=True
sc.render.resolution_x=1200;sc.render.resolution_y=800;sc.render.resolution_percentage=100
sc.render.filepath=r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\city_grounding\preview_grounded_city.png';bpy.ops.render.render(write_still=True)
print('CITY_PREVIEW_DONE',len(ob),lo[:],hi[:])
