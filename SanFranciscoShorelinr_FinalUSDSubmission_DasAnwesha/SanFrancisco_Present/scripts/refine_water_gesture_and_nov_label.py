"""Restore reflective blue water, keep a visitor moving, and clear the graph.

Run once in the open present scene with playback paused. This preserves the
existing 2026 levels, camera arrangement, seasonal lights and timeline.
"""
from pathlib import Path
import importlib.util,math
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf,Vt

ROOT='/World/Present_Water_Story_2026'
BOARD=ROOT+'/Floating_Display'
MARK=ROOT+'/Water_Gesture_Label_Refinement_2026'
PERSON='/Present_Casual_Pedestrians_2026/Walker_01_male'

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer();project=Path(layer.realPath).parent
    if Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(MARK):raise RuntimeError('This water and gesture refinement is already present.')
    shader=UsdShade.Shader(stage.GetPrimAtPath('/World/Present_Water/Ocean_Material/Shader')); label=stage.GetPrimAtPath(BOARD+'/Partial_Note'); nov=stage.GetPrimAtPath('/World/Present_Digital_Glass_Wall/Reading_10');anim=stage.GetPrimAtPath(PERSON+'/WalkAnimation');person=stage.GetPrimAtPath(PERSON)
    if not all([shader,label,nov,anim,person]):raise RuntimeError('The existing water, graph or visitor was not found.')
    ar=anim.GetAttribute('rotations');jointattr=anim.GetAttribute('joints');joints=jointattr.Get() if jointattr else None
    if not ar or not joints or ar.Get(Usd.TimeCode(180)) is None:raise RuntimeError('The visitor skeleton animation is incomplete.')
    ids={str(j).split('/')[-1]:i for i,j in enumerate(joints)}
    if any(n not in ids for n in ('Spine02','Head','R_Upperarm','R_Forearm','R_Hand')):raise RuntimeError('The visitor skeleton differs from the expected rig.')
    if stage.GetStartTimeCode()!=0 or stage.GetEndTimeCode()!=660:raise RuntimeError('The existing 2026 timeline differs from the expected scene.')
    note=UsdGeom.Mesh(label)
    if not note or not note.GetPointsAttr().Get():raise RuntimeError('The November note is missing its display geometry.')
    vis=UsdGeom.Imageable(nov).GetVisibilityAttr();frames=vis.GetTimeSamples()
    if not frames or vis.Get(Usd.TimeCode(600))=='invisible':raise RuntimeError('The November display timing is unexpected.')
    helper=project/'scripts'/'clarify_2026_water_display.py'
    if not helper.is_file():raise RuntimeError('The existing display helper script is missing.')
    spec=importlib.util.spec_from_file_location('present_font',str(helper));font=importlib.util.module_from_spec(spec);spec.loader.exec_module(font)
    geo=font.geometry('NOV PARTIAL',40,275,12,3.2)
    source=project/'assets'/'Water_Light_Blue_2026.mdl';dest=project/'assets'/'Water_Reflective_Light_2026.mdl'
    if not source.is_file():raise RuntimeError('The previous reflective water asset is missing: '+str(source))
    original=source.read_text(encoding='utf-8-sig');old='intensity: color(0.08f, 0.22f, 0.30f)';new='intensity: color(0.09f, 0.245f, 0.33f)'
    if original.count(old)!=1:raise RuntimeError('The previous reflective water is not the expected version.')
    brighter=original.replace(old,new,1)
    if dest.exists() and dest.read_text(encoding='utf-8-sig')!=brighter:raise RuntimeError('A different reflective water asset already exists with this name.')
    source_attr=shader.GetPrim().GetAttribute('info:mdl:sourceAsset')
    if not source_attr or source_attr.GetConnections():raise RuntimeError('The water material source cannot be adjusted safely.')
    base=Vt.QuatfArray(ar.Get(Usd.TimeCode(180)));before=layer.ExportToString();created=False
    try:
        if not dest.exists():dest.write_text(brighter,encoding='utf-8');created=True
        source_attr.Set(Sdf.AssetPath('./assets/'+dest.name))
        note.GetPointsAttr().Set(geo[0]);note.GetFaceVertexCountsAttr().Set(geo[1]);note.GetFaceVertexIndicesAttr().Set(geo[2])
        note.GetPrim().CreateAttribute('userProperties:displayText',Sdf.ValueTypeNames.String,custom=True).Set('NOV PARTIAL')
        nv=UsdGeom.Imageable(label).GetVisibilityAttr();nv.Set('invisible')
        for t in frames:nv.Set(vis.Get(Usd.TimeCode(t)),Usd.TimeCode(t))
        # Keep the lower-body pose and foot grounding, but continuously vary
        # head, torso, shoulder, elbow and hand after the visitor arrives.
        for t in ar.GetTimeSamples():
            if t>180:ar.ClearAtTime(t)
        for t in range(182,661,2):
            phase=2*math.pi*(t-180)/150.0;fade=min(1.0,(t-180)/22.0)
            gesture=fade*(.5-.5*math.cos(phase));idle=fade*math.sin(phase*.8)
            q=Vt.QuatfArray(base)
            for name,axis,angle in (('Spine02',(0,1,0),2.2*idle),('Head',(0,1,0),5.0*idle),('Head',(1,0,0),-6.0*gesture),('R_Upperarm',(1,0,0),43.0*gesture),('R_Upperarm',(0,0,1),-24.0*gesture),('R_Forearm',(1,0,0),-38.0*gesture),('R_Hand',(0,0,1),12.0*gesture)):
                q[ids[name]]=q[ids[name]]*Gf.Quatf(Gf.Rotation(Gf.Vec3d(*axis),angle).GetQuat())
            ar.Set(q,Usd.TimeCode(t))
        UsdGeom.Scope.Define(stage,MARK).GetPrim().CreateAttribute('userProperties:notes',Sdf.ValueTypeNames.String,custom=True).Set('Previous reflective water with a small brightness increase; November partial label shows only for November; animated upper-body gestures preserve foot grounding.')
    except Exception as exc:
        ok=layer.ImportFromString(before)
        if created:
            try:dest.unlink()
            except OSError:pass
        if not ok:raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('Reflective water restored with a small brightness increase.')
    print('November note moved above the graph and the visitor has continuous upper-body movement. Review before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage())
