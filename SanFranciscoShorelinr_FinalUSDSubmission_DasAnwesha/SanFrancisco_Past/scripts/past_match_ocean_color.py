"""Match the past ocean's sky lighting and tint to the future waterfront.

Run on the open past scene after past_realistic_ocean.py, with playback paused.
The HDR is used from its existing future-scene location. No scene is saved.
"""
from pathlib import Path
from pxr import Sdf,Usd,UsdGeom

FUTURE=Path(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd')
ROOT='/Past_Realistic_Ocean_20261129'
MARK=ROOT+'/Matching_Sky_And_Color_20261129'

def need(stage,path):
    p=stage.GetPrimAtPath(path)
    if not p:raise RuntimeError('Required scene element is missing: '+path)
    return p

def apply(stage):
    if not stage:raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if Path(layer.realPath).name.lower()!='sanfrancisco_past.usd':raise RuntimeError('Open SanFrancisco_Past.usd first.')
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:raise RuntimeError('Select the editable root layer first.')
    if stage.GetPrimAtPath(MARK):print('Future-matched ocean lighting is already applied. No changes made.');return
    ocean=need(stage,ROOT+'/Water');shader=need(stage,ROOT+'/Looks/Ocean/Shader');sky=need(stage,'/Environment/Sky');sun=need(stage,'/Environment/DistantLight')
    if not FUTURE.is_file():raise RuntimeError('Future scene is missing.')
    source=Usd.Stage.Open(str(FUTURE),Usd.Stage.LoadNone)
    fsky=need(source,'/Environment/Sky');fsun=need(source,'/Environment/DistantLight');fshader=need(source,'/World/Looks/Water_Blue_Ocean_Perlinwaves/Shader')
    image=fsky.GetAttribute('inputs:texture:file').Get();hdr=Path(image.resolvedPath or image.path) if image else None
    if not hdr or not hdr.is_file():raise RuntimeError('The future scene sky HDR file cannot be found.')
    changes=[]
    for dst,src,name in ((sky,fsky,'inputs:exposure'),(sun,fsun,'inputs:exposure'),(shader,fshader,'inputs:water_tint')):
        a=dst.GetAttribute(name);b=src.GetAttribute(name)
        if not a or not b or a.GetTimeSamples() or a.GetConnections():raise RuntimeError('Expected a static editable value for '+str(dst.GetPath())+'.'+name)
        v=b.Get(Usd.TimeCode(source.GetStartTimeCode()))
        if v is None:raise RuntimeError('The future value is missing: '+name)
        changes.append((a,v))
    sky_texture=sky.GetAttribute('inputs:texture:file')
    if not sky_texture or sky_texture.GetTimeSamples() or sky_texture.GetConnections():raise RuntimeError('The past sky texture is already animated or connected.')
    xf=[(a,a.GetTimeSamples(),[a.Get(t) for t in a.GetTimeSamples()]) for a in ocean.GetAttributes() if a.GetName().startswith('xformOp:')]
    wave=shader.GetAttribute('inputs:level_progressive_v_motion');keys=wave.GetTimeSamples();vals=[wave.Get(t) for t in keys]
    before=layer.ExportToString()
    try:
        UsdGeom.Scope.Define(stage,MARK)
        sky_texture.Set(Sdf.AssetPath(str(hdr).replace('\\','/')))
        for a,v in changes:a.Set(v)
        if any(a.GetTimeSamples()!=times or [a.Get(t) for t in times]!=v for a,times,v in xf):raise RuntimeError('Ocean position or dimensions unexpectedly changed.')
        if wave.GetTimeSamples()!=keys or [wave.Get(t) for t in keys]!=vals:raise RuntimeError('Ocean wave motion unexpectedly changed.')
        print('Past ocean now uses the future sky HDR, matching base exposures and water tint. Scene not saved.')
    except Exception:
        if not layer.ImportFromString(before):raise RuntimeError('Could not restore the root layer; do not save.')
        raise

if __name__=='__main__':
    import omni.usd,omni.timeline
    if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
    apply(omni.usd.get_context().get_stage())
