"""Add a restrained water-line overflow cue to the upright barrier.

The original ocean is a single plane on both sides of the wall. Consequently
this is an illustrative surface and trailing sheet, not a fluid simulation or
a prediction of hydraulic flow. Its intensity is tied to mean water exceeding
the actual animated barrier crest. It does not change the ocean or the panel.
"""
import importlib.util, math
from pathlib import Path
from pxr import Gf,Sdf,Usd,UsdGeom,UsdShade,Vt

ROOT=Sdf.Path('/Guided_Floating_Flood_Barrier_20261123')
PANEL=ROOT.AppendChild('FloatingPanel')
HULL=PANEL.AppendChild('Hull')
FX=PANEL.AppendChild('WaterlineOverflow_20261123')
WATER=Sdf.Path('/World/Water')
MARK='userProperties:uprightGuideStop20261123'
SAMPLES=tuple(range(0,1241,10))

def _helper():
    p=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('waterline_guard',str(p))
    if not spec or not spec.loader:raise RuntimeError('Missing waterfront safety helper: '+str(p))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _smooth(x):
    x=max(0.,min(1.,x));return x*x*(3.-2.*x)

def _grid(rows,cols):
    faces=[]
    for j in range(rows-1):
        for i in range(cols-1):
            a=j*cols+i;faces.append((a,a+1,a+cols+1,a+cols))
    return faces

def _mesh(stage,name,faces,material):
    m=UsdGeom.Mesh.Define(stage,FX.AppendChild(name));m.CreateFaceVertexCountsAttr(Vt.IntArray([4]*len(faces)))
    m.CreateFaceVertexIndicesAttr(Vt.IntArray([x for f in faces for x in f]));m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True)
    if not UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(material):raise RuntimeError('Cannot assign overflow material.')
    return m

def _geometry(frame,relative_surface,crest,halfwidth):
    excess=max(0.,relative_surface-crest); strength=_smooth(excess/20.)
    # A shallow, quiet sweep at the existing water surface, spanning the wall.
    # +X is the ocean, -X faces the waterfront. Only material and subtle
    # normals differ; there is no raised, bright cartoon wave.
    surface=[];ribbon=[];curtain=[];uv=[]
    rows=31; xs=(30.8,22.,10.,-4.,-18.,-30.8,-45.,-64.)
    for j in range(rows):
        z=-halfwidth+2.*halfwidth*j/(rows-1)
        taper=_smooth(min(z+halfwidth,halfwidth-z)/22.)
        phase=z/27.-frame/23.
        for x in xs:
            ripple=.48*math.sin(phase+x/25.)*strength*taper
            surface.append(Gf.Vec3f(x,relative_surface+1.1+ripple,z));uv.append(Gf.Vec2f((x+64)/130.,(z+halfwidth)/(2.*halfwidth)))
        # One thin irregular line, rather than spaced foam blocks or spray.
        middle=-30.8+2.2*math.sin(phase)
        width=(3.0+3.0*strength)*taper
        for x in (middle-width,middle+width):ribbon.append(Gf.Vec3f(x,relative_surface+1.8,z))
        # A subdued sheet behind the wall, extending beneath the ocean plane.
        # In the existing single-plane ocean much of this is necessarily hidden.
        for k in range(7):
            u=k/6.;x=-30.9-8.*u*strength
            y=relative_surface+1.-u*(max(0.,relative_surface-crest)+25.)
            curtain.append(Gf.Vec3f(x,y,z))
    return surface,ribbon,curtain,uv,strength,excess

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:raise RuntimeError('Unexpected waterfront timeline or axis.')
    barrier=stage.GetPrimAtPath(ROOT);panel=stage.GetPrimAtPath(PANEL);hull=stage.GetPrimAtPath(HULL);water=stage.GetPrimAtPath(WATER)
    if not barrier or not panel or not hull or not water or not barrier.GetAttribute(MARK) or not barrier.GetAttribute(MARK).Get():raise RuntimeError('The upright guided barrier must be installed first.')
    if stage.GetPrimAtPath(FX):raise RuntimeError('This waterline overflow is already present.')
    parent=UsdGeom.XformCache(0).GetLocalToWorldTransform(barrier)
    if any(abs(parent[i][j]-(1. if i==j else 0.))>1e-8 for i in range(4) for j in range(4)):raise RuntimeError('Unexpected barrier parent transform.')
    ops=UsdGeom.Xformable(panel).GetOrderedXformOps()
    if len(ops)!=1 or ops[0].GetOpType()!=UsdGeom.XformOp.TypeTranslate:raise RuntimeError('Unexpected barrier panel transform.')
    pa=ops[0].GetAttr()
    if pa.GetTimeSamples()!=list(map(float,range(1241))):raise RuntimeError('Expected the verified 1241-frame barrier simulation.')
    hullbox=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeRelativeBound(hull,panel).ComputeAlignedRange()
    if hullbox.IsEmpty():raise RuntimeError('Cannot measure the upright barrier.')
    hmin,hmax=hullbox.GetMin(),hullbox.GetMax();crest=float(hmax[1]);halfwidth=min(abs(hmin[2]),abs(hmax[2]))-2.
    if not (85.<crest<95. and 140.<halfwidth<155.):raise RuntimeError('The upright barrier dimensions differ from expected.')
    wb=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    wa=water.GetAttribute('xformOp:translate');w0=wa.Get(0) if wa else None
    if wb.IsEmpty() or w0 is None:raise RuntimeError('Cannot measure animated sea level.')
    material=UsdShade.MaterialBindingAPI(water).ComputeBoundMaterial()[0]
    if not material:raise RuntimeError('The existing ocean material is missing.')
    y0=wb.GetMax()[1]
    def level(t):
        w=wa.Get(Usd.TimeCode(t));p=pa.Get(Usd.TimeCode(t))
        if w is None or p is None:raise RuntimeError('Water or panel sample is missing.')
        return float(y0+w[1]-w0[1]-p[1])
    relative=[level(t) for t in range(1241)]
    crossings=[t for t,x in enumerate(relative) if x>crest+0.05]
    if not crossings or crossings[0]<500 or relative[0]>=crest or relative[-1]<=crest+5:raise RuntimeError('The actual sea and barrier heights do not support the expected late overtopping.')
    forms=[_geometry(t,relative[t],crest,halfwidth) for t in SAMPLES]
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'water_material':material,'panel':pa,'panel_samples':tuple(pa.Get(Usd.TimeCode(t)) for t in range(1241)),'relative':relative,'crossings':crossings,'crest':crest,'forms':forms,'snapshot':helper._snapshot(stage),'helper':helper}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:raise RuntimeError('Could not restore prior scene; do not save.')

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(FX):raise RuntimeError('Scene changed since waterline check.')
    try:
        p=UsdGeom.Xform.Define(stage,FX).GetPrim()
        p.SetCustomDataByKey('description','Illustrative overflow tied to mean sea level crossing the guided barrier crest. Existing water is a single plane; this is not a fluid simulation.')
        look=UsdShade.Material.Define(stage,FX.AppendPath('Looks/SubtleFoam'));shader=UsdShade.Shader.Define(stage,FX.AppendPath('Looks/SubtleFoam/Surface'))
        shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(.34,.43,.44));shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.5)
        opacity=shader.CreateInput('opacity',Sdf.ValueTypeNames.Float);opacity.Set(0.)
        look.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
        surface=_mesh(stage,'SurfaceFlow',_grid(31,8),plan['water_material'])
        line=_mesh(stage,'WaterlineFoam',_grid(31,2),look)
        curtain=_mesh(stage,'DownstreamSheet',_grid(31,7),plan['water_material'])
        uv=UsdGeom.PrimvarsAPI(surface).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
        uv.Set(Vt.Vec2fArray(plan['forms'][0][3]))
        curtain_uv=UsdGeom.PrimvarsAPI(curtain).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
        curtain_uv.Set(Vt.Vec2fArray([Gf.Vec2f(j/30.,k/6.) for j in range(31) for k in range(7)]))
        vis=UsdGeom.Imageable(p).CreateVisibilityAttr();vis.Set(UsdGeom.Tokens.invisible)
        active=False
        for t,relative in enumerate(plan['relative']):
            new=relative>plan['crest']+.05
            if t==0 or new!=active:
                if not vis.Set(UsdGeom.Tokens.inherited if new else UsdGeom.Tokens.invisible,Usd.TimeCode(t)):raise RuntimeError('Cannot animate overflow visibility.')
            active=new
        for frame,(a,b,c,_,strength,excess) in zip(SAMPLES,plan['forms']):
            for m,points in ((surface,a),(line,b),(curtain,c)):
                if not m.GetPointsAttr().Set(Vt.Vec3fArray(points),Usd.TimeCode(frame)):raise RuntimeError('Cannot animate overflow geometry.')
            if not opacity.Set(.45*strength,Usd.TimeCode(frame)):raise RuntimeError('Cannot animate foam opacity.')
        if plan['helper']._snapshot(stage)!=plan['snapshot'] or tuple(plan['panel'].Get(Usd.TimeCode(t)) for t in range(1241))!=plan['panel_samples']:raise RuntimeError('Existing waterfront or barrier animation changed unexpectedly.')
    except Exception:rollback(stage,plan);raise
    print('Created restrained waterline overflow starting at frame %d, driven by the sea crossing the barrier crest. Visual effect; no fluid simulation; scene not saved.'%plan['crossings'][0])

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage(),preflight(omni.usd.get_context().get_stage()))
