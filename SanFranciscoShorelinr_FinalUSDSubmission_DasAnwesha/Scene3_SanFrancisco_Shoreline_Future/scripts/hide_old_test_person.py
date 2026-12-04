"""Safely hide the obsolete outstretched test person on the active stage.

The source asset and the walking pedestrians are untouched. Import is read-only.
"""
from pxr import Sdf, Usd, UsdGeom

PERSON = Sdf.Path('/Person_Promenade_Test')
WALKERS = Sdf.Path('/Waterfront_Pedestrian_Preview')

def preflight(stage):
    if not stage:
        raise RuntimeError('Open the waterfront scene first.')
    root = stage.GetRootLayer()
    if not root.permissionToEdit or stage.GetEditTarget().GetLayer() != root:
        raise RuntimeError('Select the editable root layer.')
    person = stage.GetPrimAtPath(PERSON)
    if not person:
        return {'stage': stage, 'root': root, 'person': None}
    if not person.IsActive() or not person.IsA(UsdGeom.Xform):
        raise RuntimeError('The old test person differs from the expected scene.')
    if not stage.GetPrimAtPath(WALKERS):
        raise RuntimeError('The walking pedestrians are not present; check the scene first.')
    attr = UsdGeom.Imageable(person).GetVisibilityAttr()
    if attr.GetTimeSamples():
        raise RuntimeError('The old test person has animated visibility.')
    if any(s.layer == stage.GetSessionLayer() and s.HasInfo('default') for s in attr.GetPropertyStack()):
        raise RuntimeError('A session override controls the old test person visibility.')
    return {'stage': stage, 'root': root, 'person': person,
            'walkers_visible': UsdGeom.Imageable(stage.GetPrimAtPath(WALKERS)).ComputeVisibility(Usd.TimeCode(0))}

def apply(stage, plan):
    if plan['stage'] != stage or plan['root'] != stage.GetRootLayer():
        raise RuntimeError('The stage changed after checking the old test person.')
    if plan['person'] is None:
        print('The obsolete test person is already absent.')
        return
    if not UsdGeom.Imageable(plan['person']).GetVisibilityAttr().Set(UsdGeom.Tokens.invisible):
        raise RuntimeError('Could not hide the old test person.')
    if UsdGeom.Imageable(plan['person']).ComputeVisibility(Usd.TimeCode(0)) != UsdGeom.Tokens.invisible:
        raise RuntimeError('The old test person remains visible.')
    walkers = stage.GetPrimAtPath(WALKERS)
    if not walkers or UsdGeom.Imageable(walkers).ComputeVisibility(Usd.TimeCode(0)) != plan['walkers_visible']:
        raise RuntimeError('The walking pedestrians changed unexpectedly.')
    print('The old outstretched test person is hidden; the walking people are unchanged.')
