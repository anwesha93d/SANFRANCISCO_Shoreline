"""Reduce/recede grounded skyline and restore the gloved walker's casual rig.

Prepared for an orchestrator; does not save the stage. The restored casual
walker shares a model with another man in the scene.
"""
import json, math, importlib.util
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdSkel

FOLDER=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse')
COAST=Sdf.Path('/SanFrancisco_City_Backdrop/ColoredWaterfront')
CITYROOT=Sdf.Path('/SanFrancisco_City_Backdrop')
CITY=COAST.AppendChild('CityPlacement'); LAND=COAST.AppendChild('CoastalLand'); GROUND=COAST.AppendChild('CityGrounding')
PERSON=Sdf.Path('/Waterfront_Pedestrian_Preview/Person_03_male')
MARK='userProperties:subtleSkylineAndCasualMan20261123'
FACTOR=.90

def _load(name,path):
    s=importlib.util.spec_from_file_location(name,str(path)); m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m

def _bbox(p):
    b=UsdGeom.BBoxCache(Usd.TimeCode(0),['default','render','proxy'],useExtentsHint=False).ComputeWorldBound(p).ComputeAlignedRange()
    if b.IsEmpty(): raise RuntimeError('Cannot measure '+str(p.GetPath()))
    return b

def _interp(values,phase):
    i=int(phase);u=phase-i;return values[i]*(1-u)+values[i+1]*u

def _phases(positions):
    dist=[0.]
    for a,b in zip(positions,positions[1:]): dist.append(dist[-1]+math.hypot(a[0]-b[0],a[2]-b[2]))
    if dist[-1]<200: raise RuntimeError('Unexpected walking route.')
    cycles=max(1,round(dist[-1]/155.));return [(d/dist[-1]*31.*cycles)%31. for d in dist]

def preflight(stage,viewport):
    if not stage or not viewport: raise RuntimeError('Open the waterfront scene and viewport first.')
    root=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=root or not root.permissionToEdit: raise RuntimeError('Select the editable root layer.')
    if (stage.GetStartTimeCode(),stage.GetEndTimeCode(),stage.GetTimeCodesPerSecond())!=(0,1240,60): raise RuntimeError('Expected the 0–1240 waterfront animation.')
    coast=stage.GetPrimAtPath(COAST);cityroot=stage.GetPrimAtPath(CITYROOT);land=stage.GetPrimAtPath(LAND)
    if not all((coast,cityroot,land)) or coast.GetAttribute(MARK): raise RuntimeError('Skyline missing or already adjusted.')
    members=[CITY,GROUND.AppendChild('CityTerrain')]+[GROUND.AppendChild('Foundation_%02d'%i) for i in range(5)]
    cache=UsdGeom.XformCache(0);base=float(_bbox(land).GetMax()[1]);members_plan=[]
    for path in members:
        p=stage.GetPrimAtPath(path);xf=UsdGeom.Xformable(p) if p else None
        if not xf or xf.GetResetXformStack() or p.GetAttribute('xformOp:transform:smallerSkyline20261123'): raise RuntimeError('Unexpected skyline transform: '+str(path))
        ops=xf.GetOrderedXformOps()
        if any(o.GetAttr().GetTimeSamples() for o in ops): raise RuntimeError('Animated skyline: '+str(path))
        parent=cache.GetLocalToWorldTransform(p.GetParent())
        if abs(parent.GetDeterminant())<1e-9: raise RuntimeError('Non-invertible city parent.')
        v=parent.TransformDir(Gf.Vec3d(0,1,0))
        if abs(v[0])+abs(v[2])>1e-5 or v[1]<=0: raise RuntimeError('Unexpected city orientation.')
        pivot=parent.GetInverse().Transform(Gf.Vec3d(0,base,0))[1]
        matrix=Gf.Matrix4d(1);matrix.SetScale(Gf.Vec3d(1,FACTOR,1));matrix.SetTranslateOnly(Gf.Vec3d(0,pivot*(1-FACTOR),0))
        members_plan.append((p,tuple(ops),matrix,cache.GetLocalToWorldTransform(p)))
    bg=_load('depth_helpers',FOLDER/'move_background_for_depth.py')
    attr,value=bg._static_translation(stage,cityroot)
    view=Gf.Matrix4d(viewport.view);proj=Gf.Matrix4d(viewport.projection)
    if abs(view.GetDeterminant())<1e-12: raise RuntimeError('Invalid active viewport.')
    cam=view.GetInverse();pos=cam.ExtractTranslation();direction=cam.TransformDir(Gf.Vec3d(0,0,-1));direction[1]=0
    if direction.GetLength()<.2: raise RuntimeError('Use a forward-facing view.')
    direction.Normalize();water=stage.GetPrimAtPath('/World/Water');waterbox=_bbox(water);landbox=_bbox(land);citybox=_bbox(stage.GetPrimAtPath(CITY))
    matrix=cache.GetLocalToWorldTransform(land);pts=UsdGeom.Mesh(land).GetPointsAttr().Get()
    outline=[matrix.Transform(Gf.Vec3d(v)) for v in pts[1:]]
    depths=[Gf.Dot(p,direction) for p in outline]; threshold=min(depths)+(max(depths)-min(depths))*.35
    near=[p for p,d in zip(outline,depths) if d<=threshold and bg._inside_water(p,waterbox)]
    if not near: raise RuntimeError('The camera-facing city shoreline has no measurable water contact.')
    initial=bg._screen_rect(view,proj,citybox)
    delta=None
    for amt in (400.,300.,200.,100.):
        d=direction*amt
        if not bg._within_water_near_edge(landbox,waterbox,pos,d):continue
        w0,w1=waterbox.GetMin(),waterbox.GetMax()
        if any(not (w0[0]+50<=p[0]+d[0]<=w1[0]-50 and w0[2]+50<=p[2]+d[2]<=w1[2]-50) for p in near):continue
        r=bg._screen_rect(view,proj,citybox,d)
        if bg._intersects_frame(r) and (r[1]-r[0])<(initial[1]-initial[0])*.998: delta=d;break
    if delta is None: raise RuntimeError('Cannot safely move the city farther in this view without losing shoreline contact.')
    parent=cache.GetLocalToWorldTransform(cityroot.GetParent());local=parent.GetInverse().TransformDir(delta)
    person=stage.GetPrimAtPath(PERSON); actor=stage.GetPrimAtPath(PERSON.AppendChild('Character'));worker=stage.GetPrimAtPath(PERSON.AppendChild('Character_Variant'))
    anim=UsdSkel.Animation(stage.GetPrimAtPath(PERSON.AppendChild('WalkAnimation')))
    if not all((person,actor,worker,anim)):raise RuntimeError('Expected blue worker and original casual model missing.')
    if UsdGeom.Imageable(actor).ComputeVisibility(0)!=UsdGeom.Tokens.invisible or UsdGeom.Imageable(worker).ComputeVisibility(0)==UsdGeom.Tokens.invisible: raise RuntimeError('The expected blue worker is not active.')
    skels=[p for p in Usd.PrimRange(actor) if p.IsA(UsdSkel.Skeleton)]
    source=Usd.Stage.Open(str(FOLDER/'routes_retarget_export.usdc'));anims=[p for p in source.Traverse() if p.IsA(UsdSkel.Animation)] if source else []
    if len(skels)!=1 or len(anims)!=1:raise RuntimeError('Casual male walking data missing.')
    clip=UsdSkel.Animation(anims[0]);joints=clip.GetJointsAttr().Get()
    if skels[0].GetAttribute('joints').Get()!=joints:raise RuntimeError('Casual male walk skeleton differs.')
    def read(name):
        a=json.loads((FOLDER/'people_assets'/name).read_text(encoding='utf8'))
        if len(a)!=32 or any(not math.isfinite(x) for x in a):raise RuntimeError('Invalid ground calibration.')
        return a
    ng=read('ground_male.json');og=read('ground_uniform_male.json')
    tr=person.GetAttribute('xformOp:translate');yaw=person.GetAttribute('xformOp:rotateY')
    if not tr or not yaw or tr.GetTimeSamples()!=list(map(float,range(1241))):raise RuntimeError('Worker route differs from expected.')
    positions=[tr.Get(Usd.TimeCode(t)) for t in range(1241)]; phases=_phases(positions)
    return {'stage':stage,'root':root,'before':root.ExportToString(),'coast':coast,'attr':attr,'value':value,'delta':delta,'local':local,'members':members_plan,'base':base,'actor':actor,'worker':worker,'skel':skels[0],'anim':anim,'clip':clip,'source':source,'joints':joints,'tr':tr,'yaw':yaw,'positions':positions,'phases':phases,'ng':ng,'og':og,'bg':bg}

def apply(stage,p):
    if stage!=p['stage'] or p['coast'].GetAttribute(MARK):raise RuntimeError('Scene changed after checks.')
    try:
        def preserved():
            start,end,fps,rows=p['bg']._snapshot(stage)
            return (start,end,fps,tuple(r for r in rows if not (r[0]==str(PERSON) and r[1]=='xformOp:translate')))
        original=preserved()
        v=p['value'];d=p['local'];p['attr'].Set(type(v)(*(v[i]+d[i] for i in range(3))))
        for prim,old,matrix,before in p['members']:
            xf=UsdGeom.Xformable(prim);op=xf.AddTransformOp(opSuffix='smallerSkyline20261123')
            if not op.Set(matrix) or not xf.SetXformOpOrder([op]+list(old)):raise RuntimeError('Cannot reduce skyline.')
        UsdGeom.Imageable(p['worker']).MakeInvisible();UsdGeom.Imageable(p['actor']).MakeVisible()
        if not p['anim'].CreateJointsAttr().Set(p['joints']) or not UsdSkel.BindingAPI.Apply(p['skel']).CreateAnimationSourceRel().SetTargets([p['anim'].GetPath()]):raise RuntimeError('Cannot bind casual walking motion.')
        attrs=[p['anim'].CreateTranslationsAttr(),p['anim'].CreateRotationsAttr(),p['anim'].CreateScalesAttr()];src=[p['clip'].GetTranslationsAttr(),p['clip'].GetRotationsAttr(),p['clip'].GetScalesAttr()]
        for a in attrs:
            for t in a.GetTimeSamples():
                if not a.ClearAtTime(Usd.TimeCode(t)): raise RuntimeError('Cannot replace old worker walk samples.')
        for t,(pos,phase) in enumerate(zip(p['positions'],p['phases'])):
            y=pos[1]+_interp(p['og'],phase)-_interp(p['ng'],phase)
            if not p['tr'].Set(Gf.Vec3d(pos[0],y,pos[2]),Usd.TimeCode(t)):raise RuntimeError('Cannot align casual feet.')
            if t%2==0:
                for a,s in zip(attrs,src):
                    if not a.Set(s.Get(Usd.TimeCode(1.+phase)),Usd.TimeCode(t)):raise RuntimeError('Cannot write walk.')
        cache=UsdGeom.XformCache(0)
        for prim,old,matrix,before in p['members']:
            after=cache.GetLocalToWorldTransform(prim)
            for pt in (Gf.Vec3d(0),Gf.Vec3d(100,100,100)):
                a=before.Transform(pt);b=after.Transform(pt);want=Gf.Vec3d(a[0]+p['delta'][0],p['base']+(a[1]-p['base'])*FACTOR,a[2]+p['delta'][2])
                if (b-want).GetLength()>.01:raise RuntimeError('City/foundation alignment changed.')
        if UsdGeom.Imageable(p['actor']).ComputeVisibility(0)==UsdGeom.Tokens.invisible or UsdGeom.Imageable(p['worker']).ComputeVisibility(0)!=UsdGeom.Tokens.invisible:raise RuntimeError('Casual appearance did not apply.')
        if preserved()!=original: raise RuntimeError('An unrelated waterfront animation changed.')
        for t,old in enumerate(p['positions']):
            now=p['tr'].Get(Usd.TimeCode(t))
            if abs(now[0]-old[0])>1e-4 or abs(now[2]-old[2])>1e-4: raise RuntimeError('The walking route changed.')
        if not p['coast'].CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True):raise RuntimeError('Cannot mark update.')
    except Exception:
        if not p['root'].ImportFromString(p['before']) or p['root'].ExportToString()!=p['before']:raise RuntimeError('Restoration failed; do not save.')
        raise

def rollback(stage,p):
    if not p['root'].ImportFromString(p['before']) or p['root'].ExportToString()!=p['before']:raise RuntimeError('Restoration failed; do not save.')
