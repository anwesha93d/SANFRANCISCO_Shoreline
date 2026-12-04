"""Hide the sun disc's harsh mirror reflection while keeping golden lighting.

Run in the open past scene. Leaves all other lights, water, and animation intact.
Changes are unsaved until the user saves the stage.
"""
from pathlib import Path
from pxr import Sdf, UsdLux

def apply(stage):
    if not stage or Path(stage.GetRootLayer().realPath).name.lower() != 'sanfrancisco_past.usd':
        raise RuntimeError('Open SanFrancisco_Past.usd first.')
    layer = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != layer or not layer.permissionToEdit:
        raise RuntimeError('Select the editable root layer first.')
    sun = stage.GetPrimAtPath('/Environment/DistantLight')
    if not sun or not sun.IsA(UsdLux.DistantLight):
        raise RuntimeError('The existing golden-hour distant light was not found.')
    attr = sun.GetAttribute('ghostFactor')
    if attr and attr.GetTimeSamples():
        raise RuntimeError('Sun reflection control is animated; no change made.')
    if not attr:
        attr = sun.CreateAttribute('ghostFactor', Sdf.ValueTypeNames.Float, custom=True)
    if not attr.Set(1.0):
        raise RuntimeError('Could not set the sun reflection control.')
    print('Sun mirror reflection suppressed; light and ocean remain intact. Scene is not saved.')

if __name__ == '__main__':
    import omni.usd
    apply(omni.usd.get_context().get_stage())
