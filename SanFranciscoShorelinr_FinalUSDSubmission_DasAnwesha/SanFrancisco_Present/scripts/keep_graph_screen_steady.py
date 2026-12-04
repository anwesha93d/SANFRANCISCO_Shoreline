"""Keep the large 2026 display lit while the monthly reading changes.

Run once in USD Composer with the present scene open and playback paused.
The existing graph image selections, data, visitor gaze and lighting remain.
"""
from pathlib import Path
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf

ROOT='/World/Present_Water_Story_2026'
BOARD=ROOT+'/Floating_Display'
LOOKS=ROOT+'/Legible_Screens_And_Standing_2026/Looks'
FADE=ROOT+'/Smooth_Graph_And_Gaze_2026'
MARK=ROOT+'/Steady_Graph_Screen_2026'
READINGS='/World/Present_Digital_Glass_Wall'

def run(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Present.usd first.')
    layer=stage.GetRootLayer()
    if not layer.realPath or Path(layer.realPath).name.lower()!='sanfrancisco_present.usd':raise RuntimeError('Open SanFrancisco_Present.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer:raise RuntimeError('Set the present USD root layer as Edit Target.')
    if stage.GetPrimAtPath(MARK):raise RuntimeError('The steady graph update is already present.')
    readings=[stage.GetPrimAtPath(READINGS+'/Reading_%02d'%i) for i in range(11)]
    images=[stage.GetPrimAtPath(BOARD+'/Readable_graph_%02d'%i) for i in range(11)]
    textures=[UsdShade.Shader(stage.GetPrimAtPath(LOOKS+'/graph_%02d/Texture'%i)) for i in range(11)]
    if not stage.GetPrimAtPath(FADE) or not all(readings+images+textures):raise RuntimeError('The graph and preceding fade update are required. No changes made.')
    vis=[UsdGeom.Imageable(p).GetVisibilityAttr() for p in readings]
    frames=sorted(set(t for a in vis for t in a.GetTimeSamples()))
    if len(frames)!=11:raise RuntimeError('The 2026 monthly timing is unexpected.')
    for i,t in enumerate(frames):
        reading=[j for j,a in enumerate(vis) if a.Get(Usd.TimeCode(t))!='invisible']
        shown=[j for j,p in enumerate(images) if UsdGeom.Imageable(p).GetVisibilityAttr().Get(Usd.TimeCode(t))!='invisible']
        if reading!=[i] or shown!=[i]:raise RuntimeError('The graph and monthly readings do not match.')
    attrs=[]
    for texture in textures:
        inp=texture.GetInput('scale')
        if not inp or inp.HasConnectedSource():raise RuntimeError('A graph texture has an unexpected brightness input.')
        attr=inp.GetAttr()
        if not attr.GetTimeSamples():raise RuntimeError('The expected brightness fade is missing.')
        attrs.append(attr)
    snapshot=layer.ExportToString()
    try:
        for attr in attrs:
            for t in attr.GetTimeSamples():attr.ClearAtTime(Usd.TimeCode(t))
            attr.Set(Gf.Vec4f(1,1,1,1))
        prim=UsdGeom.Scope.Define(stage,MARK).GetPrim()
        prim.CreateAttribute('userProperties:description',Sdf.ValueTypeNames.String,custom=True).Set('Large 2026 graph remains fully lit; the existing monthly image selections change the reading and selected bar.')
    except Exception as exc:
        if not layer.ImportFromString(snapshot):raise RuntimeError('Could not restore the scene; do not save.') from exc
        raise
    print('The large display now stays lit; only the monthly reading and highlighted bar update.')
    print('Play the timeline and review the transitions before saving.')

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback before running.')
    run(omni.usd.get_context().get_stage())
