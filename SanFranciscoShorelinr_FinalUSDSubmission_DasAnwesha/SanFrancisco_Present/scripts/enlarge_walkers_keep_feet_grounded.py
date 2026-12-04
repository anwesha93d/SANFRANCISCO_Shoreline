"""Enlarge existing present-day walkers while preserving ground contact.

Run in Omniverse with the present USD open and playback paused. The existing
walking paths, skeletal animation, wardrobe, and scene timeline stay intact.
The 20% size increase is a visual adjustment to the oversized scene elements.
"""
from pathlib import Path
import importlib.util
from pxr import Usd,UsdGeom,Sdf,Gf

GROUP='/Present_Casual_Pedestrians_2026'
SIDEWALK='/World/HQ_free_long_sidewalk_3'
MARK='userProperties:presentFigureScale2026'
FACTOR=1.2

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    root=stage.GetRootLayer()
    if not root.realPath or Path(root.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=root:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if UsdGeom.GetStageUpAxis(stage)!='Y' or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8:raise RuntimeError('Expected a Y-up centimetre scene.')
    group=stage.GetPrimAtPath(GROUP);sidewalk=stage.GetPrimAtPath(SIDEWALK)
    if not group or not sidewalk:raise RuntimeError('The present walkers or sidewalk were not found.')
    if group.GetAttribute(MARK):raise RuntimeError('This people-size adjustment is already present.')
    if UsdGeom.Xformable(group).GetOrderedXformOps():raise RuntimeError('The pedestrian group has an unexpected transform; no changes made.')
    stage.Load(sidewalk.GetPath())
    helper=Path(root.realPath).parent/'scripts'/'add_casual_walking_people.py'
    if not helper.is_file():raise RuntimeError('The original walking-people script is missing from the scripts folder.')
    spec=importlib.util.spec_from_file_location('present_walk_surface_helper',str(helper))
    if not spec or not spec.loader:raise RuntimeError('Could not load the original walking helper.')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    surface=module.surface_index(stage,sidewalk)
    people=group.GetAllChildren()
    if len(people)!=4:raise RuntimeError('Expected the four previously added walkers.')
    plans=[]
    for person in people:
        actors=[stage.GetPrimAtPath(str(person.GetPath())+'/'+n) for n in ('Character','CasualCharacter')]
        actors=[p for p in actors if p and UsdGeom.Imageable(p).ComputeVisibility()!='invisible']
        if len(actors)!=1:raise RuntimeError('Expected one visible character for '+person.GetName())
        scale=actors[0].GetAttribute('xformOp:scale:presentVariation');move=person.GetAttribute('xformOp:translate')
        if not scale or not move or scale.GetTimeSamples():raise RuntimeError('Unexpected walker transforms: '+person.GetName())
        original_scale=scale.Get();default=move.Get();times=move.GetTimeSamples()
        if original_scale is None or default is None or len(times)<2:raise RuntimeError('Missing walker size or walking path.')
        def adjusted(v):
            h=surface(v[0],v[2]);return type(v)(v[0],h+(v[1]-h)*FACTOR,v[2])
        samples=[(t,adjusted(move.Get(Usd.TimeCode(t)))) for t in times]
        plans.append((scale,original_scale,move,adjusted(default),samples))
    before=root.ExportToString()
    try:
        for scale,old,move,default,samples in plans:
            scale.Set(type(old)(old[0]*FACTOR,old[1]*FACTOR,old[2]*FACTOR))
            move.Set(default)
            for t,value in samples:move.Set(value,Usd.TimeCode(t))
        group.CreateAttribute(MARK,Sdf.ValueTypeNames.Float,custom=True).Set(FACTOR)
    except Exception as exc:
        if not root.ImportFromString(before):raise RuntimeError('Could not restore the scene after an error; do not save.') from exc
        raise
    print('Enlarged four walkers by 20% and adjusted their feet to the sidewalk.')
    print('Walking paths and skeletal animation are preserved. Review before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first, then run the script.')
    run(omni.usd.get_context().get_stage())
