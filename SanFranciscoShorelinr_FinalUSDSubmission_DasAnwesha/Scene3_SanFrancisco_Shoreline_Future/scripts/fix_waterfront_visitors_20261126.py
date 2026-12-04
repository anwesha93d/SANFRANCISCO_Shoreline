"""Replace the two waterfront observers and ground them on the animated deck.

Run in USD Composer with the scene open and playback paused. This edits the
current root layer only; it does not save the scene or create a scene copy.
Character assets: Microsoft Rocketbox / Avatar Studio, see included notices.
"""
import math
from pathlib import Path
from pxr import Gf, Sdf, Usd, UsdGeom, UsdSkel

GROUP=Sdf.Path('/Waterfront_Discussion_20261126')
DECK=Sdf.Path('/World/Waterfront_Reference_Models/MOVING_overlook_deck/Cube_001')
MARK='userProperties:distinctGroundedVisitors20261126'
ASSET_DIR=Path(__file__).resolve().parent/'waterfront_visitor_assets_20261126'

def required(stage,path):
 p=stage.GetPrimAtPath(path)
 if not p: raise RuntimeError('Required scene element was not found: '+str(path))
 return p

def shoe_query(stage,model):
 roots=[p for p in Usd.PrimRange(model) if p.IsA(UsdSkel.Root)]
 shoes=[p for p in Usd.PrimRange(model) if p.IsA(UsdGeom.Mesh) and '/Shoes/' in str(p.GetPath())]
 if len(roots)!=1 or len(shoes)!=1: raise RuntimeError('Visitor skeleton or shoes are missing.')
 skels=[p for p in Usd.PrimRange(roots[0]) if p.IsA(UsdSkel.Skeleton)]
 if len(skels)!=1: raise RuntimeError('Visitor skeleton is ambiguous.')
 cache=UsdSkel.Cache(); cache.Populate(UsdSkel.Root(roots[0]),Usd.PrimDefaultPredicate)
 sq=cache.GetSkelQuery(UsdSkel.Skeleton(skels[0])); mq=cache.GetSkinningQuery(shoes[0]); points=UsdGeom.Mesh(shoes[0]).GetPointsAttr().Get()
 if not sq or not mq or not points: raise RuntimeError('Cannot read the animated visitor shoes.')
 return cache,sq,mq,shoes[0],points

def shoe_low(query,t):
 _,sq,mq,mesh,orig=query; points=type(orig)(orig);time=Usd.TimeCode(t)
 if not mq.ComputeSkinnedPoints(sq.ComputeSkinningTransforms(time),points,time): raise RuntimeError('Cannot evaluate shoe motion at '+str(t))
 xf=UsdGeom.XformCache(time).GetLocalToWorldTransform(mesh)
 return min(xf.Transform(p)[1] for p in points)

def deck_top(deck,t):
 bound=UsdGeom.BBoxCache(Usd.TimeCode(t),['default','render','proxy']).ComputeWorldBound(deck).ComputeAlignedRange()
 if bound.IsEmpty(): raise RuntimeError('Cannot measure the waterfront deck.')
 return bound.GetMax()[1]

def apply(stage,asset_dir=None):
 if not stage: raise RuntimeError('Open the waterfront scene first.')
 layer=stage.GetRootLayer()
 if not layer.permissionToEdit or stage.GetEditTarget().GetLayer()!=layer: raise RuntimeError('Select the editable root layer before running.')
 if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8: raise RuntimeError('Expected a Y-up scene measured in centimetres.')
 start,end=stage.GetStartTimeCode(),stage.GetEndTimeCode()
 if start!=0 or end!=1240 or abs(stage.GetTimeCodesPerSecond()-60)>1e-6: raise RuntimeError('Expected the existing waterfront timeline (0–1240 at 60 fps).')
 group=required(stage,GROUP); deck=required(stage,DECK)
 if group.GetAttribute(MARK): raise RuntimeError('These visitor changes are already present.')
 folder=Path(asset_dir) if asset_dir else ASSET_DIR
 people=[]
 for name,asset in [('Male','andre.usdc'),('Female','mei.usdc')]:
  person=required(stage,GROUP.AppendChild('Observer_'+name));old=required(stage,person.GetPath().AppendChild('Character'))
  if stage.GetPrimAtPath(person.GetPath().AppendChild('DistinctVisitor')): raise RuntimeError('A replacement visitor already exists.')
  if not (folder/asset).is_file():raise RuntimeError('The visitor asset is missing: '+str(folder/asset))
  matrix=UsdGeom.XformCache(Usd.TimeCode(0)).GetLocalToWorldTransform(person)
  if abs(matrix[1][1]-1)>1e-5 or abs(matrix[0][1])+abs(matrix[2][1])>1e-5:raise RuntimeError('The observer parent has an unexpected tilt or scale.')
  people.append((person,old,folder/asset))
 before=layer.ExportToString()
 try:
  for person,old,asset in people:
   UsdGeom.Imageable(old).MakeInvisible()
   anchor=UsdGeom.Xform.Define(stage,person.GetPath().AppendChild('DistinctVisitor'))
   tr=anchor.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble)
   anchor.AddRotateYOp().Set(90.) # face the display instead of the camera
   anchor.AddRotateXOp().Set(-90.) # asset Z up -> stage Y up
   anchor.AddScaleOp().Set(Gf.Vec3f(100.,100.,100.)) # metres -> cm
   tr.Set(Gf.Vec3d(0,0,0))
   model=UsdGeom.Xform.Define(stage,anchor.GetPath().AppendChild('Model')).GetPrim()
   if not model.GetReferences().AddReference(asset.resolve().as_posix()): raise RuntimeError('Could not load visitor: '+str(asset))
   query=shoe_query(stage,model)
   animation=[p for p in Usd.PrimRange(model) if p.IsA(UsdSkel.Animation)]
   if len(animation)!=1 or len(animation[0].GetAttribute('rotations').GetTimeSamples())<100: raise RuntimeError('Conversation animation is missing.')
   # Calculate at each fifth frame.  The parent follows the moving platform.
   keys=[]
   for t in range(0,1241,5):
    keys.append((t,deck_top(deck,t)-shoe_low(query,t)+.12))
   if any(not math.isfinite(y) or abs(y)>35 for _,y in keys): raise RuntimeError('Visitor grounding needs an unexpected adjustment.')
   for t,y in keys: tr.Set(Gf.Vec3d(0,y,0),Usd.TimeCode(t))
   tr.Set(Gf.Vec3d(0,keys[0][1],0))
   samples=[]
   for t in range(0,1241,2):
    gap=shoe_low(query,t)-deck_top(deck,t);samples.append(gap)
    if gap < -.15 or gap > 1.0: raise RuntimeError('Visitor shoes do not meet the deck at frame %s (%.2f cm).' % (t,gap))
   print(person.GetName(),'shoe clearance %.2f to %.2f cm over %d checks' % (min(samples),max(samples),len(samples)))
  group.CreateAttribute(MARK,Sdf.ValueTypeNames.Bool,custom=True).Set(True)
 except Exception as exc:
  if not layer.ImportFromString(before): raise RuntimeError('Could not restore the root layer; do not save the scene.') from exc
  raise RuntimeError('Visitors were not changed; the scene edits were restored. '+str(exc)) from exc
 print('Two distinct, animated casual visitors are now on the deck. Scene has not been saved.')

if __name__=='__main__':
 import omni.usd,omni.timeline
 if omni.timeline.get_timeline_interface().is_playing(): raise RuntimeError('Pause playback first.')
 apply(omni.usd.get_context().get_stage())
