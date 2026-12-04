"""Improve the present waterfront; run in USD Composer with playback paused.

The water-level display uses the existing 2026 CSV and timeline. The glass
fill is deliberately amplified 3x; it is a visualization, not a fluid solver.
The existing water and the original seawall display remain data-driven.
"""
from pathlib import Path
import csv, importlib.util, math
from pxr import Usd, UsdGeom, UsdShade, UsdSkel, Sdf, Gf

ROOT = '/World/Present_Water_Story_2026'
WATER = '/World/Present_Water/Water_Surface'
SIDEWALK = '/World/HQ_free_long_sidewalk_3'
WALL = '/World/Present_Digital_Glass_Wall'
PEOPLE = '/Present_Casual_Pedestrians_2026'
MONTHS = ('JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV')
FACTOR = 1.10

def module_at(path, name):
    if not path.is_file(): raise RuntimeError('Required existing project script is missing: ' + str(path))
    spec = importlib.util.spec_from_file_location(name, str(path))
    if not spec or not spec.loader: raise RuntimeError('Cannot load: ' + str(path))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def run(stage):
    if not stage: raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer = stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower() != 'sanfrancisco_present.usd': raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer() != layer: raise RuntimeError('Set the present USD root layer as Edit Target first.')
    if stage.GetPrimAtPath(ROOT): raise RuntimeError('This waterfront update is already in the scene.')
    if UsdGeom.GetStageUpAxis(stage) != 'Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected the Y-up, centimetre present scene.')
    world = stage.GetPrimAtPath('/World'); sidewalk = stage.GetPrimAtPath(SIDEWALK)
    water = stage.GetPrimAtPath(WATER); shader = UsdShade.Shader(stage.GetPrimAtPath('/World/Present_Water/Ocean_Material/Shader'))
    slab = stage.GetPrimAtPath('/World/Cube_01'); people = stage.GetPrimAtPath(PEOPLE)
    readings = [stage.GetPrimAtPath(WALL+'/Reading_%02d'%i) for i in range(11)]
    if not all([world,sidewalk,water,shader,slab,people]+readings): raise RuntimeError('A required existing sidewalk, water, screen, base, or pedestrian is missing.')
    if UsdGeom.Xformable(stage.GetPrimAtPath('/World/Present_Water')).GetOrderedXformOps(): raise RuntimeError('The water parent has changed; inspect its transform before continuing.')
    project = Path(layer.realPath).parent
    display = module_at(project/'scripts'/'clarify_2026_water_display.py', 'present_display_util')
    walking = module_at(project/'scripts'/'add_casual_walking_people.py', 'present_walking_util')
    with (project/'data'/'San_Francisco_water_levels_2026_monthly.csv').open(encoding='utf-8-sig',newline='') as f: rows=list(csv.DictReader(f))
    if len(rows)!=11: raise RuntimeError('Expected the 11 available 2026 monthly records.')
    values=[]
    for i,row in enumerate(rows):
        if row.get('month')!='2026-%02d'%(i+1) or row.get('vertical_datum')!='MSL' or row.get('datum_epoch')!='1983-2001': raise RuntimeError('CSV month or reference datum is unexpected.')
        v=float(row['mean_water_level_m_relative_to_MSL']); saved=readings[i].GetAttribute('userProperties:meanLevelMetres').Get()
        if not math.isfinite(v) or saved is None or abs(v-saved)>1e-8: raise RuntimeError('Existing reading and CSV disagree for '+MONTHS[i])
        values.append(v)
    vis=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings]
    frames=sorted(set(t for a in vis for t in a.GetTimeSamples()))
    if len(frames)!=11 or any([j for j,a in enumerate(vis) if a.Get(Usd.TimeCode(t))!='invisible'] != [i] for i,t in enumerate(frames)): raise RuntimeError('Existing monthly timeline is unexpected.')
    wat=water.GetAttribute('xformOp:translate'); samples=wat.GetTimeSamples() if wat else []
    if not samples or any(abs(wat.Get(Usd.TimeCode(t))[1] - values[i]*100)>0.01 for i,t in enumerate(frames)): raise RuntimeError('Water animation does not match the monthly display.')
    stage.Load(sidewalk.GetPath())
    cache=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy])
    box=cache.ComputeRelativeBound(sidewalk,world).ComputeAlignedBox(); basebox=cache.ComputeRelativeBound(slab,world).ComputeAlignedBox()
    if box.IsEmpty() or basebox.IsEmpty(): raise RuntimeError('Could not measure sidewalk and supporting base.')
    lo,hi=box.GetMin(),box.GetMax(); blo,bhi=basebox.GetMin(),basebox.GetMax()
    if hi[0]-lo[0]<3000 or hi[2]-lo[2]<400 or not (blo[1]<lo[1] and bhi[1]<hi[1]): raise RuntimeError('Unexpected sidewalk or base bounds; no changes made.')
    surface=walking.surface_index(stage,sidewalk); clips={sex:walking.load_clip(sex) for sex in ('male','female')}
    walkers=people.GetAllChildren()
    if len(walkers)!=4: raise RuntimeError('Expected the four existing walkers.')
    plans=[]
    for person in walkers:
        name=person.GetName(); sex='female' if 'female' in name.lower() else 'male'
        actors=[stage.GetPrimAtPath(str(person.GetPath())+'/'+n) for n in ('Character','CasualCharacter')]
        actors=[a for a in actors if a and UsdGeom.Imageable(a).ComputeVisibility()!='invisible']
        if len(actors)!=1: raise RuntimeError('Expected one visible actor: '+name)
        scale=actors[0].GetAttribute('xformOp:scale:presentVariation'); move=person.GetAttribute('xformOp:translate')
        anim=UsdSkel.Animation(stage.GetPrimAtPath(str(person.GetPath())+'/WalkAnimation'))
        if not scale or not move or not anim or scale.GetTimeSamples(): raise RuntimeError('Unexpected walking setup: '+name)
        old=scale.Get(); ts=move.GetTimeSamples(); source,clip,joints,ground=clips[sex]
        if old is None or len(ts)<2 or anim.GetJointsAttr().Get()!=joints: raise RuntimeError('Missing or mismatched walking rig: '+name)
        pos=[move.Get(Usd.TimeCode(t)) for t in ts]; dist=[0.0]
        for a,b in zip(pos,pos[1:]): dist.append(dist[-1]+math.hypot(b[0]-a[0],b[2]-a[2]))
        if dist[-1]<1: raise RuntimeError('Walking path is empty: '+name)
        size=float(old[0])*FACTOR; cycles=max(1,round(dist[-1]/(155.0*size)))
        heights=[surface(p[0],p[2]) for p in pos]
        plans.append((scale,old,move,anim,clip,ground,ts,pos,dist,heights,size,cycles))
    # Preserve the current edit layer on failure, including unsaved edits.
    snapshot=layer.ExportToString()
    try:
        UsdGeom.Xform.Define(stage,ROOT)
        def material(name,color,opacity=1.0,emit=0.0,rough=.4):
            m=UsdShade.Material.Define(stage,ROOT+'/Looks/'+name); s=UsdShade.Shader.Define(stage,ROOT+'/Looks/'+name+'/Shader'); s.CreateIdAttr('UsdPreviewSurface')
            s.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*color)); s.CreateInput('opacity',Sdf.ValueTypeNames.Float).Set(opacity)
            s.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough)
            if emit: s.CreateInput('emissiveColor',Sdf.ValueTypeNames.Color3f).Set(Gf.Vec3f(*(c*emit for c in color)))
            m.CreateSurfaceOutput().ConnectToSource(s.ConnectableAPI(),'surface'); return m
        glass=material('Glass',(.35,.78,.90),.24,0,.12); fillmat=material('Water_Fill',(.08,.55,.78),.48,.12,.22)
        metal=material('Frame',(.08,.15,.20)); dark=material('Screen',(.01,.025,.04)); cyan=material('Cyan',(.12,.85,1.0),1,.8); white=material('White',(.8,.96,1),1,.5); gold=material('Gold',(1,.7,.05),1,.6)
        def cube(path,center,size,mat):
            c=UsdGeom.Cube.Define(stage,path); c.CreateSizeAttr(1); c.AddTranslateOp().Set(Gf.Vec3d(*center)); c.AddScaleOp().Set(Gf.Vec3f(*size)); UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(mat); return c
        def text(path,s,x,y,z,u,mat):
            p,c,ids=display.geometry(s,x,y,z,u); m=UsdGeom.Mesh.Define(stage,path);m.CreatePointsAttr(p);m.CreateFaceVertexCountsAttr(c);m.CreateFaceVertexIndicesAttr(ids);m.CreateSubdivisionSchemeAttr('none');m.CreateDoubleSidedAttr(True);UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(mat)
            m.GetPrim().CreateAttribute('userProperties:displayText',Sdf.ValueTypeNames.String,custom=True).Set(s); return m
        # Continuous transparent water-facing wall under the walkway.
        left=lo[0]+50; right=hi[0]-50; length=right-left; z=hi[2]+7; bottom=-180.0; top=lo[1]+25
        UsdGeom.Imageable(slab).MakeInvisible()
        cube(ROOT+'/Base_Glass',((left+right)/2,(bottom+top)/2,z),(length,top-bottom,4),glass)
        for i in range(13):
            x=left+length*i/12
            cube(ROOT+'/Base_Post_%02d'%i,(x,(bottom+top)/2,z+3),(5,top-bottom,6),metal)
        fill=cube(ROOT+'/Illustrative_Three_Times_Fill',((left+right)/2,0,z+4.2),(length-6,1,2),fillmat)
        fillops={op.GetOpName():op for op in fill.GetOrderedXformOps()}; ft=fillops['xformOp:translate']; fs=fillops['xformOp:scale']
        initial=wat.Get(Usd.TimeCode(frames[0]))[1]; baseline=initial-values[0]*100
        def fill_at(v,t=Usd.TimeCode.Default()):
            upper=baseline+3.0*(v-baseline); height=upper-bottom
            if height<=0 or upper>=top: raise RuntimeError('Amplified fill exceeds the glass section.')
            ft.Set(Gf.Vec3d((left+right)/2,(upper+bottom)/2,z+4.2),t); fs.Set(Gf.Vec3f(length-6,height,2),t)
        fill_at(wat.Get()[1])
        for t in samples: fill_at(wat.Get(Usd.TimeCode(t))[1],Usd.TimeCode(t))
        fill.GetPrim().CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Illustrative water-level change amplified 3 times relative to the MSL baseline; not physical water.')
        # Brighter tint without replacing the animated ocean shader.
        for n,v in (('water_absorbtion',.30),('water_scattering_amount',.25),('water_tint',.62)):
            inp=shader.GetInput(n)
            if inp and (inp.GetAttr().GetTimeSamples() or inp.HasConnectedSource()): raise RuntimeError('Water colour input is already animated or connected: '+n)
            shader.CreateInput(n,Sdf.ValueTypeNames.Float).Set(v)
        # A floating, water-facing board with a data graph and current month.
        board=UsdGeom.Xform.Define(stage,ROOT+'/Floating_Display'); trans=board.AddTranslateOp(); board.AddRotateYOp().Set(90.0)
        bx=left+length*.63; bz=z+500; waterbox=cache.ComputeRelativeBound(water,world).ComputeAlignedBox()
        if waterbox.IsEmpty() or not (waterbox.GetMin()[0]<bx<waterbox.GetMax()[0] and waterbox.GetMin()[2]<bz<waterbox.GetMax()[2]): raise RuntimeError('Display placement would be outside the water.')
        water_offset=waterbox.GetMax()[1]-initial
        def board_at(y,t=Usd.TimeCode.Default()): trans.Set(Gf.Vec3d(bx,y+water_offset,bz),t)
        board_at(wat.Get()[1])
        for t in samples: board_at(wat.Get(Usd.TimeCode(t))[1],Usd.TimeCode(t))
        B=ROOT+'/Floating_Display'
        cube(B+'/Float',(0,0,0),(280,22,130),metal);cube(B+'/Post',(0,70,0),(28,140,28),metal)
        cube(B+'/Frame',(0,252,0),(420,250,16),metal);cube(B+'/Face',(0,252,9),(400,230,4),dark)
        text(B+'/Title','WATER LEVEL 2026',-180,340,12,4.3,cyan)
        text(B+'/Datum','CM MSL 1983-2001',-180,302,12,3.3,white)
        text(B+'/Fill_Note','GLASS FILL X3',-180,277,12,3.1,cyan)
        text(B+'/Partial_Note','NOV PARTIAL',48,145,12,2.8,white)
        for i,v in enumerate(values):
            h=v*100*2.0; x=-165+i*29.5
            cube(B+'/Bar_%02d'%i,(x,158+h/2,14),(15,h,3),cyan)
            label=text(B+'/Current_%02d'%i,MONTHS[i]+' '+('%+.1f'%(v*100))+' CM',-180,321,12,3.0,gold)
            va=UsdGeom.Imageable(label).GetVisibilityAttr();va.Set('invisible')
            for t in frames: va.Set(vis[i].Get(Usd.TimeCode(t)),Usd.TimeCode(t))
        marker=cube(B+'/Current_Month_Marker',(-165,150,16),(19,5,3),gold)
        ma={op.GetOpName():op for op in marker.GetOrderedXformOps()}['xformOp:translate']
        for i,t in enumerate(frames):
            ma.Set(Gf.Vec3d(-165+i*29.5,150,16),Usd.TimeCode(t))
            if i<10: ma.Set(Gf.Vec3d(-165+i*29.5,150,16),Usd.TimeCode(frames[i+1]-.001))
        # Rescale actors and align stride phase with distance and scaled feet.
        for scale,old,move,anim,clip,ground,ts,pos,dist,heights,size,cycles in plans:
            scale.Set(type(old)(*(float(x)*FACTOR for x in old)))
            targets=(anim.GetTranslationsAttr(),anim.GetRotationsAttr(),anim.GetScalesAttr())
            sources=(clip.GetTranslationsAttr(),clip.GetRotationsAttr(),clip.GetScalesAttr())
            for t,p,d,h in zip(ts,pos,dist,heights):
                phase=(d/dist[-1]*31.0*cycles)%31.0; ix=int(phase); frac=phase-ix
                foot=ground[ix]*(1-frac)+ground[ix+1]*frac
                move.Set(type(p)(p[0],h-foot*size,p[2]),Usd.TimeCode(t))
                for target,src in zip(targets,sources): target.Set(src.Get(Usd.TimeCode(1+phase)),Usd.TimeCode(t))
            p=move.Get(Usd.TimeCode(ts[0]));move.Set(p)
        stage.GetPrimAtPath(ROOT).CreateAttribute('userProperties:explanation',Sdf.ValueTypeNames.String,custom=True).Set('2026 monthly means relative to MSL 1983-2001; November partial. Glass fill exaggerates changes 3x. Floating board follows the keyed water height; no fluid simulation.')
    except Exception as exc:
        if not layer.ImportFromString(snapshot): raise RuntimeError('Rollback failed. Do not save this scene; reopen your saved USD.') from exc
        raise
    print('Updated glass base, brighter water, 2026 floating graph, and four walkers. Press Play to review; save the USD after checking.')
    print('Glass fill is amplified 3x. Monthly mean levels can go up or down; November is partial.')

if __name__=='__main__':
    import omni.usd, omni.timeline
    if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first, then run the script.')
    run(omni.usd.get_context().get_stage())
