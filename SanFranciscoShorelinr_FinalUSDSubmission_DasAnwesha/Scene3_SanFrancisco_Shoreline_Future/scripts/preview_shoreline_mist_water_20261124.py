"""Add flowing, localized distant mist and gently soften ocean reflections.

The fog is several animated translucent textured cards, not a physical
volumetric simulation. Cards are kept behind the bridge and foreground.
The original wave shader inputs and scene animation are preserved. Preview
only: the open stage is changed but never saved by this module.
"""
import importlib.util, math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

FOLDER=Path(__file__).resolve().parent
TEXTURE=FOLDER/'shoreline_fog_20261124.png'
OCEAN=FOLDER/'Water_Gentle_Reflection_20261124.mdl'
WATER=Sdf.Path('/World/Water')
SHADER=Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
MATERIAL=Sdf.Path('/World/Looks/Water_Blue_Ocean_Perlinwaves')
CITY=Sdf.Path('/SanFrancisco_City_Backdrop')
HILL=Sdf.Path('/World/FREE_Sandy_Rock_Hill')
BRIDGE=Sdf.Path('/World/Golden_Gate_Bridge_Connected')
MIST=Sdf.Path('/Distant_Shore_Mist_20261124')
MARK='userProperties:gentleWaterMist20261124'

def _helper():
    path=FOLDER/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('mist_water_guard',str(path))
    if not spec or not spec.loader:raise RuntimeError('Missing scene safety helper: '+str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def validate_in_composer():
    """Ask Kit to compile the modified material before scene edits."""
    try:
        import omni.mdl.neuraylib
        loader=omni.mdl.neuraylib.get_neuraylib()
        if not loader:raise RuntimeError('The material compiler is unavailable.')
        module=loader.createMdlModule(OCEAN.resolve().as_uri())
        try:
            if not module or not module.valid():raise RuntimeError('The gentle water material could not compile.')
        finally:
            if module:loader.destroyMdlModule(module)
    except ImportError as e:raise RuntimeError('The Composer material compiler is unavailable.') from e

def _bound(stage,path,t=0):
    p=stage.GetPrimAtPath(path)
    if not p or not p.IsLoaded():raise RuntimeError('Load the scene object: '+str(path))
    b=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty():raise RuntimeError('Cannot measure '+str(path))
    return b

def _shader_inputs(stage):
    p=stage.GetPrimAtPath(SHADER)
    result=[]
    for a in p.GetAttributes():
        if not a.GetName().startswith('inputs:'):continue
        t=tuple(a.GetTimeSamples())
        result.append((str(a.GetPath()),a.Get(),t,tuple(a.Get(Usd.TimeCode(v)) for v in t),tuple(a.GetConnections())))
    return tuple(result)

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:
        raise RuntimeError('Expected the Y-up centimeter waterfront timeline from 0 to 1240.')
    if stage.GetPrimAtPath(MIST):raise RuntimeError('The distant mist preview is already present.')
    if not TEXTURE.is_file() or TEXTURE.read_bytes()[:8]!=b'\x89PNG\r\n\x1a\n':raise RuntimeError('The mist texture is missing or invalid.')
    if not OCEAN.is_file():raise RuntimeError('The gentle ocean material is missing.')
    text=OCEAN.read_text(encoding='utf8')
    expected='::df::microfacet_ggx_smith_bsdf(roughness_u: 0.06f, roughness_v: 0.06f, tint: color(1.f), mode: ::df::scatter_reflect_transmit)'
    if expected not in text or 'Copyright 2024 NVIDIA Corporation' not in text:raise RuntimeError('The gentle ocean material differs from the expected file.')
    shader=stage.GetPrimAtPath(SHADER);water=stage.GetPrimAtPath(WATER)
    if not shader or not shader.IsA(UsdShade.Shader) or not water:raise RuntimeError('The expected water material is missing.')
    bound=UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()[0]
    if not bound or bound.GetPath()!=MATERIAL:raise RuntimeError('The ocean uses a different material.')
    asset=shader.GetAttribute('info:mdl:sourceAsset');sub=shader.GetAttribute('info:mdl:sourceAsset:subIdentifier')
    old=asset.Get() if asset else None
    if not old or not old.path.lower().replace('\\','/').endswith('/water_ocean_material_reference.mdl') or not sub or sub.Get()!='Water_Blue_Ocean_Perlinwaves':
        raise RuntimeError('The current ocean shader differs from the expected original; no change made.')
    if asset.GetTimeSamples() or asset.GetConnections():raise RuntimeError('The ocean material source has unexpected animation.')
    if shader.GetAttribute(MARK):raise RuntimeError('This water preview is already applied.')
    if any(spec.layer==stage.GetSessionLayer() and spec.HasInfo('default') for spec in asset.GetPropertyStack()):raise RuntimeError('A session override controls the ocean material.')
    city=_bound(stage,CITY);hill=_bound(stage,HILL);bridges=[_bound(stage,BRIDGE,t) for t in (0,310,620,930,1120,1240)];wb=_bound(stage,WATER)
    bridge_minx=min(b.GetMin()[0] for b in bridges)
    # With this stage's -X facing composition the distant city/hill are far
    # behind the bridge. Place every mist layer between those two depths.
    if max(city.GetMax()[0],hill.GetMax()[0])>=bridge_minx-1000:
        raise RuntimeError('Background and bridge depths differ from expected; no mist placed.')
    far_front=max(city.GetMax()[0],hill.GetMax()[0]);xvals=(far_front+250.,far_front+700.,far_front+1200.)
    if any(x>=bridge_minx-1000 for x in xvals):raise RuntimeError('Mist would be too close to the bridge.')
    z0=min(city.GetMin()[2],hill.GetMin()[2])-700.;z1=max(city.GetMax()[2],hill.GetMax()[2])+700.
    if z1-z0<1000 or z1-z0>50000:raise RuntimeError('The distant shoreline width is unexpected.')
    y0=float(wb.GetMax()[1]+15.);y1=y0+700.
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'shader':shader,'asset':asset,'helper':helper,
            'snapshot':helper._snapshot(stage),'inputs':_shader_inputs(stage),'xvals':xvals,'z0':z0,'z1':z1,'y0':y0,'y1':y1,
            'bridge_minx':bridge_minx}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore the previous scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(MIST) or plan['shader'].GetAttribute(MARK):raise RuntimeError('The scene changed after the mist check.')
    try:
        if not plan['asset'].Set(Sdf.AssetPath(OCEAN.resolve().as_posix())) or not plan['asset'].Get().resolvedPath:raise RuntimeError('Cannot assign the gentle water material.')
        if not plan['shader'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Cannot mark water preview.')
        root=UsdGeom.Xform.Define(stage,MIST);root.GetPrim().SetCustomDataByKey('description','Flowing translucent textured mist layers behind the bridge. Illustrative, not volumetric physics.')
        looks=UsdGeom.Scope.Define(stage,MIST.AppendChild('Looks'))
        mat=UsdShade.Material.Define(stage,looks.GetPath().AppendChild('Mist'))
        shader=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('Surface'));shader.CreateIdAttr('UsdPreviewSurface')
        shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.70,.75,.78))
        shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.04,.045,.05))
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(1.)
        reader=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('UV'));reader.CreateIdAttr('UsdPrimvarReader_float2')
        reader.CreateInput('varname',Sdf.ValueTypeNames.Token).Set('st');reader.CreateOutput('result',Sdf.ValueTypeNames.Float2)
        tex=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('FogTexture'));tex.CreateIdAttr('UsdUVTexture')
        tex.CreateInput('file',Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath(TEXTURE.resolve().as_posix()))
        tex.CreateInput('st',Sdf.ValueTypeNames.Float2).ConnectToSource(reader.ConnectableAPI(),'result')
        tex.CreateInput('sourceColorSpace',Sdf.ValueTypeNames.Token).Set('raw');tex.CreateOutput('a',Sdf.ValueTypeNames.Float)
        shader.CreateInput('opacity',Sdf.ValueTypeNames.Float).ConnectToSource(tex.ConnectableAPI(),'a')
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        for i,x in enumerate(plan['xvals']):
            layer=UsdGeom.Xform.Define(stage,MIST.AppendChild('Layer_%d'%i));move=layer.AddTranslateOp()
            for t in range(0,1241,62):
                # Matching 0/1240 values produce a seamless looping drift.
                displacement=150.*math.sin(2*math.pi*t/1240.+i*.8)-150.*math.sin(i*.8)
                if not move.Set(Gf.Vec3d(x,0,displacement),Usd.TimeCode(t)):raise RuntimeError('Cannot animate the mist.')
            mesh=UsdGeom.Mesh.Define(stage,layer.GetPath().AppendChild('Sheet'))
            y0,y1,z0,z1=plan['y0'],plan['y1'],plan['z0'],plan['z1']
            mesh.CreatePointsAttr(Vt.Vec3fArray([Gf.Vec3f(0,y0,z0),Gf.Vec3f(0,y0,z1),Gf.Vec3f(0,y1,z1),Gf.Vec3f(0,y1,z0)]))
            mesh.CreateFaceVertexCountsAttr([4]);mesh.CreateFaceVertexIndicesAttr([0,1,2,3]);mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
            uv=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
            uv.Set(Vt.Vec2fArray([Gf.Vec2f(0,0),Gf.Vec2f(1,0),Gf.Vec2f(1,1),Gf.Vec2f(0,1)]))
            if not UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat):raise RuntimeError('Cannot bind mist material.')
        if plan['helper']._snapshot(stage)!=plan['snapshot'] or _shader_inputs(stage)!=plan['inputs']:
            raise RuntimeError('The existing waterfront or wave animation changed unexpectedly.')
    except Exception:rollback(stage,plan);raise
    print('Added flowing background mist layers and gently softened ocean reflections. Wave inputs and animation unchanged; scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before previewing.')
    validate_in_composer()
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
