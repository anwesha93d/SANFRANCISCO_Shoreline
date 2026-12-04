import sys
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom
import future_aerial_drone_and_manta as old
import future_humanoid_research_platform as humanoid
import future_manta_visibility_upgrade as manta
import future_humanoid_console_visibility as open_console
import future_humanoid_lab_telemetry as telemetry
s=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
s.Load('/World/Waterfront_Reference_Models')
old.apply(s)
water=s.GetPrimAtPath('/World/Water').GetAttribute('xformOp:translate');wt=water.GetTimeSamples();wv=[water.Get(t) for t in wt]
flying=s.GetPrimAtPath(old.ROOT+'/Survey_Drone').GetAttribute('xformOp:translate');ft=flying.GetTimeSamples();fv=[flying.Get(t) for t in ft]
humanoid.apply(s);open_console.apply(s);telemetry.apply(s);manta.apply(s)
assert UsdGeom.Imageable(s.GetPrimAtPath(humanoid.ROOT+'/ConsoleBase')).ComputeVisibility()=='invisible'
assert len(s.GetPrimAtPath(open_console.MARK).GetChildren())==4
signal=s.GetPrimAtPath(telemetry.MARK+'/Pulse_Material/Surface').GetAttribute('inputs:emissiveColor')
assert signal.Get(500)!=signal.Get(0)
assert s.GetPrimAtPath(telemetry.BODY+'/Research_Status_Signal')
assert wt==water.GetTimeSamples() and wv==[water.Get(t) for t in wt]
assert ft==flying.GetTimeSamples() and fv==[flying.Get(t) for t in ft]
assert UsdGeom.Imageable(s.GetPrimAtPath(manta.OLD)).ComputeVisibility()=='invisible'
h=s.GetPrimAtPath(humanoid.ROOT).GetAttribute('xformOp:translate');m=s.GetPrimAtPath(manta.ROOT+'/Craft').GetAttribute('xformOp:translate')
for t in range(0,1241,10):
 a,b=h.Get(t),m.Get(t);assert ((a[0]-b[0])**2+(a[2]-b[2])**2)**.5>450
print('PASS both updates together, water and flying drone unchanged, previous manta hidden and platforms separated')
