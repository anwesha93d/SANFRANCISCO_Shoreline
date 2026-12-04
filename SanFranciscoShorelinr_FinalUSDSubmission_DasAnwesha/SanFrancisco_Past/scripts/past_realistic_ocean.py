"""Add subtle future-scene ocean water around the open past landscape.

Run with SanFrancisco_Past.usd open and playback paused. The material is copied
from the future scene and keeps its existing local MDL file as a dependency.
Landscape objects, the timeline range and historical data are not modified.
"""
import math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade

ROOT='/Past_Realistic_Ocean_20261129'
FUTURE=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd')
MATERIAL='/World/Looks/Water_Blue_Ocean_Perlinwaves'

def apply(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open the separate SanFrancisco_Past.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(ROOT):print('The realistic past ocean already exists. No duplicate was made.');return
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected the Y-up centimeter past stage.')
    if not FUTURE.is_file():raise RuntimeError('The future scene used for the ocean material is missing.')
    source=Usd.Stage.Open(str(FUTURE),Usd.Stage.LoadNone)
    if not source or not source.GetPrimAtPath('/World/Water') or not source.GetPrimAtPath(MATERIAL):raise RuntimeError('The future ocean or material is missing.')
    source_layer=source.GetRootLayer();shader=source.GetPrimAtPath(MATERIAL+'/Shader');asset=shader.GetAttribute('info:mdl:sourceAsset').Get() if shader else None
    if not asset or not Path(asset.resolvedPath or asset.path).is_file():raise RuntimeError('The future ocean material file cannot be resolved.')
    world=stage.GetPrimAtPath('/World')
    if not world:raise RuntimeError('The past stage has no /World landscape.')
    start,end=float(stage.GetStartTimeCode()),float(stage.GetEndTimeCode())
    if end<=start:raise RuntimeError('The timeline needs a valid start and end.')
    cache=UsdGeom.BBoxCache(Usd.TimeCode(start),['default','render','proxy']);boxes=[]
    for p in world.GetChildren():
        if not p.IsA(UsdGeom.Imageable) or UsdGeom.Imageable(p).ComputeVisibility()=='invisible':continue
        if any(w in p.GetName().lower() for w in ('water','ocean','camera','light')):continue
        box=cache.ComputeWorldBound(p).ComputeAlignedRange()
        if box.IsEmpty():continue
        lo,hi=box.GetMin(),box.GetMax()
        if all(math.isfinite(v) for v in (*lo,*hi)) and hi[0]>lo[0] and hi[2]>lo[2] and hi[1]>lo[1]:boxes.append(box)
    if not boxes:raise RuntimeError('No loaded landscape geometry was found under /World; load the landscape before running.')
    xmin=min(b.GetMin()[0] for b in boxes);xmax=max(b.GetMax()[0] for b in boxes);zmin=min(b.GetMin()[2] for b in boxes);zmax=max(b.GetMax()[2] for b in boxes)
    cx=(xmin+xmax)*.5;cz=(zmin+zmax)*.5;width=max(30000.,(xmax-xmin)*3.);depth=max(30000.,(zmax-zmin)*3.)
    # Preserve at least the upper half of every landscape piece. This is a
    # visual starting level, rather than a surveyed historical water level.
    level=min(0.,min((float(b.GetMin()[1])+float(b.GetMax()[1]))*.5 for b in boxes))
    if width>2e7 or depth>2e7 or not all(math.isfinite(v) for v in (cx,cz,width,depth,level)):raise RuntimeError('Landscape bounds are unexpectedly large.')
    before=layer.ExportToString()
    try:
        UsdGeom.Xform.Define(stage,ROOT);UsdGeom.Scope.Define(stage,ROOT+'/Looks')
        dst_mat=Sdf.Path(ROOT+'/Looks/Ocean');dst_water=Sdf.Path(ROOT+'/Water')
        if not Sdf.CopySpec(source_layer,Sdf.Path(MATERIAL),layer,dst_mat):raise RuntimeError('Could not copy the ocean material.')
        if not Sdf.CopySpec(source_layer,Sdf.Path('/World/Water'),layer,dst_water):raise RuntimeError('Could not copy the ocean geometry.')
        prim=stage.GetPrimAtPath(dst_water);geom=UsdGeom.Mesh(prim);pts=geom.GetPointsAttr().Get()
        if not pts:raise RuntimeError('Copied ocean geometry is empty.')
        x0=min(p[0] for p in pts);x1=max(p[0] for p in pts);z0=min(p[2] for p in pts);z1=max(p[2] for p in pts);ymax=max(p[1] for p in pts)
        if x1<=x0 or z1<=z0:raise RuntimeError('Copied ocean dimensions are invalid.')
        xf=UsdGeom.Xformable(prim);xf.ClearXformOpOrder()
        # Clear inherited animation opinions from the future water before
        # placing this independent, fixed-height past ocean.
        for name in ('xformOp:translate','xformOp:rotateXYZ','xformOp:scale'):
            a=prim.GetAttribute(name)
            if a:a.Clear()
        sx=width/(x1-x0);sz=depth/(z1-z0);sy=.02
        xf.AddTranslateOp(opSuffix='pastOcean').Set(Gf.Vec3d(cx-(x0+x1)*.5*sx,level-ymax*sy,cz-(z0+z1)*.5*sz))
        xf.AddScaleOp(opSuffix='pastOcean').Set(Gf.Vec3f(sx,sy,sz))
        UsdShade.MaterialBindingAPI.Apply(prim).Bind(UsdShade.Material(stage.GetPrimAtPath(dst_mat)))
        copied=UsdShade.Shader(stage.GetPrimAtPath(str(dst_mat)+'/Shader'))
        if not copied:raise RuntimeError('Copied ocean shader is missing.')
        copied.GetPrim().GetAttribute('info:mdl:sourceAsset').Set(Sdf.AssetPath(asset.resolvedPath or asset.path))
        strength=copied.CreateInput('waves_strength',Sdf.ValueTypeNames.Float);strength.Set(.35)
        motion=copied.GetInput('level_progressive_v_motion');motion.GetAttr().Clear()
        phase=copied.CreateInput('waves_phase',Sdf.ValueTypeNames.Float)
        for i in range(17):
            t=start+(end-start)*i/16.;a=2*math.pi*i/16.
            motion.Set(.35*math.sin(a),Usd.TimeCode(t));phase.Set(.20*math.sin(a),Usd.TimeCode(t))
        ground=stage.GetPrimAtPath('/Environment/ground')
        if ground and ground.IsA(UsdGeom.Imageable):UsdGeom.Imageable(ground).MakeInvisible()
        stage.GetPrimAtPath(ROOT).SetCustomDataByKey('description','Past ocean uses the future-scene water material. Water height is a visual placement, not measured historical sea-level data.')
        print('Past ocean added around %d landscape objects; surface height %.1f cm, size %.0f x %.0f cm.'%(len(boxes),level,width,depth))
        print('Wave motion follows the existing timeline. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save the scene.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running this script.')
    apply(omni.usd.get_context().get_stage())
