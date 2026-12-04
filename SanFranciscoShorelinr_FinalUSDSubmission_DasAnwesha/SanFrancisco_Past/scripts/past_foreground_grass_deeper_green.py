"""Give the past scene's foreground grassland a softer, deeper green.

Run once in the open past scene. This only adjusts the five overlapping
foreground grassland texture multipliers and does not save the scene.
"""
from pathlib import Path
from pxr import Gf, UsdShade

MARK='pastGrassDeeperGreen20261129'

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer=stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer()!=layer or not layer.permissionToEdit:
        raise RuntimeError('Choose the editable root layer first.')
    world=stage.GetPrimAtPath('/World')
    if not world: raise RuntimeError('The foreground landscape is missing.')
    patches=[p for p in world.GetChildren() if p.GetName().startswith('Gardening__Park__Landscape')]
    if len(patches)!=5: raise RuntimeError('The foreground grassland differs from the expected five patches.')
    states=[bool(p.GetCustomDataByKey(MARK)) for p in patches]
    if all(states):
        print('Foreground grass is already toned down; no change repeated.')
        return
    if any(states): raise RuntimeError('Only part of the grassland was previously adjusted; no changes made.')
    edits=[]
    for p in patches:
        shader=stage.GetPrimAtPath(str(p.GetPath())+'/Materials/model/tex_emissive')
        if not shader or not shader.IsA(UsdShade.Shader):
            raise RuntimeError('A grassland texture shader is missing: '+str(p.GetPath()))
        a=shader.GetAttribute('inputs:scale')
        if not a or a.GetTimeSamples() or a.GetConnections():
            raise RuntimeError('A grassland color control is not static: '+str(p.GetPath()))
        old=a.Get()
        if old is None or len(old)!=4: raise RuntimeError('A grassland color value is unavailable.')
        edits.append((p,a,old,Gf.Vec4f(old[0]*.80,old[1]*.90,old[2]*.82,old[3])))
    try:
        for p,a,old,new in edits:
            if not a.Set(new): raise RuntimeError('Unable to update '+str(p.GetPath()))
            p.SetCustomDataByKey(MARK,True)
        print('Foreground grassland gently darkened with a deeper green tint. Scene not saved.')
    except Exception:
        for p,a,old,new in edits:
            a.Set(old);p.ClearCustomDataByKey(MARK)
        raise

if __name__=='__main__':
    import omni.usd
    apply(omni.usd.get_context().get_stage())
