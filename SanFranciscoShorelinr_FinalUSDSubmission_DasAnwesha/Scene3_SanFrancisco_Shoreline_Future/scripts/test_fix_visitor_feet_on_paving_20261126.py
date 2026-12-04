import os,sys,importlib.util
sys.path.append(r'C:\Users\anwes\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\site-packages')
from pxr import Usd
def load(name):
 spec=importlib.util.spec_from_file_location(name,name+'.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
make=load('fix_waterfront_visitors_20261126');fix=load('fix_visitor_feet_on_paving_20261126')
stage=Usd.Stage.Open(r'C:\Users\anwes\OneDrive\Desktop\SanFranciscoShoreline\Scene3_SanFrancisco_Shoreline_Future\SanFrancisco_Waterfront_Partial_Working_20261126.usd',Usd.Stage.LoadNone)
for p in ('/World/Waterfront_Reference_Models','/Waterfront_Discussion_20261126'):stage.Load(p)
make.apply(stage,os.path.abspath('people_assets/visitors_converted'))
attrs=[]
for n in ('Male','Female'):
 a=stage.GetPrimAtPath('/Waterfront_Discussion_20261126/Observer_'+n+'/DistinctVisitor').GetAttribute('xformOp:translate');attrs.append((a,[a.Get(Usd.TimeCode(t)) for t in (0,320,620,1000,1240)]))
fix.apply(stage)
for a,old in attrs:
 for t,v in zip((0,320,620,1000,1240),old):
  new=a.Get(Usd.TimeCode(t));assert abs(new[0]-v[0])<1e-6 and abs(new[2]-v[2])<1e-6;assert 6.9<new[1]-v[1]<7.3
print('PASS: feet aligned to visible paving through the timeline; positions unchanged; stage not saved',flush=True)
