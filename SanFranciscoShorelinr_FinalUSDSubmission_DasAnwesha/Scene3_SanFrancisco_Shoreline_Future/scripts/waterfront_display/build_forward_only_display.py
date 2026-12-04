"""Create a separate, forward-only copy of the already-slowed display."""
from pathlib import Path
from pxr import Usd

folder = Path(__file__).resolve().parent
source_path = folder / 'Sea_Level_2030_2100_Display_Slow_Reset.usdc'
output_path = folder / 'Sea_Level_2030_2100_Display_Forward_Hold.usdc'
source = Usd.Stage.Open(str(source_path))
if not source or not source.GetDefaultPrim() or abs(source.GetTimeCodesPerSecond()-60.0)>1e-6:
    raise RuntimeError('Unexpected slow-reset display source.')
if not source.GetRootLayer().Export(str(output_path)):
    raise RuntimeError('Could not create forward-only asset.')
target = Usd.Stage.Open(str(output_path))
target.SetStartTimeCode(0)
target.SetEndTimeCode(1520)
count = 0
for prim in source.Traverse():
    for attr in prim.GetAttributes():
        samples = attr.GetTimeSamples()
        if not samples:
            continue
        out = target.GetPrimAtPath(prim.GetPath()).GetAttribute(attr.GetName())
        if not out:
            raise RuntimeError('Missing copied attribute ' + str(attr.GetPath()))
        for t in out.GetTimeSamples():
            if t > 1520:
                out.ClearAtTime(Usd.TimeCode(t))
        count += 1
if count < 50:
    raise RuntimeError('Fewer animated inputs than expected.')
target.GetRootLayer().Save()
print('Built forward-only display:', output_path, 'animated inputs:', count)
