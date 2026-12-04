"""Add animated rock impacts and a richer, sunless sunrise to the open past scene.

The crest is an artistic animated mesh, not a fluid simulation. The scene is
left unsaved to preserve the user's existing live edits.
"""
from pathlib import Path
import math
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

PROJECT=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\SanFrancisco_Past')
ROOT='/Past_Rock_Wave_Impact_20261130'
WASH='/Past_Shore_Wash_20261130/AnimatedRockWash'
TEXTURE=PROJECT/'assets'/'past_shore_wash_soft.png'
SKY=PROJECT/'assets'/'past_sunrise_richer_sunless.hdr'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    if stage.GetEditTarget().GetLayer()!=stage.GetRootLayer():
        raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):
        raise RuntimeError('The rock wave impact already exists; no duplicate was created.')
    wash=stage.GetPrimAtPath(WASH);sky=stage.GetPrimAtPath('/Environment/Sky')
    if not wash or not sky or not SKY.is_file() or not TEXTURE.is_file():
        raise RuntimeError('The previous shoreline wash, sky or required texture is missing.')
    sky_attr=sky.GetAttribute('inputs:texture:file')
    if not sky_attr or sky_attr.GetConnections() or sky_attr.GetTimeSamples():
        raise RuntimeError('The sky does not have a static texture; no changes made.')
    old_sky=sky_attr.Get()
    points=UsdGeom.Mesh(wash).GetPointsAttr().Get(Usd.TimeCode(0))
    if not points or len(points)%6 or len(points)<120:
        raise RuntimeError('The shoreline wash geometry is different than expected.')
    if stage.GetEndTimeCode()<800:raise RuntimeError('The expected timeline is missing.')
    segments=[]
    for i in range(0,len(points),6):
        a,b,outer=points[i],points[i+1],points[i+4]
        dx,dz=outer[0]-a[0],outer[2]-a[2]
        length=math.hypot(dx,dz)
        if length < 1:continue
        dx,dz=dx/length,dz/length
        # A slow spatial phase makes neighbouring pieces rise together rather
        # than flashing or splashing uniformly along the entire shoreline.
        phase=a[0]*.00065+a[2]*.00052
        strength=.70+.30*(.5+.5*math.sin(a[0]*.0019+a[2]*.0014))
        segments.append((a,b,dx,dz,phase,strength))
    if len(segments)<20:raise RuntimeError('Not enough shoreline segments to animate.')
    counts=Vt.IntArray([4]*(len(segments)*2));indices=[];uv=[]
    for j,(a,b,dx,dz,phase,strength) in enumerate(segments):
        i=j*6;indices.extend((i,i+1,i+3,i+2,i+2,i+3,i+5,i+4))
        u0=a[0]*.0037+a[2]*.0021;u1=b[0]*.0037+b[2]*.0021
        for v in (0.,.46,1.):uv.extend((Gf.Vec2f(u0,v),Gf.Vec2f(u1,v)))
    def at(frame):
        values=[]
        for a,b,dx,dz,phase,strength in segments:
            # Rise quickly, then fall back and spread; crests repeat over the
            # 800-frame shot without altering the original water animation.
            cycle=2*math.pi*(frame/240.0)+phase
            pulse=max(0.,math.sin(cycle))**2
            height=(5.+70.*pulse)*strength
            reach=(42.+34.*pulse)*strength
            for distance,rise in ((0.,2.),(14.+8.*pulse,height),(reach,1.5)):
                for p in (a,b):values.append(Gf.Vec3f(p[0]+dx*distance,p[1]+rise,p[2]+dz*distance))
        return Vt.Vec3fArray(values)
    try:
        UsdGeom.Xform.Define(stage,ROOT);UsdGeom.Scope.Define(stage,ROOT+'/Looks')
        mat=UsdShade.Material.Define(stage,ROOT+'/Looks/BreakingWater')
        surface=UsdShade.Shader.Define(stage,ROOT+'/Looks/BreakingWater/Surface');surface.CreateIdAttr('UsdPreviewSurface')
        surface.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.82,.88,.86))
        surface.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.025,.025,.022))
        surface.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.4)
        reader=UsdShade.Shader.Define(stage,ROOT+'/Looks/BreakingWater/UV');reader.CreateIdAttr('UsdPrimvarReader_float2')
        reader.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st');reader.CreateOutput('result',Sdf.ValueTypeNames.Float2)
        tex=UsdShade.Shader.Define(stage,ROOT+'/Looks/BreakingWater/Texture');tex.CreateIdAttr('UsdUVTexture')
        tex.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(str(TEXTURE).replace('\\','/')))
        tex.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(),'result')
        tex.CreateInput('wrapS',Sdf.ValueTypeNames.Token).Set('repeat');tex.CreateInput('wrapT',Sdf.ValueTypeNames.Token).Set('clamp')
        tex.CreateInput('scale',Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(1,1,1,1.8))
        tex.CreateOutput('a',Sdf.ValueTypeNames.Float)
        surface.CreateInput('opacity',Sdf.ValueTypeNames.Float).ConnectToSource(tex.ConnectableAPI(),'a')
        mat.CreateSurfaceOutput().ConnectToSource(surface.ConnectableAPI(),'surface')
        mesh=UsdGeom.Mesh.Define(stage,ROOT+'/AnimatedCrests')
        mesh.CreateSubdivisionSchemeAttr().Set(UsdGeom.Tokens.none);mesh.CreateDoubleSidedAttr().Set(True)
        mesh.CreateFaceVertexCountsAttr().Set(counts);mesh.CreateFaceVertexIndicesAttr().Set(Vt.IntArray(indices))
        UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex).Set(Vt.Vec2fArray(uv))
        pts=mesh.GetPointsAttr();pts.Set(at(0))
        for frame in range(0,801,20):pts.Set(at(frame),Usd.TimeCode(frame))
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
        sky_attr.Set(Sdf.AssetPath(str(SKY).replace('\\','/')))
        print('Added animated rock-wave crests:',len(segments),'segments, 41 samples; applied richer sunless sunrise. Scene not saved.')
    except Exception:
        # Leave any partial artifact hidden, preserving other scene content.
        prim=stage.GetPrimAtPath(ROOT)
        if prim:UsdGeom.Imageable(prim).MakeInvisible()
        sky_attr.Set(old_sky)
        raise

if __name__=='__main__':
    import omni.timeline, omni.usd
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
