"""Subtle shoreline mist, a more legible data display, and a larger bridge.

Open SanFrancisco_Present.usd in Omniverse and run with the root layer as the
edit target. Uses the existing future project's mist texture. Fog is animated
translucent cards, not a physical weather simulation. Does not save the stage.
"""
from pathlib import Path
import math, shutil
from pxr import Usd, UsdGeom, UsdShade, Sdf, Gf, Vt

FOG='/Present_Shoreline_Mist_20261127'
WALL='/World/Present_Digital_Glass_Wall'
BRIDGE='/World/Golden_Gate_Bridge_Connected'
CITY='/SanFrancisco_City_Backdrop'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
WATER='/World/Present_Water/Water_Surface'
PNG='Present_Shoreline_Mist.png'

def run(stage):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    root=stage.GetRootLayer()
    if not root.realPath or Path(root.realPath).name.lower()!='sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=root: raise RuntimeError('Set the present USD root layer as Edit Target.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected Y-up centimetre stage.')
    if stage.GetPrimAtPath(FOG) or stage.GetPrimAtPath(WALL+'/Display_Contrast'):
        raise RuntimeError('This refinement has already been applied; no duplicate was added.')
    bridge=stage.GetPrimAtPath(BRIDGE);city=stage.GetPrimAtPath(CITY);water=stage.GetPrimAtPath(WATER);wall=stage.GetPrimAtPath(WALL)
    shader=stage.GetPrimAtPath(WALL+'/Looks/Subtle_Cyan_Display/Shader')
    if not all([bridge,city,water,wall,shader]): raise RuntimeError('Expected bridge, city, water, or glass display was not found.')
    stage.Load(bridge.GetPath())
    def bound(prim):
        cache=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
        b=cache.ComputeWorldBound(prim).ComputeAlignedBox()
        if b.IsEmpty(): raise RuntimeError('Missing geometry: '+str(prim.GetPath()))
        return b
    bb=bound(bridge);cb=bound(city);wb=bound(water)
    if cb.GetMax()[0]>=bb.GetMin()[0]-1000: raise RuntimeError('The shoreline is not behind the bridge as expected; no changes made.')
    if not bridge.GetAttribute('xformOp:scale') or bridge.GetAttribute('xformOp:scale').GetTimeSamples():
        raise RuntimeError('Bridge scale is missing or animated; no changes made.')
    scale=bridge.GetAttribute('xformOp:scale');old_scale=scale.Get()
    if not old_scale or min(old_scale)<=0: raise RuntimeError('Bridge scale is invalid.')
    rows=[stage.GetPrimAtPath(WALL+'/Datum_Label'),stage.GetPrimAtPath(WALL+'/Partial_Label')]
    rows += [stage.GetPrimAtPath(WALL+'/Reading_%02d'%i) for i in range(11)]
    if not all(rows): raise RuntimeError('The existing monthly reading labels were not found.')
    saved=[]
    for p in rows:
        attr=UsdGeom.Mesh(p).GetPointsAttr()
        if not attr or attr.GetTimeSamples() or not attr.Get(): raise RuntimeError('Unexpected display geometry; no changes made.')
        saved.append((attr,attr.Get()))
    color=shader.GetAttribute('inputs:emissiveColor');diffuse=shader.GetAttribute('inputs:diffuseColor')
    if not color or not diffuse or color.GetTimeSamples() or diffuse.GetTimeSamples(): raise RuntimeError('Unexpected display material; no changes made.')
    old_color=color.Get();old_diffuse=diffuse.Get()
    project=Path(root.realPath).parent
    texture_source=project.parent/'Scene3_SanFrancisco_Shoreline_Future'/'scripts'/'shoreline_fog_20261124.png'
    texture_dest=project/'assets'/PNG
    if not texture_source.is_file() or not texture_dest.parent.is_dir(): raise RuntimeError('The existing shoreline fog texture or present assets folder is missing.')
    if texture_dest.exists() and texture_dest.read_bytes()!=texture_source.read_bytes(): raise RuntimeError('A different mist texture already exists in the present assets folder.')
    near_city=cb.GetMax()[0];near_bridge=bb.GetMin()[0]
    zs=max(bb.GetMin()[2]-600,cb.GetMin()[2]);ze=min(bb.GetMax()[2]+600,cb.GetMax()[2]+1200)
    if ze-zs<1000: raise RuntimeError('The bridge and skyline do not overlap enough to place the mist.')
    if not texture_dest.exists(): shutil.copy2(texture_source,texture_dest)
    try:
        # Enlarge the existing text meshes; do not touch visibility keyframes.
        reading_points=saved[2][1]
        anchor=min(p[0] for p in reading_points)
        all_x=[];all_y=[];text_z=None
        for i,(attr,points) in enumerate(saved):
            row_y=185.0 if i==0 else (105.0 if i==1 else 145.0)
            min_y=min(p[1] for p in points)
            new=Vt.Vec3fArray([Gf.Vec3f(anchor+(p[0]-anchor)*1.8,row_y+(p[1]-min_y)*1.8,p[2]) for p in points])
            attr.Set(new)
            all_x.extend(p[0] for p in new);all_y.extend(p[1] for p in new)
            text_z=new[0][2]
        color.Set(Gf.Vec3f(.16,.82,.92));diffuse.Set(Gf.Vec3f(.08,.55,.62))
        # A lightly tinted translucent glass backing improves contrast.
        looks=UsdGeom.Scope.Define(stage,WALL+'/Display_Contrast')
        material=UsdShade.Material.Define(stage,WALL+'/Display_Contrast/Material')
        back=UsdShade.Shader.Define(stage,WALL+'/Display_Contrast/Material/Shader');back.CreateIdAttr('UsdPreviewSurface')
        back.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.025,.07,.09));back.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.25);back.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(.38)
        material.CreateSurfaceOutput().ConnectToSource(back.ConnectableAPI(),'surface')
        plate=UsdGeom.Cube.Define(stage,WALL+'/Display_Contrast/Backing');plate.CreateSizeAttr(1)
        plate.AddTranslateOp().Set(Gf.Vec3d((min(all_x)+max(all_x))/2,(min(all_y)+max(all_y))/2,text_z-1.6))
        plate.AddScaleOp().Set(Gf.Vec3f(max(all_x)-min(all_x)+35,max(all_y)-min(all_y)+30,.7))
        UsdShade.MaterialBindingAPI.Apply(plate.GetPrim()).Bind(material)
        scale.Set(type(old_scale)(*[v*1.12 for v in old_scale]))
        enlarged=bound(bridge);sidewalk=stage.GetPrimAtPath(SIDEWALK)
        if sidewalk:
            stage.Load(sidewalk.GetPath());sw=bound(sidewalk)
            xoverlap=enlarged.GetMax()[0]>sw.GetMin()[0] and enlarged.GetMin()[0]<sw.GetMax()[0]
            zoverlap=enlarged.GetMax()[2]>sw.GetMin()[2] and enlarged.GetMin()[2]<sw.GetMax()[2]
            if xoverlap and zoverlap: raise RuntimeError('Enlarging the bridge would overlap the sidewalk; no changes made.')
        # Reuse the future project's translucent fog texture on three moving,
        # double-sided cards between the city and the bridge.
        UsdGeom.Xform.Define(stage,FOG)
        mat=UsdShade.Material.Define(stage,FOG+'/Mist')
        surf=UsdShade.Shader.Define(stage,FOG+'/Mist/Surface');surf.CreateIdAttr('UsdPreviewSurface')
        surf.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.74,.80,.84));surf.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.035,.04,.045));surf.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(1)
        uv=UsdShade.Shader.Define(stage,FOG+'/Mist/UV');uv.CreateIdAttr('UsdPrimvarReader_float2');uv.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st');uv.CreateOutput('result',Sdf.ValueTypeNames.Float2)
        tex=UsdShade.Shader.Define(stage,FOG+'/Mist/Texture');tex.CreateIdAttr('UsdUVTexture');tex.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath('./assets/'+PNG));tex.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(uv.ConnectableAPI(),'result');tex.CreateInput('sourceColorSpace',Sdf.ValueTypeNames.Token).Set('raw');tex.CreateInput('scale',Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(1,1,1,.5));tex.CreateOutput('a',Sdf.ValueTypeNames.Float)
        surf.CreateInput('opacity',Sdf.ValueTypeNames.Float).ConnectToSource(tex.ConnectableAPI(),'a');mat.CreateSurfaceOutput().ConnectToSource(surf.ConnectableAPI(),'surface')
        start=stage.GetStartTimeCode();end=stage.GetEndTimeCode();duration=max(1,end-start)
        for i,blend in enumerate((.2,.5,.8)):
            x=near_city+(near_bridge-near_city)*blend
            layer=UsdGeom.Xform.Define(stage,FOG+'/Mist_%d'%i);move=layer.AddTranslateOp()
            for j in range(9):
                t=start+duration*j/8;drift=120*(math.sin(2*math.pi*j/8+i*.6)-math.sin(i*.6));move.Set(Gf.Vec3d(x,0,drift),Usd.TimeCode(t))
            mesh=UsdGeom.Mesh.Define(stage,layer.GetPath().AppendChild('Sheet'));y0=wb.GetMax()[1]+8;y1=y0+500
            mesh.CreatePointsAttr([Gf.Vec3f(0,y0,zs),Gf.Vec3f(0,y0,ze),Gf.Vec3f(0,y1,ze),Gf.Vec3f(0,y1,zs)]);mesh.CreateFaceVertexCountsAttr([4]);mesh.CreateFaceVertexIndicesAttr([0,1,2,3]);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
            st=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex);st.Set(Vt.Vec2fArray([Gf.Vec2f(0,0),Gf.Vec2f(1,0),Gf.Vec2f(1,1),Gf.Vec2f(0,1)]));UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
        print('Added gentle shoreline mist, enlarged the glass display, and increased the bridge by 12%.')
        print('Original monthly keyframes and bridge animation are preserved. Review before saving.')
    except Exception:
        stage.RemovePrim(FOG);stage.RemovePrim(WALL+'/Display_Contrast')
        scale.Set(old_scale);color.Set(old_color);diffuse.Set(old_diffuse)
        for attr,points in saved: attr.Set(points)
        raise

if __name__=='__main__':
    import omni.usd
    run(omni.usd.get_context().get_stage())
