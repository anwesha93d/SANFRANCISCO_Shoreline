"""Hide the experimental angular impact while preserving the sunrise and earlier wash."""
from pxr import UsdGeom
import omni.usd
stage=omni.usd.get_context().get_stage()
prim=stage.GetPrimAtPath('/Past_Rock_Wave_Impact_20261130') if stage else None
if not prim: raise RuntimeError('Impact effect not found; no changes made.')
UsdGeom.Imageable(prim).MakeInvisible()
print('Experimental impact hidden; sunrise and original shoreline wash remain. Scene not saved.')
