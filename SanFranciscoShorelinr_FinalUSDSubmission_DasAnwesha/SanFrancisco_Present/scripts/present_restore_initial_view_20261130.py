"""Restore the establishing camera to the observed view at task start."""
from pathlib import Path
from pxr import Gf
import omni.usd
stage=omni.usd.get_context().get_stage()
if not stage or Path(stage.GetRootLayer().realPath).name.lower()!='sanfrancisco_present.usd':
    raise RuntimeError('Open the Present scene first.')
camera=stage.GetPrimAtPath('/World/EstablishingShot')
attr=camera.GetAttribute('xformOp:translate') if camera else None
if not attr or attr.GetTimeSamples() or attr.GetConnections():
    raise RuntimeError('Camera position is not the expected static transform.')
current=attr.Get()
expected=Gf.Vec3d(-29749.095202066732,-2003.8391761044597,-11454.050419779465)
if (Gf.Vec3d(current)-expected).GetLength()>1.:
    raise RuntimeError('The camera changed again; no camera edit was made.')
camera.SetCustomDataByKey('presentCameraPositionBeforeRestore20261130',Gf.Vec3d(current))
attr.Set(Gf.Vec3d(-325.1128,351.16509,4595.80939))
print('Restored the initial task view; the previous position is retained in camera metadata. Scene not saved.')
