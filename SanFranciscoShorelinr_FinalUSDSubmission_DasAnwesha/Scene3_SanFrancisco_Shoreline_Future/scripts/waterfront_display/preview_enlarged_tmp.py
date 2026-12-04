import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd, UsdGeom, Sdf
import enlarge_meter_readout as m
stage=Usd.Stage.CreateInMemory(); stage.SetStartTimeCode(0); stage.SetEndTimeCode(1240); stage.SetTimeCodesPerSecond(60)
p=UsdGeom.Xform.Define(stage,m.DISPLAY).GetPrim()
p.GetReferences().AddReference(Sdf.Reference(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\Sea_Level_2030_2100_Display_Forward_Hold.usdc',layerOffset=Sdf.LayerOffset(0,0.8)))
m.apply(stage,m.preflight(stage))
stage.Flatten().Export(r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\waterfront_display\enlarged_display_preview.usdc')
