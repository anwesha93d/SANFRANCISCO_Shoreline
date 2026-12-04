"""Add one preanimated NVIDIA character as an editable test on the promenade.

Run once in Composer. This does not save. Move/rotate the top-level Xform to
refine placement; the person is not connected to the moving deck.
"""
from pathlib import Path
import omni.usd
from pxr import Gf, Usd, UsdGeom

ASSET=Path(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\people_assets\nvidia_characters\Assets\Characters\Reallusion\ActorCore\Party_M_0001\party-m-0001.usd')
PATH='/Person_Promenade_Test'
stage=omni.usd.get_context().get_stage()
if not stage or not ASSET.is_file(): raise RuntimeError('Stage or character asset unavailable; no changes made.')
if stage.GetPrimAtPath(PATH): raise RuntimeError('Test person already exists; select it to adjust placement.')
if stage.GetEditTarget().GetLayer()!=stage.GetRootLayer(): raise RuntimeError('Set the root layer as edit target; no changes made.')
if UsdGeom.GetStageUpAxis(stage)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(stage)-.01)>1e-8 or abs(stage.GetTimeCodesPerSecond()-60)>1e-8:
 raise RuntimeError('Expected Y-up, centimeter units, 60 time codes/sec; no changes made.')
floor=stage.GetPrimAtPath('/World/Waterfront_Reference_Models/FIXED_curved_promenade')
if not floor: raise RuntimeError('The fixed promenade was not found; no changes made.')
source=Usd.Stage.Open(str(ASSET))
if not source or not source.GetDefaultPrim() or UsdGeom.GetStageUpAxis(source)!=UsdGeom.Tokens.y or abs(UsdGeom.GetStageMetersPerUnit(source)-.01)>1e-6:
 raise RuntimeError('Character source does not match the expected units; no changes made.')
box=UsdGeom.BBoxCache(Usd.TimeCode(0),[UsdGeom.Tokens.default_,UsdGeom.Tokens.render,UsdGeom.Tokens.proxy]).ComputeWorldBound(floor).ComputeAlignedRange()
if box.IsEmpty(): raise RuntimeError('Cannot measure the promenade; no changes made.')
x,z=650.0,1350.0
if not (box.GetMin()[0] < x < box.GetMax()[0] and box.GetMin()[2] < z < box.GetMax()[2]):
 raise RuntimeError('Expected preview position is outside promenade bounds; no changes made.')
with Usd.EditContext(stage,stage.GetRootLayer()):
 parent=UsdGeom.Xform.Define(stage,PATH)
 parent.AddTranslateOp().Set(Gf.Vec3d(x,box.GetMax()[1]+0.1,z))
 person=UsdGeom.Xform.Define(stage,PATH+'/Character')
 if not person.GetPrim().GetReferences().AddReference(str(ASSET).replace('\\','/')):
  stage.RemovePrim(PATH)
  raise RuntimeError('Could not reference character; installation removed.')
skel=stage.GetPrimAtPath(PATH+'/Character/party_m_0001/ManRoot/Party_M_0001/Party_M_0001/Party_M_0001')
if not skel or not skel.GetRelationship('skel:animationSource').GetTargets():
 with Usd.EditContext(stage,stage.GetRootLayer()): stage.RemovePrim(PATH)
 raise RuntimeError('Character animation did not compose; installation removed.')
omni.usd.get_context().get_selection().set_selected_prim_paths([PATH],True)
print('Test person added at',PATH,'on the fixed promenade.')
print('Preview frame 0 and play: animation stops changing after frame 511, then holds.')
print('Select and move/rotate the person to refine the position; this is not collision-checked.')
