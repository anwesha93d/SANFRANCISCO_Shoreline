"""Add illustrative waves overtopping the existing floating barrier.

The barrier's existing PhysX-baked trajectory is preserved. A separate,
larger illustrative storm wave is animated from open water over the crest;
it is not a fluid solver, nor does it drive the floating barrier's motion.
The preview changes only the open USD stage and does not save it.
"""
import importlib.util
import math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt

ROOT=Sdf.Path('/Guided_Floating_Flood_Barrier_20261123')
PANEL=ROOT.AppendChild('FloatingPanel')
FX=PANEL.AppendChild('IllustrativeOvertopping_20261123')
WATER=Sdf.Path('/World/Water')
FRAMES=tuple(range(0,1241,10))
EVENTS=(180,500,820,1100)

def _helper():
    path=Path(__file__).resolve().parent/'move_background_for_depth.py'
    spec=importlib.util.spec_from_file_location('overtopping_motion_guard',str(path))
    if not spec or not spec.loader: raise RuntimeError('Missing waterfront safety helper: '+str(path))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def _pulse(t):
    return max((math.sin(math.pi*(t-c+100.)/200.)**2 if abs(t-c)<100 else 0.) for c in EVENTS)

def _clip(x):return max(0.,min(1.,x))

def _forms(t,surface):
    pulse=_pulse(t)
    amp=76.*pulse
    # Open-water wave approaches from +X, climbs the ocean-facing face at
    # x=+30, then crosses the 60 cm hull toward the waterfront at -X.
    wave=[]
    xs=(30.8,38.,52.,75.,110.,155.,210.,260.)
    nz=41
    for j in range(nz):
        z=-245.+490.*j/(nz-1)
        edge=_clip((245.-abs(z))/40.)
        for x in xs:
            profile=math.exp(-((x-30.8)/66.)**2)
            ripple=1.2*math.sin(z/39.+t/30.)*pulse*edge
            wave.append(Gf.Vec3f(x,surface+amp*profile*edge+ripple,z))
    crest=surface+amp
    flow=_clip((crest-45.)/18.)*pulse
    # Foamy white lip is supported at the panel top and runs across it.
    lip=[]
    for j in range(nz):
        z=-245.+490.*j/(nz-1)
        edge=_clip((245.-abs(z))/40.)
        incoming=surface+amp*edge+1.2*math.sin(z/39.+t/30.)*pulse*edge
        crest_y=max(46.2,incoming)
        for x in (-31.,0.,30.8):
            across=(x+31.)/61.8
            lip.append(Gf.Vec3f(x,46.2+across*(crest_y-46.2),z))
    # Discrete tapered ribbons fall on the deck-facing (-X) side of the wall.
    ribbons=[]
    for j in range(15):
        z=(-260. if j==0 else 260. if j==14 else -210.+30.*j+4.*math.sin(j*4.7))
        length=(24.+24.*(.5+.5*math.sin(j*5.3)))*flow
        width=(17. if j in (0,14) else 5.+5.*(.5+.5*math.sin(j*3.2)))
        for k in range(7):
            u=k/6.; half=width*(1.-.8*u)
            xx=-31.3-4.*math.sin(math.pi*u)*flow
            yy=46.-length*u
            ribbons.extend((Gf.Vec3f(xx,yy,z-half),Gf.Vec3f(xx,yy,z+half)))
    spray=[]
    for j,z in enumerate((-217.,-157.,-75.,-13.,58.,132.,218.)):
        for k in range(9):
            u=k/8.;x=31.-65.*u
            y=46.5+flow*(20.+13.*(.5+.5*math.sin(j*3.1)))*math.sin(math.pi*u)
            half=(2.0+1.8*(1-u))*(.6+.4*(.5+.5*math.sin(j*6.3)))*flow
            spray.extend((Gf.Vec3f(x,y,z-half),Gf.Vec3f(x,y,z+half)))
    frontfoam=[]
    # Broken bright patches rest on the front slope of the incoming wave;
    # these remain readable from the camera-facing (+X) side.
    for j in range(17):
        z0=-215.+27.*j+10.*math.sin(j*3.7)
        dz=4.+10.*(.5+.5*math.sin(j*7.1))
        xc=60.+10.*math.sin(j*5.7);dx=8.+13.*(.5+.5*math.sin(j*3.1))
        for k in range(8):
            angle=math.pi*2*k/8.
            irregular=.72+.28*(.5+.5*math.sin(j*4.7+k*2.8))
            x=xc+dx*math.cos(angle)*irregular
            z=z0+dz*math.sin(angle)*irregular
            edge=_clip((245.-abs(z))/40.)
            yy=surface+amp*math.exp(-((x-30.8)/66.)**2)*edge+1.2*math.sin(z/39.+t/30.)*pulse*edge+1.5
            frontfoam.append(Gf.Vec3f(x,yy,z))
    return wave,lip,ribbons,spray,frontfoam,pulse,flow,crest

def _grid_faces(rows,cols):
    faces=[]
    for j in range(rows-1):
        for i in range(cols-1):
            a=j*cols+i;faces.append((a,a+1,a+cols+1,a+cols))
    return faces

def _ribbon_faces():
    faces=[]
    for j in range(15):
        start=j*14
        for k in range(6):
            a=start+2*k;faces.append((a,a+1,a+3,a+2))
    return faces

def _spray_faces():
    faces=[]
    for j in range(7):
        for k in range(8):
            a=j*18+2*k;faces.append((a,a+1,a+3,a+2))
    return faces

def _frontfoam_faces():return [tuple(8*i+j for j in range(8)) for i in range(17)]

def preflight(stage,viewport=None):
    if not stage:raise RuntimeError('Open the waterfront scene first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit:raise RuntimeError('Select the editable scene layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60) or UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y:
        raise RuntimeError('The waterfront timeline or up axis differs from expected.')
    if stage.GetPrimAtPath(FX):raise RuntimeError('The overtopping preview is already present.')
    panel=stage.GetPrimAtPath(PANEL);water=stage.GetPrimAtPath(WATER)
    if not panel or not water:raise RuntimeError('The guided flood barrier or water is missing.')
    barrier=stage.GetPrimAtPath(ROOT)
    if 'PhysX' not in str(barrier.GetCustomDataByKey('simulation') or ''):raise RuntimeError('The floating barrier differs from the verified installation.')
    ops=UsdGeom.Xformable(panel).GetOrderedXformOps()
    if len(ops)!=1 or ops[0].GetOpType()!=UsdGeom.XformOp.TypeTranslate:raise RuntimeError('The floating panel transform differs from expected.')
    a=ops[0].GetAttr();times=a.GetTimeSamples()
    if times!=list(map(float,range(1241))):raise RuntimeError('The barrier does not have the expected physics trajectory.')
    rootworld=UsdGeom.XformCache(0).GetLocalToWorldTransform(barrier)
    if any(abs(rootworld[i][j]-(1. if i==j else 0.))>1e-8 for i in range(4) for j in range(4)):
        raise RuntimeError('The barrier has an unexpected parent transform.')
    box=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy']).ComputeWorldBound(water).ComputeAlignedRange()
    wat=water.GetAttribute('xformOp:translate')
    if box.IsEmpty() or not wat or not wat.Get(0):raise RuntimeError('Cannot measure the animated water level.')
    y0=box.GetMax()[1];w0=wat.Get(0)[1]
    forms=[]
    for t in FRAMES:
        p=a.Get(Usd.TimeCode(t));w=wat.Get(Usd.TimeCode(t))
        if p is None or w is None:raise RuntimeError('Water or barrier animation is missing at frame '+str(t))
        relative=y0+(w[1]-w0)-p[1]
        if not -8.<relative<8.:raise RuntimeError('The panel no longer tracks the mean water level as expected.')
        forms.append(_forms(t,relative))
    if any(forms[i][5]>.0001 or forms[i][6]>.0001 for i in (0,-1)):raise RuntimeError('The visual wave does not reset cleanly.')
    if not all(max(forms[int(t/10)][7] for t in range(c-50,c+51,10))>45 for c in EVENTS):raise RuntimeError('A wave does not reach the barrier crest.')
    helper=_helper()
    return {'stage':stage,'root':root,'before':root.ExportToString(),'forms':forms,'panel':a,'panel_samples':tuple(a.Get(Usd.TimeCode(t)) for t in times),'helper':helper,'snapshot':helper._snapshot(stage)}

def rollback(stage,plan):
    if stage!=plan['stage'] or not plan['root'].ImportFromString(plan['before']) or plan['root'].ExportToString()!=plan['before']:
        raise RuntimeError('Could not restore previous scene; do not save.')

def _material(stage,name,color,emission,roughness):
    path=FX.AppendPath('Looks/'+name)
    material=UsdShade.Material.Define(stage,path);shader=UsdShade.Shader.Define(stage,path.AppendChild('Surface'))
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color))
    shader.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*emission))
    shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(roughness)
    shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(0.)
    opacity=shader.CreateInput('opacity',Sdf.ValueTypeNames.Float);opacity.Set(0.)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return material,opacity

def _mesh(stage,name,faces,material):
    mesh=UsdGeom.Mesh.Define(stage,FX.AppendChild(name))
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray([len(f) for f in faces]))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray([i for f in faces for i in f]))
    mesh.CreateSubdivisionSchemeAttr('none');mesh.CreateDoubleSidedAttr(True)
    if not UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material):raise RuntimeError('Could not bind wave material.')
    return mesh

def apply(stage,plan):
    if stage!=plan['stage'] or stage.GetPrimAtPath(FX):raise RuntimeError('The barrier changed since the overtopping check.')
    try:
        root=UsdGeom.Xform.Define(stage,FX);root.GetPrim().SetCustomDataByKey('description','Illustrative storm wave and overtopping effect. Not a fluid simulation; this wave does not drive the baked floating-panel physics.')
        UsdGeom.Scope.Define(stage,FX.AppendChild('Looks'))
        water,wateralpha=_material(stage,'SurgeWater',(.12,.43,.55),(.015,.04,.045),.23)
        foam,foamalpha=_material(stage,'Foam',(.7,.87,.88),(.06,.09,.09),.5)
        wave=_mesh(stage,'ApproachingWave',_grid_faces(41,8),water)
        lip=_mesh(stage,'FoamCrest',_grid_faces(41,3),foam)
        falling=_mesh(stage,'OverflowRivulets',_ribbon_faces(),foam)
        spray=_mesh(stage,'OverCrestSpray',_spray_faces(),foam)
        frontfoam=_mesh(stage,'WaveFrontFoam',_frontfoam_faces(),foam)
        for t,(a,b,c,d,e,pulse,flow,crest) in zip(FRAMES,plan['forms']):
            for m,pts in ((wave,a),(lip,b),(falling,c),(spray,d),(frontfoam,e)):
                if not m.GetPointsAttr().Set(Vt.Vec3fArray(pts),Usd.TimeCode(t)):raise RuntimeError('Could not animate the overtopping water.')
            if not wateralpha.Set(.62*pulse,Usd.TimeCode(t)) or not foamalpha.Set(.86*flow,Usd.TimeCode(t)):raise RuntimeError('Could not animate wave transparency.')
        if plan['helper']._snapshot(stage)!=plan['snapshot'] or tuple(plan['panel'].Get(Usd.TimeCode(t)) for t in range(1241))!=plan['panel_samples']:
            raise RuntimeError('Existing waterfront or barrier animation changed unexpectedly.')
    except Exception:rollback(stage,plan);raise
    print('Added illustrative intermittent storm waves and visible overtopping. Baked barrier motion and the existing waterfront remain unchanged; scene not saved.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before previewing.')
    s=omni.usd.get_context().get_stage();apply(s,preflight(s))
