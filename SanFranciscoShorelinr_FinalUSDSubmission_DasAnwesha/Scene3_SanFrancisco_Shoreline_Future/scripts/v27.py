"""Turn the two replacement visitors back toward the waterfront display."""
from pxr import Gf,UsdGeom
import omni.usd,omni.timeline
if omni.timeline.get_timeline_interface().is_playing():raise RuntimeError('Pause playback first.')
s=omni.usd.get_context().get_stage()
for name in ('Male','Female'):
 p=s.GetPrimAtPath('/Waterfront_Discussion_20261126/Observer_'+name+'/DistinctVisitor')
 if not p:raise RuntimeError('Distinct visitor is missing: '+name)
 x=UsdGeom.Xformable(p);ops=x.GetOrderedXformOps();types={o.GetOpName():o for o in ops}
 if 'xformOp:rotateY' in types:types['xformOp:rotateY'].Set(90.)
 else:
  turn=x.AddRotateYOp();turn.Set(90.);x.SetXformOpOrder([types['xformOp:translate'],turn,types['xformOp:rotateX'],types['xformOp:scale']])
print('Visitors turned toward the waterfront display. Scene not saved.')
