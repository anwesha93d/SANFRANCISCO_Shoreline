import bpy,sys,os
os.environ['PXR_USDC_EMIT_DEPRECATION_WARNINGS']='0'
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pathlib import Path
from pxr import Usd,UsdGeom,Gf
from mathutils import Vector
sys.path.insert(0,r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
import balance_city_skyline as mod
folder=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\city_grounding')
saved=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
original=Usd.Stage.Open(saved,Usd.Stage.LoadNone);original.GetPrimAtPath('/World/Golden_Gate_Bridge_Connected').Load()
plan=mod.preflight(original)
for suffix,balanced in [('before',False),('after',True)]:
    filepath=str(folder/('city_bridge_preview_'+suffix+'.usda'))
    stage=Usd.Stage.CreateNew(filepath);UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.y);UsdGeom.SetStageMetersPerUnit(stage,.01)
    city=UsdGeom.Xform.Define(stage,'/SanFrancisco_City_Backdrop').GetPrim();city.GetReferences().AddReference(saved,'/SanFrancisco_City_Backdrop')
    UsdGeom.Xform.Define(stage,'/World')
    bridge=UsdGeom.Xform.Define(stage,'/World/Golden_Gate_Bridge_Connected').GetPrim();bridge.GetReferences().AddReference(saved,'/World/Golden_Gate_Bridge_Connected')
    if balanced:
        for p,old,matrix,before in plan['prims']:
            q=stage.GetPrimAtPath(p.GetPath());xf=UsdGeom.Xformable(q);ops=xf.GetOrderedXformOps();op=xf.AddTransformOp(opSuffix=mod.OP);op.Set(matrix);xf.SetXformOpOrder([op]+ops)
        for a,v in plan['shaders']: stage.GetAttributeAtPath(a.GetPath()).Set(v)
    stage.GetRootLayer().Save()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.usd_import(filepath=filepath,import_visible_only=True,import_cameras=False,import_lights=False)
    # USD importer maps Y-up to Blender Z-up. Frame the entire city and bridge
    # from the waterfront side using the same camera for both renderings.
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    if len(meshes)<20: raise RuntimeError('City geometry did not load')
    pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)));hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)));center=(lo+hi)/2;size=hi-lo
    if not balanced: base_center,base_size=center.copy(),size.copy()
    center,size=base_center,base_size
    bpy.ops.object.camera_add(location=(center.x+size.x*1.9,center.y+size.y*.8,center.z+size.z*.5));cam=bpy.context.object
    cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=max(size.x,size.y)*1.38;cam.data.clip_end=1e7
    sc=bpy.context.scene;sc.camera=cam;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_shadows=True
    sc.render.resolution_x=1100;sc.render.resolution_y=650;sc.render.resolution_percentage=100;sc.render.filepath=str(folder/('preview_balance_'+suffix+'.png'));bpy.ops.render.render(write_still=True)
    print('PREVIEW_READY',suffix, len(meshes), flush=True)
