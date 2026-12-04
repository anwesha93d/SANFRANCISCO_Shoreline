"""Add a subtle animated wash that follows the past scene's rock waterlines.

Run paused in the open SanFrancisco_Past scene. The original rocks and ocean
are not edited. The independent wash follows existing ocean phase samples and
is grouped under /Past_Shore_Wash_20261130. The scene is not saved.
"""
from pathlib import Path
import math
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

ROOT='/Past_Shore_Wash_20261130'
TEXTURE=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past\assets\past_shore_wash_soft.png')
OCEAN='/Past_Realistic_Ocean_20261129'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):
        print('The shoreline wash is already present; no duplicate created.');return
    if not TEXTURE.is_file():raise RuntimeError('The soft wash texture is missing.')
    water=stage.GetPrimAtPath(OCEAN+'/Water')
    shader=stage.GetPrimAtPath(OCEAN+'/Looks/Ocean/Shader')
    world=stage.GetPrimAtPath('/World')
    if not water or not shader or not world:raise RuntimeError('The past water or landscape is missing.')
    motion=shader.GetAttribute('inputs:level_progressive_v_motion')
    if not motion or not motion.GetTimeSamples() or motion.GetConnections():
        raise RuntimeError('The expected ocean wave animation is unavailable.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'])
    wb=cache.ComputeWorldBound(water).ComputeAlignedRange()
    if wb.IsEmpty():raise RuntimeError('Cannot determine the waterline.')
    sea=float(wb.GetMax()[1]);cut=sea+.1;render_y=sea+1.5
    targets=[p for p in world.GetChildren() if p.GetName().startswith(('Moss_Rock_06_Free_Rock_Pack_Vol','Catalina_Island_California_Pacific_Ocean'))]
    if not targets:raise RuntimeError('The foreground rocks and island were not found.')
    segments=[]; counts_by_asset={}
    xf=UsdGeom.XformCache(Usd.TimeCode(0))
    for parent in targets:
        before=len(segments)
        for prim in Usd.PrimRange(parent):
            if not prim.IsA(UsdGeom.Mesh) or UsdGeom.Imageable(prim).ComputeVisibility(Usd.TimeCode(0))=='invisible':continue
            mesh=UsdGeom.Mesh(prim)
            points=mesh.GetPointsAttr().Get();counts=mesh.GetFaceVertexCountsAttr().Get();indices=mesh.GetFaceVertexIndicesAttr().Get()
            if not points or not counts or not indices:continue
            if mesh.GetPointsAttr().GetTimeSamples():raise RuntimeError('A target rock has animated geometry; no changes made.')
            matrix=xf.GetLocalToWorldTransform(prim);pts=[matrix.Transform(Gf.Vec3d(v)) for v in points]
            holes=set(mesh.GetHoleIndicesAttr().Get() or []);offset=0
            for face_index,n in enumerate(counts):
                face=indices[offset:offset+n];offset+=n
                if n!=3 or face_index in holes:continue
                a,b,c=(pts[i] for i in face)
                cross=[]
                for p,q in ((a,b),(b,c),(c,a)):
                    if (p[1]<cut<=q[1]) or (q[1]<cut<=p[1]):
                        cross.append(p+(q-p)*((cut-p[1])/(q[1]-p[1])))
                if len(cross)!=2 or (cross[1]-cross[0]).GetLength()<2.:continue
                low=[p for p in (a,b,c) if p[1]<cut];high=[p for p in (a,b,c) if p[1]>=cut]
                lo=sum(low,Gf.Vec3d(0))/len(low);hi=sum(high,Gf.Vec3d(0))/len(high)
                outward=Gf.Vec3d(lo[0]-hi[0],0,lo[2]-hi[2])
                if outward.GetLength()<1e-5:continue
                outward.Normalize()
                # Slight variation avoids a mechanically even white outline.
                variation=.8+.2*math.sin(cross[0][0]*.0031+cross[0][2]*.0023)**2
                segments.append((cross[0],cross[1],outward,variation))
        counts_by_asset[parent.GetName()]=len(segments)-before
    if len(segments)<20 or len(segments)>10000:
        raise RuntimeError('Cannot safely trace enough rock shoreline; no changes made.')
    start,end=stage.GetStartTimeCode(),stage.GetEndTimeCode()
    if start!=0 or end<800:raise RuntimeError('Expected the 0–800 past-scene timeline.')
    samples=[(float(t),float(motion.Get(Usd.TimeCode(t)))) for t in range(0,801,40)]
    lo=min(v for t,v in samples);hi=max(v for t,v in samples)
    if hi-lo<1e-5:raise RuntimeError('The ocean wave motion is too small to synchronize the wash.')
    uv=[];indices=[];nverts=len(segments)*6
    for j,(a,b,d,var) in enumerate(segments):
        u0=(a[0]*.0037+a[2]*.0021);u1=(b[0]*.0037+b[2]*.0021)
        for v in (0.,.46,1.):uv.extend((Gf.Vec2f(u0,v),Gf.Vec2f(u1,v)))
        k=j*6;indices.extend((k,k+1,k+3,k+2,k+2,k+3,k+5,k+4))
    def frame_points(value):
        pulse=(value-lo)/(hi-lo);out=[]
        for a,b,d,var in segments:
            for distance in (-3.,(8.+7.*pulse)*var,(22.+24.*pulse)*var):
                for p in (a,b):out.append(Gf.Vec3f(p[0]+d[0]*distance,render_y,p[2]+d[2]*distance))
        return Vt.Vec3fArray(out)
    try:
        UsdGeom.Xform.Define(stage,ROOT);UsdGeom.Scope.Define(stage,ROOT+'/Looks')
        material=UsdShade.Material.Define(stage,ROOT+'/Looks/SoftWash')
        surface=UsdShade.Shader.Define(stage,ROOT+'/Looks/SoftWash/Surface');surface.CreateIdAttr('UsdPreviewSurface')
        surface.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.73,.82,.80))
        surface.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.025,.03,.028))
        surface.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.42)
        surface.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(0.)
        reader=UsdShade.Shader.Define(stage,ROOT+'/Looks/SoftWash/UV');reader.CreateIdAttr('UsdPrimvarReader_float2')
        reader.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st');reader.CreateOutput('result',Sdf.ValueTypeNames.Float2)
        tex=UsdShade.Shader.Define(stage,ROOT+'/Looks/SoftWash/Texture');tex.CreateIdAttr('UsdUVTexture')
        tex.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(str(TEXTURE).replace('\\','/')))
        tex.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(),'result')
        tex.CreateInput('wrapS',Sdf.ValueTypeNames.Token).Set('repeat');tex.CreateInput('wrapT',Sdf.ValueTypeNames.Token).Set('clamp')
        tex.CreateOutput('a',Sdf.ValueTypeNames.Float)
        surface.CreateInput('opacity',Sdf.ValueTypeNames.Float).ConnectToSource(tex.ConnectableAPI(),'a')
        material.CreateSurfaceOutput().ConnectToSource(surface.ConnectableAPI(),'surface')
        mesh=UsdGeom.Mesh.Define(stage,ROOT+'/AnimatedRockWash')
        mesh.CreateSubdivisionSchemeAttr().Set(UsdGeom.Tokens.none);mesh.CreateDoubleSidedAttr().Set(True)
        mesh.CreateFaceVertexCountsAttr().Set(Vt.IntArray([4]*(len(indices)//4)))
        mesh.CreateFaceVertexIndicesAttr().Set(Vt.IntArray(indices))
        UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex).Set(Vt.Vec2fArray(uv))
        pts=mesh.GetPointsAttr();pts.Set(frame_points(samples[0][1]))
        for t,value in samples:pts.Set(frame_points(value),Usd.TimeCode(t))
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
        print('Animated soft rock-edge wash created:',len(segments),'shoreline segments;',counts_by_asset)
        print('Wave animation follows the existing ocean; scene not saved.')
    except Exception:
        stage.RemovePrim(ROOT)
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before adding the shoreline wash.')
    apply(omni.usd.get_context().get_stage())
