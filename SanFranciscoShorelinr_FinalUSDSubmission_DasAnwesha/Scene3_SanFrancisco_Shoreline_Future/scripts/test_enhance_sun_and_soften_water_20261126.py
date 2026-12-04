import sys,importlib.util
from pathlib import Path
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd,UsdGeom,Gf
def mod(name):
 spec=importlib.util.spec_from_file_location(name,name+'.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
old=mod('animate_waterfront_sunlight_20261126');m=mod('enhance_sun_and_soften_water_20261126')
path=r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd'
material=Path('Water_Soft_Gloss_20261126.mdl').resolve()
src=Path('water_ocean_material_reference.mdl').read_text(encoding='utf8');new=material.read_text(encoding='utf8')
o='::df::specular_bsdf(color(1.f, 1.f, 1.f), ::df::scatter_reflect_transmit, "")';n='::df::specular_bsdf(color(0.80f, 0.80f, 0.80f), ::df::scatter_reflect_transmit, "")'
assert src.count(o)==1 and new==src.replace(o,n)
s=Usd.Stage.Open(path,Usd.Stage.LoadNone);root=s.GetRootLayer();original=root.ExportToString()
for previous in (False,True):
 assert root.ImportFromString(original)
 if previous:old.apply(s)
 anim=m.snapshot_animation(s);m.apply(s,material);assert m.snapshot_animation(s)==anim
 light=s.GetPrimAtPath(m.SUN);sky=s.GetPrimAtPath(m.SKY);shader=s.GetPrimAtPath(m.SHADER)
 directions=[]
 for t in range(1241):
  d=UsdGeom.XformCache(t).GetLocalToWorldTransform(light).TransformDir(Gf.Vec3d(0,0,-1)).GetNormalized();assert d[1]<-.5;directions.append(d)
 assert (directions[-1]-directions[0]).GetLength()>.7
 assert min((directions[i+1]-directions[i]).GetLength() for i in range(1240))>0
 assert light.GetAttribute('inputs:colorTemperature').Get(Usd.TimeCode(0))==7250 and light.GetAttribute('inputs:colorTemperature').Get(Usd.TimeCode(1240))==4800
 assert sky.GetAttribute('inputs:colorTemperature').Get(Usd.TimeCode(0))==6250 and sky.GetAttribute('inputs:colorTemperature').Get(Usd.TimeCode(1240))==5350
 assert sky.GetAttribute('inputs:exposure').Get(Usd.TimeCode(0))>sky.GetAttribute('inputs:exposure').Get(Usd.TimeCode(1240))
 assert shader.GetAttribute('info:mdl:sourceAsset').Get().resolvedPath
 print('PASS previous sun motion:',previous,'directions',directions[0],directions[620],directions[1240],flush=True)
print('PASS wave animation, water rise, opening light and sampled sunlight arc; scene was not saved')
