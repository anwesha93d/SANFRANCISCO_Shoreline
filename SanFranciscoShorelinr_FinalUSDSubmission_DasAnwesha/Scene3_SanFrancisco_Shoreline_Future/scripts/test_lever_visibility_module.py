import importlib.util, sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_FutureWaterFront_2030_2100.usd'
s=Usd.Stage.Open(path,load=Usd.Stage.LoadNone)
assert s
spec=importlib.util.spec_from_file_location('lever_visibility',r'C:\Users\anwes\OneDrive\Documents\ChatGPT\NVIDIAOmniverse\lever_visibility_module.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
original=s.GetRootLayer().ExportToString()
plan=m.preflight(s);m.apply(s,plan)
for idx in (1,2):
    p=s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_%02d/AngleGauge/Pointer'%idx)
    beam=s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_%02d/LeverBeam'%idx)
    a=p.GetAttribute('xformOp:rotateX');b=beam.GetAttribute('xformOp:rotateX')
    for t in (0,660,1400,1520):
        assert abs(a.Get(t)-b.Get(t))<.0001
    assert s.GetPrimAtPath('/Concept_GoldenGate_LeverLift/TowerLever_%02d/AngleGauge/LabelA'%idx)
try:
    m.preflight(s)
    raise AssertionError('Missing duplicate guard')
except RuntimeError:
    pass
m.rollback(s,plan)
assert s.GetRootLayer().ExportToString()==original
print('PASS: exact angle, duplicate guard and exact root rollback')
