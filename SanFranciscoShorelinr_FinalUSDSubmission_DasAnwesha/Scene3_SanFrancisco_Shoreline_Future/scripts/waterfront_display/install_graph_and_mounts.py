"""Install graph-equipped display and fixed mounts in an open Composer stage.

Run once with the intended viewport camera active. No files are saved.
"""
import os
import omni.usd
from pxr import Sdf, Usd

folder = r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display'
graph = os.path.join(folder, 'Sea_Level_2030_2100_Display_Graph.usdc')
placement = os.path.join(folder, 'fix_display_placement.py')
if not os.path.isfile(graph) or not os.path.isfile(placement):
    raise RuntimeError('The display graph or placement script is missing; no changes made.')
graph_stage = Usd.Stage.Open(graph)
if not graph_stage or not graph_stage.GetDefaultPrim():
    raise RuntimeError('Graph asset could not be opened; no changes made.')
asset_root = graph_stage.GetDefaultPrim().GetPath()
if not graph_stage.GetPrimAtPath(asset_root.AppendPath('ProjectionGraph/Current')) or not graph_stage.GetPrimAtPath(asset_root.AppendPath('GaugeRise')):
    raise RuntimeError('Graph asset is missing the expected display components; no changes made.')
stage = omni.usd.get_context().get_stage()
if not stage:
    raise RuntimeError('Open the waterfront stage first; no changes made.')
display = stage.GetPrimAtPath('/SeaLevelDisplay_Installed')
if not display:
    raise RuntimeError('The installed display was not found; no changes made.')
refs = display.GetMetadata('references')
items = list(refs.GetAppliedItems()) if refs else []
if len(items) != 1 or not items[0].assetPath.replace('\\', '/').endswith('/Sea_Level_2030_2100_Display.usdc'):
    raise RuntimeError('The display reference differs from the expected original; no changes made.')

# Placement performs its own guards before modifying the display. The graph
# is preflighted first, so an unavailable or incorrect file cannot cause a
# placement-only operation.
with open(placement, encoding='utf-8') as file:
    code = file.read()
exec(compile(code, placement, 'exec'), {'__name__': '__main__'})

# Replace only this display's referenced asset, preserving authored transform
# and the new support children. No water or scenery prim is changed.
with Usd.EditContext(stage, stage.GetRootLayer()):
    if not display.GetReferences().SetReferences([Sdf.Reference(graph.replace('\\', '/'))]):
        raise RuntimeError('Display placement completed, but replacing the graph reference failed. Do not save; report this message.')
if not stage.GetPrimAtPath('/SeaLevelDisplay_Installed/ProjectionGraph/Current') or not stage.GetPrimAtPath('/SeaLevelDisplay_Installed/DisplaySupportMounts/Left'):
    raise RuntimeError('Display update did not compose as expected. Do not save; report this message.')
print('Graph installed. Numeric display and water bar retain their animation.')
print('Review framing and clearance at frames 0 and 700 before saving.')
