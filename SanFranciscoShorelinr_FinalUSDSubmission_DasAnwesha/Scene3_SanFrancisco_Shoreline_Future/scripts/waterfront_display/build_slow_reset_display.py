"""Build a new display asset for the slowed sequence and visual reset.

The original display file is never modified. Mapping is evaluated at each
integer frame so that held seven-segment visibility remains correct when time
runs backwards. This file is a build tool, not a Composer installation step.
"""
from pathlib import Path
from pxr import Usd

folder = Path(__file__).resolve().parent
source_path = folder / 'Sea_Level_2030_2100_Display_Graph.usdc'
output_path = folder / 'Sea_Level_2030_2100_Display_Slow_Reset.usdc'
source = Usd.Stage.Open(str(source_path))
if not source or not source.GetDefaultPrim() or abs(source.GetTimeCodesPerSecond()-60.0)>1e-6:
    raise RuntimeError('Unexpected original display asset.')
if not source.GetRootLayer().Export(str(output_path)):
    raise RuntimeError('Could not create a separate display asset.')
target = Usd.Stage.Open(str(output_path))
target.SetStartTimeCode(0)
target.SetEndTimeCode(1940)

def source_time(frame):
    if frame <= 1400:
        return frame / 2.0
    if frame <= 1520:
        return 700.0
    return max(0.0, 700.0 * (1940.0-frame) / 420.0)

changed = []
for prim in source.Traverse():
    for attr in prim.GetAttributes():
        samples = attr.GetTimeSamples()
        if not samples:
            continue
        out = target.GetPrimAtPath(prim.GetPath()).GetAttribute(attr.GetName())
        if not out:
            raise RuntimeError('Missing copied attribute: '+str(attr.GetPath()))
        for t in out.GetTimeSamples():
            out.ClearAtTime(Usd.TimeCode(t))
        held = str(attr.GetTypeName()) == 'token'
        previous = None
        for frame in range(1941):
            value = attr.Get(Usd.TimeCode(source_time(frame)))
            if value is None:
                raise RuntimeError('Missing value: '+str(attr.GetPath()))
            # Non-interpolated token samples are emitted only on transitions;
            # numeric data remain sampled every frame to retain the source path.
            if not held or value != previous:
                if not out.Set(value, Usd.TimeCode(frame)):
                    raise RuntimeError('Could not write '+str(attr.GetPath()))
                previous = value
        changed.append(str(attr.GetPath()))
if len(changed) < 50:
    raise RuntimeError('Fewer display animations than expected: '+str(len(changed)))
target.GetRootLayer().Save()
print('Built:', output_path)
print('Retimed animated attributes:', len(changed))
